#!/usr/bin/env python3
"""ko-maltu-db v1.5.1 사람 검수 108건 골든 회귀 스냅샷 빌더.

`eval/human_golden_candidates_styles_108.csv`(승인 108/108)와 정규 데이터(`data/`)를
대조해 `data/human_regression/golden_108_v1.5.1.jsonl`을 결정적으로 만든다.
108건은 36개 말투 × 3건(rewrite 1 + generative 2)이며, 각 레코드의 `text`는
정규 데이터의 현재 `text`와 정확히 일치한다. `provenance: "human"` 108건 전체에 대한
회귀 기준선 역할을 한다(정규 데이터 10,866건·39개 파일 카운트와는 분리).

사용:
    python3 scripts/build_human_golden_regression.py          # 생성/갱신
    python3 scripts/build_human_golden_regression.py --check  # 기존 산출물과 일치 확인
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
EVAL_DIR = ROOT / "eval"
SHEET_CSV = EVAL_DIR / "human_golden_candidates_styles_108.csv"
OUT_PATH = DATA_DIR / "human_regression" / "golden_108_v1.5.1.jsonl"


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def load_data_index(data_dir: Path = DATA_DIR) -> dict[str, dict[str, Any]]:
    idx: dict[str, dict[str, Any]] = {}
    for sub in ("seed", "personas", "generative"):
        d = data_dir / sub
        if not d.exists():
            continue
        for path in sorted(d.glob("*.jsonl")):
            for rec in _load_jsonl(path):
                rid = rec.get("id")
                if isinstance(rid, str):
                    idx[rid] = rec
    return idx


def load_sheet(path: Path = SHEET_CSV) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return [dict(r) for r in csv.DictReader(f)]


def build_records(data_dir: Path = DATA_DIR, sheet: Path = SHEET_CSV) -> list[dict[str, Any]]:
    idx = load_data_index(data_dir)
    rows = load_sheet(sheet)
    records: list[dict[str, Any]] = []
    for i, row in enumerate(rows, start=1):
        rid = row["record_id"]
        rec = idx[rid]
        if rec.get("provenance") != "human":
            raise ValueError(f"{rid}: provenance is not human in data ({rec.get('provenance')!r})")
        if rec.get("reviewed_by_native") is not True:
            raise ValueError(f"{rid}: reviewed_by_native is not true in data")
        if rec.get("style") != row["style"]:
            raise ValueError(f"{rid}: style mismatch ({rec.get('style')!r} != {row['style']!r})")
        if rec.get("channel") != row["channel"]:
            raise ValueError(f"{rid}: channel mismatch ({rec.get('channel')!r} != {row['channel']!r})")
        if rec.get("domain") != row["domain"]:
            raise ValueError(f"{rid}: domain mismatch ({rec.get('domain')!r} != {row['domain']!r})")
        if rec.get("situation") != row["situation"]:
            raise ValueError(f"{rid}: situation mismatch")
        status = "edited" if (row.get("edited_text") or "").strip() else "approved"
        out: dict[str, Any] = {
            "id": f"hg{i:03d}",
            "record_type": "human_golden",
            "source_record_id": rid,
            "track": row["track"],
            "style": rec["style"],
            "domain": rec["domain"],
            "channel": rec["channel"],
            "situation": rec["situation"],
            "text": rec["text"],
            "provenance": "human",
            "reviewed_by_native": True,
            "review_status": status,
            "reviewer": row.get("reviewer") or "human_kimjaehyeon",
            "verified": True,
        }
        note = (row.get("review_notes") or "").strip()
        if note:
            out["note"] = note
        records.append(out)
    return records


def render_jsonl(records: list[dict[str, Any]]) -> str:
    return "\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in records) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="사람 검수 108건 골든 회귀 스냅샷 빌더")
    ap.add_argument("--check", action="store_true", help="파일을 쓰지 않고 기존 산출물과 일치하는지만 확인")
    ap.add_argument("--data-dir", type=Path, default=DATA_DIR)
    ap.add_argument("--sheet", type=Path, default=SHEET_CSV)
    ap.add_argument("--out", type=Path, default=OUT_PATH)
    args = ap.parse_args(argv)
    records = build_records(args.data_dir, args.sheet)
    text = render_jsonl(records)
    if args.check:
        cur = args.out.read_text(encoding="utf-8") if args.out.exists() else None
        if cur != text:
            print(f"MISMATCH: {args.out} is out of date", file=sys.stderr)
            return 1
        print(f"OK: {args.out.name} matches ({len(records)} records)")
        return 0
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(text, encoding="utf-8")
    styles = sorted({r["style"] for r in records})
    print(
        f"wrote {args.out} ({len(records)} records · styles {len(styles)} · "
        f"rewrite {sum(1 for r in records if r['track'] == 'rewrite')} · "
        f"generative {sum(1 for r in records if r['track'] == 'generative')} · "
        f"edited {sum(1 for r in records if r['review_status'] == 'edited')})"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
