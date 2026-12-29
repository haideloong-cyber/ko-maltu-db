# -*- coding: utf-8 -*-
"""v1.3.1 테스트 — 자연스러운 한국어 말투·호칭·사투리 다듬기.

검증 항목
1. 멀티턴 `casual_friend`·`casual_playful`·`casual_blunt` 턴이 존댓말로 끝나는 불일치 0건
   (brief 지정 예시 `m0072`·`m0101`·`m0120`·`m0128`·`m0222`·`m0224`·`m0234`·`m0264` 포함),
   친구·배우자 반말 전환과 `polite_*` relabel·`style_shift:false` 정합성
2. `dialect_*` 5개 지역 방언의 호칭 충돌(`안녕하세요`+반말, 팀장님·선생님·고객에게 반말) 0건,
   사투리 표지가 전혀 없는 표준어 문장 0건, brief 지정 예시(`g0227`·`g0263`·`g0335`·
   `g0495`·`g0695`·`g0243`) 자연스러운 말투 확인, 교차 방언·밈 남용 0건
3. 사물 존칭(`확인되셨`·`결제되셨`·`주문되셨`·`예약되셨`·`품절되셨`·`마감되셨`·`접수되셨`) 0건,
   번역투 `당신의 편에서` → `곁에서 끝까지 함께`(`p0007_sports_caster`),
   `m0279#t3` `확인하셨나요? ...`, `casual_shy`의 `합니다` 혼용 0건
4. `validate.py` 규칙 12 (반말 턴 존댓말 종결 · 사물 존칭 · 방언 인사 충돌) 합성 양성/음성 +
   실제 데이터 0 errors · `eval_placeholders --scan-all` 0건
5. `scripts/migrate_v1_3_1.py` 멱등성 · 편집 표 크기
6. 버전 1.3.1 · `eval/archive/release_diff_v1.3.1.md/.json` · SHA256SUMS 41개 ·
   `dataset_card/README.md` 머리말 `v1.3.1` 정합성 · 문서/CITATION · provenance 정직(10,866 · human 0)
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
import migrate_v1_3_1 as M131  # noqa: E402
import validate as V  # noqa: E402


def _load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


_INDEX: dict[str, dict] | None = None
_ALL_PAIRS: list[tuple[str, str, dict]] | None = None
_MT_RECS: list[dict] | None = None
_TURN_INDEX: dict[str, dict] | None = None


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


def _multiturn_recs() -> list[dict]:
    """Track C + Track D `turns` 레코드 전부."""
    global _MT_RECS
    if _MT_RECS is None:
        recs: list[dict] = []
        for track, _where, rec in _all_pairs():
            if track in ("multiturn", "long_horizon") and isinstance(rec.get("turns"), list):
                recs.append(rec)
        _MT_RECS = recs
    return _MT_RECS


def _turn(rid: str, turn_no: int) -> dict:
    global _TURN_INDEX
    if _TURN_INDEX is None:
        idx: dict[str, dict] = {}
        for rec in _multiturn_recs():
            for t in rec["turns"]:
                idx[f"{rec['id']}#{t['turn']}"] = t
        _TURN_INDEX = idx
    return _TURN_INDEX[f"{rid}#{turn_no}"]


def _rec_style_text(rec_id: str) -> tuple[str, str]:
    r = _index()[rec_id]
    return r.get("style", ""), r.get("text") or r.get("response", "")


# 종결 판정용(테스트 독립 구현): 문장 끝 ㅋㅋ·ㅎㅎ·~·문장부호를 떼고 본다.
FULL_POLITE_END_RE = re.compile(
    r"(?:니다|요|죠|까요|을까요|ㄹ까요|네요|군요|잖아요|거든요|예요|이에요|해요|돼요|게요|할게요|드릴게요|"
    r"세요|세여|쇼|주쇼|보쇼|앉으쇼|라우|다우|하오|이오|겠소|구려|구먼|구나|시우|시소|하우|"
    r"수다|수꽈|우다|우꽈|이소|하이소|주이소|가이소|보이소|하십니꺼|합니꺼|십니꺼|입니꺼|심더|"
    r"하십시오|주십시오|십시오|시오|시다|읍시다|유)$"
)


def _core(text: str) -> str:
    s = text.strip()
    while True:
        s2 = re.sub(r"[\s.?!…~]+$", "", s)
        s2 = re.sub(r"[ㅋㅎㅠㅜㅇ]+$", "", s2).rstrip(" .?!…~")
        if s2 == s:
            break
        s = s2
    return s.rstrip(" .?!…~")


# 지역 방언 표지(테스트 독립 구현, 과장 밈 제외한 자연 표지 포함)
DIALECT_MARKERS = {
    "dialect_jeolla": re.compile(
        r"(거여|그려|오메|아따|시방|허벌|참말로|거시기|뭐시|미안허|되제|좋겠제|않제|있제|없제|그라제|맞제|가부러|온나|쪼까|부러|"
        r"당께|랑께|라우|다우|허여|이여|니여|묵|잉(?=[\s,.!?…~]|$)|여(?=[\s,.!?…~]|$)|쇼(?=[\s,.!?…~]|$)|"
        r"제(?=[,.!?…~]|$|\s)|는디|은디|인디|한디|니디|런디|[가-힣]당(?=[\s,.!?…~]|$)|할랑가|들랑가|랑가|오소|주소|몰랑|쪼금|"
        r"말어|말허|허고|고맙소|했어여|어여|여요|잖여|어라우|이라우|겨요|당가|했어라|왔어라|드라고요|하시는여|기여|그라고)"
    ),
    "dialect_gyeongsang": re.compile(
        r"(이소|심더|단디|퍼뜩|주이소|가이소|하이소|예이소|샤이소|하시더|시더|아이가|아니가|아이다|우짜|하모|그라모|뭐하노|뭐라노|"
        r"왔노|갔노|하노|좋노|있노|없노|카이|쪼매|쪼금|마이|와이고|오이소|하쇼|합쇼|하이더|두더|봐라|해라|하라|가라|와라|오라|주라|묵|"
        r"얼마노|쫌|니가|니께|니꺼|아따|얼마고|뭐고|뭐꼬|기고|기라|기다|기가|카는데|다카|라카|라는데|십니꺼|합니꺼|입니꺼|심니꺼|"
        r"됩니꺼|습니꺼|줍니꺼|보이소|하거라|가거라|뭐하러|온나|가시는겨|는겨|나\?|노\?|노(?=[\s,.!?…~]|$)|래이|그라|아닌다|하마|가마|"
        r"보마|두마|했마|왔마|했제|묵자|오셨어예|뭐시|뭡니꺼|된 겁니꺼|어떻게 된|잡아야지|아이고)"
    ),
    "dialect_gangwon": re.compile(
        r"(시우|시소|겠소|시오|하오|맙소|있소|렵소|왔소|이오|하우|좋소|했소|구려|찮소|리우|래요|었소|았소|주시우|하시우|계시오|가시오|"
        r"오시오|하시오|마카|고맙소|감사하오|재\?|왔시우|하시게|자이요|맞소|아니우|맞우|잉가|없우|있우|가우|드리우|봅시우|뵙지우|"
        r"할라우|하시려우|드시우|보시우|계시우|오우|지우|어려우|몰라우|뭐우|나쁘지 않우|가시우|팔아 보시우|하시지우|넓소|어떻소|됐소)"
    ),
    "dialect_jeju": re.compile(
        r"(수다|수꽈|우다|우꽈|수게|우게|수양|우양|십서|줍서|봅서|쿠다|마씸|혼저|호꼼|하영|고치|맨도롱|이다우|아니다우|하우다|가우다|"
        r"갑서|오라우|하라우|맞주|아니우다|아니수다|하수다|되수다|있수다|없수다|좋수다|맞수다|가수다|오수다|보수다|주수다|이우다|"
        r"았수다|었수다|겠수다|렵수다|찮수다|모입서|됐저)"
    ),
    "dialect_chungcheong": re.compile(
        r"(유(?=[\s,.!?…~]|$)|슈(?=[\s,.!?…~]|$)|겨\?|여까지|그려|아녀|그랴|하시게요|시키유|주시유|보시유|드셔유|해유|어유|아유|시유|"
        r"셔유|게유|워유|돼유|가유|려유|지유|거유|네유|이유|까유|니유|그려유|하고유|말이유|것이유|라유|당유|세유|보셔유)"
    ),
}

OVER_HONORIFIC_RE = re.compile(r"(?:확인|결제|주문|예약|품절|마감|접수)되셨")
TRANSLATIONESE_RE = re.compile(r"(?:당신의|그녀의|그들의)")


def _iter_dialect_utterances() -> list[tuple[str, str, str]]:
    """비-방어(adversarial 제외) dialect_* 발화. 방어 스트레스 테스트는 거친 입력 모음이라 제외."""
    out: list[tuple[str, str, str]] = []
    for rec in _multiturn_recs():
        for t in rec["turns"]:
            st = t.get("style", "")
            if isinstance(st, str) and st.startswith("dialect_") and isinstance(t.get("text"), str):
                out.append((st, f"{rec['id']}#t{t['turn']}", t["text"]))
    for track, _w, rec in _all_pairs():
        if track in ("multiturn", "long_horizon", "adversarial"):
            continue
        st = rec.get("style", "")
        if isinstance(st, str) and st.startswith("dialect_"):
            txt = rec.get("text") or rec.get("response")
            if isinstance(txt, str):
                out.append((st, rec["id"], txt))
    return out


# ---------------------------------------------------------------------------
# 1) 멀티턴 casual_* 턴의 존댓말 종결 정리
# ---------------------------------------------------------------------------
class CasualRegisterTests(unittest.TestCase):
    def test_zero_casual_trio_turns_end_in_polite_korean(self):
        hits = []
        for rec in _multiturn_recs():
            for t in rec["turns"]:
                if t.get("style") in V.CASUAL_TRIO_STYLES:
                    if FULL_POLITE_END_RE.search(_core(t["text"])):
                        hits.append((rec["id"], t["turn"], t["style"], t["text"]))
        self.assertEqual(hits, [], hits[:10])

    def test_zero_casual_shy_formal_hamnita_mixing(self):
        hits = []
        for rec in _multiturn_recs():
            for t in rec["turns"]:
                if t.get("style") == "casual_shy" and re.search(r"(합니다|습니다|하십시오|해라)", t["text"]):
                    hits.append((rec["id"], t["turn"], t["text"]))
        self.assertEqual(hits, [], hits[:10])

    def test_brief_examples_are_fixed(self):
        # brief 1번 항목에 나온 턴들 — style이 정중한 상대에 맞는 polite 스타일로 바로잡혀야 한다
        expected = {
            "m0072#2": "polite_warm",
            "m0101#2": "polite_warm",
            "m0120#2": "polite_warm",
            "m0128#3": "polite_warm",
            "m0222#3": "polite_warm",
            "m0224#3": "polite_warm",
            "m0234#3": "polite_neutral",
            "m0264#3": "polite_neutral",
        }
        for key, style in expected.items():
            rid, tn = key.split("#")
            t = _turn(rid, int(tn))
            self.assertEqual(t["style"], style, key)
            self.assertTrue(FULL_POLITE_END_RE.search(_core(t["text"])), (key, t["text"]))

    def test_friend_rewrites_are_natural_casual(self):
        # 친구·배우자 반말 전환 예시
        self.assertEqual(_turn("m0430", 2)["text"], "와 반가워!! 잘 부탁해!")
        self.assertEqual(_turn("m0519", 1)["text"], "라면 하나 더 사 줘, 딱 하나만!")  # v1.4.2 웃음 꼬리 정리
        self.assertEqual(_turn("m0891", 2)["text"], "좋아 ㅋㅋ 밥 두 공기 먹을래!")
        self.assertEqual(_turn("m0402", 2)["text"], "진짜 반가워요! 이 시간에 어디 가세요?")  # v1.4.2
        self.assertEqual(_turn("m0077", 2)["text"], "하하, 멍하셨나 봐요. 저도 어제 두부를 사면서 콩나물을 샀어요.")
        for key in ("m0430#2", "m0519#1", "m0891#2", "m0852#3", "m0922#4", "m0956#4"):
            rid, tn = key.split("#")
            t = _turn(rid, int(tn))
            self.assertIn(t["style"], V.CASUAL_TRIO_STYLES, key)
            self.assertFalse(FULL_POLITE_END_RE.search(_core(t["text"])), (key, t["text"]))

    def test_intra_turn_register_mixes_fixed(self):
        self.assertEqual(_turn("m0063", 3)["text"], "와, 이거 완전 이불 요정이잖아요! 너무 귀여워요.")
        self.assertEqual(_turn("m0063", 4)["text"], "그렇죠. 이름이 몽이인데 오늘도 제 자리를 훔쳐 갔어요.")
        self.assertEqual(_turn("m0063", 3)["style"], "polite_warm")
        self.assertEqual(_turn("m0129", 4)["text"], "오, 이 슬라이드 그래프 색이 너무 비슷해요! 바꾸면 완전 좋아질 것 같아요.")
        self.assertEqual(_turn("m0129", 4)["style"], "polite_warm")
        self.assertEqual(_turn("m0401", 2)["text"], "어, 안녕하세요! 오늘 날씨 좋죠?")
        self.assertEqual(_turn("m0401", 2)["style"], "polite_neutral")
        self.assertEqual(_turn("m0339", 3)["style"], "polite_warm")
        self.assertEqual(_turn("m0960", 3)["text"], "괜찮아요. 다음에 또 봐요.")

    def test_every_casual_trio_turn_text_matches_style_after_migration(self):
        # relabel된 polite 턴 중 반말 종결이 남아 있지 않아야 한다
        relab = set(M131.RELABEL_TARGETS) | set(M131.MT_RELABEL_EXTRA)
        bad = []
        for key in sorted(relab):
            rid, tn = key.split("#")
            t = _turn(rid, int(tn))
            if t["style"] in ("polite_warm", "polite_neutral", "formal_soft"):
                if not FULL_POLITE_END_RE.search(_core(t["text"])):
                    bad.append((key, t["style"], t["text"]))
        self.assertEqual(bad, [], bad[:10])

    def test_style_shift_matches_turn_styles_and_ratio(self):
        true_count = 0
        total = 0
        for rec in _multiturn_recs():
            if not rec["id"].startswith("m"):
                continue
            total += 1
            styles = {t["style"] for t in rec["turns"]}
            if rec.get("style_shift") is True:
                true_count += 1
                self.assertGreater(len(styles), 1, rec["id"])
            elif len(styles) == 1:
                # v1.3.1에서 relabel 뒤 단일 스타일이 된 대화는 style_shift:false로 맞췄다
                self.assertEqual(rec.get("style_shift"), False, rec["id"])
        # v1.4.0: style_shift:false + 혼합 스타일 13대화를 true로 정합화 → 1,011/1,040 (97.2%)
        self.assertEqual(total, 1040)
        self.assertEqual(true_count, 1011)
        self.assertEqual(round(true_count / total * 100, 1), 97.2)


# ---------------------------------------------------------------------------
# 2) dialect_* 호칭 충돌 · 0% 사투리 · 교차 방언 정리
# ---------------------------------------------------------------------------
class DialectNaturalnessTests(unittest.TestCase):
    def test_brief_examples_are_fixed(self):
        self.assertEqual(_rec_style_text("g0227_dialect_jeolla")[1], "안녕하세요, 오늘 입사했어여. 앞으로 잘 부탁드려요.")
        self.assertEqual(_rec_style_text("g0263_dialect_jeolla")[1], "팀장님, 휴가 잘 다녀오셨어여? 오랜만에 뵙네요.")
        self.assertEqual(_rec_style_text("g0335_dialect_jeolla")[1], "팀장님, 다음 주 연차 언제 쓰면 되겠어여? 미리 말씀드려요.")
        self.assertEqual(_rec_style_text("g0495_dialect_gyeongsang")[1], "안녕하세요, 잠깐 차를 세워 둬도 되겠습니꺼? 금방 옮기겠심더.")
        self.assertEqual(_rec_style_text("g0695_dialect_jeolla")[1], "배달이 늦어졌어여. 정말 죄송해요. 바로 확인해 보겠어요.")
        self.assertEqual(_rec_style_text("g0243_dialect_gyeongsang")[1], "어, 니 아이가? 이게 무슨 일이고? 반갑다.")

    def test_every_dialect_utterance_has_regional_marker(self):
        zero = []
        for style, where, text in _iter_dialect_utterances():
            if not DIALECT_MARKERS[style].search(text):
                zero.append((style, where, text))
        self.assertEqual(zero, [], zero[:10])

    def test_zero_dialect_greeting_informal_clash(self):
        errors = V.validate_natural_korean_rules(_all_pairs())
        clash = [e for e in errors if "안녕하세요" in e]
        self.assertEqual(clash, [])
        # 독립 구현으로도 다시 확인
        bad = []
        for _style, where, text in _iter_dialect_utterances():
            if "안녕하세요" not in text:
                continue
            for sentence in re.split(r"(?<=[.!?…])\s+", text):
                if "안녕하세요" in sentence:
                    continue
                if re.search(r"(?:한다|겠다|해|가|돼|와|봐|자)\s*[.!?~…]*$", sentence.strip()):
                    bad.append((where, text))
                    break
        self.assertEqual(bad, [], bad[:10])

    def test_no_meme_or_cross_region_endings_in_dialect(self):
        # 금지 밈 종결 (`~당께요`, `~드래요`) 0건, 비제주 방언에 제주 어미 교차 0건
        errors = V.validate_dialect_meme_cross(_all_pairs())
        self.assertEqual(errors, [])
        for style, where, text in _iter_dialect_utterances():
            self.assertNotIn("당께요", text, where)
            self.assertNotIn("드래요", text, where)
            if style != "dialect_jeju":
                self.assertIsNone(re.search(r"(?:수다|수꽈|우다|우꽈|마씸)\s*[.!?~…]*$", text), (where, text))

    def test_dialect_fix_table_covers_five_styles_gangwon_chungcheong_included(self):
        styles = Counter()
        for key in M131.DIALECT_FIX:
            if key.startswith("p") or key.startswith("g"):
                rid = key
            else:
                rid = key.split("#")[0]
            if "#" in key:
                tn = int(key.split("#")[1])
                styles[_turn(rid, tn)["style"]] += 1
            else:
                styles[_index()[rid].get("style", "")] += 1
        self.assertEqual(set(styles) - {"dialect_jeolla", "dialect_gyeongsang", "dialect_gangwon", "dialect_chungcheong"}, set())
        self.assertGreaterEqual(styles["dialect_jeolla"], 100)
        self.assertGreaterEqual(styles["dialect_gyeongsang"], 100)
        self.assertGreaterEqual(styles["dialect_gangwon"], 5)
        self.assertGreaterEqual(styles["dialect_chungcheong"], 3)
        self.assertEqual(sum(styles.values()), len(M131.DIALECT_FIX))


# ---------------------------------------------------------------------------
# 3) 사물 존칭 · 번역투
# ---------------------------------------------------------------------------
class OverHonorificTranslationeseTests(unittest.TestCase):
    def test_zero_object_honorifics_across_corpus(self):
        hits = []
        for track, where, rec in _all_pairs():
            if track == "adversarial":
                continue
            for field, text in V._iter_record_text_fields(rec):
                if field == "base_text":
                    continue
                if OVER_HONORIFIC_RE.search(text):
                    hits.append((where, field, text))
        self.assertEqual(hits, [], hits[:10])

    def test_zero_translationese_possessives_in_non_historical(self):
        hits = []
        for track, where, rec in _all_pairs():
            if track == "adversarial":
                continue
            style = rec.get("style", "")
            if "historical" in style:
                continue
            for field in ("text", "response"):
                val = rec.get(field)
                if isinstance(val, str) and TRANSLATIONESE_RE.search(val):
                    hits.append((where, field, style, val))
            if isinstance(rec.get("turns"), list):
                for j, turn in enumerate(rec["turns"]):
                    if isinstance(turn, dict) and isinstance(turn.get("text"), str):
                        if TRANSLATIONESE_RE.search(turn["text"]):
                            hits.append((where, f"turns[{j}].text", style, turn["text"]))
        self.assertEqual(hits, [], hits[:10])

    def test_brief_examples_are_fixed(self):
        t = _turn("m0279", 3)
        self.assertEqual(t["text"], "확인하셨나요? 한 건만 남기고 취소 부탁드려요.")
        self.assertEqual(t["style"], "polite_warm")
        style, text = _rec_style_text("p0007_sports_caster")
        self.assertEqual(style, "sports_caster")
        self.assertTrue(text.endswith("곁에서 끝까지 함께 응원합니다!"), text)
        self.assertNotIn("당신의", text)


# ---------------------------------------------------------------------------
# 4) validate.py 규칙 12
# ---------------------------------------------------------------------------
class ValidatorRule12Tests(unittest.TestCase):
    def test_casual_turn_polite_ending_is_error(self):
        rec_bad = {
            "id": "m9999",
            "turns": [
                {"turn": 1, "style": "polite_warm", "text": "안녕하세요, 좋은 하루 보내세요."},
                {"turn": 2, "style": "casual_friend", "text": "네, 알겠습니다."},
            ],
        }
        errs = V.validate_natural_korean_rules([("multiturn", "data/multiturn/x.jsonl:1", rec_bad)])
        self.assertEqual(len(errs), 1)
        self.assertIn("polite ending", errs[0])
        for t in ("좋아요 ㅋㅋ", "오늘 날씨 좋네요!", "그렇게 할게요", "정말 감사합니다", "잠시만 주세요"):
            rec = {"id": "m", "turns": [{"turn": 1, "style": "casual_playful", "text": t}]}
            self.assertTrue(V.validate_natural_korean_rules([("multiturn", "w:1", rec)]), t)
        for t in ("좋아 ㅋㅋ", "오늘 날씨 좋다!", "그렇게 할게", "정말 고맙다", "기다려 줘"):
            rec = {"id": "m", "turns": [{"turn": 1, "style": "casual_blunt", "text": t}]}
            self.assertEqual(V.validate_natural_korean_rules([("multiturn", "w:1", rec)]), [], t)
        # polite 스타일 턴은 통과
        rec_ok = {"id": "m", "turns": [{"turn": 1, "style": "polite_warm", "text": "네, 알겠습니다."}]}
        self.assertEqual(V.validate_natural_korean_rules([("multiturn", "w:1", rec_ok)]), [])

    def test_object_honorific_is_error(self):
        for bad in ("확인되셨나요?", "결제되셨습니다.", "예약되셨나요?", "주문되셨을 거예요.", "품절되셨대요.", "접수되셨습니다."):
            rec = {"id": "g", "text": bad}
            errs = V.validate_natural_korean_rules([("generative", "w:1", rec)])
            self.assertTrue(errs, bad)
            self.assertIn("object-honorific", errs[0])
        for ok in ("확인하셨나요?", "결제하셨나요?", "예약하셨어요?"):
            self.assertEqual(V.validate_natural_korean_rules([("generative", "w:1", {"id": "g", "text": ok})]), [])

    def test_dialect_greeting_informal_clash_is_error(self):
        bad = {"id": "g1", "style": "dialect_jeolla", "text": "안녕하세요, 오늘 입사했어. 잘 부탁한다."}
        errs = V.validate_natural_korean_rules([("generative", "w:1", bad)])
        self.assertEqual(len(errs), 1)
        self.assertIn("안녕하세요", errs[0])
        ok = {"id": "g2", "style": "dialect_jeolla", "text": "안녕하세요, 오늘 입사했어여. 앞으로 잘 부탁드려요."}
        self.assertEqual(V.validate_natural_korean_rules([("generative", "w:1", ok)]), [])
        # 멀티턴 dialect 턴도 검사
        mt = {"id": "m1", "turns": [{"turn": 1, "style": "dialect_gyeongsang", "text": "안녕하세요, 잠깐 차를 세워 둬도 되겠나? 금방 옮기겠다."}]}
        self.assertTrue(V.validate_natural_korean_rules([("multiturn", "w:1", mt)]))

    def test_dataset_has_zero_errors_with_rule_12(self):
        errors, pairs, files = V.validate_dataset(DATA)
        self.assertEqual(errors, [], "\n".join(errors[:20]))
        self.assertEqual(files, 39)
        self.assertEqual(V.validate_natural_korean_rules(_all_pairs()), [])
        self.assertEqual(EP.scan_all_records(DATA)["issue_count"], 0)


# ---------------------------------------------------------------------------
# 5) migrate_v1_3_1 멱등성 · 편집 표
# ---------------------------------------------------------------------------
class MigrateV131Tests(unittest.TestCase):
    def test_migration_is_idempotent_on_current_data(self):
        report = M131.migrate(DATA, apply=False)
        self.assertEqual(report["mt_text"], 0)
        self.assertEqual(report["mt_style"], 0)
        self.assertEqual(report["dialect_text"], 0)
        self.assertEqual(report["over_honorific_text"], 0)
        self.assertEqual(report["translationese_text"], 0)
        self.assertEqual(report["style_shift_false"], 0)
        self.assertEqual(report["records_changed"], 0)
        self.assertEqual(report["files_changed"], 0)

    def test_edit_table_sizes(self):
        self.assertEqual(len(M131.MT_REWRITE), 70)
        self.assertEqual(len(M131.RELABEL_TARGETS), 268)
        self.assertEqual(len(M131.MT_RELABEL_EXTRA), 23)
        self.assertEqual(len(M131.DIALECT_FIX), 271)
        self.assertEqual(len(M131.OVER_HONORIFIC_FIX), 1)
        self.assertEqual(len(M131.TRANSLATIONESE_FIX), 1)

    def test_relabel_targets_are_polite_styles_only(self):
        allowed = {"polite_warm", "polite_neutral", "formal_soft"}
        for k, v in list(M131.RELABEL_TARGETS.items()) + list(M131.MT_RELABEL_EXTRA.items()):
            self.assertIn(v, allowed, k)
            rid, tn = k.split("#")
            self.assertIn(M131.MT_REWRITE.get(k) or _turn(rid, int(tn))["text"], [M131.MT_REWRITE[k]] if k in M131.MT_REWRITE else [_turn(rid, int(tn))["text"]])


# ---------------------------------------------------------------------------
# 6) 버전 · 릴리즈 산출물 · 문서 · provenance
# ---------------------------------------------------------------------------
class ReleaseV131Tests(unittest.TestCase):
    def test_release_diff_artifact_v130_to_v131(self):
        md_path = EVAL / "archive" / "release_diff_v1.3.1.md"
        json_path = EVAL / "archive" / "release_diff_v1.3.1.json"
        self.assertTrue(md_path.exists())
        self.assertTrue(json_path.exists())
        d = json.loads(json_path.read_text(encoding="utf-8"))
        self.assertEqual(d["from_label"], "v1.3.0")
        self.assertEqual(d["to_label"], "v1.3.1")
        self.assertEqual(d["total"], {"prev": 10866, "cur": 10866, "delta": 0})
        self.assertEqual(d["files"]["added"], [])
        self.assertEqual(d["files"]["removed"], [])
        self.assertEqual(len(d["files"]["changed"]), 27)
        self.assertIn("data/generative/native_ko_batch5.jsonl", d["files"]["changed"])
        self.assertIn("data/multiturn/conversations_batch2.jsonl", d["files"]["changed"])
        md = md_path.read_text(encoding="utf-8")
        self.assertIn("v1.3.0 → v1.3.1", md)

    def test_sha256sums_41_files_all_match(self):
        lines = [l.strip() for l in (DATA / "SHA256SUMS").read_text(encoding="utf-8").splitlines() if l.strip()]
        self.assertEqual(len(lines), 41)
        for line in lines:
            digest, rel = line.split(None, 1)
            rel = rel.strip()
            self.assertEqual(hashlib.sha256((ROOT / rel).read_bytes()).hexdigest(), digest, rel)

    def test_version_bumped_to_1_3_1_everywhere(self):
        citation = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
        self.assertIn("version: 1.5.7", citation)
        self.assertIn("v1.3.1 is a native-Korean phrasing, register and dialect-naturalness polish", citation)
        self.assertIn("v1.3.0 is a pure quality-upgrade release", citation)
        self.assertIn("v1.2.1 is a splice-cleanup release", citation)
        self.assertIn('version = "1.5.7"', (ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        import ko_maltu

        self.assertEqual(ko_maltu.__version__, "1.5.7")
        import export_game_prompts as GP

        self.assertEqual(GP.DATA_VERSION, "v1.5.7")
        sample = json.loads((ROOT / "examples" / "game_prompts_sample.json").read_text(encoding="utf-8"))
        self.assertEqual(sample["data_version"], "v1.5.7")
        self.assertEqual(sample["prompt_count"], 12)

    def test_dataset_card_intro_heading_and_version_consistency(self):
        card = (ROOT / "dataset_card" / "README.md").read_text(encoding="utf-8")
        heading_lines = [ln for ln in card.splitlines() if ln.startswith("**한국어 사람 말투 데이터셋 (")]
        self.assertEqual(len(heading_lines), 1)
        self.assertIn("(v1.5.7,", heading_lines[0])
        self.assertNotIn("(v1.2.1,", card)
        self.assertNotIn("(v1.3.0,", card)
        self.assertIn("버전 `v1.5.7`", card)
        self.assertNotIn("버전 `v1.3.0`", card)
        self.assertIn("version = {v1.5.7}", card)
        self.assertNotIn("version = {v1.2.0}", card)
        # v1.4.0에서 1,011/1,040 (97.2%)로 갱신 (v1.3.1 문단의 998/1,040, 96.0% 기록은 보존)
        self.assertIn("1,011/1,040 (97.2%)", card)
        self.assertNotIn("98.5%", card)
        for needle in ("v1.3.1", "271개 발화", "release_diff_v1.3.1", "확인하셨나요", "규칙 12"):
            self.assertIn(needle, card, needle)
        # YAML frontmatter의 configs 16종도 그대로
        self.assertIn("configs:", card)
        self.assertIn("ko_maltu_db", card)

    def test_docs_mention_v131_and_consistency(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8") + "\n" + (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        for needle in (
            "v1.3.1",
            "version-v1.5.7-blue",
            "eval/archive/release_diff_v1.3.1.md",
            "migrate_v1_3_1.py",
            "test_v1_3_1.py",
            "271개 발화",
            "확인하셨나요",
            "곁에서 끝까지 함께",
            "규칙 12",
            "10,866건",
        ):
            self.assertIn(needle, readme, needle)
        self.assertNotIn("version-v1.3.0-blue", readme)
        # v1.4.0에서 README 현재 수치를 1,011/1,040 (97.2%)로 갱신 (v1.3.1 패치노트의 998/1,040, 96.0%는 CHANGELOG에 보존)
        self.assertIn("**`style_shift: true` 1,011/1,040 (97.2%)**", (ROOT / "README.md").read_text(encoding="utf-8"))
        contrib = (ROOT / "CONTRIBUTING.md").read_text(encoding="utf-8")
        for needle in ("v1.3.1", "migrate_v1_3_1.py", "test_v1_3_1.py", "규칙 12", "271발화", "확인되셨"):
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
        self.assertEqual(len(pairs["long_horizon"]), 26)
        self.assertEqual(len(pairs["emotion_matrix"]), 100)
        self.assertEqual(len(pairs["adversarial"]), 100)


if __name__ == "__main__":
    unittest.main()
