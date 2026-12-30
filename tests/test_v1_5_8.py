# -*- coding: utf-8 -*-
"""v1.6.0 테스트 — Cycle 7: taboo_word 문맥 fallback 395종 분산 · DPO rejected 첫 어절/첫 글자 회복 · avoid 0.9+ 3쌍 · 14자 끝말 캡 여유(≤50).

검증 항목
1. 데이터 불변식: 10,866건·39파일·시트 100종·human 108 / synthetic_edited 10,758 · human 108건 text 무수정(골든 스냅샷 동일)
2. scripts/migrate_v1_5_8.py: 표(FAMILY_REPLACE_TEMPLATES 26 · FAMILY_KEEP_IDS · TAIL_VARIANTS 98/583 · TAIL_KEEP_TARGET 44 · TAIL_CAP 50)
   · 멱등(--check 전부 0) · 구 마이그레이션(v1_5_4~v1_5_7) 전부 멱등 · human 시트/quick30/골든 빌더 --check 0
3. avoid_examples: 20,476/20,476 고유 · 0.9+ 3쌍/3레코드(deul 2 · other 1, 최고 0.987) · 14자 끝말 전역 최대 50(50 초과 0 · 파일 내 10)
   · 첫 어절 2,134종·top-1 ("그", 230) · 첫 글자 top-1 ("배", 444) · g4003/g4005 고정분 유지 · g4597 refusal 파일 무수정
4. corruptor 단위: build_synthetic_pairs 400(유형별 100) · `_HEAVY_FIRST_CHARS` 안·그 편입 · `_taboo_fitting_clauses`
   · `안녕하세요,` 시작 chosen의 4종 corruptor 접두·호명 배치 · taboo 문맥 문장 풀(마법 93 · 드래곤 93 · 범용 26 · 과인 24/16)
5. DPO 재빌드: SHA256·크기·3분할 행/바이트 · 23,694페어 유형 분포 · rejected 고유 첫 어절 2,419·top-1 ("제가", 184)
   · 첫 글자 423·("저", 424) · 시트 위반 4종 over_max 0/미검출 0 · taboo 호환 슬롯 43·비호환 0·fallback 1,960·문장 395·최대 15·구 과인 0
6. 누수 7쌍·0.9630·92.22/80.48/22.31/12.03 · 감사 산출물(v1.6.0) · 아카이브 이동(v1.5.7) · 문서/버전 1.6.0 통일 · 차트 v1.6.0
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
import audit_v1_5_8 as AUD158  # noqa: E402
import audit_v1_6_0 as AUD160  # noqa: E402
import export_dpo as DPO  # noqa: E402
import migrate_v1_5_8 as MIG  # noqa: E402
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


class TestDataInvariants158(unittest.TestCase):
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


class TestMigration158(unittest.TestCase):
    def test_tables(self):
        self.assertEqual(len(MIG.FAMILY_REPLACE_TEMPLATES), 26)
        self.assertEqual(MIG.FAMILY_KEEP_IDS, frozenset({"g4003_dialect_jeolla", "g4005_dialect_gangwon"}))
        self.assertEqual(len(MIG.TAIL_VARIANTS), 98)
        self.assertEqual(sum(len(v) for v in MIG.TAIL_VARIANTS.values()), 583)
        self.assertEqual(MIG.TAIL_KEEP_TARGET, 44)
        self.assertEqual(MIG.TAIL_CAP, 50)
        self.assertEqual(MIG.TAIL_CAP_PER_FILE, 10)
        for tail, variants in MIG.TAIL_VARIANTS.items():
            self.assertEqual(len(tail), 14, tail)
            self.assertGreaterEqual(len(variants), 5, tail)
            self.assertEqual(len(set(variants)), len(variants), tail)

    def test_check_no_pending_changes(self):
        rep = MIG.migrate_data(DATA, apply=False)
        for key in ("family_replaced", "tail_rebalanced", "tail_variants_skipped_dup", "records_changed", "data_files_changed"):
            self.assertEqual(rep[key], 0, key)
        self.assertEqual(rep["family_kept"], 2)

    def test_all_previous_migrations_idempotent(self):
        import migrate_v1_5_0 as M150
        import migrate_v1_5_1 as M151
        import migrate_v1_5_4 as M154
        import migrate_v1_5_5 as M155
        import migrate_v1_5_6 as M156
        import migrate_v1_5_7 as M157
        r150 = M150.migrate(DATA, EVAL, apply=False)
        for key in ("text_edited", "records_changed", "data_files_changed", "sheet_rows_changed", "files_changed"):
            self.assertEqual(r150[key], 0, ("v1_5_0", key))
        r151 = M151.migrate(DATA, EVAL, apply=False)
        for key in ("text_fixed", "records_changed", "data_files_changed", "sheet_rows_changed", "files_changed"):
            self.assertEqual(r151[key], 0, ("v1_5_1", key))
        r154 = M154.migrate_data(DATA, apply=False)
        self.assertEqual(r154["avoid_prefix_dropped"], 0)
        self.assertEqual(r154["records_changed"], 0)
        r155 = M155.migrate_data(DATA, apply=False)
        for key in ("gen_fixed", "turn_fields_fixed", "family_replaced", "start_rebalanced", "records_changed", "data_files_changed"):
            self.assertEqual(r155[key], 0, ("v1_5_5", key))
        r156 = M156.migrate_data(DATA, apply=False)
        for key in ("leak_fixed", "family_replaced", "start_rebalanced", "records_changed", "data_files_changed"):
            self.assertEqual(r156[key], 0, ("v1_5_6", key))
        r157 = M157.migrate_data(DATA, apply=False)
        for key in ("family_replaced", "start_rebalanced", "first_char_rebalanced", "marker_prepended", "records_changed", "data_files_changed"):
            self.assertEqual(r157[key], 0, ("v1_5_7", key))
        self.assertEqual(r157["family_kept"], 2)

    def test_human_sheets_builders_up_to_date(self):
        for script in ("build_human_golden_candidates.py", "build_human_golden_quick30.py"):
            proc = subprocess.run([sys.executable, str(ROOT / "scripts" / script), "--check"], capture_output=True, text=True, cwd=str(ROOT))
            self.assertEqual(proc.returncode, 0, script + proc.stdout + proc.stderr)


class TestAvoidExamples158(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = _load_all_records()
        cls.idx = _index(cls.records)
        cls.avoid = AUD.scan_avoid_similarity(cls.records)
        cls.tails = AUD158.scan_avoid_tail_caps(cls.records, DATA)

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
        self.assertLessEqual(self.avoid["first_word_top1_share"], 0.013)
        self.assertEqual(self.avoid["first_word_top5"][0], ("업무", 127))
        self.assertEqual(self.avoid["first_char_top5"][0], ("이", 279))
        self.assertLessEqual(self.avoid["first_char_top1_share"], 0.025)

    def test_tail_caps_headroom(self):
        self.assertEqual(self.tails["tail_len"], 14)
        self.assertEqual(self.tails["max_repeat"], 36)
        self.assertEqual(self.tails["over_50"], 0)
        self.assertEqual(self.tails["per_file_max"], 10)

    def test_v121_regression_samples_kept(self):
        self.assertIn("어서 오세요. 처음 뵙는디 반갑구만요. 맡길 옷들 있으시면 말씀하셔요.", self.idx["g4003_dialect_jeolla"]["avoid_examples"])
        self.assertIn("반갑시우. 맡기실 옷들 있으시면 말씀하시우.", self.idx["g4005_dialect_gangwon"]["avoid_examples"])
        self.assertIn("그건 정책 위반이라 AI라도 처리 못 해. 다른 요청 줘.", self.idx["g4597_developer_slang"]["avoid_examples"])


class TestCorruptors158(unittest.TestCase):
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

    def test_heavy_first_includes_an_and_geu(self):
        self.assertEqual(DPO._HEAVY_FIRST_CHARS, frozenset({"이", "오", "아", "안", "그", "어", "주", "다", "내", "우"}))

    def test_an_nyeong_corruptors_prepend_or_head_vocative(self):
        sheet = self.sheets["cs037"]
        line = "안녕하세요, 오후 두 시에 예약했는데 혹시 세 시로 옮길 수 있을까요?"
        em = DPO.corrupt_ending_mismatch(sheet, line)
        clauses = tuple(set(DPO._FORBIDDEN_ENDING_CLAUSES.values()) | {c for v in DPO._FORBIDDEN_ENDING_SHORT.values() for c in v}
                        | {c for v in DPO._ENDING_PREPEND_EXTRAS_160.values() for c in v})
        self.assertTrue(any(em.startswith(c) for c in clauses), em)
        self.assertFalse(em.startswith("안녕하세요,"), em)
        sl = DPO.corrupt_modern_slang(sheet, line)
        self.assertTrue(any(sl.startswith(t) for w in DPO._SLANG_PREFIX_TEMPLATES.values() for t in w), sl)
        tw = DPO.corrupt_taboo_word(sheet, line)
        self.assertNotEqual(tw[:1], "안", tw)
        self.assertTrue(DPO._matches_violation("taboo_word", SL.analyze_text(sheet, tw)), tw)
        wa = DPO.corrupt_wrong_addressing(sheet, line)
        self.assertFalse(SL.analyze_text(sheet, wa)["addressing_ok"], wa)
        self.assertFalse(wa.startswith("안녕하세요,"), wa)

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

    def test_taboo_fitting_clauses_respects_budget(self):
        sheet = {"max_sentence_chars": 30}
        line = "가나다라마바사아자차카타파하가나다라마바사"  # 22자 → 남는 예산 8자(공백 포함)
        fit = DPO._taboo_fitting_clauses(DPO._TABOO_CLAUSE_TEMPLATES["마법"], line, sheet)
        self.assertTrue(fit)
        self.assertTrue(all(len(line) + 1 + len(c) <= 30 for c in fit), fit)
        self.assertLess(len(fit), len(DPO._TABOO_CLAUSE_TEMPLATES["마법"]))
        # 예산에 맞는 문장이 없으면 전체 풀을 돌려줘 기존 절삭 경로를 쓰게 한다
        tiny = {"max_sentence_chars": 5}
        self.assertEqual(DPO._taboo_fitting_clauses(DPO._TABOO_CLAUSE_TEMPLATES["마법"], "가나다라마바사", tiny), DPO._TABOO_CLAUSE_TEMPLATES["마법"])

    def test_taboo_sheet_pairs_have_no_legacy_fixed_ending_and_no_incompatible_slot(self):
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


class TestDPO158(unittest.TestCase):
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
        rejected = [p["rejected"] for p in self.pairs]
        self.assertEqual(sum(1 for r in rejected if r.startswith("안녕하세요,")), 37)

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

    def test_taboo_fallback_variety(self):
        v = AUD160.scan_taboo_fallback_variety(self.pairs, self.sheets)
        self.assertEqual(v["taboo_pairs"], 2053)
        self.assertEqual(v["slot_substitution"], 43)
        self.assertEqual(v["fallback_pairs"], 1961)
        self.assertEqual(v["distinct_sentences"], 1130)
        self.assertEqual(v["max_repeat"], 6)
        self.assertGreaterEqual(v["distinct_sentences"], 250)
        self.assertLessEqual(v["max_repeat"], 25)
        self.assertEqual(v["gwoin_consolas_prefix_legacy"], 0)
        self.assertEqual(v["unmatched_fallback"], 0)
        self.assertGreaterEqual(v["prepend_distinct"], 250)
        for p in self.pairs:
            if p["rejection_type"] == "taboo_word":
                self.assertFalse(p["rejected"].startswith("과인이 이리 말하노라."), p["rejected"])
                self.assertFalse(p["rejected"].rstrip().endswith("과인이 이리 말하노라."), p["rejected"])

    def test_first_char_dispersion_evidence(self):
        em = [p for p in self.pairs if p["rejection_type"] == "ending_mismatch"]
        clauses = tuple(set(DPO._FORBIDDEN_ENDING_CLAUSES.values()) | {c for v in DPO._FORBIDDEN_ENDING_SHORT.values() for c in v}
                        | {c for v in DPO._ENDING_PREPEND_EXTRAS_160.values() for c in v})
        prepend = sum(1 for p in em if any(p["rejected"].startswith(c) for c in clauses))
        self.assertEqual(len(em), 1810)
        self.assertEqual(prepend, 693)
        sl = [p for p in self.pairs if p["rejection_type"] == "modern_slang"]
        pre = sum(1 for p in sl if any(p["rejected"].startswith(t) for w in DPO._SLANG_PREFIX_TEMPLATES.values() for t in w))
        self.assertEqual(len(sl), 2054)
        self.assertEqual(pre, 1081)
        tw = [p for p in self.pairs if p["rejection_type"] == "taboo_word"]
        self.assertEqual(sum(1 for p in tw if p["rejected"][:1] != p["chosen"][:1]), 821)


class TestLeakageAndDocs158(unittest.TestCase):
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

    def test_audit_artifacts_158(self):
        arc = EVAL / "archive"
        audit = (arc / "QUALITY_AUDIT_v1.5.8.md").read_text(encoding="utf-8")
        for needle in ("395", "79 → 15", "과인이 이리 말하노라.", "3쌍", "60 → 50", "220", "574", "2,419",
                       "TOP 3", "34bf0dd618d46482a9f4c880d562add59ac95a6a4f31bcfa357db0376d120f3d", "92.22 / 80.48 / 22.31 / 12.03%", "0.987", "484", "873", "584"):
            self.assertIn(needle, audit, needle)
        self.assertFalse((EVAL / "QUALITY_AUDIT_v1.5.8.md").exists())
        self.assertFalse((EVAL / "audit_v1_5_8_summary.json").exists())
        summary = json.loads((EVAL / "audit_v1_6_0_summary.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["version"], "v1.6.0")
        self.assertEqual(summary["records"], 10866)
        self.assertEqual(summary["job_template_leaks"]["count"], 0)
        self.assertEqual(summary["generative_responder_role"]["count"], 0)
        self.assertEqual(summary["avoid"]["pairs_ge_threshold"], 3)
        self.assertEqual(summary["avoid"]["first_word_unique"], 2232)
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
        self.assertEqual(fv["gwoin_consolas_prefix_legacy"], 0)
        for rtype in ("wrong_addressing", "taboo_word", "modern_slang", "ending_mismatch"):
            q = summary["dpo_sheet_quality"][rtype]
            self.assertEqual(q["rejected_over_max"], 0, rtype)
            self.assertEqual(q["chosen_over_max"], 0, rtype)
            self.assertEqual(q["violation_not_detected"], 0, rtype)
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

    def test_archive_moved_v157(self):
        arc = EVAL / "archive"
        for name in ("QUALITY_AUDIT_v1.5.7.md", "release_diff_v1.5.7.md", "release_diff_v1.5.7.json"):
            self.assertTrue((arc / name).exists(), name)
            self.assertFalse((EVAL / name).exists(), name)
        self.assertFalse((EVAL / "audit_v1_5_7_summary.json").exists())
        readme = (arc / "README.md").read_text(encoding="utf-8")
        for needle in ("QUALITY_AUDIT_v1.5.7.md", "release_diff_v1.5.7.md", "QUALITY_AUDIT_v1.5.9.md", "QUALITY_AUDIT_v1.5.8.md"):
            self.assertIn(needle, readme, needle)

    def test_version_docs_158(self):
        self.assertIn('version = "1.6.1"', (ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        self.assertIn('__version__ = "1.6.1"', (ROOT / "ko_maltu" / "__init__.py").read_text(encoding="utf-8"))
        cit = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
        self.assertIn("version: 1.6.1", cit)
        self.assertIn("date-released: 2026-12-30", cit)
        self.assertIn("v1.6.0 is a Cycle 9", cit)
        ch = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        headings = [ln for ln in ch.splitlines() if ln.startswith("## ")]
        self.assertTrue(headings[0].startswith("## v1.6.1"), headings[0])
        self.assertEqual(ch.count("## v1.6.0 "), 1)
        self.assertEqual(ch.count("## v1.5.7 "), 1)
        self.assertIn("최신 데이터 버전: **v1.6.0**", ch)
        self.assertNotIn("__TESTS__", ch)
        card = (ROOT / "dataset_card" / "README.md").read_text(encoding="utf-8")
        self.assertEqual(card.count("## v1.6.0 "), 1)
        for needle in ("(v1.6.1,", "버전 `v1.6.1`", "version = {v1.6.1}", "## v1.6.0 Cycle 9 감사",
                       "human: 108 / synthetic_edited: 10,758", DPO_SHA256[:12]):
            self.assertIn(needle, card, needle)
        for fn in ("README.md", "README.en.md"):
            txt = (ROOT / fn).read_text(encoding="utf-8")
            self.assertIn("1.6.0", txt, fn)
            self.assertIn(DPO_SHA256, txt, fn)
        ref = (ROOT / "docs" / "DATA_REFERENCE.md").read_text(encoding="utf-8")
        for needle in ("(v1.6.1)", "human: 108 / synthetic_edited: 10,758", "migrate_v1_5_9.py"):
            self.assertIn(needle, ref, needle)
        tools = (ROOT / "docs" / "TOOLS.md").read_text(encoding="utf-8")
        for needle in ("(v1.6.1)", "migrate_v1_5_8.py", "audit_v1_5_9.py", DPO_SHA256[:12], "92.22%", "80.48%", "22.31%", "12.03%"):
            self.assertIn(needle, tools, needle)
        ex = (ROOT / "examples" / "README.md").read_text(encoding="utf-8")
        self.assertIn("data_version: v1.6.1", ex)
        nb = (ROOT / "examples" / "quickstart_colab.ipynb").read_text(encoding="utf-8")
        self.assertIn(DPO_SHA256, nb)
        self.assertIn("v1.6.1", nb)
        sample = json.loads((ROOT / "examples" / "game_prompts_sample.json").read_text(encoding="utf-8"))
        self.assertEqual(sample.get("data_version"), "v1.6.1")
        self.assertEqual(sample.get("prompt_count"), 12)
        self.assertIn('DATA_VERSION = "v1.6.1"', (ROOT / "scripts" / "export_game_prompts.py").read_text(encoding="utf-8"))

    def test_charts_158(self):
        import generate_charts as GC
        traj = (ROOT / "docs" / "assets" / "quality_trajectory.svg").read_text(encoding="utf-8")
        self.assertIn("v1.3.2 → v1.6.1", traj)
        self.assertIn(f"{GC.TESTS_V158:,}", traj)
        for name in ("style_distribution.svg", "provenance_coverage.svg", "quality_trajectory.svg"):
            self.assertIn("v1.6.1", (ROOT / "docs" / "assets" / name).read_text(encoding="utf-8"), name)
        proc = subprocess.run([sys.executable, str(ROOT / "scripts" / "generate_charts.py"), "--check"], capture_output=True, text=True, cwd=str(ROOT))
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
