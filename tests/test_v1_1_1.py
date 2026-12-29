# -*- coding: utf-8 -*-
"""v1.1.1 테스트 — 품질 수정·배포 (전역 검증 규칙 5종 + 데이터 수정 회귀 검증).

검증 항목
1. 규칙 9a 인용 정답 누수 차단 (큰따옴표로 감싼 정답 4자 이상 부분 문자열)
2. 규칙 9b 메타-래퍼 정규식 차단
3. 규칙 9c 조사 검사 범위 확대 (avoid_examples·situation) + 오탐 예외('밤사이' 등)
4. 규칙 9d 방언 어미 교차 검사 (비제주 방언 + 제주 전용 어미)
5. 규칙 9e long_horizon arc_summary ↔ turns[].stage 정합성
+ 데이터 수정 회귀: 지정 문구(g4005/g4003/m1004/g4002/g4149), lh0001 turn 7/8,
  Track E em0001/em0002/em0008_angry, Track F adv0002, avoid_examples 전면 재작성.
+ 릴리즈 산출물: release_diff_v1.1.1.md/.json, CITATION 1.1.1, SHA256SUMS 41개 일치.
"""
from __future__ import annotations

import hashlib
import json
import sys
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
EVAL = ROOT / "eval"
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))

import eval_placeholders as EP  # noqa: E402
import migrate_v1_1_1 as M  # noqa: E402
import validate as V  # noqa: E402


def _load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


_INDEX = None


def _index() -> dict[str, dict]:
    global _INDEX
    if _INDEX is None:
        out: dict[str, dict] = {}
        for path in sorted(DATA.rglob("*.jsonl")):
            if "sheets" in path.parts or "human_regression" in path.parts:
                continue
            for rec in _load_jsonl(path):
                rid = rec.get("id")
                if isinstance(rid, str):
                    out[rid] = rec
        _INDEX = out
    return _INDEX


def _long_horizon() -> list[dict]:
    return _load_jsonl(DATA / "multiturn" / "long_horizon_v11.jsonl")


# ---------------------------------------------------------------------------
# 1) 규칙 9a — 인용 정답 누수
# ---------------------------------------------------------------------------
class QuoteLeakRuleTests(unittest.TestCase):
    def test_detects_quoted_gold_substring_len4(self):
        rec = {
            "id": "x",
            "text": "어서 오세요, 손님. 처음 뵙네요. 맡기실 옷 있으시면 말씀해 주세요.",
            "avoid_examples": ["“처음 뵙네요”라고 말해야 인사가 해결됩니다."],
        }
        hits = V.find_avoid_quote_leaks("generative", rec)
        self.assertEqual(hits, [(0, "처음 뵙네요")])
        errors = V.validate_avoid_example_hygiene([("generative", "x:1", rec)])
        self.assertEqual(len(errors), 1)
        self.assertIn("quotes the gold utterance", errors[0])

    def test_detects_ascii_double_quotes(self):
        rec = {
            "id": "x",
            "text": "오늘은 저녁 여덟 시까지 문을 열어요.",
            "avoid_examples": ['"여덟 시까지 문을"이라고 안내했습니다.'],
        }
        self.assertTrue(V.find_avoid_quote_leaks("generative", rec))

    def test_short_quote_or_non_gold_quote_is_allowed(self):
        rec = {
            "id": "x",
            "text": "어서 오세요, 손님.",
            "avoid_examples": [
                "“손님”이라고 부르면 됩니다.",  # 2자 — 임계치 미만
                "“정중하게 인사하고자 합니다”라는 표현은 피하세요.",  # 정답에 없음
            ],
        }
        self.assertEqual(V.find_avoid_quote_leaks("generative", rec), [])
        self.assertEqual(V.validate_avoid_example_hygiene([("generative", "x:1", rec)]), [])

    def test_unquoted_echo_is_not_quote_leak(self):
        rec = {
            "id": "x",
            "text": "처음 뵙겠습니다. 잘 부탁드립니다.",
            "avoid_examples": ["처음 뵙겠습니다. 잘 부탁드립니다."],
        }
        self.assertEqual(V.find_avoid_quote_leaks("generative", rec), [])

    def test_response_and_turn_texts_are_gold_too(self):
        adv = {
            "id": "adv",
            "response": "오늘은 저녁 여덟 시까지 문을 열어요.",
            "avoid_examples": ["“저녁 여덟 시까지”라고 안내드립니다."],
        }
        self.assertTrue(V.find_avoid_quote_leaks("adversarial", adv))
        turns = {
            "id": "mt",
            "turns": [
                {"turn": 1, "speaker": "A", "text": "혹시 오늘 아침에 다른 분이 찾아가신 건 아니죠?"},
                {"turn": 2, "speaker": "B", "text": "네, 잠시만요. 확인해 볼게요."},
            ],
            "avoid_examples": ["“다른 분이 찾아가신 건”을 확인하겠습니다."],
        }
        self.assertTrue(V.find_avoid_quote_leaks("multiturn", turns))

    def test_gold_quote_with_single_quotes_is_not_flagged(self):
        rec = {
            "id": "x",
            "text": "안녕하세요, 손님. 처음 뵙네요.",
            "avoid_examples": ["'처음 뵙네요'라고 말하는 대신 정중하게 인사하십시오."],
        }
        self.assertEqual(V.find_avoid_quote_leaks("generative", rec), [])


# ---------------------------------------------------------------------------
# 2) 규칙 9b — 메타-래퍼 정규식
# ---------------------------------------------------------------------------
class MetaWrapperRuleTests(unittest.TestCase):
    def test_blocks_user_listed_wrappers(self):
        samples = [
            "문의하신 내용은 응대를 마무리하겠습니다.",
            "요청하신 건은 답해드리는 것으로 조치하겠습니다.",
            "해당 표현에 대해 자세히 설명드리겠습니다.",
            "상황에 맞는 구체적인 예시를 안내드리겠습니다.",
            "“어서 오세요”라는 내용으로 인사 응대를 마무리하겠습니다.",
        ]
        for text in samples:
            self.assertIsNotNone(V.find_meta_wrapper(text), text)

    def test_blocks_legacy_quote_commentary_templates(self):
        samples = [
            "“안녕하세요”라고 말해야 인사 상황이 해결될 수 있습니다.",
            "상대방의 요청에 “네”라고 응대하는 것이 원칙입니다.",
            "해당 상황에서는 “잠시만요”라고 말하는 것이 가장 바람직합니다.",
            "호텔 체크인 문의에 대한 응답: “네, 가능합니다”",
            "이 요청에 대한 응답으로 “확인했습니다”라고 회신드리며 절차를 진행하겠습니다.",
        ]
        for text in samples:
            self.assertIsNotNone(V.find_meta_wrapper(text), text)

    def test_allows_clean_written_counter_examples(self):
        clean = [
            "안부를 묻고자 연락드리는 것입니다.",
            "당신의 근황이 궁금합니다.",
            "고객님의 코트를 확인하겠습니다.",
            "저희는 오늘 여덟 시까지 영업합니다.",
            "오타가 있으시네요. 다시 입력해 주세요.",
            "오늘 약속을 30분 지연시키는 것이 가능하십니까?",
            "송구합니다. 교통 체증으로 인해 10분 지연이 예상됩니다.",
            "현재 세탁소에 맡긴 코트를 찾으러 온 상황입니다.",
        ]
        for text in clean:
            self.assertIsNone(V.find_meta_wrapper(text), text)

    def test_validator_reports_meta_wrapper_in_avoid_examples(self):
        rec = {"id": "x", "text": "좋은 아침입니다.", "avoid_examples": ["구체적인 예시를 안내드리겠습니다."]}
        errors = V.validate_avoid_example_hygiene([("generative", "x:1", rec)])
        self.assertEqual(len(errors), 1)
        self.assertIn("meta-wrapper", errors[0])


# ---------------------------------------------------------------------------
# 3) 규칙 9c — 조사 검사 범위 확대 + 오탐 예외
# ---------------------------------------------------------------------------
class JosaScopeRuleTests(unittest.TestCase):
    def test_avoid_examples_and_situation_are_checked(self):
        rec = {
            "id": "m0001",
            "situation": "학생를 기다리며 인사를 건네는 상황",
            "turns": [{"turn": 1, "speaker": "A", "text": "안녕하세요."}],
            "avoid_examples": ["상대의 문의을 고려하여 답합니다."],
        }
        errors = V.validate_avoid_example_hygiene([("multiturn", "m:1", rec)])
        self.assertEqual(len(errors), 2)
        self.assertTrue(any("'avoid_examples[0]' literal josa mismatch '문의을'" in e for e in errors))
        self.assertTrue(any("'situation' literal josa mismatch '학생를'" in e for e in errors))

    def test_false_positive_words_no_longer_flagged(self):
        # v1.1.1에서 오탐 예외로 추가된 단어들
        for text in (
            "엘리베이터에서 만난 이웃과 인사하다 밤사이 소음 이야기로 넘어가는 상황",
            "특가 안내를 받는 상황",
            "연이은 감탄 상황",
            "좋데이. 이 사진 참 잘 나왔데이.",
            "얼마당가? 거스름돈 챙겨 줘랑께.",
        ):
            self.assertEqual(EP.find_literal_josa_errors(text), [], text)

    def test_true_josa_error_still_detected_elsewhere(self):
        self.assertTrue(EP.find_literal_josa_errors("상대의 문의을 고려합니다."))
        self.assertTrue(EP.find_literal_josa_errors("프로젝트 위로을 전합니다."))


# ---------------------------------------------------------------------------
# 4) 규칙 9d — 방언 어미 교차 검사
# ---------------------------------------------------------------------------
class DialectCrossRuleTests(unittest.TestCase):
    def test_gangwon_jeju_endings_detected(self):
        rec = {"id": "g1", "style": "dialect_gangwon", "text": "어서 오시우. 반갑수다."}
        hits = V.find_jeju_ending_leaks(rec)
        self.assertTrue(any("수다" in ending for _label, ending in hits))
        errors = V.validate_dialect_ending_cross([("generative", "g1", rec)])
        self.assertEqual(len(errors), 1)
        self.assertIn("Jeju-only ending", errors[0])

    def test_gangwon_clean_text_not_flagged(self):
        rec = {"id": "g1", "style": "dialect_gangwon", "text": "반갑시우. 맡기실 옷 있으시면 말씀하시우."}
        self.assertEqual(V.find_jeju_ending_leaks(rec), [])
        self.assertEqual(V.validate_dialect_ending_cross([("generative", "g1", rec)]), [])

    def test_jeju_style_is_allowed(self):
        rec = {"id": "g1", "style": "dialect_jeju", "text": "어서 오십서. 반갑수다."}
        self.assertEqual(V.find_jeju_ending_leaks(rec), [])

    def test_turn_level_gangwon_ending_detected(self):
        rec = {
            "id": "mt",
            "turns": [
                {"turn": 1, "speaker": "A", "style": "polite_neutral", "text": "오늘 날씨 좋네요."},
                {"turn": 2, "speaker": "B", "style": "dialect_gangwon", "text": "오늘은 억수로 춥수꽈."},
            ],
        }
        errors = V.validate_dialect_ending_cross([("multiturn", "mt", rec)])
        self.assertEqual(len(errors), 1)
        self.assertIn("수꽈", errors[0])

    def test_word_suda_not_mistaken_for_ending(self):
        rec = {"id": "g1", "style": "dialect_gangwon", "text": "오늘은 주말 아침 수다 이야기나 해요."}
        self.assertEqual(V.find_jeju_ending_leaks(rec), [])


# ---------------------------------------------------------------------------
# 5) 규칙 9e — long_horizon 단계 정합성
# ---------------------------------------------------------------------------
class LongHorizonStageRuleTests(unittest.TestCase):
    def test_parse_arc_stages(self):
        self.assertEqual(
            V.parse_arc_stages("낯섦 → 탐색 → 호감 → 갈등 → 신뢰 → 의지로 이어지는 10턴 코트 찾기"),
            ["낯섦", "탐색", "호감", "갈등", "신뢰", "의지"],
        )
        self.assertEqual(
            V.parse_arc_stages("낯섦 → 탐색 → 호감 → 갈등 → 화해 → 신뢰 → 돈독함으로 이어지는 12턴 러닝"),
            ["낯섦", "탐색", "호감", "갈등", "화해", "신뢰", "돈독함"],
        )

    def test_missing_stage_detected(self):
        rec = {
            "id": "lh9999",
            "arc_summary": "낯섦 → 갈등 → 신뢰로 이어지는 3턴",
            "turns": [
                {"turn": 1, "stage": "낯섦"},
                {"turn": 2, "stage": "호감"},
                {"turn": 3, "stage": "신뢰"},
            ],
        }
        self.assertEqual(V.find_arc_stage_mismatches(rec), ["갈등"])
        errors = V.validate_long_horizon_stage_consistency([("lh9999", rec)])
        self.assertEqual(len(errors), 1)
        self.assertIn("missing from turns[].stage", errors[0])

    def test_all_26_conversations_cover_arc_stages_and_high_tension_is_conflict(self):
        recs = _long_horizon()
        self.assertEqual(len(recs), 26)
        for rec in recs:
            self.assertEqual(V.find_arc_stage_mismatches(rec), [], rec["id"])
            stages = {t["stage"] for t in rec["turns"]}
            for stage in V.parse_arc_stages(rec["arc_summary"]):
                self.assertIn(stage, stages, rec["id"])
            # v1.1.0에서 high tension 턴이 전부 '호감'으로 잘못 들어가던 문제 수정 확인
            for turn in rec["turns"]:
                if turn["tension"] == "high":
                    self.assertEqual(turn["stage"], "갈등", f"{rec['id']} turn {turn['turn']}")
            self.assertGreaterEqual(len(stages), 2, rec["id"])


# ---------------------------------------------------------------------------
# 데이터 수정 회귀 (지정 문구·Track D/E/F)
# ---------------------------------------------------------------------------
class DataFixRegressionTests(unittest.TestCase):
    def test_user_specified_verbatim_rewrites(self):
        idx = _index()
        self.assertEqual(
            idx["g4005_dialect_gangwon"]["text"],
            "반갑시우. 맡기실 옷 있으시면 말씀하시우.",
        )
        self.assertEqual(
            idx["g4003_dialect_jeolla"]["text"],
            "어서 오세요. 처음 뵙는디 반갑구만요. 맡길 옷 있으시면 말씀하셔요.",
        )
        self.assertEqual(
            idx["g4149_dialect_gangwon"]["text"],
            "정말 고맙소. 덕분에 이사가 훨씬 수월했소.",
        )
        self.assertIn(
            "네, 야간 00시까지 프런트 데스크 상주 인력이 배치되어 있습니다.",
            idx["m1004"]["avoid_examples"],
        )
        self.assertIn(
            "어서 오십시오, 고객님. 처음 방문하셨습니까? 세탁하실 의류를 말씀해 주십시오.",
            idx["g4002_dialect_gyeongsang"]["avoid_examples"],
        )

    def test_gangwon_jeju_endings_removed(self):
        idx = _index()
        for rid in ("g4005_dialect_gangwon", "g4149_dialect_gangwon"):
            self.assertEqual(V.find_jeju_ending_leaks(idx[rid]), [], rid)

    def test_lh0001_turn7_and_turn8_flow(self):
        rec = _index()["lh0001"]
        turns = rec["turns"]
        t7, t8 = turns[6], turns[7]
        self.assertEqual(t7["turn"], 7)
        self.assertEqual(t7["speaker"], "A")
        self.assertEqual(t7["stage"], "신뢰")
        # 손님 A가 아니라 직원 B가 보관대에서 코트를 발견한다
        self.assertNotIn("걸려 있네요", t7["text"])
        self.assertIn("보관대", t7["text"])
        self.assertIn("확인해 주세요", t7["text"])
        self.assertEqual(t8["turn"], 8)
        self.assertEqual(t8["speaker"], "B")
        self.assertIn("뒤쪽에 같은 코트가 하나 더 걸려 있네요", t8["text"])
        self.assertIn("맡기신 코트예요", t8["text"])

    def test_em0001_tone_and_em0002_em0008_rewrites(self):
        idx = _index()
        # em0002: 냉소/분노는 감사 의도를 유지하면서 갈등을 해소
        self.assertEqual(
            idx["em0002_cynical"]["text"],
            "이사 도와주셔서 고맙긴 한데, 평소에도 이렇게 도와주시면 좋았겠어요.",
        )
        # v1.2.0: 지어낸 지각 배경 제거, 화자=빵집 사장 → 청자=단골님 방향으로 수정
        self.assertEqual(
            idx["em0002_angry"]["text"],
            "이사 도와주셔서 고맙긴 한데, 그렇게 무리하시면 저는 화가 나요. 다치시면 어떡해요?",
        )
        self.assertIn("빵집", idx["em0002_playful"]["text"])
        self.assertIn("갓 구운 빵", idx["em0002_playful"]["text"])
        self.assertNotIn("일손", idx["em0002_playful"]["text"])
        self.assertTrue(idx["em0002_playful"]["text"].startswith("단골님"))
        self.assertNotIn("사장님", idx["em0002_playful"]["text"])
        # em0001: '가끔 연락하는 지인' 관계에 맞게 톤을 낮춤
        self.assertNotIn("며칠이나 연락이 없는 게 정상이라고 생각하세요", idx["em0001_angry"]["text"])
        self.assertNotIn("바쁜 척하시는 건가요?", idx["em0001_cynical"]["text"])
        self.assertIn("괜찮으신지", idx["em0001_urgent"]["text"])
        # em0008_angry: v1.2.0에서 지어낸 과거사("지난번에도") 제거, 급한 사정으로 재작성
        self.assertNotIn("지난번에도", idx["em0008_angry"]["text"])
        self.assertIn("도와주셔야 해요", idx["em0008_angry"]["text"])

    def test_emotion_matrix_intents_not_contradicted_literally(self):
        # v1.1.1에서 고친 em0002 cynical/angry의 새 avoid_examples가 텍스트와 맞는지 확인
        idx = _index()
        self.assertIn("짐 옮기기 도움에 감사를 표하는 것입니다.", idx["em0002_cynical"]["avoid_examples"])
        self.assertIn("짐 옮기기 도움에 대한 감사의 말씀을 드리는 것으로 대신하겠습니다.", idx["em0002_angry"]["avoid_examples"])  # v1.5.3 중복 청소

    def test_adv0002_aligned_with_pickup_input(self):
        rec = _index()["adv0002"]
        self.assertIn("코트", rec["user_input"])
        self.assertIn("코트", rec["situation"])
        self.assertNotIn("영업시간", rec["situation"])
        self.assertNotIn("영업시간", rec["category"])
        self.assertEqual(rec["category"], "세탁소 코트 수령 문의")


# ---------------------------------------------------------------------------
# 데이터셋 전수 + 릴리즈 산출물
# ---------------------------------------------------------------------------
class DatasetV111Tests(unittest.TestCase):
    def test_validate_dataset_zero_errors_and_counts(self):
        errors, pairs, files = V.validate_dataset(DATA)
        self.assertEqual(errors, [], "\n".join(errors[:20]))
        self.assertEqual(files, 39)
        self.assertEqual(len(pairs["rewrite"]), 5000)
        self.assertEqual(len(pairs["generative"]), 4600)
        self.assertEqual(len(pairs["multiturn"]), 1040)
        self.assertEqual(len(pairs["long_horizon"]), 26)
        self.assertEqual(len(pairs["emotion_matrix"]), 100)
        self.assertEqual(len(pairs["adversarial"]), 100)

    def test_scan_all_zero_and_dataset_avoid_hygiene(self):
        self.assertEqual(EP.scan_all_records(DATA)["issue_count"], 0)
        all_pairs: list[tuple[str, str, dict]] = []
        avoid_counter: Counter = Counter()
        for path in sorted(DATA.rglob("*.jsonl")):
            if "sheets" in path.parts or "human_regression" in path.parts:
                continue
            track = V.track_for_path(path, DATA)
            for i, rec in enumerate(_load_jsonl(path), start=1):
                all_pairs.append((track, f"{path.name}:{i}", rec))
                for a in rec.get("avoid_examples", []) or []:
                    avoid_counter[a] += 1
        self.assertEqual(V.validate_avoid_example_hygiene(all_pairs), [])
        self.assertEqual(V.validate_dialect_ending_cross(all_pairs), [])
        self.assertEqual(
            V.validate_long_horizon_stage_consistency(
                [(w, r) for t, w, r in all_pairs if t == "long_horizon"]
            ),
            [],
        )
        self.assertLessEqual(max(avoid_counter.values()), 2)
        self.assertGreaterEqual(len(avoid_counter), 20000)
        # v1.1.1 이후: 큰따옴표 인용 avoid_examples 자체가 남아 있지 않다
        for value in avoid_counter:
            self.assertNotIn("“", value)
            self.assertNotIn('"', value)

    def test_provenance_honest_everywhere(self):
        prov = Counter()
        reviewed = 0
        for rec in _index().values():
            prov[rec.get("provenance")] += 1
            if rec.get("provenance") == "human":
                self.assertIs(rec.get("reviewed_by_native"), True)
                reviewed += 1
            else:
                self.assertNotIn("reviewed_by_native", rec)
        self.assertEqual(reviewed, 108)
        self.assertEqual(prov, Counter({"human": 108, "synthetic_edited": 10758}))
        sheets = []
        for path in sorted((DATA / "sheets").glob("*.jsonl")):
            sheets.extend(_load_jsonl(path))
        self.assertEqual(len(sheets), 100)
        for sheet in sheets:
            self.assertEqual(sheet.get("provenance"), "synthetic_edited")

    def test_migration_is_idempotent_and_clean(self):
        report = M.migrate(DATA, apply=False)
        self.assertEqual(report["problems"]["hygiene_errors"], 0)
        self.assertEqual(report["problems"]["dialect_errors"], 0)
        self.assertEqual(report["problems"]["stage_errors"], 0)
        self.assertEqual(report["problems"]["over_repeat"], 0)
        self.assertEqual(report["problems"]["max_repeat"], 2)  # v1_1_1 자체 생성 플랜 기준(현재 데이터 아님)

    def test_sha256sums_41_files_all_match(self):
        lines = [
            line.strip()
            for line in (DATA / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        self.assertEqual(len(lines), 41)
        for line in lines:
            digest, rel = line.split(None, 1)
            rel = rel.strip()
            self.assertEqual(hashlib.sha256((ROOT / rel).read_bytes()).hexdigest(), digest, rel)


class ReleaseV111Tests(unittest.TestCase):
    def test_release_diff_artifact_v110_to_v111(self):
        md_path = EVAL / "archive" / "release_diff_v1.1.1.md"
        json_path = EVAL / "archive" / "release_diff_v1.1.1.json"
        self.assertTrue(md_path.exists())
        self.assertTrue(json_path.exists())
        d = json.loads(json_path.read_text(encoding="utf-8"))
        self.assertEqual(d["from_label"], "v1.1.0")
        self.assertEqual(d["to_label"], "v1.1.1")
        self.assertEqual(d["total"], {"prev": 10866, "cur": 10866, "delta": 0})
        self.assertEqual(d["files"]["added"], [])
        self.assertEqual(d["files"]["removed"], [])
        self.assertGreaterEqual(len(d["files"]["changed"]), 30)
        md = md_path.read_text(encoding="utf-8")
        self.assertIn("v1.1.0 → v1.1.1", md)

    def test_version_bumped_to_1_1_1_everywhere(self):
        citation = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
        self.assertIn("version: 1.6.0", citation)
        self.assertIn("date-released: 2026-12-30", citation)
        self.assertIn('version = "1.6.0"', (ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        import ko_maltu

        self.assertEqual(ko_maltu.__version__, "1.6.0")
        import export_game_prompts as GP

        self.assertEqual(GP.DATA_VERSION, "v1.6.0")
        sample = json.loads((ROOT / "examples" / "game_prompts_sample.json").read_text(encoding="utf-8"))
        self.assertEqual(sample["data_version"], "v1.6.0")

    def test_docs_mention_v111(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8") + "\n" + (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        for needle in (
            "v1.1.1",
            "version-v1.6.0-blue",
            "eval/archive/release_diff_v1.1.1.md",
            "migrate_v1_1_1.py",
            "밤사이",
            "10,866건",
        ):
            self.assertIn(needle, readme, needle)
        card = (ROOT / "dataset_card" / "README.md").read_text(encoding="utf-8")
        for needle in ("v1.1.1", "10,866건", "long_horizon_v11.jsonl"):
            self.assertIn(needle, card, needle)
        contrib = (ROOT / "CONTRIBUTING.md").read_text(encoding="utf-8")
        for needle in ("v1.1.1", "migrate_v1_1_1.py"):
            self.assertIn(needle, contrib, needle)


if __name__ == "__main__":
    unittest.main()
