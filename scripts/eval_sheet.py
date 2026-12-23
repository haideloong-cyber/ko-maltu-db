#!/usr/bin/env python3
"""ko-maltu-db v0.7.0 캐릭터 시트 자동 채점기 (표준 라이브러리만 사용).

학습 전후 비교용 4대 지표를 자동 채점한다.

1. 금기어 검출률 — `taboo_words` + `addressing_rules.forbidden_terms` 포함 비율 (목표 0.0%)
   (참고로 `taboo_words` 중 현대 슬랭 검출률도 따로 집계)
2. 종결어미 일치율 — 마지막 문장이 `allowed_endings`로 끝나고 `forbidden_endings`로 끝나지 않는 비율
3. 호칭 준수율 — `forbidden_terms` 미사용 + 유효 호칭(`self_term`/`target_term`) 1개 이상 사용 비율
4. 문장 길이 분포 — 평균·중앙값·p95·`max_sentence_chars` 초과율

사용:
    python3 scripts/eval_sheet.py --self-test
    python3 scripts/eval_sheet.py --self-test --json report.json
    python3 scripts/eval_sheet.py --predictions preds.jsonl
    python3 scripts/eval_sheet.py --predictions preds.jsonl --sheet-split eval_unseen --json report.json

예측 JSONL 형식(한 줄에 하나):
    {"sheet_id": "cs001", "text": "..."}
    {"id": "cs001", "pred": "..."}
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

import export_dpo as dpo
import export_sft as sft
import sheet_lib as sheetlib

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
SHEET_SPLIT_CHOICES: tuple[str, ...] = ("all", "train", "eval_unseen")


def _rate(part: int, total: int) -> float:
    return round(part / total * 100.0, 1) if total else 0.0


def _percentile(sorted_values: list[int], pct: float) -> int:
    if not sorted_values:
        return 0
    k = max(0, min(len(sorted_values) - 1, math.ceil(pct / 100.0 * len(sorted_values)) - 1))
    return sorted_values[k]


def evaluate_items(items: list[dict[str, str]], index: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """items: [{"sheet_id", "text"}] 를 시트 규칙에 비추어 채점한다."""
    total = len(items)
    taboo_detected = 0
    slang_detected = 0
    ending_ok = 0
    addressing_ok = 0
    over_max = 0
    any_violation = 0
    lengths: list[int] = []
    unmatched: list[str] = []
    violations: list[dict[str, Any]] = []

    for item in items:
        sid = item.get("sheet_id", "")
        sheet = index.get(sid)
        if sheet is None:
            unmatched.append(sid)
            continue
        text = item.get("text", "")
        a = sheetlib.analyze_text(sheet, text)
        lengths.append(a["length"])
        if a["taboo_detected"]:
            taboo_detected += 1
        if a["slang_detected"]:
            slang_detected += 1
        if a["ending_ok"]:
            ending_ok += 1
        if a["addressing_ok"]:
            addressing_ok += 1
        if a["over_max"]:
            over_max += 1
        if a["any_violation"]:
            any_violation += 1
            violations.append(
                {
                    "sheet_id": sid,
                    "text": a["text"],
                    "taboo_hits": a["taboo_hits"],
                    "forbidden_term_hits": a["forbidden_term_hits"],
                    "slang_hits": a["slang_hits"],
                    "forbidden_ending_hits": a["forbidden_ending_hits"],
                    "allowed_ending_matched": a["allowed_ending_matched"],
                    "addressing_ok": a["addressing_ok"],
                    "over_max": a["over_max"],
                    "length": a["length"],
                    "max_sentence_chars": a["max_sentence_chars"],
                }
            )

    matched = total - len(unmatched)
    sorted_lengths = sorted(lengths)
    mean_len = round(sum(sorted_lengths) / len(sorted_lengths), 1) if sorted_lengths else 0.0
    median_len = (
        float(sorted_lengths[len(sorted_lengths) // 2])
        if len(sorted_lengths) % 2 == 1
        else round((sorted_lengths[len(sorted_lengths) // 2 - 1] + sorted_lengths[len(sorted_lengths) // 2]) / 2.0, 1)
        if sorted_lengths
        else 0.0
    )
    return {
        "total": total,
        "matched": matched,
        "unmatched": len(unmatched),
        "unmatched_ids": unmatched[:20],
        "taboo_detection": {
            "detected": taboo_detected,
            "total": matched,
            "rate_pct": _rate(taboo_detected, matched),
        },
        "slang_detection": {
            "detected": slang_detected,
            "total": matched,
            "rate_pct": _rate(slang_detected, matched),
        },
        "ending_match": {
            "passed": ending_ok,
            "total": matched,
            "rate_pct": _rate(ending_ok, matched),
        },
        "addressing_compliance": {
            "passed": addressing_ok,
            "total": matched,
            "rate_pct": _rate(addressing_ok, matched),
        },
        "length": {
            "mean": mean_len,
            "median": median_len,
            "p95": _percentile(sorted_lengths, 95),
            "over_max": over_max,
            "over_max_rate_pct": _rate(over_max, matched),
        },
        "any_violation": {
            "count": any_violation,
            "total": matched,
            "rate_pct": _rate(any_violation, matched),
        },
        "violations": violations,
    }


def format_report(report: dict[str, Any], title: str = "ko-maltu-db 캐릭터 시트 채점") -> str:
    lines: list[str] = []
    add = lines.append
    add(f"## {title}")
    add("")
    add(f"- 표본: {report['matched']:,}/{report['total']:,} (미매칭 {report['unmatched']:,})")
    t = report["taboo_detection"]
    add(f"- **금기어 검출률**: {t['rate_pct']:.1f}% ({t['detected']:,}/{t['total']:,}) — 목표 0.0%")
    add(f"  - 현대 슬랭 검출률: {report['slang_detection']['rate_pct']:.1f}% ({report['slang_detection']['detected']:,}/{report['slang_detection']['total']:,})")
    e = report["ending_match"]
    add(f"- **종결어미 일치율**: {e['rate_pct']:.1f}% ({e['passed']:,}/{e['total']:,})")
    a = report["addressing_compliance"]
    add(f"- **호칭 준수율**: {a['rate_pct']:.1f}% ({a['passed']:,}/{a['total']:,})")
    l = report["length"]
    add(
        f"- **문장 길이 분포**: 평균 {l['mean']}자 · 중앙값 {l['median']}자 · p95 {l['p95']}자 · "
        f"`max_sentence_chars` 초과율 {l['over_max_rate_pct']:.1f}% ({l['over_max']:,}/{e['total']:,})"
    )
    add(f"- 전체 위반(任一) 비율: {report['any_violation']['rate_pct']:.1f}% ({report['any_violation']['count']:,}/{report['any_violation']['total']:,})")
    if report["unmatched_ids"]:
        add(f"- 미매칭 sheet_id: {', '.join(report['unmatched_ids'])}")
    return "\n".join(lines)


def format_comparison(rows: list[dict[str, Any]]) -> str:
    lines = [
        "## 캐릭터 시트 채점 비교 (chosen vs rejected)",
        "",
        "| 구분 | 표본 | 금기어 검출률 | 슬랭 검출률 | 종결어미 일치율 | 호칭 준수율 | 길이 초과율 | 평균 길이 | p95 길이 |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in rows:
        r = row["report"]
        lines.append(
            f"| {row['label']} | {r['matched']:,} | {r['taboo_detection']['rate_pct']:.1f}% | "
            f"{r['slang_detection']['rate_pct']:.1f}% | {r['ending_match']['rate_pct']:.1f}% | "
            f"{r['addressing_compliance']['rate_pct']:.1f}% | {r['length']['over_max_rate_pct']:.1f}% | "
            f"{r['length']['mean']}자 | {r['length']['p95']}자 |"
        )
    return "\n".join(lines)


def load_predictions(path: Path) -> list[dict[str, str]]:
    items: list[dict[str, str]] = []
    with path.open(encoding="utf-8") as f:
        for line_no, raw in enumerate(f, start=1):
            line = raw.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError as e:
                raise SystemExit(f"{path}:{line_no}: invalid JSON ({e})")
            if not isinstance(obj, dict):
                raise SystemExit(f"{path}:{line_no}: prediction must be a JSON object")
            sid = obj.get("sheet_id", obj.get("id"))
            text = obj.get("text", obj.get("pred"))
            if not isinstance(sid, str) or not isinstance(text, str):
                raise SystemExit(
                    f"{path}:{line_no}: prediction must have string 'sheet_id'(or 'id') and string 'text'(or 'pred')"
                )
            items.append({"sheet_id": sid, "text": text})
    return items


def _sample_avoid_rejected(
    data_dir: Path, all_sheets: list[dict[str, Any]], limit: int = 300
) -> list[dict[str, str]]:
    """실제 avoid_examples중 표본을 뽑아 (sheet_id, rejected) 목록으로 돌려준다."""
    items: list[dict[str, str]] = []
    for track in sft.ALL_TRACKS:
        for rec in sft.load_track_records(track, data_dir):
            if len(items) >= limit:
                return items
            sheet = sheetlib.assign_sheet_for_record(rec, track, all_sheets)
            if sheet is None:
                continue
            avoid = rec.get("avoid_examples") or []
            if avoid and isinstance(avoid[0], str):
                items.append({"sheet_id": str(sheet["sheet_id"]), "text": avoid[0]})
    return items


def run_self_test(data_dir: Path = DATA_DIR) -> tuple[int, dict[str, Any]]:
    sheets = sheetlib.load_sheets(data_dir, split="all")
    if not sheets:
        print("self-test: no character sheets found", file=sys.stderr)
        return 1, {}
    index = sheetlib.sheet_index(sheets)

    # chosen: 100종 시트의 sample_line (시트 규칙을 완벽히 지킨 정답)
    chosen_items = [
        {"sheet_id": str(s["sheet_id"]), "text": str(s["sample_line"])} for s in sheets
    ]
    chosen_report = evaluate_items(chosen_items, index)

    # rejected: 시트 기반 합성 위반 오답 4종 (export_dpo.py와 동일 생성기)
    synthetic = dpo.build_synthetic_pairs(sheets, sheet_format="text")
    by_type: dict[str, list[dict[str, str]]] = {t: [] for t in dpo.REJECTION_TYPES[1:]}
    for pair in synthetic:
        by_type[pair["rejection_type"]].append({"sheet_id": pair["sheet_id"], "text": pair["rejected"]})
    rejected_reports = {t: evaluate_items(items, index) for t, items in by_type.items()}

    # 참고: 실제 데이터의 avoid_examples 표본
    avoid_items = _sample_avoid_rejected(data_dir, sheets, limit=300)
    avoid_report = evaluate_items(avoid_items, index)

    rows = [{"label": "chosen (100종 sample_line)", "report": chosen_report}]
    for t in dpo.REJECTION_TYPES[1:]:
        rows.append({"label": f"rejected · {t}", "report": rejected_reports[t]})
    rows.append({"label": "rejected · avoid_example (표본 300)", "report": avoid_report})

    print(format_comparison(rows))
    print("")
    print(format_report(chosen_report, "chosen (시트 sample_line 100종)"))
    print("")

    checks: dict[str, bool] = {
        "chosen 금기어 검출률 0.0%": chosen_report["taboo_detection"]["rate_pct"] == 0.0,
        "chosen 종결어미 일치율 100.0%": chosen_report["ending_match"]["rate_pct"] == 100.0,
        "chosen 호칭 준수율 100.0%": chosen_report["addressing_compliance"]["rate_pct"] == 100.0,
        "chosen 길이 초과율 0.0%": chosen_report["length"]["over_max_rate_pct"] == 0.0,
        "rejected wrong_addressing 호칭 준수율 0.0% (전부 검출)": rejected_reports["wrong_addressing"]["addressing_compliance"]["rate_pct"] == 0.0,
        "rejected taboo_word 금기어 검출률 100.0%": rejected_reports["taboo_word"]["taboo_detection"]["rate_pct"] == 100.0,
        "rejected modern_slang 슬랭 검출률 100.0%": rejected_reports["modern_slang"]["slang_detection"]["rate_pct"] == 100.0,
        "rejected ending_mismatch 종결어미 일치율 0.0% (전부 검출)": rejected_reports["ending_mismatch"]["ending_match"]["rate_pct"] == 0.0,
        "rejected avoid_example 표본 위반 검출률 70.0% 이상": avoid_report["any_violation"]["rate_pct"] >= 70.0,
    }
    print("[self-test checks]")
    for name, ok in checks.items():
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}")
    all_ok = all(checks.values())
    print("")
    print("SELF-TEST PASS" if all_ok else "SELF-TEST FAIL")

    report = {
        "self_test": True,
        "rows": [
            {"label": row["label"], "report": {k: v for k, v in row["report"].items() if k != "violations"}}
            for row in rows
        ],
        "chosen": {k: v for k, v in chosen_report.items() if k != "violations"},
        "rejected_by_type": {
            t: {k: v for k, v in rep.items() if k != "violations"} for t, rep in rejected_reports.items()
        },
        "rejected_avoid_example_sample": {k: v for k, v in avoid_report.items() if k != "violations"},
        "checks": checks,
        "all_passed": all_ok,
    }
    return (0 if all_ok else 1), report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="ko-maltu-db v0.7.0 캐릭터 시트 자동 채점기")
    ap.add_argument("--self-test", action="store_true", help="chosen(sample_line) vs rejected(DPO 오답) 자체 검증")
    ap.add_argument("--predictions", type=Path, help="예측 JSONL ({\"sheet_id\", \"text\"})")
    ap.add_argument("--sheet-split", choices=list(SHEET_SPLIT_CHOICES), default="all")
    ap.add_argument("--data-dir", type=Path, default=DATA_DIR)
    ap.add_argument("--json", type=Path, metavar="PATH", help="채점 결과 JSON 저장")
    ap.add_argument("--show-violations", type=int, default=0, metavar="N")
    args = ap.parse_args(argv)

    if args.self_test:
        rc, report = run_self_test(args.data_dir)
        if args.json and report:
            args.json.parent.mkdir(parents=True, exist_ok=True)
            args.json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(f"\nWrote {args.json}", file=sys.stderr)
        return rc

    if not args.predictions:
        ap.error("--predictions is required unless --self-test is given")

    sheets = sheetlib.load_sheets(args.data_dir, split=args.sheet_split)
    if not sheets:
        print(f"No character sheets found under {args.data_dir}", file=sys.stderr)
        return 1
    index = sheetlib.sheet_index(sheets)
    items = load_predictions(args.predictions)
    report = evaluate_items(items, index)
    print(format_report(report))

    if args.show_violations > 0:
        print("")
        print(f"### 위반 예시 (최대 {args.show_violations}건)")
        for v in report["violations"][: args.show_violations]:
            reasons: list[str] = []
            if v["taboo_hits"]:
                reasons.append(f"taboo={v['taboo_hits']}")
            if v["forbidden_term_hits"]:
                reasons.append(f"forbidden_terms={v['forbidden_term_hits']}")
            if not v["addressing_ok"]:
                reasons.append("호칭 위반")
            if v["forbidden_ending_hits"]:
                reasons.append(f"forbidden_ending={v['forbidden_ending_hits']}")
            if not v["allowed_ending_matched"]:
                reasons.append("허용 종결어미 불일치")
            if v["over_max"]:
                reasons.append(f"길이 {v['length']}>{v['max_sentence_chars']}")
            print(f"- `{v['sheet_id']}` [{'; '.join(reasons)}]: {v['text']}")

    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"\nWrote {args.json}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
