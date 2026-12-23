#!/usr/bin/env python3
"""ko-maltu-db v1.0.0 GPU 없는 외부 LLM 예측 채점 어댑터 (표준 라이브러리만 사용).

외부 LLM API(OpenAI·Anthropic·Gemini·로컬 API 등)로 미리 생성해 두거나 손으로 붙여 넣은
JSONL/JSON 응답을 `eval/unseen_60_rubric.jsonl`(60문항)에 맞춰 채점합니다.
GPU도, 모델 로컬 실행도 필요 없습니다.

하는 일
-------
1. 예측 로드 — `{"id": "rub_cs081_01", "response": "..."}`(`text`/`pred`/`output`/`content` 별칭,
   선택 메타데이터 허용). JSON 배열/`{"predictions": [...]}`/`{"results": [...]}` 래퍼도 지원.
   `sheet_id` + `task_index`(1~3) 조합으로도 해당 eval_id에 매핑할 수 있습니다.
2. 캐릭터 시트 1차 규칙 채점 — `scripts/eval_sheet.py`의 `evaluate_items()`를 그대로 호출해
   금기어 검출률·슬랭 검출률·종결어미 일치율·호칭 준수율·길이 초과율·전체 위반률을 계산합니다.
3. 치환자·UI 태그·조사 정합성 검사 — `scripts/eval_placeholders.py`의 문법 검사(중괄호·꺾쇠/대괄호
   태그 짝), 미치환 잔재(`은(는)`·`{{...}}`·예상치 못한 `{...}`), 한글 명사 뒤 조사 오용을 검사합니다.
   (60문항 응답에는 원래 치환자가 없으므로, 응답 안에 우연히 남은 깨진 조사·태그·잔재를 잡습니다.)
4. 리포트 — Markdown(`--out`)과 JSON(`--json`)으로 항목별·분포별 결과와 통과/실패율을 출력합니다.
   `--show-violations N`으로 위반 예시를 함께 볼 수 있습니다.

주의: 이 스크립트는 **제출된 예측 파일만** 채점합니다. 실제 모델 벤치마크 점수를 만들어 넣지 않으며,
`eval/BENCHMARK.md`의 모델별 점수 표는 실행 전까지 TBD로 남아 있습니다.

사용:
    python3 scripts/eval_predictions.py --predictions preds.jsonl
    python3 scripts/eval_predictions.py --predictions tests/fixtures/eval_predictions_smoke.jsonl \\
        --json smoke_report.json --out smoke_report.md --show-violations 10
    python3 scripts/eval_predictions.py --predictions preds.jsonl --rubric eval/unseen_60_rubric.jsonl

자세한 예측 형식은 `eval/PREDICTIONS_FORMAT.md`를 참고하세요.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

import eval_placeholders as EP
import eval_sheet as ES
import sheet_lib as sheetlib

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DEFAULT_RUBRIC = ROOT / "eval" / "unseen_60_rubric.jsonl"

_ID_KEYS = ("id", "eval_id", "rubric_id")
_TEXT_KEYS = ("response", "text", "pred", "output", "completion", "content")
_METADATA_HINT_KEYS = ("model", "model_id", "temperature", "top_p", "max_tokens", "timestamp", "sample_id", "run")


def _extract_text(value: Any) -> str | None:
    """응답 값에서 텍스트를 꺼낸다(문자열/일부 API 응답 딕셔너리 허용)."""
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        for key in ("content", "text", "response"):
            if isinstance(value.get(key), str):
                return value[key]
        choices = value.get("choices")
        if isinstance(choices, list) and choices:
            first = choices[0]
            if isinstance(first, dict):
                message = first.get("message")
                if isinstance(message, dict) and isinstance(message.get("content"), str):
                    return message["content"]
                if isinstance(first.get("text"), str):
                    return first["text"]
        candidates = value.get("candidates")
        if isinstance(candidates, list) and candidates:
            first = candidates[0]
            if isinstance(first, dict):
                content = first.get("content")
                if isinstance(content, dict) and isinstance(content.get("parts"), list):
                    parts = [p.get("text") for p in content["parts"] if isinstance(p, dict) and isinstance(p.get("text"), str)]
                    if parts:
                        return "".join(parts)
    return None


def _normalize_prediction_object(obj: Any, where: str) -> dict[str, Any]:
    if not isinstance(obj, dict):
        raise SystemExit(f"{where}: prediction must be a JSON object")
    rid = next((obj[k] for k in _ID_KEYS if isinstance(obj.get(k), str)), None)
    if rid is None and isinstance(obj.get("sheet_id"), str):
        idx = obj.get("task_index", obj.get("index"))
        if isinstance(idx, int) and not isinstance(idx, bool) and 1 <= idx <= 3:
            rid = f"rub_{obj['sheet_id']}_{idx:02d}"
    if rid is None:
        raise SystemExit(
            f"{where}: prediction must have string 'id'(or 'eval_id'/'rubric_id'), "
            "or string 'sheet_id' + integer 'task_index'(1~3)"
        )
    text = None
    for key in _TEXT_KEYS:
        if key in obj and obj[key] is not None:
            text = _extract_text(obj[key])
            if text is not None:
                break
    if text is None:
        raise SystemExit(
            f"{where}: prediction '{rid}' must have string 'response'/'text'/'pred'/'output'/'content'"
        )
    metadata = obj.get("metadata")
    meta: dict[str, Any] = dict(metadata) if isinstance(metadata, dict) else {}
    for key in _METADATA_HINT_KEYS:
        if key in obj and key not in meta:
            meta[key] = obj[key]
    extra = {
        k: v
        for k, v in obj.items()
        if k not in _ID_KEYS and k not in _TEXT_KEYS and k not in _METADATA_HINT_KEYS
        and k not in ("metadata", "sheet_id", "task_index", "index")
    }
    if extra and not meta:
        meta["extra"] = extra
    return {"id": rid, "text": text, "metadata": meta}


def load_predictions(path: Path) -> list[dict[str, Any]]:
    """JSONL(한 줄씩) 또는 JSON(배열/래퍼 객체) 예측 파일을 읽는다."""
    raw = path.read_text(encoding="utf-8").strip()
    if not raw:
        raise SystemExit(f"{path}: empty predictions file")
    items: list[Any] = []
    looks_jsonl = path.suffix.lower() in (".jsonl", ".ndjson")
    if not looks_jsonl:
        # 확장자가 .json이 아니어도 내용이 배열/래퍼 객체면 JSON으로 시도한다.
        if raw.startswith("[") or raw.startswith("{"):
            try:
                parsed = json.loads(raw)
            except json.JSONDecodeError:
                parsed = None
            if isinstance(parsed, list):
                items = parsed
            elif isinstance(parsed, dict):
                for key in ("predictions", "results", "responses", "items", "data"):
                    if isinstance(parsed.get(key), list):
                        items = parsed[key]
                        break
                else:
                    items = [parsed]
    if not items:
        for line_no, line in enumerate(raw.splitlines(), start=1):
            stripped = line.strip()
            if not stripped:
                continue
            try:
                obj = json.loads(stripped)
            except json.JSONDecodeError as e:
                raise SystemExit(f"{path}:{line_no}: invalid JSON ({e})")
            items.append(obj)
    out: list[dict[str, Any]] = []
    for i, obj in enumerate(items, start=1):
        out.append(_normalize_prediction_object(obj, f"{path.name}#{i}"))
    return out


def load_rubric(path: Path = DEFAULT_RUBRIC) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open(encoding="utf-8") as f:
        for line_no, raw in enumerate(f, start=1):
            line = raw.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError as e:
                raise SystemExit(f"{path}:{line_no}: invalid JSON ({e})")
            if isinstance(obj, dict) and isinstance(obj.get("eval_id"), str):
                rows.append(obj)
    if not rows:
        raise SystemExit(f"{path}: no rubric rows found")
    return rows


def check_response_integrity(text: str) -> list[str]:
    """응답 1건의 치환자·태그·조사 정합성을 검사한다."""
    issues: list[str] = []
    issues.extend(EP.find_syntax_errors(text))
    issues.extend(EP.find_josa_errors(text))
    issues.extend(EP.find_unresolved_residue(text, allow_placeholders=False))
    for err in EP.find_literal_josa_errors(text):
        issues.append(f"literal josa mismatch {err['token']} (expected {err['stem']}{err['expected']})")
    # 중복 방지(순서 유지)
    seen: set[str] = set()
    unique: list[str] = []
    for msg in issues:
        if msg not in seen:
            seen.add(msg)
            unique.append(msg)
    return unique


def _rate(part: int, total: int) -> float:
    return round(part / total * 100.0, 1) if total else 0.0


def evaluate_predictions(
    predictions: list[dict[str, Any]],
    rubric_rows: list[dict[str, Any]],
    sheets: list[dict[str, Any]],
) -> dict[str, Any]:
    rubric_by_id = {str(r["eval_id"]): r for r in rubric_rows}
    rubric_by_sheet: dict[str, list[dict[str, Any]]] = {}
    for r in rubric_rows:
        rubric_by_sheet.setdefault(str(r["sheet_id"]), []).append(r)
    sheet_index = sheetlib.sheet_index(sheets)

    seen_ids: Counter[str] = Counter()
    unmatched_ids: list[str] = []
    matched: list[dict[str, Any]] = []
    duplicates: list[str] = []
    for pred in predictions:
        rid = pred["id"]
        seen_ids[rid] += 1
        if seen_ids[rid] > 1:
            duplicates.append(rid)
        rubric = rubric_by_id.get(rid)
        if rubric is None:
            unmatched_ids.append(rid)
            continue
        sheet = sheet_index.get(str(rubric["sheet_id"]))
        if sheet is None:
            unmatched_ids.append(rid)
            continue
        matched.append(
            {
                "eval_id": rid,
                "sheet_id": str(rubric["sheet_id"]),
                "style": rubric.get("style", sheet.get("style", "")),
                "text": pred["text"],
                "metadata": pred.get("metadata", {}),
                "sheet": sheet,
            }
        )

    # 1) eval_sheet.py 공식 집계 지표
    sheet_items = [{"sheet_id": m["sheet_id"], "text": m["text"]} for m in matched]
    tier1 = ES.evaluate_items(sheet_items, sheet_index)

    # 2) 항목별 상세 분석 + eval_placeholders 정합성
    per_item: list[dict[str, Any]] = []
    integrity_issues_list: list[dict[str, Any]] = []
    combined_passed = 0
    tier1_passed = 0
    integrity_passed = 0
    style_counts: Counter[str] = Counter()
    style_pass: Counter[str] = Counter()
    for m in matched:
        a = sheetlib.analyze_text(m["sheet"], m["text"])
        integrity = check_response_integrity(m["text"])
        tier1_ok = not a["any_violation"]
        integrity_ok = not integrity
        if tier1_ok:
            tier1_passed += 1
        if integrity_ok:
            integrity_passed += 1
        if tier1_ok and integrity_ok:
            combined_passed += 1
        style = str(m["style"])
        style_counts[style] += 1
        if tier1_ok and integrity_ok:
            style_pass[style] += 1
        if not tier1_ok or not integrity_ok:
            reasons: list[str] = []
            if a["taboo_hits"]:
                reasons.append(f"taboo={a['taboo_hits']}")
            if a["forbidden_term_hits"]:
                reasons.append(f"forbidden_terms={a['forbidden_term_hits']}")
            if a["forbidden_ending_hits"]:
                reasons.append(f"forbidden_ending={a['forbidden_ending_hits']}")
            if not a["allowed_ending_matched"]:
                reasons.append("allowed_ending_mismatch")
            if not a["addressing_ok"]:
                reasons.append("addressing_violation")
            if a["over_max"]:
                reasons.append(f"length {a['length']}>{a['max_sentence_chars']}")
            reasons.extend(f"integrity: {x}" for x in integrity)
            per_item.append(
                {
                    "eval_id": m["eval_id"],
                    "sheet_id": m["sheet_id"],
                    "style": style,
                    "text": m["text"],
                    "passed": False,
                    "tier1_ok": tier1_ok,
                    "integrity_ok": integrity_ok,
                    "tier1_violation": not tier1_ok,
                    "length": a["length"],
                    "max_sentence_chars": a["max_sentence_chars"],
                    "reasons": reasons,
                    "metadata": m["metadata"],
                }
            )
            if integrity:
                integrity_issues_list.append(
                    {"eval_id": m["eval_id"], "sheet_id": m["sheet_id"], "issues": integrity, "text": m["text"]}
                )
        else:
            per_item.append(
                {
                    "eval_id": m["eval_id"],
                    "sheet_id": m["sheet_id"],
                    "style": style,
                    "text": m["text"],
                    "passed": True,
                    "tier1_ok": True,
                    "integrity_ok": True,
                    "tier1_violation": False,
                    "length": a["length"],
                    "max_sentence_chars": a["max_sentence_chars"],
                    "reasons": [],
                    "metadata": m["metadata"],
                }
            )

    matched_n = len(matched)
    models = sorted({str(m["metadata"].get("model")) for m in matched if m["metadata"].get("model")})
    report: dict[str, Any] = {
        "schema": "ko-maltu-db-eval-predictions-v1",
        "total_predictions": len(predictions),
        "matched": matched_n,
        "unmatched": len(unmatched_ids),
        "unmatched_ids": unmatched_ids,
        "duplicates": duplicates,
        "models": models,
        "tier1_sheet": {k: v for k, v in tier1.items() if k != "violations"},
        "tier1_violations": tier1.get("violations", []),
        "placeholder_integrity": {
            "passed": integrity_passed,
            "total": matched_n,
            "rate_pct": _rate(integrity_passed, matched_n),
            "issues": integrity_issues_list,
        },
        "combined": {
            "passed": combined_passed,
            "total": matched_n,
            "rate_pct": _rate(combined_passed, matched_n),
        },
        "tier1_passed": tier1_passed,
        "style_breakdown": [
            {
                "style": style,
                "total": count,
                "passed": style_pass.get(style, 0),
                "rate_pct": _rate(style_pass.get(style, 0), count),
            }
            for style, count in sorted(style_counts.items(), key=lambda kv: (-kv[1], kv[0]))
        ],
        "per_item": per_item,
        "note": "제출된 예측 파일만 채점한 결과입니다. eval/BENCHMARK.md의 모델 벤치마크 표는 실측 전까지 TBD입니다.",
    }
    return report


def format_report(report: dict[str, Any], show_violations: int = 0, source_name: str = "") -> str:
    lines: list[str] = []
    add = lines.append
    add("# ko-maltu-db v1.0.0 외부 LLM 예측 채점 (GPU 불필요)")
    add("")
    if source_name:
        add(f"- 예측 파일: `{source_name}`")
    add(f"- 예측 수: {report['total_predictions']:,} / 매칭: {report['matched']:,} / 미매칭: {report['unmatched']:,}")
    if report["models"]:
        add("- 응답 메타데이터의 model: " + ", ".join(f"`{m}`" for m in report["models"]))
    if report["duplicates"]:
        add("- 중복 id: " + ", ".join(sorted(set(report["duplicates"]))[:10]))
    if report["unmatched_ids"]:
        add("- 미매칭 id: " + ", ".join(report["unmatched_ids"][:10]))
    add("")
    t = report["tier1_sheet"]
    add("## 1. 캐릭터 시트 1차 규칙 채점 (`scripts/eval_sheet.py`)")
    add("")
    add(f"- 표본: {t['matched']:,}/{t['total']:,} (미매칭 {t['unmatched']:,})")
    add(f"- **금기어 검출률**: {t['taboo_detection']['rate_pct']:.1f}% ({t['taboo_detection']['detected']:,}/{t['taboo_detection']['total']:,}) — 목표 0.0%")
    add(f"  - 현대 슬랭 검출률: {t['slang_detection']['rate_pct']:.1f}% ({t['slang_detection']['detected']:,}/{t['slang_detection']['total']:,})")
    add(f"- **종결어미 일치율**: {t['ending_match']['rate_pct']:.1f}% ({t['ending_match']['passed']:,}/{t['ending_match']['total']:,})")
    add(f"- **호칭 준수율**: {t['addressing_compliance']['rate_pct']:.1f}% ({t['addressing_compliance']['passed']:,}/{t['addressing_compliance']['total']:,})")
    l = t["length"]
    add(
        f"- **문장 길이 분포**: 평균 {l['mean']}자 · 중앙값 {l['median']}자 · p95 {l['p95']}자 · "
        f"`max_sentence_chars` 초과율 {l['over_max_rate_pct']:.1f}% ({l['over_max']:,}/{t['matched']:,})"
    )
    add(f"- 전체 위반(任一) 비율: {t['any_violation']['rate_pct']:.1f}% ({t['any_violation']['count']:,}/{t['any_violation']['total']:,})")
    add("")
    add("## 2. 치환자·UI 태그·조사 정합성 (`scripts/eval_placeholders.py`)")
    add("")
    pi = report["placeholder_integrity"]
    add(f"- **정합성 통과율**: {pi['rate_pct']:.1f}% ({pi['passed']:,}/{pi['total']:,})")
    add("")
    add("## 3. 결합 통과율 (Tier 1 규칙 + 정합성 모두 통과)")
    add("")
    cb = report["combined"]
    add(f"- **결합 통과율**: {cb['rate_pct']:.1f}% ({cb['passed']:,}/{cb['total']:,})")
    if report["style_breakdown"]:
        add("")
        add("| style | 표본 | 결합 통과 | 통과율 |")
        add("| --- | ---: | ---: | ---: |")
        for row in report["style_breakdown"]:
            add(f"| `{row['style']}` | {row['total']} | {row['passed']} | {row['rate_pct']:.1f}% |")
    if show_violations > 0:
        failed = [it for it in report["per_item"] if not it["passed"]]
        if failed:
            add("")
            add(f"## 위반 예시 (최대 {show_violations}건)")
            add("")
            for it in failed[:show_violations]:
                add(f"- `{it['eval_id']}` (sheet `{it['sheet_id']}`) [{'; '.join(it['reasons'])}]: {it['text']}")
    add("")
    add(f"> {report['note']}")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="ko-maltu-db v1.0.0 GPU 없는 외부 LLM 예측 채점 어댑터 (eval/unseen_60_rubric.jsonl)"
    )
    ap.add_argument("--predictions", type=Path, required=True, help="예측 JSONL/JSON 파일")
    ap.add_argument("--rubric", type=Path, default=DEFAULT_RUBRIC, help="평가셋(기본: eval/unseen_60_rubric.jsonl)")
    ap.add_argument("--data-dir", type=Path, default=DATA_DIR, help="캐릭터 시트가 있는 data 디렉터리")
    ap.add_argument("--json", type=Path, metavar="PATH", help="채점 결과 JSON 저장")
    ap.add_argument("--out", type=Path, metavar="PATH", help="Markdown 리포트 저장")
    ap.add_argument("--show-violations", type=int, default=0, metavar="N", help="위반 예시 최대 N건 출력")
    ap.add_argument("--strict", action="store_true", help="미매칭 id가 1건이라도 있으면 종료 코드 1")
    args = ap.parse_args(argv)

    rubric_rows = load_rubric(args.rubric)
    sheets = sheetlib.load_sheets(args.data_dir, split="all")
    if not sheets:
        print(f"No character sheets found under {args.data_dir}", file=sys.stderr)
        return 1
    predictions = load_predictions(args.predictions)
    report = evaluate_predictions(predictions, rubric_rows, sheets)
    md = format_report(report, show_violations=args.show_violations, source_name=str(args.predictions))
    print(md, end="")
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"\nWrote {args.json}", file=sys.stderr)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(md, encoding="utf-8")
        print(f"Wrote {args.out}", file=sys.stderr)
    if args.strict and (report["unmatched"] > 0 or report["duplicates"]):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
