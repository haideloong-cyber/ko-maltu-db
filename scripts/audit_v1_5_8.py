#!/usr/bin/env python3
"""ko-maltu-db v1.5.8 (Cycle 7) 전수 감사 도구 — 금기어 문맥 fallback 다양화 + avoid 14자 끝말 캡 + 승계 스캐너.

표준 라이브러리만 사용. 데이터를 수정하지 않고 읽기만 하며, JSON 요약을 표준출력하거나
--json PATH 로 저장한다. v1.5.7 스캐너(호환 슬롯 · Track C/F · 직업 템플릿 누수 · avoid 0.9+)를
승계하고 v1.5.8의 새 지표 두 가지를 더한다.

  - `scan_taboo_fallback_variety`: taboo_word 문맥 fallback 문장 종수·최대 반복·앞/뒤 배치,
    `과인이 이리 말하노라.` 접두 잔존(0)을 확인한다.
  - `scan_avoid_tail_caps`: avoid_examples 마지막 14자 끝말의 전역·파일 내 최대 반복을 확인한다.

  python3 scripts/audit_v1_5_8.py
  python3 scripts/audit_v1_5_8.py --json eval/audit_v1_5_8_summary.json
"""
from __future__ import annotations

import argparse
import collections
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DIST_DIR = ROOT / "dist"
sys.path.insert(0, str(ROOT / "scripts"))
import audit_v1_5_7 as A7  # noqa: E402
import export_dpo as _DPO  # noqa: E402

VERSION = "v1.5.8"
TAIL_LEN = 14
GWOIN_LEGACY_PREFIX = "과인이 이리 말하노라."


def _all_taboo_clauses() -> set[str]:
    out: set[str] = set()
    for clauses in _DPO._TABOO_CLAUSE_TEMPLATES.values():
        out.update(clauses)
    return out


def _extract_inserted_sentence(chosen: str, rejected: str, word: str) -> str | None:
    """taboo_word fallback 쌍에서 끼워 넣은 문맥 문장을 꺼낸다."""
    c = chosen.rstrip()
    r = rejected.strip()
    if r.startswith(c) and len(r) > len(c):
        return r[len(c):].strip()
    if r.endswith(c) and len(r) > len(c):
        return r[: len(r) - len(c)].strip()
    pools = list(_DPO._taboo_clauses(word))
    if word == "과인":
        pools = list(_DPO._GWOIN_SUFFIX_TEMPLATES) + [x.strip() for x in _DPO._GWOIN_PREFIX_TEMPLATES]
    for cl in pools:
        if cl and cl in rejected and cl not in chosen:
            return cl
    return None


def scan_taboo_fallback_variety(pairs: list[dict[str, Any]], sheets: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """v1.5.8: taboo_word 문맥 fallback 문장 다양화 지표."""
    out: dict[str, Any] = {
        "taboo_pairs": 0,
        "slot_substitution": 0,
        "gwoin_pronoun": 0,
        "ending_variant": 0,
        "fallback_pairs": 0,
        "distinct_sentences": 0,
        "max_repeat": 0,
        "top5": [],
        "append_pairs": 0,
        "append_distinct": 0,
        "prepend_pairs": 0,
        "prepend_distinct": 0,
        "gwoin_consolas_prefix_legacy": 0,
        "unmatched_fallback": 0,
    }
    sent: collections.Counter[str] = collections.Counter()
    app: collections.Counter[str] = collections.Counter()
    pre: collections.Counter[str] = collections.Counter()
    for p in pairs:
        if p.get("rejection_type") != "taboo_word":
            continue
        out["taboo_pairs"] += 1
        chosen = str(p.get("chosen", ""))
        rejected = str(p.get("rejected", ""))
        if rejected.startswith(GWOIN_LEGACY_PREFIX) or rejected.rstrip().endswith(GWOIN_LEGACY_PREFIX):
            out["gwoin_consolas_prefix_legacy"] += 1
        sheet = sheets.get(p.get("sheet_id"))
        word = _DPO._pick_word(sheet, want_slang=False, line=chosen) if sheet else None
        c, r = chosen.split(), rejected.split()
        if len(c) == len(r):
            diff = [(a, b) for a, b in zip(c, r) if a != b]
            if len(diff) == 1:
                if "과인" in diff[0][1]:
                    out["gwoin_pronoun"] += 1
                else:
                    out["slot_substitution"] += 1
                continue
        if word in _DPO._ENDING_TABOO_CLAUSES:
            out["ending_variant"] += 1
            continue
        ins = _extract_inserted_sentence(chosen, rejected, word or "")
        if ins is None:
            out["unmatched_fallback"] += 1
            continue
        out["fallback_pairs"] += 1
        sent[ins] += 1
        cr, rr = chosen.rstrip(), rejected.strip()
        if rr.startswith(cr):
            out["append_pairs"] += 1
            app[rr[len(cr):].strip()] += 1
        elif rr.endswith(cr):
            out["prepend_pairs"] += 1
            pre[rr[: len(rr) - len(cr)].strip()] += 1
    out["distinct_sentences"] = len(sent)
    out["max_repeat"] = sent.most_common(1)[0][1] if sent else 0
    out["top5"] = [[s, n] for s, n in sent.most_common(5)]
    out["append_distinct"] = len(app)
    out["prepend_distinct"] = len(pre)
    return out


def scan_avoid_tail_caps(records: list[dict[str, Any]], data_dir: Path = DATA_DIR) -> dict[str, Any]:
    """v1.5.8: avoid_examples 마지막 14자 끝말 반복 상한 확인(전역·파일 내)."""
    tail_global: collections.Counter[str] = collections.Counter()
    tail_file: dict[str, collections.Counter[str]] = collections.defaultdict(collections.Counter)
    for path in sorted(data_dir.rglob("*.jsonl")):
        rel = path.relative_to(data_dir)
        if rel.parts and rel.parts[0] in ("sheets", "human_regression"):
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            rec = json.loads(line)
            for a in rec.get("avoid_examples") or []:
                if isinstance(a, str) and len(a) >= TAIL_LEN:
                    tail_global[a[-TAIL_LEN:]] += 1
                    tail_file[path.name][a[-TAIL_LEN:]] += 1
    per_file_max = max((c for cc in tail_file.values() for c in cc.values()), default=0)
    return {
        "tail_len": TAIL_LEN,
        "distinct_tails": len(tail_global),
        "max_repeat": max(tail_global.values(), default=0),
        "over_50": sum(1 for c in tail_global.values() if c > 50),
        "per_file_max": per_file_max,
        "top5": [[t, c] for t, c in tail_global.most_common(5)],
    }


def build_summary(data_dir: Path = DATA_DIR, dpo_path: Path | None = None) -> dict[str, Any]:
    records = A7.load_records(data_dir)
    sheets = A7.load_sheets(data_dir)
    dpo_path = dpo_path or (DIST_DIR / "dpo_train_balanced.jsonl")
    summary: dict[str, Any] = {
        "version": VERSION,
        "records": len(records),
        "generative_responder_role": A7.scan_responder_role_generative(records, include_items=False),
        "job_template_leaks": A7.scan_job_template_leaks(records),
        "track_c": A7.scan_track_c(records),
        "track_f": A7.scan_track_f(records, sheets),
        "avoid": A7.scan_avoid_similarity(records),
        "avoid_tail_caps": scan_avoid_tail_caps(records, data_dir),
        "dpo": A7.scan_dpo_metrics(dpo_path),
    }
    if dpo_path.exists():
        pairs = [json.loads(line) for line in dpo_path.read_text(encoding="utf-8").splitlines() if line.strip()]
        summary["dpo_sheet_quality"] = A7.scan_dpo_sheet_quality(pairs, sheets)
        summary["taboo_slot_quality"] = A7.scan_taboo_slot_quality(pairs, sheets)
        summary["taboo_fallback_variety"] = scan_taboo_fallback_variety(pairs, sheets)
    return summary


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="ko-maltu-db v1.5.8 Cycle 7 전수 감사 스캐너")
    ap.add_argument("--data-dir", type=Path, default=DATA_DIR)
    ap.add_argument("--dpo", type=Path, default=DIST_DIR / "dpo_train_balanced.jsonl")
    ap.add_argument("--json", type=Path, default=None)
    args = ap.parse_args(argv)
    summary = build_summary(args.data_dir, args.dpo)
    text = json.dumps(summary, ensure_ascii=False, indent=1)
    if args.json:
        args.json.write_text(text + "\n", encoding="utf-8")
        print(f"wrote {args.json}")
    v = summary["taboo_fallback_variety"]
    tc = summary["avoid_tail_caps"]
    print(
        f"records={summary['records']} job_template_leaks={summary['job_template_leaks']['count']} "
        f"generative_responder_role={summary['generative_responder_role']['count']} "
        f"avoid(0.9+={summary['avoid']['pairs_ge_threshold']}, uniq={summary['avoid']['avoid_unique']}/20,476, "
        f"top1={summary['avoid']['first_word_top1_share']}, tail_max={tc['max_repeat']}, "
        f"tail_per_file_max={tc['per_file_max']}) "
        f"dpo(pairs={summary['dpo'].get('pairs')}, top1w={summary['dpo'].get('first_word_top1_share')}, "
        f"top1c={summary['dpo'].get('first_char_top1_share')}) "
        f"taboo_fallback(pairs={v['fallback_pairs']}, distinct={v['distinct_sentences']}, "
        f"max_repeat={v['max_repeat']}, legacy_gwoin={v['gwoin_consolas_prefix_legacy']})"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
