#!/usr/bin/env python3
"""ko-maltu-db v1.6.0 (Cycle 9) 전수 감사 도구 — 상황 인지 taboo fallback(장면 4/5·문장 확장) · 과인 확장 · DPO 첫 글자/첫 어절 · avoid 선두/첫 글자 · 승계 스캐너.

표준 라이브러리만 사용. 데이터를 수정하지 않고 읽기만 하며, JSON 요약을 표준출력하거나
--json PATH 로 저장한다. v1.5.9 스캐너를 승계하고 v1.6.0의 새 지표를 더한다.

  - `scan_taboo_fallback_variety`: 한국어 fallback 문장 추출을 장면 인지 문장(v1.5.9)까지 확장하고
    상황 인지 fallback 쌍 수·문장 종수·장면 커버리지를 센다.
  - `scan_wrong_addressing_vocatives`: wrong_addressing 호명 접두(first token = 금지 호칭)의 호칭 종류 분포.
  - `scan_avoid_tail_caps`: avoid_examples 마지막 14자 끝말의 전역(≤40)·파일 내(≤10) 최대 반복.

  python3 scripts/audit_v1_6_0.py
  python3 scripts/audit_v1_6_0.py --json eval/audit_v1_6_0_summary.json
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
import audit_v1_5_8 as A8  # noqa: E402
import audit_v1_5_9 as A9  # noqa: E402
import export_dpo as _DPO  # noqa: E402

VERSION = "v1.6.0"
TAIL_LEN = 14
TAIL_CAP = 40


def _sheet_pools(word: str, sheet: dict[str, Any] | None) -> list[str]:
    """taboo fallback 후보 문장 풀(v1.6.0: 장면 인지 풀을 일반 풀보다 먼저 — `학교에 드래곤이 났다.`처럼
    일반 문장(`드래곤이 났다.`)을 부분문자열로 품는 장면 문장이 일반 문장으로 오분류되지 않게 한다)."""
    if word == "과인":
        return list(_DPO._GWOIN_SUFFIX_TEMPLATES) + [x.strip() for x in _DPO._GWOIN_PREFIX_TEMPLATES]
    pools: list[str] = []
    if sheet is not None:
        pools += list(_DPO._taboo_scene_clauses(word, sheet))
    pools += list(_DPO._taboo_clauses(word))
    return pools


def _extract_inserted_sentence(chosen: str, rejected: str, word: str, sheet: dict[str, Any] | None) -> str | None:
    c = chosen.rstrip()
    r = rejected.strip()
    if r.startswith(c) and len(r) > len(c):
        return r[len(c):].strip()
    if r.endswith(c) and len(r) > len(c):
        return r[: len(r) - len(c)].strip()
    for cl in _sheet_pools(word, sheet):
        if cl and cl in rejected and cl not in chosen:
            return cl
    return None


def scan_taboo_fallback_variety(pairs: list[dict[str, Any]], sheets: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """v1.5.9: taboo_word 문맥 fallback 문장 다양화 + 상황 인지 fallback 지표."""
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
        "scene_aware_pairs": 0,
        "scene_aware_distinct": 0,
        "scene_aware_top5": [],
        "scene_pairs_by_scene": {},
        "scene_coverage_sheets": 0,
        "scene_share_pct": 0.0,
        "gwoin_fallback_pairs": 0,
        "gwoin_distinct": 0,
        "gwoin_max_repeat": 0,
        "scene_eligible_sheets": 0,
        "scene_eligible_covered_sheets": 0,
    }
    sent: collections.Counter[str] = collections.Counter()
    app: collections.Counter[str] = collections.Counter()
    pre: collections.Counter[str] = collections.Counter()
    scene_sent: collections.Counter[str] = collections.Counter()
    scene_pairs: collections.Counter[str] = collections.Counter()
    scene_sheets: set[str] = set()
    gwoin_sent: collections.Counter[str] = collections.Counter()
    eligible_sheets: set[str] = set()
    eligible_covered: set[str] = set()
    for p in pairs:
        if p.get("rejection_type") != "taboo_word":
            continue
        out["taboo_pairs"] += 1
        chosen = str(p.get("chosen", ""))
        rejected = str(p.get("rejected", ""))
        if rejected.startswith(A8.GWOIN_LEGACY_PREFIX) or rejected.rstrip().endswith(A8.GWOIN_LEGACY_PREFIX):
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
        ins = _extract_inserted_sentence(chosen, rejected, word or "", sheet)
        if ins is None:
            out["unmatched_fallback"] += 1
            continue
        out["fallback_pairs"] += 1
        sent[ins] += 1
        if word == "과인":
            out["gwoin_fallback_pairs"] += 1
            gwoin_sent[ins] += 1
        else:
            eligible_sheets.add(str(p.get("sheet_id")))
        cr, rr = chosen.rstrip(), rejected.strip()
        if rr.startswith(cr):
            out["append_pairs"] += 1
            app[rr[len(cr):].strip()] += 1
        elif rr.endswith(cr):
            out["prepend_pairs"] += 1
            pre[rr[: len(rr) - len(cr)].strip()] += 1
        scene = _DPO.detect_taboo_scene(sheet) if sheet else "동네"
        scene_pool = set(_DPO._taboo_scene_clauses(word or "", sheet)) if sheet else set()
        if ins in scene_pool:
            out["scene_aware_pairs"] += 1
            scene_sent[ins] += 1
            scene_pairs[scene] += 1
            scene_sheets.add(str(p.get("sheet_id")))
            eligible_covered.add(str(p.get("sheet_id")))
    out["distinct_sentences"] = len(sent)
    out["max_repeat"] = sent.most_common(1)[0][1] if sent else 0
    out["top5"] = [[s, n] for s, n in sent.most_common(5)]
    out["append_distinct"] = len(app)
    out["prepend_distinct"] = len(pre)
    out["scene_aware_distinct"] = len(scene_sent)
    out["scene_aware_top5"] = [[s, n] for s, n in scene_sent.most_common(5)]
    out["scene_pairs_by_scene"] = dict(scene_pairs.most_common())
    out["scene_coverage_sheets"] = len(scene_sheets)
    out["scene_share_pct"] = round(out["scene_aware_pairs"] / max(1, out["fallback_pairs"]) * 100.0, 1)
    out["gwoin_distinct"] = len(gwoin_sent)
    out["gwoin_max_repeat"] = gwoin_sent.most_common(1)[0][1] if gwoin_sent else 0
    out["scene_eligible_sheets"] = len(eligible_sheets)
    out["scene_eligible_covered_sheets"] = len(eligible_sheets & eligible_covered)
    return out


def scan_wrong_addressing_vocatives(pairs: list[dict[str, Any]], sheets: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """v1.5.9: wrong_addressing 호명 접두(first token=금지 호칭)의 호칭 종류 분포."""
    head: collections.Counter[str] = collections.Counter()
    allv: collections.Counter[str] = collections.Counter()
    head_pairs = 0
    for p in pairs:
        if p.get("rejection_type") != "wrong_addressing":
            continue
        sheet = sheets.get(p.get("sheet_id"))
        if not sheet:
            continue
        forb = [str(x) for x in sheet.get("addressing_rules", {}).get("forbidden_terms", [])]
        chosen, rejected = str(p.get("chosen", "")), str(p.get("rejected", ""))
        first = rejected.split()[0].rstrip(",") if rejected.split() else ""
        if first in forb and not chosen.startswith(first + ","):
            head[first] += 1
            head_pairs += 1
        used = [f for f in forb if f in rejected and f not in chosen]
        if used:
            allv[used[0]] += 1
    h_total = sum(head.values())
    return {
        "head_pairs": head_pairs,
        "head_top10": head.most_common(10),
        "head_kinds": len(head),
        "head_top1_share": round(head.most_common(1)[0][1] / max(1, h_total), 4) if h_total else 0.0,
        "all_top10": allv.most_common(10),
        "all_kinds": len(allv),
    }


def scan_avoid_tail_caps(records: list[dict[str, Any]], data_dir: Path = DATA_DIR) -> dict[str, Any]:
    """v1.5.9: avoid_examples 마지막 14자 끝말 반복 상한 확인(전역 ≤40 · 파일 내 ≤10)."""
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
        "tail_cap": TAIL_CAP,
        "over_cap": sum(1 for c in tail_global.values() if c > TAIL_CAP),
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
        summary["wrong_addressing_vocative"] = scan_wrong_addressing_vocatives(pairs, sheets)
    return summary


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="ko-maltu-db v1.6.0 Cycle 9 전수 감사 스캐너")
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
    wv = summary.get("wrong_addressing_vocative", {})
    print(
        f"records={summary['records']} job_template_leaks={summary['job_template_leaks']['count']} "
        f"generative_responder_role={summary['generative_responder_role']['count']} "
        f"avoid(0.9+={summary['avoid']['pairs_ge_threshold']}, uniq={summary['avoid']['avoid_unique']}/20,476, "
        f"top1={summary['avoid']['first_word_top1_share']}, tail_max={tc['max_repeat']}, "
        f"tail_over_cap={tc['over_cap']}, tail_per_file_max={tc['per_file_max']}) "
        f"dpo(pairs={summary['dpo'].get('pairs')}, top1w={summary['dpo'].get('first_word_top1_share')}, "
        f"top1c={summary['dpo'].get('first_char_top1_share')}) "
        f"taboo_fallback(pairs={v['fallback_pairs']}, distinct={v['distinct_sentences']}, "
        f"max_repeat={v['max_repeat']}, scene_pairs={v['scene_aware_pairs']}, scene_share={v['scene_share_pct']}%, "
        f"scene_distinct={v['scene_aware_distinct']}, scene_cover={v['scene_eligible_covered_sheets']}/{v['scene_eligible_sheets']}, "
        f"gwoin={v['gwoin_fallback_pairs']}/{v['gwoin_distinct']}/{v['gwoin_max_repeat']}) "
        f"vocative(head_pairs={wv.get('head_pairs')}, head_kinds={wv.get('head_kinds')}, top={wv.get('head_top10', [])[:2]})"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
