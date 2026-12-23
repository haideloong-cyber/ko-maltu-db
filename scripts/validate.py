#!/usr/bin/env python3
"""ko-maltu-db JSONL 데이터를 schema/maltu.schema.json 기준으로 엄격 검증한다.

검증 범위
---------
1. 스키마 검증: `schema/maltu.schema.json`에 쓰인 keyword를 모두 실제로 검사한다.
   - type / required / properties / additionalProperties
   - enum / minLength / maxLength / pattern
   - items(type·minLength·maxLength·enum·pattern) / minItems / maxItems / uniqueItems
   조용히 무시되는 keyword가 없고, 모르는 keyword가 스키마에 있으면 경고한다.
2. 레코드 규칙
   - `id == f"{group_id}_{style}"`
   - `base_text != text` (병렬 변환 예시이므로 원문과 결과가 같으면 안 됨)
3. 데이터셋 전체 규칙
   - 중복 `id`, 중복 `(group_id, style)`, 중복 `text` 금지
   - 같은 `group_id` 안에서 `domain`·`category`가 모두 같아야 함
   - 같은 `group_id` 안에서 `situation`·`base_text`가 같아야 함
     * 예외: RESPONDER_EXCEPTION_GROUPS 5개 그룹은 고객 발화와 응대자(customer_support)
       발화가 한 그룹에 짝지어져 있어 situation/base_text가 양쪽에서 다를 수 있다.
       (s0005 가게 영업 확인, s0022 환불 요청, s0023 불량 교환·환불,
        s0026 식당 예약 문의, s0027 배송 문의)
       예외 그룹에서도 domain·category는 동일해야 한다.
   - 같은 `group_id` 안에서 `relationship`(화자 관계)은 달라도 된다(의도된 설계, 검증 대상 아님).
     `personas/`(p0001~p0024)처럼 화자 페르소나·아키타입(할머니·상인·택시기사·왕·선비 등)
     성격에 따라 동일 group_id 안에서도 관계 설정이 달라지며(예: 손주/단골 손님/신하),
     `seed/`에서도 말투·화자에 따라 관계가 달라질 수 있다(예: polite_neutral='지인',
     casual_friend='친한 친구'). domain·category·situation·base_text 일관성만 엄격히 검증한다.

성공 시 통계를 출력하고, 환경변수 GITHUB_STEP_SUMMARY가 설정되어 있으면 같은 내용을
마크다운으로 append한다. 실패 시 0이 아닌 종료 코드로 끝난다.
"""

from __future__ import annotations

import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable

ROOT = Path(__file__).resolve().parent.parent
SCHEMA_PATH = ROOT / "schema" / "maltu.schema.json"
DATA_DIR = ROOT / "data"

# 고객→응대자(customer_support) 쌍이 한 group_id 안에 함께 들어 있는 예외 그룹.
# 이 그룹들만 situation/base_text가 레코드마다 달라도 허용한다. domain/category는 항상 동일해야 한다.
RESPONDER_EXCEPTION_GROUPS: frozenset[str] = frozenset(
    {"s0005", "s0022", "s0023", "s0026", "s0027"}
)

# validate.py가 실제로 검사하는 JSON Schema keyword. 스키마에 이 밖의 검증 keyword가 있으면 경고.
SUPPORTED_KEYWORDS: frozenset[str] = frozenset(
    {
        "$schema",
        "$id",
        "title",
        "description",
        "type",
        "required",
        "properties",
        "additionalProperties",
        "enum",
        "minLength",
        "maxLength",
        "pattern",
        "items",
        "minItems",
        "maxItems",
        "uniqueItems",
    }
)


def load_schema(path: Path | None = None) -> dict:
    with (path or SCHEMA_PATH).open(encoding="utf-8") as f:
        return json.load(f)


def _check_type(value: Any, expected: str) -> bool:
    if expected == "string":
        return isinstance(value, str)
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "array":
        return isinstance(value, list)
    if expected == "object":
        return isinstance(value, dict)
    if expected == "null":
        return value is None
    raise ValueError(f"unsupported schema type: {expected}")


def _json_equal(a: Any, b: Any) -> bool:
    """JSON Schema의 deep equality (True와 1을 구분한다)."""
    if isinstance(a, bool) != isinstance(b, bool):
        return False
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_json_equal(x, y) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_json_equal(a[k], b[k]) for k in a)
    return a == b


def validate_value(value: Any, spec: dict, label: str, errors: list[str]) -> None:
    """지원하는 스키마 keyword를 모두 적용해 하나의 값을 검증한다."""
    t = spec.get("type")
    if t is not None:
        types = t if isinstance(t, list) else [t]
        if not any(_check_type(value, one) for one in types):
            errors.append(f"{label}: must be {' or '.join(types)}, got {type(value).__name__}")
            return

    if "enum" in spec and not any(_json_equal(value, e) for e in spec["enum"]):
        shown = value if isinstance(value, (str, int, float, bool)) else repr(value)
        errors.append(f"{label}: invalid value {shown!r}; allowed: {spec['enum']}")

    if isinstance(value, str):
        if "minLength" in spec and len(value) < spec["minLength"]:
            errors.append(f"{label}: length {len(value)} < minLength {spec['minLength']}")
        if "maxLength" in spec and len(value) > spec["maxLength"]:
            errors.append(f"{label}: length {len(value)} > maxLength {spec['maxLength']}")
        if "pattern" in spec and re.search(spec["pattern"], value) is None:
            errors.append(f"{label}: {value!r} does not match pattern {spec['pattern']!r}")

    if isinstance(value, list):
        if "minItems" in spec and len(value) < spec["minItems"]:
            errors.append(f"{label}: {len(value)} item(s) < minItems {spec['minItems']}")
        if "maxItems" in spec and len(value) > spec["maxItems"]:
            errors.append(f"{label}: {len(value)} item(s) > maxItems {spec['maxItems']}")
        if spec.get("uniqueItems") is True:
            for i in range(len(value)):
                if any(_json_equal(value[i], value[j]) for j in range(i)):
                    errors.append(f"{label}: duplicate item {value[i]!r} (uniqueItems)")
                    break
        item_spec = spec.get("items")
        if isinstance(item_spec, dict):
            for idx, item in enumerate(value):
                validate_value(item, item_spec, f"{label}[{idx}]", errors)


def validate_record(rec: Any, schema: dict, where: str = "") -> list[str]:
    """레코드 1건을 스키마와 레코드 규칙(id == group_id_style, base_text != text)으로 검증한다."""
    prefix = f"{where}: " if where else ""
    errors: list[str] = []

    if not isinstance(rec, dict):
        return [f"{prefix}record must be a JSON object"]

    for key in schema.get("required", []):
        if key not in rec:
            errors.append(f"{prefix}missing required field '{key}'")

    props: dict = schema.get("properties", {})
    if schema.get("additionalProperties") is False:
        extra = sorted(set(rec) - set(props))
        if extra:
            errors.append(f"{prefix}unexpected field(s): {extra}")

    for key, val in rec.items():
        if key not in props:
            continue
        validate_value(val, props[key], f"{prefix}'{key}'", errors)

    # 레코드 교차 필드 규칙
    rec_id, group_id, style = rec.get("id"), rec.get("group_id"), rec.get("style")
    if all(isinstance(x, str) for x in (rec_id, group_id, style)):
        expected_id = f"{group_id}_{style}"
        if rec_id != expected_id:
            errors.append(f"{prefix}'id' must be '{expected_id}' (group_id + '_' + style), got '{rec_id}'")

    base_text, text = rec.get("base_text"), rec.get("text")
    if isinstance(base_text, str) and isinstance(text, str) and base_text == text:
        errors.append(f"{prefix}'text' must differ from 'base_text' (parallel rewrite example required)")

    return errors


def validate_records(pairs: Iterable[tuple[str, Any]], schema: dict) -> list[str]:
    """여러 레코드에 걸친 규칙(중복·그룹 일관성)을 검증한다.

    그룹 내 일관성 검증 대상은 `domain`·`category`·`situation`·`base_text`뿐이다.
    `relationship`(화자 관계)은 페르소나·아키타입 화자나 말투에 따라 같은 group_id 안에서도
    달라지는 것이 의도된 설계이므로 검증하지 않는다(예: p0001의 '손주'·'단골 손님'·'신하',
    s0001의 '지인'·'친한 친구').

    pairs: (위치 라벨, 레코드 dict)의 모음.
    """
    errors: list[str] = []
    seen_ids: dict[str, str] = {}
    seen_group_style: dict[tuple[str, str], str] = {}
    seen_text: dict[str, str] = {}
    group_domains: dict[str, set[str]] = defaultdict(set)
    group_categories: dict[str, set[str]] = defaultdict(set)
    group_situations: dict[str, set[str]] = defaultdict(set)
    group_base_texts: dict[str, set[str]] = defaultdict(set)

    for where, rec in pairs:
        if not isinstance(rec, dict):
            continue
        rec_id = rec.get("id")
        if isinstance(rec_id, str):
            if rec_id in seen_ids:
                errors.append(f"{where}: duplicate id '{rec_id}' (first seen at {seen_ids[rec_id]})")
            else:
                seen_ids[rec_id] = where

        group_id, style = rec.get("group_id"), rec.get("style")
        if isinstance(group_id, str) and isinstance(style, str):
            key = (group_id, style)
            if key in seen_group_style:
                errors.append(
                    f"{where}: duplicate (group_id, style) {key} (first seen at {seen_group_style[key]})"
                )
            else:
                seen_group_style[key] = where

        text = rec.get("text")
        if isinstance(text, str):
            if text in seen_text:
                errors.append(f"{where}: duplicate text {text!r} (first seen at {seen_text[text]})")
            else:
                seen_text[text] = where

        if isinstance(group_id, str):
            if isinstance(rec.get("domain"), str):
                group_domains[group_id].add(rec["domain"])
            if isinstance(rec.get("category"), str):
                group_categories[group_id].add(rec["category"])
            if isinstance(rec.get("situation"), str):
                group_situations[group_id].add(rec["situation"])
            if isinstance(rec.get("base_text"), str):
                group_base_texts[group_id].add(rec["base_text"])

    for group_id in sorted(group_domains.keys() | group_categories.keys() | group_situations.keys()):
        domains = group_domains.get(group_id, set())
        if len(domains) > 1:
            errors.append(f"group '{group_id}': inconsistent domain across records: {sorted(domains)}")
        categories = group_categories.get(group_id, set())
        if len(categories) > 1:
            errors.append(
                f"group '{group_id}': inconsistent category across records: {sorted(categories)}"
            )
        if group_id not in RESPONDER_EXCEPTION_GROUPS:
            situations = group_situations.get(group_id, set())
            if len(situations) > 1:
                errors.append(
                    f"group '{group_id}': inconsistent situation across records: {sorted(situations)}"
                )
            base_texts = group_base_texts.get(group_id, set())
            if len(base_texts) > 1:
                errors.append(
                    f"group '{group_id}': inconsistent base_text across records: {sorted(base_texts)}"
                )

    return errors


def check_schema_keywords(schema: dict) -> list[str]:
    """스키마에 validator가 모르는 keyword가 있으면 경고 문자열을 반환한다."""
    unknown: list[str] = []

    def walk(spec: Any, at: str) -> None:
        if not isinstance(spec, dict):
            return
        for key, val in spec.items():
            if key not in SUPPORTED_KEYWORDS:
                unknown.append(f"{at}.{key}")
        for name, child in spec.get("properties", {}).items():
            walk(child, f"{at}.properties.{name}")
        if isinstance(spec.get("items"), dict):
            walk(spec["items"], f"{at}.items")

    walk(schema, "schema")
    return unknown


def _print_stats(total: int, files: int, records: list[dict]) -> str:
    """성공 통계를 출력하고, GITHUB_STEP_SUMMARY용 마크다운을 반환한다."""
    group_ids = {r["group_id"] for r in records if isinstance(r.get("group_id"), str)}
    style_counts = Counter(r["style"] for r in records if isinstance(r.get("style"), str))
    domain_counts = Counter(r["domain"] for r in records if isinstance(r.get("domain"), str))
    channel_counts = Counter(r["channel"] for r in records if isinstance(r.get("channel"), str))

    print(
        f"OK: {total} records across {files} file(s), "
        f"{len(group_ids)} group(s), {len(style_counts)} style(s), {len(domain_counts)} domain(s)"
    )
    print("  domains:")
    for domain, count in domain_counts.most_common():
        print(f"    {domain:16s} {count}")
    print("  styles:")
    for style, count in style_counts.most_common():
        print(f"    {style:22s} {count}")

    lines = [
        "## ko-maltu-db validation",
        "",
        f"- **Result**: PASS",
        f"- **Records**: {total:,}",
        f"- **Files**: {files}",
        f"- **Groups**: {len(group_ids)}",
        f"- **Styles**: {len(style_counts)}",
        f"- **Domains**: {len(domain_counts)}",
        "",
        "| domain | records |",
        "| --- | ---: |",
    ]
    for domain, count in domain_counts.most_common():
        lines.append(f"| `{domain}` | {count:,} |")
    lines += [
        "",
        "| channel | records |",
        "| --- | ---: |",
    ]
    for channel, count in channel_counts.most_common():
        lines.append(f"| `{channel}` | {count:,} |")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    schema_path = Path(argv[0]) if argv else SCHEMA_PATH
    data_dir = Path(argv[1]) if len(argv) > 1 else DATA_DIR

    schema = load_schema(schema_path)
    for unknown in check_schema_keywords(schema):
        print(f"WARNING: unsupported schema keyword (not validated): {unknown}", file=sys.stderr)

    files = sorted(data_dir.rglob("*.jsonl"))
    if not files:
        print(f"No .jsonl files found under {data_dir}", file=sys.stderr)
        return 1

    errors: list[str] = []
    pairs: list[tuple[str, Any]] = []
    records: list[dict] = []
    total = 0

    for path in files:
        with path.open(encoding="utf-8") as f:
            for line_no, raw in enumerate(f, start=1):
                line = raw.strip()
                if not line:
                    continue
                where = f"{path}:{line_no}"
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError as e:
                    errors.append(f"{where}: invalid JSON ({e})")
                    continue
                total += 1
                errors.extend(validate_record(rec, schema, where))
                pairs.append((where, rec))
                if isinstance(rec, dict):
                    records.append(rec)

    errors.extend(validate_records(pairs, schema))

    if errors:
        print(f"FAILED with {len(errors)} error(s):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    summary_md = _print_stats(total, len(files), records)
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        with open(summary_path, "a", encoding="utf-8") as f:
            f.write(summary_md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
