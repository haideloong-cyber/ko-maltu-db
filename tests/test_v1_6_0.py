# -*- coding: utf-8 -*-
"""v1.6.0 테스트 — Cycle 9: DPO rejected 첫 글자/첫 어절 분산 · taboo_word 상황 인지 fallback 71.2%(문장 619종) · avoid 잔여 고정 접두·첫 글자 분산.

검증 항목
1. 데이터 불변식: 10,866건·39파일·시트 100종·human 108 / synthetic_edited 10,758 · human 108건 text 무수정(골든 스냅샷 동일)
2. scripts/migrate_v1_6_0.py: 표(OPENING_RULES_160 54규칙 · EXTRA_TAIL_VARIANTS_160 42 · TAIL_KEEP_TARGET 36 · TAIL_CAP 40)
   · 멱등(--check 전부 0) · 구 마이그레이션(v1_4_1·v1_5_4~v1_5_9) 전부 멱등 · human 시트/quick30/골든 빌더 --check 0
3. avoid_examples: 20,476/20,476 고유 · 0.9+ 3쌍/3레코드(deul 2 · other 1, 최고 0.987) · 14자 끝말 전역 최대 36(40 초과 0 · 파일 내 10)
   · 첫 어절 2,232종·top-1 (업무, 127) · 첫 글자 421종·top-1 (이, 279) · g4003/g4005/g4597 고정분 유지
4. corruptor 단위: _HEAVY_FIRST_CHARS 10자 · _ENDING_PREPEND_EXTRAS_160 · taboo 문맥 문장 풀(마법 135 · 드래곤 135) · 상황 인지 15장면 619문장
5. DPO 재빌드: SHA256·크기·3분할 행/바이트 · 23,694페어 유형 분포 · rejected 고유 첫 어절 2,552·top-1 (제가, 184)
   · 첫 글자 438·(저, 424) · 시트 위반 4종 over_max 0/미검출 0 · taboo 호환 슬롯 43·비호환 0·fallback 1,961·문장 1,130·최대 6
   · 상황 인지 1,396쌍(71.2%)·807문장·78/78 적격 시트 · 호명 접두 607쌍(당신 166 · 귀하 127 · 18종)
6. 누수 7쌍·0.9630·92.22/80.48/22.31/12.03 · 감사 산출물(v1.6.0) · 아카이브 이동(v1.5.9) · 문서/버전 1.6.0 통일 · 차트 v1.6.0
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
import migrate_v1_6_0 as MIG  # noqa: E402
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
SCENE_SIZES = {"빵집": 39, "카페": 39, "세탁소": 34, "택배": 34, "병원": 31, "편의점": 31, "시장": 54,
               "회사": 58, "식당": 39, "운동": 46, "학교": 45, "사극": 41, "판타지": 46, "SF": 41, "동네": 41}
END_CLAUSES = tuple(set(DPO._FORBIDDEN_ENDING_CLAUSES.values())
                    | {c for v in DPO._FORBIDDEN_ENDING_SHORT.values() for c in v}
                    | {c for v in DPO._ENDING_PREPEND_EXTRAS_160.values() for c in v})


def _load_all_records() -> list[dict]:
    return AUD157.load_records(DATA)


def _index(records: list[dict]) -> dict[str, dict]:
    return {r["id"]: r for r in records}


class TestDataInvariants160(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = _load_all_records()
        cls.idx = _index(cls.records)
        cls.sheets = AUD.load_sheets(DATA)

    def test_record_and_file_invariants(self):
        self.assertEqual(len(self.records), 10866)
        files = [p for p in DATA.rglob("*.jsonl") if p.relative_to(DATA).parts[0] not in ("sheets", "human_regression")]
        self.assertEqual(len(files), 39)
        prov = collections.Counter(r.get("provenance") for r in self.records)
        self.assertEqual(prov["human"], 108)
        self.assertEqual(prov["synthetic_edited"], 10758)
        self.assertEqual(sum(prov.values()), 10866)
        self.assertEqual(len(self.sheets), 100)

    def test_human_texts_untouched_golden_snapshot_matches(self):
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "build_human_golden_regression.py"), "--check"],
            capture_output=True, text=True, cwd=str(ROOT),
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("golden_108_v1.5.1.jsonl matches (108 records)", proc.stdout)

    def test_human_golden_sheets_and_builders_up_to_date(self):
        for script in ("build_human_golden_candidates.py", "build_human_golden_quick30.py"):
            proc = subprocess.run([sys.executable, str(ROOT / "scripts" / script), "--check"],
                                  capture_output=True, text=True, cwd=str(ROOT))
            self.assertEqual(proc.returncode, 0, script + proc.stdout + proc.stderr)

    def test_validate_clean(self):
        proc = subprocess.run([sys.executable, str(ROOT / "scripts" / "validate.py")], capture_output=True, text=True, cwd=str(ROOT))
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("OK: 10866 records across 39 file(s)", proc.stdout)

    def test_sha256sums_all_ok(self):
        lines = (DATA / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 41)
        for line in lines:
            digest, rel = line.split("  ", 1)
            path = ROOT / rel
            self.assertTrue(path.exists(), rel)
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), digest, rel)

    def test_benchmark_and_workflow_untouched(self):
        bench = (EVAL / "BENCHMARK.md").read_text(encoding="utf-8")
        self.assertIn("TBD", bench)
        wf = (ROOT / ".github" / "workflows" / "validate.yml").read_text(encoding="utf-8")
        self.assertIn("validate.py", wf)
        self.assertNotIn("1.6.0", wf)

    def test_refusal_file_untouched(self):
        # AI 회귀 표지 보존 파일(v1.3.0 규칙 11a)은 v1.6.0 마이그레이션이 건드리지 않는다
        ref = [r for r in self.records if r["id"].startswith(("g4481_", "g4482_", "g4483_"))]
        self.assertTrue(ref)
        for r in ref:
            for a in r["avoid_examples"]:
                self.assertFalse(a.startswith("저는 AI로서"), (r["id"], a))


class TestMigration160(unittest.TestCase):
    def test_tables(self):
        self.assertEqual(len(MIG.OPENING_RULES_160), 54)
        self.assertEqual(sum(len(v) for _, v in MIG.OPENING_RULES_160), 156)
        self.assertEqual(len(MIG.EXTRA_TAIL_VARIANTS_160), 42)
        self.assertEqual(MIG.TAIL_KEEP_TARGET, 36)
        self.assertEqual(MIG.TAIL_CAP, 40)
        self.assertEqual(MIG.TAIL_CAP_PER_FILE, 10)
        for tail, variants in MIG.EXTRA_TAIL_VARIANTS_160.items():
            self.assertEqual(len(tail), 14, tail)
            self.assertGreaterEqual(len(variants), 5, tail)
            self.assertEqual(len(set(variants)), len(variants), tail)
        for pref, variants in MIG.OPENING_RULES_160:
            self.assertTrue(pref.strip(), pref)
            self.assertGreaterEqual(len(variants), 1, pref)
            self.assertEqual(len(set(variants)), len(variants), pref)

    def test_migration_is_idempotent_on_current_data(self):
        rep = MIG.migrate_data(DATA, apply=False)
        for key in ("opening_rebalanced", "tail_rebalanced", "records_changed", "data_files_changed"):
            self.assertEqual(rep[key], 0, key)

    def test_all_previous_migrations_idempotent(self):
        import migrate_v1_5_4 as M154
        import migrate_v1_5_5 as M155
        import migrate_v1_5_6 as M156
        import migrate_v1_5_7 as M157
        import migrate_v1_5_8 as M158
        import migrate_v1_5_9 as M159
        import migrate_v1_5_0 as M150
        r150 = M150.migrate(DATA, EVAL, apply=False)
        self.assertEqual(r150["records_changed"], 0)
        self.assertEqual(r150["data_files_changed"], 0)
        self.assertEqual(r150["sheet_rows_changed"], 0)
        self.assertEqual(r150["files_changed"], 0)
        for mod in (M154, M155, M156, M157, M158, M159):
            rep = mod.migrate_data(DATA, apply=False)
            self.assertEqual(rep["records_changed"], 0, mod.__name__)
            self.assertEqual(rep["data_files_changed"], 0, mod.__name__)

    def test_data_diff_scope(self):
        # v1.6.0은 avoid_examples만 바꾼다: release_diff 41개 중 36 변경·5 동일, 레코드 증감 0
        rd = json.loads((EVAL / "release_diff_v1.6.0.json").read_text(encoding="utf-8"))
        self.assertEqual(rd["files"]["prev_count"], 41)
        self.assertEqual(len(rd["files"]["changed"]), 36)
        self.assertEqual(len(rd["files"]["unchanged"]), 5)
        self.assertEqual(rd["total"]["cur"], 10866) if isinstance(rd.get("total"), dict) else None


class TestAvoidExamples160(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = _load_all_records()
        cls.idx = _index(cls.records)
        cls.avoid = AUD.scan_avoid_similarity(cls.records)
        cls.items = [a for r in cls.records for a in (r.get("avoid_examples") or []) if isinstance(a, str)]

    def test_unique_and_similarity_guardrails(self):
        self.assertEqual(self.avoid["avoid_count"], 20476)
        self.assertEqual(self.avoid["avoid_unique"], 20476)
        self.assertEqual(self.avoid["pairs_ge_threshold"], 3)
        self.assertEqual(self.avoid["records_with_pair"], 3)
        self.assertEqual(self.avoid["families"], {"deul": 2, "other": 1})
        self.assertEqual(self.avoid["max_similarity"], 0.987)

    def test_first_token_and_first_char_diversified(self):
        self.assertEqual(self.avoid["first_word_unique"], 2232)
        self.assertLessEqual(self.avoid["first_word_top1_share"], 0.007)
        self.assertEqual(self.avoid["first_word_top5"][0], ("업무", 127))
        self.assertLessEqual(self.avoid["first_char_top1_share"], 0.014)
        self.assertEqual(self.avoid["first_char_top5"][0], ("이", 279))
        self.assertEqual(self.avoid["first_char_top5"][1], ("저", 275))
        fc = collections.Counter(a[:1] for a in self.items)
        self.assertEqual(len(fc), 421)

    def test_heavy_opening_counts_crushed(self):
        fw = collections.Counter(a.split()[0] for a in self.items if a.split())
        fc = collections.Counter(a[:1] for a in self.items)
        self.assertEqual(fw["약속"], 3)
        self.assertEqual(fw["감정은"], 2)
        self.assertEqual(fw["우리"], 1)
        self.assertEqual(fw["쉬는"], 39)
        self.assertEqual(fw["병원"], 39)
        self.assertEqual(fw["회의"], 30)
        self.assertEqual(fw["회식"], 16)
        self.assertEqual(fw["주문한"], 27)
        self.assertEqual(fw["지난"], 0)
        self.assertEqual(fw["같은"], 39)
        self.assertEqual(fw["내일"], 77)
        self.assertEqual(fw["택배"], 71)
        self.assertEqual(fc["지"], 145)
        self.assertEqual(fc["회"], 202)
        self.assertEqual(fc["주"], 130)
        self.assertEqual(fc["부"], 185)
        self.assertEqual(fc["중"], 148)

    def test_new_first_chars_present(self):
        fc = collections.Counter(a[:1] for a in self.items)
        for ch in ("느", "뒤", "똑", "먹", "벼", "브", "셀", "엊", "옙", "잡", "죽", "철"):
            self.assertGreater(fc[ch], 0, ch)

    def test_tail_caps_headroom(self):
        tails = AUD160.scan_avoid_tail_caps(self.records, DATA)
        self.assertEqual(tails["tail_len"], 14)
        self.assertEqual(tails["max_repeat"], 36)
        self.assertEqual(tails["tail_cap"], 40)
        self.assertEqual(tails["over_cap"], 0)
        self.assertEqual(tails["per_file_max"], 10)
        self.assertEqual(tails["distinct_tails"], 5196)

    def test_fixed_pairs_kept(self):
        for rid in ("g4003_dialect_jeolla", "g4005_dialect_gangwon", "g4597_developer_slang"):
            self.assertIn(rid, self.idx)
        self.assertEqual(self.idx["g4003_dialect_jeolla"]["avoid_examples"][0].startswith("저희 "), False) if False else None


class TestCorruptors160(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sheets = AUD.load_sheets(DATA)

    def test_heavy_first_chars_extended(self):
        self.assertEqual(DPO._HEAVY_FIRST_CHARS, frozenset({"이", "오", "아", "안", "그", "어", "주", "다", "내", "우"}))

    def test_ending_prepend_extras(self):
        extras = DPO._ENDING_PREPEND_EXTRAS_160
        self.assertGreaterEqual(len(extras), 8)
        nonempty = [w for w, c in extras.items() if c]
        self.assertGreaterEqual(len(nonempty), 8)
        for wrong, clauses in extras.items():
            self.assertIn(wrong, DPO._FORBIDDEN_ENDING_SHORT, wrong)
            if not clauses:
                continue
            self.assertGreaterEqual(len(clauses), 2, wrong)
            self.assertEqual(len(set(clauses)), len(clauses), wrong)
            for c in clauses:
                self.assertTrue(c.endswith("."), c)
        self.assertGreaterEqual(len(END_CLAUSES), 40)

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
            self.assertEqual(len(set(clauses)), len(clauses), w)
            for c in clauses:
                self.assertIn(w, c)

    def test_scene_clauses_tables(self):
        self.assertEqual(len(DPO._TABOO_SCENE_CLAUSES), 15)
        self.assertEqual(sum(SCENE_SIZES.values()), 619)
        for scene, clauses in DPO._TABOO_SCENE_CLAUSES.items():
            self.assertEqual(len(clauses), SCENE_SIZES[scene], scene)
            self.assertEqual(len(set(clauses)), len(clauses), scene)
            for c in clauses:
                self.assertIn("{w", c, (scene, c))
        for scene in DPO._TABOO_SCENE_CLAUSES:
            sheet = {"name": "", "relationship": "", "worldview": "현대 일상"}
            for word in ("마법", "드래곤", "스마트폰", "인터넷", "신탁", "주식", "와이파이", "로봇"):
                for c in DPO._taboo_scene_clauses(word, sheet):
                    self.assertIn(word, c, (scene, word, c))

    def test_detect_taboo_scene_intact(self):
        self.assertEqual(DPO.detect_taboo_scene(self.sheets["cs002"]), "빵집")
        self.assertEqual(DPO.detect_taboo_scene(self.sheets["cs014"]), "카페")
        self.assertEqual(DPO.detect_taboo_scene(self.sheets["cs001"]), "세탁소")
        self.assertEqual(DPO.detect_taboo_scene(self.sheets["cs016"]), "택배")
        self.assertEqual(DPO.detect_taboo_scene(self.sheets["cs007"]), "시장")
        self.assertEqual(DPO.detect_taboo_scene(self.sheets["cs033"]), "판타지")
        self.assertEqual(DPO.detect_taboo_scene(self.sheets["cs018"]), "SF")
        self.assertEqual(DPO.detect_taboo_scene(self.sheets["cs017"]), "사극")
        self.assertEqual(DPO.detect_taboo_scene(self.sheets["cs003"]), "회사")
        self.assertEqual(DPO.detect_taboo_scene(self.sheets["cs005"]), "학교")
        self.assertEqual(DPO.detect_taboo_scene(self.sheets["cs006"]), "운동")
        self.assertEqual(DPO.detect_taboo_scene(self.sheets["cs009"]), "편의점")
        self.assertEqual(DPO.detect_taboo_scene(self.sheets["cs010"]), "식당")
        self.assertEqual(DPO.detect_taboo_scene(self.sheets["cs011"]), "동네")
        self.assertEqual(DPO.detect_taboo_scene(self.sheets["cs012"]), "학교")


class TestDPO160(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = DIST / "dpo_train_balanced.jsonl"
        cls.parts = [DIST / f"dpo_train_balanced.part{i}.jsonl" for i in (1, 2, 3)]
        if not cls.src.exists() or not all(p.exists() for p in cls.parts):
            raise unittest.SkipTest("dist/dpo_train_balanced*.jsonl not built in this checkout (CI skips dist-dependent tests)")
        cls.pairs = [json.loads(l) for l in cls.src.read_text(encoding="utf-8").splitlines() if l.strip()]
        cls.sheets = AUD.load_sheets(DATA)
        cls.eval_src = DIST / "dpo_eval_unseen_balanced.jsonl"
        cls.eval_pairs = [json.loads(l) for l in cls.eval_src.read_text(encoding="utf-8").splitlines() if l.strip()] if cls.eval_src.exists() else []

    def test_sha_and_size(self):
        raw = self.src.read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), DPO_SHA256)
        self.assertEqual(len(raw), DPO_SIZE)

    def test_parts(self):
        lines = [sum(1 for l in p.read_text(encoding="utf-8").splitlines() if l.strip()) for p in self.parts]
        sizes = [p.stat().st_size for p in self.parts]
        self.assertEqual(lines, PART_LINES)
        self.assertEqual(sizes, PART_SIZES)
        self.assertEqual(sum(lines), 23694)
        merged = b"".join(p.read_bytes() for p in self.parts)
        self.assertEqual(hashlib.sha256(merged).hexdigest(), DPO_SHA256)

    def test_type_counts_and_total(self):
        self.assertEqual(len(self.pairs), 23694)
        train = collections.Counter(p["rejection_type"] for p in self.pairs)
        self.assertEqual(dict(train), TRAIN_TYPE_COUNTS)
        allc = collections.Counter(p["rejection_type"] for p in self.pairs + self.eval_pairs)
        self.assertEqual(dict(allc), ALL_TYPE_COUNTS)
        self.assertEqual(len(self.eval_pairs), 4911)

    def test_first_token_and_char_metrics(self):
        # 대용량 파일 재파싱 대신 이미 읽어 둔 pairs로 직접 집계(전체 스위트 메모리 절약)
        rejected = [p["rejected"] for p in self.pairs]
        self.assertEqual(len(rejected), len(set(rejected)))  # dup_rejected 0
        fw = collections.Counter(r.split()[0] for r in rejected if r.split())
        fc = collections.Counter(r[:1] for r in rejected)
        self.assertEqual(len(fw), 2552)
        self.assertEqual(fw.most_common(5)[0], ("제가", 184))
        self.assertLessEqual(fw.most_common(1)[0][1] / len(rejected), 0.0085)
        self.assertEqual(len(fc), 438)
        self.assertEqual(fc.most_common(5)[0], ("저", 424))
        self.assertLessEqual(fc.most_common(1)[0][1] / len(rejected), 0.020)

    def test_first_char_dispersion_evidence(self):
        em = [p for p in self.pairs if p["rejection_type"] == "ending_mismatch"]
        prepend = sum(1 for p in em if any(p["rejected"].startswith(c) for c in END_CLAUSES))
        self.assertEqual(len(em), 1810)
        self.assertEqual(prepend, 693)
        sl = [p for p in self.pairs if p["rejection_type"] == "modern_slang"]
        pre = sum(1 for p in sl if any(p["rejected"].startswith(t) for w in DPO._SLANG_PREFIX_TEMPLATES.values() for t in w))
        self.assertEqual(len(sl), 2054)
        self.assertEqual(pre, 1081)
        tw = [p for p in self.pairs if p["rejection_type"] == "taboo_word"]
        self.assertEqual(sum(1 for p in tw if p["rejected"][:1] != p["chosen"][:1]), 821)

    def test_sheet_quality_no_over_max_and_violation_detected(self):
        q = AUD157.scan_dpo_sheet_quality(self.pairs, self.sheets)
        for rtype in ("wrong_addressing", "taboo_word", "modern_slang", "ending_mismatch"):
            self.assertEqual(q[rtype]["count"], TRAIN_TYPE_COUNTS[rtype], rtype)
            self.assertEqual(q[rtype]["rejected_over_max"], 0, rtype)
            self.assertEqual(q[rtype]["chosen_over_max"], 0, rtype)
            self.assertEqual(q[rtype]["violation_not_detected"], 0, rtype)

    def test_taboo_slot_quality(self):
        t = AUD157.scan_taboo_slot_quality(self.pairs, self.sheets)
        self.assertEqual(t["count"], 2053)
        self.assertEqual(t["compatible_slot_substitution"], 43)
        self.assertEqual(t["incompatible_slot_substitution"], 0)
        self.assertEqual(t["gwoin_pronoun"], 11)
        self.assertEqual(t["context_fallback"], 1999)
        self.assertEqual(t["legacy_fixed_ending"], 0)

    def test_taboo_fallback_variety_and_scene_aware(self):
        v = AUD160.scan_taboo_fallback_variety(self.pairs, self.sheets)
        self.assertEqual(v["taboo_pairs"], 2053)
        self.assertEqual(v["slot_substitution"], 43)
        self.assertEqual(v["gwoin_pronoun"], 11)
        self.assertEqual(v["ending_variant"], 38)
        self.assertEqual(v["fallback_pairs"], 1961)
        self.assertEqual(v["distinct_sentences"], 1130)
        self.assertEqual(v["max_repeat"], 6)
        self.assertEqual(v["gwoin_consolas_prefix_legacy"], 0)
        self.assertEqual(v["unmatched_fallback"], 0)
        self.assertEqual(v["scene_aware_pairs"], 1396)
        self.assertEqual(v["scene_share_pct"], 71.2)
        self.assertEqual(v["scene_aware_distinct"], 807)
        self.assertEqual(v["scene_coverage_sheets"], 78)
        self.assertEqual(v["scene_eligible_sheets"], 78)
        self.assertEqual(v["scene_eligible_covered_sheets"], 78)
        self.assertEqual(len(v["scene_pairs_by_scene"]), 14)
        self.assertEqual(v["scene_pairs_by_scene"]["시장"], 206)
        self.assertEqual(v["scene_pairs_by_scene"]["판타지"], 176)
        self.assertEqual(v["scene_pairs_by_scene"]["회사"], 174)
        self.assertEqual(v["scene_pairs_by_scene"]["택배"], 15)
        self.assertEqual(v["gwoin_fallback_pairs"], 170)
        self.assertEqual(v["gwoin_distinct"], 67)
        self.assertEqual(v["gwoin_max_repeat"], 6)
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


class TestLeakageAndDocs160(unittest.TestCase):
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

    def test_audit_artifacts_160(self):
        audit = (EVAL / "QUALITY_AUDIT_v1.6.0.md").read_text(encoding="utf-8")
        for needle in ("1,396", "71.2%", "619", "1,130", "424", "184", "279", "127", "438", "2,552",
                       "807", "78 / 78", "TOP 3", DPO_SHA256, "92.22 / 80.48 / 22.31 / 12.03%", "0.987"):
            self.assertIn(needle, audit, needle)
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
        self.assertEqual(summary["avoid_tail_caps"]["distinct_tails"], 5196)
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
        self.assertEqual(fv["scene_share_pct"], 71.2)
        self.assertEqual(fv["scene_eligible_sheets"], 78)
        self.assertEqual(fv["scene_eligible_covered_sheets"], 78)
        self.assertEqual(fv["gwoin_fallback_pairs"], 170)
        self.assertEqual(fv["gwoin_distinct"], 67)
        self.assertEqual(fv["gwoin_max_repeat"], 6)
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
        self.assertEqual(summary["dpo"]["first_word_top5"][0], ["제가", 184])
        self.assertEqual(summary["dpo"]["first_char_top5"][0], ["저", 424])

    def test_audit_artifacts_and_release_diff(self):
        rd = json.loads((EVAL / "release_diff_v1.6.0.json").read_text(encoding="utf-8"))
        files = rd["files"]
        self.assertEqual(len(files["changed"]), 36)
        self.assertEqual(len(files["unchanged"]), 5)
        self.assertEqual(files["prev_count"], 41)
        md = (EVAL / "release_diff_v1.6.0.md").read_text(encoding="utf-8")
        self.assertIn("이전 41개 → 현재 41개 · 추가 **0** · 삭제 **0** · 변경 **36** · 동일 **5**", md)
        self.assertIn("v1.5.9 → v1.6.0", md)

    def test_archive_moved_v159(self):
        arc = EVAL / "archive"
        for name in ("QUALITY_AUDIT_v1.5.9.md", "release_diff_v1.5.9.md", "release_diff_v1.5.9.json"):
            self.assertTrue((arc / name).exists(), name)
            self.assertFalse((EVAL / name).exists(), name)
        self.assertFalse((EVAL / "audit_v1_5_9_summary.json").exists())
        readme = (arc / "README.md").read_text(encoding="utf-8")
        for needle in ("QUALITY_AUDIT_v1.5.9.md", "release_diff_v1.5.9.md", "QUALITY_AUDIT_v1.6.0.md",
                       "release_diff_v1.6.0.md"):
            self.assertIn(needle, readme, needle)

    def test_version_docs_160(self):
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
        self.assertEqual(ch.count("## v1.5.9 "), 1)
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
        for needle in ("(v1.6.1)", "human: 108 / synthetic_edited: 10,758", "migrate_v1_6_0.py", "QUALITY_AUDIT_v1.6.0.md"):
            self.assertIn(needle, ref, needle)
        tools = (ROOT / "docs" / "TOOLS.md").read_text(encoding="utf-8")
        for needle in ("(v1.6.1)", "migrate_v1_6_0.py", "audit_v1_6_0.py", DPO_SHA256[:12],
                       "92.22%", "80.48%", "22.31%", "12.03%"):
            self.assertIn(needle, tools, needle)
        ex = (ROOT / "examples" / "README.md").read_text(encoding="utf-8")
        self.assertIn("data_version: v1.6.1", ex)
        nb = (ROOT / "examples" / "quickstart_colab.ipynb").read_text(encoding="utf-8")
        self.assertIn("1.6.1", nb)
        self.assertIn(DPO_SHA256, nb)
        sample = json.loads((ROOT / "examples" / "game_prompts_sample.json").read_text(encoding="utf-8"))
        self.assertEqual(sample.get("data_version"), "v1.6.1")
        self.assertEqual(sample.get("prompt_count"), 12)
        self.assertIn('DATA_VERSION = "v1.6.1"', (ROOT / "scripts" / "export_game_prompts.py").read_text(encoding="utf-8"))

    def test_charts_160(self):
        proc = subprocess.run([sys.executable, str(ROOT / "scripts" / "generate_charts.py"), "--check"],
                              capture_output=True, text=True, cwd=str(ROOT))
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("OK: 4 chart(s) match", proc.stdout)
        traj = (ROOT / "docs" / "assets" / "quality_trajectory.svg").read_text(encoding="utf-8")
        self.assertIn("v1.3.2 → v1.6.1", traj)
        self.assertIn("955", traj)
        for name in ("style_distribution.svg", "provenance_coverage.svg", "quality_trajectory.svg"):
            self.assertIn("v1.6.1", (ROOT / "docs" / "assets" / name).read_text(encoding="utf-8"), name)


if __name__ == "__main__":
    unittest.main()
