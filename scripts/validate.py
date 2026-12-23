#!/usr/bin/env python3
"""Validate ko-maltu-db JSONL files against schema/maltu.schema.json."""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCHEMA_PATH = ROOT / "schema" / "maltu.schema.json"
DATA_DIR = ROOT / "data"


def load_schema() -> dict:
    with SCHEMA_PATH.open(encoding="utf-8") as f:
        return json.load(f)


def validate_record(rec: dict, schema: dict, path: Path, line_no: int) -> list[str]:
    errors: list[str] = []
    if not isinstance(rec, dict):
        return [f"{path}:{line_no}: record must be a JSON object"]

    props = schema["properties"]
    required = schema["required"]
    for key in required:
        if key not in rec:
            errors.append(f"{path}:{line_no}: missing required field '{key}'")

    if schema.get("additionalProperties") is False:
        extra = set(rec.keys()) - set(props.keys())
        if extra:
            errors.append(f"{path}:{line_no}: unexpected field(s): {sorted(extra)}")

    for key, val in rec.items():
        if key not in props:
            continue
        spec = props[key]
        t = spec.get("type")
        if t == "string":
            if not isinstance(val, str):
                errors.append(f"{path}:{line_no}: '{key}' must be string")
                continue
            if "minLength" in spec and len(val.strip()) < spec["minLength"]:
                errors.append(f"{path}:{line_no}: '{key}' is too short")
            if "enum" in spec and val not in spec["enum"]:
                errors.append(f"{path}:{line_no}: '{key}' invalid value '{val}'")
        elif t == "boolean" and not isinstance(val, bool):
            errors.append(f"{path}:{line_no}: '{key}' must be boolean")
        elif t == "array":
            if not isinstance(val, list) or not all(isinstance(x, str) for x in val):
                errors.append(f"{path}:{line_no}: '{key}' must be array of strings")

    return errors


def main() -> int:
    schema = load_schema()
    files = sorted(DATA_DIR.rglob("*.jsonl"))
    if not files:
        print("No .jsonl files found under data/", file=sys.stderr)
        return 1

    seen_ids: set[str] = set()
    errors: list[str] = []
    style_counts: Counter[str] = Counter()
    group_counts: Counter[str] = Counter()
    total = 0

    for path in files:
        with path.open(encoding="utf-8") as f:
            for line_no, raw in enumerate(f, start=1):
                line = raw.strip()
                if not line:
                    continue
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError as e:
                    errors.append(f"{path}:{line_no}: invalid JSON ({e})")
                    continue

                total += 1
                errors.extend(validate_record(rec, schema, path, line_no))
                rec_id = rec.get("id")
                if isinstance(rec_id, str):
                    if rec_id in seen_ids:
                        errors.append(f"{path}:{line_no}: duplicate id '{rec_id}'")
                    seen_ids.add(rec_id)
                if isinstance(rec.get("style"), str):
                    style_counts[rec["style"]] += 1
                if isinstance(rec.get("group_id"), str):
                    group_counts[rec["group_id"]] += 1

    if errors:
        print(f"FAILED with {len(errors)} error(s):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print(f"OK: {total} records across {len(files)} file(s), {len(group_counts)} group(s), {len(style_counts)} style(s)")
    for style, count in style_counts.most_common():
        print(f"  {style:22s} {count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
