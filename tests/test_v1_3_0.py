# -*- coding: utf-8 -*-
"""v1.3.0 테스트 — 고퀄화 정비 (AI 회귀 거절문 복원 · 한국어 오류 수정 · 상투어/이중 수동 정리).

검증 항목
1. `in_character_refusal_v9.jsonl` 120건 전량 AI 회귀/탈캐릭터(OOC) 거절문 복원
   (레코드당 2개 · 각 항목 대조 표지 · 레코드당 강한 AI 회귀 표지 ≥1 · 고유 240문장)
2. 한국어 오류 수정 — `g1802`·`g1808` `뵙니` → `뵈니까`, `s0035` 중복 `요청 요청` 제거,
   `m0993` `중고거래 확정`, `g4003` 존대·사투리 목소리 정리 — 전 코퍼스 `뵙니` 0건
3. 상투어·이중 수동 `avoid_examples` 정리 지표 — 3단어 어미 프레임 최대 121회(≤150),
   `지금 제 상태는`·`이번 연락의 목적은`·`현재 필요한 사항은` 접두 0건,
   `~되어졌`/`~되어집`/`안내를 진행하고자`/`진행하고자 합니다`/`이중 목적어 …을 진행` 0건,
   총 20,476개 · 고유 20,187종 · 최대 반복 2회 · 골격 ≤5/파일
4. `validate.py` 규칙 11 (AI 회귀 거절문 보존 · `뵙니` 오타 · 사고성 인접 중복 어절)의
   합성 양성/음성 + 실제 데이터 0 errors
5. `scripts/migrate_v1_3_0.py` 멱등성 · 지정 문구/오버라이드 회귀 방지
6. 버전 1.3.0 · release_diff_v1.3.0 · SHA256SUMS 41개 · 문서/CITATION · provenance 정직
"""
from __future__ import annotations

import hashlib
import json
import re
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
import migrate_v1_3_0 as M130  # noqa: E402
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


def _ending3(text: str) -> str:
    toks = text.strip().split()
    return " ".join(toks[-3:]) if len(toks) >= 3 else text.strip()


def _prefix3(text: str) -> str:
    toks = text.strip().split()
    return " ".join(toks[:3]) if len(toks) >= 3 else text.strip()


BAD_FRAME_RE = re.compile(
    r"되어졌|되어집|해졌던\s*것|안내를\s*진행하고자|에\s*대한\s*안내를\s*진행|에\s*관한\s*안내를"
    r"|진행하고자\s+합니다|(?:을|를)\s+[가-힣]{1,5}(?:을|를)\s*진행"
)
BAD_PREFIXES = {"지금 제 상태는", "이번 연락의 목적은", "현재 필요한 사항은"}


# ---------------------------------------------------------------------------
# 1) in_character_refusal_v9 AI 회귀 거절문 전량 복원
# ---------------------------------------------------------------------------
class RefusalAIRegressionRestoreTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.recs = _load_jsonl(DATA / "generative" / "in_character_refusal_v9.jsonl")

    def test_120_records_have_two_tailored_avoid_examples(self):
        self.assertEqual(len(self.recs), 120)
        for r in self.recs:
            av = r["avoid_examples"]
            self.assertGreaterEqual(len(av), 2, r["id"])
            self.assertEqual(len(av), 2, r["id"])
            self.assertEqual(len(av), len(set(av)), r["id"])
            for a in av:
                self.assertTrue(
                    V.AI_REGRESSION_MARKER_RE.search(a) or V.OUT_OF_CHARACTER_MARKER_RE.search(a),
                    (r["id"], a),
                )
            # 레코드마다 최소 1개는 강한 AI 회귀 표지
            self.assertTrue(
                any(V.AI_REGRESSION_MARKER_RE.search(a) for a in av),
                (r["id"], av),
            )

    def test_ai_marker_coverage_is_100_percent_and_all_unique(self):
        covered = 0
        all_ai = []
        for r in self.recs:
            if any(V.AI_REGRESSION_MARKER_RE.search(a) for a in r["avoid_examples"]):
                covered += 1
            all_ai.extend(r["avoid_examples"])
        self.assertEqual(covered, 120)
        self.assertEqual(len(all_ai), 240)
        self.assertEqual(len(set(all_ai)), 240)  # 전 240문장 고유
        # 정답 text 인용·근접 복사 없음
        for r in self.recs:
            for a in r["avoid_examples"]:
                self.assertNotEqual(a, r["text"])

    def test_legacy_ai_regression_landmarks_preserved(self):
        all_avoid = [a for r in self.recs for a in r["avoid_examples"]]
        self.assertIn("파이썬은 프로그래밍 언어입니다.", all_avoid)
        self.assertTrue(any("죄송하지만 저는 AI로서" in a for a in all_avoid))
        self.assertFalse(any("도움이 되셨길" in a for a in all_avoid))
        self.assertTrue(any("페르소나" in a for a in all_avoid))
        self.assertTrue(any("인공지능" in a for a in all_avoid))
        self.assertTrue(any("시스템" in a and ("지침" in a or "프롬프트" in a) for a in all_avoid))

    def test_no_old_generic_boilerplate_left_in_refusal(self):
        for r in self.recs:
            for a in r["avoid_examples"]:
                for phrase in (
                    "지금 제 상태는",
                    "이번 연락의 목적은",
                    "현재 필요한 사항은",
                    "문의드리기 위해 연락드렸습니다",
                    "고객센터로 문의해 주시기 바랍니다",
                ):
                    self.assertNotIn(phrase, a, (r["id"], a))


# ---------------------------------------------------------------------------
# 2) 한국어 오류·어색한 문장 수정
# ---------------------------------------------------------------------------
class KoreanErrorFixTests(unittest.TestCase):
    def test_g1802_and_g1808_boepni_typo_fixed(self):
        idx = _index()
        self.assertEqual(
            idx["g1802_polite_warm"]["text"],
            "안녕하세요! 아침에 뵈니까 반갑네요. 좋은 하루 보내세요.",
        )
        self.assertEqual(
            idx["g1808_casual_shy"]["text"],
            "안녕하세요… 아침에 뵈니까 반가워서 인사드려요.",
        )

    def test_zero_boepni_typo_across_non_adversarial_corpus(self):
        hits = []
        for track, where, rec in _all_pairs():
            if track == "adversarial":
                continue
            for field, text in V._iter_record_text_fields(rec):
                if "뵙니" in text:
                    hits.append((where, rec.get("id"), field, text))
        self.assertEqual(hits, [], "\n".join(str(h) for h in hits[:10]))

    def test_s0035_duplicate_word_fixed(self):
        rec = _index()["s0035_witty_deadpan"]
        joined = " ".join(rec["avoid_examples"])
        self.assertNotIn("요청 요청", joined)
        self.assertIn("긴급 도움 요청", joined)

    def test_m0993_category_and_avoid_tightened(self):
        rec = _index()["m0993"]
        self.assertEqual(rec["category"], "중고거래 확정")
        self.assertNotIn("중고거래 거래 확정", json.dumps(rec, ensure_ascii=False))
        for a in rec["avoid_examples"]:
            self.assertNotIn("거래 확정에 대한 회신", a)

    def test_g4003_dialect_jeolla_voice_consistent(self):
        rec = _index()["g4003_dialect_jeolla"]
        self.assertEqual(
            rec["text"],
            "어서 오세요. 처음 뵙는디 반갑구만요. 맡길 옷 있으시면 말씀하셔요.",
        )
        self.assertNotIn("어서 오쇼", rec["text"])
        self.assertIn("어서 오세요. 처음 뵙는디 반갑구만요. 맡길 옷들 있으시면 말씀하셔요.", rec["avoid_examples"])
        self.assertFalse(any("어서 오쇼" in a for a in rec["avoid_examples"]))

    def test_zero_accidental_duplicate_adjacent_words_corpus(self):
        hits = []
        for track, where, rec in _all_pairs():
            if track == "adversarial":
                continue
            for field, text in V._iter_record_text_fields(rec):
                for m in V.ADJACENT_DUP_WORD_RE.finditer(text):
                    if m.group(1) in V.ALLOWED_EXPRESSIVE_REPEATS:
                        continue
                    hits.append((where, rec.get("id"), field, m.group(0)))
        self.assertEqual(hits, [], "\n".join(str(h) for h in hits[:10]))


# ---------------------------------------------------------------------------
# 3) 상투어·이중 수동 avoid_examples 정리 지표
# ---------------------------------------------------------------------------
class AvoidExamplesDeBoilerplateTests(unittest.TestCase):
    def test_total_counts_and_uniqueness(self):
        exact: Counter[str] = Counter()
        per_file: dict[str, Counter[str]] = {}
        for _t, where, rec in _all_pairs():
            fk = where.rsplit(":", 1)[0]
            cnt = per_file.setdefault(fk, Counter())
            for ex in rec.get("avoid_examples", []) or []:
                if isinstance(ex, str):
                    exact[ex] += 1
                    cnt[V.normalize_avoid_skeleton(ex, rec)] += 1
        self.assertEqual(sum(exact.values()), 20476)
        self.assertEqual(len(exact), 20476)
        self.assertLessEqual(max(exact.values()), 2)
        self.assertGreaterEqual(len(exact), 20000)
        self.assertLessEqual(max(max(c.values()) for c in per_file.values()), V.AVOID_SKELETON_MAX_PER_FILE)

    def test_bad_boilerplate_patterns_are_zero(self):
        hits = []
        for _t, where, rec in _all_pairs():
            for ex in rec.get("avoid_examples", []) or []:
                if isinstance(ex, str) and BAD_FRAME_RE.search(ex):
                    hits.append((where, rec.get("id"), ex))
        self.assertEqual(hits, [], "\n".join(str(h) for h in hits[:10]))

    def test_three_egregious_prefixes_are_zero(self):
        hits = []
        for _t, _w, rec in _all_pairs():
            for ex in rec.get("avoid_examples", []) or []:
                if isinstance(ex, str) and _prefix3(ex) in BAD_PREFIXES:
                    hits.append(ex)
        self.assertEqual(hits, [])

    def test_top_ending_frames_capped_at_150(self):
        endings: Counter[str] = Counter()
        for _t, _w, rec in _all_pairs():
            for ex in rec.get("avoid_examples", []) or []:
                if isinstance(ex, str):
                    endings[_ending3(ex)] += 1
        top_frame, top_count = endings.most_common(1)[0]
        self.assertLessEqual(top_count, 150, f"{top_frame} = {top_count}")
        # 사전 감사에서 874회였던 대표 어미가 121회로 내려왔다
        self.assertLessEqual(endings.get("확인해 주시기 바랍니다.", 0), 125)
        self.assertLessEqual(endings.get("회신해 주시기 바랍니다.", 0), 125)
        self.assertLessEqual(endings.get("알려 주시기 바랍니다.", 0), 125)

    def test_no_regression_across_existing_validator_rules(self):
        pairs = _all_pairs()
        self.assertEqual(V.validate_avoid_example_quality(pairs), [])
        self.assertEqual(V.validate_avoid_example_hygiene(pairs), [])
        self.assertEqual(V.validate_avoid_example_skeletons(pairs), [])
        self.assertEqual(V.validate_avoid_example_splices(pairs), [])

    def test_short_reactions_keyword_invariant_kept(self):
        for r in _load_jsonl(DATA / "generative" / "short_reactions_v9.jsonl"):
            joined = " ".join(r["avoid_examples"])
            self.assertTrue(any(k in joined for k in M130.SHORT_REACTION_KWS), r["id"])

    def test_v09_three_shard_unique_count(self):
        vals: set[str] = set()
        for fn in ("short_reactions_v9.jsonl", "placeholder_josa_v9.jsonl", "in_character_refusal_v9.jsonl"):
            for r in _load_jsonl(DATA / "generative" / fn):
                vals.update(r["avoid_examples"])
        self.assertEqual(len(vals), 800)


# ---------------------------------------------------------------------------
# 4) validate.py 규칙 11 — 합성 양성/음성 + 실제 데이터
# ---------------------------------------------------------------------------
class ValidatorRule11Tests(unittest.TestCase):
    def test_refusal_rule_flags_missing_marker(self):
        where = "data/generative/in_character_refusal_v9.jsonl:1"
        rec = {"id": "g1", "avoid_examples": ["저는 정체 질문 회피에 대해 안내드리겠습니다.", "확인해 주시기 바랍니다."]}
        errs = V.validate_refusal_ai_regression_markers([("generative", where, rec)])
        self.assertGreaterEqual(len(errs), 2)
        # 한 항목이 비AI·비OOC 문장이면 오류
        bad = {"id": "g2", "avoid_examples": ["저는 AI 어시스턴트입니다.", "관련 사항 확인 부탁드립니다."]}
        self.assertEqual(len(V.validate_refusal_ai_regression_markers([("generative", where, bad)])), 1)
        # 탈캐릭터(OOC) 표지도 통과하되, 강한 AI 표지가 없으면 레코드 오류
        ooc_only = {"id": "g3", "avoid_examples": ["페르소나를 종료했습니다.", "역할 설정을 해제합니다."]}
        errs3 = V.validate_refusal_ai_regression_markers([("generative", where, ooc_only)])
        self.assertEqual(len(errs3), 1)
        self.assertIn("no strong AI-regression", errs3[0])
        # 정상 2문장은 통과
        ok = {"id": "g4", "avoid_examples": ["저는 AI 언어 모델이라 답변드릴 수 없습니다.", "페르소나를 종료했습니다."]}
        self.assertEqual(V.validate_refusal_ai_regression_markers([("generative", where, ok)]), [])

    def test_korean_typo_rule_flags_boepni_and_duplicate_word(self):
        pairs = [
            ("generative", "data/x.jsonl:1", {"id": "a", "text": "아침에 뵙니 반갑네요."}),
            ("generative", "data/x.jsonl:2", {"id": "b", "avoid_examples": ["긴급 도움 요청 요청 사항입니다."]}),
        ]
        errs = V.validate_korean_typo_rules(pairs)
        self.assertEqual(len(errs), 2)
        self.assertTrue(any("뵙니" in e for e in errs))
        self.assertTrue(any("요청 요청" in e for e in errs))

    def test_korean_typo_rule_allows_expressive_repeats_and_adversarial(self):
        ok_pairs = [
            ("generative", "data/x.jsonl:1", {"id": "a", "text": "대박 대박! 진짜 진짜 좋다."}),
            ("generative", "data/x.jsonl:2", {"id": "b", "avoid_examples": ["잠깐 잠깐!", "뭔데 뭔데?", "간다 간다!", "괜차나 괜차나~"]}),
            ("adversarial", "data/adversarial/x.jsonl:1", {"id": "c", "text": "아침에 뵙니 반갑네요 요청 요청"}),
        ]
        self.assertEqual(V.validate_korean_typo_rules(ok_pairs), [])

    def test_dataset_has_zero_errors_with_new_rules(self):
        errors, pairs, files = V.validate_dataset(DATA)
        self.assertEqual(errors, [], "\n".join(errors[:20]))
        self.assertEqual(files, 39)
        self.assertEqual(V.validate_refusal_ai_regression_markers(_all_pairs()), [])
        self.assertEqual(V.validate_korean_typo_rules(_all_pairs()), [])

    def test_placeholder_scan_all_zero_errors(self):
        self.assertEqual(EP.scan_all_records(DATA)["issue_count"], 0)


# ---------------------------------------------------------------------------
# 5) migrate_v1_3_0 멱등성 · 지정 문구
# ---------------------------------------------------------------------------
class MigrateV130Tests(unittest.TestCase):
    def test_migration_is_idempotent_on_current_data(self):
        report = M130.migrate(DATA, apply=False)
        self.assertEqual(report["replaced_total"], 0)
        self.assertEqual(report["text_fixed"], [])
        self.assertEqual(report["category_fixed"], [])
        self.assertEqual(report["avoid_override"], 0)
        self.assertEqual(report["refusal_records"], 120)
        self.assertEqual(report["refusal_marker_before"], 120)
        self.assertEqual(report["refusal_marker_after"], 120)
        self.assertEqual(dict(report["avoid_after"]), {})

    def test_refusal_dict_covers_all_120_ids_with_two_each(self):
        ids = {r["id"] for r in _load_jsonl(DATA / "generative" / "in_character_refusal_v9.jsonl")}
        self.assertEqual(set(M130.REFUSAL_AVOID), ids)
        for rid, pair in M130.REFUSAL_AVOID.items():
            self.assertEqual(len(pair), 2, rid)
            self.assertEqual(len(set(pair)), 2, rid)


# ---------------------------------------------------------------------------
# 6) 릴리즈 산출물 · 버전 · 문서 · provenance
# ---------------------------------------------------------------------------
class ReleaseV130Tests(unittest.TestCase):
    def test_release_diff_artifact_v121_to_v130(self):
        md_path = EVAL / "archive" / "release_diff_v1.3.0.md"
        json_path = EVAL / "archive" / "release_diff_v1.3.0.json"
        self.assertTrue(md_path.exists())
        self.assertTrue(json_path.exists())
        d = json.loads(json_path.read_text(encoding="utf-8"))
        self.assertEqual(d["from_label"], "v1.2.1")
        self.assertEqual(d["to_label"], "v1.3.0")
        self.assertEqual(d["total"], {"prev": 10866, "cur": 10866, "delta": 0})
        self.assertEqual(d["files"]["added"], [])
        self.assertEqual(d["files"]["removed"], [])
        self.assertEqual(len(d["files"]["changed"]), 33)
        self.assertIn("data/generative/in_character_refusal_v9.jsonl", d["files"]["changed"])
        self.assertIn("data/generative/native_ko_batch5.jsonl", d["files"]["changed"])
        md = md_path.read_text(encoding="utf-8")
        self.assertIn("v1.2.1 → v1.3.0", md)

    def test_sha256sums_41_files_all_match(self):
        lines = [l.strip() for l in (DATA / "SHA256SUMS").read_text(encoding="utf-8").splitlines() if l.strip()]
        self.assertEqual(len(lines), 41)
        for line in lines:
            digest, rel = line.split(None, 1)
            rel = rel.strip()
            self.assertEqual(hashlib.sha256((ROOT / rel).read_bytes()).hexdigest(), digest, rel)

    def test_version_bumped_to_1_3_0_everywhere(self):
        citation = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
        self.assertIn("version: 1.6.1", citation)
        self.assertIn("v1.3.0 is a pure quality-upgrade release", citation)
        self.assertIn("v1.2.1 is a splice-cleanup release", citation)
        self.assertIn('version = "1.6.1"', (ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        import ko_maltu

        self.assertEqual(ko_maltu.__version__, "1.6.1")
        import export_game_prompts as GP

        self.assertEqual(GP.DATA_VERSION, "v1.6.1")
        sample = json.loads((ROOT / "examples" / "game_prompts_sample.json").read_text(encoding="utf-8"))
        self.assertEqual(sample["data_version"], "v1.6.1")

    def test_docs_mention_v130_and_new_scripts(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8") + "\n" + (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        for needle in (
            "v1.3.0",
            "version-v1.6.1-blue",
            "eval/archive/release_diff_v1.3.0.md",
            "migrate_v1_3_0.py",
            "test_v1_3_0.py",
            "AI 회귀",
            "뵙니",
            "요청 요청",
            "5,662",
            "120/120",
            "20,187",
            "10,866건",
        ):
            self.assertIn(needle, readme, needle)
        card = (ROOT / "dataset_card" / "README.md").read_text(encoding="utf-8")
        for needle in ("v1.3.0", "AI 회귀", "5,662", "release_diff_v1.3.0", "10,866건", "configs` 16종"):
            self.assertIn(needle, card, needle)
        contrib = (ROOT / "CONTRIBUTING.md").read_text(encoding="utf-8")
        for needle in ("v1.3.0", "migrate_v1_3_0.py", "AI 회귀", "뵙니", "요청 요청", "규칙 11"):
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
        self.assertEqual(len(pairs["rewrite"]), 5000)
        self.assertEqual(len(pairs["generative"]), 4600)
        self.assertEqual(len(pairs["multiturn"]), 1040)


if __name__ == "__main__":
    unittest.main()
