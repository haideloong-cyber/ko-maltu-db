#!/usr/bin/env python3
"""v0.4.0 3트랙(리라이트·생성형·멀티턴) 검증기·통계·export_sft 단위 테스트.

    python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import argparse
import copy
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import export_sft as S  # noqa: E402
import stats as ST  # noqa: E402
import validate as V  # noqa: E402


def gen_record() -> dict:
    return {
        "id": "g9001_casual_friend",
        "record_type": "generative",
        "domain": "daily",
        "category": "테스트 상황",
        "situation": "테스트용 생성형 상황 설명",
        "intent": "테스트 의도를 전달하기",
        "channel": "chat",
        "relationship": "친구",
        "emotion": "편안함",
        "tension": "low",
        "style": "casual_friend",
        "text": "야 오늘 뭐 해? 시간 되면 놀자.",
        "features": ["주어 생략", "축약"],
        "avoid_examples": ["오늘 무엇을 하십니까?"],
        "source": "original_seed",
        "verified": True,
        "provenance": "synthetic_edited",
    }


def mt_record() -> dict:
    return {
        "id": "m9001",
        "record_type": "multiturn",
        "domain": "daily",
        "category": "테스트 대화",
        "situation": "테스트용 멀티턴 대화 상황",
        "channel": "chat",
        "participants": ["친구 A", "친구 B"],
        "style_shift": True,
        "turns": [
            {
                "turn": 1,
                "speaker": "A",
                "style": "casual_friend",
                "emotion": "편안함",
                "tension": "low",
                "text": "야 오늘 뭐 해?",
            },
            {
                "turn": 2,
                "speaker": "B",
                "style": "casual_blunt",
                "emotion": "짜증",
                "tension": "high",
                "text": "지금 좀 바빠.",
            },
        ],
        "avoid_examples": ["당신의 일정을 문의합니다."],
        "source": "original_seed",
        "verified": True,
        "provenance": "synthetic_edited",
    }


def rw_record() -> dict:
    return {
        "id": "s9002_casual_friend",
        "group_id": "s9002",
        "domain": "daily",
        "category": "테스트 상황",
        "situation": "테스트용 리라이트 상황",
        "channel": "chat",
        "relationship": "친구",
        "emotion": "편안함",
        "style": "casual_friend",
        "base_text": "오늘 뭐 해?",
        "text": "야 오늘 뭐 하는 거 있어?",
        "avoid_examples": ["오늘 무엇을 하십니까?"],
        "source": "original_seed",
        "verified": True,
        "provenance": "synthetic_edited",
    }


class GenerativeRecordTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema = V.load_schema_for_track("generative")

    def errors_for(self, rec: dict) -> list[str]:
        return V.validate_generative_record(rec, self.schema)

    def assertHasError(self, errors: list[str], needle: str):
        self.assertTrue(
            any(needle in e for e in errors),
            f"expected an error containing {needle!r}, got: {errors}",
        )

    def test_valid_generative_record_passes(self):
        self.assertEqual(self.errors_for(gen_record()), [])

    def test_valid_with_persona_region_reviewed(self):
        rec = gen_record()
        rec.update({"persona": "정겨운 할머니", "region": "gyeongsang", "reviewed_by_native": False})
        self.assertEqual(self.errors_for(rec), [])

    def test_missing_required_fields(self):
        for field in ("id", "record_type", "domain", "category", "situation", "intent",
                      "channel", "relationship", "emotion", "tension", "style", "text",
                      "features", "avoid_examples", "source", "verified"):
            with self.subTest(field=field):
                rec = gen_record()
                del rec[field]
                self.assertHasError(self.errors_for(rec), f"missing required field '{field}'")

    def test_invalid_id_pattern(self):
        rec = gen_record()
        rec["id"] = "g901_casual_friend"
        self.assertHasError(self.errors_for(rec), "does not match pattern")

    def test_invalid_record_type(self):
        rec = gen_record()
        rec["record_type"] = "rewrite"
        self.assertHasError(self.errors_for(rec), "'record_type': invalid value")

    def test_invalid_tension(self):
        rec = gen_record()
        rec["tension"] = "very_high"
        self.assertHasError(self.errors_for(rec), "'tension': invalid value")

    def test_invalid_channel(self):
        rec = gen_record()
        rec["channel"] = "comment"
        self.assertHasError(self.errors_for(rec), "'channel': invalid value")

    def test_invalid_style(self):
        rec = gen_record()
        rec["style"] = "unknown_style"
        self.assertHasError(self.errors_for(rec), "'style': invalid value")

    def test_invalid_domain(self):
        rec = gen_record()
        rec["domain"] = "not_a_domain"
        self.assertHasError(self.errors_for(rec), "'domain': invalid value")

    def test_category_slash_rejected(self):
        rec = gen_record()
        rec["category"] = "일상/잡담"
        self.assertHasError(self.errors_for(rec), "'category'")

    def test_avoid_examples_missing_empty_duplicate(self):
        rec = gen_record()
        del rec["avoid_examples"]
        self.assertHasError(self.errors_for(rec), "missing required field 'avoid_examples'")
        rec = gen_record()
        rec["avoid_examples"] = []
        self.assertHasError(self.errors_for(rec), "minItems 1")
        rec = gen_record()
        rec["avoid_examples"] = ["같은 표현", "같은 표현"]
        self.assertHasError(self.errors_for(rec), "uniqueItems")

    def test_features_empty_duplicate_invalid(self):
        rec = gen_record()
        rec["features"] = []
        self.assertHasError(self.errors_for(rec), "minItems 1")
        rec = gen_record()
        rec["features"] = ["축약", "축약"]
        self.assertHasError(self.errors_for(rec), "uniqueItems")
        rec = gen_record()
        rec["features"] = ["없는 특징"]
        self.assertHasError(self.errors_for(rec), "'features'[0]: invalid value")

    def test_features_max_items(self):
        rec = gen_record()
        rec["features"] = ["주어 생략", "조사 생략", "도치", "말줄임", "감탄사"]
        self.assertHasError(self.errors_for(rec), "maxItems 4")

    def test_banned_translationese_marker(self):
        rec = gen_record()
        rec["text"] = "오늘 무엇을 하는 것이 좋을까요?"
        self.assertHasError(self.errors_for(rec), "banned translationese marker '하는 것이'")
        rec = gen_record()
        rec["text"] = "당신과 함께 가고 싶어요."
        self.assertHasError(self.errors_for(rec), "'당신'")

    def test_verified_must_be_true(self):
        rec = gen_record()
        rec["verified"] = False
        self.assertHasError(self.errors_for(rec), "'verified' must be true")

    def test_wrong_types(self):
        rec = gen_record()
        rec["features"] = "주어 생략"
        self.assertHasError(self.errors_for(rec), "'features': must be array")
        rec = gen_record()
        rec["verified"] = "true"
        self.assertHasError(self.errors_for(rec), "'verified': must be boolean")

    def test_unexpected_field_rejected(self):
        rec = gen_record()
        rec["group_id"] = "s0001"
        self.assertHasError(self.errors_for(rec), "unexpected field(s): ['group_id']")

    def test_source_enum(self):
        rec = gen_record()
        rec["source"] = "community_pr"
        self.assertHasError(self.errors_for(rec), "'source': invalid value")


class GenerativeRecordsTests(unittest.TestCase):
    def test_valid_pair_passes(self):
        r1 = gen_record()
        r2 = copy.deepcopy(r1)
        r2["id"] = "g9002_polite_warm"
        r2["style"] = "polite_warm"
        r2["text"] = "오늘 시간 괜찮으시면 같이 놀아요."
        errors = V.validate_generative_records([("a:1", r1), ("a:2", r2)])
        self.assertEqual(errors, [])

    def test_duplicate_id(self):
        r1 = gen_record()
        r2 = copy.deepcopy(r1)
        r2["text"] = "다른 문장으로 바꿔서 중복 text는 피한다."
        errors = V.validate_generative_records([("a:1", r1), ("a:2", r2)])
        self.assertTrue(any("duplicate id" in e for e in errors), errors)

    def test_duplicate_text(self):
        r1 = gen_record()
        r2 = copy.deepcopy(r1)
        r2["id"] = "g9002_casual_friend"
        errors = V.validate_generative_records([("a:1", r1), ("a:2", r2)])
        self.assertTrue(any("duplicate text" in e for e in errors), errors)


class MultiturnRecordTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema = V.load_schema_for_track("multiturn")

    def errors_for(self, rec: dict) -> list[str]:
        return V.validate_multiturn_record(rec, self.schema)

    def assertHasError(self, errors: list[str], needle: str):
        self.assertTrue(
            any(needle in e for e in errors),
            f"expected an error containing {needle!r}, got: {errors}",
        )

    def test_valid_multiturn_record_passes(self):
        self.assertEqual(self.errors_for(mt_record()), [])

    def test_valid_4_turns_and_false_style_shift(self):
        rec = mt_record()
        rec["style_shift"] = False
        rec["turns"] = [
            {"turn": 1, "speaker": "A", "style": "polite_neutral", "emotion": "편안함", "tension": "low", "text": "안녕하세요, 잘 지내셨어요?"},
            {"turn": 2, "speaker": "B", "style": "polite_warm", "emotion": "반가움", "tension": "low", "text": "네, 오랜만이에요!"},
            {"turn": 3, "speaker": "A", "style": "polite_neutral", "emotion": "궁금함", "tension": "mid", "text": "요즘 어디서 지내세요?"},
            {"turn": 4, "speaker": "B", "style": "polite_warm", "emotion": "편안함", "tension": "low", "text": "집 근처 회사로 옮겼어요."},
        ]
        self.assertEqual(self.errors_for(rec), [])

    def test_missing_required_fields(self):
        for field in ("id", "record_type", "domain", "category", "situation", "channel",
                      "participants", "style_shift", "turns", "avoid_examples", "source", "verified"):
            with self.subTest(field=field):
                rec = mt_record()
                del rec[field]
                self.assertHasError(self.errors_for(rec), f"missing required field '{field}'")

    def test_invalid_id_pattern(self):
        for bad in ("m901", "M0001", "m00001", "m0001_hydro"):
            with self.subTest(bad=bad):
                rec = mt_record()
                rec["id"] = bad
                self.assertHasError(self.errors_for(rec), "does not match pattern")

    def test_turns_min_max(self):
        rec = mt_record()
        rec["turns"] = rec["turns"][:1]
        self.assertHasError(self.errors_for(rec), "minItems 2")
        rec = mt_record()
        base = rec["turns"][0]
        rec["turns"] = [
            {"turn": i + 1, "speaker": "A" if i % 2 == 0 else "B", "style": "casual_friend",
             "emotion": "편안함", "tension": "low", "text": f"테스트 턴 문장 {i + 1}번입니다."}
            for i in range(5)
        ]
        self.assertHasError(self.errors_for(rec), "maxItems 4")

    def test_turn_numbering_must_be_consecutive(self):
        rec = mt_record()
        rec["turns"][1]["turn"] = 3
        self.assertHasError(self.errors_for(rec), "turn number must be 2")
        rec = mt_record()
        rec["turns"][0]["turn"] = 0
        self.assertHasError(self.errors_for(rec), "turn number must be 1")

    def test_speaker_must_alternate(self):
        rec = mt_record()
        rec["turns"][0]["speaker"] = "B"
        self.assertHasError(self.errors_for(rec), "expected 'A'")
        rec = mt_record()
        rec["turns"][1]["speaker"] = "A"
        self.assertHasError(self.errors_for(rec), "expected 'B'")

    def test_turn_missing_field_and_unexpected_field(self):
        rec = mt_record()
        del rec["turns"][1]["emotion"]
        self.assertHasError(self.errors_for(rec), "missing required field 'emotion'")
        rec = mt_record()
        rec["turns"][0]["extra"] = "x"
        self.assertHasError(self.errors_for(rec), "unexpected field(s): ['extra']")

    def test_turn_wrong_type(self):
        rec = mt_record()
        rec["turns"][0]["turn"] = "1"
        self.assertHasError(self.errors_for(rec), "must be integer")
        rec = mt_record()
        rec["turns"][1]["style"] = "not_a_style"
        self.assertHasError(self.errors_for(rec), "invalid value")

    def test_participants_validation(self):
        rec = mt_record()
        rec["participants"] = ["혼자"]
        self.assertHasError(self.errors_for(rec), "minItems 2")
        rec = mt_record()
        rec["participants"] = ["친구", "친구"]
        self.assertHasError(self.errors_for(rec), "uniqueItems")

    def test_style_shift_must_be_boolean(self):
        rec = mt_record()
        rec["style_shift"] = "yes"
        self.assertHasError(self.errors_for(rec), "'style_shift': must be boolean")

    def test_avoid_examples_required(self):
        rec = mt_record()
        del rec["avoid_examples"]
        self.assertHasError(self.errors_for(rec), "missing required field 'avoid_examples'")
        rec = mt_record()
        rec["avoid_examples"] = []
        self.assertHasError(self.errors_for(rec), "minItems 1")
        rec = mt_record()
        rec["avoid_examples"] = ["같은 예시", "같은 예시"]
        self.assertHasError(self.errors_for(rec), "uniqueItems")

    def test_banned_translationese_in_turn_text(self):
        rec = mt_record()
        rec["turns"][1]["text"] = "당신의 일정을 확인하고 싶습니다."
        self.assertHasError(self.errors_for(rec), "banned translationese marker '당신'")

    def test_verified_must_be_true(self):
        rec = mt_record()
        rec["verified"] = False
        self.assertHasError(self.errors_for(rec), "'verified' must be true")

    def test_unexpected_top_level_field(self):
        rec = mt_record()
        rec["group_id"] = "s0001"
        self.assertHasError(self.errors_for(rec), "unexpected field(s): ['group_id']")

    def test_turn_text_min_length(self):
        rec = mt_record()
        rec["turns"][0]["text"] = "어"
        self.assertHasError(self.errors_for(rec), "minLength 2")


class MultiturnRecordsTests(unittest.TestCase):
    def test_duplicate_id(self):
        r1 = mt_record()
        r2 = copy.deepcopy(r1)
        r2["turns"][0]["text"] = "다른 첫 번째 턴 문장입니다."
        r2["turns"][1]["text"] = "다른 두 번째 턴 문장입니다."
        errors = V.validate_multiturn_records([("a:1", r1), ("a:2", r2)])
        self.assertTrue(any("duplicate id" in e for e in errors), errors)

    def test_duplicate_turn_text_across_conversations(self):
        r1 = mt_record()
        r2 = copy.deepcopy(r1)
        r2["id"] = "m9002"
        errors = V.validate_multiturn_records([("a:1", r1), ("a:2", r2)])
        self.assertTrue(any("duplicate turn text" in e for e in errors), errors)


class CrossTrackTests(unittest.TestCase):
    def test_id_and_text_collisions_across_tracks(self):
        rw = rw_record()
        gen = gen_record()
        gen["id"] = rw["id"]  # id 충돌
        gen["text"] = rw["text"]  # text 충돌
        mt = mt_record()
        mt["turns"][0]["text"] = rw["text"]
        errors = V.validate_cross_track([
            ("rewrite", "rw:1", rw),
            ("generative", "gen:1", gen),
            ("multiturn", "mt:1", mt),
        ])
        self.assertTrue(any("collides with rewrite record" in e and "id" in e for e in errors), errors)
        self.assertTrue(any("collides with rewrite record" in e and "text" in e for e in errors), errors)

    def test_no_collision_passes(self):
        errors = V.validate_cross_track([
            ("rewrite", "rw:1", rw_record()),
            ("generative", "gen:1", gen_record()),
            ("multiturn", "mt:1", mt_record()),
        ])
        self.assertEqual(errors, [])


class ExportSftTests(unittest.TestCase):
    def test_rewrite_openai_messages(self):
        msgs = S.rewrite_messages(rw_record())
        self.assertEqual([m["role"] for m in msgs], ["system", "user", "assistant"])
        self.assertIn("[원문] 오늘 뭐 해?", msgs[1]["content"])
        self.assertIn("[말투] casual_friend", msgs[1]["content"])
        self.assertEqual(msgs[2]["content"], "야 오늘 뭐 하는 거 있어?")

    def test_generative_openai_messages(self):
        msgs = S.generative_messages(gen_record())
        self.assertEqual([m["role"] for m in msgs], ["system", "user", "assistant"])
        self.assertIn("[의도] 테스트 의도를 전달하기", msgs[1]["content"])
        self.assertIn("[긴장도] low", msgs[1]["content"])
        self.assertEqual(msgs[2]["content"], gen_record()["text"])

    def test_multiturn_maps_speakers_to_roles(self):
        msgs = S.multiturn_messages(mt_record())
        self.assertEqual([m["role"] for m in msgs], ["system", "user", "assistant"])
        self.assertIn("[참여자] A=친구 A, B=친구 B", msgs[0]["content"])
        self.assertIn("[턴별 톤]", msgs[0]["content"])
        self.assertEqual(msgs[1]["content"], "야 오늘 뭐 해?")
        self.assertEqual(msgs[2]["content"], "지금 좀 바빠.")

    def test_sharegpt_role_mapping(self):
        sample = S.to_sharegpt(S.rewrite_messages(rw_record()))
        self.assertEqual(
            [c["from"] for c in sample["conversations"]], ["system", "human", "gpt"]
        )
        self.assertIn("messages", S.to_openai(S.rewrite_messages(rw_record())))

    def test_convert_tracks_filter_and_counts(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp)
            for sub, name, rec in (
                ("seed", "rw.jsonl", rw_record()),
                ("generative", "gen.jsonl", gen_record()),
                ("multiturn", "mt.jsonl", mt_record()),
            ):
                (data / sub).mkdir(parents=True)
                with (data / sub / name).open("w", encoding="utf-8") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")

            samples, counts = S.convert_tracks(["rewrite", "generative", "multiturn"], "openai", data)
            self.assertEqual(counts, {"rewrite": 1, "generative": 1, "multiturn": 1})
            self.assertEqual(len(samples), 3)

            only_gen, counts2 = S.convert_tracks(["generative"], "sharegpt", data)
            self.assertEqual(counts2, {"generative": 1})
            self.assertEqual(len(only_gen), 1)
            self.assertIn("conversations", only_gen[0])

    def test_cli_writes_jsonl_and_shows_samples(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp) / "data"
            (data / "seed").mkdir(parents=True)
            (data / "generative").mkdir(parents=True)
            with (data / "seed" / "rw.jsonl").open("w", encoding="utf-8") as f:
                f.write(json.dumps(rw_record(), ensure_ascii=False) + "\n")
            with (data / "generative" / "gen.jsonl").open("w", encoding="utf-8") as f:
                f.write(json.dumps(gen_record(), ensure_ascii=False) + "\n")
            out = Path(tmp) / "out.jsonl"
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = S.main([
                    "--format", "openai", "--tracks", "generative",
                    "--data-dir", str(data), "--out", str(out), "--show", "1",
                ])
            self.assertEqual(rc, 0)
            lines = out.read_text(encoding="utf-8").strip().splitlines()
            self.assertEqual(len(lines), 1)
            sample = json.loads(lines[0])
            self.assertEqual(sample["messages"][-1]["content"], gen_record()["text"])
            self.assertIn("=== sample 1 ===", buf.getvalue())

    def test_cli_rejects_unknown_track(self):
        with self.assertRaises(argparse.ArgumentTypeError):
            S.parse_tracks("rewrite,unknown")

    def test_repo_dataset_exports_10640_samples(self):
        samples, counts = S.convert_tracks(list(S.ALL_TRACKS), "openai")
        self.assertEqual(counts, {"rewrite": 5000, "generative": 4600, "multiturn": 1040})
        self.assertEqual(len(samples), 10640)
        for sample in samples:
            msgs = sample["messages"]
            self.assertGreaterEqual(len(msgs), 3)
            self.assertEqual(msgs[0]["role"], "system")
            self.assertEqual(msgs[1]["role"], "user")
            self.assertEqual(msgs[2]["role"], "assistant")
            self.assertTrue(all(m["content"] for m in msgs))

    def test_repo_multiturn_samples_alternate_user_assistant(self):
        recs = S.load_track_records("multiturn")
        self.assertEqual(len(recs), 1040)
        total_turns = 0
        for rec in recs:
            msgs = S.multiturn_messages(rec)
            turns = rec["turns"]
            total_turns += len(turns)
            self.assertEqual(len(msgs), len(turns) + 1)
            expected = ["user" if t["speaker"] == "A" else "assistant" for t in turns]
            self.assertEqual([m["role"] for m in msgs[1:]], expected)
        self.assertEqual(total_turns, 3312)


class StatsTests(unittest.TestCase):
    def test_stats_three_tracks_and_tension(self):
        records = ST.iter_records(ROOT / "data")
        s = ST.compute_stats(records)
        self.assertEqual(s["track_counts"], {
            "rewrite": 5000, "generative": 4600, "multiturn": 1040, "multiturn_turns": 3312,
            "long_horizon": 26, "long_horizon_turns": 240,
            "emotion_matrix": 100, "adversarial": 100,
        })
        self.assertEqual(sum(s["gen_by_tension"].values()), 4600)
        self.assertIn("explosive", s["gen_by_tension"])
        self.assertEqual(sum(s["mt_by_tension"].values()), 3312)
        # v1.4.0: style_shift:false인데 턴 style이 2종 이상이던 13대화를 true로 정합화 → 1,011/1,040 (97.2%)
        self.assertEqual(s["mt_style_shift_true"], 1011)
        self.assertEqual(round(s["mt_style_shift_ratio"], 1), 97.2)
        md = ST.render_markdown(s)
        self.assertIn("생성형", md)
        self.assertIn("멀티턴", md)
        self.assertIn("tension 분포", md)
        self.assertIn("style_shift", md)


if __name__ == "__main__":
    unittest.main(verbosity=2)
