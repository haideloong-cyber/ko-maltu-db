#!/usr/bin/env python3
"""data/ 아래 JSONL 전체를 Hugging Face Datasets 업로드용 단일 파일로 병합한다.

출력
- dist/ko_maltu_db.jsonl   : 모든 레코드를 병합한 단일 JSONL (현재 1,140건)
- dist/ko_maltu_db.parquet : PyArrow가 설치되어 있을 때만 함께 생성
- dist/README.md           : dataset_card/README.md 복사본 (HF Dataset Card)
- dist/SHA256SUMS          : dist 산출물 체크섬

사용:
    python3 scripts/export_hf.py
    python3 scripts/export_hf.py --no-parquet
    python3 scripts/export_hf.py --out-dir dist

업로드 예(별도로 Hugging Face 토큰/계정이 있을 때):
    huggingface-cli upload <hf-user>/ko-maltu-db dist . --repo-type dataset
    # 또는 python:
    # from datasets import load_dataset
    # ds = load_dataset("<hf-user>/ko-maltu-db")
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DEFAULT_OUT_DIR = ROOT / "dist"
CARD_SRC = ROOT / "dataset_card" / "README.md"

CANONICAL_ORDER = [
    "id",
    "group_id",
    "domain",
    "category",
    "situation",
    "channel",
    "relationship",
    "emotion",
    "style",
    "base_text",
    "text",
    "persona",
    "region",
    "avoid_examples",
    "reviewed_by_native",
    "source",
    "verified",
]

FIELD_DTYPES: list[tuple[str, str]] = [
    ("id", "string"),
    ("group_id", "string"),
    ("domain", "string"),
    ("category", "string"),
    ("situation", "string"),
    ("channel", "string"),
    ("relationship", "string"),
    ("emotion", "string"),
    ("style", "string"),
    ("base_text", "string"),
    ("text", "string"),
    ("persona", "string"),
    ("region", "string"),
    ("avoid_examples", "list<string>"),
    ("reviewed_by_native", "bool"),
    ("source", "string"),
    ("verified", "bool"),
]


def load_all(data_dir: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for path in sorted(data_dir.rglob("*.jsonl")):
        with path.open(encoding="utf-8") as f:
            for line_no, raw in enumerate(f, start=1):
                line = raw.strip()
                if not line:
                    continue
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError as e:
                    raise SystemExit(f"{path}:{line_no}: invalid JSON ({e})")
                ordered = {k: rec[k] for k in CANONICAL_ORDER if k in rec}
                ordered.update({k: v for k, v in rec.items() if k not in ordered})
                records.append(ordered)
    return records


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_jsonl(records: list[dict[str, Any]], path: Path) -> None:
    with path.open("w", encoding="utf-8") as f:
        for rec in records:
            f.write(json.dumps(rec, ensure_ascii=False, separators=(",", ":")) + "\n")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="ko-maltu-db Hugging Face 패키징 exporter")
    ap.add_argument("--data-dir", type=Path, default=DATA_DIR)
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    ap.add_argument("--no-parquet", action="store_true", help="PyArrow가 있어도 Parquet를 만들지 않음")
    args = ap.parse_args(argv)

    records = load_all(args.data_dir)
    if not records:
        print(f"No .jsonl files found under {args.data_dir}", file=sys.stderr)
        return 1

    out_dir: Path = args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    jsonl_path = out_dir / "ko_maltu_db.jsonl"
    write_jsonl(records, jsonl_path)

    outputs = [jsonl_path]

    parquet_path = out_dir / "ko_maltu_db.parquet"
    if args.no_parquet:
        print("Parquet: skipped (--no-parquet)")
    else:
        try:
            import pyarrow as pa  # type: ignore
            import pyarrow.parquet as pq  # type: ignore
        except ImportError:
            print("Parquet: skipped (pyarrow not installed; `pip install pyarrow` 후 다시 실행)")
        else:
            columns: dict[str, list[Any]] = {}
            for name, _ in FIELD_DTYPES:
                values = [r.get(name) for r in records]
                if all(v is None for v in values):
                    continue
                columns[name] = values
            table = pa.table(columns)
            pq.write_table(table, parquet_path)
            outputs.append(parquet_path)
            print(f"Parquet: wrote {parquet_path.name} (pyarrow {pa.__version__})")

    if CARD_SRC.exists():
        shutil.copyfile(CARD_SRC, out_dir / "README.md")
        outputs.append(out_dir / "README.md")
    else:
        print(f"WARNING: dataset card not found at {CARD_SRC}", file=sys.stderr)

    sums_path = out_dir / "SHA256SUMS"
    with sums_path.open("w", encoding="utf-8") as f:
        for path in outputs:
            f.write(f"{sha256_file(path)}  {path.name}\n")
    outputs.append(sums_path)

    groups = {r["group_id"] for r in records}
    styles = {r["style"] for r in records}
    print(
        f"Exported {len(records):,} records across {len(groups)} groups and {len(styles)} styles -> {jsonl_path}"
    )
    for domain, count in Counter(r["domain"] for r in records).most_common():
        print(f"  {domain:16s} {count}")
    print(f"JSONL sha256: {sha256_file(jsonl_path)}")
    print("")
    print("Hugging Face 사용 예:")
    print('  from datasets import load_dataset')
    print('  ds = load_dataset("haideloong-cyber/ko-maltu-db")  # 업로드 후')
    print(f'  # 로컬: ds = load_dataset("json", data_files="{jsonl_path.relative_to(ROOT)}")')
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
