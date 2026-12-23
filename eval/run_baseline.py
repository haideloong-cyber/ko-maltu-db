#!/usr/bin/env python3
"""ko-maltu-db v0.9.0 소형 모델(4B~8B) 베이스라인 재현용 실행 스크립트.

`eval/unseen_60_rubric.jsonl`(60건) 또는 `eval_unseen` 캐릭터 시트 20종을 대상으로
Hugging Face `transformers` + `peft`(LoRA) 환경에서 **학습 전(base) vs SFT vs SFT+DPO**
응답을 생성하고, `scripts/eval_sheet.py`의 1차 규칙 채점 결과를 Markdown 표로 출력한다.

설계 원칙
---------
- 이 저장소를 만든 환경에는 GPU가 없으므로 **추정/가짜 점수를 만들지 않는다**.
  점수는 실제 모델 추론을 실행한 경우에만 산출되며, 미실행 결과는 `BENCHMARK.md`에 TBD로 둔다.
- PyTorch/transformers가 설치되지 않은 환경에서도 `--help`와 `--dry-run`은 동작한다.
  (`--dry-run`은 데이터셋·프롬프트 구성을 검증하고 실행 계획만 출력한다.)
- 채점은 선택한 `scripts/eval_sheet.py`의 `evaluate_items`를 그대로 재사용한다.

사용 예 (GPU 환경)
------------------
    # 0) 데이터·프롬프트 구성만 미리 검증 (CPU·무설치 환경 가능)
    python3 eval/run_baseline.py --dry-run
    python3 eval/run_baseline.py --suite eval_sheets20 --dry-run

    # 1) base 모델만 평가
    python3 eval/run_baseline.py --model Qwen/Qwen2.5-7B-Instruct \\
        --out-dir eval/baseline_runs/qwen25_7b --json eval/baseline_runs/qwen25_7b/report.json

    # 2) base vs SFT LoRA vs SFT+DPO LoRA를 한 번에 평가
    python3 eval/run_baseline.py --model Qwen/Qwen2.5-7B-Instruct \\
        --sft-adapter runs/sft_lora --dpo-adapter runs/sft_dpo_lora \\
        --out-dir eval/baseline_runs/qwen25_7b

    # 3) eval_unseen 시트 20종(대표 대사 1개씩)으로 짧게 확인
    python3 eval/run_baseline.py --suite eval_sheets20 --model Qwen/Qwen2.5-7B-Instruct

출력
----
- `<out-dir>/<variant>_predictions.jsonl`: `{"eval_id", "sheet_id", "text"}`
- `<out-dir>/report.json` (`--json`): 변형별 `eval_sheet.evaluate_items` 결과
- 표준 출력: Markdown 비교표
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import eval_sheet as ES  # noqa: E402
import sheet_lib as sheetlib  # noqa: E402

EVAL_DIR = ROOT / "eval"
DEFAULT_RUBRIC_FILE = EVAL_DIR / "unseen_60_rubric.jsonl"
DEFAULT_DATA_DIR = ROOT / "data"
SUITE_CHOICES: tuple[str, ...] = ("rubric60", "eval_sheets20")
VARIANT_ORDER: tuple[str, ...] = ("base", "sft", "dpo")

TABLE_HEADER = (
    "| 변형 | 모델 | 표본 | 금기어 검출률 | 슬랭 검출률 | 종결어미 일치율 | 호칭 준수율 | 길이 초과율 | 전체 위반률 |\n"
    "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"
)


def load_rubric_items(path: Path = DEFAULT_RUBRIC_FILE) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    with path.open(encoding="utf-8") as f:
        for line_no, raw in enumerate(f, start=1):
            line = raw.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError as e:
                raise SystemExit(f"{path}:{line_no}: invalid JSON ({e})")
            if not isinstance(rec, dict):
                raise SystemExit(f"{path}:{line_no}: record must be a JSON object")
            items.append(rec)
    return items


def load_sheet_items(data_dir: Path = DEFAULT_DATA_DIR) -> list[dict[str, Any]]:
    """`eval_unseen` 시트 20종에서 대표 대사 1개씩의 평가 문항을 만든다."""
    sheets = sheetlib.load_sheets(data_dir, split="eval_unseen")
    items: list[dict[str, Any]] = []
    for sheet in sheets:
        rules = sheet.get("addressing_rules", {}) if isinstance(sheet.get("addressing_rules"), dict) else {}
        target = rules.get("target_term", "")
        self_term = rules.get("self_term", "")
        items.append(
            {
                "eval_id": f"sheet_{sheet.get('sheet_id')}",
                "sheet_id": sheet.get("sheet_id"),
                "style": sheet.get("style"),
                "worldview": sheet.get("worldview"),
                "situation": (
                    f"{sheet.get('name', '')}이(가) {sheet.get('relationship', '')} 관계에서 "
                    f"{target}에게 대표 대사를 건네는 상황"
                ),
                "intent": (
                    f"{self_term} 자칭과 '{target}' 호칭, 허용 종결어미·금기어 규칙을 지켜 "
                    f"캐릭터다운 대사 한 문장을 말하기"
                ),
                "sheet_summary": sheetlib.render_sheet_text(sheet),
            }
        )
    return items


def load_suite(suite: str, data_dir: Path = DEFAULT_DATA_DIR, rubric_file: Path = DEFAULT_RUBRIC_FILE) -> list[dict[str, Any]]:
    if suite == "rubric60":
        return load_rubric_items(rubric_file)
    if suite == "eval_sheets20":
        return load_sheet_items(data_dir)
    raise ValueError(f"unknown suite: {suite}")


def build_messages(item: dict[str, Any]) -> list[dict[str, str]]:
    """평가 문항 → 0-shot chat 메시지(system=캐릭터 시트, user=상황+의도)."""
    system = str(item.get("sheet_summary", ""))
    user = "\n".join(
        [
            f"[상황] {item.get('situation', '')}",
            f"[의도] {item.get('intent', '')}",
            "→ 위 상황과 의도에 맞게, 캐릭터 시트의 호칭·종결어미·금기어·성격을 지켜 대사 하나로 대답해 주세요.",
        ]
    )
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]


def format_prompt_fallback(messages: list[dict[str, str]]) -> str:
    """chat template이 없는 토크나이저용 단순 프롬프트 직렬화."""
    parts = []
    for msg in messages:
        role = msg["role"]
        prefix = {"system": "### 시스템", "user": "### 사용자", "assistant": "### 응답"}.get(role, f"### {role}")
        parts.append(f"{prefix}\n{msg['content']}")
    parts.append("### 응답")
    return "\n\n".join(parts)


class GenerationBackend:
    """transformers + peft 추론 백엔드. torch가 없으면 import 시점에 안내한다."""

    def __init__(self, model_name: str, device: str = "auto", dtype: str = "auto"):
        try:
            import torch  # type: ignore
            from transformers import AutoModelForCausalLM, AutoTokenizer  # type: ignore
        except Exception as e:  # pragma: no cover - GPU 환경 전용 경로
            raise SystemExit(
                "transformers/torch가 설치되어 있지 않습니다. "
                "GPU 환경에서 `pip install torch transformers peft accelerate` 후 다시 실행하거나, "
                f"구성만 확인하려면 `--dry-run`을 사용하세요. (원인: {e})"
            )
        self.torch = torch
        self.model_name = model_name
        self.device_arg = device
        self.torch_dtype = dtype
        self._AutoModelForCausalLM = AutoModelForCausalLM
        self.tokenizer = AutoTokenizer.from_pretrained(model_name, trust_remote_code=True)
        if self.tokenizer.pad_token is None and self.tokenizer.eos_token is not None:
            self.tokenizer.pad_token = self.tokenizer.eos_token
        self.model = None
        self._current_adapter: str | None | object = object()

    def _load_dtype(self):
        if self.torch_dtype == "auto":
            if self.torch.cuda.is_available():
                return self.torch.bfloat16 if self.torch.cuda.is_bf16_supported() else self.torch.float16
            return self.torch.float32
        return getattr(self.torch, self.torch_dtype)

    def load_variant(self, adapter: str | None) -> None:
        """변형(base / SFT / SFT+DPO) 모델을 새로 올린다."""
        if self.model is not None:
            del self.model
            self.model = None
            if self.torch.cuda.is_available():
                self.torch.cuda.empty_cache()
        kwargs: dict[str, Any] = {
            "torch_dtype": self._load_dtype(),
            "trust_remote_code": True,
        }
        if self.device_arg == "auto":
            kwargs["device_map"] = "auto"
        model = self._AutoModelForCausalLM.from_pretrained(self.model_name, **kwargs)
        if adapter:
            try:
                from peft import PeftModel  # type: ignore
            except Exception as e:  # pragma: no cover
                raise SystemExit(
                    f"peft가 설치되어 있지 않아 LoRA 어댑터({adapter})를 불러올 수 없습니다: {e}"
                )
            model = PeftModel.from_pretrained(model, adapter)
        model.eval()
        self.model = model
        self._current_adapter = adapter

    def generate(self, messages: list[dict[str, str]], max_new_tokens: int = 96) -> str:
        assert self.model is not None
        if getattr(self.tokenizer, "chat_template", None):
            prompt = self.tokenizer.apply_chat_template(
                messages, tokenize=False, add_generation_prompt=True
            )
        else:
            prompt = format_prompt_fallback(messages)
        inputs = self.tokenizer(prompt, return_tensors="pt")
        if self.device_arg == "auto":
            device = next(self.model.parameters()).device
        else:
            device = self.torch.device(self.device_arg)
            self.model.to(device)
        inputs = {k: v.to(device) for k, v in inputs.items()}
        with self.torch.no_grad():
            out = self.model.generate(
                **inputs,
                max_new_tokens=max_new_tokens,
                do_sample=False,
                pad_token_id=self.tokenizer.pad_token_id,
            )
        new_tokens = out[0][inputs["input_ids"].shape[1] :]
        text = self.tokenizer.decode(new_tokens, skip_special_tokens=True).strip()
        return text


def predictions_to_markdown(rows: list[dict[str, Any]]) -> str:
    lines = ["## ko-maltu-db 소형 모델 베이스라인 — Tier 1 규칙 채점", "", TABLE_HEADER]
    for row in rows:
        lines.append(
            "| {label} | `{model}` | {matched:,} | {taboo:.1f}% | {slang:.1f}% | {ending:.1f}% | {addr:.1f}% | {over:.1f}% | {anyv:.1f}% |".format(
                label=row["label"],
                model=row["model"],
                matched=row["report"]["matched"],
                taboo=row["report"]["taboo_detection"]["rate_pct"],
                slang=row["report"]["slang_detection"]["rate_pct"],
                ending=row["report"]["ending_match"]["rate_pct"],
                addr=row["report"]["addressing_compliance"]["rate_pct"],
                over=row["report"]["length"]["over_max_rate_pct"],
                anyv=row["report"]["any_violation"]["rate_pct"],
            )
        )
    return "\n".join(lines)


def empty_plan_table(model_name: str, variants: list[tuple[str, str | None]], n_items: int) -> str:
    """--dry-run용 표: 점수는 산출하지 않고 TBD로 비워 둔다."""
    lines = ["## ko-maltu-db 소형 모델 베이스라인 — 실행 계획 (DRY-RUN, 점수 미산출)", "", TABLE_HEADER]
    for label, adapter in variants:
        adapter_note = f" (adapter: `{adapter}`)" if adapter else " (adapter 없음)"
        lines.append(
            f"| {label}{adapter_note} | `{model_name}` | {n_items:,} | TBD | TBD | TBD | TBD | TBD | TBD |"
        )
    return "\n".join(lines)


def evaluate_variant(
    predictions: list[dict[str, str]],
    sheet_index: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """eval_sheet.evaluate_items로 1차 규칙 채점."""
    return ES.evaluate_items(predictions, sheet_index)


def load_prediction_file(path: Path) -> list[dict[str, str]]:
    return ES.load_predictions(path)


def write_predictions(path: Path, items: list[dict[str, Any]], texts: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for item, text in zip(items, texts):
            rec = {
                "eval_id": item.get("eval_id"),
                "sheet_id": item.get("sheet_id"),
                "text": text,
            }
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def build_variants(args: argparse.Namespace) -> list[tuple[str, str | None]]:
    variants: list[tuple[str, str | None]] = [("base", None)]
    if args.sft_adapter:
        variants.append(("sft", str(args.sft_adapter)))
    if args.dpo_adapter:
        variants.append(("dpo", str(args.dpo_adapter)))
    return variants


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description=(
            "ko-maltu-db v0.9.0 소형 모델(4B~8B) 베이스라인 실행 스크립트 — "
            "base vs SFT vs SFT+DPO를 eval/unseen_60_rubric.jsonl 또는 eval_unseen 20시트로 채점"
        )
    )
    ap.add_argument("--model", default="Qwen/Qwen2.5-7B-Instruct", help="HF 모델 ID (기본: Qwen/Qwen2.5-7B-Instruct)")
    ap.add_argument("--suite", choices=list(SUITE_CHOICES), default="rubric60", help="평가 세트 (기본: rubric60 60건)")
    ap.add_argument("--rubric-file", type=Path, default=DEFAULT_RUBRIC_FILE, help="rubric60 JSONL 경로")
    ap.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR, help="data/ 경로 (시트·eval_sheet 조회용)")
    ap.add_argument("--sft-adapter", type=Path, default=None, help="SFT LoRA 어댑터 디렉터리")
    ap.add_argument("--dpo-adapter", type=Path, default=None, help="SFT+DPO LoRA 어댑터 디렉터리(또는 병합 모델 경로)")
    ap.add_argument("--out-dir", type=Path, default=EVAL_DIR / "baseline_runs", help="예측 JSONL 저장 디렉터리")
    ap.add_argument("--json", type=Path, default=None, metavar="PATH", help="리포트 JSON 저장 경로")
    ap.add_argument("--device", default="auto", help="auto | cuda | cpu 등")
    ap.add_argument("--dtype", default="auto", choices=["auto", "bfloat16", "float16", "float32"])
    ap.add_argument("--max-new-tokens", type=int, default=96)
    ap.add_argument("--limit", type=int, default=0, help="문항 수 제한(빠른 확인용, 0=전체)")
    ap.add_argument("--dry-run", action="store_true", help="데이터·프롬프트 구성만 검증하고 실행 계획 출력(무설치 OK)")
    args = ap.parse_args(argv)

    items = load_suite(args.suite, args.data_dir, args.rubric_file)
    if not items:
        print(f"No evaluation items found for suite {args.suite}", file=sys.stderr)
        return 1
    if args.limit and args.limit > 0:
        items = items[: args.limit]

    variants = build_variants(args)
    sheets = sheetlib.load_sheets(args.data_dir, split="all")
    sheet_index = sheetlib.sheet_index(sheets)
    missing_sheets = sorted({str(it.get("sheet_id")) for it in items if str(it.get("sheet_id")) not in sheet_index})
    if missing_sheets:
        print(f"WARNING: sheet_id not found in data/sheets: {missing_sheets[:10]}", file=sys.stderr)

    # 프롬프트 구성 검증(모든 문항)
    messages_list = [build_messages(item) for item in items]
    if any(not m[0]["content"] or not m[1]["content"] for m in messages_list):
        print("ERROR: empty system/user prompt produced", file=sys.stderr)
        return 1

    if args.dry_run:
        print(f"DRY-RUN OK — suite={args.suite}, items={len(items)}, model={args.model}")
        print(f"variants: {[label for label, _ in variants]}")
        print(f"eval_sheet index sheets={len(sheet_index)} (eval_unseen 20종 포함)")
        print(f"out-dir: {args.out_dir}")
        print("")
        print(empty_plan_table(args.model, variants, len(items)))
        print("")
        print("### 첫 문항 프롬프트(발췌)")
        first = messages_list[0]
        print("[system]")
        print(first[0]["content"][:400] + ("..." if len(first[0]["content"]) > 400 else ""))
        print("[user]")
        print(first[1]["content"])
        if args.json:
            args.json.parent.mkdir(parents=True, exist_ok=True)
            args.json.write_text(
                json.dumps(
                    {
                        "dry_run": True,
                        "suite": args.suite,
                        "model": args.model,
                        "n_items": len(items),
                        "variants": [{"label": l, "adapter": a} for l, a in variants],
                        "prompt_sample": first,
                    },
                    ensure_ascii=False,
                    indent=2,
                )
                + "\n",
                encoding="utf-8",
            )
        return 0

    # 실제 추론 경로 (GPU + transformers + peft 필요)
    backend = GenerationBackend(args.model, device=args.device, dtype=args.dtype)
    rows: list[dict[str, Any]] = []
    report_payload: dict[str, Any] = {
        "suite": args.suite,
        "model": args.model,
        "n_items": len(items),
        "variants": [],
    }
    for label, adapter in variants:
        print(f"[{label}] loading model (adapter={adapter})...", file=sys.stderr)
        backend.load_variant(adapter)
        texts: list[str] = []
        for messages in messages_list:
            texts.append(backend.generate(messages, max_new_tokens=args.max_new_tokens))
        pred_path = args.out_dir / f"{label}_predictions.jsonl"
        write_predictions(pred_path, items, texts)
        eval_items = [
            {"sheet_id": str(item.get("sheet_id")), "text": text}
            for item, text in zip(items, texts)
        ]
        report = evaluate_variant(eval_items, sheet_index)
        rows.append({"label": label, "model": args.model, "report": report, "predictions_file": str(pred_path)})
        report_payload["variants"].append(
            {
                "label": label,
                "adapter": adapter,
                "predictions_file": str(pred_path),
                "report": {k: v for k, v in report.items() if k != "violations"},
            }
        )

    md = predictions_to_markdown(rows)
    print(md)
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"\nWrote {args.json}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
