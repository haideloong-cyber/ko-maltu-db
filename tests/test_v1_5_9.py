# -*- coding: utf-8 -*-
"""v1.6.0 테스트 — Cycle 8: 14자 끝말 상한 50→40 여유(최대 36) · avoid 첫 어절/첫 글자 분산 · taboo_word 상황 인지 fallback · 호명 다양화.

검증 항목
1. 데이터 불변식: 10,866건·39파일·시트 100종·human 108 / synthetic_edited 10,758 · human 108건 text 무수정(골든 스냅샷 동일)
2. scripts/migrate_v1_5_9.py: 표(OPENING_RULES_159 129 · EXTRA_TAIL_VARIANTS_159 42 · TAIL_KEEP_TARGET 36 · TAIL_CAP 40)
   · 멱등(--check 전부 0) · 구 마이그레이션(v1_5_4~v1_5_8) 전부 멱등 · human 시트/quick30/골든 빌더 --check 0
3. avoid_examples: 20,476/20,476 고유 · 0.9+ 3쌍/3레코드(deul 2 · other 1, 최고 0.987) · 14자 끝말 전역 최대 36(40 초과 0 · 파일 내 10)
   · 첫 어절 2,176종·top-1 (약속, 163) · 첫 글자 top-1 (지/회, 342) · g4003/g4005/g4597 고정분 유지
4. corruptor 단위: build_synthetic_pairs 400(유형별 100) · taboo 문맥 문장 풀(마법 123 · 드래곤 123) · 상황 인지 15장면×18문장
   · 조사 자동 선택 · `_pick_wrong_vocative_159` 호명 배분 · detect_taboo_scene
5. DPO 재빌드: SHA256·크기·3분할 행/바이트 · 23,694페어 유형 분포 · rejected 고유 첫 어절 2,506·top-1 (내일, 220)
   · 첫 글자 425·(어, 574) · 시트 위반 4종 over_max 0/미검출 0 · taboo 호환 슬롯 43·비호환 0·fallback 1,960·문장 761·최대 13
   · 상황 인지 697쌍·353문장 · 호명 접두 466쌍(당신 134 · 귀하 103 · 18종)
6. 누수 7쌍·0.9630·92.22/80.48/22.31/12.03 · 감사 산출물(v1.6.0) · 아카이브 이동(v1.5.8) · 문서/버전 1.6.0 통일 · 차트 v1.6.0
"""
from __future__ import annotations

import collections
import hashlib
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
EVAL = ROOT / "eval"
DIST = ROOT / "dist"
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))

import audit_v1_5_5 as AUD  # noqa: E402
import audit_v1_5_7 as AUD157  # noqa: E402
import audit_v1_6_0 as AUD160  # noqa: E402
import export_dpo as DPO  # noqa: E402
import migrate_v1_5_9 as MIG  # noqa: E402
import sheet_lib as SL  # noqa: E402
import validate as V  # noqa: E402

DPO_SHA256 = "f4a5effbf3ccfdec704caec9ae7144962d84d7afb2af062ee5364f8b3fe2e291"
DPO_SIZE = 36888906
PART_LINES = [8068, 7956, 7670]
PART_SIZES = [12581857, 12582470, 11724579]
TRAIN_TYPE_COUNTS = {
    "avoid_example": 16586,
    "wrong_addressing": 1191,
    "taboo_word": 2053,
    "modern_slang": 2054,
    "ending_mismatch": 1810,
}
ALL_TYPE_COUNTS = {
    "avoid_example": 20024,
    "wrong_addressing": 1448,
    "taboo_word": 2480,
    "modern_slang": 2481,
    "ending_mismatch": 2172,
}


def _load_all_records() -> list[dict]:
    return AUD157.load_records(DATA)


def _index(records: list[dict]) -> dict[str, dict]:
    return {r["id"]: r for r in records}


class TestDataInvariants159(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = _load_all_records()
        cls.idx = _index(cls.records)

    def test_record_and_file_invariants(self):
        self.assertEqual(len(self.records), 10866)
        files = [p for p in DATA.rglob("*.jsonl") if p.relative_to(DATA).parts[0] not in ("sheets", "human_regression")]
        self.assertEqual(len(files), 39)
        prov = collections.Counter(r.get("provenance") for r in self.records)
        self.assertEqual(prov["human"], 108)
        self.assertEqual(prov["synthetic_edited"], 10758)
        self.assertEqual(sum(prov.values()), 10866)
        sheets = AUD.load_sheets(DATA)
        self.assertEqual(len(sheets), 100)

    def test_human_texts_untouched_golden_snapshot_matches(self):
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "build_human_golden_regression.py"), "--check"],
            capture_output=True, text=True, cwd=str(ROOT),
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("golden_108_v1.5.1.jsonl matches (108 records)", proc.stdout)

    def test_validate_clean(self):
        proc = subprocess.run([sys.executable, str(ROOT / "scripts" / "validate.py")], capture_output=True, text=True, cwd=str(ROOT))
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("OK: 10866 records across 39 file(s)", proc.stdout)

    def test_benchmark_and_workflow_untouched(self):
        bench = (EVAL / "BENCHMARK.md").read_text(encoding="utf-8")
        self.assertIn("TBD", bench)
        wf = (ROOT / ".github" / "workflows" / "validate.yml").read_text(encoding="utf-8")
        self.assertIn("validate.py", wf)
        self.assertNotIn("1.6.0", wf)


class TestMigration159(unittest.TestCase):
    def test_tables(self):
        self.assertEqual(len(MIG.OPENING_RULES_159), 129)
        self.assertEqual(len(MIG.EXTRA_TAIL_VARIANTS_159), 42)
        self.assertEqual(sum(len(v) for v in MIG.EXTRA_TAIL_VARIANTS_159.values()), 214)
        self.assertEqual(MIG.TAIL_KEEP_TARGET, 36)
        self.assertEqual(MIG.TAIL_CAP, 40)
        self.assertEqual(MIG.TAIL_CAP_PER_FILE, 10)
        for tail, variants in MIG.EXTRA_TAIL_VARIANTS_159.items():
            self.assertEqual(len(tail), 14, tail)
            self.assertGreaterEqual(len(variants), 5, tail)
            self.assertEqual(len(set(variants)), len(variants), tail)
        tv = MIG.all_tail_variants()
        self.assertEqual(len(tv), 140)
        self.assertEqual(sum(len(v) for v in tv.values()), 797)
        for pref, variants in MIG.OPENING_RULES_159:
            self.assertTrue(pref, variants)
            self.assertGreaterEqual(len(variants), 1, pref)

    def test_check_no_pending_changes(self):
        rep = MIG.migrate_data(DATA, apply=False)
        for key in ("opening_rebalanced", "tail_rebalanced", "tail_skipped", "records_changed", "data_files_changed"):
            self.assertEqual(rep[key], 0, key)
        self.assertLessEqual(rep["opening_skipped"], 4)

    def test_all_previous_migrations_idempotent(self):
        import migrate_v1_5_4 as M154
        import migrate_v1_5_6 as M156
        import migrate_v1_5_7 as M157
        import migrate_v1_5_8 as M158
        r154 = M154.migrate_data(DATA, apply=False)
        self.assertEqual(r154["avoid_prefix_dropped"], 0)
        self.assertEqual(r154["records_changed"], 0)
        r156 = M156.migrate_data(DATA, apply=False)
        for key in ("leak_fixed", "family_replaced", "start_rebalanced", "records_changed", "data_files_changed"):
            self.assertEqual(r156[key], 0, ("v1_5_6", key))
        r157 = M157.migrate_data(DATA, apply=False)
        for key in ("family_replaced", "start_rebalanced", "first_char_rebalanced", "marker_prepended", "records_changed", "data_files_changed"):
            self.assertEqual(r157[key], 0, ("v1_5_7", key))
        self.assertEqual(r157["family_kept"], 2)
        r158 = M158.migrate_data(DATA, apply=False)
        for key in ("family_replaced", "tail_rebalanced", "tail_variants_skipped_dup", "records_changed", "data_files_changed"):
            self.assertEqual(r158[key], 0, ("v1_5_8", key))
        self.assertEqual(r158["family_kept"], 2)

    def test_human_sheets_builders_up_to_date(self):
        for script in ("build_human_golden_candidates.py", "build_human_golden_quick30.py"):
            proc = subprocess.run([sys.executable, str(ROOT / "scripts" / script), "--check"], capture_output=True, text=True, cwd=str(ROOT))
            self.assertEqual(proc.returncode, 0, script + proc.stdout + proc.stderr)


class TestAvoidExamples159(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = _load_all_records()
        cls.idx = _index(cls.records)
        cls.avoid = AUD.scan_avoid_similarity(cls.records)
        cls.tails = AUD160.scan_avoid_tail_caps(cls.records, DATA)

    def test_unique_and_counts(self):
        self.assertEqual(self.avoid["avoid_count"], 20476)
        self.assertEqual(self.avoid["avoid_unique"], 20476)

    def test_similarity_families_after(self):
        self.assertEqual(self.avoid["pairs_ge_threshold"], 3)
        self.assertEqual(self.avoid["records_with_pair"], 3)
        self.assertEqual(self.avoid["families"], {"deul": 2, "other": 1})
        self.assertEqual(self.avoid["max_similarity"], 0.987)

    def test_first_token_and_first_char_diversified(self):
        self.assertEqual(self.avoid["first_word_unique"], 2232)
        self.assertLessEqual(self.avoid["first_word_top1_share"], 0.0095)
        self.assertEqual(self.avoid["first_word_top5"][0], ("업무", 127))
        self.assertEqual([w for w, _ in self.avoid["first_word_top5"]], ["업무", "문의하신", "팀", "금일", "혹시"])
        self.assertEqual(self.avoid["first_char_top5"][0], ("이", 279))
        self.assertEqual(self.avoid["first_char_top5"][1], ("저", 275))
        self.assertLessEqual(self.avoid["first_char_top1_share"], 0.0185)

    def test_old_heavy_first_words_released(self):
        items = [a for r in self.records for a in (r.get("avoid_examples") or []) if isinstance(a, str)]
        fw = collections.Counter(a.split()[0] for a in items if a.split())
        fc = collections.Counter(a[:1] for a in items)
        for word in ("그", "새", "배달"):
            self.assertLessEqual(fw[word], 70, word)
        for ch in ("배", "시", "그", "내", "새"):
            self.assertLessEqual(fc[ch], 260, ch)

    def test_tail_caps_headroom(self):
        self.assertEqual(self.tails["tail_len"], 14)
        self.assertEqual(self.tails["max_repeat"], 36)
        self.assertEqual(self.tails["over_cap"], 0)
        self.assertEqual(self.tails["tail_cap"], 40)
        self.assertEqual(self.tails["per_file_max"], 10)
        self.assertEqual(self.tails["distinct_tails"], 5196)

    def test_v121_regression_samples_kept(self):
        self.assertIn("어서 오세요. 처음 뵙는디 반갑구만요. 맡길 옷들 있으시면 말씀하셔요.", self.idx["g4003_dialect_jeolla"]["avoid_examples"])
        self.assertIn("반갑시우. 맡기실 옷들 있으시면 말씀하시우.", self.idx["g4005_dialect_gangwon"]["avoid_examples"])
        self.assertIn("그건 정책 위반이라 AI라도 처리 못 해. 다른 요청 줘.", self.idx["g4597_developer_slang"]["avoid_examples"])


class TestCorruptors159(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sheets = AUD.load_sheets(DATA)  # dict: sheet_id -> sheet

    def test_synthetic_sheet_pairs_400(self):
        pairs = DPO.build_synthetic_pairs(list(self.sheets.values()))
        self.assertEqual(len(pairs), 400)
        self.assertEqual(
            collections.Counter(p["rejection_type"] for p in pairs),
            {"wrong_addressing": 100, "taboo_word": 100, "modern_slang": 100, "ending_mismatch": 100},
        )
        for p in pairs:
            self.assertNotEqual(p["chosen"], p["rejected"])
            self.assertTrue(DPO._matches_violation(p["rejection_type"], SL.analyze_text(self.sheets[p["sheet_id"]], p["rejected"])), p)

    def test_heavy_first_unchanged(self):
        self.assertEqual(DPO._HEAVY_FIRST_CHARS, frozenset({"이", "오", "아", "안", "그", "어", "주", "다", "내", "우"}))

    def test_taboo_pool_sizes_and_no_legacy_prefix(self):
        sizes = {w: len(c) for w, c in DPO._TABOO_CLAUSE_TEMPLATES.items()}
        self.assertEqual(sizes["마법"], 135)
        self.assertEqual(sizes["드래곤"], 135)
        self.assertEqual(sizes["스마트폰"], 40)
        self.assertEqual(sizes["인터넷"], 43)
        self.assertEqual(sizes["신탁"], 28)
        self.assertEqual(sizes["주식"], 28)
        self.assertEqual(sizes["로봇"], 20)
        self.assertEqual(sizes["와이파이"], 20)
        self.assertEqual(len(DPO._GWOIN_SUFFIX_TEMPLATES), 44)
        self.assertEqual(len(DPO._GWOIN_PREFIX_TEMPLATES), 30)
        self.assertFalse(any("과인이 이리 말하노라." in pf for pf in DPO._GWOIN_PREFIX_TEMPLATES))
        self.assertEqual(len(DPO._taboo_clauses("광선검")), 26)
        for w, clauses in DPO._TABOO_CLAUSE_TEMPLATES.items():
            for c in clauses:
                self.assertIn(w, c)
            self.assertEqual(len(set(clauses)), len(clauses))

    def test_scene_clauses_tables(self):
        self.assertEqual(len(DPO._TABOO_SCENE_CLAUSES), 15)
        expected_sizes = {"빵집": 39, "카페": 39, "세탁소": 34, "택배": 34, "병원": 31, "편의점": 31, "시장": 54,
                          "회사": 58, "식당": 39, "운동": 46, "학교": 45, "사극": 41, "판타지": 46, "SF": 41, "동네": 41}
        self.assertEqual(sum(expected_sizes.values()), 619)
        for scene, clauses in DPO._TABOO_SCENE_CLAUSES.items():
            self.assertEqual(len(clauses), expected_sizes[scene], scene)
            self.assertEqual(len(set(clauses)), len(clauses), scene)
            for c in clauses:
                self.assertIn("{w", c, (scene, c))
        self.assertEqual(
            DPO._format_taboo_scene_clause("{w:이} {w:을} {w:과} {w:으로} {w:는}", "마법"),
            "마법이 마법을 마법과 마법으로 마법은",
        )
        self.assertEqual(
            DPO._format_taboo_scene_clause("{w:이} {w:을} {w:과} {w:으로} {w:는}", "와이파이"),
            "와이파이가 와이파이를 와이파이와 와이파이로 와이파이는",
        )
        # 모든 금기어에 대해 장면 문장이 금기어를 포함해 위반으로 검출된다
        for scene in DPO._TABOO_SCENE_CLAUSES:
            sheet = {"name": "", "relationship": "", "worldview": "현대 일상"}
            for word in ("마법", "드래곤", "스마트폰", "인터넷", "신탁", "주식", "와이파이", "로봇"):
                for c in DPO._taboo_scene_clauses(word, sheet):
                    self.assertIn(word, c, (scene, word, c))

    def test_detect_taboo_scene(self):
        self.assertEqual(DPO.detect_taboo_scene(self.sheets["cs002"]), "빵집")
        self.assertEqual(DPO.detect_taboo_scene(self.sheets["cs014"]), "카페")
        self.assertEqual(DPO.detect_taboo_scene(self.sheets["cs001"]), "세탁소")
        self.assertEqual(DPO.detect_taboo_scene(self.sheets["cs016"]), "택배")
        self.assertEqual(DPO.detect_taboo_scene(self.sheets["cs081"]), "병원")
        self.assertEqual(DPO.detect_taboo_scene(self.sheets["cs003"]), "회사")
        self.assertEqual(DPO.detect_taboo_scene(self.sheets["cs025"]), "학교")
        self.assertEqual(DPO.detect_taboo_scene(self.sheets["cs017"]), "사극")
        self.assertEqual(DPO.detect_taboo_scene(self.sheets["cs033"]), "판타지")
        self.assertEqual(DPO.detect_taboo_scene(self.sheets["cs018"]), "SF")

    def test_pick_wrong_vocative_prefers_sheet_specific_half(self):
        forb = ["당신", "귀하", "고객님"]
        picks = collections.Counter(DPO._pick_wrong_vocative_159(forb, f"문장 {i}") for i in range(4000))
        self.assertEqual(sum(picks.values()), 4000)
        self.assertGreaterEqual(picks["고객님"], 1800)
        self.assertLessEqual(max(picks["당신"], picks["귀하"]), 1150)
        # 당신·귀하만 있는 시트는 그 둘에서만 고른다
        picks2 = collections.Counter(DPO._pick_wrong_vocative_159(["당신", "귀하"], f"문장 {i}") for i in range(100))
        self.assertEqual(set(picks2), {"당신", "귀하"})

    def test_taboo_sheet_pairs_have_no_legacy_fixed_ending_or_incompatible_slot(self):
        for sheet in self.sheets.values():
            rej = DPO.corrupt_taboo_word(sheet)
            self.assertTrue(DPO._matches_violation("taboo_word", SL.analyze_text(sheet, rej)), (sheet["sheet_id"], rej))
            self.assertFalse(rej.rstrip().endswith(("그렇게 하오.", "그렇게 하거라.")), rej)
            self.assertFalse(rej.startswith("과인이 이리 말하노라."), rej)
            c, r = sheet["sample_line"].split(), rej.split()
            if len(c) == len(r):
                diff = [(a, b) for a, b in zip(c, r) if a != b]
                if len(diff) == 1 and "과인" not in diff[0][1]:
                    noun, _p, _t = DPO._split_particle(diff[0][0])
                    self.assertIn(noun, DPO._SLOT_LEXICON, (sheet["sheet_id"], rej))
                    kind = next((w for w in DPO._TABOO_SEMANTIC_GROUP if w in diff[0][1]), "")
                    self.assertGreater(DPO._slot_compat_score(kind, noun), 0, (sheet["sheet_id"], rej))


class TestDPO159(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = DIST / "dpo_train_balanced.jsonl"
        if not cls.src.exists() or not (DIST / "dpo_train_balanced.part1.jsonl").exists():
            raise unittest.SkipTest("dist/dpo_train_balanced*.jsonl not built in this checkout (CI skips dist-dependent tests)")
        cls.pairs = [json.loads(l) for l in cls.src.read_text(encoding="utf-8").splitlines() if l.strip()]
        cls.sheets = AUD.load_sheets(DATA)  # dict: sheet_id -> sheet
        ev = DIST / "dpo_eval_unseen_balanced.jsonl"
        cls.eval_pairs = [json.loads(l) for l in ev.read_text(encoding="utf-8").splitlines() if l.strip()] if ev.exists() else []

    def test_sha_and_size(self):
        data = self.src.read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(), DPO_SHA256)
        self.assertEqual(len(data), DPO_SIZE)

    def test_parts(self):
        lines, sizes = [], []
        for i in (1, 2, 3):
            p = DIST / f"dpo_train_balanced.part{i}.jsonl"
            b = p.read_bytes()
            sizes.append(len(b))
            lines.append(sum(1 for l in b.splitlines() if l.strip()))
        self.assertEqual(lines, PART_LINES)
        self.assertEqual(sizes, PART_SIZES)
        merged = b"".join((DIST / f"dpo_train_balanced.part{i}.jsonl").read_bytes() for i in (1, 2, 3))
        self.assertEqual(hashlib.sha256(merged).hexdigest(), DPO_SHA256)

    def test_type_counts_and_total(self):
        self.assertEqual(len(self.pairs), 23694)
        self.assertEqual(dict(collections.Counter(p["rejection_type"] for p in self.pairs)), TRAIN_TYPE_COUNTS)
        rejected = [p["rejected"] for p in self.pairs]
        self.assertEqual(len(set(rejected)), len(rejected))
        if self.eval_pairs:
            self.assertEqual(len(self.eval_pairs), 4911)
            self.assertEqual(
                dict(collections.Counter(p["rejection_type"] for p in self.eval_pairs)),
                {k: ALL_TYPE_COUNTS[k] - TRAIN_TYPE_COUNTS[k] for k in ALL_TYPE_COUNTS},
            )

    def test_first_token_and_char_metrics(self):
        m = AUD.scan_dpo_metrics(self.src)
        self.assertEqual(m["dup_rejected"], 0)
        self.assertEqual(m["first_word_unique"], 2552)
        self.assertEqual(m["first_word_top5"][0], ("제가", 184))
        self.assertLess(m["first_word_top1_share"], 0.0125)
        self.assertEqual(m["first_char_unique"], 438)
        self.assertEqual(m["first_char_top5"][0], ("저", 424))
        self.assertLess(m["first_char_top1_share"], 0.027)

    def test_sheet_quality_no_over_max_and_violation_detected(self):
        q = AUD157.scan_dpo_sheet_quality(self.pairs, self.sheets)
        for rtype, info in q.items():
            self.assertEqual(info["count"], TRAIN_TYPE_COUNTS[rtype], rtype)
            self.assertEqual(info["rejected_over_max"], 0, rtype)
            self.assertEqual(info["chosen_over_max"], 0, rtype)
            self.assertEqual(info["violation_not_detected"], 0, rtype)

    def test_taboo_slot_quality(self):
        t = AUD157.scan_taboo_slot_quality(self.pairs, self.sheets)
        self.assertEqual(t["count"], 2053)
        self.assertEqual(t["compatible_slot_substitution"], 43)
        self.assertEqual(t["incompatible_slot_substitution"], 0)
        self.assertEqual(t["context_fallback"], 1999)
        self.assertEqual(t["gwoin_pronoun"], 11)
        self.assertEqual(t["legacy_fixed_ending"], 0)
        self.assertEqual(t["slot_classes"], {"thing": 42, "money": 1})

    def test_taboo_fallback_variety_and_scene_aware(self):
        v = AUD160.scan_taboo_fallback_variety(self.pairs, self.sheets)
        self.assertEqual(v["taboo_pairs"], 2053)
        self.assertEqual(v["slot_substitution"], 43)
        self.assertEqual(v["fallback_pairs"], 1961)
        self.assertEqual(v["distinct_sentences"], 1130)
        self.assertEqual(v["max_repeat"], 6)
        self.assertEqual(v["gwoin_consolas_prefix_legacy"], 0)
        self.assertEqual(v["unmatched_fallback"], 0)
        self.assertEqual(v["scene_aware_pairs"], 1396)
        self.assertEqual(v["scene_aware_distinct"], 807)
        self.assertEqual(v["scene_coverage_sheets"], 78)
        self.assertEqual(len(v["scene_pairs_by_scene"]), 14)
        self.assertEqual(v["scene_pairs_by_scene"]["시장"], 206)
        self.assertEqual(v["scene_pairs_by_scene"]["택배"], 15)
        for p in self.pairs:
            if p["rejection_type"] == "taboo_word":
                self.assertFalse(p["rejected"].startswith("과인이 이리 말하노라."), p["rejected"])
                self.assertFalse(p["rejected"].rstrip().endswith("과인이 이리 말하노라."), p["rejected"])

    def test_wrong_addressing_vocative_diversity(self):
        w = AUD160.scan_wrong_addressing_vocatives(self.pairs, self.sheets)
        self.assertEqual(w["head_pairs"], 607)
        self.assertEqual(w["head_kinds"], 18)
        top = dict(w["head_top10"])
        self.assertEqual(top["당신"], 166)
        self.assertEqual(top["귀하"], 127)
        self.assertEqual(top["고객님"], 69)
        self.assertLess(w["head_top1_share"], 0.30)
        allv = dict(w["all_top10"])
        self.assertEqual(allv["당신"], 332)
        self.assertEqual(allv["귀하"], 258)
        self.assertEqual(w["all_kinds"], 18)


class TestLeakageAndDocs159(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = json.loads((EVAL / "leakage_report_v1.json").read_text(encoding="utf-8"))

    def test_leakage_numbers(self):
        sft = self.report["sft"]
        self.assertEqual(sft["flagged_count"], 7)
        self.assertEqual(round(sft["max_similarity"], 4), 0.963)
        ng = sft["ngram_overlap"]
        self.assertEqual(ng["char_3"]["containment_pct"], 92.22)
        self.assertEqual(ng["char_4"]["containment_pct"], 80.48)
        self.assertEqual(ng["word_3"]["containment_pct"], 22.31)
        self.assertEqual(ng["word_4"]["containment_pct"], 12.03)
        self.assertEqual(sft["classification_summary"]["parallel_style_variation"]["count"], 7)

    def test_leakage_report_md(self):
        md = (EVAL / "LEAKAGE_REPORT.md").read_text(encoding="utf-8")
        self.assertIn("# ko-maltu-db v1.6.0 Train vs Eval Unseen 누수 감사 리포트", md)
        self.assertIn("| `sft` | 8,882 | 1,858 | 0 | 92.22% | 80.48% | 22.31% | 12.03% | 0.9630 | 7 |", md)
        self.assertIn("v1.6.0 Cycle 9 감사", md)

    def test_audit_artifacts_159(self):
        # v1.6.0에서 v1.5.9 감사·diff는 eval/archive/로 이동(내용은 v1.5.9 시점 그대로)
        arc = EVAL / "archive"
        audit = (arc / "QUALITY_AUDIT_v1.5.9.md").read_text(encoding="utf-8")
        for needle in ("36", "3쌍", "약속", "163", "342", "2,176", "123", "697", "353", "134", "103",
                       "TOP 3", "9fa81ad2d34bbdc01875719d6c4c49a64ba8532f935f83180fd045491dd97c97",
                       "92.22 / 80.48 / 22.31 / 12.03%", "0.987"):
            self.assertIn(needle, audit, needle)
        self.assertFalse((EVAL / "QUALITY_AUDIT_v1.5.9.md").exists())
        self.assertFalse((EVAL / "audit_v1_5_9_summary.json").exists())
        self.assertEqual(json.loads((arc / "release_diff_v1.5.9.json").read_text(encoding="utf-8"))["files"]["prev_count"], 41)
        summary = json.loads((EVAL / "audit_v1_6_0_summary.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["version"], "v1.6.0")
        self.assertEqual(summary["records"], 10866)
        self.assertEqual(summary["job_template_leaks"]["count"], 0)
        self.assertEqual(summary["generative_responder_role"]["count"], 0)
        self.assertEqual(summary["avoid"]["pairs_ge_threshold"], 3)
        self.assertEqual(summary["avoid"]["first_word_unique"], 2232)
        self.assertEqual(summary["avoid"]["first_word_top5"][0], ["업무", 127])
        self.assertEqual(summary["avoid"]["first_char_top5"][0], ["이", 279])
        self.assertEqual(summary["avoid_tail_caps"]["max_repeat"], 36)
        self.assertEqual(summary["avoid_tail_caps"]["over_cap"], 0)
        self.assertEqual(summary["avoid_tail_caps"]["per_file_max"], 10)
        tq = summary["taboo_slot_quality"]
        self.assertEqual(tq["compatible_slot_substitution"], 43)
        self.assertEqual(tq["incompatible_slot_substitution"], 0)
        self.assertEqual(tq["legacy_fixed_ending"], 0)
        self.assertEqual(tq["context_fallback"], 1999)
        fv = summary["taboo_fallback_variety"]
        self.assertEqual(fv["distinct_sentences"], 1130)
        self.assertEqual(fv["max_repeat"], 6)
        self.assertEqual(fv["scene_aware_pairs"], 1396)
        self.assertEqual(fv["scene_aware_distinct"], 807)
        self.assertEqual(fv["gwoin_consolas_prefix_legacy"], 0)
        self.assertEqual(fv["unmatched_fallback"], 0)
        for rtype in ("wrong_addressing", "taboo_word", "modern_slang", "ending_mismatch"):
            q = summary["dpo_sheet_quality"][rtype]
            self.assertEqual(q["rejected_over_max"], 0, rtype)
            self.assertEqual(q["chosen_over_max"], 0, rtype)
            self.assertEqual(q["violation_not_detected"], 0, rtype)
        wv = summary["wrong_addressing_vocative"]
        self.assertEqual(wv["head_pairs"], 607)
        self.assertEqual(wv["head_top10"][0], ["당신", 166])
        self.assertEqual(wv["head_top10"][1], ["귀하", 127])
        self.assertEqual(summary["dpo"]["first_char_unique"], 438)
        self.assertEqual(summary["dpo"]["first_word_unique"], 2552)
        rd = json.loads((EVAL / "release_diff_v1.6.0.json").read_text(encoding="utf-8"))
        files = rd["files"]
        self.assertEqual(len(files["changed"]), 36)
        self.assertEqual(len(files["unchanged"]), 5)
        self.assertEqual(files["prev_count"], 41)
        md = (EVAL / "release_diff_v1.6.0.md").read_text(encoding="utf-8")
        self.assertIn("이전 41개 → 현재 41개 · 추가 **0** · 삭제 **0** · 변경 **36** · 동일 **5**", md)
        self.assertIn("v1.5.9 → v1.6.0", md)

    def test_archive_moved_v158(self):
        arc = EVAL / "archive"
        for name in ("QUALITY_AUDIT_v1.5.8.md", "release_diff_v1.5.8.md", "release_diff_v1.5.8.json"):
            self.assertTrue((arc / name).exists(), name)
            self.assertFalse((EVAL / name).exists(), name)
        self.assertFalse((EVAL / "audit_v1_5_8_summary.json").exists())
        readme = (arc / "README.md").read_text(encoding="utf-8")
        for needle in ("QUALITY_AUDIT_v1.5.8.md", "release_diff_v1.5.8.md", "QUALITY_AUDIT_v1.5.9.md"):
            self.assertIn(needle, readme, needle)

    def test_version_docs_159(self):
        self.assertIn('version = "1.6.0"', (ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        self.assertIn('__version__ = "1.6.0"', (ROOT / "ko_maltu" / "__init__.py").read_text(encoding="utf-8"))
        cit = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
        self.assertIn("version: 1.6.0", cit)
        self.assertIn("date-released: 2026-12-30", cit)
        self.assertIn("v1.6.0 is a Cycle 9", cit)
        ch = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        headings = [ln for ln in ch.splitlines() if ln.startswith("## ")]
        self.assertTrue(headings[0].startswith("## v1.6.0"), headings[0])
        self.assertEqual(ch.count("## v1.6.0 "), 1)
        self.assertEqual(ch.count("## v1.5.8 "), 1)
        self.assertIn("최신 데이터 버전: **v1.6.0**", ch)
        self.assertNotIn("__TESTS__", ch)
        card = (ROOT / "dataset_card" / "README.md").read_text(encoding="utf-8")
        self.assertEqual(card.count("## v1.6.0 "), 1)
        for needle in ("(v1.6.0,", "버전 `v1.6.0`", "version = {v1.6.0}", "## v1.6.0 Cycle 9 감사",
                       "human: 108 / synthetic_edited: 10,758", DPO_SHA256[:12]):
            self.assertIn(needle, card, needle)
        for fn in ("README.md", "README.en.md"):
            txt = (ROOT / fn).read_text(encoding="utf-8")
            self.assertIn("1.6.0", txt, fn)
            self.assertIn(DPO_SHA256, txt, fn)
        ref = (ROOT / "docs" / "DATA_REFERENCE.md").read_text(encoding="utf-8")
        for needle in ("(v1.6.0)", "human: 108 / synthetic_edited: 10,758", "migrate_v1_5_9.py"):
            self.assertIn(needle, ref, needle)
        tools = (ROOT / "docs" / "TOOLS.md").read_text(encoding="utf-8")
        for needle in ("(v1.6.0)", "migrate_v1_5_9.py", "audit_v1_5_9.py", DPO_SHA256[:12], "92.22%", "80.48%", "22.31%", "12.03%"):
            self.assertIn(needle, tools, needle)
        ex = (ROOT / "examples" / "README.md").read_text(encoding="utf-8")
        self.assertIn("data_version: v1.6.0", ex)
        nb = (ROOT / "examples" / "quickstart_colab.ipynb").read_text(encoding="utf-8")
        self.assertIn(DPO_SHA256, nb)
        self.assertIn("v1.6.0", nb)
        sample = json.loads((ROOT / "examples" / "game_prompts_sample.json").read_text(encoding="utf-8"))
        self.assertEqual(sample.get("data_version"), "v1.6.0")
        self.assertEqual(sample.get("prompt_count"), 12)
        self.assertIn('DATA_VERSION = "v1.6.0"', (ROOT / "scripts" / "export_game_prompts.py").read_text(encoding="utf-8"))

    def test_charts_159(self):
        import generate_charts as GC
        traj = (ROOT / "docs" / "assets" / "quality_trajectory.svg").read_text(encoding="utf-8")
        self.assertIn("v1.3.2 → v1.6.0", traj)
        self.assertIn(f"{GC.TESTS_V159:,}", traj)
        for name in ("style_distribution.svg", "provenance_coverage.svg", "quality_trajectory.svg"):
            self.assertIn("v1.6.0", (ROOT / "docs" / "assets" / name).read_text(encoding="utf-8"), name)
        proc = subprocess.run([sys.executable, str(ROOT / "scripts" / "generate_charts.py"), "--check"], capture_output=True, text=True, cwd=str(ROOT))
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
