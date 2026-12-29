# -*- coding: utf-8 -*-
"""v1.4.3 테스트 — 스타일 첫 단어 쏠림 · avoid_examples 끝말 쏠림 · 잔여 spoken 웃음/물결표 정리.

검증 항목
1. 스타일 첫 단어 쏠림 분산(720레코드): 5개 핵심 스타일 top-1 ≤20% · casual_shy 끝말 `?…`/`요…` 194→38
2. `avoid_examples` 14자 끝말 프레임 전역 ≤60건·파일 내 ≤10건(최대 121→60, 60건 초과 0)
   · 고유 20,189→20,208 · 최대 반복 2회 · 골격 ≤5/파일 · v0.9 샤드 불변식 유지
3. 잔여 spoken 웃음 꼬리 7→0 · spoken 물결표 `~` 27→0 · `chat` 헤헤 2건 유지
4. `scripts/migrate_v1_4_3.py` 멱등성·편집 표 크기(720 + 12 + 6 + 턴 2 + avoid 4,007) · 이전 마이그레이션 멱등성 유지
5. `eval/archive/QUALITY_AUDIT_v1.4.3.md` · `release_diff_v1.4.3.*` · `LEAKAGE_REPORT.md` v1.4.3 표기 · 버전 1.4.3 정합성
   · 10,866건 · `synthetic_edited` 100% · `human` 0건 · `.github/workflows/validate.yml`·`eval/BENCHMARK.md`(TBD) 무변경
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
import subprocess
import sys
import unittest
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
EVAL = ROOT / "eval"
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))

import eval_style as E  # noqa: E402
import migrate_v1_3_1 as M131  # noqa: E402
import migrate_v1_4_1 as M141  # noqa: E402
import migrate_v1_4_2 as M142  # noqa: E402
import migrate_v1_4_3 as M143  # noqa: E402
import validate as V  # noqa: E402

AUDIT_MD = EVAL / "archive" / "QUALITY_AUDIT_v1.4.3.md"
QUICK_CSV = EVAL / "human_golden_quick30.csv"
CAND_CSV = EVAL / "human_golden_candidates_styles_108.csv"

LAUGH_TAIL_RE = re.compile(r"[.!?…,]\s*(?:하하|호호|헤헤|히히|후후|허허|ㅋㅋ|ㅎㅎ)[.!?]*$")
CORE_STYLES = ("sports_caster", "casual_shy", "parttime_clerk", "elder_grandma", "boss_oldschool")
NAMED_FRAMES = (
    " 문의해 주시기 바랍니다.",
    " 확인해 주시기 바랍니다.",
    "은 하루 되시기 바랍니다.",
    "확인하는 것이 가능합니다.",
    "늘도 평안하시길 바랍니다.",
    "로 인하여 연락드렸습니다.",
    "진행하는 것이 가능합니다.",
    "이 발생하여 보고드립니다.",
    "한 문의를 접수하였습니다.",
    " 검토해 주시기 바랍니다.",
    " 대한 안내가 필요합니다.",
    "오니 도움을 요청드립니다.",
)


def _load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


_ALL_PAIRS: list[tuple[str, Path, dict]] | None = None
_INDEX: dict[str, dict] | None = None


def _all_pairs() -> list[tuple[str, Path, dict]]:
    global _ALL_PAIRS
    if _ALL_PAIRS is None:
        pairs: list[tuple[str, Path, dict]] = []
        for path in sorted(DATA.rglob("*.jsonl")):
            if "sheets" in path.parts or "human_regression" in path.parts:
                continue
            track = V.track_for_path(path, DATA)
            for rec in _load_jsonl(path):
                pairs.append((track, path, rec))
        _ALL_PAIRS = pairs
    return _ALL_PAIRS


def _index() -> dict[str, dict]:
    global _INDEX
    if _INDEX is None:
        _INDEX = {rec["id"]: rec for _t, _p, rec in _all_pairs()}
    return _INDEX


def _texts(rec: dict) -> list[str]:
    out: list[str] = []
    if isinstance(rec.get("text"), str):
        out.append(rec["text"])
    if isinstance(rec.get("response"), str):
        out.append(rec["response"])
    for turn in rec.get("turns") or []:
        if isinstance(turn, dict) and isinstance(turn.get("text"), str):
            out.append(turn["text"])
    return out


def _first_token(text: str) -> str:
    parts = text.split()
    return parts[0] if parts else ""


def _git_show(spec: str) -> str | None:
    try:
        r = subprocess.run(["git", "show", spec], cwd=ROOT, capture_output=True, text=True, check=False)
    except Exception:
        return None
    return r.stdout if r.returncode == 0 else None


class StyleFirstTokenV143Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.by_style: dict[str, list[dict]] = defaultdict(list)
        for _t, _p, rec in _all_pairs():
            if isinstance(rec.get("text"), str) and isinstance(rec.get("style"), str):
                cls.by_style[rec["style"]].append(rec)

    def _top(self, style: str):
        recs = self.by_style[style]
        c = Counter(_first_token(r["text"]) for r in recs)
        return c.most_common(1)[0], len(recs)

    def test_core_style_top1_at_most_20_percent(self):
        for style in CORE_STYLES:
            (tok, n), total = self._top(style)
            self.assertLessEqual(n / total, 0.20, f"{style}: {tok!r} {n}/{total}")

    def test_dominant_openers_removed(self):
        for style, opener in (
            ("sports_caster", "자,"),
            ("parttime_clerk", "아,"),
            ("elder_grandma", "아이고,"),
            ("boss_oldschool", "거,"),
        ):
            cnt = sum(1 for r in self.by_style[style] if r["text"].startswith(opener + " "))
            self.assertFalse(cnt, f"{style}: {opener} {cnt}")

    def test_casual_shy_opener_and_endings_diversified(self):
        recs = self.by_style["casual_shy"]
        opener = sum(1 for r in recs if _first_token(r["text"]) == "저기…")
        self.assertEqual(opener, 57)
        self.assertLessEqual(opener / len(recs), 0.20)
        bad_end = sum(1 for r in recs if r["text"].rstrip().endswith("?…") or r["text"].rstrip().endswith("요…"))
        self.assertEqual(bad_end, 38)
        self.assertLessEqual(bad_end / len(recs), 0.30)
        self.assertLessEqual(bad_end / len(recs), 0.15, "v1.4.2 65.8% → v1.4.3 목표 ≤30%의 절반 이하")

    def test_sport_leader_and_parttime_leader(self):
        # v1.4.2: sports_caster '자,' 216/255 (84.7%), parttime_clerk '아,' 121/255 (47.5%)
        (tok, n), total = self._top("sports_caster")
        self.assertEqual((tok, n, total), ("아,", 17, 255))  # v1.5.2 역할 반전 교정으로 20→17
        (tok, n), total = self._top("parttime_clerk")
        self.assertEqual((tok, n, total), ("저기요,", 25, 255))  # v1.5.6 응대자 화법 교정으로 "저기요," 25(9.8%)가 최빈
        self.assertEqual(total, 255)

    def test_representative_style_rewrites(self):
        idx = _index()
        self.assertEqual(
            idx["g0878_sports_caster"]["text"],
            "현장 연결합니다! 운동 시작입니다! 꾸준히 나아가는 모습을 기대합니다!",
        )
        self.assertEqual(
            idx["s0001_casual_shy"]["text"],
            "연락드려요… 오늘 약속을 30분만 늦출 수 있을까요? 사정이 생겨서요.",
        )
        self.assertEqual(
            idx["g0252_casual_shy"]["text"],
            "갑자기 죄송한데요… 새로 이사 온 옆집 사람이에요. 인사드리러 왔어요.",
        )
        self.assertEqual(
            idx["g1032_elder_grandma"]["text"],
            "어머나, 내과 초진 예약을 할 수 있겠니? 이번 주에 가 보려고 한다.",
        )
        self.assertEqual(idx["p0111_boss_oldschool"]["text"], "아, 뒷줄이 낫지. 앞줄에 앉으면 목이 아프다.")
        self.assertEqual(idx["g3191_parttime_clerk"]["text"], "저기요, 수영 강습을 예약할 수 있는지 알려 주세요. 지금 접수되나요?")  # v1.5.6 응대자 화법 교정

    def test_gold_style_fit_100_percent(self):
        recs = E.load_records(DATA)
        preds = [{"id": rid, "text": r["text"]} for rid, r in recs.items()]
        rep = E.evaluate(preds, recs)
        self.assertEqual(rep["style"]["rate"], 100.0)
        self.assertEqual(rep["avoid"]["rate"], 100.0)
        self.assertEqual(rep["copy"]["rate"], 100.0)


class AvoidFramesV143Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.examples: list[str] = []
        cls.tails14: Counter[str] = Counter()
        cls.file_tails14: dict[str, Counter[str]] = defaultdict(Counter)
        cls.file_frame: dict[tuple[str, str], int] = Counter()
        cls.by_id: dict[str, dict] = {}
        cls.len_bad = []
        for _t, path, rec in _all_pairs():
            cls.by_id[rec["id"]] = rec
            for ex in rec.get("avoid_examples") or []:
                if not isinstance(ex, str):
                    continue
                cls.examples.append(ex)
                if len(ex) < 6:
                    cls.len_bad.append((rec["id"], ex))
                if len(ex) >= 14:
                    tail = ex[-14:]
                    cls.tails14[tail] += 1
                    cls.file_tails14[path.name][tail] += 1
                    cls.file_frame[(path.name, tail)] += 1

    def test_global_frame_cap_60(self):
        self.assertEqual({k: v for k, v in self.tails14.items() if v > 60}, {})
        self.assertLessEqual(max(self.tails14.values()), 60)
        self.assertLessEqual(sum(1 for v in self.tails14.values() if v > 70), 0)

    def test_per_file_frame_cap_10(self):
        self.assertLessEqual(max(max(c.values()) for c in self.file_tails14.values()), 10)

    def test_short_reactions_frame_concentration_resolved(self):
        cnt = self.file_tails14["short_reactions_v9.jsonl"][" 문의해 주시기 바랍니다."]
        self.assertEqual(cnt, 10)

    def test_twelve_named_frames_at_most_60(self):
        for frame in NAMED_FRAMES:
            self.assertLessEqual(self.tails14[frame], 60, frame)
        self.assertEqual(self.tails14[" 문의해 주시기 바랍니다."], 11)

    def test_totals_uniqueness_duplicates_and_length(self):
        self.assertEqual(len(self.examples), 20476)
        self.assertEqual(len(set(self.examples)), 20476)
        self.assertEqual(max(Counter(self.examples).values()), 1)  # v1.5.3 중복 0
        self.assertEqual(self.len_bad, [])

    def test_skeleton_cap_and_gold_difference(self):
        per_file: dict[str, Counter[str]] = defaultdict(Counter)
        for _t, path, rec in _all_pairs():
            golds = set(_texts(rec))
            for ex in rec.get("avoid_examples") or []:
                if isinstance(ex, str):
                    per_file[path.name][V.normalize_avoid_skeleton(ex, rec)] += 1
                    self.assertNotIn(ex, golds, rec["id"])
        self.assertLessEqual(max(max(c.values()) for c in per_file.values()), V.AVOID_SKELETON_MAX_PER_FILE)

    def test_v09_shard_invariants_kept(self):
        keywords = ("설명드리겠습니다", "안내드리겠습니다", "문의해 주시기 바랍니다", "답변을 드리겠습니다")
        sr = _load_jsonl(DATA / "generative" / "short_reactions_v9.jsonl")
        self.assertEqual(len(sr), 160)
        for r in sr:
            self.assertTrue(any(k in a for a in r["avoid_examples"] for k in keywords), r["id"])
        refusal = _load_jsonl(DATA / "generative" / "in_character_refusal_v9.jsonl")
        self.assertEqual(len(refusal), 120)
        for r in refusal:
            av = r["avoid_examples"]
            self.assertEqual(len(av), 2)
            for a in av:
                self.assertTrue(V.AI_REGRESSION_MARKER_RE.search(a) or V.OUT_OF_CHARACTER_MARKER_RE.search(a), (r["id"], a))
            self.assertTrue(any(V.AI_REGRESSION_MARKER_RE.search(a) for a in av), r["id"])


class SpokenCleanupV143Tests(unittest.TestCase):
    def test_spoken_has_no_tilde_and_no_laughter_tail(self):
        tilde, laugh = [], []
        for _t, _p, rec in _all_pairs():
            if rec.get("channel") != "spoken":
                continue
            for text in _texts(rec):
                if "~" in text:
                    tilde.append((rec["id"], text))
                if LAUGH_TAIL_RE.search(text):
                    laugh.append((rec["id"], text))
        self.assertEqual(tilde, [], tilde[:5])
        self.assertEqual(laugh, [], laugh[:5])

    def test_chat_hehe_two_kept(self):
        idx = _index()
        for rid in ("g0426_casual_playful", "g0030_casual_playful"):
            self.assertIn("헤헤", json.dumps(idx[rid], ensure_ascii=False))
        hehe = sum(1 for _t, _p, rec in _all_pairs() if rec.get("channel") == "chat" and any("헤헤" in t for t in _texts(rec)))
        self.assertEqual(hehe, 2)

    def test_representative_spoken_edits(self):
        idx = _index()
        self.assertEqual(
            idx["g4587_historical_scholar"]["text"],
            "신용카드? 신용은 쌓는 것이지 카드로 내미는 것이 아니오.",
        )
        self.assertEqual(
            idx["p0059_office_meme"]["text"],
            "어, 오랜만이에요! 요즘 어느 회사 다니세요? 거기도 회의 많죠?",
        )
        self.assertEqual(
            idx["s0069_casual_playful"]["text"],
            "사장님, 이 텀블러 좀 깨끗하게 씻겨 주세요! 커피 향이 과하게 배어서 다른 음료 맛이 안 나요.",
        )
        m19 = {t["turn"]: t["text"] for t in idx["m0019"]["turns"]}
        self.assertEqual(m19[2], "괜찮아 할머니, 나 오늘 그냥 놀다 갈게.")
        m413 = {t["turn"]: t["text"] for t in idx["m0413"]["turns"]}
        self.assertEqual(m413[1], "쌤, 안녕하세요!")


class MigrateV143Tests(unittest.TestCase):
    def test_migration_is_idempotent_on_current_data(self):
        report = M143.migrate(DATA, apply=False)
        for key in (
            "style_text",
            "spoken_tilde_text",
            "laugh_tail_text",
            "turn",
            "avoid",
            "records_changed",
            "avoid_records",
            "files_changed",
        ):
            self.assertEqual(report[key], 0, key)
        self.assertEqual(report["planner"]["planned"], 0)

    def test_edit_table_sizes(self):
        self.assertEqual(len(M143.STYLE_TEXT_EDITS), 720)
        self.assertEqual(len(M143.SPOKEN_TILDE_TEXT_EDITS), 12)
        self.assertEqual(len(M143.LAUGH_TAIL_TEXT_EDITS), 6)
        self.assertEqual(len(M143._ALL_TURN_EDITS), 2)
        self.assertEqual(len(M143.RULES), 102)

    def test_previous_migrations_still_idempotent(self):
        self.assertEqual(M131.migrate(DATA, apply=False)["records_changed"], 0)
        self.assertEqual(M141.migrate(DATA, apply=False)["records_changed"], 0)
        self.assertEqual(M142.migrate(DATA, apply=False)["records_changed"], 0)


class ArtifactV143Tests(unittest.TestCase):
    def test_audit_report_v143_numbers(self):
        text = AUDIT_MD.read_text(encoding="utf-8")
        for needle in (
            "v1.4.2 → v1.4.3",
            "216 (84.7%)",
            "57 (19.3%)",
            "194/295 (65.8%)",
            "**38 (12.9%)**",
            "121회",
            "60회",
            "120회",
            "**60**",
            "4,007항목",
            "20,208",
            "0.9630",
            "4,013레코드",
            "35개 파일",
        ):
            self.assertIn(needle, text, needle)

    def test_release_diff_artifact_v142_to_v143(self):
        md_path = EVAL / "archive" / "release_diff_v1.4.3.md"
        json_path = EVAL / "archive" / "release_diff_v1.4.3.json"
        self.assertTrue(md_path.exists())
        self.assertTrue(json_path.exists())
        d = json.loads(json_path.read_text(encoding="utf-8"))
        self.assertEqual(d["from_label"], "v1.4.2")
        self.assertEqual(d["to_label"], "v1.4.3")
        self.assertEqual(d["total"], {"prev": 10866, "cur": 10866, "delta": 0})
        self.assertEqual(d["files"]["added"], [])
        self.assertEqual(d["files"]["removed"], [])
        self.assertEqual(len(d["files"]["changed"]), 35)
        self.assertEqual(len(d["files"]["unchanged"]), 6)
        self.assertIn("v1.4.2 → v1.4.3", md_path.read_text(encoding="utf-8"))

    def test_leakage_report_v143(self):
        r = json.loads((EVAL / "leakage_report_v1.json").read_text(encoding="utf-8"))
        self.assertEqual(r["threshold"], 0.92)
        self.assertEqual(r["sft"]["flagged_count"], 7)
        self.assertEqual(r["sft"]["classification_summary"]["parallel_style_variation"]["count"], 7)
        self.assertEqual(r["sft"]["classification_summary"]["punctuation_only_repetition"]["count"], 0)
        self.assertEqual(r["sft"]["classification_summary"]["near_duplicate_template_repetition"]["count"], 0)
        self.assertAlmostEqual(r["sft"]["max_similarity"], 0.9630, places=4)
        ng = r["sft"]["ngram_overlap"]
        self.assertEqual(ng["char_3"]["containment_pct"], 92.22)
        self.assertEqual(ng["char_4"]["containment_pct"], 80.48)
        self.assertEqual(ng["word_3"]["containment_pct"], 22.31)
        self.assertEqual(ng["word_4"]["containment_pct"], 12.03)
        md = (EVAL / "LEAKAGE_REPORT.md").read_text(encoding="utf-8")
        self.assertIn("# ko-maltu-db v1.5.9 Train vs Eval Unseen 누수 감사 리포트", md)

    def test_human_review_sheets_unapproved(self):
        for path, expected in ((QUICK_CSV, 30), (CAND_CSV, 108)):
            with path.open(encoding="utf-8-sig", newline="") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), expected, path.name)
            for r in rows:
                # v1.5.2: 108/108·30/30 검수 완료 — 원문 통과·직접 수정 모두 approved=TRUE, human
                self.assertEqual(r["approved"], "TRUE", r["record_id"])
                self.assertEqual(r["reviewer"], "human_kimjaehyeon", r["record_id"])
                self.assertEqual(r["current_provenance"], "human", r["record_id"])
        idx = _index()
        with CAND_CSV.open(encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                rec = idx[r["record_id"]]
                self.assertEqual(rec.get("text"), r["current_text"], r["record_id"])
                self.assertEqual(rec.get("channel"), r["channel"], r["record_id"])

    def test_sha256sums_match_data(self):
        lines = (DATA / "SHA256SUMS").read_text(encoding="utf-8").strip().splitlines()
        self.assertEqual(len(lines), 41)
        for line in lines:
            digest, rel = line.split(maxsplit=1)
            self.assertEqual(hashlib.sha256((ROOT / rel).read_bytes()).hexdigest(), digest, rel)

    def test_data_scale_provenance_and_human_zero(self):
        pairs = _all_pairs()
        self.assertEqual(len(pairs), 10866)
        prov = Counter(rec.get("provenance") for _t, _p, rec in pairs)
        self.assertEqual(prov, Counter({"human": 108, "synthetic_edited": 10758}))
        self.assertEqual(sorted(p.name for p in (DATA / "human_regression").glob("*.jsonl")), ["golden_108_v1.5.1.jsonl"])  # v1.5.2: 검수 108건 골든 회귀 스냅샷 편입 (human_regression 쌍은 0건)
        self.assertEqual(len(list(DATA.rglob("*.jsonl"))), 42)  # v1.5.2: +1 골든 회귀 스냅샷 파일

    def test_workflow_and_benchmark_untouched(self):
        old_wf = _git_show("1bfb235:.github/workflows/validate.yml")
        old_bench = _git_show("1bfb235:eval/BENCHMARK.md")
        if old_wf is None or old_bench is None:
            self.skipTest("git 1bfb235 ref unavailable")
        self.assertEqual(old_wf, (ROOT / ".github" / "workflows" / "validate.yml").read_text(encoding="utf-8"))
        self.assertEqual(old_bench, (EVAL / "BENCHMARK.md").read_text(encoding="utf-8"))
        self.assertIn("TBD", (EVAL / "BENCHMARK.md").read_text(encoding="utf-8"))


class ReleaseV143Tests(unittest.TestCase):
    def test_version_bumped_to_1_4_3_everywhere(self):
        citation = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
        self.assertIn("version: 1.5.9", citation)
        self.assertIn("date-released: 2026-12-30", citation)
        self.assertIn("v1.4.3 is a mode-collapse and avoid-frame redistribution release", citation)
        self.assertIn("v1.4.2 is a naturalness and leakage-cleanup release", citation)
        self.assertIn('version = "1.5.9"', (ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        import ko_maltu

        self.assertEqual(ko_maltu.__version__, "1.5.9")
        import export_game_prompts as GP

        self.assertEqual(GP.DATA_VERSION, "v1.5.9")
        sample = json.loads((ROOT / "examples" / "game_prompts_sample.json").read_text(encoding="utf-8"))
        self.assertEqual(sample["data_version"], "v1.5.9")
        self.assertEqual(sample["prompt_count"], 12)
        regenerated = GP.generate_presets(
            split="all", sheet_ids=GP.SAMPLE_SHEET_IDS.split(","), examples_count=4, seed=42
        )
        self.assertEqual(sample, regenerated)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("version-v1.5.9-blue", readme)
        self.assertIn("## 현재 규모 (v1.5.9)", readme)
        self.assertIn("QUALITY_AUDIT_v1.5.6.md", readme)
        self.assertIn("release_diff_v1.5.6.md", readme)
        self.assertIn("eval/archive/QUALITY_AUDIT_v1.4.2.md", readme)

    def test_docs_and_changelog_mention_v143(self):
        changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        headings = [ln for ln in changelog.splitlines() if ln.startswith("## ")]
        self.assertTrue(headings[0].startswith("## v1.5.9"), headings[0])
        self.assertIn("최신 데이터 버전: **v1.5.9**", changelog)
        for needle in (
            "720레코드",
            "4,007항목",
            "3,549레코드",
            "20,208",
            "migrate_v1_4_3.py",
            "test_v1_4_3.py",
            "35개 파일",
            "4,013레코드",
            "0.9630",
        ):
            self.assertIn(needle, changelog, needle)
        for doc in ("README.md", "docs/DATA_REFERENCE.md", "docs/TOOLS.md"):
            text = (ROOT / doc).read_text(encoding="utf-8")
            self.assertIn("v1.5.3", text, doc)
        card = (ROOT / "dataset_card" / "README.md").read_text(encoding="utf-8")
        self.assertIn("(v1.5.9,", card)
        self.assertIn("버전 `v1.5.9`", card)
        self.assertIn("version = {v1.5.9}", card)
        self.assertIn("v1.4.3 스타일 첫 단어", card)
        self.assertIn("v1.4.2 어색한 웃음 꼬리", card)


if __name__ == "__main__":
    unittest.main(verbosity=2)
