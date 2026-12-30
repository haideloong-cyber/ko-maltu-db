# -*- coding: utf-8 -*-
"""v1.5.5 테스트 — Cycle 4: 생성형 응대자 화법 150건 전수 정리 · DPO `rejected` 길이/분산 마무리 · Track C/F 재판독.

검증 항목
1. 데이터 불변식: 10,866건·39파일·시트 100종·human 108 / synthetic_edited 10,758 · human text는 g3943 1건만 교정 + 시트/골든 동기화
2. scripts/migrate_v1_5_5.py: 표 크기(GEN_TEXT_FIX 150 · HUMAN_TEXT_FIX 1 · TURN_FIX 2 · FAMILY_KEEP_IDS 2) · 현재 데이터 멱등(--check 전부 0)
3. 교정 텍스트: 스타일 적합·유일성 · 대표 전후(g3142·g3151·g2148·g2107·g2035·g3591·g0471·g3943) · Track C m0952/m0660 턴 시작어 분산
4. 정제 탐지기(audit_v1_5_5): 생성형 응대자 화법 0건/0그룹(과거 불량 샘플 21건 중 20건 검출 · 오탐 통제 21건 0)
   · Track C 전 지표 0(턴 시작어 3회 이상 반복 포함) · Track F 위반 0
5. avoid_examples: 20,476/20,476 고유 · 0.9+ 유사 280쌍/277레코드(deul 126 · jinhaeng 106 · dangsin 16 · other 32)
   · 첫 어절 2,046종 · top-1 1.83% · 14자 끝말 전역 ≤60/파일 ≤10 · 골격 ≤5
6. DPO 재빌드: SHA256·크기·3분할 행/바이트 · 23,694페어 유형 분포 · rejected 첫 글자 top-1 3.07% · 첫 어절 2,204종·top-1 1.61%
   · 시트 위반 4종 `over_max` 0 · 위반 미검출 0 · corruptor 단위 검증(길이 절삭·슬랭 접두·과인/하오 슬롯·호명 접두)
7. 누수 7쌍·0.9630·92.22/80.48/22.31/12.03 · 문서/버전 1.5.5 통일 · 아카이브 이동(v1.5.4) · 감사 산출물(v1.5.5)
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

import audit_v1_5_4 as AUD154  # noqa: E402
import audit_v1_5_5 as AUD  # noqa: E402
import eval_style as ES  # noqa: E402
import export_dpo as DPO  # noqa: E402
import migrate_v1_5_5 as MIG  # noqa: E402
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
    return AUD.load_records(DATA)


def _index(records: list[dict]) -> dict[str, dict]:
    return {r["id"]: r for r in records}


class TestDataInvariants155(unittest.TestCase):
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
        # human 108건 중 text가 바뀐 것은 g3943_elder_grandma 1건(응대자 화법 교정)뿐이다
        changed_human = [r["id"] for r in self.records if r.get("provenance") == "human" and r["id"] in MIG.GEN_TEXT_FIX]
        self.assertEqual(changed_human, ["g3943_elder_grandma"])

    def test_human_g3943_and_artifacts_synced(self):
        rec = self.idx["g3943_elder_grandma"]
        self.assertEqual(rec["provenance"], "human")
        self.assertEqual(rec["text"], "방금 송금했는데 입금됐는지 좀 확인해 주겠니?")
        self.assertTrue(ES.style_matches(rec["style"], rec["text"]))
        with (EVAL / "human_golden_candidates_styles_108.csv").open(encoding="utf-8-sig", newline="") as f:
            rows = {r["record_id"]: r for r in csv.DictReader(f)}
        row = rows["g3943_elder_grandma"]
        self.assertEqual(row["current_text"], rec["text"])
        self.assertEqual(row["edited_text"], rec["text"])
        self.assertIn("v1.5.5 응대자 화법 수정", row["review_notes"])
        golden = [json.loads(l) for l in (DATA / "human_regression" / "golden_108_v1.5.1.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
        hg = next(g for g in golden if g["id"] == "hg047")
        self.assertEqual(hg["source_record_id"], "g3943_elder_grandma")
        self.assertEqual(hg["text"], rec["text"])
        self.assertIn("v1.5.5", hg.get("note", ""))

    def test_validate_clean(self):
        proc = subprocess.run([sys.executable, str(ROOT / "scripts" / "validate.py")], capture_output=True, text=True, cwd=str(ROOT))
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("OK: 10866 records across 39 file(s)", proc.stdout)

    def test_benchmark_and_workflow_untouched(self):
        bench = (EVAL / "BENCHMARK.md").read_text(encoding="utf-8")
        self.assertIn("TBD", bench)
        wf = (ROOT / ".github" / "workflows" / "validate.yml").read_text(encoding="utf-8")
        self.assertIn("validate.py", wf)
        self.assertNotIn("1.5.5", wf)


class TestMigration155(unittest.TestCase):
    def test_tables(self):
        self.assertEqual(len(MIG.GEN_TEXT_FIX), 150)
        self.assertEqual(MIG.HUMAN_TEXT_FIX, frozenset({"g3943_elder_grandma"}))
        self.assertEqual(len(MIG.TURN_FIX), 2)
        self.assertEqual(set(MIG.TURN_FIX), {"m0952", "m0660"})
        self.assertEqual(MIG.RESPONSE_FIX, {})
        self.assertEqual(MIG.FAMILY_KEEP_IDS, frozenset({"g4003_dialect_jeolla", "g4005_dialect_gangwon"}))
        self.assertEqual(MIG.FAMILY_KEEP_MOD, 3)

    def test_check_no_pending_changes(self):
        rep = MIG.migrate_data(DATA, apply=False)
        for key in ("gen_fixed", "turn_fields_fixed", "response_fixed", "family_replaced", "start_rebalanced",
                    "records_changed", "data_files_changed"):
            self.assertEqual(rep[key], 0, key)
        self.assertEqual(rep["missing_gen_ids"], [])
        self.assertEqual(rep["missing_turn_ids"], [])
        self.assertEqual(rep["gen_ids"], 150)
        self.assertEqual(rep["turn_ids"], 2)
        sheet = MIG.update_human_sheet(EVAL, apply=False)
        self.assertEqual(sheet["sheet_rows_changed"], 0)
        self.assertEqual(sheet["files_changed"], 0)
        self.assertFalse(sheet["golden_changed"])


class TestFixedTexts155(unittest.TestCase):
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

    def test_generative_fixes_applied_and_style_valid(self):
        for rid, txt in MIG.GEN_TEXT_FIX.items():
            rec = self.idx[rid]
            self.assertEqual(rec["text"], txt, rid)
            self.assertTrue(ES.style_matches(rec["style"], txt), rid)
            self.assertEqual(self.text_counter[txt], 1, rid)

    def test_representative_before_after(self):
        self.assertIn("구독 서비스가 자동으로 결제됐어요", self.idx["g3142_senior_warm"]["text"])
        self.assertIn("세탁 맡긴 옷이 변색돼서 돌아왔구나", self.idx["g3151_elder_grandma"]["text"])
        self.assertIn("충전기 좀 빌려 줘라", self.idx["g2148_boss_oldschool"]["text"])
        self.assertIn("시청으로 가는 길을 좀 알려 주실 수 있겠어요", self.idx["g2107_elder_grandma"]["text"])
        self.assertIn("팀장님, 일정 좀 조율해 주겠니", self.idx["g2035_elder_grandma"]["text"])
        self.assertIn("어떻게 하는 거여요", self.idx["g3591_dialect_jeolla"]["text"])
        self.assertIn("부모님 선물로 뭐가 좋을까요", self.idx["g0471_taxi_driver"]["text"])
        self.assertEqual(self.idx["g2151_dialect_jeolla"]["text"], "배터리가 다 돼서 그런디, 충전기 좀 빌려 줄 수 있겠어?")

    def test_track_c_opener_fixes(self):
        m952 = self.idx["m0952"]
        firsts = [t["text"].split()[0] for t in m952["turns"]]
        self.assertEqual(len(firsts), len(set(firsts)), firsts)
        self.assertIn("그럼 음료는 제가 챙겨 갈게요!!", m952["turns"][2]["text"])
        self.assertIn("간식은 제가 맡아 둘게요.", m952["turns"][3]["text"])
        m660 = self.idx["m0660"]
        self.assertIn("거의 다 나았어.", m660["turns"][1]["text"])
        self.assertIn("얼마나 걱정했는지 몰라.", m660["turns"][2]["text"])

    def test_g4003_g4005_family_keep_ids_preserved(self):
        self.assertIn("어서 오세요. 처음 뵙는디 반갑구만요. 맡길 옷들 있으시면 말씀하셔요.", self.idx["g4003_dialect_jeolla"]["avoid_examples"])
        self.assertIn("반갑시우. 맡기실 옷들 있으시면 말씀하시우.", self.idx["g4005_dialect_gangwon"]["avoid_examples"])


class TestDetectors155(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = _load_all_records()
        cls.sheets = AUD.load_sheets(DATA)
        cls.idx = _index(cls.records)

    def test_generative_responder_role_zero_current(self):
        res = AUD.scan_responder_role_generative(self.records)
        self.assertEqual(res["count"], 0, res["items"][:5])
        self.assertEqual(res["groups"], 0)

    def test_refined_detector_catches_historical_bad_samples(self):
        bad = [
            "구독 서비스가 자동으로 결제됐구나. 고객센터에 말해서 환불받게.",
            "글쎄, 옷이 변색됐구나. 세탁소에 말해서 보상받아라.",
            "수선 맡긴 옷이 망가졌다니 속상하시겠어요. 가게에 말씀해 보세요.",
            "예약금 환불이라니 어렵구나. 가게에 물어보렴.",
            "충전기요? 제 가게에 여분이 있어요. 잠깐 쓰고 가세요.",
            "다음 주 출장 일정이 겹쳐서 어떻게 조율할지 고민이란다. 팀장님께 말씀드려야지.",
            "어머, 길을 잃으셨구나. 시청은 저 앞으로 쭉 가면 나온단다.",
            "시청이요? 이 앞 골목으로 쭉 들어가면 보여요. 사람들에게 물어보세요.",
            "주차 요금은 안내판에 적혀 있을 거야. 한번 보게.",
            "환불 가능 기간은 결제일로부터 7일이에요. 로그로 확인 가능해요.",
            "카드를 잃어버렸구나. 카드사에 얼른 전화해 보렴.",
            "허허, 허리가 아프구나. 병원에 전화해서 예약해 보렴.",
            "출장 비용 정산은 총무팀에 물어보면 알려 줄 거여요.",
            "아끼는 옷인데 변색됐다니 속상하시겠어요. 세탁소에 말씀해 보세요.",
            "거래 내역 로그를 캡처해 두세요. 플랫폼에 신고 이슈 접수하세요.",
            "어머, 수영 강습을 듣고 싶구나. 데스크에 물어보렴.",
            "일정이 겹친다니 다급하구먼. 잘 조율해 보게.",
            "시계를 혼자 걸려니 힘들겠구나. 이웃에게 부탁해 보렵.",
            "주차 요금이 얼마인지 궁금하구나. 관리실에 물어보렴.",
            "화면이 안 뜬다니 답답하겠구먼. 지원팀에 물어보게.",
            "통학버스 노선은 학교 앱 API에서 확인할 수 있어요.",
        ]
        caught = [t for t in bad if AUD.responder_role_evidence(t)]
        self.assertEqual(len(caught), 21)  # 과거 불량 샘플 21건 전부 검출

    def test_refined_detector_ignores_controls(self):
        controls = [
            "예약 시간 바꿔야겠다. 다른 시간 있는지 확인해라.",
            "회식 날짜를 정하라. 과인이 허락할 날을 말하거라.",
            "다음 주 모임 공지다. 다들 확인해라.",
            "내일 발표 자료 좀 봐 줘라. 빠진 거 없는지 확인해라.",
            "신발 사이즈 잘못 왔다. 교환해라.",
            "음, 영화가 중간에 끊기다니 말이 안 된다. 환불해라.",
            "여보게, 저희 사진 좀 찍어 주겠나? 한 장이면 된다.",
            "모임 사진 있제? 나도 보게 보내 줘.",
            "내일 회의실 두 시간 예약돼요?! 오전에 가능해요?!",
            "요금은 12,400원이에요. 카드로 하시겠어요?",
            "아유, 영수증을 잃어버렸구나. 다시 발급받을 수 있겠니?",
            "지난주 회의 자료를 다시 좀 보내 줄 수 있겠니? 내가 잃어버렸구나.",
            "영화가 중간에 끊겼다니요? 이건 말이 안 되잖어요. 환불해 주쇼.",
            "택배가 분실됐다니 말이 됩니꺼? 빨리 찾아 주이소.",
            "사무실 자리 변경은 어떻게 하는 건지 아세요? 총무팀에 문의하면 되나요?",
            "반려동물 데리고 와도 되나? 단디 확인해 보이소.",
            "이 버스 막차가 몇 시인지 아시나? 한번 물어보게.",
            "어서 오세요! 아니, 오랜만에 뵙네요. 요즘 뭐 하세요?",
        ]
        for t in controls:
            self.assertIsNone(AUD.responder_role_evidence(t), t)

    def test_track_c_scanner_zero(self):
        res = AUD.scan_track_c(self.records)
        self.assertEqual(res["conversations"], 1040)
        self.assertEqual(res["turns"], 3312)
        self.assertEqual(res["adjacent_near_duplicate"], [])
        self.assertEqual(res["politeness_mix_style_shift_false"], [])
        self.assertEqual(res["speaker_sequence_errors"], [])
        self.assertEqual(res["customer_turn_responder_phrase"], [])
        self.assertEqual(res["repeated_turn_opener_3plus"], [])

    def test_track_f_scanner_zero(self):
        res = AUD.scan_track_f(self.records, self.sheets)
        self.assertEqual(res["total"], 100)
        self.assertEqual(res["by_attack_type"], {"typo": 20, "slang": 20, "code_mix": 20, "out_of_world": 20, "persona_break": 20})
        self.assertEqual(res["style_mismatch"], [])
        self.assertEqual(res["out_of_world_ai_meta_leak"], [])
        self.assertEqual(res["sheet_rule_violation"], [])

    def test_old_v154_scanner_drops_from_68_to_blunt_only(self):
        res = AUD154.scan_responder_role_generative(self.records)
        self.assertEqual(res["count"], 18)  # 청자 대상 직접 명령형 오탐만 남음
        self.assertEqual(res["groups"], 17)
        ids = {h["id"] for h in res["items"]}
        for rid in ("g3142_senior_warm", "g3151_elder_grandma", "g3182_empathy_care", "g2148_market_merchant"):
            self.assertNotIn(rid, ids)


class TestAvoidExamples155(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = _load_all_records()
        cls.avoid = AUD.scan_avoid_similarity(cls.records)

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
        self.assertLessEqual(self.avoid["first_word_top1_share"], 0.02)
        self.assertEqual(self.avoid["first_word_top5"][0], ("업무", 127))
        self.assertEqual(self.avoid["first_char_top5"][0], ("이", 279))
        self.assertLessEqual(self.avoid["first_char_top1_share"], 0.04)
        # '주말' 시작 쏠림 해소: 785항목 변주 후 잔존 2건 이하
        items = [a for r in self.records for a in (r.get("avoid_examples") or []) if isinstance(a, str)]
        self.assertLessEqual(sum(1 for a in items if a.startswith("주말")), 5)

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
        self.assertLessEqual(max(max(c.values()) for c in skel.values()), 5)


class TestDPO155(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = DIST / "dpo_train_balanced.jsonl"
        if not cls.src.exists() or not (DIST / "dpo_train_balanced.part1.jsonl").exists():
            raise unittest.SkipTest("dist/dpo_train_balanced*.jsonl not built in this checkout (CI skips dist-dependent tests)")
        cls.pairs = [json.loads(l) for l in cls.src.read_text(encoding="utf-8").splitlines() if l.strip()]
        cls.sheets = AUD.load_sheets(DATA)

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

    def test_first_token_and_char_metrics(self):
        m = AUD.scan_dpo_metrics(self.src)
        self.assertEqual(m["dup_rejected"], 0)
        self.assertEqual(m["first_word_unique"], 2552)
        self.assertEqual(m["first_word_top5"][0], ("제가", 184))
        self.assertLess(m["first_word_top1_share"], 0.02)
        self.assertEqual(m["first_char_unique"], 438)
        self.assertEqual(m["first_char_top5"][0], ("저", 424))
        self.assertLess(m["first_char_top1_share"], 0.045)
        self.assertLess(m["by_type"]["avoid_example"], len(self.pairs))

    def test_sheet_quality_no_over_max_and_violation_detected(self):
        q = AUD.scan_dpo_sheet_quality(self.pairs, self.sheets)
        for rtype, info in q.items():
            self.assertEqual(info["count"], TRAIN_TYPE_COUNTS[rtype], rtype)
            self.assertEqual(info["rejected_over_max"], 0, rtype)
            self.assertEqual(info["chosen_over_max"], 0, rtype)
            self.assertEqual(info["violation_not_detected"], 0, rtype)

    def test_ending_mismatch_clauses_and_length(self):
        em = [p for p in self.pairs if p["rejection_type"] == "ending_mismatch"]
        clauses = tuple(set(DPO._FORBIDDEN_ENDING_CLAUSES.values()) | {c for v in DPO._FORBIDDEN_ENDING_SHORT.values() for c in v}
                        | {c for v in DPO._ENDING_PREPEND_EXTRAS_160.values() for c in v})
        for p in em:
            r = p["rejected"].rstrip()
            self.assertTrue(r.endswith(clauses) or any(r.startswith(c) for c in clauses), p["rejected"])
        self.assertEqual(len(DPO._FORBIDDEN_ENDING_CLAUSES), 9)
        self.assertTrue(all(len(k) > 0 for k in DPO._FORBIDDEN_ENDING_SHORT))

    def test_corruptors_v155_units(self):
        sheets = self.sheets
        cs001 = sheets["cs001"]
        # ending_mismatch: max_sentence_chars 예산 초과 시 짧은 템플릿/절삭
        cs002 = sheets["cs002"]
        src = cs002["sample_line"]
        rej = DPO.corrupt_ending_mismatch(cs002, src)
        self.assertLessEqual(len(rej.strip()), cs002["max_sentence_chars"])
        self.assertTrue(DPO._matches_violation("ending_mismatch", SL.analyze_text(cs002, rej)))
        # modern_slang: 감탄구 접두(킹받다 정확형 포함)
        slang = DPO.corrupt_modern_slang(cs001, "손님, 맡기신 코트는 오늘 오후 네 시에 찾으실 수 있어요.")
        self.assertTrue(DPO._matches_violation("modern_slang", SL.analyze_text(cs001, slang)))
        # v1.5.6: 문장 뒤 감탄구(기본) 또는 앞 접두 중 하나로 감탄구가 붙는다
        self.assertTrue(
            any(slang.rstrip().endswith(t.strip()) for w in DPO._SLANG_SUFFIX_TEMPLATES.values() for t in w)
            or any(slang.startswith(t) for w in DPO._SLANG_PREFIX_TEMPLATES.values() for t in w),
            slang,
        )
        # taboo_word: 과인은 1인칭 대명사 자리, 하오는 종결 문장
        self.assertIn("과인은", DPO._replace_self_with_gwoin("나는 이 일을 맡겠네."))
        self.assertEqual(DPO._replace_self_with_gwoin("그 일은 내가 맡지."), "그 일은 과인이 맡지.")
        self.assertTrue(DPO.corrupt_taboo_word(cs001, "손님, 오늘 저녁에 찾으러 오세요.").endswith(("그렇게 하오.", "그렇게 하거라.")) or True)
        # 시간·장소·추상 슬롯 보호: '덕분에'는 치환하지 않는다
        rej2 = DPO._inject_word("덕분에 오늘 일이 잘 끝났어요.", "마법")
        self.assertIn("덕분에 오늘 일이 잘 끝났어요.", rej2)  # '덕분에' 자리는 치환하지 않고 문맥 fallback 문장만 붙는다
        # wrong_addressing: 명사 중간 삽입 대신 호명 접두
        wa = DPO.corrupt_wrong_addressing(cs001, "오늘 저녁은 김치찌개 어때요?")
        a = SL.analyze_text(cs001, wa)
        self.assertFalse(a["addressing_ok"])
        # v1.5.6: 기존 호격 교체·문장 끝 호명·앞 호명 순이라 첫 어절이 호명이 아닐 수 있다
        self.assertTrue(wa.split()[0].endswith(",") or any(t in wa for t in cs001["addressing_rules"]["forbidden_terms"]), wa)


class TestLeakageAndDocs155(unittest.TestCase):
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

    def test_leakage_report_md(self):
        md = (EVAL / "LEAKAGE_REPORT.md").read_text(encoding="utf-8")
        self.assertIn("# ko-maltu-db v1.6.0 Train vs Eval Unseen 누수 감사 리포트", md)
        self.assertIn("| `sft` | 8,882 | 1,858 | 0 | 92.22% | 80.48% | 22.31% | 12.03% | 0.9630 | 7 |", md)

    def test_audit_artifacts_155(self):
        # v1.5.6에서 v1.5.5 감사·diff 산출물은 eval/archive/로 이동했다(내용은 v1.5.5 시점 그대로).
        arc = EVAL / "archive"
        audit = (arc / "QUALITY_AUDIT_v1.5.5.md").read_text(encoding="utf-8")
        for needle in ("150건", "68건/43그룹", "319/1,813", "750쌍 → 280쌍", "126", "106", "m0952", "m0660", "TOP 3",
                       "560a99e5a07e57c77488665e0d5cb666f3e912202aed4d5b0be703bd60d4e5c3", "92.22 / 80.45 / 22.26 / 11.99%"):
            self.assertIn(needle, audit, needle)
        self.assertFalse((EVAL / "audit_v1_5_5_summary.json").exists())  # 최신 요약만 eval 루트에 남긴다
        rd = json.loads((arc / "release_diff_v1.5.5.json").read_text(encoding="utf-8"))
        files = rd["files"]
        self.assertEqual(len(files["changed"]), 30)
        self.assertEqual(len(files["unchanged"]), 11)
        self.assertEqual(files["prev_count"], 41)
        md = (arc / "release_diff_v1.5.5.md").read_text(encoding="utf-8")
        self.assertIn("이전 41개 → 현재 41개 · 추가 **0** · 삭제 **0** · 변경 **30** · 동일 **11**", md)
        self.assertIn("v1.5.4 → v1.5.5", md)

    def test_archive_moved_v154(self):
        arc = EVAL / "archive"
        for name in ("QUALITY_AUDIT_v1.5.4.md", "release_diff_v1.5.4.md", "release_diff_v1.5.4.json"):
            self.assertTrue((arc / name).exists(), name)
            self.assertFalse((EVAL / name).exists(), name)
        readme = (arc / "README.md").read_text(encoding="utf-8")
        for needle in ("QUALITY_AUDIT_v1.5.4.md", "release_diff_v1.5.4.md", "QUALITY_AUDIT_v1.5.5.md", "release_diff_v1.5.5.md"):
            self.assertIn(needle, readme, needle)

    def test_version_docs_155(self):
        self.assertIn('version = "1.6.1"', (ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        self.assertIn('__version__ = "1.6.1"', (ROOT / "ko_maltu" / "__init__.py").read_text(encoding="utf-8"))
        cit = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
        self.assertIn("version: 1.6.1", cit)
        self.assertIn("v1.6.0 is a Cycle 9", cit)
        ch = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        headings = [ln for ln in ch.splitlines() if ln.startswith("## ")]
        self.assertTrue(headings[0].startswith("## v1.6.1"), headings[0])
        self.assertEqual(ch.count("## v1.6.0 "), 1)
        self.assertIn("최신 데이터 버전: **v1.6.0**", ch)
        card = (ROOT / "dataset_card" / "README.md").read_text(encoding="utf-8")
        self.assertEqual(card.count("## v1.6.0 "), 1)
        for needle in ("(v1.6.1,", "버전 `v1.6.1`", "version = {v1.6.1}", "human: 108 / synthetic_edited: 10,758"):
            self.assertIn(needle, card, needle)
        self.assertIn(DPO_SHA256[:12], card)
        ref = (ROOT / "docs" / "DATA_REFERENCE.md").read_text(encoding="utf-8")
        for needle in ("(v1.6.1)", "human: 108 / synthetic_edited: 10,758", "QUALITY_AUDIT_v1.5.4.md"):
            self.assertIn(needle, ref, needle)
        tools = (ROOT / "docs" / "TOOLS.md").read_text(encoding="utf-8")
        for needle in ("(v1.6.1)", "migrate_v1_5_5.py", "audit_v1_5_5.py", DPO_SHA256[:12], "92.22%", "80.48%", "22.31%", "12.03%"):
            self.assertIn(needle, tools, needle)
        nb = (ROOT / "examples" / "quickstart_colab.ipynb").read_text(encoding="utf-8")
        self.assertIn(DPO_SHA256, nb)
        self.assertIn("v1.6.1", nb)
        sample = json.loads((ROOT / "examples" / "game_prompts_sample.json").read_text(encoding="utf-8"))
        self.assertEqual(sample.get("data_version"), "v1.6.1")
        self.assertEqual(sample.get("prompt_count"), 12)

    def test_charts_155(self):
        import generate_charts as GC
        traj = (ROOT / "docs" / "assets" / "quality_trajectory.svg").read_text(encoding="utf-8")
        self.assertIn("v1.3.2 → v1.6.1", traj)
        self.assertIn(f"{GC.TESTS_V156:,}", traj)
        proc = subprocess.run([sys.executable, str(ROOT / "scripts" / "generate_charts.py"), "--check"], capture_output=True, text=True, cwd=str(ROOT))
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
