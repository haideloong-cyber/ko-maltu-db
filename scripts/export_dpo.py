#!/usr/bin/env python3
"""ko-maltu-db DPO 선호도 페어 변환기 (v0.7.0, 표준 라이브러리만 사용).

데이터 소스
-----------
1. `avoid_example` — 기존 3트랙 10,000건의 모든 `avoid_examples`를 `rejected`로 승격.
   - `prompt`  : 배정된 캐릭터 시트 + 해당 레코드의 SFT 사용자 프롬프트
   - `chosen`  : 레코드의 정답 발화(리라이트/생성형은 `text`, 멀티턴은 첫 응답자 B 턴)
   - `rejected`: `avoid_examples` 항목 그대로
2. 합성 위반 오답 — 캐릭터 시트 100종의 `sample_line`을 일부러 망가뜨린 오답 4종(시트당 1개씩):
   - `wrong_addressing`: 유효 호칭(self_term/target_term)을 `forbidden_terms`로 바꿔 호칭 위반
   - `taboo_word`: `taboo_words` 중 세계관 금기어를 문장에 끼워 넣음
   - `modern_slang`: `taboo_words` 중 현대 슬랭을 문장에 끼워 넣음
   - `ending_mismatch`: 허용 종결어미를 `forbidden_endings`로 바꿈

출력 레코드 형식 (한 줄에 하나)
--------------------------------
`{"prompt", "chosen", "rejected", "rejection_type", "sheet_id", "split"}`

`--sheet-split train|eval_unseen|all`(기본 all)로 시트 스플릿을 거른다.
`--out PATH`가 없으면 `dist/dpo_train.jsonl`과 `dist/dpo_eval_unseen.jsonl`로 나누어 쓴다.
(레코드의 시트 배정은 export_sft.py의 `--with-sheet`와 동일한 결정적 해시 방식이다.)

사용:
    python3 scripts/export_dpo.py                       # dist/dpo_train.jsonl + dist/dpo_eval_unseen.jsonl
    python3 scripts/export_dpo.py --sheet-split train --out dist/dpo_train.jsonl
    python3 scripts/export_dpo.py --sheet-format json --out dist/dpo_all.jsonl --show 2
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

import export_sft as sft
import sheet_lib as sheetlib

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DEFAULT_OUT_DIR = ROOT / "dist"

SHEET_SPLIT_CHOICES: tuple[str, ...] = ("train", "eval_unseen", "all")
SHEET_FORMAT_CHOICES: tuple[str, ...] = ("text", "json")
REJECTION_TYPES: tuple[str, ...] = (
    "avoid_example",
    "wrong_addressing",
    "taboo_word",
    "modern_slang",
    "ending_mismatch",
)


def _first_assistant_text(track: str, rec: dict[str, Any]) -> str:
    if track == "multiturn":
        turns = rec.get("turns")
        if isinstance(turns, list):
            for turn in turns:
                if isinstance(turn, dict) and turn.get("speaker") == "B" and isinstance(turn.get("text"), str):
                    return turn["text"]
        return ""
    text = rec.get("text")
    return text if isinstance(text, str) else ""


def build_prompt(track: str, rec: dict[str, Any], sheet: dict[str, Any], sheet_format: str = "text") -> str:
    """DPO prompt: 캐릭터 시트 + 레코드의 태스크 컨텍스트."""
    block = sheetlib.render_sheet(sheet, sheet_format)
    messages = sft.record_messages(track, rec)
    if track == "multiturn":
        context = messages[0]["content"]
        first_user = messages[1]["content"] if len(messages) > 1 else ""
        return (
            block
            + "\n\n"
            + context
            + "\n\n[A] "
            + first_user
            + "\n→ [B]의 다음 응답을 캐릭터 시트 규칙에 맞게 이어서 써 주세요."
        )
    user_content = messages[1]["content"] if len(messages) > 1 else ""
    return block + "\n\n[요청]\n" + user_content


def synthetic_prompt(sheet: dict[str, Any], sheet_format: str = "text") -> str:
    block = sheetlib.render_sheet(sheet, sheet_format)
    rules = sheet.get("addressing_rules", {})
    request = (
        "[요청]\n"
        f"{sheet.get('name', '')}이(가) {sheet.get('relationship', '')} 관계에서 "
        f"{rules.get('target_term', '')}에게 건네는 대표 대사 한 문장을, "
        "캐릭터 시트의 호칭·종결어미·금기어 규칙을 지켜 써 주세요."
    )
    return block + "\n\n" + request


def _strip_trailing_punct(text: str) -> str:
    return text.rstrip(" .?!~…\"'“”‘’()[]")


def _inject_word(line: str, word: str) -> str:
    """문장 끝(종결어미)을 건드리지 않도록 첫 어절 뒤에 단어를 끼워 넣는다."""
    tokens = line.split(" ")
    if len(tokens) >= 2:
        return tokens[0] + " " + word + " " + " ".join(tokens[1:])
    return word + " " + line


def corrupt_wrong_addressing(sheet: dict[str, Any]) -> str:
    """호칭 실수: sample_line의 유효 호칭을 forbidden_terms[0]으로 바꾼다."""
    line = str(sheet["sample_line"])
    rules = sheet.get("addressing_rules", {})
    forbidden = [str(x) for x in rules.get("forbidden_terms", []) if x]
    if not forbidden:
        return line
    wrong = forbidden[0]
    target = str(rules.get("target_term", ""))
    self_term = str(rules.get("self_term", ""))
    if target and target in line:
        new_line = line.replace(target, wrong)
    elif self_term and self_term in line:
        new_line = line.replace(self_term, wrong)
    else:
        new_line = _inject_word(line, wrong)
    return new_line


def _pick_word(sheet: dict[str, Any], want_slang: bool) -> str | None:
    words = [str(x) for x in sheet.get("taboo_words", []) if isinstance(x, str)]
    for w in words:
        is_slang = w in sheetlib.MODERN_SLANG_LEXICON
        if is_slang == want_slang:
            return w
    return None


def corrupt_taboo_word(sheet: dict[str, Any]) -> str:
    """세계관 금기어를 문장에 끼워 넣는다(슬랭 제외)."""
    word = _pick_word(sheet, want_slang=False)
    line = str(sheet["sample_line"])
    return _inject_word(line, word) if word else line


def corrupt_modern_slang(sheet: dict[str, Any]) -> str:
    """현대 슬랭을 문장에 끼워 넣는다."""
    word = _pick_word(sheet, want_slang=True)
    line = str(sheet["sample_line"])
    return _inject_word(line, word) if word else line


def corrupt_ending_mismatch(sheet: dict[str, Any]) -> str:
    """허용 종결어미를 금지 종결어미로 바꾼다."""
    line = str(sheet["sample_line"])
    forbidden_endings = [str(x) for x in sheet.get("forbidden_endings", []) if x]
    allowed_endings = [str(x) for x in sheet.get("allowed_endings", []) if x]
    if not forbidden_endings:
        return line
    core = _strip_trailing_punct(line)
    matched = None
    for ending in sorted(allowed_endings, key=len, reverse=True):
        if ending and core.endswith(ending):
            matched = ending
            break
    if matched is None:
        return line
    new_core = core[: -len(matched)] + forbidden_endings[0]
    suffix = "?" if line.strip().endswith("?") else "."
    return new_core + suffix


def synthetic_pairs_for_sheet(
    sheet: dict[str, Any], sheet_format: str = "text"
) -> list[dict[str, str]]:
    """시트 1종에 대해 합성 위반 오답 4종의 DPO 페어를 만든다."""
    sid = str(sheet.get("sheet_id", ""))
    split = str(sheet.get("split", "train"))
    chosen = str(sheet.get("sample_line", ""))
    prompt = synthetic_prompt(sheet, sheet_format)
    corruptions = [
        ("wrong_addressing", corrupt_wrong_addressing(sheet)),
        ("taboo_word", corrupt_taboo_word(sheet)),
        ("modern_slang", corrupt_modern_slang(sheet)),
        ("ending_mismatch", corrupt_ending_mismatch(sheet)),
    ]
    pairs: list[dict[str, str]] = []
    for rtype, rejected in corruptions:
        if not rejected or rejected == chosen:
            continue
        pairs.append(
            {
                "prompt": prompt,
                "chosen": chosen,
                "rejected": rejected,
                "rejection_type": rtype,
                "sheet_id": sid,
                "split": split,
            }
        )
    return pairs


def build_synthetic_pairs(
    sheets: list[dict[str, Any]], sheet_format: str = "text"
) -> list[dict[str, str]]:
    pairs: list[dict[str, str]] = []
    for sheet in sheets:
        pairs.extend(synthetic_pairs_for_sheet(sheet, sheet_format))
    return pairs


def build_avoid_example_pairs(
    data_dir: Path = DATA_DIR,
    all_sheets: list[dict[str, Any]] | None = None,
    sheet_format: str = "text",
) -> list[dict[str, str]]:
    """기존 3트랙 10,000건의 모든 avoid_examples를 rejected로 승격한다."""
    if all_sheets is None:
        all_sheets = sheetlib.load_sheets(data_dir, split="all")
    pairs: list[dict[str, str]] = []
    for track in sft.ALL_TRACKS:
        for rec in sft.load_track_records(track, data_dir):
            sheet = sheetlib.assign_sheet_for_record(rec, track, all_sheets)
            if sheet is None:
                continue
            chosen = _first_assistant_text(track, rec)
            if not chosen:
                continue
            prompt = build_prompt(track, rec, sheet, sheet_format)
            sid = str(sheet.get("sheet_id", ""))
            split = str(sheet.get("split", "train"))
            avoid = rec.get("avoid_examples") or []
            for ex in avoid:
                if not isinstance(ex, str) or not ex.strip():
                    continue
                pairs.append(
                    {
                        "prompt": prompt,
                        "chosen": chosen,
                        "rejected": ex,
                        "rejection_type": "avoid_example",
                        "sheet_id": sid,
                        "split": split,
                    }
                )
    return pairs


def build_all_pairs(
    data_dir: Path = DATA_DIR,
    sheet_split: str = "all",
    sheet_format: str = "text",
    include_synthetic: bool = True,
    include_avoid: bool = True,
) -> list[dict[str, str]]:
    """전체(또는 스플릿 필터) DPO 페어를 만든다."""
    if sheet_split not in SHEET_SPLIT_CHOICES:
        raise ValueError(f"unknown sheet split: {sheet_split}")
    all_sheets = sheetlib.load_sheets(data_dir, split="all")
    pairs: list[dict[str, str]] = []
    if include_avoid:
        pairs.extend(build_avoid_example_pairs(data_dir, all_sheets, sheet_format))
    if include_synthetic:
        pairs.extend(build_synthetic_pairs(all_sheets, sheet_format))
    if sheet_split != "all":
        pairs = [p for p in pairs if p["split"] == sheet_split]
    return pairs


def write_jsonl(pairs: list[dict[str, str]], out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as f:
        for pair in pairs:
            f.write(json.dumps(pair, ensure_ascii=False, separators=(",", ":")) + "\n")


def summarize(pairs: list[dict[str, str]]) -> dict[str, Any]:
    by_type = Counter(p["rejection_type"] for p in pairs)
    by_split = Counter(p["split"] for p in pairs)
    return {
        "total": len(pairs),
        "by_rejection_type": {t: by_type.get(t, 0) for t in REJECTION_TYPES},
        "by_split": {s: by_split.get(s, 0) for s in sheetlib.SHEET_SPLITS},
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="ko-maltu-db DPO 선호도 페어 변환기 (v0.7.0)")
    ap.add_argument("--data-dir", type=Path, default=DATA_DIR)
    ap.add_argument("--out", type=Path, default=None, help="단일 출력 JSONL 경로")
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR, help="기본 출력 디렉터리 (기본: dist/)")
    ap.add_argument(
        "--sheet-split",
        choices=list(SHEET_SPLIT_CHOICES),
        default="all",
        help="사용할 시트 스플릿 (기본: all)",
    )
    ap.add_argument(
        "--sheet-format",
        choices=list(SHEET_FORMAT_CHOICES),
        default="text",
        help="prompt에 넣을 시트 렌더링 형식 (기본: text)",
    )
    ap.add_argument("--no-synthetic", action="store_true", help="합성 위반 오답 4종을 제외")
    ap.add_argument("--no-avoid", action="store_true", help="avoid_examples 승격 페어를 제외")
    ap.add_argument("--show", type=int, default=0, metavar="N", help="처음 N건 미리보기")
    args = ap.parse_args(argv)

    pairs = build_all_pairs(
        args.data_dir,
        sheet_split=args.sheet_split,
        sheet_format=args.sheet_format,
        include_synthetic=not args.no_synthetic,
        include_avoid=not args.no_avoid,
    )
    if not pairs:
        print("No DPO pairs generated.", file=sys.stderr)
        return 1

    if args.out:
        write_jsonl(pairs, args.out)
        outputs = [args.out]
    else:
        outputs = []
        if args.sheet_split in ("all", "train"):
            train_pairs = [p for p in pairs if p["split"] == "train"]
            path = args.out_dir / "dpo_train.jsonl"
            write_jsonl(train_pairs, path)
            outputs.append(path)
        if args.sheet_split in ("all", "eval_unseen"):
            eval_pairs = [p for p in pairs if p["split"] == "eval_unseen"]
            path = args.out_dir / "dpo_eval_unseen.jsonl"
            write_jsonl(eval_pairs, path)
            outputs.append(path)

    summary = summarize(pairs)
    print(f"Wrote {summary['total']:,} DPO pairs -> " + ", ".join(str(o) for o in outputs))
    print("  by rejection_type: " + ", ".join(f"{k}={v:,}" for k, v in summary["by_rejection_type"].items()))
    print("  by split: " + ", ".join(f"{k}={v:,}" for k, v in summary["by_split"].items()))
    if args.show > 0:
        for i, pair in enumerate(pairs[: args.show], start=1):
            print(f"\n=== pair {i} ===")
            print(json.dumps(pair, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
