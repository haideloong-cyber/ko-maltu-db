#!/usr/bin/env python3
"""scripts/validate.py 검증 함수 단위 테스트.

표준 unittest 기반이라 pytest에서도 그대로 실행된다.
    python3 -m unittest discover -s tests -v
    pytest tests/ -v
"""

from __future__ import annotations

import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import validate as V  # noqa: E402


def valid_record() -> dict:
    return {
        "id": "s9001_casual_friend",
        "group_id": "s9001",
        "domain": "daily",
        "category": "테스트 상황",
        "situation": "테스트용 상황 설명입니다",
        "channel": "chat",
        "relationship": "친구",
        "emotion": "편안함",
        "style": "casual_friend",
        "base_text": "오늘 뭐 해?",
        "text": "야 오늘 뭐 해? 시간 되면 놀자.",
        "avoid_examples": ["오늘 무엇을 하십니까?"],
        "source": "original_seed",
        "verified": True,
        "provenance": "synthetic_edited",
    }


class ValidateRecordTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema = V.load_schema()

    def errors_for(self, rec: dict) -> list[str]:
        return V.validate_record(rec, self.schema)

    def assertHasError(self, errors: list[str], needle: str):
        self.assertTrue(
            any(needle in e for e in errors),
            f"expected an error containing {needle!r}, got: {errors}",
        )

    # ── 정상 통과 ──
    def test_valid_record_passes(self):
        self.assertEqual(self.errors_for(valid_record()), [])

    def test_valid_record_with_optional_fields_passes(self):
        rec = valid_record()
        rec.update(
            {
                "persona": "시장 반찬가게 사장님",
                "region": "gyeongsang",
                "reviewed_by_native": True,
            }
        )
        self.assertEqual(self.errors_for(rec), [])

    def test_valid_record_reviewed_by_native_false_passes(self):
        rec = valid_record()
        rec["reviewed_by_native"] = False
        self.assertEqual(self.errors_for(rec), [])

    # ── 필수 필드 ──
    def test_missing_avoid_examples(self):
        rec = valid_record()
        del rec["avoid_examples"]
        self.assertHasError(self.errors_for(rec), "missing required field 'avoid_examples'")

    def test_missing_other_required_fields(self):
        for field in ("id", "group_id", "domain", "category", "style", "text", "verified"):
            with self.subTest(field=field):
                rec = valid_record()
                del rec[field]
                self.assertHasError(self.errors_for(rec), f"missing required field '{field}'")

    # ── avoid_examples ──
    def test_avoid_examples_empty(self):
        rec = valid_record()
        rec["avoid_examples"] = []
        self.assertHasError(self.errors_for(rec), "minItems 1")

    def test_avoid_examples_duplicate_items(self):
        rec = valid_record()
        rec["avoid_examples"] = ["같은 표현", "같은 표현"]
        self.assertHasError(self.errors_for(rec), "uniqueItems")

    def test_avoid_examples_item_too_short(self):
        rec = valid_record()
        rec["avoid_examples"] = ["가"]
        self.assertHasError(self.errors_for(rec), "minLength 2")

    def test_avoid_examples_not_string_items(self):
        rec = valid_record()
        rec["avoid_examples"] = [123]
        self.assertHasError(self.errors_for(rec), "must be string")

    # ── id / group_id 패턴 ──
    def test_invalid_id_pattern(self):
        rec = valid_record()
        rec["id"] = "S9001_casual_friend"
        self.assertHasError(self.errors_for(rec), "does not match pattern")

    def test_invalid_group_id_pattern(self):
        rec = valid_record()
        rec["group_id"] = "s901"
        rec["id"] = "s901_casual_friend"
        self.assertHasError(self.errors_for(rec), "does not match pattern")

    def test_id_must_equal_group_id_style(self):
        rec = valid_record()
        rec["id"] = "s9001_casual_blunt"  # style은 casual_friend
        self.assertHasError(self.errors_for(rec), "'id' must be 's9001_casual_friend'")

    # ── base_text == text ──
    def test_base_text_equals_text_fails(self):
        rec = valid_record()
        rec["text"] = rec["base_text"]
        self.assertHasError(self.errors_for(rec), "must differ from 'base_text'")

    # ── enum ──
    def test_invalid_domain_enum(self):
        rec = valid_record()
        rec["domain"] = "not_a_domain"
        self.assertHasError(self.errors_for(rec), "'domain': invalid value")

    def test_invalid_region_enum(self):
        rec = valid_record()
        rec["region"] = "seoul"
        self.assertHasError(self.errors_for(rec), "'region': invalid value")

    def test_invalid_style_enum(self):
        rec = valid_record()
        rec["style"] = "casual_unknown"
        rec["id"] = "s9001_casual_unknown"
        self.assertHasError(self.errors_for(rec), "'style': invalid value")

    def test_invalid_channel_enum(self):
        rec = valid_record()
        rec["channel"] = "fax"
        self.assertHasError(self.errors_for(rec), "'channel': invalid value")

    # ── 타입·기타 스키마 keyword ──
    def test_wrong_type(self):
        rec = valid_record()
        rec["verified"] = "true"
        self.assertHasError(self.errors_for(rec), "'verified': must be boolean")

    def test_unexpected_field_rejected(self):
        rec = valid_record()
        rec["extra_field"] = "oops"
        self.assertHasError(self.errors_for(rec), "unexpected field(s): ['extra_field']")

    def test_category_slash_rejected(self):
        rec = valid_record()
        rec["category"] = "일정조율/지각"
        self.assertHasError(self.errors_for(rec), "'category'")

    def test_min_length_string(self):
        rec = valid_record()
        rec["situation"] = "짧"
        self.assertHasError(self.errors_for(rec), "minLength 3")


class ValidateRecordsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema = V.load_schema()

    def pairs_with(self, *recs: dict) -> list[tuple[str, dict]]:
        return [(f"test.jsonl:{i + 1}", r) for i, r in enumerate(recs)]

    def assertHasError(self, errors: list[str], needle: str):
        self.assertTrue(
            any(needle in e for e in errors),
            f"expected an error containing {needle!r}, got: {errors}",
        )

    def test_valid_records_pass(self):
        r1 = valid_record()
        r2 = copy.deepcopy(r1)
        r2["id"] = "s9001_polite_neutral"
        r2["style"] = "polite_neutral"
        r2["text"] = "안녕하세요, 오늘 뭐 하세요? 시간 되시면 이야기해요."
        errors = V.validate_records(self.pairs_with(r1, r2), self.schema)
        self.assertEqual(errors, [])

    def test_duplicate_id(self):
        r1 = valid_record()
        r2 = copy.deepcopy(r1)
        r2["text"] = "다른 문장으로 바꿔 중복 text는 피한다."
        errors = V.validate_records(self.pairs_with(r1, r2), self.schema)
        self.assertHasError(errors, "duplicate id 's9001_casual_friend'")

    def test_duplicate_group_id_style(self):
        r1 = valid_record()
        r2 = copy.deepcopy(r1)
        r2["id"] = "s9001_casual_friend"  # 같은 (group_id, style)
        r2["text"] = "다른 문장으로 바꿔 중복 text는 피한다."
        errors = V.validate_records(self.pairs_with(r1, r2), self.schema)
        self.assertHasError(errors, "duplicate (group_id, style)")

    def test_duplicate_text(self):
        r1 = valid_record()
        r2 = copy.deepcopy(r1)
        r2["id"] = "s9002_polite_neutral"
        r2["group_id"] = "s9002"
        r2["style"] = "polite_neutral"
        errors = V.validate_records(self.pairs_with(r1, r2), self.schema)
        self.assertHasError(errors, "duplicate text")

    def test_group_category_mismatch(self):
        r1 = valid_record()
        r2 = copy.deepcopy(r1)
        r2["id"] = "s9001_polite_neutral"
        r2["style"] = "polite_neutral"
        r2["category"] = "다른 카테고리"
        r2["text"] = "안녕하세요, 오늘 뭐 하세요? 시간 되시면 이야기해요."
        errors = V.validate_records(self.pairs_with(r1, r2), self.schema)
        self.assertHasError(errors, "inconsistent category")

    def test_group_domain_mismatch(self):
        r1 = valid_record()
        r2 = copy.deepcopy(r1)
        r2["id"] = "s9001_polite_neutral"
        r2["style"] = "polite_neutral"
        r2["domain"] = "work"
        r2["text"] = "안녕하세요, 오늘 뭐 하세요? 시간 되시면 이야기해요."
        errors = V.validate_records(self.pairs_with(r1, r2), self.schema)
        self.assertHasError(errors, "inconsistent domain")

    def test_group_situation_mismatch_on_normal_group(self):
        r1 = valid_record()
        r2 = copy.deepcopy(r1)
        r2["id"] = "s9001_polite_neutral"
        r2["style"] = "polite_neutral"
        r2["situation"] = "완전히 다른 상황 설명"
        r2["text"] = "안녕하세요, 오늘 뭐 하세요? 시간 되시면 이야기해요."
        errors = V.validate_records(self.pairs_with(r1, r2), self.schema)
        self.assertHasError(errors, "inconsistent situation")

    def test_responder_exception_group_allows_situation_and_base_text_variation(self):
        r1 = valid_record()
        r1["group_id"] = "s0026"
        r1["id"] = "s0026_polite_neutral"
        r1["style"] = "polite_neutral"
        r1["domain"] = "inquiry"
        r1["category"] = "식당 예약 문의"
        r1["situation"] = "식당에 예약 문의하는 상황"
        r1["base_text"] = "이번 주 토요일 저녁에 예약 가능한가요?"
        r1["text"] = "안녕하세요, 토요일 저녁에 예약 가능한지 여쭤보려고요."
        r2 = copy.deepcopy(r1)
        r2["id"] = "s0026_customer_support"
        r2["style"] = "customer_support"
        r2["situation"] = "예약 문의에 식당에서 응대하는 상황"
        r2["base_text"] = "네, 토요일 저녁 7시 네 명 가능합니다."
        r2["text"] = "네, 토요일 저녁 7시 네 명 가능합니다. 성함 남겨 주세요."
        errors = V.validate_records(self.pairs_with(r1, r2), self.schema)
        self.assertEqual(errors, [])

    def test_responder_exception_group_still_requires_same_category(self):
        r1 = valid_record()
        r1["group_id"] = "s0026"
        r1["id"] = "s0026_polite_neutral"
        r1["style"] = "polite_neutral"
        r1["domain"] = "inquiry"
        r1["category"] = "식당 예약 문의"
        r2 = copy.deepcopy(r1)
        r2["id"] = "s0026_customer_support"
        r2["style"] = "customer_support"
        r2["category"] = "다른 카테고리"
        r2["text"] = "네, 토요일 저녁 7시 네 명 가능합니다. 성함 남겨 주세요."
        errors = V.validate_records(self.pairs_with(r1, r2), self.schema)
        self.assertHasError(errors, "inconsistent category")

    def test_relationship_may_vary_within_a_group(self):
        # 페르소나·아키타입(할머니·상인·택시기사·왕·선비 등) 말투에 따라 같은 group_id 안에서도
        # relationship(화자 관계)이 달라지는 것은 의도된 설계이므로 검증 오류로 보지 않는다.
        r1 = valid_record()
        r1["relationship"] = "손주"
        r2 = copy.deepcopy(r1)
        r2["id"] = "s9001_polite_neutral"
        r2["style"] = "polite_neutral"
        r2["relationship"] = "오랜 지인"
        r2["text"] = "안녕하세요, 오늘 뭐 하세요? 시간 되시면 이야기해요."
        errors = V.validate_records(self.pairs_with(r1, r2), self.schema)
        self.assertEqual(errors, [])


class RepoDatasetTests(unittest.TestCase):
    """실제 저장소 데이터가 3트랙 라우팅 검증기를 통과하는지 확인한다."""

    def test_repo_dataset_is_valid(self):
        errors, pairs_by_track, files = V.validate_dataset(ROOT / "data")
        self.assertEqual(errors, [], msg="\n".join(errors[:20]))
        self.assertEqual(files, 39)
        rewrite = pairs_by_track["rewrite"]
        generative = pairs_by_track["generative"]
        multiturn = pairs_by_track["multiturn"]
        self.assertEqual(len(rewrite), 5000)
        self.assertEqual(len({r["group_id"] for _, r in rewrite}), 299)
        self.assertEqual(len({r["style"] for _, r in rewrite}), 36)
        self.assertEqual(len(generative), 4600)
        self.assertEqual(len({r["style"] for _, r in generative}), 36)
        self.assertEqual(len(multiturn), 1040)
        self.assertEqual(sum(len(r["turns"]) for _, r in multiturn), 3312)
        self.assertEqual(len({r["domain"] for _, r in generative}), 16)
        self.assertEqual(len({r["domain"] for _, r in multiturn}), 16)

    def test_route_tracks_by_directory(self):
        data = ROOT / "data"
        self.assertEqual(V.track_for_path(data / "seed" / "sample_parallel.jsonl", data), "rewrite")
        self.assertEqual(V.track_for_path(data / "personas" / "archetypes_v1.jsonl", data), "rewrite")
        self.assertEqual(
            V.track_for_path(data / "generative" / "native_ko_v1.jsonl", data), "generative"
        )
        self.assertEqual(
            V.track_for_path(data / "multiturn" / "conversations_v1.jsonl", data), "multiturn"
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
