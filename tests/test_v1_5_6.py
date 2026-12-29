# -*- coding: utf-8 -*-
"""v1.5.6 테스트 — Cycle 5: 직업 페르소나 템플릿 누수 45건 전수 교정 · DPO hard-negative 분산 · avoid 첫 토큰 회복.

검증 항목
1. 데이터 불변식: 10,866건·39파일·시트 100종·human 108 / synthetic_edited 10,758 · human text는 p0120 1건만 교정
2. scripts/migrate_v1_5_6.py: 표 크기(LEAK_TEXT_FIX 45 = taxi 34 · market 10 · clerk 1 · HUMAN_TEXT_FIX 1 · FAMILY_KEEP_IDS 2) · 멱등(--check 전부 0) · 구 마이그레이션 동기화
3. 직업 템플릿 누수 스캐너: 현재 0건 · 과거 누수 샘플 검출 · 오탐 통제 샘플(p0071·p0050 등) 0
4. 교정 텍스트 45건: 스타일 적합·유일성·대표 전후(p0120·g2686·p0055·p0084) · human p0120 시트/골든 hg100 동기화
5. avoid_examples: 20,476/20,476 고유 · 0.9+ 90쌍/89레코드(deul 42 · jinhaeng 27 · dangsin 6 · other 15, 최고 0.9885)
   · 첫 어절 2,090종·top-1 ("다음", 311) · 첫 글자 top-1 ("이", 698) · g4003/g4005 회귀 고정분 유지
6. DPO 재빌드: SHA256·크기·3분할 행/바이트 · 23,694페어 유형 분포 · rejected 고유 첫 어절 2,377·top-1 ("오늘", 457)
   · 첫 글자 411·("이", 1022) · 시트 위반 4종 over_max 0/미검출 0 · taboo 옛 fallback 0/0/≤10 · modern_slang fallback ≤10 · 호칭 이중 접두 0
7. corruptor 단위: build_synthetic_pairs 400(유형별 100) · fallback 변형 분산 · 현대 슬랭 문장 뒤 부착
8. 누수 7쌍·0.9630·92.22/80.48/22.31/12.03 · 감사 산출물(v1.5.6) · 아카이브 이동(v1.5.5) · 문서/버전 1.5.6 통일 · 차트 v1.5.6
"""
from __future__ import annotations

import collections
import csv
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
import audit_v1_5_6 as AUD156  # noqa: E402
import eval_style as ES  # noqa: E402
import export_dpo as DPO  # noqa: E402
import migrate_v1_5_6 as MIG  # noqa: E402
import sheet_lib as SL  # noqa: E402
import validate as V  # noqa: E402

DPO_SHA256 = "f5106a20b6ea8ff78da96ec6897b85defe0886661e41e5cd25041bf71eeb858a"
DPO_SIZE = 36824457
PART_LINES = [8075, 7961, 7658]
PART_SIZES = [12581971, 12582236, 11660250]
TRAIN_TYPE_COUNTS = {
    "avoid_example": 16586,
    "wrong_addressing": 1192,
    "taboo_word": 2050,
    "modern_slang": 2050,
    "ending_mismatch": 1816,
}
ALL_TYPE_COUNTS = {
    "avoid_example": 20024,
    "wrong_addressing": 1448,
    "taboo_word": 2476,
    "modern_slang": 2476,
    "ending_mismatch": 2181,
}


def _load_all_records() -> list[dict]:
    return AUD.load_records(DATA)


def _index(records: list[dict]) -> dict[str, dict]:
    return {r["id"]: r for r in records}


class TestDataInvariants156(unittest.TestCase):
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
        human_fixed = [r["id"] for r in self.records if r.get("provenance") == "human" and r["id"] in MIG.LEAK_TEXT_FIX]
        self.assertEqual(human_fixed, ["p0120_taxi_driver"])

    def test_validate_clean(self):
        proc = subprocess.run([sys.executable, str(ROOT / "scripts" / "validate.py")], capture_output=True, text=True, cwd=str(ROOT))
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("OK: 10866 records across 39 file(s)", proc.stdout)

    def test_benchmark_and_workflow_untouched(self):
        bench = (EVAL / "BENCHMARK.md").read_text(encoding="utf-8")
        self.assertIn("TBD", bench)
        wf = (ROOT / ".github" / "workflows" / "validate.yml").read_text(encoding="utf-8")
        self.assertIn("validate.py", wf)
        self.assertNotIn("1.5.6", wf)


class TestMigration156(unittest.TestCase):
    def test_tables(self):
        self.assertEqual(len(MIG.LEAK_TEXT_FIX), 45)
        self.assertEqual(MIG.HUMAN_TEXT_FIX, frozenset({"p0120_taxi_driver"}))
        self.assertEqual(MIG.FAMILY_KEEP_IDS, frozenset({"g4003_dialect_jeolla", "g4005_dialect_gangwon"}))
        self.assertEqual(MIG.FAMILY_KEEP_MOD, 3)
        self.assertEqual(set(MIG.REVIEW_NOTES_V156), {"p0120_taxi_driver"})
        self.assertIn("v1.5.1 역할 반전 수정", MIG.REVIEW_NOTES_V156["p0120_taxi_driver"])
        self.assertIn("v1.5.6 직업 템플릿 누수 수정", MIG.REVIEW_NOTES_V156["p0120_taxi_driver"])

    def test_leak_table_styles(self):
        idx = _index(_load_all_records())
        by_style = collections.Counter(idx[rid]["style"] for rid in MIG.LEAK_TEXT_FIX)
        self.assertEqual(dict(by_style), {"taxi_driver": 34, "market_merchant": 10, "parttime_clerk": 1})

    def test_check_no_pending_changes(self):
        rep = MIG.migrate_data(DATA, apply=False)
        for key in ("leak_fixed", "family_replaced", "start_rebalanced", "records_changed", "data_files_changed"):
            self.assertEqual(rep[key], 0, key)
        self.assertEqual(rep["leak_ids"], 45)
        self.assertEqual(rep["missing_leak_ids"], [])
        self.assertEqual(rep["family_kept"], 90)
        sheet = MIG.update_human_sheet(EVAL, apply=False)
        self.assertEqual(sheet["sheet_rows_changed"], 0)
        self.assertEqual(sheet["files_changed"], 0)
        self.assertFalse(sheet["golden_changed"])

    def test_previous_migrations_still_idempotent(self):
        import migrate_v1_5_0 as M150
        import migrate_v1_5_1 as M151
        import migrate_v1_5_4 as M154
        import migrate_v1_5_5 as M155
        r150 = M150.migrate(DATA, EVAL, apply=False)
        for key in ("text_edited", "records_changed", "data_files_changed", "sheet_rows_changed", "files_changed"):
            self.assertEqual(r150[key], 0, ("v1_5_0", key))
        r151 = M151.migrate(DATA, EVAL, apply=False)
        for key in ("text_fixed", "records_changed", "data_files_changed", "sheet_rows_changed", "files_changed"):
            self.assertEqual(r151[key], 0, ("v1_5_1", key))
        r154 = M154.migrate_data(DATA, apply=False)
        self.assertEqual(r154["avoid_prefix_dropped"], 0)
        r155 = M155.migrate_data(DATA, apply=False)
        for key in ("gen_fixed", "turn_fields_fixed", "family_replaced", "start_rebalanced", "records_changed", "data_files_changed"):
            self.assertEqual(r155[key], 0, ("v1_5_5", key))


class TestJobTemplateLeaks156(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = _load_all_records()
        cls.idx = _index(cls.records)

    def test_current_data_has_zero_job_template_leaks(self):
        res = AUD156.scan_job_template_leaks(self.records)
        self.assertEqual(res["count"], 0, [h["id"] for h in res["items"][:5]])
        self.assertEqual(res["by_style"], {})

    def test_scanner_detects_historical_leaks(self):
        bad = [
            {"id": "b1", "style": "taxi_driver", "situation": "점심 메뉴를 고민하는 상황",
             "text": "점심 고민되시죠? 국밥 먹고 오세요. 목적지 말씀하세요."},
            {"id": "b2", "style": "market_merchant", "situation": "선물은 상품권이 좋다는 의견을 내는 상황",
             "text": "상품권이 좋아요. 받는 분이 원하는 걸 많이 사 가실 수 있어요."},
            {"id": "b3", "style": "parttime_clerk", "situation": "후배가 커피 사 준 감사",
             "text": "와, 커피 감사합니다! 포인트 적립해 드릴게요."},
            {"id": "b4", "style": "taxi_driver", "situation": "점심 메뉴를 고민하며 동료와 이야기하는 상황",
             "text": "점심 고민되시죠? 국밥 한 그릇 드시고 오시면 좋아요. 어디로 가시죠?"},
        ]
        res = AUD156.scan_job_template_leaks(bad)
        self.assertEqual({h["id"] for h in res["items"]}, {"b1", "b2", "b3", "b4"})
        self.assertEqual(res["by_style"], {"taxi_driver": 2, "market_merchant": 1, "parttime_clerk": 1})

    def test_scanner_keeps_legit_controls(self):
        ok = [
            {"id": "c1", "style": "taxi_driver", "situation": "친구가 시내까지 차로 데려다 달라고 해서 거절하는 상황",
             "text": "제가 다른 예약이 있어서 오늘은 모셔다 드리기 어렵습니다."},
            {"id": "c2", "style": "market_merchant", "situation": "배우자에게 오늘 저녁으로 김치찌개를 어떠냐고 제안하는 상황",
             "text": "오늘 저녁은 김치찌개 어때요? 오늘 들어온 김치가 맛있어요."},
            {"id": "c3", "style": "market_merchant", "situation": "주말에 아이들과 어디 놀러 갈지 이야기하는 상황",
             "text": "아이들이랑 주말에 시장 구경 어때요? 오늘 들어온 과일도 많고 볼거리도 많아요."},
        ]
        self.assertEqual(AUD156.scan_job_template_leaks(ok)["count"], 0)
        # 현재 데이터에서 오탐 제외한 대표 레코드
        for rid in ("p0071_taxi_driver", "p0050_market_merchant", "g3621_market_merchant"):
            self.assertIsNone(AUD156.job_template_evidence(self.idx[rid]), rid)


class TestFixedTexts156(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = _load_all_records()
        cls.idx = _index(cls.records)
        cls.text_counter = collections.Counter(r["text"] for r in cls.records if isinstance(r.get("text"), str))

    def test_all_leak_fixes_applied_and_style_valid(self):
        for rid, txt in MIG.LEAK_TEXT_FIX.items():
            rec = self.idx[rid]
            self.assertEqual(rec["text"], txt, rid)
            self.assertTrue(ES.style_matches(rec["style"], txt), (rid, rec["style"], txt))
            self.assertEqual(self.text_counter[txt], 1, rid)
            if rec.get("base_text"):
                self.assertNotEqual(txt, rec["base_text"], rid)

    def test_representative_before_after(self):
        self.assertEqual(
            self.idx["p0120_taxi_driver"]["text"],
            "이번 주말에 온 가족이 외식하는 거 어때요? 집 근처에 자리 괜찮은 식당이 새로 생겼어요.",
        )
        self.assertNotIn("모셔다", self.idx["g2686_taxi_driver"]["text"])
        self.assertIn("바람 쐬러", self.idx["g2686_taxi_driver"]["text"])
        self.assertNotIn("사러 오셨", self.idx["p0055_market_merchant"]["text"])
        self.assertIn("요즘 어떻게 지내세요", self.idx["p0055_market_merchant"]["text"])
        self.assertNotIn("포인트", self.idx["p0084_parttime_clerk"]["text"])
        self.assertIn("기운 났어요", self.idx["p0084_parttime_clerk"]["text"])

    def test_fixed_texts_have_no_ride_or_sales_templates(self):
        ride = ("모셔다 드릴", "모셔 드릴", "태워 드릴", "목적지 말씀", "어디로 가시죠")
        sales = ("사러 오셨", "싱싱한 거", "많이 사 가", "어서 오세요")
        for rid in MIG.LEAK_TEXT_FIX:
            rec = self.idx[rid]
            txt = rec["text"]
            if rec["style"] == "taxi_driver":
                self.assertFalse(any(p in txt for p in ride), (rid, txt))
            if rec["style"] == "market_merchant":
                self.assertFalse(any(p in txt for p in sales), (rid, txt))
            if rec["style"] == "parttime_clerk":
                self.assertNotIn("포인트 적립", txt, rid)

    def test_human_p0120_and_artifacts_synced(self):
        rec = self.idx["p0120_taxi_driver"]
        self.assertEqual(rec["provenance"], "human")
        self.assertTrue(rec.get("reviewed_by_native"))
        with (EVAL / "human_golden_candidates_styles_108.csv").open(encoding="utf-8-sig", newline="") as f:
            rows = {r["record_id"]: r for r in csv.DictReader(f)}
        row = rows["p0120_taxi_driver"]
        self.assertEqual(row["current_text"], rec["text"])
        self.assertIn("v1.5.1 역할 반전 수정", row["review_notes"])
        self.assertIn("v1.5.6 직업 템플릿 누수 수정", row["review_notes"])
        self.assertEqual(row.get("current_provenance"), "human")
        with (EVAL / "human_golden_quick30.csv").open(encoding="utf-8-sig", newline="") as f:
            q30 = {r["record_id"]: r for r in csv.DictReader(f)}
        if "p0120_taxi_driver" in q30:
            self.assertEqual(q30["p0120_taxi_driver"]["current_text"], rec["text"])
        golden = [json.loads(l) for l in (DATA / "human_regression" / "golden_108_v1.5.1.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
        hg = next(g for g in golden if g["id"] == "hg100")
        self.assertEqual(hg["source_record_id"], "p0120_taxi_driver")
        self.assertEqual(hg["text"], rec["text"])
        self.assertIn("v1.5.6", hg.get("note", ""))


class TestAvoidExamples156(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = _load_all_records()
        cls.avoid = AUD.scan_avoid_similarity(cls.records)

    def test_unique_and_counts(self):
        self.assertEqual(self.avoid["avoid_count"], 20476)
        self.assertEqual(self.avoid["avoid_unique"], 20476)

    def test_similarity_families_after(self):
        self.assertEqual(self.avoid["pairs_ge_threshold"], 90)
        self.assertEqual(self.avoid["records_with_pair"], 89)
        self.assertEqual(self.avoid["families"], {"deul": 42, "dangsin": 6, "jinhaeng": 27, "other": 15})
        self.assertEqual(self.avoid["max_similarity"], 0.9885)

    def test_first_token_and_first_char_diversified(self):
        self.assertEqual(self.avoid["first_word_unique"], 2090)
        self.assertLessEqual(self.avoid["first_word_top1_share"], 0.02)
        self.assertEqual(self.avoid["first_word_top5"][0], ("다음", 311))
        self.assertEqual(self.avoid["first_char_top5"][0], ("이", 698))
        self.assertLessEqual(self.avoid["first_char_top1_share"], 0.04)

    def test_v121_regression_samples_kept(self):
        idx = _index(self.records)
        self.assertIn("어서 오세요. 처음 뵙는디 반갑구만요. 맡길 옷들 있으시면 말씀하셔요.", idx["g4003_dialect_jeolla"]["avoid_examples"])
        self.assertIn("반갑시우. 맡기실 옷들 있으시면 말씀하시우.", idx["g4005_dialect_gangwon"]["avoid_examples"])

    def test_wu_munui_duplicate_cleaned(self):
        all_avoids = [a for r in self.records for a in (r.get("avoid_examples") or []) if isinstance(a, str)]
        self.assertFalse(any("문의 문의" in a for a in all_avoids))

    def test_tail_and_skeleton_caps(self):
        tails = collections.Counter()
        per_file = collections.defaultdict(collections.Counter)
        skel = collections.defaultdict(collections.Counter)
        for path in sorted(DATA.rglob("*.jsonl")):
            if path.relative_to(DATA).parts[0] in ("sheets", "human_regression"):
                continue
            for line in path.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                rec = json.loads(line)
                for ex in rec.get("avoid_examples") or []:
                    if len(ex) >= 14:
                        tails[ex[-14:]] += 1
                        per_file[path.name][ex[-14:]] += 1
                    skel[path.name][V.normalize_avoid_skeleton(ex, rec)] += 1
        self.assertLessEqual(tails.most_common(1)[0][1], 60)
        self.assertLessEqual(max(max(c.values()) for c in per_file.values()), 10)


class TestSyntheticPairs156(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sheets = AUD.load_sheets(DATA)  # dict: sheet_id -> sheet
        cls.by_id = cls.sheets

    def test_synthetic_sheet_pairs_400(self):
        pairs = DPO.build_synthetic_pairs(list(self.sheets.values()))
        self.assertEqual(len(pairs), 400)
        self.assertEqual(
            collections.Counter(p["rejection_type"] for p in pairs),
            {"wrong_addressing": 100, "taboo_word": 100, "modern_slang": 100, "ending_mismatch": 100},
        )
        for p in pairs:
            self.assertNotEqual(p["chosen"], p["rejected"])
            self.assertTrue(DPO._matches_violation(p["rejection_type"], SL.analyze_text(self.by_id[p["sheet_id"]], p["rejected"])), p)

    def test_modern_slang_variety_and_placement(self):
        suffix_pairs = 0
        for sheet in self.sheets.values():
            rej = DPO.corrupt_modern_slang(sheet)
            a = SL.analyze_text(sheet, rej)
            self.assertTrue(a["slang_hits"], (sheet["sheet_id"], rej))
            if rej != sheet["sample_line"]:
                suffix_pairs += 1
        self.assertEqual(suffix_pairs, 100)
        # 문장 뒤 부착이 기본(약 4/5) — 첫 어절이 원문과 같은 쌍이 다수
        self.assertGreaterEqual(suffix_pairs, 80)

    def test_taboo_word_no_legacy_fallback(self):
        for sheet in self.sheets.values():
            rej = DPO.corrupt_taboo_word(sheet)
            self.assertTrue(DPO._matches_violation("taboo_word", SL.analyze_text(sheet, rej)), (sheet["sheet_id"], rej))
            self.assertFalse(rej.startswith("요즘 ") and "얘기가 많다." in rej, rej)
            self.assertFalse(rej.startswith("과인이 이리 말하노라."), rej)
            self.assertNotIn("그렇게 하오. ", rej[:20])

    def test_wrong_addressing_no_double_vocative_prefix(self):
        for sheet in self.sheets.values():
            rej = DPO.corrupt_wrong_addressing(sheet)
            a = SL.analyze_text(sheet, rej)
            self.assertFalse(a["addressing_ok"], (sheet["sheet_id"], rej))
            forb = set(sheet["addressing_rules"]["forbidden_terms"])
            toks = rej.split()
            if len(toks) >= 2 and toks[0].rstrip(",") in forb and toks[1].endswith(","):
                self.assertFalse(toks[1].rstrip(",") in forb or toks[1].rstrip(",").endswith("님"), (sheet["sheet_id"], rej))


class TestDPO156(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = DIST / "dpo_train_balanced.jsonl"
        if not cls.src.exists() or not (DIST / "dpo_train_balanced.part1.jsonl").exists():
            raise unittest.SkipTest("dist/dpo_train_balanced*.jsonl not built in this checkout (CI skips dist-dependent tests)")
        cls.pairs = [json.loads(l) for l in cls.src.read_text(encoding="utf-8").splitlines() if l.strip()]
        cls.sheets = AUD.load_sheets(DATA)  # dict: sheet_id -> sheet

    def test_sha_and_size(self):
        data = self.src.read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(), DPO_SHA256)
        self.assertEqual(len(data), DPO_SIZE)

    def test_parts(self):
        lines, sizes = [], []
        for i in (1, 2, 3):
            b = (DIST / f"dpo_train_balanced.part{i}.jsonl").read_bytes()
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
        if (DIST / "dpo_eval_unseen_balanced.jsonl").exists():
            ev = [json.loads(l) for l in (DIST / "dpo_eval_unseen_balanced.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
            self.assertEqual(len(ev), 4911)
            self.assertEqual(
                dict(collections.Counter(p["rejection_type"] for p in ev)),
                {k: ALL_TYPE_COUNTS[k] - TRAIN_TYPE_COUNTS[k] for k in ALL_TYPE_COUNTS},
            )

    def test_first_token_and_char_metrics(self):
        m = AUD.scan_dpo_metrics(self.src)
        self.assertEqual(m["dup_rejected"], 0)
        self.assertEqual(m["first_word_unique"], 2377)
        self.assertEqual(m["first_word_top5"][0], ("오늘", 457))
        self.assertLess(m["first_word_top1_share"], 0.02)
        self.assertEqual(m["first_char_unique"], 411)
        self.assertEqual(m["first_char_top5"][0], ("이", 1022))
        self.assertLess(m["first_char_top1_share"], 0.045)

    def test_sheet_quality_no_over_max_and_violation_detected(self):
        q = AUD.scan_dpo_sheet_quality(self.pairs, self.sheets)
        for rtype, info in q.items():
            self.assertEqual(info["count"], TRAIN_TYPE_COUNTS[rtype], rtype)
            self.assertEqual(info["rejected_over_max"], 0, rtype)
            self.assertEqual(info["chosen_over_max"], 0, rtype)
            self.assertEqual(info["violation_not_detected"], 0, rtype)

    def test_hard_negative_distribution_metrics(self):
        taboo = [p["rejected"] for p in self.pairs if p["rejection_type"] == "taboo_word"]
        self.assertEqual(len(taboo), 2050)
        self.assertEqual(sum(1 for r in taboo if r.startswith("요즘 ") and "얘기가 많다. " in r), 0)
        self.assertEqual(sum(1 for r in taboo if r.startswith("과인이 이리 말하노라. ")), 0)
        self.assertLessEqual(sum(1 for r in taboo if r.rstrip().endswith(("그렇게 하오.", "그렇게 하거라."))), 10)
        slang = [p for p in self.pairs if p["rejection_type"] == "modern_slang"]
        self.assertEqual(len(slang), 2050)
        noun_fallback = 0
        for p in slang:
            s = self.sheets[p["sheet_id"]]
            r = p["rejected"].strip()
            w = next((w for w in s["taboo_words"] if w in SL.MODERN_SLANG_LEXICON and w in r), "")
            suf = [t.strip() for t in DPO._SLANG_SUFFIX_TEMPLATES.get(w, ())]
            pre = [t.strip() for t in DPO._SLANG_PREFIX_TEMPLATES.get(w, ())]
            if not (any(r.endswith(t) for t in suf) or any(r.startswith(t) for t in pre)):
                noun_fallback += 1
        self.assertLessEqual(noun_fallback, 10)
        wa = [p for p in self.pairs if p["rejection_type"] == "wrong_addressing"]
        self.assertEqual(len(wa), 1192)
        double = 0
        for p in wa:
            forb = set(self.sheets[p["sheet_id"]]["addressing_rules"]["forbidden_terms"])
            toks = p["rejected"].split()
            if len(toks) >= 2 and toks[0].rstrip(",") in forb and toks[1].endswith(","):
                if toks[1].rstrip(",") in forb or toks[1].rstrip(",").endswith("님"):
                    double += 1
        self.assertEqual(double, 0)


class TestLeakageAndDocs156(unittest.TestCase):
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
        self.assertIn("# ko-maltu-db v1.5.6 Train vs Eval Unseen 누수 감사 리포트", md)
        self.assertIn("| `sft` | 8,882 | 1,858 | 0 | 92.22% | 80.48% | 22.31% | 12.03% | 0.9630 | 7 |", md)

    def test_audit_artifacts_156(self):
        audit = (EVAL / "QUALITY_AUDIT_v1.5.6.md").read_text(encoding="utf-8")
        for needle in ("45건", "0건", "taxi_driver", "market_merchant", "parttime_clerk", "155", "153", "158", "280쌍 → 90쌍",
                       "2,377", "2,090", "TOP 3", DPO_SHA256, "92.22 / 80.48 / 22.31 / 12.03%"):
            self.assertIn(needle, audit, needle)
        summary = json.loads((EVAL / "audit_v1_5_6_summary.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["records"], 10866)
        self.assertEqual(summary["job_template_leaks"]["count"], 0)
        self.assertEqual(summary["generative_responder_role"]["count"], 0)
        self.assertEqual(summary["avoid"]["pairs_ge_threshold"], 90)
        self.assertEqual(summary["avoid"]["first_word_unique"], 2090)
        for rtype in ("wrong_addressing", "taboo_word", "modern_slang", "ending_mismatch"):
            q = summary["dpo_sheet_quality"][rtype]
            self.assertEqual(q["rejected_over_max"], 0, rtype)
            self.assertEqual(q["chosen_over_max"], 0, rtype)
            self.assertEqual(q["violation_not_detected"], 0, rtype)
        rd = json.loads((EVAL / "release_diff_v1.5.6.json").read_text(encoding="utf-8"))
        files = rd["files"]
        self.assertEqual(len(files["changed"]), 34)
        self.assertEqual(len(files["unchanged"]), 7)
        self.assertEqual(files["prev_count"], 41)
        md = (EVAL / "release_diff_v1.5.6.md").read_text(encoding="utf-8")
        self.assertIn("이전 41개 → 현재 41개 · 추가 **0** · 삭제 **0** · 변경 **34** · 동일 **7**", md)
        self.assertIn("v1.5.5 → v1.5.6", md)

    def test_archive_moved_v155(self):
        arc = EVAL / "archive"
        for name in ("QUALITY_AUDIT_v1.5.5.md", "release_diff_v1.5.5.md", "release_diff_v1.5.5.json"):
            self.assertTrue((arc / name).exists(), name)
            self.assertFalse((EVAL / name).exists(), name)
        self.assertFalse((EVAL / "audit_v1_5_5_summary.json").exists())
        readme = (arc / "README.md").read_text(encoding="utf-8")
        for needle in ("QUALITY_AUDIT_v1.5.5.md", "release_diff_v1.5.5.md", "QUALITY_AUDIT_v1.5.6.md"):
            self.assertIn(needle, readme, needle)

    def test_version_docs_156(self):
        self.assertIn('version = "1.5.6"', (ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        self.assertIn('__version__ = "1.5.6"', (ROOT / "ko_maltu" / "__init__.py").read_text(encoding="utf-8"))
        cit = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
        self.assertIn("version: 1.5.6", cit)
        self.assertIn("v1.5.6 is a Cycle 5", cit)
        ch = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        headings = [ln for ln in ch.splitlines() if ln.startswith("## ")]
        self.assertTrue(headings[0].startswith("## v1.5.6"), headings[0])
        self.assertEqual(ch.count("## v1.5.6 "), 1)
        self.assertEqual(ch.count("## v1.5.5 "), 1)
        self.assertIn("최신 데이터 버전: **v1.5.6**", ch)
        card = (ROOT / "dataset_card" / "README.md").read_text(encoding="utf-8")
        self.assertEqual(card.count("## v1.5.6 "), 1)
        for needle in ("(v1.5.6,", "버전 `v1.5.6`", "version = {v1.5.6}", "human: 108 / synthetic_edited: 10,758", DPO_SHA256[:12]):
            self.assertIn(needle, card, needle)
        for fn in ("README.md", "README.en.md"):
            txt = (ROOT / fn).read_text(encoding="utf-8")
            self.assertIn("1.5.6", txt, fn)
            self.assertIn(DPO_SHA256, txt, fn)
        ref = (ROOT / "docs" / "DATA_REFERENCE.md").read_text(encoding="utf-8")
        for needle in ("(v1.5.6)", "human: 108 / synthetic_edited: 10,758", "QUALITY_AUDIT_v1.5.5.md", "migrate_v1_5_6.py"):
            self.assertIn(needle, ref, needle)
        tools = (ROOT / "docs" / "TOOLS.md").read_text(encoding="utf-8")
        for needle in ("(v1.5.6)", "migrate_v1_5_6.py", "audit_v1_5_6.py", DPO_SHA256[:12], "92.22%", "80.48%", "22.31%", "12.03%"):
            self.assertIn(needle, tools, needle)
        ex = (ROOT / "examples" / "README.md").read_text(encoding="utf-8")
        self.assertIn("data_version: v1.5.6", ex)
        nb = (ROOT / "examples" / "quickstart_colab.ipynb").read_text(encoding="utf-8")
        self.assertIn(DPO_SHA256, nb)
        self.assertIn("v1.5.6", nb)
        sample = json.loads((ROOT / "examples" / "game_prompts_sample.json").read_text(encoding="utf-8"))
        self.assertEqual(sample.get("data_version"), "v1.5.6")
        self.assertEqual(sample.get("prompt_count"), 12)
        self.assertIn('DATA_VERSION = "v1.5.6"', (ROOT / "scripts" / "export_game_prompts.py").read_text(encoding="utf-8"))

    def test_charts_156(self):
        import generate_charts as GC
        traj = (ROOT / "docs" / "assets" / "quality_trajectory.svg").read_text(encoding="utf-8")
        self.assertIn("v1.3.2 → v1.5.6", traj)
        self.assertIn(f"{GC.TESTS_V156:,}", traj)
        for name in ("style_distribution.svg", "provenance_coverage.svg", "quality_trajectory.svg"):
            self.assertIn("v1.5.6", (ROOT / "docs" / "assets" / name).read_text(encoding="utf-8"), name)
        proc = subprocess.run([sys.executable, str(ROOT / "scripts" / "generate_charts.py"), "--check"], capture_output=True, text=True, cwd=str(ROOT))
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
