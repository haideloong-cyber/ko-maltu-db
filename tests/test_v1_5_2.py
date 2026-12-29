# -*- coding: utf-8 -*-
"""v1.5.2 테스트 — 잔여 역할 반전 전수 청소(95레코드) · 재발 방지 회귀 규칙 · 배포 산출물.

검증 항목
1. 마이그레이션: `scripts/migrate_v1_5_2.py` 표(TEXT_FIX 95 = seed customer_support 75 +
   protest_vs_apology 3 + ask_vs_offer 1 + rewrite 질문→조언 이탈 9 + generative customer_support 7 ·
   REVIEW_NOTES_V152 1(s0083_customer_support)) · 현재 데이터 멱등 · 대표 레코드 텍스트 · 구 마이그레이션 멱등
2. 데이터 상태: 10,866건·39파일·시트 100종·provenance human 108 / synthetic_edited 10,758 유지 ·
   human 검수 시트 review_notes 22행 · 골든 회귀 스냅샷 108건 정규 데이터와 일치
3. 재발 방지 자동 회귀 규칙: protest_vs_apology(오탐 g3140 제외) · cs_reply_in_user_sit ·
   ask_vs_offer · rewrite 질문→조언 이탈 — 알려진 과거 불량 샘플은 검출, 현재 데이터는 0건
4. 검증·산출물: validate 하드 오류 0 · placeholders 0 · eval_style 100.0% · 누수 v1.5.2
   (7쌍·0.9630·92.22/80.45/22.26/11.99) · SHA256SUMS 41/41 · DPO SHA256 `5c8baa49…` · 3분할 MATCH ·
   release_diff v1.5.2(13 변경 · 증감 0) · 차트 4종·v1.5.2 추이 · 아카이브 이동
5. 문서·버전 1.5.2 통일 · 워크플로/BENCHMARK 무변경
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
import subprocess
import sys
import unittest
import xml.etree.ElementTree as ET
from collections import Counter
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
EVAL = ROOT / "eval"
DIST = ROOT / "dist"
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))

import audit_leakage as AL  # noqa: E402
import build_human_golden_regression as BGR  # noqa: E402
import eval_placeholders as EP  # noqa: E402
import generate_charts as GC  # noqa: E402
import migrate_v1_5_2 as M  # noqa: E402
import validate as V  # noqa: E402

AUDIT_MD = EVAL / "archive" / "QUALITY_AUDIT_v1.5.2.md"  # v1.5.3에서 archive/로 이동
DIFF_MD = EVAL / "archive" / "release_diff_v1.5.2.md"  # v1.5.3에서 archive/로 이동
DIFF_JSON = EVAL / "archive" / "release_diff_v1.5.2.json"  # v1.5.3에서 archive/로 이동
GOLDEN_FILE = DATA / "human_regression" / "golden_108_v1.5.1.jsonl"
CAND_CSV = EVAL / "human_golden_candidates_styles_108.csv"
DPO_SHA256 = "560a99e5a07e57c77488665e0d5cb666f3e912202aed4d5b0be703bd60d4e5c3"
DPO_SIZE = 36772746
PART_LINES = [8087, 7970, 7637]
PART_SIZES = [12582636, 12582877, 11607233]
CHARTS = (
    "style_distribution.svg",
    "channel_track_matrix.svg",
    "provenance_coverage.svg",
    "quality_trajectory.svg",
)

HUMAN_FIXED_V152 = {"s0083_customer_support"}


def _load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


_INDEX: dict[str, dict] | None = None


def _idx() -> dict[str, dict]:
    global _INDEX
    if _INDEX is None:
        out: dict[str, dict] = {}
        for path in sorted(DATA.rglob("*.jsonl")):
            rel = path.relative_to(DATA)
            if rel.parts[0] in ("sheets", "human_regression"):
                continue
            for rec in _load_jsonl(path):
                if isinstance(rec.get("id"), str):
                    out[rec["id"]] = rec
        _INDEX = out
    return _INDEX


def _dataset_index() -> dict[str, dict]:
    return _idx()


# ---------------------------------------------------------------------------
# 재발 방지 회귀 규칙(탐지기) — 알려진 역할 반전 패턴이 다시 유입되면 실패
# ---------------------------------------------------------------------------
PROVIDER_HINT = re.compile(
    r"(응대|대응|고객센터|답하는\s*상황|안내하는\s*상황|맞이하는|설명하는\s*상황|설명하기|사과하고|사과하기|"
    r"고객에게|손님에게|상담원|직원이|접수하는\s*직원|사장|가게에서|업체에서|회사에서\s*응대)"
)
PROTEST_RE = re.compile(r"(항의|클레임|따지|불만)")
APOLOGY_REPLY_RE = re.compile(
    r"(드릴게요|드려요|드리겠습니다|도와드리|해 드리|접수해 보세요|안내해 드리|가능합니다|죄송합니다|죄송해요)"
)
CUSTOMER_PLEA_RE = re.compile(
    r"(부탁드려|부탁드리|안내 부탁|확인 부탁|연락드려|주세요|주실|해 주|받을 수|어떻게 된|궁금|"
    r"문의드려|요청드려|말씀해 주|확인해 주시|환불해 주|여쭤|어때요)"
)

CS_RESPONDER_RE = re.compile(
    r"(네,\s*(고객|손님|안녕하세요)|고객님|접수 도와드릴|예약 가능합니다|가능합니다\.?(\s|$)|"
    r"처리해 드리겠|다시 만들어 드릴게요|수령해 주세요|확인해 드리겠|안내해 드리겠|도와드리겠습니다|"
    r"맡아서 챙겨|예약 확인해 드릴게요|취소 도와드릴게요|발급 도와드리겠습니다|가능하세요|"
    r"보내 드리겠습니다|점검해 드립니다|모셔다 드릴게요|드려요\s*$|하실 수 있어요)"
)
CS_EXCLUDE_SIT = re.compile(r"(위로|격려|달래|논의|상의|축하)")
CS_ASK_SIT = re.compile(r"(상황|묻는|문의|요청|부탁|항의|사과|예약|감사|자랑|제안|초대|잡담|이야기)")
CS_LISTENER_REPLY_RE = re.compile(r"(하셨군요|이시군요|드셨다니|마음에 드셨다니|다행입니다|기쁩니다)")

OFFER_RE = re.compile(
    r"(내가\s*(맡아|해\s*줄게|봐\s*줄게|도와줄게|해\s*주게|맡을게)|"
    r"제가\s*(맡아서\s*챙겨|해\s*드릴게|도와드릴게|맡을게|해\s*드리겠|도와드리겠|대신\s*해))"
)
ASK_SIT = re.compile(r"(부탁하는\s*상황|요청하는\s*상황|빌려\s*달라|해\s*달라고)")

DRIFT_BASE_RE = re.compile(r"(어느 산|몇 시쯤 출발|생일 모임은 토요일 저녁 어때\?|요즘 어떻게 지내\?|오늘도 일찍 왔네\?|장 보러 갈래\?)")
DRIFT_TEXT_RE = re.compile(
    r"(사 가세요|출발하세요|챙기세요|등교하시네요|장 보러 오세요|어디 가시는 길이에요|후배들 다 데려가라|"
    r"공부 열심히 해라|드세요\s*[.!]?$)"
)
DRIFT_ANSWER_RE = re.compile(
    r"(\d+시|한 시|두 시|세 시|네 시|다섯 시|여섯 시|일곱 시|여덟 시|아홉 시|열 시|아침|오전|오후|\d분|"
    r"산|좋아요|좋지|좋겠|가요|가자|갈게요|갈게)"
)
DRIFT_HARD_PITCH_RE = re.compile(r"(사 가세요|등교하시네요|어디 가시는 길이에요|후배들 다 데려가라|공부 열심히 해라|문 닫기 전에)")


def is_protest_vs_apology(rec: dict) -> bool:
    sit = rec.get("situation", "") or ""
    intent = rec.get("intent", "") or ""
    rel = rec.get("relationship", "") or ""
    txt = rec.get("text", "") or ""
    if not PROTEST_RE.search(sit):
        return False
    if PROVIDER_HINT.search(sit + " " + intent + " " + rel):
        return False
    if not APOLOGY_REPLY_RE.search(txt):
        return False
    if CUSTOMER_PLEA_RE.search(txt):
        return False
    return True


def is_cs_reverser(rec: dict) -> bool:
    if rec.get("style") != "customer_support":
        return False
    sit = rec.get("situation", "") or ""
    intent = rec.get("intent", "") or ""
    rel = rec.get("relationship", "") or ""
    txt = rec.get("text", "") or ""
    if PROVIDER_HINT.search(sit + " " + intent + " " + rel):
        return False
    if CS_EXCLUDE_SIT.search(sit):
        return False
    if not CS_ASK_SIT.search(sit):
        return False
    if CS_RESPONDER_RE.search(txt):
        return True
    return bool(CS_LISTENER_REPLY_RE.search(txt))


def is_ask_vs_offer(rec: dict) -> bool:
    sit = rec.get("situation", "") or ""
    txt = rec.get("text", "") or ""
    if not ASK_SIT.search(sit):
        return False
    if PROVIDER_HINT.search(sit):
        return False
    return bool(OFFER_RE.search(txt))


def is_rewrite_drift(rec: dict) -> bool:
    bt = rec.get("base_text")
    if not isinstance(bt, str) or "?" not in bt:
        return False
    txt = rec.get("text", "") or ""
    if "?" in txt:
        return False
    if not DRIFT_BASE_RE.search(bt):
        return False
    if not DRIFT_TEXT_RE.search(txt.strip()):
        return False
    if DRIFT_HARD_PITCH_RE.search(txt):
        return True
    if DRIFT_ANSWER_RE.search(txt):
        return False
    return True


DETECTORS = {
    "protest_vs_apology": is_protest_vs_apology,
    "cs_reply_in_user_sit": is_cs_reverser,
    "ask_vs_offer": is_ask_vs_offer,
    "rewrite_q_to_advice": is_rewrite_drift,
}

# 알려진 과거 불량 샘플(탐지기 자체 검증용) — v1.5.1 원문
BAD_SAMPLES = [
    ("protest_vs_apology", {"situation": "음식에서 이물질이 나와 항의하는 상황", "intent": "환불 요청하기", "relationship": "식당",
                            "style": "market_merchant", "text": "음식에 이물질이 나오셨어요? 정말 죄송해요. 바로 환불해 드릴게요."}),
    ("protest_vs_apology", {"situation": "택배가 분실돼서 항의하는 상황", "intent": "분실 조사 요청하기", "relationship": "택배사",
                            "style": "parttime_clerk", "text": "아이고, 택배 분실이요? 택배사 앱에서 접수해 보세요. 죄송합니다."}),
    ("cs_reply_in_user_sit", {"situation": "다음 주에 잡아 둔 상담 예약을 다른 날로 변경하고 싶어 문의하는 상황", "intent": "",
                              "relationship": "상담실→내담자", "style": "customer_support",
                              "text": "네, 안녕하세요. 다음 주 예약 확인해 드릴게요. 어떤 날로 변경하고 싶으신지 말씀해 주시면 가능한 시간 안내해 드리겠습니다."}),
    ("cs_reply_in_user_sit", {"situation": "여행 사진을 예쁘게 찍어줘서 친구에게 감사하는 상황", "intent": "사진 촬영에 감사 전하기",
                              "relationship": "친구", "style": "customer_support",
                              "text": "사진 마음에 드셨다니 기쁩니다. 다음에도 찍어 드릴게요."}),
    ("ask_vs_offer", {"situation": "여행 동안 친구에게 강아지 밥을 챙겨 달라고 부탁하는 상황", "intent": "", "relationship": "손주",
                      "style": "elder_grandpa", "text": "강아지 밥은 내가 맡아서 챙겨 주게. 주말에 편히 다녀오게."}),
    ("rewrite_q_to_advice", {"situation": "주말에 어느 산에 갈지 이야기하는 상황", "style": "market_merchant",
                             "base_text": "이번 주말에 어느 산 갈까?", "text": "등산 가시면 시장에서 과일 좀 사 가세요. 싱싱한 거 골라 드릴게요."}),
    ("rewrite_q_to_advice", {"situation": "주말에 가족 나들이를 몇 시에 출발할지 정하는 상황", "style": "market_merchant",
                             "base_text": "주말에 몇 시쯤 출발할까?",
                             "text": "주말에는 길이 막히니까 여덟 시 전에 출발하세요. 문 닫기 전에 다녀오셔야죠."}),
]

# 오탐으로 유지해야 하는 레코드(정당한 고객 표현)
FALSE_POSITIVE_KEEP = ["g3140_casual_shy", "p0100_parttime_clerk", "g4127_customer_support", "g0118_customer_support", "g4275_customer_support"]


class MigrateV152Tests(unittest.TestCase):
    def test_tables_sizes_and_groups(self):
        self.assertEqual(len(M.TEXT_FIX), 95)
        self.assertEqual(len(M.REVIEW_NOTES_V152), 1)
        self.assertEqual(set(M.REVIEW_NOTES_V152), HUMAN_FIXED_V152)
        ids = set(M.TEXT_FIX)
        self.assertEqual(sum(1 for i in ids if i.startswith("s") and i.endswith("_customer_support")), 75)
        self.assertEqual(sum(1 for i in ids if i.startswith("g") and i.endswith("_customer_support")), 7)
        self.assertEqual(sum(1 for i in ids if i.startswith("p")), 10)
        self.assertEqual(len(ids), 95)

    def test_migration_is_idempotent_on_current_data(self):
        report = M.migrate(DATA, EVAL, apply=False)
        for key in ("text_fixed", "records_changed", "data_files_changed", "sheet_rows_changed", "files_changed"):
            self.assertEqual(report[key], 0, key)
        self.assertFalse(report["golden_changed"])
        self.assertEqual(report["matched_text_ids"], 95)
        self.assertEqual(report["missing_text_ids"], [])

    def test_old_migrations_stay_idempotent(self):
        import migrate_v1_2_0 as M120
        import migrate_v1_3_1 as M131
        import migrate_v1_4_0 as M140
        import migrate_v1_4_1 as M141
        import migrate_v1_4_2 as M142
        import migrate_v1_4_3 as M143
        import migrate_v1_4_4 as M144
        import migrate_v1_5_0 as M150
        import migrate_v1_5_1 as M151

        for mod in (M120, M131, M140, M141, M142, M143, M144):
            rep = mod.migrate(DATA, apply=False) if mod in (M140,) else mod.migrate(apply=False)
            for key in ("records_changed", "data_files_changed", "text_edited", "style_text", "email_text"):
                if key in rep:
                    self.assertEqual(rep[key], 0, (mod.__name__, key, rep[key]))
        rep150 = M150.migrate(DATA, EVAL, apply=False)
        for key in ("text_edited", "promoted", "records_changed", "data_files_changed", "sheet_rows_changed", "files_changed"):
            self.assertEqual(rep150[key], 0, (key, rep150[key]))
        rep151 = M151.migrate(DATA, EVAL, apply=False)
        for key in ("text_fixed", "participants_fixed", "records_changed", "data_files_changed",
                    "sheet_rows_changed", "files_changed"):
            self.assertEqual(rep151[key], 0, (key, rep151[key]))

    def test_representative_fixed_texts(self):
        idx = _dataset_index()
        self.assertEqual(
            idx["s0066_customer_support"]["text"],
            "안녕하세요, 다음 주로 잡아 둔 상담 예약이 있는데요. 다른 날로 바꿀 수 있을까요? 가능한 날짜를 안내해 주시면 감사하겠습니다.",
        )
        self.assertEqual(
            idx["s0067_customer_support"]["text"],
            "안녕하세요, 방금 식사하고 결제했는데 현금영수증 발급해 주실 수 있을까요? 휴대폰 번호로 받고 싶어요. 확인해 주시면 감사하겠습니다.",
        )
        self.assertEqual(
            idx["s0078_customer_support"]["text"],
            "안녕하세요, 내일 회의실을 두 시간 정도 빌리고 싶은데요. 오전에 예약이 가능할까요? 이용 가능한 시간을 알려 주시면 감사하겠습니다.",
        )
        self.assertEqual(
            idx["s0132_customer_support"]["text"],
            "안녕하세요, 방금 배달된 음식에서 머리카락이 나왔어요. 확인하시고 환불해 주실 수 있을까요?",
        )
        self.assertEqual(
            idx["g3117_market_merchant"]["text"],
            "아이고, 사장님, 음식에서 이물질이 나왔어요! 이게 뭔데요? 바로 환불해 주세요!",
        )
        self.assertEqual(
            idx["g3119_parttime_clerk"]["text"],
            "잠시만요, 음식에서 이물질이 나왔는데요. 이게 무엇인지 확인해 주시고 바로 환불해 주세요.",
        )
        self.assertEqual(
            idx["g3155_parttime_clerk"]["text"],
            "아이고, 제 택배가 분실됐어요. 앱에서 접수하라고만 하지 마시고 여기서 바로 조사해 주세요.",
        )
        self.assertEqual(
            idx["p0067_elder_grandpa"]["text"],
            "이번 주말에 여행을 가는데 강아지 밥 좀 챙겨 줄 수 있겠나? 미안하네. 사료는 다 정리해 놓을게.",
        )
        self.assertEqual(
            idx["p0090_market_merchant"]["text"],
            "주말엔 가까운 산이 좋아요. 저는 북한산 자락이 가깝고 좋던데, 아침 장 보러 오시는 길에 싱싱한 과일도 챙겨 가세요.",
        )
        self.assertEqual(
            idx["p0060_market_merchant"]["text"],
            "주말에는 길이 막히니까 여덟 시 전에 출발하세요. 아침 일찍 나가시면 덜 막혀요.",
        )
        self.assertEqual(
            idx["g2608_customer_support"]["text"],
            "여행에서 찍어 준 사진이 정말 잘 나왔어요. 예쁘게 찍어 주셔서 감사합니다. 다음에 또 부탁드릴게요.",
        )

    def test_false_positives_kept_untouched(self):
        idx = _dataset_index()
        self.assertEqual(idx["g3140_casual_shy"]["text"], "송구하지만… 구독이 자동결제돼서요. 환불받을 수 있을까요?")
        self.assertEqual(idx["p0100_parttime_clerk"]["text"], "죄송해요, 주문한 음식이 다 식어서 왔어요. 이거 어떻게 된 거예요?")
        for rid in FALSE_POSITIVE_KEEP:
            self.assertNotIn(rid, M.TEXT_FIX, rid)

    def test_dataset_invariants(self):
        idx = _idx()
        self.assertEqual(len(idx), 10866)
        data_files = [p for p in DATA.rglob("*.jsonl") if p.relative_to(DATA).parts[0] not in ("sheets", "human_regression")]
        self.assertEqual(len(data_files), 39)
        prov = Counter(r.get("provenance") for r in idx.values())
        self.assertEqual(prov["human"], 108)
        self.assertEqual(prov["synthetic_edited"], 10758)
        sheets = sum(1 for p in (DATA / "sheets").glob("*.jsonl") for _ in _load_jsonl(p))
        self.assertEqual(sheets, 100)
        golden = _load_jsonl(GOLDEN_FILE)
        self.assertEqual(len(golden), 108)

    def test_human_sheet_and_golden_synced(self):
        rows = list(csv.DictReader(CAND_CSV.open(encoding="utf-8-sig")))
        notes = {r["record_id"]: r.get("review_notes", "") for r in rows}
        self.assertIn("v1.5.2 역할 반전 수정", notes["s0083_customer_support"])
        self.assertEqual(sum(1 for r in rows if r.get("review_notes")), 22)
        idx = _idx()
        for r in rows:
            self.assertEqual(r["current_text"], idx[r["record_id"]]["text"], r["record_id"])
        golden = {r["source_record_id"]: r for r in _load_jsonl(GOLDEN_FILE)}
        self.assertEqual(golden["s0083_customer_support"]["text"], idx["s0083_customer_support"]["text"])
        self.assertIn("v1.5.2 역할 반전 수정", golden["s0083_customer_support"].get("note", ""))
        with redirect_stdout(sys.stderr):
            rc = BGR.main(["--check"])
        self.assertEqual(rc, 0)


class RegressionV152Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.idx = _idx()
        cls.non_turn = [r for r in cls.idx.values() if not isinstance(r.get("turns"), list)]

    def test_detectors_catch_known_bad_samples(self):
        for name, sample in BAD_SAMPLES:
            self.assertTrue(DETECTORS[name](sample), name)

    def test_detectors_clean_on_current_dataset(self):
        for name, fn in DETECTORS.items():
            hits = sorted(r["id"] for r in self.non_turn if fn(r))
            self.assertEqual(hits, [], name)

    def test_no_fixed_record_reintroduces_old_text(self):
        old_texts = {
            "s0066_customer_support": "네, 안녕하세요. 다음 주 예약 확인해 드릴게요. 어떤 날로 변경하고 싶으신지 말씀해 주시면 가능한 시간 안내해 드리겠습니다.",
            "g3117_market_merchant": "음식에 이물질이 나오셨어요? 정말 죄송해요. 바로 환불해 드릴게요.",
            "g3155_parttime_clerk": "아이고, 택배 분실이요? 택배사 앱에서 접수해 보세요. 죄송합니다.",
            "p0067_elder_grandpa": "강아지 밥은 내가 맡아서 챙겨 주게. 주말에 편히 다녀오게.",
            "p0090_market_merchant": "등산 가시면 시장에서 과일 좀 사 가세요. 싱싱한 거 골라 드릴게요.",
            "p0060_market_merchant": "주말에는 길이 막히니까 여덟 시 전에 출발하세요. 문 닫기 전에 다녀오셔야죠.",
            "g2608_customer_support": "사진 마음에 드셨다니 기쁩니다. 다음에도 찍어 드릴게요.",
        }
        for rid, old in old_texts.items():
            self.assertNotEqual(self.idx[rid]["text"], old, rid)
            self.assertEqual(self.idx[rid]["text"], M.TEXT_FIX[rid], rid)

    def test_every_fixed_text_differs_from_old_and_passes_style(self):
        import eval_style as ES

        for rid, new in M.TEXT_FIX.items():
            rec = self.idx[rid]
            self.assertEqual(rec["text"], new, rid)
            self.assertTrue(ES.style_matches(rec.get("style"), new), rid)
            self.assertNotEqual(new, rec.get("base_text"), rid)
        # text 유일성: 새 텍스트가 다른 레코드와 겹치지 않는다
        counts = Counter(r.get("text") for r in self.idx.values() if isinstance(r.get("text"), str))
        self.assertTrue(all(c == 1 for c in counts.values()))


class ValidationAndArtifactsV152Tests(unittest.TestCase):
    def test_validate_and_placeholders_zero(self):
        errors, _pt, _f = V.validate_dataset(DATA)
        self.assertEqual(errors, [])
        res = EP.scan_all_records(DATA)
        self.assertEqual(res["issue_count"], 0)

    def test_eval_style_self_test(self):
        out = subprocess.run(
            [sys.executable, "scripts/eval_style.py", "--self-test"],
            cwd=str(ROOT), capture_output=True, text=True, timeout=180,
        )
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("100.0%", out.stdout)
        self.assertIn("SELF-TEST PASS", out.stdout)

    def test_leakage_numbers_v152(self):
        r = AL.build_report(DATA, threshold=AL.DEFAULT_THRESHOLD)
        self.assertEqual(r["threshold"], 0.92)
        self.assertEqual(r["sft"]["flagged_count"], 7)
        self.assertAlmostEqual(r["sft"]["max_similarity"], 0.9630, places=4)
        self.assertEqual(AL.build_report(DATA, threshold=0.95)["sft"]["flagged_count"], 2)
        self.assertEqual(AL.build_report(DATA, threshold=0.90)["sft"]["flagged_count"], 18)
        ng = r["sft"]["ngram_overlap"]
        self.assertEqual(ng["char_3"]["containment_pct"], 92.22)
        self.assertEqual(ng["char_4"]["containment_pct"], 80.45)
        self.assertEqual(ng["word_3"]["containment_pct"], 22.26)
        self.assertEqual(ng["word_4"]["containment_pct"], 11.99)
        md = (EVAL / "LEAKAGE_REPORT.md").read_text(encoding="utf-8")
        self.assertIn("v1.5.5 Train vs Eval Unseen", md)
        rep = json.loads((EVAL / "leakage_report_v1.json").read_text(encoding="utf-8"))
        self.assertEqual(rep["sft"]["flagged_count"], 7)

    def test_sha256sums_41_files(self):
        lines = (DATA / "SHA256SUMS").read_text(encoding="utf-8").strip().splitlines()
        self.assertEqual(len(lines), 41)
        for line in lines:
            digest, rel = line.split(maxsplit=1)
            self.assertEqual(hashlib.sha256((ROOT / rel).read_bytes()).hexdigest(), digest, rel)

    def test_release_diff_v152(self):
        self.assertTrue(DIFF_MD.exists())
        self.assertTrue(DIFF_JSON.exists())
        md = DIFF_MD.read_text(encoding="utf-8")
        self.assertIn("v1.5.1 → v1.5.2", md)
        self.assertIn("변경 **13**", md)
        d = json.loads(DIFF_JSON.read_text(encoding="utf-8"))
        self.assertEqual(d["to_label"], "v1.5.2")
        self.assertEqual(d["from_label"], "v1.5.1")
        self.assertEqual(len(d["files"]["changed"]), 13)
        self.assertEqual(d["files"]["added"], [])
        self.assertEqual(d["files"]["removed"], [])
        self.assertEqual(d["total"]["delta"], 0)

    def test_real_dpo_split_matches_when_dist_present(self):
        import split_jsonl as SP

        src = DIST / "dpo_train_balanced.jsonl"
        parts = SP.part_paths(src)
        if not src.exists() or not parts:
            self.skipTest("dist/dpo_train_balanced*.jsonl not built in this checkout")
        info = SP.verify_parts(src, parts)
        self.assertTrue(info["match"])
        self.assertEqual(len(parts), 3)
        counts = [sum(1 for ln in p.read_bytes().splitlines() if ln.strip()) for p in parts]
        self.assertEqual(counts, PART_LINES)
        self.assertEqual(info["source_sha256"], DPO_SHA256)
        self.assertEqual(info["merged_sha256"], DPO_SHA256)
        self.assertEqual([p.stat().st_size for p in parts], PART_SIZES)
        self.assertEqual(src.stat().st_size, DPO_SIZE)

    def test_archive_moved_v151_artifacts(self):
        for name in ("QUALITY_AUDIT_v1.5.1.md", "release_diff_v1.5.1.md", "release_diff_v1.5.1.json"):
            self.assertTrue((EVAL / "archive" / name).exists(), name)
            self.assertFalse((EVAL / name).exists(), name)
        self.assertTrue(AUDIT_MD.exists())
        arc = (EVAL / "archive" / "README.md").read_text(encoding="utf-8")
        self.assertIn("QUALITY_AUDIT_v1.5.3.md", arc)
        self.assertIn("release_diff_v1.5.3.md", arc)
        self.assertIn("QUALITY_AUDIT_v1.5.1.md", arc)
        self.assertIn("release_diff_v1.5.1.md", arc)

    def test_audit_report_v152(self):
        text = AUDIT_MD.read_text(encoding="utf-8")
        for needle in (
            "v1.5.1 → v1.5.2",
            "95건",
            "75건",
            "13개 파일",
            "92.16",
            "80.29",
            "21.93",
            "11.84",
            "5c8baa49",
            "MATCH: True",
            "quality_trajectory.svg",
            "v1.5.2 역할 반전 수정",
        ):
            self.assertIn(needle, text, needle)

    def test_workflow_and_benchmark_untouched(self):
        diff = subprocess.run(
            ["git", "diff", "v1.5.1", "--", ".github/workflows/validate.yml", "eval/BENCHMARK.md"],
            cwd=str(ROOT), capture_output=True, text=True, check=False,
        )
        if diff.returncode == 0:
            self.assertEqual(diff.stdout.strip(), "", "workflow/BENCHMARK must be untouched")
        bench = (EVAL / "BENCHMARK.md").read_text(encoding="utf-8")
        self.assertIn("TBD", bench)
        wf = (ROOT / ".github" / "workflows" / "validate.yml").read_text(encoding="utf-8")
        self.assertIn("validate.py", wf)


class ChartsV152Tests(unittest.TestCase):
    def test_four_svgs_exist_and_parse(self):
        for name in CHARTS:
            path = ROOT / "docs" / "assets" / name
            self.assertTrue(path.exists(), name)
            ET.parse(path)
            text = path.read_text(encoding="utf-8")
            self.assertIn("<svg", text)
            self.assertLess(len(text.encode("utf-8")), 60_000)

    def test_generator_check_matches(self):
        with redirect_stdout(sys.stdout):
            rc = GC.main(["--check"])
        self.assertEqual(rc, 0)

    def test_trajectory_has_v152(self):
        text = (ROOT / "docs" / "assets" / "quality_trajectory.svg").read_text(encoding="utf-8")
        self.assertIn("v1.5.3", text)
        self.assertIn("v1.3.2 → v1.5.5", text)
        self.assertIn(f"{GC.TESTS_V152:,}", text)

    def test_readmes_embed_all_charts(self):
        for rel in ("README.md", "README.en.md", "dataset_card/README.md"):
            text = (ROOT / rel).read_text(encoding="utf-8")
            for name in CHARTS:
                self.assertIn(f"docs/assets/{name}", text, (rel, name))


class ReleaseV152Tests(unittest.TestCase):
    def test_version_bumped_to_1_5_2_everywhere(self):
        citation = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
        self.assertIn("version: 1.5.5", citation)
        self.assertIn("date-released: 2026-12-29", citation)
        self.assertIn("v1.5.2 is", citation)
        self.assertIn('version = "1.5.5"', (ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        import ko_maltu
        self.assertEqual(ko_maltu.__version__, "1.5.5")
        import export_game_prompts as GP
        self.assertEqual(GP.DATA_VERSION, "v1.5.5")
        sample = json.loads((ROOT / "examples" / "game_prompts_sample.json").read_text(encoding="utf-8"))
        self.assertEqual(sample["data_version"], "v1.5.5")
        self.assertEqual(sample["prompt_count"], 12)
        regenerated = GP.generate_presets(
            split="all", sheet_ids=GP.SAMPLE_SHEET_IDS.split(","), examples_count=4, seed=42
        )
        self.assertEqual(sample, regenerated)

    def test_readme_and_english_readme(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for needle in (
            "v1.5.3",
            "version-v1.5.5-blue",
            "## 현재 규모 (v1.5.5)",
            "golden_108_v1.5.1.jsonl",
            "human: 108 / synthetic_edited: 10,758",
            "QUALITY_AUDIT_v1.5.5.md",
            "release_diff_v1.5.5.md",
            DPO_SHA256,
            "dpo_train_balanced.part1.jsonl",
            "scripts/generate_charts.py",
            "migrate_v1_5_2.py",
        ):
            self.assertIn(needle, readme, needle)
        en = (ROOT / "README.en.md").read_text(encoding="utf-8")
        for needle in (
            "v1.5.3",
            "version-v1.5.5-blue",
            "## Current stats (v1.5.5)",
            "human: 108 / synthetic_edited: 10,758",
            DPO_SHA256,
            "golden_108_v1.5.1.jsonl",
        ):
            self.assertIn(needle, en, needle)
        card = (ROOT / "dataset_card" / "README.md").read_text(encoding="utf-8")
        self.assertIn("v1.5.3", card)
        self.assertIn("golden_108_v1.5.1.jsonl", card)
        self.assertIn("docs/assets/quality_trajectory.svg", card)

    def test_changelog_head_and_v152_section(self):
        changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        headings = [ln for ln in changelog.splitlines() if ln.startswith("## ")]
        self.assertTrue(headings[0].startswith("## v1.5.5"), headings[0])
        self.assertEqual(changelog.count("## v1.5.5 "), 1)
        self.assertEqual(changelog.count("## v1.5.1 "), 1)
        self.assertIn("최신 데이터 버전: **v1.5.5**", changelog)
        self.assertIn("human: 108 / synthetic_edited: 10,758", changelog)
        for needle in ("migrate_v1_5_2.py", "golden_108_v1.5.1.jsonl", "generate_charts.py", "95레코드"):
            self.assertIn(needle, changelog, needle)

    def test_docs_updated(self):
        dr = (ROOT / "docs" / "DATA_REFERENCE.md").read_text(encoding="utf-8")
        self.assertIn("v1.5.3", dr)
        self.assertIn("golden_108_v1.5.1.jsonl", dr)
        tools = (ROOT / "docs" / "TOOLS.md").read_text(encoding="utf-8")
        for needle in ("generate_charts.py", "build_human_golden_regression.py", "migrate_v1_5_2.py", "92.22"):
            self.assertIn(needle, tools, needle)


if __name__ == "__main__":
    unittest.main()
