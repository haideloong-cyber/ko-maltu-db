#!/usr/bin/env python3
"""ko-maltu-db v1.0.0 마이그레이션: 모든 레코드·캐릭터 시트에 `provenance` 필드를 추가한다.

v1.0.0에서 `provenance` enum(`human`, `synthetic_edited`, `synthetic_raw`)이
4개 스키마(maltu·generative·multiturn·character_sheet)의 필수 필드로 추가되었습니다.

태깅 기준(정직한 기록)
---------------------
- `human`            : 사람이 외부 생성 모델 없이 처음부터 직접 작성한 레코드 (현재 0건)
- `synthetic_edited` : AI가 초안을 생성한 뒤 파이프라인 검수·수정(스키마 검증, 중복 제거,
                       번역투·규칙 기반 교정, avoid_examples 작성, QA 통과)을 거쳐 채택 (현재 전부)
- `synthetic_raw`    : AI 생성 원문을 수정 없이 그대로 수록 (현재 0건, 향후 원문 수록용)

`reviewed_by_native`(원어민·구어 사용자 검수 여부)는 provenance와 별개 필드로 유지합니다.

사용:
    python3 scripts/migrate_v1_0_0.py --check   # 변경 예정 현황만 확인
    python3 scripts/migrate_v1_0_0.py           # 적용 (idempotent)
    python3 scripts/migrate_v1_0_0.py --data-dir data --default synthetic_edited
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
PROVENANCE_VALUES: tuple[str, ...] = ("human", "synthetic_edited", "synthetic_raw")
DEFAULT_PROVENANCE = "synthetic_edited"
TRACK_DIRS: tuple[str, ...] = ("seed", "personas", "generative", "multiturn", "sheets")


def iter_data_files(data_dir: Path) -> list[Path]:
    files: list[Path] = []
    for sub in TRACK_DIRS:
        d = data_dir / sub
        if d.exists():
            files.extend(sorted(d.rglob("*.jsonl")))
    return files


def migrate_file(path: Path, default: str, apply: bool) -> tuple[int, int, Counter]:
    """한 JSONL 파일을 처리한다. Returns: (total, changed, provenance_counts)."""
    lines = path.read_text(encoding="utf-8").splitlines()
    out_lines: list[str] = []
    total = 0
    changed = 0
    counts: Counter = Counter()
    for line_no, raw in enumerate(lines, start=1):
        if not raw.strip():
            continue
        try:
            rec: dict[str, Any] = json.loads(raw)
        except json.JSONDecodeError as e:
            raise SystemExit(f"{path}:{line_no}: invalid JSON ({e})")
        if not isinstance(rec, dict):
            raise SystemExit(f"{path}:{line_no}: record must be a JSON object")
        total += 1
        if "provenance" not in rec:
            changed += 1
            if apply:
                rec["provenance"] = default
            counts[default] += 1
        else:
            counts[str(rec["provenance"])] += 1
        out_lines.append(json.dumps(rec, ensure_ascii=False, separators=(",", ":")))
    if apply and changed:
        path.write_text("\n".join(out_lines) + "\n", encoding="utf-8")
    return total, changed, counts


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="ko-maltu-db v1.0.0 provenance 마이그레이션")
    ap.add_argument("--data-dir", type=Path, default=DATA_DIR)
    ap.add_argument("--default", choices=list(PROVENANCE_VALUES), default=DEFAULT_PROVENANCE)
    ap.add_argument("--check", action="store_true", help="파일을 쓰지 않고 변경 예정 현황만 출력")
    args = ap.parse_args(argv)

    files = iter_data_files(args.data_dir)
    if not files:
        print(f"No JSONL files found under {args.data_dir}", file=sys.stderr)
        return 1

    grand_total = 0
    grand_changed = 0
    grand_counts: Counter = Counter()
    for path in files:
        total, changed, counts = migrate_file(path, args.default, apply=not args.check)
        grand_total += total
        grand_changed += changed
        grand_counts.update(counts)
        rel = path.relative_to(args.data_dir.parent) if args.data_dir.parent in path.parents else path
        print(f"  {rel}: total={total} changed={changed} provenance={dict(counts)}")

    verb = "would change" if args.check else "changed"
    print("")
    print(
        f"{'CHECK' if args.check else 'DONE'}: {len(files)} file(s), {grand_total} record(s), "
        f"{grand_changed} {verb} -> provenance={dict(grand_counts)}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
