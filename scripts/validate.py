#!/usr/bin/env python3
"""ko-maltu-db JSONL 데이터를 3트랙(리라이트·생성형·멀티턴) 스키마로 엄격 검증한다.

검증 범위
---------
1. 자동 라우팅
   - `data/seed/`, `data/personas/` (트랙 A: 리라이트) → `schema/maltu.schema.json`
   - `data/generative/` (트랙 B: 순수 생성형) → `schema/generative.schema.json`
   - `data/multiturn/` (트랙 C: 멀티턴 대화) → `schema/multiturn.schema.json`
2. 스키마 검증: 각 스키마에 쓰인 keyword를 모두 실제로 검사한다.
   - type / required / properties / additionalProperties
   - enum / minLength / maxLength / pattern
   - items(type·minLength·maxLength·enum·pattern·object) / minItems / maxItems / uniqueItems
   조용히 무시되는 keyword가 없고, 모르는 keyword가 스키마에 있으면 경고한다.
3. 트랙 A(리라이트) 레코드 규칙
   - `id == f"{group_id}_{style}"`
   - `base_text != text` (병렬 변환 예시이므로 원문과 결과가 같으면 안 됨)
4. 트랙 A 데이터셋 전체 규칙
   - 중복 `id`, 중복 `(group_id, style)`, 중복 `text` 금지
   - 같은 `group_id` 안에서 `domain`·`category`가 모두 같아야 함
   - 같은 `group_id` 안에서 `situation`·`base_text`가 같아야 함
     * 예외: RESPONDER_EXCEPTION_GROUPS 5개 그룹은 고객 발화와 응대자(customer_support)
       발화가 한 그룹에 짝지어져 있어 situation/base_text가 양쪽에서 다를 수 있다.
       (s0005 가게 영업 확인, s0022 환불 요청, s0023 불량 교환·환불,
        s0026 식당 예약 문의, s0027 배송 문의)
       예외 그룹에서도 domain·category는 동일해야 한다.
   - 같은 `group_id` 안에서 `relationship`(화자 관계)은 달라도 된다(의도된 설계, 검증 대상 아님).
5. 트랙 B(생성형) 규칙
   - 중복 `id`, 중복 `text` 금지
   - `verified`는 true여야 함(자가 검수 완료)
   - `text`에 기계적 번역투 금지어(TRANSLATIONESE_MARKERS)가 없어야 함
6. 트랙 C(멀티턴) 규칙
   - 중복 `id`, 대화 안 턴 `text`·전체 턴 `text` 중복 금지
   - `turns` 번호가 1부터 연속(`turns[i].turn == i + 1`)이어야 함
   - `speaker`가 A→B→A→B 순으로 번갈아야 함
   - 모든 턴 `text`에 번역투 금지어가 없어야 함
   - `verified`는 true여야 함
7. 전 트랙 공통 규칙
   - `id`는 트랙을 넘어 고유해야 함
   - 발화 `text`(트랙 C는 각 턴의 text)는 트랙을 넘어 고유해야 함

성공 시 3트랙 통계를 출력하고, 환경변수 GITHUB_STEP_SUMMARY가 설정되어 있으면 같은 내용을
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

import sheet_lib as sheetlib

ROOT = Path(__file__).resolve().parent.parent
SCHEMA_DIR = ROOT / "schema"
SCHEMA_PATH = SCHEMA_DIR / "maltu.schema.json"
GENERATIVE_SCHEMA_PATH = SCHEMA_DIR / "generative.schema.json"
MULTITURN_SCHEMA_PATH = SCHEMA_DIR / "multiturn.schema.json"
CHARACTER_SHEET_SCHEMA_PATH = SCHEMA_DIR / "character_sheet.schema.json"
DATA_DIR = ROOT / "data"
SHEETS_SUBDIR = sheetlib.SHEETS_DIRNAME
EXPECTED_SHEET_COUNTS = {"train": 80, "eval_unseen": 20}
EXPECTED_SHEET_IDS = {
    "train": {f"cs{i:03d}" for i in range(1, 81)},
    "eval_unseen": {f"cs{i:03d}" for i in range(81, 101)},
}

TRACKS: tuple[str, ...] = ("rewrite", "generative", "multiturn")
TRACK_SCHEMA_PATHS: dict[str, Path] = {
    "rewrite": SCHEMA_PATH,
    "generative": GENERATIVE_SCHEMA_PATH,
    "multiturn": MULTITURN_SCHEMA_PATH,
}
# data/ 하위 최상위 폴더 → 트랙. 여기 없는 폴더는 리라이트(트랙 A)로 간주한다.
# `sheets/`는 3트랙 데이터가 아닌 v0.7.0 캐릭터 시트이므로 "sheet"로 라우팅한다.
SPLIT_TO_TRACK: dict[str, str] = {
    "seed": "rewrite",
    "personas": "rewrite",
    "generative": "generative",
    "multiturn": "multiturn",
    "sheets": "sheet",
}

# 고객→응대자(customer_support) 쌍이 한 group_id 안에 함께 들어 있는 예외 그룹.
# 이 그룹들만 situation/base_text가 레코드마다 달라도 허용한다. domain/category는 항상 동일해야 한다.
RESPONDER_EXCEPTION_GROUPS: frozenset[str] = frozenset(
    {"s0005", "s0022", "s0023", "s0026", "s0027"}
)

# 생성형·멀티턴 트랙의 `text`에서 금지하는 기계적 번역투 표지.
# (avoid_examples에는 번역투 예시가 들어가므로 text에만 적용한다.)
TRANSLATIONESE_MARKERS: tuple[str, ...] = (
    "당신",
    "그것",
    "그녀",
    "하는 것이",
    "하는 것을",
    "할 수 있습니다",
    "할 수 있다",
    "에 대해",
    "에 있어서",
    "을 통해",
    "로 인해",
    "것입니다",
    "것이죠",
    "에 의하여",
    "에 의해",
    "하는 것입니다",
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
        "minimum",
        "maximum",
    }
)


def load_schema(path: Path | None = None) -> dict:
    with (path or SCHEMA_PATH).open(encoding="utf-8") as f:
        return json.load(f)


def load_schema_for_track(track: str, path: Path | None = None) -> dict:
    if track not in TRACK_SCHEMA_PATHS:
        raise ValueError(f"unknown track: {track}")
    return load_schema(path or TRACK_SCHEMA_PATHS[track])


def track_for_path(path: Path, data_dir: Path = DATA_DIR) -> str:
    """data 디렉터리 기준 상대 경로의 최상위 폴더로 트랙을 정한다."""
    try:
        rel = path.resolve().relative_to(data_dir.resolve())
    except ValueError:
        rel = Path(path.name)
    parts = rel.parts
    if parts and parts[0] in SPLIT_TO_TRACK:
        return SPLIT_TO_TRACK[parts[0]]
    return "rewrite"


def find_translationese(text: str) -> list[str]:
    """text에 포함된 번역투 금지어 목록을 돌려준다."""
    return [marker for marker in TRANSLATIONESE_MARKERS if marker in text]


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

    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in spec and value < spec["minimum"]:
            errors.append(f"{label}: value {value} < minimum {spec['minimum']}")
        if "maximum" in spec and value > spec["maximum"]:
            errors.append(f"{label}: value {value} > maximum {spec['maximum']}")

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

    if isinstance(value, dict) and (spec.get("properties") or spec.get("required")):
        prefix = f"{label}: " if label else ""
        for key in spec.get("required", []):
            if key not in value:
                errors.append(f"{prefix}missing required field '{key}'")
        props: dict = spec.get("properties", {})
        if spec.get("additionalProperties") is False:
            extra = sorted(set(value) - set(props))
            if extra:
                errors.append(f"{prefix}unexpected field(s): {extra}")
        for key, val in value.items():
            if key in props:
                validate_value(val, props[key], f"{label}.{key}" if label else key, errors)


def _validate_object_fields(rec: Any, schema: dict, prefix: str, errors: list[str]) -> None:
    """최상위 레코드의 필수·추가 필드·속성 스키마를 검증한다."""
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


def validate_record(rec: Any, schema: dict, where: str = "") -> list[str]:
    """트랙 A(리라이트) 레코드 1건을 스키마와 레코드 규칙으로 검증한다."""
    prefix = f"{where}: " if where else ""
    errors: list[str] = []

    if not isinstance(rec, dict):
        return [f"{prefix}record must be a JSON object"]

    _validate_object_fields(rec, schema, prefix, errors)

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
    """트랙 A 레코드에 걸친 규칙(중복·그룹 일관성)을 검증한다.

    그룹 내 일관성 검증 대상은 `domain`·`category`·`situation`·`base_text`뿐이다.
    `relationship`(화자 관계)은 페르소나·아키타입 화자나 말투에 따라 같은 group_id 안에서도
    달라지는 것이 의도된 설계이므로 검증하지 않는다.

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


def validate_generative_record(rec: Any, schema: dict, where: str = "") -> list[str]:
    """트랙 B(순수 생성형) 레코드 1건을 검증한다."""
    prefix = f"{where}: " if where else ""
    errors: list[str] = []
    if not isinstance(rec, dict):
        return [f"{prefix}record must be a JSON object"]

    _validate_object_fields(rec, schema, prefix, errors)

    if rec.get("verified") is not True:
        errors.append(f"{prefix}'verified' must be true for generative records")

    text = rec.get("text")
    if isinstance(text, str):
        for marker in find_translationese(text):
            errors.append(f"{prefix}'text' contains banned translationese marker {marker!r}")

    return errors


def validate_generative_records(pairs: Iterable[tuple[str, Any]]) -> list[str]:
    """트랙 B 레코드의 중복 id·중복 text를 검증한다."""
    errors: list[str] = []
    seen_ids: dict[str, str] = {}
    seen_texts: dict[str, str] = {}
    for where, rec in pairs:
        if not isinstance(rec, dict):
            continue
        rec_id = rec.get("id")
        if isinstance(rec_id, str):
            if rec_id in seen_ids:
                errors.append(f"{where}: duplicate id '{rec_id}' (first seen at {seen_ids[rec_id]})")
            else:
                seen_ids[rec_id] = where
        text = rec.get("text")
        if isinstance(text, str):
            if text in seen_texts:
                errors.append(f"{where}: duplicate text {text!r} (first seen at {seen_texts[text]})")
            else:
                seen_texts[text] = where
    return errors


def validate_multiturn_record(rec: Any, schema: dict, where: str = "") -> list[str]:
    """트랙 C(멀티턴) 대화 1건을 검증한다(턴 번호 연속성·화자 교대 포함)."""
    prefix = f"{where}: " if where else ""
    errors: list[str] = []
    if not isinstance(rec, dict):
        return [f"{prefix}record must be a JSON object"]

    _validate_object_fields(rec, schema, prefix, errors)

    if rec.get("verified") is not True:
        errors.append(f"{prefix}'verified' must be true for multiturn records")

    turns = rec.get("turns")
    if isinstance(turns, list):
        for idx, turn in enumerate(turns):
            if not isinstance(turn, dict):
                continue
            tno = turn.get("turn")
            if isinstance(tno, int) and not isinstance(tno, bool) and tno != idx + 1:
                errors.append(
                    f"{prefix}'turns[{idx}]': turn number must be {idx + 1} (consecutive from 1), got {tno}"
                )
            expected_speaker = "A" if idx % 2 == 0 else "B"
            speaker = turn.get("speaker")
            if isinstance(speaker, str) and speaker != expected_speaker:
                errors.append(
                    f"{prefix}'turns[{idx}]': speaker must alternate A/B starting with A; "
                    f"expected '{expected_speaker}', got '{speaker}'"
                )
            text = turn.get("text")
            if isinstance(text, str):
                for marker in find_translationese(text):
                    errors.append(
                        f"{prefix}'turns[{idx}].text' contains banned translationese marker {marker!r}"
                    )

    return errors


def validate_multiturn_records(pairs: Iterable[tuple[str, Any]]) -> list[str]:
    """트랙 C의 중복 id·턴 text 중복을 검증한다."""
    errors: list[str] = []
    seen_ids: dict[str, str] = {}
    seen_texts: dict[str, str] = {}
    for where, rec in pairs:
        if not isinstance(rec, dict):
            continue
        rec_id = rec.get("id")
        if isinstance(rec_id, str):
            if rec_id in seen_ids:
                errors.append(f"{where}: duplicate id '{rec_id}' (first seen at {seen_ids[rec_id]})")
            else:
                seen_ids[rec_id] = where
        turns = rec.get("turns")
        if isinstance(turns, list):
            for idx, turn in enumerate(turns):
                if not isinstance(turn, dict):
                    continue
                text = turn.get("text")
                if not isinstance(text, str):
                    continue
                if text in seen_texts:
                    errors.append(
                        f"{where}: duplicate turn text {text!r} at turns[{idx}] "
                        f"(first seen at {seen_texts[text]})"
                    )
                else:
                    seen_texts[text] = f"{where}:turns[{idx}]"
    return errors


def _record_texts(track: str, rec: dict) -> list[str]:
    """레코드가 담은 발화 텍스트 목록(멀티턴은 턴별 text)."""
    if track == "multiturn":
        turns = rec.get("turns")
        if isinstance(turns, list):
            return [t["text"] for t in turns if isinstance(t, dict) and isinstance(t.get("text"), str)]
        return []
    text = rec.get("text")
    return [text] if isinstance(text, str) else []


def validate_cross_track(all_pairs: Iterable[tuple[str, str, Any]]) -> list[str]:
    """트랙을 넘어 id와 발화 text가 겹치지 않는지 검증한다.

    all_pairs: (트랙, 위치 라벨, 레코드 dict).
    같은 트랙 안의 중복은 각 트랙 검증기가 이미 보고하므로, 트랙이 다를 때만 오류로 적는다.
    """
    errors: list[str] = []
    seen_ids: dict[str, tuple[str, str]] = {}
    seen_texts: dict[str, tuple[str, str]] = {}
    for track, where, rec in all_pairs:
        if not isinstance(rec, dict):
            continue
        rec_id = rec.get("id")
        if isinstance(rec_id, str):
            if rec_id in seen_ids and seen_ids[rec_id][0] != track:
                errors.append(
                    f"{where}: id '{rec_id}' collides with {seen_ids[rec_id][0]} record at {seen_ids[rec_id][1]}"
                )
            else:
                seen_ids.setdefault(rec_id, (track, where))
        for text in _record_texts(track, rec):
            if text in seen_texts and seen_texts[text][0] != track:
                errors.append(
                    f"{where}: text {text!r} collides with {seen_texts[text][0]} record at {seen_texts[text][1]}"
                )
            else:
                seen_texts.setdefault(text, (track, where))
    return errors


def validate_sheet_record(rec: Any, schema: dict, where: str = "") -> list[str]:
    """v0.7.0 캐릭터 시트 1종을 스키마와 시트 규칙(sample_line 포함)으로 검증한다."""
    prefix = f"{where}: " if where else ""
    errors: list[str] = []
    if not isinstance(rec, dict):
        return [f"{prefix}record must be a JSON object"]

    _validate_object_fields(rec, schema, prefix, errors)

    rules = rec.get("addressing_rules")
    if isinstance(rules, dict):
        if rules.get("self_term") == rules.get("target_term"):
            errors.append(f"{prefix}'addressing_rules.self_term' must differ from 'target_term'")

    for err in sheetlib.check_sheet_sample(rec):
        errors.append(f"{prefix}{err}")
    return errors


def validate_sheet_records(
    pairs: Iterable[tuple[str, Any]], expected_split: str | None = None
) -> list[str]:
    """캐릭터 시트 여러 종의 중복(sheet_id·name·sample_line·조합)과 split을 검증한다."""
    errors: list[str] = []
    seen_ids: dict[str, str] = {}
    seen_names: dict[str, str] = {}
    seen_samples: dict[str, str] = {}
    seen_combos: dict[tuple, str] = {}

    for where, rec in pairs:
        if not isinstance(rec, dict):
            continue
        sid = rec.get("sheet_id")
        if isinstance(sid, str):
            if sid in seen_ids:
                errors.append(f"{where}: duplicate sheet_id '{sid}' (first seen at {seen_ids[sid]})")
            else:
                seen_ids[sid] = where
        if expected_split is not None and rec.get("split") != expected_split:
            errors.append(
                f"{where}: 'split' must be '{expected_split}' for this sheet file, got {rec.get('split')!r}"
            )
        name = rec.get("name")
        if isinstance(name, str):
            if name in seen_names:
                errors.append(f"{where}: duplicate name '{name}' (first seen at {seen_names[name]})")
            else:
                seen_names[name] = where
        sample = rec.get("sample_line")
        if isinstance(sample, str):
            if sample in seen_samples:
                errors.append(
                    f"{where}: duplicate sample_line {sample!r} (first seen at {seen_samples[sample]})"
                )
            else:
                seen_samples[sample] = where
        taboo = rec.get("taboo_words")
        if isinstance(name, str) and isinstance(rec.get("worldview"), str) and isinstance(rec.get("relationship"), str) and isinstance(taboo, list):
            combo = (name, rec["worldview"], rec["relationship"], tuple(str(x) for x in taboo))
            if combo in seen_combos:
                errors.append(
                    f"{where}: duplicate (name, worldview, relationship, taboo_words) combo "
                    f"(first seen at {seen_combos[combo]})"
                )
            else:
                seen_combos[combo] = where
    return errors


def validate_sheet_dataset(
    sheet_pairs_by_split: dict[str, list[tuple[str, Any]]]
) -> list[str]:
    """시트 100종 구성(train 정확히 80: cs001~cs080, eval_unseen 정확히 20: cs081~cs100)을 검증한다."""
    errors: list[str] = []
    total = sum(len(v) for v in sheet_pairs_by_split.values())
    if total == 0:
        return errors
    for split, expected_count in EXPECTED_SHEET_COUNTS.items():
        pairs = sheet_pairs_by_split.get(split, [])
        if len(pairs) != expected_count:
            errors.append(
                f"data/{SHEETS_SUBDIR}: split '{split}' must contain exactly {expected_count} sheets, found {len(pairs)}"
            )
        ids = {rec.get("sheet_id") for _, rec in pairs if isinstance(rec, dict)}
        expected_ids = EXPECTED_SHEET_IDS[split]
        missing = sorted(expected_ids - ids)
        extra = sorted(str(x) for x in ids - expected_ids)
        if missing:
            errors.append(f"data/{SHEETS_SUBDIR}: split '{split}' missing sheet_id(s): {missing[:10]}")
        if extra:
            errors.append(f"data/{SHEETS_SUBDIR}: split '{split}' unexpected sheet_id(s): {extra[:10]}")
    unknown = sheet_pairs_by_split.get("unknown", [])
    if unknown:
        errors.append(
            f"data/{SHEETS_SUBDIR}: {len(unknown)} sheet(s) in an unrecognized sheet file "
            f"(expected {sheetlib.SHEET_FILE_TRAIN} / {sheetlib.SHEET_FILE_EVAL})"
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


def validate_dataset(data_dir: Path = DATA_DIR) -> tuple[list[str], dict[str, list[tuple[str, dict]]], int]:
    """data 디렉터리의 모든 JSONL을 트랙별·시트별로 라우팅해 검증한다.

    - `data/seed/`, `data/personas/` → rewrite
    - `data/generative/` → generative
    - `data/multiturn/` → multiturn
    - `data/sheets/` → v0.7.0 캐릭터 시트(3트랙 레코드 카운트와 분리)

    Returns: (errors, pairs_by_track, dataset_file_count)
      dataset_file_count는 3트랙 데이터 파일 수(시트 파일 제외)이며,
      pairs_by_track["sheets"]에 시트 (where, rec) 목록이 담긴다.
    """
    errors: list[str] = []
    pairs_by_track: dict[str, list[tuple[str, dict]]] = {track: [] for track in TRACKS}
    pairs_by_track["sheets"] = []
    all_pairs: list[tuple[str, str, Any]] = []

    schemas: dict[str, dict] = {}
    for track in TRACKS:
        schema = load_schema_for_track(track)
        schemas[track] = schema
        for unknown in check_schema_keywords(schema):
            print(f"WARNING: unsupported schema keyword (not validated): {unknown}", file=sys.stderr)
    sheet_schema = load_schema(CHARACTER_SHEET_SCHEMA_PATH)
    for unknown in check_schema_keywords(sheet_schema):
        print(f"WARNING: unsupported schema keyword (not validated): {unknown}", file=sys.stderr)

    files = sorted(data_dir.rglob("*.jsonl"))
    dataset_files = 0
    sheet_pairs_by_split: dict[str, list[tuple[str, Any]]] = {
        "train": [],
        "eval_unseen": [],
        "unknown": [],
    }
    for path in files:
        track = track_for_path(path, data_dir)
        where_file = f"{path}"
        if track == "sheet":
            fname = path.name
            if fname == sheetlib.SHEET_FILE_TRAIN:
                split_key = "train"
            elif fname == sheetlib.SHEET_FILE_EVAL:
                split_key = "eval_unseen"
            else:
                split_key = "unknown"
            with path.open(encoding="utf-8") as f:
                for line_no, raw in enumerate(f, start=1):
                    line = raw.strip()
                    if not line:
                        continue
                    where = f"{where_file}:{line_no}"
                    try:
                        rec = json.loads(line)
                    except json.JSONDecodeError as e:
                        errors.append(f"{where}: invalid JSON ({e})")
                        continue
                    errors.extend(validate_sheet_record(rec, sheet_schema, where))
                    sheet_pairs_by_split[split_key].append((where, rec))
                    pairs_by_track["sheets"].append((where, rec))
            continue

        dataset_files += 1
        schema = schemas[track]
        with path.open(encoding="utf-8") as f:
            for line_no, raw in enumerate(f, start=1):
                line = raw.strip()
                if not line:
                    continue
                where = f"{where_file}:{line_no}"
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError as e:
                    errors.append(f"{where}: invalid JSON ({e})")
                    continue
                if track == "rewrite":
                    errors.extend(validate_record(rec, schema, where))
                elif track == "generative":
                    errors.extend(validate_generative_record(rec, schema, where))
                else:
                    errors.extend(validate_multiturn_record(rec, schema, where))
                pairs_by_track[track].append((where, rec))
                all_pairs.append((track, where, rec))

    rep = [p for p in pairs_by_track["rewrite"]]
    gen = pairs_by_track["generative"]
    mt = pairs_by_track["multiturn"]

    errors.extend(validate_records(rep, schemas["rewrite"]))
    errors.extend(validate_generative_records(gen))
    errors.extend(validate_multiturn_records(mt))
    errors.extend(validate_cross_track(all_pairs))

    for split_key in ("train", "eval_unseen"):
        errors.extend(validate_sheet_records(sheet_pairs_by_split[split_key], expected_split=split_key))
    if sheet_pairs_by_split["unknown"]:
        errors.extend(validate_sheet_records(sheet_pairs_by_split["unknown"], expected_split=None))
    errors.extend(validate_sheet_dataset(sheet_pairs_by_split))
    return errors, pairs_by_track, dataset_files


def _print_stats(
    pairs_by_track: dict[str, list[tuple[str, dict]]],
    files: int,
) -> str:
    """성공 통계를 출력하고, GITHUB_STEP_SUMMARY용 마크다운을 반환한다."""
    rewrite = [rec for _, rec in pairs_by_track["rewrite"] if isinstance(rec, dict)]
    generative = [rec for _, rec in pairs_by_track["generative"] if isinstance(rec, dict)]
    multiturn = [rec for _, rec in pairs_by_track["multiturn"] if isinstance(rec, dict)]
    all_records = rewrite + generative + multiturn

    group_ids = {r["group_id"] for r in rewrite if isinstance(r.get("group_id"), str)}
    style_counts = Counter(r["style"] for r in all_records if isinstance(r.get("style"), str))
    domain_counts = Counter(r["domain"] for r in all_records if isinstance(r.get("domain"), str))
    tens_gen = Counter(r["tension"] for r in generative if isinstance(r.get("tension"), str))
    turn_total = sum(
        len(r["turns"]) for r in multiturn if isinstance(r.get("turns"), list)
    )
    tens_turn = Counter(
        t["tension"]
        for r in multiturn
        if isinstance(r.get("turns"), list)
        for t in r["turns"]
        if isinstance(t, dict) and isinstance(t.get("tension"), str)
    )
    style_shift_true = sum(1 for r in multiturn if r.get("style_shift") is True)
    shift_pct = (style_shift_true / len(multiturn) * 100.0) if multiturn else 0.0

    print(
        f"OK: {len(all_records)} records across {files} file(s) — "
        f"rewrite {len(rewrite)} ({len(group_ids)} groups), "
        f"generative {len(generative)}, "
        f"multiturn {len(multiturn)} conversations / {turn_total} turns"
    )
    print(f"  styles: {len(style_counts)}  domains: {len(domain_counts)}")
    print(f"  generative tension: {dict(tens_gen)}")
    print(f"  multiturn turn tension: {dict(tens_turn)}  style_shift: {style_shift_true}/{len(multiturn)} ({shift_pct:.1f}%)")

    sheet_pairs = pairs_by_track.get("sheets", [])
    sheet_records = [rec for _, rec in sheet_pairs if isinstance(rec, dict)]
    sheet_train = sum(1 for r in sheet_records if r.get("split") == "train")
    sheet_eval = sum(1 for r in sheet_records if r.get("split") == "eval_unseen")
    sheet_styles = {r.get("style") for r in sheet_records if isinstance(r.get("style"), str)}
    sheet_files = sorted({where.rsplit(":", 1)[0] for where, _ in sheet_pairs})
    if sheet_records:
        print(
            f"  sheets {len(sheet_records)} (train {sheet_train} / eval_unseen {sheet_eval}) "
            f"across {len(sheet_files)} file(s) — styles {len(sheet_styles)}"
        )

    lines = [
        "## ko-maltu-db validation",
        "",
        f"- **Result**: PASS",
        f"- **Total records**: {len(all_records):,}",
        f"- **Files**: {files}",
        f"- **Track A (rewrite)**: {len(rewrite):,} records · {len(group_ids)} groups",
        f"- **Track B (generative)**: {len(generative):,} records",
        f"- **Track C (multiturn)**: {len(multiturn):,} conversations · {turn_total:,} turns",
        f"- **Styles**: {len(style_counts)}",
        f"- **Domains**: {len(domain_counts)}",
        f"- **Multiturn style_shift**: {style_shift_true}/{len(multiturn)} ({shift_pct:.1f}%)",
        "",
        "| domain | records |",
        "| --- | ---: |",
    ]
    for domain, count in domain_counts.most_common():
        lines.append(f"| `{domain}` | {count:,} |")
    lines += [
        "",
        "| tension | generative | multiturn turns |",
        "| --- | ---: | ---: |",
    ]
    for tension in ("low", "mid", "high", "explosive"):
        lines.append(f"| `{tension}` | {tens_gen.get(tension, 0):,} | {tens_turn.get(tension, 0):,} |")
    if sheet_records:
        lines += [
            "",
            f"- **Character sheets**: {len(sheet_records)} (train {sheet_train} / eval_unseen {sheet_eval}) · {len(sheet_files)} file(s) · {len(sheet_styles)} styles",
            "- **Sheet split**: " + " · ".join(f"`{s}` {len([r for r in sheet_records if r.get('split') == s])}" for s in ("train", "eval_unseen")),
        ]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    # 호환: 인자가 없으면 data/. 기존처럼 스키마 경로를 하나만 주는 호출은 받지 않는다.
    data_dir = Path(argv[0]) if argv else DATA_DIR

    errors, pairs_by_track, files = validate_dataset(data_dir)
    if not any(pairs_by_track.values()):
        print(f"No .jsonl files found under {data_dir}", file=sys.stderr)
        return 1

    if errors:
        print(f"FAILED with {len(errors)} error(s):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    summary_md = _print_stats(pairs_by_track, files)
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        with open(summary_path, "a", encoding="utf-8") as f:
            f.write(summary_md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
