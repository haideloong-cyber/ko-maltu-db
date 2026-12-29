# -*- coding: utf-8 -*-
"""v1.2.1 테스트 — 기계적 스플라이스 정리 · 지정 문구 수정 · 방지 규칙 3종.

검증 항목
1. 전 39개 데이터 파일 `avoid_examples`에 v1.2.0 기계적 스플라이스(절 삽입형 · 경유 삽입형 ·
   `당신의 …` 접두 · 주어 접두/삽입 · `…대응이 필요하다고 판단됩니다` 상투어) 0건
2. 김재현님 지정 문구 수정 (`g4005` · `g4003` · `g4201` · `em0002_playful` · `m1002` ·
   `lh0003` Turn 1 · `g0203_polite_warm`)
3. `validate.py` 방지 규칙 3종 — 카테고리/연락 스플라이스 · 주어만 덧붙이기 · long_horizon 자기 호출
4. `scripts/migrate_v1_2_0.py` 버그 3개 수정(접두·삽입 후보 0 · derived 이중 스플라이싱 0 · 레코드별 flagged 인덱스)
5. `scripts/migrate_v1_2_1.py` 멱등성 · 카운트 불변식(고유 ≥20,000 · 최대 반복 2 · 골격 ≤5)
6. 버전 1.2.1 · release_diff_v1.2.1 · SHA256SUMS 41개 · 문서/CITATION · provenance 정직
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import unittest
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
EVAL = ROOT / "eval"
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))

import migrate_v1_2_0 as M120  # noqa: E402
import migrate_v1_2_1 as M121  # noqa: E402
import validate as V  # noqa: E402


def _load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


_INDEX: dict[str, dict] | None = None
_ALL_PAIRS: list[tuple[str, str, dict]] | None = None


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
# 1) 전역 스플라이스 0건
# ---------------------------------------------------------------------------
class SpliceCleanupTests(unittest.TestCase):
    def test_zero_mechanical_splices_across_all_39_files(self):
        found: list[tuple[str, str, str, str]] = []
        for track, where, rec in _all_pairs():
            for i, ex in enumerate(rec.get("avoid_examples", []) or []):
                if not isinstance(ex, str):
                    continue
                kind = M121.classify_splice(rec, ex)
                if kind:
                    found.append((where, str(rec.get("id")), kind, ex))
        self.assertEqual(found, [], "\n".join(str(x) for x in found[:20]))

    def test_zero_judgment_boilerplate_across_all_files(self):
        hits = []
        for _t, _w, rec in _all_pairs():
            for ex in rec.get("avoid_examples", []) or []:
                if isinstance(ex, str) and "대응이 필요하다고 판단됩니다" in ex:
                    hits.append((rec.get("id"), ex))
        self.assertEqual(hits, [])

    def test_zero_splice_phrases_anywhere_in_avoid_examples(self):
        banned = (
            "말씀드리면,",
            "전달드리면,",
            "메시지를 통해",
            "연락을 통해",
            "말씀을 통해",
            "내용을 통해",
            "건을 통해",
            "말씀들을 전달드리는",
            "말씀을 전달드리는",
        )
        hits = []
        for _t, _w, rec in _all_pairs():
            for ex in rec.get("avoid_examples", []) or []:
                if not isinstance(ex, str):
                    continue
                for phrase in banned:
                    if phrase in ex:
                        hits.append((rec.get("id"), phrase, ex))
        self.assertEqual(hits, [], "\n".join(str(x) for x in hits[:20]))

    def test_avoid_examples_counts_and_uniqueness(self):
        exact: Counter[str] = Counter()
        per_file: dict[str, Counter[str]] = {}
        for _t, where, rec in _all_pairs():
            file_key = where.rsplit(":", 1)[0]
            cnt = per_file.setdefault(file_key, Counter())
            for ex in rec.get("avoid_examples", []) or []:
                if isinstance(ex, str):
                    exact[ex] += 1
                    cnt[V.normalize_avoid_skeleton(ex, rec)] += 1
        self.assertEqual(sum(exact.values()), 20476)
        self.assertEqual(len(exact), 20476)
        self.assertLessEqual(max(exact.values()), 2)
        self.assertGreaterEqual(len(exact), 20000)
        self.assertLessEqual(max(max(c.values()) for c in per_file.values()), V.AVOID_SKELETON_MAX_PER_FILE)

    def test_v09_keyword_invariants_kept(self):
        sr = _load_jsonl(DATA / "generative" / "short_reactions_v9.jsonl")
        for r in sr:
            self.assertTrue(
                any(k in a for a in r["avoid_examples"] for k in ("설명드리겠습니다", "안내드리겠습니다", "문의해 주시기 바랍니다", "답변을 드리겠습니다")),
                r["id"],
            )
        ref = _load_jsonl(DATA / "generative" / "in_character_refusal_v9.jsonl")
        for r in ref:
            self.assertGreaterEqual(len(r["avoid_examples"]), 2)
            for a in r["avoid_examples"]:
                self.assertTrue(
                    V.AI_REGRESSION_MARKER_RE.search(a) or V.OUT_OF_CHARACTER_MARKER_RE.search(a),
                    (r["id"], a),
                )
            self.assertTrue(any(V.AI_REGRESSION_MARKER_RE.search(a) for a in r["avoid_examples"]), r["id"])
        vals = Counter()
        for fn in ("short_reactions_v9.jsonl", "placeholder_josa_v9.jsonl", "in_character_refusal_v9.jsonl"):
            for r in _load_jsonl(DATA / "generative" / fn):
                for a in r["avoid_examples"]:
                    vals[a] += 1
        self.assertEqual(len(vals), 800)


# ---------------------------------------------------------------------------
# 2) 지정 문구 수정
# ---------------------------------------------------------------------------
class SpecifiedFixesTests(unittest.TestCase):
    def test_g4005_dialect_gangwon_splice_fixed(self):
        rec = _index()["g4005_dialect_gangwon"]
        self.assertEqual(rec["text"], "반갑시우. 맡기실 옷 있으시면 말씀하시우.")
        for ex in rec["avoid_examples"]:
            self.assertNotIn("저는 반갑시우", ex)
            self.assertNotIn("말씀드리면", ex)
            self.assertNotIn("당신의", ex)
        self.assertIn("반갑시우. 맡기실 옷들 있으시면 말씀하시우.", rec["avoid_examples"])

    def test_g4003_dialect_jeolla_splice_fixed(self):
        rec = _index()["g4003_dialect_jeolla"]
        self.assertEqual(rec["text"], "어서 오세요. 처음 뵙는디 반갑구만요. 맡길 옷 있으시면 말씀하셔요.")
        for ex in rec["avoid_examples"]:
            self.assertNotIn("당신의 세탁소 첫 방문 인사", ex)
            self.assertNotIn("말씀드리면", ex)
        self.assertIn("어서 오세요. 처음 뵙는디 반갑구만요. 맡길 옷들 있으시면 말씀하셔요.", rec["avoid_examples"])

    def test_g4201_polite_neutral_exact_user_line(self):
        rec = _index()["g4201_polite_neutral"]
        self.assertEqual(rec["text"], "네, 알겠습니다.")
        self.assertEqual(rec["avoid_examples"][0], "확인하였습니다. 요청하신 사항을 처리하도록 하겠습니다.")
        for ex in rec["avoid_examples"]:
            self.assertNotIn("전달드리면", ex)
            self.assertNotIn("말씀드리면", ex)

    def test_em0002_playful_exact_user_wording(self):
        rec = _index()["em0002_playful"]
        self.assertEqual(
            rec["text"],
            "단골님, 이사 도와주셔서 정말 살았어요! 다음에 저희 빵집에 오시면 갓 구운 빵 하나 꼭 챙겨 드릴게요.",
        )
        self.assertNotIn("일손", rec["text"])
        self.assertNotIn("사장님", rec["text"])
        self.assertTrue(rec["text"].startswith("단골님"))
        self.assertEqual(V.find_translationese(rec["text"]), [])

    def test_m1002_boilerplate_replaced_with_clean_counterpart(self):
        rec = _index()["m1002"]
        for ex in rec["avoid_examples"]:
            self.assertNotIn("대응이 필요하다고 판단됩니다", ex)
        self.assertIn("안녕하세요, 행사용 도시락 쉰 인분 견적을 받아 보는 것이 가능할까요?", rec["avoid_examples"])

    def test_lh0003_turn1_self_call_fixed(self):
        rec = _index()["lh0003"]
        self.assertEqual(rec["participants"][0], "민재")
        self.assertEqual(rec["turns"][0]["speaker"], "A")
        self.assertEqual(rec["turns"][0]["text"], "도현아, 오늘은 같이 오 분 페이스로 열 킬로미터 완주해 보자.")
        self.assertFalse(rec["turns"][0]["text"].startswith("민재"))

    def test_g0203_polite_warm_fixed(self):
        rec = _index()["g0203_polite_warm"]
        self.assertEqual(rec["text"], "안녕하세요! 아침에 뵈니까 반갑네요. 오늘도 좋은 하루 보내세요.")


# ---------------------------------------------------------------------------
# 3) validate.py 방지 규칙 3종
# ---------------------------------------------------------------------------
class PreventionRuleTests(unittest.TestCase):
    def test_rule1_category_splice_synthetic(self):
        rec = {
            "id": "x",
            "category": "약속 취소",
            "avoid_examples": ["약속 취소에 대해 말씀드리면, 오늘 못 만나요."],
        }
        errs = V.validate_avoid_example_splices([("generative", "data/x/a.jsonl:1", rec)])
        self.assertEqual(len(errs), 1)
        self.assertIn("mechanical splice", errs[0])
        # 삽입문 없는 깨끗한 문어체 대조문은 통과
        clean = {"id": "y", "category": "약속 취소", "avoid_examples": ["약속 취소에 관한 안내를 진행하고자 합니다."]}
        self.assertEqual(V.validate_avoid_example_splices([("generative", "data/x/a.jsonl:1", clean)]), [])
        # '이 연락을 통해' · '을 통해 말씀드리면' 도 차단
        for bad in ("이 연락을 통해 확인을 요청드립니다.", "약속 취소를 통해 말씀드리면, 오늘 못 만나요."):
            rec2 = {"id": "z", "category": "약속 취소", "avoid_examples": [bad]}
            self.assertTrue(V.validate_avoid_example_splices([("generative", "data/x/a.jsonl:1", rec2)]), bad)

    def test_rule2_subject_only_prefix_synthetic(self):
        rec = {
            "id": "x",
            "text": "아프시면 병원에 가 보세요. 제가 진단하면 안 되죠.",
            "avoid_examples": ["저는 아프시면 병원에 가 보세요. 제가 진단하면 안 되죠."],
        }
        errs = V.validate_avoid_example_splices([("generative", "data/x/a.jsonl:1", rec)])
        self.assertEqual(len(errs), 1)
        self.assertIn("only prepends a subject pronoun", errs[0])
        # '당신은' · '나는' 도 차단
        for pron in ("나는", "당신은"):
            rec_bad = dict(rec, avoid_examples=[f"{pron} 아프시면 병원에 가 보세요. 제가 진단하면 안 되죠."])
            self.assertTrue(V.validate_avoid_example_splices([("generative", "data/x/a.jsonl:1", rec_bad)]), pron)
        # 문장이 충분히 바뀐 번역투 변형은 통과
        rec_ok = dict(rec, avoid_examples=["저는 아프시면 병원에 가시는 것이 가능해요. 제가 진단하면 안 되죠."])
        self.assertEqual(V.validate_avoid_example_splices([("generative", "data/x/a.jsonl:1", rec_ok)]), [])
        # 멀티턴은 턴 text 기준으로도 잡는다
        mt = {
            "id": "m",
            "turns": [{"turn": 1, "speaker": "A", "text": "안녕하세요."}, {"turn": 2, "speaker": "B", "text": "네, 반갑습니다. 무엇을 도와드릴까요?"}],
            "avoid_examples": ["저는 네, 반갑습니다. 무엇을 도와드릴까요?"],
        }
        self.assertTrue(V.validate_avoid_example_splices([("multiturn", "data/x/m.jsonl:1", mt)]))

    def test_rule3_long_horizon_self_call_synthetic(self):
        rec = {
            "id": "lhx",
            "participants": ["민재", "러닝크루 멤버 도현"],
            "turns": [
                {"turn": 1, "speaker": "A", "text": "민재, 오늘은 같이 뛰어 보자."},
                {"turn": 2, "speaker": "B", "text": "좋아."},
                {"turn": 3, "speaker": "B", "text": "도현아, 같이 가자."},
            ],
        }
        errs = V.validate_long_horizon_self_call([("data/x/lh.jsonl:1", rec)])
        self.assertEqual(len(errs), 1)
        self.assertIn("participants[0] own name", errs[0])
        self.assertIn("민재", errs[0])
        # 상대(B) 이름으로 부르는 정상 턴·B가 자기 이름을 3인칭으로 말하는 턴은 통과
        ok = {
            "id": "lhy",
            "participants": ["민재", "러닝크루 멤버 도현"],
            "turns": [
                {"turn": 1, "speaker": "A", "text": "도현아, 오늘은 같이 뛰어 보자."},
                {"turn": 2, "speaker": "B", "text": "민재, 나는 좀 느릴 거야."},
            ],
        }
        self.assertEqual(V.validate_long_horizon_self_call([("data/x/lh.jsonl:1", ok)]), [])

    def test_dataset_zero_errors_for_all_three_rules(self):
        pairs = _all_pairs()
        self.assertEqual(V.validate_avoid_example_splices(pairs), [])
        lh_pairs = [(w, r) for t, w, r in pairs if t == "long_horizon"]
        self.assertEqual(len(lh_pairs), 26)
        self.assertEqual(V.validate_long_horizon_self_call(lh_pairs), [])


# ---------------------------------------------------------------------------
# 4) migrate_v1_2_0.py 버그 3개 수정
# ---------------------------------------------------------------------------
class MigrateV120BugFixTests(unittest.TestCase):
    def test_gold_candidates_have_no_prefix_or_splice_templates(self):
        rec = {
            "id": "gx_casual_friend",
            "style": "casual_friend",
            "category": "카페 텀블러 세척 요청",
            "text": "이 텀블러 좀 씻어 줘. 사람이 많아서 밀렸어.",
        }
        gold = rec["text"]
        cands = M120._gold_candidates(rec, gold)
        self.assertTrue(cands)
        for c in cands:
            self.assertNotIn("말씀드리면", c)
            self.assertNotIn("당신의", c)
            self.assertNotIn("메시지를 통해", c)
            self.assertNotIn("연락을 통해", c)
            self.assertFalse(c.startswith("저는 "))
            self.assertFalse(c.startswith("나는 "))
            self.assertNotEqual(c, gold)
        # 카테고리 삽입·이중 스플라이싱이 사라졌는지 (v1.2.0의 s0069 비문 재발 방지)
        rec2 = {
            "id": "s0069_senior_blunt",
            "style": "senior_blunt",
            "category": "카페 텀블러 세척 요청",
            "text": "이 텀블러 좀 씻어 줘. 사람이 많아서 밀렸어.",
        }
        for c in M120._gold_candidates(rec2, rec2["text"]):
            self.assertNotIn("에 대해 말씀드리면", c)
            self.assertNotIn("당신의", c)

    def test_fallback_frames_have_no_mechanical_splice_frames(self):
        for frame in M120._FALLBACK_FRAMES:
            self.assertNotIn("당신의", frame)
            self.assertNotIn("말씀을 통해", frame)
            self.assertNotIn("내용을 통해", frame)
            self.assertNotIn("건을 통해", frame)
            self.assertNotIn("말씀을 전달드리는", frame)
            self.assertNotIn("말씀들을 전달드리는", frame)

    def test_migration_v120_is_idempotent_on_current_data(self):
        report = M120.migrate(DATA, apply=False)
        self.assertEqual(report["avoid"]["replaced_total"], 0)
        self.assertEqual(report["track_e_changed"], [])
        self.assertEqual(sum(report["dialect_changed"].values()), 0)
        self.assertEqual(report["problems"]["skeleton_errors"], 0)
        self.assertEqual(report["problems"]["boilerplate_errors"], 0)
        self.assertEqual(report["problems"]["hygiene_errors"], 0)
        self.assertEqual(report["problems"]["over_repeat"], 0)
        self.assertEqual(report["problems"]["max_repeat"], 1)
        self.assertGreaterEqual(report["problems"]["unique_avoid_strings"], 20000)


# ---------------------------------------------------------------------------
# 5) migrate_v1_2_1.py 멱등성 · 리포트
# ---------------------------------------------------------------------------
class MigrateV121Tests(unittest.TestCase):
    def test_migration_v121_is_idempotent_on_current_data(self):
        report = M121.migrate(DATA, apply=False)
        self.assertEqual(report["replaced_total"], 0)
        self.assertEqual(report["text_fixed"], [])
        self.assertEqual(report["turn_fixed"], [])
        self.assertEqual(sum(report["avoid_after"].values()), 0)

    def test_classifier_detects_v120_patterns(self):
        samples = [
            ({"id": "a", "category": "세탁소 첫 방문 인사", "text": "반갑시우. 맡기실 옷 있으시면 말씀하시우."},
             "저는 반갑시우. 세탁소 첫 방문 인사를 통해 말씀드리면, 맡기실 옷 있으시면 말씀하시우."),
            ({"id": "b", "category": "세탁소 첫 방문 인사", "text": "어서 오쇼. 처음 뵙는디 반갑구만요. 맡길 옷 있으시면 말씀하셔요."},
             "어서 오쇼. 당신의 세탁소 첫 방문 인사에 대해 말씀드리면, 처음 뵙는디 반갑구만요. 맡길 옷 있으시면 말씀하셔요."),
            ({"id": "c", "category": "업무 요청 확인", "text": "네, 알겠습니다."},
             "네, 이 연락을 통해 전달드리면, 알겠습니다."),
            ({"id": "d", "category": "타인 정보 거절", "text": "남 말을 왜 물어. 나는 안 해."},
             "당신의 타인 정보 거절에 대해 말씀드리면, 남 말을 왜 물어. 나는 안 해."),
            ({"id": "e", "category": "타인 정보 거절", "text": "남 말을 왜 물어. 나는 안 해."},
             "저는 남 말을 왜 물어. 나는 안 해."),
            ({"id": "f", "category": "단체 도시락 견적 문의", "situation": "행사용 도시락 오십 인분 견적을 이메일로 문의하는 상황"},
             "행사용 도시락 오십 인분 견적을 이메일로 문의하는 상황에 대한 대응이 필요하다고 판단됩니다."),
        ]
        for rec, ex in samples:
            self.assertIsNotNone(M121.classify_splice(rec, ex), ex)
        # 깨끗한 기존 문어체 대조문은 스플라이스로 보지 않는다
        clean_cases = [
            ({"id": "g", "category": "오랜만 안부 확인", "text": "오랜만이에요. 요즘 어떻게 지내세요?"}, "당신의 근황이 궁금합니다."),
            ({"id": "h", "category": "인사", "text": "안녕하세요."}, "인사에 관한 안내를 진행하고자 합니다."),
        ]
        for rec, ex in clean_cases:
            self.assertIsNone(M121.classify_splice(rec, ex), ex)


# ---------------------------------------------------------------------------
# 6) 릴리즈 산출물 · 버전 · 문서
# ---------------------------------------------------------------------------
class ReleaseV121Tests(unittest.TestCase):
    def test_release_diff_artifact_v120_to_v121(self):
        md_path = EVAL / "archive" / "release_diff_v1.2.1.md"
        json_path = EVAL / "archive" / "release_diff_v1.2.1.json"
        self.assertTrue(md_path.exists())
        self.assertTrue(json_path.exists())
        d = json.loads(json_path.read_text(encoding="utf-8"))
        self.assertEqual(d["from_label"], "v1.2.0")
        self.assertEqual(d["to_label"], "v1.2.1")
        self.assertEqual(d["total"], {"prev": 10866, "cur": 10866, "delta": 0})
        self.assertEqual(d["files"]["added"], [])
        self.assertEqual(d["files"]["removed"], [])
        self.assertEqual(len(d["files"]["changed"]), 29)
        self.assertIn("data/emotion_matrix/emotion_matrix_v11.jsonl", d["files"]["changed"])
        self.assertIn("data/multiturn/long_horizon_v11.jsonl", d["files"]["changed"])
        md = md_path.read_text(encoding="utf-8")
        self.assertIn("v1.2.0 → v1.2.1", md)

    def test_sha256sums_41_files_all_match(self):
        lines = [l.strip() for l in (DATA / "SHA256SUMS").read_text(encoding="utf-8").splitlines() if l.strip()]
        self.assertEqual(len(lines), 41)
        for line in lines:
            digest, rel = line.split(None, 1)
            rel = rel.strip()
            self.assertEqual(hashlib.sha256((ROOT / rel).read_bytes()).hexdigest(), digest, rel)

    def test_version_bumped_to_1_2_1_everywhere(self):
        citation = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
        self.assertIn("version: 1.5.9", citation)
        self.assertIn("v1.2.1 is a splice-cleanup release", citation)
        self.assertIn("v1.2.0 is a data-quality and regression-scaffolding release", citation)
        self.assertIn('version = "1.5.9"', (ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        import ko_maltu

        self.assertEqual(ko_maltu.__version__, "1.5.9")
        import export_game_prompts as GP

        self.assertEqual(GP.DATA_VERSION, "v1.5.9")
        sample = json.loads((ROOT / "examples" / "game_prompts_sample.json").read_text(encoding="utf-8"))
        self.assertEqual(sample["data_version"], "v1.5.9")

    def test_docs_mention_v121_and_new_scripts(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8") + "\n" + (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        for needle in (
            "v1.2.1",
            "version-v1.5.9-blue",
            "eval/archive/release_diff_v1.2.1.md",
            "migrate_v1_2_1.py",
            "test_v1_2_1.py",
            "스플라이스",
            "3,375",
            "g4201_polite_neutral",
            "lh0003",
            "g0203_polite_warm",
            "10,866건",
        ):
            self.assertIn(needle, readme, needle)
        card = (ROOT / "dataset_card" / "README.md").read_text(encoding="utf-8")
        for needle in ("v1.2.1", "스플라이스", "3,375", "release_diff_v1.2.1", "10,866건", "configs` 16종"):
            self.assertIn(needle, card, needle)
        contrib = (ROOT / "CONTRIBUTING.md").read_text(encoding="utf-8")
        for needle in ("v1.2.1", "migrate_v1_2_1.py", "스플라이스", "participants[0]", "80%"):
            self.assertIn(needle, contrib, needle)

    def test_provenance_stays_honest(self):
        prov = Counter()
        reviewed = 0
        for _t, _w, rec in _all_pairs():
            prov[rec.get("provenance")] += 1
            if rec.get("provenance") == "human":
                self.assertIs(rec.get("reviewed_by_native"), True)
                reviewed += 1
            else:
                self.assertNotIn("reviewed_by_native", rec)
        self.assertEqual(reviewed, 108)
        self.assertEqual(prov, Counter({"human": 108, "synthetic_edited": 10758}))
        self.assertEqual(sorted(p.name for p in (DATA / "human_regression").glob("*.jsonl")), ["golden_108_v1.5.1.jsonl"])  # v1.5.2: 검수 108건 골든 회귀 스냅샷 편입 (human_regression 쌍은 0건)

    def test_total_records_and_files_unchanged(self):
        errors, pairs, files = V.validate_dataset(DATA)
        self.assertEqual(errors, [])
        self.assertEqual(files, 39)
        tracks = ("rewrite", "generative", "multiturn", "long_horizon", "emotion_matrix", "adversarial")
        self.assertEqual(sum(len(pairs[k]) for k in tracks), 10866)


if __name__ == "__main__":
    unittest.main()
