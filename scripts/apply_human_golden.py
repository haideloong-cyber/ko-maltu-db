#!/usr/bin/env python3
"""v1.0.1 사람이 검수·승인한 골든 후보에만 provenance: "human" 을 반영한다.

원칙
----
- `approved` 열(또는 JSONL의 `approved` 필드)이 **명시적으로 참**(`TRUE`/`true`/`1`/`yes`/`y`/
  `t`/`승인`/`approved`/`ok`, 대소문자·공백 무시)인 행만 처리한다.
  빈칸·`false`·`0`·`no` 등은 승인되지 않은 것으로 보고 절대 건드리지 않는다.
- 승인된 행이 하나도 없으면 아무 파일도 쓰지 않고 종료 코드 2로 끝난다.
- 승인된 행에 오류가 하나라도 있으면(없는 id, 승인 전 검증 실패 등) **아무것도 쓰지 않고**
  종료 코드 1로 끝난다(부분 반영 금지).
- `edited_text`가 비어 있지 않으면 해당 레코드의 `text`를 그 값으로 바꾼 뒤
  `provenance = "human"`, `reviewed_by_native = true`를 설정한다.
- `edited_text`가 비어 있으면 기존 `text`를 사람이 확인했다는 전제로 provenance만 바꾼다.
- 이 스크립트는 rewrite(`data/seed/`, `data/personas/`)와 generative(`data/generative/`)
  레코드만 지원한다(최상위 `text` 필드). 멀티턴(`turns`) 레코드는 오류로 거부한다.
- 기본 동작은 실제 반영이며, `--dry-run`은 계획만 출력하고 파일을 쓰지 않는다.
- 반영 후 `data/SHA256SUMS`의 해당 파일 해시를 자동 갱신한다(`--no-update-sha256`으로 끔).

사용:
    python3 scripts/apply_human_golden.py --input eval/human_golden_candidates_styles_108.csv --dry-run
    python3 scripts/apply_human_golden.py --input eval/human_golden_candidates_styles_108.csv
    python3 scripts/apply_human_golden.py --input reviewed.jsonl --dry-run
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATA_DIR = ROOT / "data"
TRUTHY = {"true", "1", "yes", "y", "t", "승인", "approved", "ok", "ㅇ"}


def parse_approved(value: Any) -> bool:
    """명시적 승인 값만 True로 인정한다."""
    if isinstance(value, bool):
        return value
    if value is None:
        return False
    return str(value).strip().lower() in TRUTHY


def _row_is_blank(row: dict[str, Any]) -> bool:
    return all(not str(v).strip() for v in row.values() if v is not None)


def load_review_rows(path: Path) -> list[tuple[int, dict[str, Any]]]:
    """CSV(UTF-8 BOM 허용) 또는 JSONL을 (행 번호, dict) 목록으로 읽는다."""
    suffix = path.suffix.lower()
    rows: list[tuple[int, dict[str, Any]]] = []
    if suffix == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            if reader.fieldnames is None:
                raise ValueError(f"{path}: CSV 헤더가 없습니다")
            for line_no, row in enumerate(reader, start=2):
                if row is None or _row_is_blank(row):
                    continue
                rows.append((line_no, dict(row)))
        return rows
    if suffix in (".jsonl", ".ndjson"):
        with path.open(encoding="utf-8") as f:
            for line_no, raw in enumerate(f, start=1):
                line = raw.strip()
                if not line:
                    continue
                try:
                    obj = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise ValueError(f"{path}:{line_no}: invalid JSON ({exc})")
                if not isinstance(obj, dict):
                    raise ValueError(f"{path}:{line_no}: JSON object expected")
                rows.append((line_no, obj))
        return rows
    if suffix == ".json":
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, list):
            raise ValueError(f"{path}: JSON array expected")
        for idx, obj in enumerate(data, start=1):
            if not isinstance(obj, dict):
                raise ValueError(f"{path}: item {idx}: JSON object expected")
            rows.append((idx, obj))
        return rows
    raise ValueError(f"{path}: unsupported input extension {suffix} (use .csv, .jsonl, or .json)")


def index_records(data_dir: Path) -> dict[str, tuple[Path, int, dict[str, Any]]]:
    """data_dir 아래 모든 JSONL에서 최상위 `id` 기준 인덱스를 만든다."""
    index: dict[str, tuple[Path, int, dict[str, Any]]] = {}
    for path in sorted(data_dir.rglob("*.jsonl")):
        with path.open(encoding="utf-8") as f:
            for line_no, raw in enumerate(f, start=1):
                line = raw.strip()
                if not line:
                    continue
                rec = json.loads(line)
                rid = rec.get("id") if isinstance(rec, dict) else None
                if isinstance(rid, str) and rid:
                    index[rid] = (path, line_no, rec)
    return index


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def update_sha256sums(sha_path: Path, changed_paths: list[Path]) -> list[str]:
    """SHA256SUMS에서 변경된 파일의 해시만 갱신하고 갱신된 상대 경로 목록을 돌려준다."""
    if not sha_path.exists():
        return []
    lines = sha_path.read_text(encoding="utf-8").splitlines()
    rel_to_digest = {}
    for p in changed_paths:
        try:
            rel = p.resolve().relative_to(ROOT.resolve()).as_posix()
        except ValueError:
            rel = p.as_posix()
        rel_to_digest[rel] = sha256_file(p)
    found = set()
    out_lines: list[str] = []
    for line in lines:
        stripped = line.strip()
        if not stripped:
            out_lines.append(line)
            continue
        parts = stripped.split(None, 1)
        if len(parts) != 2:
            out_lines.append(line)
            continue
        rel = parts[1].lstrip("*").strip()
        if rel in rel_to_digest:
            out_lines.append(f"{rel_to_digest[rel]}  {rel}")
            found.add(rel)
        else:
            out_lines.append(line)
    for rel in sorted(set(rel_to_digest) - found):
        out_lines.append(f"{rel_to_digest[rel]}  {rel}")
    sha_path.write_text("\n".join(out_lines) + "\n", encoding="utf-8")
    return sorted(rel_to_digest)


def _norm_id(row: dict[str, Any]) -> str:
    value = row.get("record_id", row.get("id", ""))
    return str(value).strip() if value is not None else ""


def plan_changes(
    rows: list[tuple[int, dict[str, Any]]],
    index: dict[str, tuple[Path, int, dict[str, Any]]],
) -> tuple[list[dict[str, Any]], int, list[str], int]:
    """승인된 행을 검증하고 변경 계획을 만든다.

    Returns: (plans, approved_count, errors, skipped_unapproved)
    """
    plans: list[dict[str, Any]] = []
    errors: list[str] = []
    skipped = 0
    seen_ids: dict[str, int] = {}
    approved_count = 0
    for line_no, row in rows:
        if not parse_approved(row.get("approved")):
            skipped += 1
            continue
        approved_count += 1
        rid = _norm_id(row)
        if not rid:
            errors.append(f"line {line_no}: approved row has no record_id")
            continue
        if rid in seen_ids:
            errors.append(f"line {line_no}: duplicate approved record_id {rid!r} (first at line {seen_ids[rid]})")
            continue
        seen_ids[rid] = line_no
        if rid not in index:
            errors.append(f"line {line_no}: record_id {rid!r} not found under data/")
            continue
        path, rec_line, rec = index[rid]
        if "text" not in rec:
            errors.append(
                f"line {line_no}: record {rid!r} has no top-level 'text' field "
                "(multiturn/sheet records are not supported by this sheet)"
            )
            continue
        edited_raw = row.get("edited_text", "")
        if edited_raw is None:
            edited_raw = ""
        edited = str(edited_raw).strip()
        new_text: str | None = None
        if edited:
            if len(edited) < 2:
                errors.append(f"line {line_no}: record {rid!r} edited_text is too short ({len(edited)} chars)")
                continue
            if "base_text" in rec and edited == rec.get("base_text"):
                errors.append(
                    f"line {line_no}: record {rid!r} edited_text equals base_text (rewrite records must differ)"
                )
                continue
            if edited != rec.get("text"):
                new_text = edited
        already = (
            rec.get("provenance") == "human"
            and rec.get("reviewed_by_native") is True
            and new_text is None
        )
        plans.append(
            {
                "line": line_no,
                "record_id": rid,
                "path": path,
                "rec_line": rec_line,
                "rec": rec,
                "new_text": new_text,
                "already_human": already,
            }
        )
    return plans, approved_count, errors, skipped


def apply_plans(plans: list[dict[str, Any]]) -> list[Path]:
    """변경 계획을 파일에 반영하고 갱신된 파일 목록을 돌려준다."""
    by_path: dict[Path, dict[int, dict[str, Any]]] = {}
    for plan in plans:
        if plan["already_human"]:
            continue
        by_path.setdefault(plan["path"], {})[plan["rec_line"]] = plan
    changed_paths: list[Path] = []
    for path, line_plans in by_path.items():
        original_lines = path.read_text(encoding="utf-8").splitlines()
        for line_no, plan in line_plans.items():
            rec = dict(plan["rec"])
            if plan["new_text"] is not None:
                rec["text"] = plan["new_text"]
            rec["provenance"] = "human"
            rec["reviewed_by_native"] = True
            # 원본 데이터와 같은 compact JSON 직렬화(ensure_ascii=False)를 유지한다.
            original_lines[line_no - 1] = json.dumps(rec, ensure_ascii=False, separators=(",", ":"))
        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_text("\n".join(original_lines) + "\n", encoding="utf-8")
        tmp.replace(path)
        changed_paths.append(path)
    return changed_paths


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="승인된 인간 골든 후보에만 provenance: human / reviewed_by_native: true 반영"
    )
    ap.add_argument("--input", "-i", type=Path, required=True, help="검수 결과 CSV/JSONL/JSON 경로")
    ap.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    ap.add_argument("--sha256", type=Path, default=None, help="SHA256SUMS 경로(기본: <data-dir>/SHA256SUMS)")
    ap.add_argument("--dry-run", action="store_true", help="파일을 쓰지 않고 반영 계획만 출력")
    ap.add_argument("--no-update-sha256", action="store_true", help="SHA256SUMS 자동 갱신 비활성화")
    args = ap.parse_args(argv)

    input_path: Path = args.input
    if not input_path.exists():
        print(f"ERROR: input not found: {input_path}", file=sys.stderr)
        return 1
    data_dir: Path = args.data_dir
    sha_path: Path = args.sha256 if args.sha256 is not None else data_dir / "SHA256SUMS"

    try:
        rows = load_review_rows(input_path)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    index = index_records(data_dir)
    plans, approved_count, errors, skipped = plan_changes(rows, index)

    if errors:
        print(f"ERROR: {len(errors)} problem(s) in approved rows — nothing was written:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    if approved_count == 0:
        print(
            f"REFUSED: no explicitly approved rows found in {input_path} "
            f"(rows read: {len(rows)}, unapproved: {skipped}). "
            "`approved` 열에 TRUE/1/yes/승인을 직접 표시한 행만 반영합니다.",
            file=sys.stderr,
        )
        return 2

    to_change = [p for p in plans if not p["already_human"]]
    already = [p for p in plans if p["already_human"]]
    edited = [p for p in to_change if p["new_text"] is not None]

    prefix = "[DRY-RUN] " if args.dry_run else ""
    print(
        f"{prefix}approved rows: {approved_count} · to change: {len(to_change)} "
        f"(text edited: {len(edited)}) · already human: {len(already)} · skipped unapproved: {skipped}"
    )
    for plan in plans:
        status = "already-human" if plan["already_human"] else ("mark+edit" if plan["new_text"] is not None else "mark")
        print(f"  {prefix}{status}: {plan['record_id']} ({plan['path'].name}:{plan['rec_line']})")
        if plan["new_text"] is not None:
            print(f"    old: {plan['rec'].get('text', '')}")
            print(f"    new: {plan['new_text']}")

    if args.dry_run:
        print(f"{prefix}no files written")
        return 0

    # 기본 SHA256SUMS 경로가 data-dir 밖일 때도 올바르게 갱신되도록 경로를 맞춘다.
    changed_paths = apply_plans(to_change)
    if changed_paths and not args.no_update_sha256:
        updated = update_sha256sums(sha_path, changed_paths)
        print(f"Updated SHA256SUMS: {sha_path} ({len(updated)} file(s))")
    elif changed_paths and args.no_update_sha256:
        print("SHA256SUMS: skipped (--no-update-sha256)")

    print(f"Done: {len(changed_paths)} file(s) updated, {len(to_change)} record(s) marked human.")
    print("Next: python3 scripts/validate.py && python3 -m unittest discover -s tests")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
