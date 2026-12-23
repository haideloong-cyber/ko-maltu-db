#!/usr/bin/env python3
"""scripts/eval_style.py 경량 평가 하네스 단위 테스트.

표준 unittest 기반이라 pytest에서도 그대로 실행된다.
    python3 -m unittest discover -s tests -v
    pytest tests/ -v
"""

from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import eval_style as E  # noqa: E402


def polite_record(**overrides) -> dict:
    rec = {
        "id": "s9001_polite_neutral",
        "group_id": "s9001",
        "domain": "schedule",
        "category": "약속 시간 변경",
        "situation": "테스트용 약속 시간 변경 상황",
        "channel": "chat",
        "relationship": "지인",
        "emotion": "미안함",
        "style": "polite_neutral",
        "base_text": "오늘 약속을 30분만 늦출 수 있을까요?",
        "text": "오늘 약속 시간을 30분만 늦춰 주실 수 있을까요?",
        "avoid_examples": [
            "오늘 약속 시간을 30분 연기하는 것이 가능합니다.",
            "금일 약속 시간의 30분 연기를 요청드립니다.",
        ],
        "source": "original_seed",
        "verified": True,
    }
    rec.update(overrides)
    return rec


def casual_record(**overrides) -> dict:
    rec = {
        "id": "s9002_casual_friend",
        "group_id": "s9002",
        "domain": "schedule",
        "category": "약속 날짜 조율",
        "situation": "테스트용 약속 날짜 조율 상황",
        "channel": "chat",
        "relationship": "친한 친구",
        "emotion": "편안함",
        "style": "casual_friend",
        "base_text": "이번 주에 밥 한 번 먹자.",
        "text": "이번 주에 밥 한 번 먹자. 너 수요일이나 목요일 어때?",
        "avoid_examples": ["금주 중 식사 약속을 위한 가능 일정을 회신 바랍니다."],
        "source": "original_seed",
        "verified": True,
    }
    rec.update(overrides)
    return rec


class AvoidExampleTests(unittest.TestCase):
    def test_good_prediction_avoids_avoid_examples(self):
        rec = polite_record()
        self.assertEqual(E.avoid_violations("오늘 약속 30분만 늦춰도 될까요?", rec), [])

    def test_exact_avoid_example_copy_detected(self):
        rec = polite_record()
        bad = rec["avoid_examples"][0]
        violations = E.avoid_violations(bad, rec)
        self.assertTrue(any(v["type"] == "exact" for v in violations), violations)

    def test_avoid_example_embedded_in_prediction_detected(self):
        rec = polite_record()
        pred = "안녕하세요. " + rec["avoid_examples"][0] + " 확인 부탁드려요."
        violations = E.avoid_violations(pred, rec)
        self.assertTrue(any(v["type"] == "exact" for v in violations), violations)

    def test_avoid_example_phrase_overlap_detected(self):
        rec = polite_record()
        # avoid_example의 번역투 핵심 구문을 바꿔 쓴 경우
        pred = "오늘 약속 시간을 30분 연기하는 것이 가능한지 알려 주세요."
        violations = E.avoid_violations(pred, rec)
        self.assertTrue(any(v["type"] == "phrase" for v in violations), violations)

    def test_unrelated_natural_prediction_not_flagged(self):
        rec = polite_record()
        pred = "안녕하세요, 오늘 약속 시간을 30분만 늦춰도 될까요? 지금 출발하면 조금 늦을 것 같아요."
        self.assertEqual(E.avoid_violations(pred, rec), [])


class StyleMatchTests(unittest.TestCase):
    def test_polite_neutral_matches_haeyo_ending(self):
        self.assertTrue(E.style_matches("polite_neutral", "오늘 약속 30분만 늦춰도 될까요?"))
        self.assertTrue(E.style_matches("polite_neutral", "오늘 약속 시간을 30분만 늦춰 주실 수 있을까요?"))

    def test_polite_neutral_rejects_banmal(self):
        self.assertFalse(E.style_matches("polite_neutral", "오늘 30분 늦어질 듯. 그때 맞춰 와."))

    def test_casual_friend_rejects_formal_ending(self):
        self.assertFalse(
            E.style_matches("casual_friend", "이번 주에 식사 일정을 조율하고자 합니다.")
        )

    def test_customer_support_matches_guidance_style(self):
        text = "네, 안녕하세요. 예약 확인됐습니다. 오후 세 시에 도와드릴게요."
        self.assertTrue(E.style_matches("customer_support", text))

    def test_chat_short_accepts_short_message(self):
        self.assertTrue(E.style_matches("chat_short", "오늘 약속 30분 늦을 듯 미안"))

    def test_historical_gentle_matches_hao_ending(self):
        self.assertTrue(E.style_matches("historical_gentle", "그대가 흘린 땀은 하늘이 알고 있소."))


class BaseCopyTests(unittest.TestCase):
    def test_base_text_copy_detected(self):
        rec = polite_record()
        self.assertTrue(E.is_base_copy(rec["base_text"], rec))

    def test_base_text_whitespace_variant_detected(self):
        rec = polite_record()
        self.assertTrue(E.is_base_copy("오늘  약속을 30분만 늦출 수 있을까요?", rec))

    def test_rewritten_text_not_copy(self):
        rec = polite_record()
        self.assertFalse(E.is_base_copy(rec["text"], rec))

    def test_punctuation_or_emoji_difference_not_exact_copy(self):
        rec = polite_record(
            base_text="내일 발표인데 너무 긴장돼.",
            text="내일 발표인데 너무 긴장돼 ㅠ",
        )
        self.assertFalse(E.is_base_copy(rec["text"], rec))


class EvaluateTests(unittest.TestCase):
    def setUp(self):
        self.records = {
            "s9001_polite_neutral": polite_record(),
            "s9002_casual_friend": casual_record(),
        }

    def test_all_good_predictions_score_100(self):
        preds = [
            {"id": "s9001_polite_neutral", "text": "오늘 약속 30분만 늦춰도 될까요?"},
            {"id": "s9002_casual_friend", "text": "이번 주에 밥 먹자. 목요일 어때?"},
        ]
        report = E.evaluate(preds, self.records)
        self.assertEqual(report["matched"], 2)
        self.assertEqual(report["avoid"]["rate"], 100.0)
        self.assertEqual(report["style"]["rate"], 100.0)
        self.assertEqual(report["copy"]["rate"], 100.0)
        self.assertEqual(report["violations"], [])

    def test_mixed_predictions_are_scored_exactly(self):
        preds = [
            {"id": "s9001_polite_neutral", "text": "오늘 약속 30분만 늦춰도 될까요?"},  # 전부 통과
            {"id": "s9001_polite_neutral", "text": "오늘 약속 시간을 30분 연기하는 것이 가능한지 알려 주세요."},  # avoid 위반
            {"id": "s9001_polite_neutral", "text": "오늘 약속을 30분만 늦출 수 있을까요?"},  # base_text 복사
            {"id": "s9002_casual_friend", "text": "이번 주에 식사 일정을 조율하고자 합니다."},  # 스타일 불일치
        ]
        report = E.evaluate(preds, self.records)
        self.assertEqual(report["matched"], 4)
        self.assertEqual(report["avoid"]["passed"], 3)
        self.assertEqual(report["avoid"]["rate"], 75.0)
        self.assertEqual(report["style"]["passed"], 3)
        self.assertEqual(report["style"]["rate"], 75.0)
        self.assertEqual(report["copy"]["passed"], 3)
        self.assertEqual(report["copy"]["rate"], 75.0)

        by_id = {}
        for v in report["violations"]:
            by_id.setdefault(v["id"], []).append(v)
        # 두 번째 polite 예측은 avoid만 위반
        polite_violations = [v for v in report["violations"] if v["id"] == "s9001_polite_neutral"]
        self.assertEqual(len(polite_violations), 2)
        self.assertTrue(any(not v["avoid_ok"] and v["style_ok"] and not v["base_copy"] for v in polite_violations))
        self.assertTrue(any(v["base_copy"] and v["avoid_ok"] and v["style_ok"] for v in polite_violations))
        casual_violations = [v for v in report["violations"] if v["id"] == "s9002_casual_friend"]
        self.assertEqual(len(casual_violations), 1)
        self.assertFalse(casual_violations[0]["style_ok"])
        self.assertTrue(casual_violations[0]["avoid_ok"])
        self.assertFalse(casual_violations[0]["base_copy"])

    def test_unmatched_id_is_reported_not_crashed(self):
        preds = [
            {"id": "s9999_polite_neutral", "text": "안녕하세요?"},
            {"id": "s9001_polite_neutral", "text": "오늘 약속 30분만 늦춰도 될까요?"},
        ]
        report = E.evaluate(preds, self.records)
        self.assertEqual(report["total_predictions"], 2)
        self.assertEqual(report["matched"], 1)
        self.assertEqual(report["unmatched"], 1)
        self.assertEqual(report["unmatched_ids"], ["s9999_polite_neutral"])

    def test_style_groups_and_by_style_breakdown(self):
        preds = [
            {"id": "s9001_polite_neutral", "text": "오늘 약속 30분만 늦춰도 될까요?"},
            {"id": "s9002_casual_friend", "text": "이번 주에 식사 일정을 조율하고자 합니다."},
        ]
        report = E.evaluate(preds, self.records)
        by_style = {row["style"]: row for row in report["style"]["by_style"]}
        self.assertEqual(by_style["polite_neutral"]["rate"], 100.0)
        self.assertEqual(by_style["casual_friend"]["rate"], 0.0)
        core = [row for row in report["style"]["by_group"] if row["group"] == "일상 18종"][0]
        self.assertEqual(core["total"], 2)
        self.assertEqual(core["passed"], 1)
        self.assertEqual(core["rate"], 50.0)


class PredictionLoadingTests(unittest.TestCase):
    def test_loads_text_and_pred_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "preds.jsonl"
            path.write_text(
                "\n".join(
                    [
                        json.dumps({"id": "s9001_polite_neutral", "text": "오늘 약속 30분만 늦춰도 될까요?"}, ensure_ascii=False),
                        json.dumps({"id": "s9002_casual_friend", "pred": "이번 주에 밥 먹자. 목요일 어때?"}, ensure_ascii=False),
                        "",
                    ]
                ),
                encoding="utf-8",
            )
            preds = E.load_predictions(path)
        self.assertEqual(len(preds), 2)
        self.assertEqual(preds[0]["text"], "오늘 약속 30분만 늦춰도 될까요?")
        self.assertEqual(preds[1], {"id": "s9002_casual_friend", "text": "이번 주에 밥 먹자. 목요일 어때?"})

    def test_invalid_prediction_line_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.jsonl"
            path.write_text(json.dumps({"id": "s9001_polite_neutral"}, ensure_ascii=False) + "\n", encoding="utf-8")
            with self.assertRaises(SystemExit):
                E.load_predictions(path)


class CliAndRepoTests(unittest.TestCase):
    def test_cli_predictions_file_outputs_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            pred_path = Path(tmp) / "preds.jsonl"
            pred_path.write_text(
                json.dumps({"id": "s0001_polite_neutral", "text": "오늘 약속 30분만 늦춰도 될까요?"}, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            out_path = Path(tmp) / "report.json"
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = E.main(["--predictions", str(pred_path), "--json", str(out_path)])
            self.assertEqual(rc, 0)
            output = buf.getvalue()
            self.assertIn("avoid_examples", output)
            report = json.loads(out_path.read_text(encoding="utf-8"))
            self.assertEqual(report["matched"], 1)
            self.assertEqual(report["avoid"]["rate"], 100.0)

    def test_self_test_passes_on_repo_dataset(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = E.main(["--self-test"])
        output = buf.getvalue()
        self.assertEqual(rc, 0, output)
        self.assertIn("SELF-TEST PASS", output)
        self.assertIn("avoid_examples` 회피율**: 100.0%", output)
        self.assertIn("base_text` 복사 회피율**: 100.0%", output)

    def test_repo_dataset_gold_scores_100(self):
        records = E.load_records()
        self.assertEqual(len(records), 1140)
        preds = [{"id": rid, "text": rec["text"]} for rid, rec in records.items()]
        report = E.evaluate(preds, records)
        self.assertEqual(report["matched"], 1140)
        self.assertEqual(report["avoid"]["rate"], 100.0)
        self.assertEqual(report["style"]["rate"], 100.0)
        self.assertEqual(report["copy"]["rate"], 100.0)
        self.assertEqual(report["violations"], [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
