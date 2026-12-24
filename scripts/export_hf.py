#!/usr/bin/env python3
"""ko-maltu-db를 Hugging Face Datasets 업로드용 패키지로 내보낸다 (v0.7.0, 3트랙 + 캐릭터 시트).

출력
- dist/ko_maltu_db.jsonl   : 트랙 A 리라이트 레코드 병합본 (2,800건)
- dist/native_ko_v1.jsonl  : 트랙 B 생성형 데이터 병합본 (1,800건, native_ko*.jsonl)
- dist/conversations_v1.jsonl : 트랙 C 멀티턴 대화 병합본 (400대화)
- dist/ko_maltu_db.parquet : PyArrow가 설치되어 있을 때만 함께 생성(리라이트 병합본)
- dist/README.md           : dataset_card/README.md 복사본 (HF Dataset Card)
- dist/SHA256SUMS          : dist 산출물 체크섬

사용:
    python3 scripts/export_hf.py
    python3 scripts/export_hf.py --no-parquet
    python3 scripts/export_hf.py --out-dir dist

업로드 예(별도로 Hugging Face 토큰/계정이 있을 때):
    huggingface-cli upload <hf-user>/ko-maltu-db dist . --repo-type dataset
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

import export_sft as sft

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DEFAULT_OUT_DIR = ROOT / "dist"
CARD_SRC = ROOT / "dataset_card" / "README.md"

# 리라이트 트랙(트랙 A)만 dist/ko_maltu_db.jsonl로 병합한다.
REWRITE_DIRS = ("seed", "personas")
# 다른 트랙은 해당 디렉터리의 모든 JSONL을 하나로 병합해 dist/에 내보낸다.
# (트랙 B: native_ko*.jsonl → native_ko_v1.jsonl, 트랙 C: conversations*.jsonl → conversations_v1.jsonl)
EXTRA_TRACK_FILES = (
    ("generative", "native_ko_v1.jsonl"),
    ("multiturn", "conversations_v1.jsonl"),
)
# v0.7.0 캐릭터 시트 100종(80/20)은 data/sheets/의 두 파일을 그대로 복사한다.
SHEET_FILENAMES = (
    "virtual_sheets_train.jsonl",
    "virtual_sheets_eval_unseen.jsonl",
)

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
    "provenance",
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
    ("provenance", "string"),
]


def _load_jsonl(path: Path, ordered: bool) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    with path.open(encoding="utf-8") as f:
        for line_no, raw in enumerate(f, start=1):
            line = raw.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError as e:
                raise SystemExit(f"{path}:{line_no}: invalid JSON ({e})")
            if ordered:
                obj = {k: rec[k] for k in CANONICAL_ORDER if k in rec}
                obj.update({k: v for k, v in rec.items() if k not in obj})
                rec = obj
            records.append(rec)
    return records


def _provenance_ok(rec: dict[str, Any], provenances: set[str] | None) -> bool:
    return provenances is None or rec.get("provenance") in provenances


def load_rewrite(data_dir: Path, provenances: set[str] | None = None) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for name in REWRITE_DIRS:
        d = data_dir / name
        if not d.exists():
            continue
        for path in sorted(d.rglob("*.jsonl")):
            records.extend(
                rec for rec in _load_jsonl(path, ordered=True) if _provenance_ok(rec, provenances)
            )
    return records


def load_extra(
    data_dir: Path, track: str, filename: str, provenances: set[str] | None = None
) -> list[dict[str, Any]]:
    """트랙 B·C의 모든 JSONL 샤드를 병합해 반환한다.

    (v0.4.0까지는 단일 파일 복사였으나, v0.5.0부터 배치 샤드가 추가되어
    디렉터리의 모든 *.jsonl을 정렬 순서대로 병합한다.)
    """
    track_dir = data_dir / track
    if not track_dir.exists():
        return []
    records: list[dict[str, Any]] = []
    for path in sorted(track_dir.glob("*.jsonl")):
        # v1.1.0: 긴 호흡 시나리오는 별도 트랙(D)으로, 기존 트랙 C 병합본에는 섞지 않는다.
        if track == "multiturn" and path.name.startswith("long_horizon"):
            continue
        records.extend(
            rec for rec in _load_jsonl(path, ordered=False) if _provenance_ok(rec, provenances)
        )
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
    ap = argparse.ArgumentParser(description="ko-maltu-db Hugging Face 패키징 exporter (v0.5.0 3트랙)")
    ap.add_argument("--data-dir", type=Path, default=DATA_DIR)
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    ap.add_argument("--no-parquet", action="store_true", help="PyArrow가 있어도 Parquet를 만들지 않음")
    ap.add_argument(
        "--provenance",
        type=sft.parse_provenance,
        default=None,
        metavar="LIST",
        help="v1.0.0: provenance 필터. 쉼표 구분(human,synthetic_edited,synthetic_raw) 또는 all",
    )
    args = ap.parse_args(argv)
    provenances = args.provenance

    records = load_rewrite(args.data_dir, provenances)
    if not records:
        print(f"No rewrite .jsonl files found under {args.data_dir}", file=sys.stderr)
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

    # 트랙 B·C 파일 복사
    extra_summary: list[str] = []
    for track, filename in EXTRA_TRACK_FILES:
        extra_records = load_extra(args.data_dir, track, filename, provenances)
        if not extra_records:
            print(f"WARNING: missing track files under {args.data_dir / track}", file=sys.stderr)
            continue
        dst = out_dir / filename
        write_jsonl(extra_records, dst)
        outputs.append(dst)
        extra_summary.append(f"{track}={len(extra_records)}")
    if extra_summary:
        print("Extra track files: " + ", ".join(extra_summary))

    # v0.7.0 캐릭터 시트 파일 복사 (provenance 필터가 있으면 필터해 다시 쓰기)
    sheet_summary: list[str] = []
    for filename in SHEET_FILENAMES:
        src = args.data_dir / "sheets" / filename
        if not src.exists():
            print(f"WARNING: missing sheet file {src}", file=sys.stderr)
            continue
        dst = out_dir / filename
        if provenances is None:
            shutil.copyfile(src, dst)
            sheet_count = sum(1 for line in src.open(encoding='utf-8') if line.strip())
        else:
            sheet_records = [
                rec
                for rec in _load_jsonl(src, ordered=False)
                if _provenance_ok(rec, provenances)
            ]
            write_jsonl(sheet_records, dst)
            sheet_count = len(sheet_records)
        outputs.append(dst)
        sheet_summary.append(f"{filename}={sheet_count}")
    if sheet_summary:
        print("Sheet files: " + ", ".join(sheet_summary))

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
        f"Exported {len(records):,} rewrite records across {len(groups)} groups and {len(styles)} styles -> {jsonl_path}"
    )
    for domain, count in Counter(r["domain"] for r in records).most_common():
        print(f"  {domain:16s} {count}")
    print(f"JSONL sha256: {sha256_file(jsonl_path)}")
    prov_counts = Counter(r.get("provenance", "(미기재)") for r in records)
    print("Provenance (rewrite): " + ", ".join(f"{k}={v}" for k, v in sorted(prov_counts.items())))
    print("")
    print("Hugging Face 사용 예:")
    print('  from datasets import load_dataset')
    print('  ds = load_dataset("haideloong-cyber/ko-maltu-db")  # 업로드 후')
    try:
        shown_jsonl = jsonl_path.relative_to(ROOT)
    except ValueError:
        shown_jsonl = jsonl_path
    print(f'  # 로컬: ds = load_dataset("json", data_files="{shown_jsonl}")')
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
