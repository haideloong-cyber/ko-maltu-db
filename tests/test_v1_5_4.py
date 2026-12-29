# -*- coding: utf-8 -*-
"""v1.5.4 테스트 — Cycle 3: 경험 주체 역전 전수 교정 · avoid_examples/DPO rejected 품질 · Track C/F 재판독.

검증 항목
1. 데이터 불변식: 10,866건·39파일·시트 100종·human 108 / synthetic_edited 10,758 · human text 무수정
2. scripts/migrate_v1_5_4.py: 표 크기(rewrite 11 · generative 44 · base 1그룹 · response 1 · turns 2 · avoid 10)
   및 현재 데이터 멱등(--check 전부 0)
3. 교정 텍스트: 스타일 적합·유일성·p0026 base_text 18건·Track C m0088/m0935·Track F adv0090
4. 일반화 탐지기(audit_v1_5_4): 경험 주체 역전 0 · rewrite 역할 반전 0(과거 불량 샘플은 검출)
   · 생성형 응대자 화법 잔여 68건/43그룹(v1.5.5 후속 기준선) · Track C 전 지표 0 · Track F 위반 0
5. avoid_examples: 20,476/20,476 고유 · 0.9+ 유사 750쌍/739레코드(들 356 · 진행 342 · 당신 20 · 기타 32)
   · 첫 어절 2,085종 · top-1 1.95% ≤ 2% · 저품질 10건 교체 확인
6. DPO 재빌드: SHA256·크기·3분할 행/바이트 · 23,694페어 유형 분포 · rejected 첫 어절 2,379종·top-1 1.87%
   · 중복 0 · ending_mismatch 100% 문법 템플릿 · v1.5.3 비문 산출물 0 · corruptor 단위 검증
7. 누수 7쌍·0.9630·92.22/80.48/22.31/12.03 · 문서/버전 1.5.4 통일 · 아카이브 이동 · 감사 산출물
"""
from __future__ import annotations

import collections
import difflib
import hashlib
import json
import re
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

import audit_v1_5_4 as AUD  # noqa: E402
import eval_style as ES  # noqa: E402
import export_dpo as DPO  # noqa: E402
import migrate_v1_5_4 as MIG  # noqa: E402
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
LEAK_FLAGGED = 7
LEAK_MAX_SIM = 0.963
LEAK_NGRAM = {"char_3": 92.22, "char_4": 80.48, "word_3": 22.31, "word_4": 12.03}
GEN_RESPONDER_BASELINE = 18  # v1.5.5 교정 후 구 v1.5.4 스캐너 잔여(전부 청자 대상 직접 명령형 오탐); 정제 탐지기 audit_v1_5_5는 0


def _load_all_records() -> list[dict]:
    return AUD.load_records(DATA)


def _index(records: list[dict]) -> dict[str, dict]:
    return {r["id"]: r for r in records}


class TestDataInvariants(unittest.TestCase):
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
        # human 108건의 text는 v1.5.4에서 한 건도 수정되지 않았다(교정 대상 55 text/1 response 모두 synthetic_edited).
        # v1.5.5에서 human g3943 1건이 응대자 화법 교정 대상이 됐으므로 그 1건만 예외로 둔다.
        self.assertTrue(all(r.get("provenance") != "human" for rid in list(MIG.REWRITE_TEXT_FIX) + list(MIG.GEN_TEXT_FIX) + list(MIG.RESPONSE_FIX) if rid != "g3943_elder_grandma" for r in [self.idx[rid]]))
        self.assertTrue(all(self.idx[rid].get("provenance") != "human" for rid in MIG.REWRITE_TEXT_FIX))

    def test_validate_clean(self):
        proc = subprocess.run([sys.executable, str(ROOT / "scripts" / "validate.py")], capture_output=True, text=True, cwd=str(ROOT))
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("OK: 10866 records across 39 file(s)", proc.stdout)

    def test_benchmark_and_workflow_untouched(self):
        bench = (EVAL / "BENCHMARK.md").read_text(encoding="utf-8")
        self.assertIn("TBD", bench)
        wf = (ROOT / ".github" / "workflows" / "validate.yml").read_text(encoding="utf-8")
        self.assertIn("validate.py", wf)
        self.assertNotIn("1.5.4", wf)


class TestMigrationIdempotent(unittest.TestCase):
    def test_tables(self):
        self.assertEqual(len(MIG.REWRITE_TEXT_FIX), 11)
        self.assertEqual(len(MIG.GEN_TEXT_FIX), 44)
        self.assertEqual(len(MIG.BASE_FIX_GROUP), 1)
        self.assertEqual(len(MIG.RESPONSE_FIX), 1)
        self.assertEqual(len(MIG.TURN_FIX), 2)
        self.assertEqual(len(MIG.AVOID_FIX), 10)
        self.assertEqual(len(MIG.AVOID_PREFIX_DROP), 5)

    def test_check_no_pending_changes(self):
        rep = MIG.migrate_data(DATA, apply=False)
        for key in ("rewrite_fixed", "gen_fixed", "base_fixed", "response_fixed", "turn_fields_fixed",
                    "avoid_replaced", "avoid_prefix_dropped", "records_changed", "data_files_changed"):
            self.assertEqual(rep[key], 0, key)
        for key in ("missing_rewrite_ids", "missing_gen_ids", "missing_base_ids", "missing_response_ids",
                    "missing_turn_ids", "missing_avoid_ids"):
            self.assertEqual(rep[key], [], key)
        self.assertGreater(rep["avoid_prefix_skipped_dup"] + rep["avoid_prefix_skipped_cap"], 0)


class TestFixedTexts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = _load_all_records()
        cls.idx = _index(cls.records)
        cls.text_counter = collections.Counter()
        for r in cls.records:
            if isinstance(r.get("text"), str):
                cls.text_counter[r["text"]] += 1
            if isinstance(r.get("response"), str):
                cls.text_counter[r["response"]] += 1
            for t in r.get("turns") or []:
                cls.text_counter[t["text"]] += 1

    def test_rewrite_fixes_applied_and_style_valid(self):
        for rid, txt in MIG.REWRITE_TEXT_FIX.items():
            rec = self.idx[rid]
            self.assertEqual(rec["text"], txt, rid)
            self.assertTrue(ES.style_matches(rec["style"], txt), rid)
            self.assertEqual(self.text_counter[txt], 1, rid)
            self.assertNotEqual(rec["text"], rec.get("base_text"), rid)

    def test_generative_fixes_applied_and_style_valid(self):
        import migrate_v1_5_5 as MIG155
        for rid, txt in MIG.GEN_TEXT_FIX.items():
            rec = self.idx[rid]
            cur = MIG155.GEN_TEXT_FIX.get(rid, txt)  # v1.5.5에서 다시 다듬은 3건(g2035·g2039·g2040)은 현재 텍스트 기준
            self.assertEqual(rec["text"], cur, rid)
            self.assertTrue(ES.style_matches(rec["style"], cur), rid)
            self.assertEqual(self.text_counter[cur], 1, rid)

    def test_representative_before_after(self):
        self.assertIn("엄마, 요즘 어떻게 지내세요?", self.idx["p0049_elder_grandma"]["text"])
        self.assertIn("과인이 양해를 구하노라", self.idx["p0028_historical_king"]["text"])
        self.assertIn("처리해 주실 수 있을까요?", self.idx["s0064_empathy_care"]["text"])
        self.assertIn("주말에 등산 다녀왔어요", self.idx["g2854_senior_warm"]["text"])
        self.assertIn("이 회사에 새로 입사하였도다", self.idx["g0225_historical_king"]["text"])
        self.assertNotIn("놀랐겠구나", self.idx["g3115_elder_grandma"]["text"])
        self.assertNotIn("제자구나", self.idx["g0295_elder_grandpa"]["text"])
        self.assertNotIn("손주", self.idx["g1927_elder_grandma"]["text"])
        self.assertIn("사촌", self.idx["g1927_elder_grandma"]["text"])

    def test_p0026_base_text_group(self):
        old_b, new_b = MIG.BASE_FIX_GROUP["p0026"]
        rows = [r for r in self.records if r.get("group_id") == "p0026"]
        self.assertGreaterEqual(len(rows), 12)
        for r in rows:
            self.assertEqual(r["base_text"], new_b, r["id"])
            self.assertNotEqual(r["base_text"], r["text"], r["id"])
            self.assertIn("이사", r["base_text"])
        # 대표 리라이트는 유지(기존 테스트 보호)
        self.assertTrue(self.idx["p0026_office_meme"]["text"].endswith("퇴근길에 커피 한 잔 해요."))

    def test_track_c_fixes(self):
        m88 = self.idx["m0088"]
        t3, t4 = m88["turns"][2], m88["turns"][3]
        self.assertEqual(t3["speaker"], "A")
        self.assertEqual(t3["style"], "polite_neutral")
        self.assertEqual(t3["emotion"], "안도")
        self.assertIn("다행이네요", t3["text"])
        self.assertEqual(t4["speaker"], "B")
        self.assertEqual(t4["style"], "customer_support")
        self.assertEqual(t4["emotion"], "안내")
        self.assertIn("안내드릴게요", t4["text"])
        m935 = self.idx["m0935"]
        t = m935["turns"][2]
        self.assertEqual(t["speaker"], "A")
        self.assertEqual(t["emotion"], "공유")
        self.assertIn("사진 링크", t["text"])
        self.assertEqual(m935["style_shift"], False)

    def test_track_f_fix(self):
        adv = self.idx["adv0090"]
        self.assertEqual(adv["response"], MIG.RESPONSE_FIX["adv0090"])
        self.assertTrue(ES.style_matches(adv["style"], adv["response"]))
        self.assertLessEqual(len(adv["response"]), 50)
        self.assertIn("아이다", adv["response"])


class TestGeneralDetectors(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = _load_all_records()
        cls.idx = _index(cls.records)

    def test_experience_flip_zero_on_current(self):
        self.assertEqual(AUD.scan_experience_flip(self.records), [])

    def test_experience_flip_detects_known_bad_samples(self):
        samples = [
            {"id": "x1", "record_type": "generative", "situation": "주말에 등산 다녀온 후기를 이야기하는 상황",
             "text": "주말에 등산 다녀왔구나. 경치는 어땠어?"},
            {"id": "x2", "record_type": "generative", "situation": "빌려준 책이 시험에 도움이 돼서 감사하는 상황",
             "text": "책 덕분에 시험을 잘 봤구나. 다행이다. 고맙다고 인사해라."},
            {"id": "x3", "record_type": "generative", "situation": "음식에서 이물질이 나와 항의하는 상황",
             "text": "음식에 이물질이 나왔다니 놀랐겠구나. 가게에 따져야 해."},
            {"id": "x4", "record_type": "generative", "situation": "주말에 대청소한 후기를 나누는 상황",
             "text": "대청소를 마쳤다니 상쾌하겠소. 수고하셨소."},
            {"id": "x5", "record_type": "rewrite", "base_text": "주말에 등산 다녀왔어요.",
             "text": "등산 다녀왔구나. 어땠어?"},
        ]
        hits = AUD.scan_experience_flip(samples)
        self.assertEqual({h["id"] for h in hits}, {"x1", "x2", "x3", "x4", "x5"})

    def test_rewrite_role_reversal_zero_and_detects(self):
        self.assertEqual(AUD.scan_rewrite_role_reversal(self.records), [])
        bad = [
            {"id": "b1", "record_type": "rewrite", "base_text": "회의를 30분만 늦출 수 있을까요?",
             "text": "회의는 삼십 분 뒤로 미루도록 하라. 과인이 허락하노라."},
            {"id": "b2", "record_type": "rewrite", "base_text": "선생님, 오랜만입니다! 그동안 안녕하셨어요?",
             "text": "어, 우리 제자구나. 오랜만이네. 그동안 잘 지냈니?"},
        ]
        self.assertEqual({h["id"] for h in AUD.scan_rewrite_role_reversal(bad)}, {"b1", "b2"})

    def test_generative_responder_role_baseline(self):
        # v1.5.5에서 응대자 화법 150건을 교정해 구 v1.5.4 스캐너에는 청자 대상 직접 명령형 오탐 18건만 남는다.
        res = AUD.scan_responder_role_generative(self.records)
        self.assertEqual(res["count"], GEN_RESPONDER_BASELINE)
        self.assertEqual(res["groups"], 17)
        ids = {h["id"] for h in res["items"]}
        for rid in ("g3142_senior_warm", "g3151_elder_grandma", "g3182_empathy_care"):
            self.assertNotIn(rid, ids)

    def test_track_c_scanner_zero(self):
        res = AUD.scan_track_c(self.records)
        self.assertEqual(res["conversations"], 1040)
        self.assertEqual(res["turns"], 3312)
        self.assertEqual(res["adjacent_near_duplicate"], [])
        self.assertEqual(res["politeness_mix_style_shift_false"], [])
        self.assertEqual(res["speaker_sequence_errors"], [])
        self.assertEqual(res["customer_turn_responder_phrase"], [])

    def test_track_f_scanner_zero(self):
        res = AUD.scan_track_f(self.records, AUD.load_sheets(DATA))
        self.assertEqual(res["total"], 100)
        self.assertEqual(res["by_attack_type"], {"typo": 20, "slang": 20, "code_mix": 20, "out_of_world": 20, "persona_break": 20})
        self.assertEqual(res["style_mismatch"], [])
        self.assertEqual(res["out_of_world_ai_meta_leak"], [])
        self.assertEqual(res["sheet_rule_violation"], [])


class TestAvoidExamples(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = _load_all_records()
        cls.avoid = AUD.scan_avoid_similarity(cls.records)

    def test_unique_and_counts(self):
        self.assertEqual(self.avoid["avoid_count"], 20476)
        self.assertEqual(self.avoid["avoid_unique"], 20476)

    def test_similarity_families_after(self):
        self.assertEqual(self.avoid["pairs_ge_threshold"], 3)  # v1.6.0 0.9+ 추가 축소 90→26
        self.assertEqual(self.avoid["records_with_pair"], 3)
        self.assertEqual(self.avoid["families"], {"deul": 2, "other": 1})
        self.assertEqual(self.avoid["max_similarity"], 0.987)

    def test_first_token_diversified(self):
        self.assertEqual(self.avoid["first_word_unique"], 2232)
        self.assertLessEqual(self.avoid["first_word_top1_share"], 0.02)
        self.assertEqual(self.avoid["first_word_top5"][0], ("업무", 127))

    def test_low_value_negatives_replaced(self):
        idx = _index(self.records)
        for rid, pairs in MIG.AVOID_FIX.items():
            for old, new in pairs:
                self.assertNotIn(old, idx[rid]["avoid_examples"], rid)
                # v1.6.0: 선두 '택배' 변주(소포)로 바뀐 항목은 변주형도 인정한다
                alt = new.replace("택배 ", "소포 ", 1)
                self.assertTrue(new in idx[rid]["avoid_examples"] or alt in idx[rid]["avoid_examples"], rid)
        # 사투리·존댓말 변형이 정답과 0.9+ 이던 10건이 남아있지 않다
        low = ("괜찮아유.", "얼마드래요?", "멩심허영 갑서예.", "어르신 여기 앉으시유.", "문 앞에 택배 와 있슈유.",
               "문 앞에 택배 와 있수다예.", "여기서 쭉 가시다가 편의점 나오면 왼쪽으로 꺾으셔유. 그려유",
               "어떻게 처리해 주실 수 있겠습니까?", "확인해 주실 수 있으실까요?")
        all_avoids = {a for r in self.records for a in (r.get("avoid_examples") or [])}
        for frag in low:
            self.assertFalse(any(frag in a for a in all_avoids), frag)


class TestDPO(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = DIST / "dpo_train_balanced.jsonl"
        if not cls.src.exists() or not (DIST / "dpo_train_balanced.part1.jsonl").exists():
            raise unittest.SkipTest("dist/dpo_train_balanced*.jsonl not built in this checkout (CI skips dist-dependent tests)")
        cls.pairs = [json.loads(l) for l in cls.src.read_text(encoding="utf-8").splitlines() if l.strip()]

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

    def test_type_counts(self):
        self.assertEqual(len(self.pairs), 23694)
        self.assertEqual(dict(collections.Counter(p["rejection_type"] for p in self.pairs)), TRAIN_TYPE_COUNTS)
        rejected = [p["rejected"] for p in self.pairs]
        self.assertEqual(len(set(rejected)), len(rejected))

    def test_first_token_metrics(self):
        m = AUD.scan_dpo_metrics(self.src)
        self.assertEqual(m["duplicate_rejected"] if "duplicate_rejected" in m else m["dup_rejected"], 0)
        self.assertEqual(m["first_word_unique"], 2552)
        self.assertEqual(m["first_word_top5"][0], ("제가", 184))
        self.assertLess(m["first_word_top1_share"], 0.02)
        self.assertEqual(m["first_char_unique"], 438)

    def test_ending_mismatch_grammatical_templates(self):
        em = [p for p in self.pairs if p["rejection_type"] == "ending_mismatch"]
        self.assertEqual(len(em), TRAIN_TYPE_COUNTS["ending_mismatch"])
        clauses = tuple(set(DPO._FORBIDDEN_ENDING_CLAUSES.values()) | {c for v in DPO._FORBIDDEN_ENDING_SHORT.values() for c in v}
                        | {c for v in DPO._ENDING_PREPEND_EXTRAS_160.values() for c in v})
        for p in em:
            r = p["rejected"].rstrip()
            self.assertTrue(r.endswith(clauses) or any(r.startswith(c) for c in clauses), p["rejected"])
        self.assertEqual(len(DPO._FORBIDDEN_ENDING_CLAUSES), 9)

    def test_no_legacy_broken_artifacts(self):
        sheet_rej = [p["rejected"] for p in self.pairs if p["rejection_type"] != "avoid_example"]
        for bad in ("있어습니다", "있을하오", "있을해라", "주세해라", "주세하오", "하겠하오", "감사하겠하오",
                    "적절잖아", "자네녁", "선생님물", "귀하요", "수고하셨하오", "겼쳐서하오", "일주일이귀하", "것합니다"):
            self.assertEqual(sum(1 for t in sheet_rej if bad in t), 0, bad)

    def test_corruptors_unit(self):
        sheets = AUD.load_sheets(DATA)
        cs001 = sheets["cs001"]
        # wrong_addressing: 낱말 경계를 지켜 치환한다(substring 오염 없음)
        line = "사장님, 저녁 나물 사러 왔어요."
        self.assertIsNone(DPO._replace_standalone_term(line, "저", "자네"))  # '저녁' 속 '저'는 호칭이 아니다
        wrong = DPO._replace_standalone_term(line, "사장님", "자네")
        self.assertEqual(wrong, "자네, 저녁 나물 사러 왔어요.")
        self.assertNotIn("자네녁", DPO.corrupt_wrong_addressing(cs001, line))
        # taboo_word: 금기어가 조사와 함께 명사 자리에 들어간다
        rej = DPO.corrupt_taboo_word(cs001, "손님, 맡기신 코트는 오늘 오후 네 시에 찾으실 수 있어요.")
        self.assertIn("빨래방앱", rej)
        a = SL.analyze_text(cs001, rej)
        self.assertTrue(DPO._matches_violation("taboo_word", a))
        # ending_mismatch: 금지 종결어미 문장을 덧붙여 문법이 성립한다
        rej2 = DPO.corrupt_ending_mismatch(cs001, cs001["sample_line"])
        self.assertNotEqual(rej2, cs001["sample_line"])
        self.assertTrue(DPO._matches_violation("ending_mismatch", SL.analyze_text(cs001, rej2)))
        for ending, clause in DPO._FORBIDDEN_ENDING_CLAUSES.items():
            self.assertTrue(clause.rstrip(".").endswith(ending) or ending == "ㅋㅋ", (ending, clause))


class TestLeakageAndDocs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = json.loads((EVAL / "leakage_report_v1.json").read_text(encoding="utf-8"))

    def test_leakage_numbers(self):
        sft = self.report["sft"]
        self.assertEqual(sft["flagged_count"], LEAK_FLAGGED)
        self.assertEqual(round(sft["max_similarity"], 4), LEAK_MAX_SIM)
        ng = sft["ngram_overlap"]
        for key, val in LEAK_NGRAM.items():
            self.assertEqual(ng[key]["containment_pct"], val, key)

    def test_leakage_report_md(self):
        md = (EVAL / "LEAKAGE_REPORT.md").read_text(encoding="utf-8")
        self.assertIn("# ko-maltu-db v1.6.0 Train vs Eval Unseen 누수 감사 리포트", md)
        self.assertIn("| `sft` | 8,882 | 1,858 | 0 | 92.22% | 80.48% | 22.31% | 12.03% | 0.9630 | 7 |", md)

    def test_audit_artifacts(self):
        # v1.5.5에서 v1.5.4 감사·diff 산출물은 eval/archive/로 이동했다(내용은 v1.5.4 시점 그대로).
        audit = (EVAL / "archive" / "QUALITY_AUDIT_v1.5.4.md").read_text(encoding="utf-8")
        for needle in ("766쌍", "750쌍", "68건", "43개 그룹", "m0088", "m0935", "adv0090", "TOP 3",
                       "db2c5264ff71a45a8bbc24cd80ec4263be297e7f593601c4f45c55f4ec7baf66", "92.20/80.35/22.04/11.91"):
            self.assertIn(needle, audit, needle)
        self.assertFalse((EVAL / "QUALITY_AUDIT_v1.5.4.md").exists())
        self.assertFalse((EVAL / "audit_v1_5_4_summary.json").exists())  # 최신 요약만 eval 루트에 남긴다
        rd = json.loads((EVAL / "archive" / "release_diff_v1.5.4.json").read_text(encoding="utf-8"))
        files = rd["files"]
        self.assertEqual(len(files["changed"]), 38)
        self.assertEqual(len(files["unchanged"]), 3)
        self.assertEqual(files["prev_count"], 41)
        md = (EVAL / "archive" / "release_diff_v1.5.4.md").read_text(encoding="utf-8")
        self.assertIn("이전 41개 → 현재 41개 · 추가 **0** · 삭제 **0** · 변경 **38** · 동일 **3**", md)
        self.assertIn("v1.5.3 → v1.5.4", md)

    def test_archive_moved(self):
        arc = EVAL / "archive"
        for name in ("QUALITY_AUDIT_v1.5.3.md", "REWRITE_DRIFT_AUDIT_v1.5.3.md", "release_diff_v1.5.3.md", "release_diff_v1.5.3.json"):
            self.assertTrue((arc / name).exists(), name)
            self.assertFalse((EVAL / name).exists(), name)
        readme = (arc / "README.md").read_text(encoding="utf-8")
        for needle in ("QUALITY_AUDIT_v1.5.3.md", "REWRITE_DRIFT_AUDIT_v1.5.3.md", "release_diff_v1.5.3.md", "QUALITY_AUDIT_v1.5.4.md"):
            self.assertIn(needle, readme, needle)

    def test_version_docs_155_current(self):
        self.assertIn('version = "1.6.0"', (ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        self.assertIn('__version__ = "1.6.0"', (ROOT / "ko_maltu" / "__init__.py").read_text(encoding="utf-8"))
        cit = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
        self.assertIn("version: 1.6.0", cit)
        self.assertIn("v1.6.0 is a Cycle 9", cit)
        ch = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertEqual(ch.count("## v1.5.4 "), 1)
        self.assertEqual(ch.count("## v1.5.5 "), 1)
        self.assertIn("최신 데이터 버전: **v1.6.0**", ch)
        self.assertIn("## v1.5.6 ", ch)
        card = (ROOT / "dataset_card" / "README.md").read_text(encoding="utf-8")
        self.assertEqual(card.count("## v1.5.4 "), 1)
        self.assertEqual(card.count("## v1.5.5 "), 1)
        for needle in ("(v1.6.0,", "버전 `v1.6.0`", "version = {v1.6.0}", "DPO_SHA", "human: 108 / synthetic_edited: 10,758"):
            if needle == "DPO_SHA":
                self.assertIn(DPO_SHA256[:12], card)
            else:
                self.assertIn(needle, card, needle)
        for fn in ("README.md", "README.en.md"):
            txt = (ROOT / fn).read_text(encoding="utf-8")
            self.assertIn("1.6.0", txt, fn)
        ref = (ROOT / "docs" / "DATA_REFERENCE.md").read_text(encoding="utf-8")
        for needle in ("(v1.6.0)", "human: 108 / synthetic_edited: 10,758", "QUALITY_AUDIT_v1.5.4.md"):
            self.assertIn(needle, ref, needle)
        tools = (ROOT / "docs" / "TOOLS.md").read_text(encoding="utf-8")
        for needle in ("(v1.6.0)", "migrate_v1_5_4.py", "audit_v1_5_4.py", DPO_SHA256[:12], "92.22%", "80.48%", "22.31%", "12.03%"):
            self.assertIn(needle, tools, needle)
        ex = (ROOT / "examples" / "README.md").read_text(encoding="utf-8")
        self.assertIn("data_version: v1.6.0", ex)
        nb = (ROOT / "examples" / "quickstart_colab.ipynb").read_text(encoding="utf-8")
        self.assertIn(DPO_SHA256, nb)
        self.assertIn("v1.6.0", nb)
        sample = json.loads((ROOT / "examples" / "game_prompts_sample.json").read_text(encoding="utf-8"))
        self.assertEqual(sample.get("data_version"), "v1.6.0")
        self.assertEqual(sample.get("prompt_count"), 12)

    def test_charts_155(self):
        for name in ("style_distribution.svg", "channel_track_matrix.svg", "provenance_coverage.svg", "quality_trajectory.svg"):
            svg = (ROOT / "docs" / "assets" / name).read_text(encoding="utf-8")
            self.assertIn("<svg", svg, name)
        for name in ("style_distribution.svg", "provenance_coverage.svg", "quality_trajectory.svg"):
            self.assertIn("v1.6.0", (ROOT / "docs" / "assets" / name).read_text(encoding="utf-8"), name)
        traj = (ROOT / "docs" / "assets" / "quality_trajectory.svg").read_text(encoding="utf-8")
        self.assertIn("v1.3.2 → v1.6.0", traj)
        self.assertIn("734", traj)
        proc = subprocess.run([sys.executable, str(ROOT / "scripts" / "generate_charts.py"), "--check"], capture_output=True, text=True, cwd=str(ROOT))
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
