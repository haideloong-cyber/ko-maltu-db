# -*- coding: utf-8 -*-
"""v1.2.0 테스트 — 하드 네거티브·Track E 전수 검수·방언 밈/email 경고·human 회귀셋 스캐폴드.

검증 항목
1. 규칙 10a/10b: avoid_examples 골격 정규화(마스킹)와 파일 내 5회 초과 반복·2단계 상투어 차단
2. 규칙 10c: 과장된 사투리 밈(`~잉`·`~당께요`·`~당께`·`~랑께`) 교차/남용 하드 오류 + 경고 집계
3. 규칙 10d: email 채널 인사·맺음말 분석 + 비치명 경고 집계
4. P0-2: Track E 20그룹 × 5감정 100건 — 47레코드 수정 회귀(지어낸 배경·방향 반전 제거, email 인사/맺음말)
5. P1-1: 하드 네거티브 재생성 데이터 불변식(골격 0·상투어 0·고유 20,000+·최대 반복 2·키워드 불변식)
6. P1-2: 방언 밈 정리(~잉 130→7, ~당께요 0) + dialect_jeolla 말투 표지 유지
7. P2: human 회귀셋 스캐폴드 — schema/data/human_regression/README/eval guide/examples 템플릿 + 검증기
8. Card/Docs/HF/Release: 버전 1.2.0, HF configs 16종, release_diff_v1.2.0, SHA256SUMS 41개 일치, provenance 정직
"""
from __future__ import annotations

import hashlib
import io
import json
import re
import sys
import tempfile
import unittest
from collections import Counter
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
EVAL = ROOT / "eval"
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))

import migrate_v1_2_0 as M  # noqa: E402
import validate as V  # noqa: E402

TEMPLATE_ROW = ROOT / "examples" / "human_regression_template.jsonl"
HUMAN_SCHEMA_PATH = ROOT / "schema" / "human_regression.schema.json"


def _load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


_INDEX = None
_ALL_PAIRS = None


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


def _all_pairs() -> list[tuple[str, str, dict]]:
    global _ALL_PAIRS
    if _ALL_PAIRS is None:
        pairs: list[tuple[str, str, dict]] = []
        for path in sorted(DATA.rglob("*.jsonl")):
            if "sheets" in path.parts or "human_regression" in path.parts:
                continue
            track = V.track_for_path(path, DATA)
            for idx, rec in enumerate(_load_jsonl(path), start=1):
                pairs.append((track, f"{path}:{idx}", rec))
        _ALL_PAIRS = pairs
    return _ALL_PAIRS


# ---------------------------------------------------------------------------
# 1) 규칙 10a/10b — avoid_examples 골격 반복 · 2단계 상투어
# ---------------------------------------------------------------------------
class AvoidSkeletonRuleTests(unittest.TestCase):
    def test_normalize_masks_category_quotes_slots_numbers_names(self):
        rec = {"category": "약속 취소"}
        sk1 = V.normalize_avoid_skeleton('"선생님", 약속 취소 건은 3시에 {player}에게 연락드립니다.', rec)
        sk2 = V.normalize_avoid_skeleton('"고객님", 약속 취소 건은 7시에 {item}에게 연락드립니다.', rec)
        self.assertIn("{CAT}", sk1)
        self.assertIn("{Q}", sk1)
        self.assertIn("{N}", sk1)
        self.assertIn("{SLOT}", sk1)
        self.assertNotIn("3시", sk1)
        self.assertNotIn("선생님", sk1)
        # 카테고리·따옴표·숫자·슬롯을 마스킹하면 같은 골격으로 모인다
        self.assertEqual(sk1, sk2)

    def test_six_same_skeletons_in_one_file_is_error(self):
        recs = [
            ("generative", f"data/x/same.jsonl:{i}", {
                "id": f"g{i}",
                "category": "일정 확인",
                "avoid_examples": [f"일정 확인에 대한 안내가 {i}번 필요합니다."],
            })
            for i in range(1, 7)
        ]
        errs = V.validate_avoid_example_skeletons(recs)
        self.assertEqual(len(errs), 1)
        self.assertIn("skeleton repeated 6 times in one file", errs[0])
        self.assertIn("max 5", errs[0])
        # 5회는 허용
        self.assertEqual(V.validate_avoid_example_skeletons(recs[:5]), [])
        # 다른 파일은 따로 센다
        other = [
            ("generative", "data/x/other.jsonl:1", {
                "id": "gx", "category": "일정 확인",
                "avoid_examples": ["일정 확인에 대한 안내가 9번 필요합니다."],
            })
        ]
        self.assertEqual(V.validate_avoid_example_skeletons(recs[:5] + other), [])

    def test_stage2_boilerplate_phrases_are_blocked(self):
        for phrase in ("문제로 도움이 필요합니다", "관련 문의를 접수하였습니다", "도움이 되셨길 바랍니다"):
            rec = {"id": "x", "category": "문의", "avoid_examples": [f"이건 {phrase}."]}
            errs = V.validate_avoid_example_skeletons([("generative", "data/x/a.jsonl:1", rec)])
            self.assertEqual(len(errs), 1, phrase)
            self.assertIn("blocked boilerplate phrase", errs[0])
        clean = {"id": "y", "category": "문의", "avoid_examples": ["저는 이 문의에 대해 확인하는 것이 가능합니다."]}
        self.assertEqual(V.validate_avoid_example_skeletons([("generative", "data/x/a.jsonl:1", clean)]), [])

    def test_dataset_has_zero_skeleton_and_boilerplate_violations(self):
        pairs = _all_pairs()
        self.assertEqual(V.validate_avoid_example_skeletons(pairs), [])
        per_file: dict[str, Counter] = {}
        exact: Counter = Counter()
        for _t, where, rec in pairs:
            file_key = where.rsplit(":", 1)[0]
            cnt = per_file.setdefault(file_key, Counter())
            for ex in rec.get("avoid_examples", []) or []:
                if isinstance(ex, str):
                    cnt[V.normalize_avoid_skeleton(ex, rec)] += 1
                    exact[ex] += 1
        max_skeleton = max(max(c.values()) for c in per_file.values())
        self.assertLessEqual(max_skeleton, V.AVOID_SKELETON_MAX_PER_FILE)
        self.assertLessEqual(max(exact.values()), 2)
        self.assertGreaterEqual(len(exact), 20000)
        for value in exact:
            for phrase in V.AVOID_STAGE2_BOILERPLATE_PHRASES:
                self.assertNotIn(phrase, value)

    def test_hard_negatives_use_micro_translationese_markers(self):
        # 재생성된 하드 네거티브가 정말 '미묘한 번역투' 표지를 쓰는지(샘플 확인)
        samples = [
            "저는 이 일정에 대해 확인하는 것이 가능합니다.",
            "그 문서는 어제 전달되어졌습니다. 정리되어졌어요.",
            "사람들이 모여서 이야기들 나누는 것이 가능해요.",
            "이 메시지를 통해 말씀드리면, 예약을 진행할게요.",
        ]
        markers = (
            "저는", "것이 가능", "되어졌", "에 의해", "사람들", "이야기들", "이 메시지를 통해",
            "진행할게요", "당신의", "에 관한",
        )
        for text in samples:
            self.assertTrue(any(m in text for m in markers), text)


# ---------------------------------------------------------------------------
# 2) 규칙 10c — 과장된 사투리 밈 남용
# ---------------------------------------------------------------------------
class DialectMemeRuleTests(unittest.TestCase):
    def test_meme_in_wrong_style_is_hard_error(self):
        rec = {"id": "g1", "style": "polite_neutral", "text": "그거 제가 맞게 할게요. 걱정 마랑께."}
        hits = V.find_dialect_meme_hits(rec)
        self.assertTrue(any(suffix == "랑께" for _st, _f, _w, suffix in hits))
        errs = V.validate_dialect_meme_cross([("generative", "g1", rec)])
        self.assertEqual(len(errs), 1)
        self.assertIn("only allowed in style 'dialect_jeolla'", errs[0])

    def test_two_memes_in_one_record_is_overuse(self):
        rec = {"id": "g2", "style": "dialect_jeolla", "text": "미안하다잉. 잘 가잉."}
        errs = V.validate_dialect_meme_cross([("generative", "g2", rec)])
        self.assertEqual(len(errs), 1)
        self.assertIn("overused in one record", errs[0])

    def test_single_meme_in_jeolla_is_allowed(self):
        rec = {"id": "g3", "style": "dialect_jeolla", "text": "미안하다잉. 천천히 와."}
        self.assertEqual(V.validate_dialect_meme_cross([("generative", "g3", rec)]), [])

    def test_turn_level_meme_checks(self):
        rec = {
            "id": "mt1",
            "turns": [
                {"turn": 1, "speaker": "A", "style": "polite_neutral", "text": "오늘 약속 잊지 마세요."},
                {"turn": 2, "speaker": "B", "style": "polite_warm", "text": "네, 맞게 할게요랑께."},
            ],
        }
        errs = V.validate_dialect_meme_cross([("multiturn", "mt1", rec)])
        self.assertEqual(len(errs), 1)

    def test_warning_only_for_overuse_in_dialect_style(self):
        # 파일당 6레코드 이상이면 경고(하드 오류 아님)
        recs = [
            ("generative", f"data/x/j.jsonl:{i}", {
                "id": f"j{i}", "style": "dialect_jeolla", "text": f"미안하다잉. 약속 {i}.",
            })
            for i in range(1, 7)
        ]
        self.assertEqual(V.validate_dialect_meme_cross(recs), [])
        warnings = V.collect_dialect_meme_warnings(recs)
        self.assertTrue(any("overuse warning" in w for w in warnings))

    def test_dataset_dialect_meme_clean(self):
        pairs = _all_pairs()
        self.assertEqual(V.validate_dialect_meme_cross(pairs), [])
        jeolla_ing: set[str] = set()
        dangkke_count = 0
        for _t, _w, rec in pairs:
            for _st, _f, _w2, suffix in V.find_dialect_meme_hits(rec):
                if suffix == "잉":
                    jeolla_ing.add(rec.get("id"))
                if suffix in ("당께요", "당게요"):
                    dangkke_count += 1
        # ~잉 밈 종결은 소수(의도 유지)만 남긴다 (v1.1.1 130건 → 7건)
        self.assertLessEqual(len(jeolla_ing), 10)
        self.assertEqual(dangkke_count, 0)
        # 문서·가이드에 없는 치환 문자열 확인: "왔당께요" 제거
        self.assertNotIn("왔당께요", json.dumps([r for _t, _w, r in pairs], ensure_ascii=False))

    def test_jeolla_records_keep_dialect_marker(self):
        # ~잉을 걷어낸 레코드도 전라도 말투 표지가 남아 있어야 한다 (style 점수 100%)
        for rid in ("p0028_dialect_jeolla", "p0031_dialect_jeolla", "p0089_dialect_jeolla", "p0120_dialect_jeolla"):
            text = _index()[rid]["text"]
            self.assertTrue(re.search(r"(잉|여\b|그려|라우|오메|아따|시방|구만|는디|했제|하소)", text), text)


# ---------------------------------------------------------------------------
# 3) 규칙 10d — email 채널 인사·맺음말 (비치명 경고)
# ---------------------------------------------------------------------------
class EmailChannelRuleTests(unittest.TestCase):
    def test_email_channel_status_detection(self):
        ok = {
            "id": "e1", "channel": "email", "style": "formal_deferential",
            "text": "안녕하십니까. 오늘 오후 다섯 시까지 보고서 초안을 제출해 주십시오. 감사합니다.",
        }
        st = V.email_channel_status(ok)
        self.assertTrue(st["has_greeting"])
        self.assertTrue(st["has_closing"])
        plain = {"id": "e2", "channel": "email", "style": "formal_soft", "text": "오늘 오후 다섯 시까지 제출해 주세요."}
        st2 = V.email_channel_status(plain)
        self.assertFalse(st2["has_greeting"])
        self.assertTrue(st2["has_closing"])
        nothing = {"id": "e3", "channel": "chat", "style": "formal_soft", "text": "안녕하세요. 감사합니다."}
        self.assertIsNone(V.email_channel_status(nothing))

    def test_email_warning_is_aggregated_and_non_fatal(self):
        pairs = [("generative", "p", {
            "id": "e1", "channel": "email", "style": "formal_soft", "text": "내용만 있는 메일 발화",
        })]
        warnings = V.collect_email_channel_warnings(pairs)
        self.assertTrue(any("email channel greeting/closing warning" in w for w in warnings))
        self.assertTrue(any("1/1 email record(s)" in w for w in warnings))

    def test_track_e_email_groups_have_greeting_and_closing(self):
        idx = _index()
        for rid in (
            "em0003_calm", "em0003_urgent", "em0003_cynical", "em0003_angry", "em0003_playful",
            "em0004_calm", "em0004_urgent", "em0004_cynical", "em0004_angry", "em0004_playful",
        ):
            rec = idx[rid]
            self.assertEqual(rec["channel"], "email")
            st = V.email_channel_status(rec)
            self.assertTrue(st["has_greeting"], rid)
            self.assertTrue(st["has_closing"], rid)

    def test_dataset_email_audit_numbers(self):
        pairs = _all_pairs()
        total = both = missing_both = 0
        for _t, _w, rec in pairs:
            st = V.email_channel_status(rec)
            if st is None:
                continue
            total += 1
            if st["has_greeting"] and st["has_closing"]:
                both += 1
            elif not st["has_greeting"] and not st["has_closing"]:
                missing_both += 1
        # v1.4.0: email 313→295 (비격식 10건 chat · 전화 상황 8건 spoken으로 정리),
        # v1.4.1: 메일 작성 상황 16건 email 편입 → email 311 · both 232 · 누락 64(방언 46 + 캐릭터 18)
        # v1.4.2: 비격식 이메일 4건 정비 → both 233 · 누락 61(방언 46 + 캐릭터 15)
        self.assertEqual(total, 311)
        self.assertEqual(both, 232)
        self.assertEqual(missing_both, 61)

    def test_validator_main_reports_warnings_but_exits_zero(self):
        buf_err = io.StringIO()
        buf_out = io.StringIO()
        from contextlib import redirect_stderr

        with redirect_stdout(buf_out), redirect_stderr(buf_err):
            rc = V.main([])
        self.assertEqual(rc, 0)
        err = buf_err.getvalue()
        self.assertIn("WARN: email channel greeting/closing warning", err)
        self.assertIn("WARN: dialect meme usage", err)
        self.assertIn("OK: 10866 records across 39 file(s)", buf_out.getvalue())


# ---------------------------------------------------------------------------
# 4) P0-2 — Track E 20그룹 × 5감정 100건 전수 검수
# ---------------------------------------------------------------------------
class TrackEReviewTests(unittest.TestCase):
    def test_emotion_matrix_structure_and_zero_translationese(self):
        recs = _load_jsonl(DATA / "emotion_matrix" / "emotion_matrix_v11.jsonl")
        self.assertEqual(len(recs), 100)
        schema = json.loads((ROOT / "schema" / "emotion_matrix.schema.json").read_text(encoding="utf-8"))
        for r in recs:
            self.assertEqual(V.validate_emotion_matrix_record(r, schema, r["id"]), [], r["id"])
            self.assertEqual(V.find_translationese(r["text"]), [], r["id"])
        self.assertEqual(V.validate_emotion_matrix_records([(r["id"], r) for r in recs]), [])

    def test_47_records_changed_with_before_after(self):
        self.assertEqual(len(M.TRACK_E_TEXT_FIX), 47)
        idx = _index()
        for rid, text in M.TRACK_E_TEXT_FIX.items():
            self.assertEqual(idx[rid]["text"], text, rid)
        # 짝지은 avoid_examples 수정 개수와 길이 보존
        self.assertGreaterEqual(len(M.TRACK_E_AVOID_FIX), 30)
        v160_rebalanced = {
            "em0009_angry": ["일정을 다시 한번 정확히 확인해 보시길 바랍니다.", "만나기로 한 시간과 장소를 틀리지 않도록 주의해 주시기 바랍니다."],
            "em0009_playful": ["익일 일정을 알림으로 설정해 두라는 점을 안내드립니다.", "잡아 둔 시간과 장소를 다시 확인해 주시기 바랍니다."],
        }
        for rid, avoid in M.TRACK_E_AVOID_FIX.items():
            expected = v160_rebalanced.get(rid, avoid)
            self.assertEqual(idx[rid]["avoid_examples"], expected, rid)
            self.assertGreaterEqual(len(avoid), 2, rid)

    def test_em0002_fabrication_and_direction_fixed(self):
        idx = _index()
        self.assertEqual(
            idx["em0002_angry"]["text"],
            "이사 도와주셔서 고맙긴 한데, 그렇게 무리하시면 저는 화가 나요. 다치시면 어떡해요?",
        )
        self.assertNotIn("연락도 없이", idx["em0002_angry"]["text"])
        self.assertNotIn("늦게 오시면", idx["em0002_angry"]["text"])
        playful = idx["em0002_playful"]["text"]
        self.assertTrue(playful.startswith("단골님"))
        self.assertNotIn("사장님", playful)
        self.assertIn("빵집", playful)  # 화자=빵집 사장
        # cynical은 감사 의도 유지
        self.assertEqual(
            idx["em0002_cynical"]["text"],
            "이사 도와주셔서 고맙긴 한데, 평소에도 이렇게 도와주시면 좋았겠어요.",
        )

    def test_fabricated_backstory_removed_across_groups(self):
        idx = _index()
        removed = {
            "em0001_cynical": ["바쁘신 척하시는 건가요?",
                               "바쁘신 척"],
            "em0001_angry": ["며칠이나 연락이 없으면 저도 화가 나요"],
            "em0003_cynical": ["네 번이나"],
            "em0003_angry": ["다음 회의 진행이 불가능"],
            "em0004_cynical": ["업무 범위 밖"],
            "em0004_angry": ["갑작스러운 요청", "일정을 지켜 주세요"],
            "em0005_urgent": ["오늘 예약 마감"],
            "em0005_angry": ["놀자고 할 때마다"],
            "em0006_cynical": ["항상 느리잖아"],
            "em0007_urgent": ["오늘 예약해야 돼"],
            "em0007_angry": ["자꾸 비싼 데만"],
            "em0008_angry": ["지난번에도"],
            "em0009_cynical": ["또 장소 헷갈리는"],
            "em0009_angry": ["몇 번을 말해야"],
            "em0009_playful": ["파티"],
            "em0010_cynical": ["항상 똑같구나"],
            "em0011_angry": ["몇 번을 말해야"],
            "em0012_cynical": ["백업도 없이"],
            "em0012_angry": ["시험용으로 보는 태도"],
            "em0012_playful": ["방금 누르셨다면"],
            "em0013_cynical": ["아죠?"],
            "em0014_angry": ["같은 변명"],
            "em0015_cynical": ["안내도 없었던"],
            "em0015_angry": ["같은 지연이 반복"],
            "em0016_urgent": ["해가 지기 전에"],
            "em0016_cynical": ["그 먼 길", "헛걸음"],
            "em0016_angry": ["길을 묻는 말씀도 없이"],
            "em0017_cynical": ["다른 안은"],
            "em0017_angry": ["이전 순서는"],
            "em0018_urgent": ["얼른 달려왔지"],
            "em0018_angry": ["공부 안 하는 줄만 알았더니"],
            "em0019_calm": ["토요일"],
            "em0019_angry": ["지난번에도 말했잖아"],
            "em0020_urgent": ["거래처에서 전화 왔어"],
            "em0020_angry": ["보고가 늦으면"],
        }
        for rid, phrases in removed.items():
            text = idx[rid]["text"]
            for phrase in phrases:
                self.assertNotIn(phrase, text, f"{rid}: {phrase}")

    def test_group_facts_and_direction_spot_checks(self):
        idx = _index()
        # 같은 그룹 5감정은 같은 사건·같은 방향: em0005(캠핑 초대), em0009(내일 7시 강남역), em0019(깜짝 파티)
        for emo in ("calm", "urgent", "cynical", "angry", "playful"):
            self.assertIn("강남역" if emo != "angry" else "강남역", idx[f"em0009_{emo}"]["text"])
        for emo in ("calm", "urgent", "cynical", "angry", "playful"):
            self.assertIn("일곱 시", idx[f"em0009_{emo}"]["text"])
            self.assertIn("강남역", idx[f"em0009_{emo}"]["text"])
            self.assertTrue(
                any(k in idx[f"em0005_{emo}"]["text"] for k in ("캠핑", "자리", "바비큐")),
                emo,
            )
        self.assertIn("캠핑", idx["em0005_angry"]["text"])
        # em0001은 "가끔 연락하는 지인" 톤 (해요체 유지)
        for emo in ("calm", "urgent", "cynical", "angry", "playful"):
            self.assertTrue(idx[f"em0001_{emo}"]["text"].rstrip("?.!").endswith(("요", "죠", "네요", "까요", "어요", "세요", "가요")), emo)

    def test_group_consistency_fields_unchanged(self):
        recs = _load_jsonl(DATA / "emotion_matrix" / "emotion_matrix_v11.jsonl")
        by_group: dict[str, set] = {}
        for r in recs:
            by_group.setdefault(r["group_id"], set()).add(
                (r["domain"], r["category"], r["situation"], r["channel"], r["relationship"], r["style"], r["intent_code"])
            )
        for gid, vals in by_group.items():
            self.assertEqual(len(vals), 1, gid)


# ---------------------------------------------------------------------------
# 5) P1-1 — 하드 네거티브 재생성 데이터 불변식
# ---------------------------------------------------------------------------
class HardNegativeMigrationTests(unittest.TestCase):
    def test_migration_is_idempotent_on_current_data(self):
        report = M.migrate(DATA, apply=False)
        self.assertEqual(report["avoid"]["replaced_total"], 0)
        self.assertEqual(report["track_e_changed"], [])
        self.assertEqual(sum(report["dialect_changed"].values()), 0)
        problems = report["problems"]
        self.assertEqual(problems["skeleton_errors"], 0)
        self.assertEqual(problems["boilerplate_errors"], 0)
        self.assertEqual(problems["hygiene_errors"], 0)
        self.assertEqual(problems["dialect_meme_errors"], 0)
        self.assertEqual(problems["over_repeat"], 0)
        self.assertEqual(problems["max_repeat"], 1)
        self.assertGreaterEqual(problems["unique_avoid_strings"], 20000)

    def test_generator_prefers_gold_based_hard_negatives(self):
        rec = {
            "id": "gx_casual_friend", "style": "casual_friend", "category": "약속 취소",
            "text": "오늘 약속 취소해야 할 것 같아. 미안해.",
        }
        tiers = M._candidate_pool(rec, None)
        self.assertGreaterEqual(len(tiers), 2)
        gold_pool = tiers[0]
        self.assertTrue(any("미안" in c for c in gold_pool))
        # 변형은 원문과 달라야 한다
        self.assertTrue(all(c != rec["text"] for c in gold_pool))

    def test_generator_transforms_are_subtle_and_grammatical(self):
        self.assertEqual(
            M._transform_capability("다음 주로 옮길 수 있을까요?"),
            "다음 주로 옮기는 것이 가능할까요?",
        )
        self.assertIsNone(M._transform_capability("그럴 수 있어."))
        self.assertEqual(M._transform_doeeojyeotda("카드가 두 번 결제됐어요."), "카드가 두 번 결제되어졌어요.")
        self.assertEqual(M._transform_by_phrase("교통 체증으로 인해 늦었어요."), "교통 체증에 의해 늦었어요.")
        self.assertEqual(M._transform_plural("사람이 많아요."), "사람들이 많아요.")
        self.assertIn("진행", M._transform_progress("예약해 주세요."))
        self.assertEqual(M._transform_dangsin("네가 하면 돼."), "당신이 하면 돼.")

    def test_generated_candidates_pass_hygiene(self):
        for rid in (
            "g0201_customer_support", "g4481_polite_neutral", "g4201_polite_neutral",
            "p0025_dialect_jeolla", "m0061", "g4364_polite_warm",
        ):
            rec = _index()[rid]
            for ex in rec["avoid_examples"]:
                self.assertFalse(V.find_avoid_stage2_boilerplate(ex), (rid, ex))
                self.assertIsNone(V.find_meta_wrapper(ex), (rid, ex))
                self.assertEqual(M.placeholder_lib.find_literal_josa_errors(ex), [], (rid, ex))
                self.assertNotIn("“", ex)
                self.assertNotIn('"', ex)
                self.assertGreaterEqual(len(ex), 4)

    def test_avoid_examples_hygiene_and_dedup(self):
        pairs = _all_pairs()
        self.assertEqual(V.validate_avoid_example_hygiene(pairs), [])
        self.assertEqual(V.validate_avoid_example_quality(pairs), [])
        self.assertEqual(V.validate_dialect_ending_cross(pairs), [])

    def test_v09_keyword_invariants_kept_after_replacement(self):
        sr = _load_jsonl(DATA / "generative" / "short_reactions_v9.jsonl")
        for r in sr:
            self.assertTrue(
                any(k in a for a in r["avoid_examples"] for k in ("설명드리겠습니다", "안내드리겠습니다", "문의해 주시기 바랍니다", "답변을 드리겠습니다")),
                r["id"],
            )
            self.assertFalse(any("도움이 되셨길" in a for a in r["avoid_examples"]), r["id"])
        ref = _load_jsonl(DATA / "generative" / "in_character_refusal_v9.jsonl")
        for r in ref:
            self.assertGreaterEqual(len(r["avoid_examples"]), 2)
            for a in r["avoid_examples"]:
                self.assertTrue(
                    V.AI_REGRESSION_MARKER_RE.search(a) or V.OUT_OF_CHARACTER_MARKER_RE.search(a),
                    (r["id"], a),
                )
            self.assertTrue(any(V.AI_REGRESSION_MARKER_RE.search(a) for a in r["avoid_examples"]), r["id"])


# ---------------------------------------------------------------------------
# 6) P1-2 — 방언 밈 정리
# ---------------------------------------------------------------------------
class DialectCleanupTests(unittest.TestCase):
    def test_jeolla_ing_trimmed_from_130_to_handful(self):
        recs = [r for _t, _w, r in _all_pairs() if r.get("style") == "dialect_jeolla"]
        self.assertEqual(len(recs), 289)  # long_horizon lh0019 포함(턴에 dialect_jeolla)
        text_recs = [r for r in recs if "text" in r]
        self.assertEqual(len(text_recs), 288)
        with_ing = [r["id"] for r in text_recs if re.search(r"잉(?=[\s.!?…~ㅋㅎ,)\]\"'”’]|$)", r["text"])]
        self.assertEqual(len(with_ing), 6)  # v1.3.1에서 g3231 정중한 말투 다듬기로 7→6
        # 유지한 의도적 사용은 DIALECT_MEME_KEEP_IDS 부분집합
        self.assertTrue(set(with_ing).issubset(set(M.DIALECT_MEME_KEEP_IDS)))

    def test_dialect_text_fix_applied(self):
        idx = _index()
        self.assertEqual(idx["p0028_dialect_jeolla"]["text"], "회의를 삼십 분만 늦춰도 되겠어? 미안허여.")
        self.assertEqual(idx["p0120_dialect_jeolla"]["text"], "이번 주말에 온 가족이 외식하자. 오메, 맛집으로 가자.")  # v1.5.2 역할 반전 교정
        self.assertEqual(len(M.DIALECT_TEXT_FIX), 25)

    def test_dialect_style_score_100(self):
        import eval_style as E

        records = E.load_records()
        preds = [{"id": rid, "text": rec["text"]} for rid, rec in records.items()]
        report = E.evaluate(preds, records)
        self.assertEqual(report["style"]["rate"], 100.0)
        self.assertEqual(report["avoid"]["rate"], 100.0)
        self.assertEqual(report["copy"]["rate"], 100.0)
        self.assertEqual(report["violations"], [])


# ---------------------------------------------------------------------------
# 7) P2 — human 회귀셋 스캐폴드 (ZERO fake human data)
# ---------------------------------------------------------------------------
class HumanRegressionScaffoldTests(unittest.TestCase):
    def test_scaffold_files_exist(self):
        self.assertTrue(HUMAN_SCHEMA_PATH.exists())
        self.assertTrue((DATA / "human_regression" / "README.md").exists())
        self.assertTrue((EVAL / "HUMAN_REGRESSION_GUIDE.md").exists())
        self.assertTrue(TEMPLATE_ROW.exists())
        schema = json.loads(HUMAN_SCHEMA_PATH.read_text(encoding="utf-8"))
        for field in ("id", "record_type", "style", "domain", "channel", "situation", "ai_text", "human_text", "reason", "source", "provenance", "verified"):
            self.assertIn(field, schema["properties"])
        self.assertEqual(schema["properties"]["provenance"]["enum"], ["human"])

    def test_no_human_data_in_data_dir(self):
        # data/ 안에 human 회귀쌍 JSONL은 0건 (가짜 human 데이터 금지)
        self.assertEqual(sorted(p.name for p in (DATA / "human_regression").glob("*.jsonl")), ["golden_108_v1.5.1.jsonl"])  # v1.5.2: 검수 108건 골든 회귀 스냅샷 편입 (human_regression 쌍은 0건)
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
        # 템플릿은 examples/ (data/ 밖)에만 존재
        self.assertIn("examples", str(TEMPLATE_ROW))

    def test_template_row_validates_against_schema(self):
        schema = json.loads(HUMAN_SCHEMA_PATH.read_text(encoding="utf-8"))
        rows = _load_jsonl(TEMPLATE_ROW)
        self.assertEqual(len(rows), 1)
        self.assertEqual(V.validate_human_regression_record(rows[0], schema), [])
        self.assertEqual(rows[0]["provenance"], "human")

    def test_human_regression_validator_rules(self):
        schema = json.loads(HUMAN_SCHEMA_PATH.read_text(encoding="utf-8"))
        row = _load_jsonl(TEMPLATE_ROW)[0]
        # provenance 위조 불가
        bad = dict(row, provenance="synthetic_edited")
        self.assertTrue(any("'provenance' must be 'human'" in e for e in V.validate_human_regression_record(bad, schema)))
        # 고친 것이 없는 쌍 불가
        same = dict(row, human_text=row["ai_text"])
        self.assertTrue(any("must differ from 'ai_text'" in e for e in V.validate_human_regression_record(same, schema)))
        # verified false 불가
        noverify = dict(row, verified=False)
        self.assertTrue(V.validate_human_regression_record(noverify, schema))
        # 중복 id·쌍 불가
        dup_id = [("a:1", row), ("a:2", dict(row, id=row["id"]))]
        self.assertTrue(any("duplicate id" in e for e in V.validate_human_regression_records(dup_id)))
        dup_pair = [("a:1", row), ("a:2", dict(row, id="hr0002"))]
        self.assertTrue(any("duplicate (ai_text, human_text)" in e for e in V.validate_human_regression_records(dup_pair)))

    def test_guide_and_readme_document_the_format(self):
        guide = (EVAL / "HUMAN_REGRESSION_GUIDE.md").read_text(encoding="utf-8")
        for needle in ("human_regression", "provenance", "ai_text", "human_text", "hr0001", "30~50", "가짜"):
            self.assertIn(needle, guide, needle)
        readme = (DATA / "human_regression" / "README.md").read_text(encoding="utf-8")
        for needle in ("human_regression", "provenance", "ai_text", "human_text", "hr0001"):
            self.assertIn(needle, readme, needle)

    def test_dataset_validator_skips_empty_human_dir_and_counts_39_files(self):
        errors, pairs, files = V.validate_dataset(DATA)
        self.assertEqual(errors, [])
        self.assertEqual(files, 39)
        self.assertNotIn("human_regression", pairs)


# ---------------------------------------------------------------------------
# 8) Card / Docs / Release 산출물
# ---------------------------------------------------------------------------
class ReleaseV120Tests(unittest.TestCase):
    def test_release_diff_artifact_v111_to_v120(self):
        md_path = EVAL / "archive" / "release_diff_v1.2.0.md"
        json_path = EVAL / "archive" / "release_diff_v1.2.0.json"
        self.assertTrue(md_path.exists())
        self.assertTrue(json_path.exists())
        d = json.loads(json_path.read_text(encoding="utf-8"))
        self.assertEqual(d["from_label"], "v1.1.1")
        self.assertEqual(d["to_label"], "v1.2.0")
        self.assertEqual(d["total"], {"prev": 10866, "cur": 10866, "delta": 0})
        self.assertEqual(d["files"]["added"], [])
        self.assertEqual(d["files"]["removed"], [])
        self.assertGreaterEqual(len(d["files"]["changed"]), 25)
        self.assertIn("data/emotion_matrix/emotion_matrix_v11.jsonl", d["files"]["changed"])
        md = md_path.read_text(encoding="utf-8")
        self.assertIn("v1.1.1 → v1.2.0", md)

    def test_sha256sums_41_files_all_match(self):
        lines = [l.strip() for l in (DATA / "SHA256SUMS").read_text(encoding="utf-8").splitlines() if l.strip()]
        self.assertEqual(len(lines), 41)
        for line in lines:
            digest, rel = line.split(None, 1)
            rel = rel.strip()
            self.assertEqual(hashlib.sha256((ROOT / rel).read_bytes()).hexdigest(), digest, rel)

    def test_version_bumped_to_1_2_0_everywhere(self):
        citation = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
        self.assertIn("version: 1.6.0", citation)
        self.assertIn("v1.2.0 is a data-quality and regression-scaffolding release", citation)
        self.assertIn('version = "1.6.0"', (ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        import ko_maltu

        self.assertEqual(ko_maltu.__version__, "1.6.0")
        import export_game_prompts as GP

        self.assertEqual(GP.DATA_VERSION, "v1.6.0")
        sample = json.loads((ROOT / "examples" / "game_prompts_sample.json").read_text(encoding="utf-8"))
        self.assertEqual(sample["data_version"], "v1.6.0")

    def test_docs_mention_v120(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8") + "\n" + (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        for needle in (
            "v1.2.0",
            "version-v1.6.0-blue",
            "eval/archive/release_diff_v1.2.0.md",
            "migrate_v1_2_0.py",
            "HUMAN_REGRESSION_GUIDE.md",
            "human_regression.schema.json",
            "3,548",
            "47개 레코드",
            "configs` 16종",
            "10,866건",
        ):
            self.assertIn(needle, readme, needle)
        card = (ROOT / "dataset_card" / "README.md").read_text(encoding="utf-8")
        for needle in (
            "v1.2.0",
            "10,866건",
            "long_horizon_v11",
            "emotion_matrix_v11",
            "noise_oof_defense_v11",
            "configs` 16종",
            "config_name: long_horizon_v11",
            "config_name: emotion_matrix_v11",
            "config_name: noise_oof_defense_v11",
            "human_regression",
        ):
            self.assertIn(needle, card, needle)
        self.assertNotIn("v1.0.1 파일 기준", card)
        self.assertEqual(card.count("  - config_name: "), 16)
        contrib = (ROOT / "CONTRIBUTING.md").read_text(encoding="utf-8")
        for needle in ("v1.2.0", "migrate_v1_2_0.py", "human_regression", "HUMAN_REGRESSION_GUIDE.md", "골격"):
            self.assertIn(needle, contrib, needle)

    def test_provenance_stays_honest(self):
        count = 0
        human = 0
        for _t, _w, rec in _all_pairs():
            prov = rec.get("provenance")
            self.assertIn(prov, ("synthetic_edited", "human"), rec.get("id"))
            if prov == "human":
                self.assertIs(rec.get("reviewed_by_native"), True)
                human += 1
            else:
                self.assertNotIn("reviewed_by_native", rec)
            count += 1
        self.assertEqual(count, 10866)
        self.assertEqual(human, 108)
        sheets = _load_jsonl(DATA / "sheets" / "virtual_sheets_train.jsonl") + _load_jsonl(DATA / "sheets" / "virtual_sheets_eval_unseen.jsonl")
        for sheet in sheets:
            self.assertEqual(sheet.get("provenance"), "synthetic_edited")


if __name__ == "__main__":
    unittest.main()
