#!/usr/bin/env python3
"""ko-maltu-db v1.3.1 마이그레이션: 자연스러운 한국어 말투·호칭·사투리 다듬기.

v1.3.0 원어민 감각 감사에서 드러난 4가지 자연스러움 결함을 레코드 수(10,866건)와
파일 수(39개)를 그대로 둔 채 다듬는다. `provenance: "synthetic_edited"`는 유지한다.

1. 멀티턴 `casual_friend`/`casual_playful`/`casual_blunt` 턴이 존댓말로 끝나는 불일치 정리
   - 상대가 친구·배우자·동갑 친구(반말 대화)이면 자연스러운 반말로 고친다.
   - 동료·이웃·지인·회원·고객·업체처럼 정중한 말이 자연스러운 상대이면 턴 `style`을
     `polite_warm`/`polite_neutral`/`formal_soft`로 바로잡는다(문장은 그대로 두거나
     내부 혼용만 정리).
   - relabel 뒤 한 대화의 모든 턴이 같은 스타일이 되면 `style_shift`를 `false`로 맞춘다.
2. `dialect_*` 사투리 레코드의 호칭 충돌·교차 방언·0% 표준어 정리
   - `안녕하세요`/`감사합니다`/`미안합니다` + 반말, 팀장님·선생님·고객·업체에게 반말,
     다른 지역 어미(전라 `~여`/경상 `~제` 등) 혼용, 사투리 표지가 전혀 없는 표준어 문장을
     과장·밈(`~당께요`, `~드래요`) 없이 가볍게 사투리 결을 살려 다시 쓴다.
3. 사물 존칭 `확인되셨나요?` → `확인하셨나요?`, 번역투 `당신의 편에서` → `곁에서`.
4. 문서 머리말의 낡은 버전 표기( v1.2.1 ) 정리는 별도 스크립트 단계에서 한다.

사용:
    python3 scripts/migrate_v1_3_1.py --check   # 파일을 쓰지 않고 현황만 출력
    python3 scripts/migrate_v1_3_1.py           # 적용 (멱등: 이미 v1.3.1이면 무변경)
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"

CASUAL_TRIO = ("casual_friend", "casual_playful", "casual_blunt")


def _iter_data_files(data_dir: Path) -> list[Path]:
    out: list[Path] = []
    for path in sorted(data_dir.rglob("*.jsonl")):
        if "sheets" in path.parts or "human_regression" in path.parts:
            continue
        out.append(path)
    return out


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    recs: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            recs.append(json.loads(line))
    return recs


def _dump_jsonl(path: Path, recs: list[dict[str, Any]]) -> None:
    text = "\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in recs)
    path.write_text(text + "\n", encoding="utf-8")


def _turn_key(rid: str, turn: Any) -> str:
    return f"{rid}#{turn}"


def _apply_to_record(rec: dict[str, Any], report: dict[str, Any]) -> bool:
    """레코드 하나에 v1.3.1 편집을 적용한다. 변경 여부를 돌려준다."""
    rid = rec.get("id")
    if not isinstance(rid, str):
        return False
    before = json.dumps(rec, ensure_ascii=False, sort_keys=True)

    # --- 트랙 A/B 단일 text 레코드 ---
    if isinstance(rec.get("text"), str):
        if rid in DIALECT_FIX and rec["text"] != DIALECT_FIX[rid]:
            rec["text"] = DIALECT_FIX[rid]
            report["dialect_text"] += 1
        if rid in TRANSLATIONESE_FIX and rec["text"] != TRANSLATIONESE_FIX[rid]:
            rec["text"] = TRANSLATIONESE_FIX[rid]
            report["translationese_text"] += 1

    # --- turns 레코드 ---
    turns = rec.get("turns")
    if isinstance(turns, list):
        for turn in turns:
            if not isinstance(turn, dict):
                continue
            tn = turn.get("turn")
            key = _turn_key(rid, tn)
            old_style = turn.get("style")
            # text 편집
            if key in MT_REWRITE and turn.get("text") != MT_REWRITE[key]:
                turn["text"] = MT_REWRITE[key]
                report["mt_text"] += 1
            if key in DIALECT_FIX and turn.get("text") != DIALECT_FIX[key]:
                turn["text"] = DIALECT_FIX[key]
                report["dialect_text"] += 1
            if key in OVER_HONORIFIC_FIX and turn.get("text") != OVER_HONORIFIC_FIX[key]:
                turn["text"] = OVER_HONORIFIC_FIX[key]
                report["over_honorific_text"] += 1
            # style 편집 (RELABEL_TARGETS ∪ MT_RELABEL_EXTRA; EXTRA가 우선)
            target = MT_RELABEL_EXTRA.get(key, RELABEL_TARGETS.get(key))
            if target and old_style != target:
                turn["style"] = target
                report["mt_style"] += 1
                report["style_transitions"][f"{old_style}->{target}"] += 1

        # relabel 후 한 대화가 단일 스타일이 되면 style_shift=false로 정합화
        if "style_shift" in rec and rec.get("style_shift") is True:
            styles = {t.get("style") for t in turns if isinstance(t, dict)}
            if len(styles) == 1:
                rec["style_shift"] = False
                report["style_shift_false"] += 1
                report["style_shift_ids"].append(rid)

    after = json.dumps(rec, ensure_ascii=False, sort_keys=True)
    return before != after


def migrate(data_dir: Path = DATA_DIR, apply: bool = False) -> dict[str, Any]:
    report: dict[str, Any] = {
        "mt_text": 0,
        "mt_style": 0,
        "dialect_text": 0,
        "over_honorific_text": 0,
        "translationese_text": 0,
        "style_shift_false": 0,
        "style_shift_ids": [],
        "style_transitions": Counter(),
        "files_changed": 0,
        "records_changed": 0,
    }
    for path in _iter_data_files(data_dir):
        recs = _load_jsonl(path)
        changed = False
        for rec in recs:
            if _apply_to_record(rec, report):
                changed = True
                report["records_changed"] += 1
        if changed:
            report["files_changed"] += 1
            if apply:
                _dump_jsonl(path, recs)
    report["style_transitions"] = dict(sorted(report["style_transitions"].items()))
    return report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="ko-maltu-db v1.3.1 자연스러운 한국어 다듬기 마이그레이션")
    ap.add_argument("--check", action="store_true", help="파일을 쓰지 않고 현황만 출력")
    args = ap.parse_args(argv)
    report = migrate(DATA_DIR, apply=not args.check)
    print(f"mt_text={report['mt_text']} mt_style={report['mt_style']} dialect_text={report['dialect_text']} "
          f"over_honorific_text={report['over_honorific_text']} translationese_text={report['translationese_text']} "
          f"style_shift_false={report['style_shift_false']}")
    print(f"records_changed={report['records_changed']} files_changed={report['files_changed']}")
    if report["style_transitions"]:
        print("style_transitions:", report["style_transitions"])
    if report["style_shift_ids"]:
        print("style_shift->false ids:", ", ".join(report["style_shift_ids"]))
    return 0


# ===========================================================================
# 편집 표 (아래는 v1.3.1 감사에서 레코드 단위로 확정한 수정안이다)
# ===========================================================================

# ---------------------------------------------------------------------------
# 1) 멀티턴 반말 전환 / 텍스트 정리
# ---------------------------------------------------------------------------
MT_REWRITE = {
    "m0077#2": "하하, 멍하셨나 봐요. 저도 어제 두부를 사면서 콩나물을 샀어요.",  # v1.4.1 spoken 자모 정리 반영
    "m0402#2": "진짜 반가워요, 하하. 어디 가요?",  # v1.4.1 spoken 자모 정리 반영
    "m0430#2": "와 반가워!! 잘 부탁해!",
    "m0446#1": "생일 파티 토요일 저녁 어때? ㅋㅋ",
    "m0450#2": "좋아 ㅋㅋ 극장 앞이 더 찾기 쉬워.",
    "m0459#2": "토요일 경기 좋아 ㅋㅋ",
    "m0464#4": "완전 좋아 ㅋㅋ 우리 신부님 잘 부탁해!",
    "m0468#4": "좋아 ㅋㅋ 그때는 꼭 만나자!",
    "m0472#2": "좋아 ㅋㅋ 팝콘도 사 가자!",
    "m0489#3": "카페에 있어. 금방 갈게.",
    "m0506#4": "미안해.",
    "m0519#1": "라면 하나 더 사 줘, 히히.",  # v1.4.1 spoken 자모 정리 반영
    "m0533#1": "시승권 하나 나눠 줘 ㅋㅋ",
    "m0538#2": "싫어 ㅋㅋ 이건 내 노래야!",
    "m0547#1": "좋은 사람 있어! 소개해 줄까? ㅋㅋ",
    "m0551#4": "다음엔 꼭 같이 가자 ㅋㅋ",
    "m0561#3": "늦었지만 생일 축하해 ㅋㅋ",
    "m0582#2": "괜찮아 ㅋㅋ 나 우산 있어!",
    "m0603#1": "사진 완전 예쁘게 찍어줘서 고마워 ㅋㅋ",
    "m0614#2": "받았어? ㅋㅋ 오랜만에 써 봤어.",
    "m0619#2": "음치인데 열심히 불렀어 ㅋㅋ",
    "m0621#4": "좋은 결과 나오면 내가 한턱 쏠게 ㅋㅋ",
    "m0624#2": "덕분에 운동도 됐어 ㅋㅋ",
    "m0627#1": "간식 챙겨줘서 완전 고마워 ㅋㅋ",
    "m0655#3": "ㅋㅋ 그렇게 생각하니 좀 낫네!",
    "m0674#2": "빨래는 밤에 하고 놀러 가자 ㅋㅋ",
    "m0690#3": "그럼 둘 다 해 ㅋㅋ",
    "m0692#2": "난 운동화 ㅋㅋ",
    "m0701#2": "나 관심 있어 ㅋㅋ",
    "m0702#3": "다시 보기 최고야 ㅋㅋ",
    "m0819#1": "배달은 편하지만 집밥이 건강에 좋아.",
    "m0819#3": "주말에만 배달 먹기로 하자 ㅋㅋ",
    "m0822#2": "난 즉흥이 좋아 ㅋㅋ",
    "m0825#1": "팝콘은 카라멜이 최고야 ㅋㅋ",
    "m0827#2": "난 리뷰 꼼꼼히 보고 사 ㅋㅋ",
    "m0836#3": "둘 다 들어 ㅋㅋ",
    "m0841#1": "주말 영화는 오전에 봐야 사람이 적어 ㅋㅋ",
    "m0843#2": "난 핫팩이 최고야 ㅋㅋ",
    "m0847#1": "운전할 때는 신나는 노래가 최고야 ㅋㅋ",
    "m0849#4": "좋아!",
    "m0852#3": "자유형부터 배우자.",
    "m0852#4": "좋아 ㅋㅋ.",
    "m0891#2": "좋아 ㅋㅋ 밥 두 공기 먹을래!",
    "m0894#1": "주말에 집에서 영화 한 편 어때? ㅋㅋ",
    "m0895#3": "좋아 ㅋㅋ 예약해 볼게!",
    "m0898#2": "좋아 ㅋㅋ 역할 나누자!",
    "m0901#3": "좋아 ㅋㅋ 근사하게 차릴게!",
    "m0907#2": "당연히 기억하지 ㅋㅋ 저녁 준비했어!",
    "m0909#2": "완전 좋았지 ㅋㅋ 또 가고 싶어!",
    "m0912#3": "오늘 저녁은 내가 쏠게 ㅋㅋ",
    "m0915#2": "좋아 ㅋㅋ 도시락 싸 가자!",
    "m0919#3": "좋아 ㅋㅋ 예약해 둘게!",
    "m0920#2": "좋아 ㅋㅋ 가까운 바다라도 다녀오자!",
    "m0921#2": "좋아 ㅋㅋ 케이크는 내가 준비할게!",
    "m0922#4": "좋아 ㅋㅋ 아이가 좋아하겠네!",
    "m0924#4": "오늘은 좀 길게 걷자 ㅋㅋ",
    "m0926#4": "그럼 바로 들어갈게 ㅋㅋ",
    "m0953#2": "좋아 ㅋㅋ 환영이야!",
    "m0956#4": "우리끼리 맞춰 가자 ㅋㅋ",
    # casual_shy 시트 금지 어미(합니다) 혼용 정리
    "m0180#1": "선배님, 제가 올린 자료에 오류가 있어서요… 죄송해요.",
    "m0180#3": "네, 바로 수정해서 올릴게요. 고마워요.",
    "m0325#1": "팀장님, 제 실수로 오류가 생겼어요… 죄송해요.",
    "m0014#4": "죄송해요… 제가 출발 전까지 밤새 정리해 둘게요.",
    "m0040#4": "아이고, 죄송해요. 오늘 밤부터는 조용하게 할게요.",
    # 내부 혼용·문맥 정리(relabel과 함께 적용)
    "m0063#4": "그렇죠. 이름이 몽이인데 오늘도 제 자리를 훔쳐 갔어요.",
    "m0063#3": "와, 이거 완전 이불 요정이잖아요! 너무 귀여워요.",
    "m0401#2": "어, 안녕하세요! 오늘 날씨 좋죠?",
    "m0339#3": "응, 잘 먹고 있어. 용돈 조금 보내 드렸어. 맛있는 거 사 드세요.",
    "m0129#4": "오, 이 슬라이드 그래프 색이 너무 비슷해요! 바꾸면 완전 좋아질 것 같아요.",
    "m0960#3": "괜찮아요. 다음에 또 봐요.",
}

# 멀티턴 추가 relabel (친밀 관계 레코드 중 정중한 말이 자연스러운 턴 + 내부 혼용 정리 턴)
MT_RELABEL_EXTRA = {
    "m0077#2": "polite_warm",
    "m0194#2": "polite_warm",
    "m0402#2": "polite_warm",
    "m0539#2": "polite_warm",
    "m0667#2": "polite_warm",
    "m0676#1": "polite_warm",
    "m0698#3": "polite_warm",
    "m0896#3": "polite_warm",
    "m0897#3": "polite_warm",
    "m0904#2": "polite_warm",
    "m0905#3": "polite_warm",
    "m0914#3": "polite_warm",
    "m0917#4": "polite_warm",
    "m0923#4": "polite_warm",
    "m0925#4": "polite_warm",
    "m0929#2": "polite_warm",
    "m0931#2": "polite_warm",
    "m0934#1": "polite_warm",
    "m0944#2": "polite_warm",
    "m0959#4": "polite_warm",
    "m0063#3": "polite_warm",
    "m0129#4": "polite_warm",
    "m0339#3": "polite_warm",
}

# ---------------------------------------------------------------------------
# 2) dialect 전면 다듬기 (제로 사투리·호칭 충돌·교차 방언)
# ---------------------------------------------------------------------------
DIALECT_FIX = {
    # ===== dialect_jeolla: 0% 방언 / 호칭 충돌 =====
    "p0002_dialect_jeolla": "사장님, 단골이잖여. 값 좀 빼 주쇼. 많이 사 갈게여.",
    "p0012_dialect_jeolla": "얼마여? 거스름돈도 빠뜨리지 말고 챙겨 주쇼.",
    "p0017_dialect_jeolla": "아따, 번호 잘못 눌렀어요. 죄송해여.",
    "p0019_dialect_jeolla": "오늘 비 온다더라. 나갈 때 우산 챙겨 가야제.",
    "p0020_dialect_jeolla": "어르신, 여기 앉으쇼. 저는 금방 내릴게요.",
    "p0021_dialect_jeolla": "문 앞에 택배 와 있제. 혹시 모르니 챙겨 가.",
    "p0024_dialect_jeolla": "혹시 전동드릴 좀 빌려줄 수 있겠어? 금방 돌려줄 테니 걱정 말어.",
    "p0029_dialect_jeolla": "아따, 이 짐 좀 옮겨 줄 수 있겠어? 허리가 아파서 그러네.",
    "p0030_dialect_jeolla": "이 발표 자료 한번 봐 줄 수 있겠어? 내가 잘 모르겠당.",
    "p0032_dialect_jeolla": "주말에는 들어주기 어렵겠어. 그려, 양해해 줘.",
    "p0045_dialect_jeolla": "그 영화보다 이게 더 낫당. 꼭 봐라.",
    "p0046_dialect_jeolla": "창가보다 안쪽이 좋제. 편하게 앉을 수 있어.",
    "p0047_dialect_jeolla": "오늘은 많이 했당. 내일 마무리하자.",
    "p0049_dialect_jeolla": "어머니, 요즘 어떻게 지내셨어여? 나는 잘 지내고 있어.",
    "p0053_dialect_jeolla": "오늘 저녁 일곱 시에 네 명 자리 있겠어여?",
    "p0054_dialect_jeolla": "조금만 깎아 주면 바로 살게. 값이 허벌나게 세다.",
    "p0078_dialect_jeolla": "괜찮어. 그려, 양해해 줘서 고맙다. 다음부터 조심할게.",
    "p0080_dialect_jeolla": "고생 많이 했제. 내가 밥 한 끼 사 줄게.",
    "p0085_dialect_jeolla": "아이고, 마음이 얼마나 아프겠어. 그려, 내가 옆에 있어 줄게.",
    "p0094_dialect_jeolla": "장 보러 가자. 시장에 맛있는 거 많이 있당.",
    "p0095_dialect_jeolla": "아이고, 가방을 두고 내렸어? 버스 회사에 전화해 보라.",
    "p0098_dialect_jeolla": "아이고, 요금이 많이 나왔어? 한전에 말허고 확인해 보라.",
    "p0100_dialect_jeolla": "아이고, 식어서 왔어? 가게에 말허고 다시 받아라.",
    "p0101_dialect_jeolla": "예약허고 왔는데 자리가 없다니 말이 되겠어? 가서 따져 봐라.",
    "p0102_dialect_jeolla": "아이구, 차에 기스가 났어? 세차장에 말허고 보상 받아내라.",
    "p0104_dialect_jeolla": "아이고, 포장이 뜯겨 왔어? 택배사에 말허고 확인해 보라.",
    "p0105_dialect_jeolla": "금요일에 펌 예약이 되겠어여? 미용실에 전화해 봐라.",
    "p0127_dialect_jeolla": "투표라니 좋제. 나는 금요일이 좋아.",
    "p0131_dialect_jeolla": "쿠폰 두 장 같이 쓸 수 있겠어여? 고객센터에 물어봐.",
    "g0122_dialect_jeolla": "주문한 지 한 시간이 넘었는디 아직도 안 왔어요. 어디 있당가요?",
    "g0183_dialect_jeolla": "이번 달 계 모임은 25일이여요. 다들 시간 비워 두세요.",
    "g0227_dialect_jeolla": "안녕하세요, 오늘 입사했어여. 앞으로 잘 부탁드려요.",
    "g0263_dialect_jeolla": "팀장님, 휴가 잘 다녀오셨어여? 오랜만에 뵙네요.",
    "g0335_dialect_jeolla": "팀장님, 다음 주 연차 언제 쓰면 되겠어여? 미리 말씀드려요.",
    "g0443_dialect_jeolla": "혹시 이 짐 좀 같이 들어 줄 수 있겠어여? 혼자 들기 어려워서요.",
    "g0479_dialect_jeolla": "마감을 이틀만 늦춰 주실 수 있겠어여? 사정이 생겼어서요.",
    "g0551_dialect_jeolla": "아따, 오늘은 피곤해서 못 나가겠어. 다음에 한잔하자.",
    "g0587_dialect_jeolla": "그 메뉴는 다 나갔어요. 다른 거 드실라우?",
    "g0623_dialect_jeolla": "어제 약속을 깜빡했당. 정말 미안하다.",
    "g0659_dialect_jeolla": "어이구, 예약이 빠졌네여. 손님께 면목이 없어요. 바로 자리 안내해 드리겠어요.",
    "g0695_dialect_jeolla": "배달이 늦어졌어여. 정말 죄송해요. 바로 확인해 보겠어요.",
    "g0767_dialect_jeolla": "과제 도와주셔서 고맙소. 덕분에 잘 끝냈어요.",
    "g0803_dialect_jeolla": "그 상사 말은 그냥 흘려버려. 네 잘못 아니여.",
    "g0839_dialect_jeolla": "취업이 안 된다고 너무 초조해하지 말어. 기회는 온다.",
    "g0875_dialect_jeolla": "운동 시작했다니 잘했당. 꾸준히 하면 된다.",
    "g0983_dialect_jeolla": "오늘 비 온다더라. 나갈 때 우산 꼭 챙겨 가야제.",
    "g1091_dialect_jeolla": "환불금이 언제 오는지 알려 주실 수 있겠어여?",
    "g1127_dialect_jeolla": "한 시간이 넘었는데 아직도 안 왔어여. 어디 있나여?",
    "g1163_dialect_jeolla": "예약보다 삼십 분이나 늦게 들어왔어요. 뭐 하는 거여요?",
    "g1199_dialect_jeolla": "취소했는데 위약금이 전액이라니요. 다시 확인해 주쇼.",
    "g1235_dialect_jeolla": "이 음료가 주문한 게 아니여요. 다른 걸로 바꿔 주쇼.",
    "g1271_dialect_jeolla": "오늘 체험권으로 이용할 수 있겠어여? 운동 좀 해 보고 싶어서요.",
    "g1307_dialect_jeolla": "그 방식은 우려되는 면이 있당. 일정부터 다시 보자.",
    "g1343_dialect_jeolla": "그 영화보다 이게 낫당. 안 보면 후회한다.",
    "g1379_dialect_jeolla": "업무 방식을 바꿔 보자. 회의가 너무 많당.",
    "g1415_dialect_jeolla": "휴가 동안 이 업무 좀 맡아 줘라우. 내가 정리해서 넘겨 줄게.",
    "g1451_dialect_jeolla": "오늘 작업은 여기까지 했어여. 내일 마무리하겠어요.",
    "g1487_dialect_jeolla": "제 실수로 오류가 생겼어여. 죄송해요. 바로 고치겠어요.",
    "g1523_dialect_jeolla": "어머니, 요즘 어떻게 지내셨어여? 용돈 조금 보내 드렸어요.",
    "g1559_dialect_jeolla": "부모님 생신 준비하제. 내가 식당 잡을게.",
    "g1595_dialect_jeolla": "결혼기념일 저녁은 맛있는 데로 예약하제. 꼭 가자.",
    "g1631_dialect_jeolla": "회식 장소는 역 앞 고깃집으로 하제. 못 먹는 사람 있나?",
    "g1667_dialect_jeolla": "괜찮은 사람 있당. 소개해 줄게. 한번 만나 보라.",
    "g1703_dialect_jeolla": "요즘 힘들어 보인당. 무슨 일 있나? 들어 줄게.",
    "g1739_dialect_jeolla": "쿠폰이 안 먹어요. 이유가 뭐여요?",
    "g1899_dialect_jeolla": "새해 복 많이 받어라우. 올해도 잘해 보자.",
    "g2007_dialect_jeolla": "미안허여. 조금 늦을 것 같어. 기다려 줘.",
    "g2043_dialect_jeolla": "주말 약속 못 지키게 됐어. 미안허여.",
    "g2187_dialect_jeolla": "책 좀 추천해 줘라우. 요즘 읽을 게 없어.",
    "g2223_dialect_jeolla": "미안허여. 그날 일이 있어서 못 가.",
    "g2259_dialect_jeolla": "사회는 제가 잘 못 하겠어요. 다른 분한테 물어보세여.",
    "g2295_dialect_jeolla": "이사 도움은 못 가겠어. 그날 일이 있당.",
    "g2367_dialect_jeolla": "여기 앉으쇼. 내가 서 있을게.",
    "g2403_dialect_jeolla": "늦어서 미안해요. 길이 막혔어여.",
    "g2439_dialect_jeolla": "전화 못 받아서 미안해요. 일 중이었어여.",
    "g2475_dialect_jeolla": "선생님, 늦어서 미안해여. 버스가 늦게 왔어여.",
    "g2691_dialect_jeolla": "경기에서 졌어? 아쉽제. 다음엔 이기자.",
    "g2763_dialect_jeolla": "친구랑 싸웠어? 속상하겠제. 한번 화해해 봐라.",
    "g2943_dialect_jeolla": "반려동물 동반 가능한 거여요? 확인해 주쇼.",
    "g2979_dialect_jeolla": "항공권 날짜 변경 수수료가 얼마인지 알려 주시겠어여?",
    "g3015_dialect_jeolla": "세차장 대기 시간이 얼마인지 물어볼게요. 금방 되겠제?",
    "g3087_dialect_jeolla": "영화가 중간에 끊겼다니요? 이건 말이 안 되잖어요. 환불해 주쇼.",
    "g3123_dialect_jeolla": "객실이 너무 더러워요. 방 좀 바꿔 주시겠어여?",
    "g3159_dialect_jeolla": "택배가 분실됐다고여? 택배사에 말허고 빨리 찾아 봐야제.",
    "g3195_dialect_jeolla": "시력검사 예약할 수 있겠어여? 하루 잡아 주쇼.",
    "g3231_dialect_jeolla": "가스 점검 예약하고 싶어요. 금요일이 좋겠어여.",
    "g3267_dialect_jeolla": "선생님 몇 시에 오시는 거여요? 알려 주쇼.",
    "g3303_dialect_jeolla": "바비큐 이용할 수 있겠어여? 미리 알려 주쇼.",
    "g3339_dialect_jeolla": "창가 자리로 하자. 볕이 잘 들어서 좋제.",
    "g3375_dialect_jeolla": "세단이 좋제. 연비가 좋아서 나아.",
    "g3447_dialect_jeolla": "산책은 저녁이 좋제. 시원하고 좋아.",
    "g3483_dialect_jeolla": "일이 너무 많아요. 뭐부터 할지 알려 주시겠어여?",
    "g3519_dialect_jeolla": "자리 바꿀 수 있는 거여요? 총무팀에 물어보세여.",
    "g3555_dialect_jeolla": "야근하고 택시 탔는데 지원되는 거여요? 알려 주세여.",
    "g3591_dialect_jeolla": "출장 비용 정산은 총무팀에 물어보면 알려 줄 거여요.",
    "g3699_dialect_jeolla": "아이 생일 파티 준비는 나눠 하제. 나는 음식을 맡을게.",
    "g3771_dialect_jeolla": "연말 파티 하제. 다들 꼭 와.",
    "g3807_dialect_jeolla": "모임 사진 있제? 나도 보게 보내 줘.",
    "g3843_dialect_jeolla": "동호회 회원 모집한당. 관심 있으면 연락해 줘.",
    "g3879_dialect_jeolla": "이 과일 값 좀 빼 주쇼. 많이 살게요.",
    "g3915_dialect_jeolla": "교환 신청은 어떻게 하는 거여요? 알려 주쇼.",
    "g3951_dialect_jeolla": "이 물건 재고 있나여? 확인 좀 해 주쇼.",
    "g3987_dialect_jeolla": "현금영수증 발급되나여? 알려 주쇼.",
    "g4033_dialect_jeolla": "방수 페인트 있나여? 가격이랑 용량이 어떻게 되는지 알려 주세요.",
    "g4039_dialect_jeolla": "반납 시간을 두 시간만 늦출 수 있을까여? 가능한지 좀 봐 주세요.",
    "g4045_dialect_jeolla": "증명사진 배경을 흰색으로 바꿔 주실 수 있나여? 부탁드려요.",
    "g4051_dialect_jeolla": "다음 주 상담 일정을 화요일로 바꿀 수 있을까여? 확인 부탁드려요.",
    "g4069_dialect_jeolla": "우유 배송을 하루만 미뤄 주실 수 있나여? 부탁드려요.",
    "g4075_dialect_jeolla": "한 시간이 넘도록 안 오는 게 말이 되냐고요? 시방 당장 환불해 주쇼.",
    "g4081_dialect_jeolla": "두 번 빠져나간 돈인디 왜 안 돌려주는 거여요? 시방 당장 해 주쇼.",
    "g4087_dialect_jeolla": "이거 불량인 거 뻔히 보이는데 왜 안 바꿔 주시는 거여요? 당장 바꿔 주쇼.",
    "g4093_dialect_jeolla": "어제 고친 거가 하루 만에 또 나빠졌어여? 이게 말이 되나요. 다시 해 주쇼.",
    "g4099_dialect_jeolla": "밤새 소리가 그렇게 나는데 어떻게 자겠어여? 당장 좀 처리해 주세여.",
    "g4105_dialect_jeolla": "사정이 생겨서 그런디 위약금이 너무한 거 아니여요? 그냥 넘어가 주세요.",
    "g4111_dialect_jeolla": "주문한 거랑 딴 게 온디 이게 뭐여요? 당장 바꿔 주쇼.",
    "g4117_dialect_jeolla": "손님한테 그렇게 대하는 게 어디 있여요? 점장님도 할 말 있잖아요.",
    "g4123_dialect_jeolla": "보름이 지났는디 환불이 안 됐어여? 시방 언제 하려고 그러는 거여요?",
    "g4129_dialect_jeolla": "위약금이 이렇게 많이 나오는 게 말이 되여요? 근거 좀 제대로 알려 주세요.",
    "g4141_dialect_jeolla": "미안해, 갑자기 야근이 생겼당. 다음엔 꼭 내가 한턱 낼게.",
    "g4147_dialect_jeolla": "고마워여, 덕분에 이사가 훨씬 쉬웠어여. 정말 감사해여.",
    "g4171_dialect_jeolla": "다들, 다음 주 토요일 저녁 일곱 시에 그 식당에서 만나제. 꼭 나와.",
    "g4189_dialect_jeolla": "죄송한데여, 오늘은 선약이 있어서 야근이 어려울 것 같어여. 내일 일찍 할게요.",
    "g4448_dialect_jeolla": "{npc}과/와 함께 {place}으로/로 가야겠어라우.",
    "m1014#1": "받은 컵이 깨져서 왔어여. 교환해 주셔야 할 거 아니여요?",
    "m1014#3": "사진은 이미 보냈는디 왜 안 바꿔 준다는 거여요? 이거 불량이잖어요. 당장 바꿔 주쇼.",
    "m1017#1": "어제도 밤새 쿵쿵거리던디 좀 조심해 주셔야 할 거 아니여요?",
    "m1017#3": "매번 그렇게 말하는디 고쳐지질 않네요. 시방 정말 못 살겠어요.",
    "m1025#1": "주문한 치킨이 한 마리인디 반 마리만 왔어여.",
    "m1025#3": "반 마리만 보내 놓고 확인만 한다는 겨요? 당장 나머지 보내 주면 안 되겠어요?",
    "m1030#1": "방에 들어왔는디 수건이 하나도 없고 청소도 안 된 것 같아요.",
    "m1030#3": "수건만 갖다 주면 다 해결되는 겨요? 방 전체를 다시 치워야겠어요.",

    "p0095_dialect_jeolla": "아이구, 가방을 두고 내렸어? 버스 회사에 말허고 찾아 봐라.",
    "p0109_dialect_jeolla": "약 먹는 법은 약봉투에 적혀 있제. 한번 확인해 봐라.",
    "g1019_dialect_jeolla": "오늘 영업하시는여? 저녁에 들르려고.",
    "g4560_dialect_gyeongsang": "파이썬? 뱀이면 몽둥이 들고 잡아야지. 그런 거 묻지 마라 아이가.",

    # ===== dialect_gyeongsang: 0% 방언 / 호칭 충돌 =====
    "p0014_dialect_gyeongsang": "괜찮다 아이가. 별일 아니니까 신경 쓰지 마라.",
    "p0017_dialect_gyeongsang": "아이고, 번호 잘못 눌렀심더. 미안합니다.",
    "p0018_dialect_gyeongsang": "와, 이 사진 참 잘 나왔다. 분위기 있다 아이가.",
    "p0020_dialect_gyeongsang": "어르신, 여기 앉으이소. 저는 금방 내립니더.",
    "p0027_dialect_gyeongsang": "토요일 오후에 만나자. 두 시쯤이 좋겠다 아이가.",
    "p0031_dialect_gyeongsang": "미안하다 아이가. 오늘은 일이 있어서 못 간다.",
    "p0032_dialect_gyeongsang": "미안하다 아이가. 주말에는 어렵다. 일정이 있다.",
    "p0033_dialect_gyeongsang": "늦어서 미안하다 아이가. 길이 막혔다.",
    "p0034_dialect_gyeongsang": "미안하다 아이가. 내가 떨어뜨렸다.",
    "p0037_dialect_gyeongsang": "신경 쓰지 마라. 다음에 잘하면 된다 아이가. 힘내라.",
    "p0039_dialect_gyeongsang": "오늘 날씨 좋다 아이가. 이런 날은 나들이가 딱이다.",
    "p0061_dialect_gyeongsang": "토요일 저녁이 좋겠다 아이가. 다들 오래간만에 얼굴 보자.",
    "p0070_dialect_gyeongsang": "미안하다 아이가. 오늘은 내가 일이 있어서 못 돕겠다.",
    "p0071_dialect_gyeongsang": "미안하다 아이가. 오늘은 차가 없어서 못 태워 준다.",
    "p0072_dialect_gyeongsang": "미안하다 아이가. 오늘은 일이 있어서 숙제 못 봐 준다.",
    "p0073_dialect_gyeongsang": "미안하다 아이가. 주말에는 집에 일이 있어서 못 돕겠다.",
    "p0074_dialect_gyeongsang": "미안하다 아이가. 그날 일이 있어서 진행은 못 맡겠다.",
    "p0075_dialect_gyeongsang": "미안하다 아이가. 일하느라 답장이 늦었다.",
    "p0078_dialect_gyeongsang": "괜찮다 아이가. 신경 쓰지 마라. 다음부터 조심하면 된다.",
    "p0085_dialect_gyeongsang": "마음 고생 많겠다. 쪼매 신경 쓰지 마라. 시간이 다 해결해 준다.",
    "p0086_dialect_gyeongsang": "아쉽다 아이가. 신경 쓰지 마라. 다음에 잘하면 된다.",
    "p0088_dialect_gyeongsang": "걱정 마라 아이가. 수술 잘될 거다. 신경 쓰지 마라.",
    "p0123_dialect_gyeongsang": "오늘은 일이 있어서 못 봐 준다 아이가. 미안하다.",
    "p0126_dialect_gyeongsang": "집들이 선물? 휴지가 좋다 아이가. 실용적이다.",
    "p0127_dialect_gyeongsang": "회식 날짜 투표? 나는 금요일이 좋다 아이가.",
    "p0128_dialect_gyeongsang": "강남역 근처? 좋다 아이가. 다들 찾아오기 편하다.",
    "p0133_dialect_gyeongsang": "택배비는 반반이 좋다. 그라.",
    "g0174_dialect_gyeongsang": "아버지, 저 잘 있습니다. 요즘은 일이 좀 많심더.",
    "g0387_dialect_gyeongsang": "납품 기한이 다음 주 금요일이 맞습니꺼? 다시 확인해 주이소.",
    "g0495_dialect_gyeongsang": "안녕하세요, 잠깐 차를 세워 둬도 되겠습니꺼? 금방 옮기겠심더.",
    "g0531_dialect_gyeongsang": "그 가격은 어렵다 아이가. 미안하다.",
    "g0567_dialect_gyeongsang": "미안한데 이번 부탁은 내가 들어주기 어렵다 아이가.",
    "g0603_dialect_gyeongsang": "제 실수로 보고서에 오류가 생겼심더. 미안합니다. 바로 고치겠심더.",
    "g0639_dialect_gyeongsang": "바빠서 못 봤다 아이가. 미안하다. 지금이라도 답장한다.",
    "g0675_dialect_gyeongsang": "갑자기 일이 생겨서 오늘 약속 취소해야겠다 아이가. 미안하다.",
    "g0711_dialect_gyeongsang": "생일 선물 고맙다 아이가. 잘 쓰겠다.",
    "g0747_dialect_gyeongsang": "선배님, 추천해 주셔서 고맙심더. 덕분에 면접 기회 얻었심더.",
    "g0819_dialect_gyeongsang": "긴장하지 마라 아이가. 너는 준비한 만큼 잘 해낼 수 있다.",
    "g0855_dialect_gyeongsang": "수술 걱정된다고? 너무 불안해하지 마라. 잘될 기다.",
    "g0891_dialect_gyeongsang": "멀리 이사 간다니 아쉽다 아이가. 몸조심하고 잘 지내라.",
    "g0963_dialect_gyeongsang": "우리 고양이 사진 좀 보라 아이가. 완전 귀엽다.",
    "g1035_dialect_gyeongsang": "현금영수증 좀 발급해 주이소. 번호 불러 드릴게요.",
    "g1071_dialect_gyeongsang": "수강 상담 예약되나요? 이번 주말에 가 볼라는데요.",
    "g1107_dialect_gyeongsang": "받은 물건에 불량이 있습니더. 교환해 주이소.",
    "g1143_dialect_gyeongsang": "얼음 빼라 했는데 가득 왔심더. 다시 만들어 주이소.",
    "g1179_dialect_gyeongsang": "맡긴 옷에 얼룩이 그대로 있습니더. 다시 세탁해 주이소.",
    "g1215_dialect_gyeongsang": "전원이 안 들어옵니더. 수리 좀 맡겨 주이소.",
    "g1251_dialect_gyeongsang": "카드가 두 번 찍혔심더. 한 번은 취소해 주이소.",
    "g1287_dialect_gyeongsang": "이거 부산까지 며칠 걸립니꺼? 빨리 보내야 합니더.",
    "g1323_dialect_gyeongsang": "초안 잘 봤다. 몇 군데만 고치면 된다 아이가.",
    "g1431_dialect_gyeongsang": "보고서 마감이 내일입니다. 오늘 중으로 보내 주이소.",
    "g1467_dialect_gyeongsang": "미팅은 다음 주 수요일 오후로 하면 좋겠심더. 가능하십니꺼?",
    "g1539_dialect_gyeongsang": "오늘 저녁은 김치찌개 묵자. 맛있겠다.",
    "g1575_dialect_gyeongsang": "가족 여행 가자 아이가. 주말에 다녀오자.",
    "g1683_dialect_gyeongsang": "단체 사진 찍자 아이가. 한 장 찍어 달라.",
    "g1719_dialect_gyeongsang": "오늘 저녁 역 앞에서 직거래하자. 가능하십니꺼?",
    "g1755_dialect_gyeongsang": "이거 무이자 할부 되나요? 몇 개월까지 됩니꺼?",
    "g1791_dialect_gyeongsang": "영수증 잃어버렸습니더. 다시 발급해 주이소.",
    "g1826_dialect_gyeongsang": "어, 여기서 다 만나네요. 어디 편찮으셔서 오셨어예?",
    "g2114_dialect_gyeongsang": "죄송한데 이 캐리어 좀 같이 들어 줄 수 있습니꺼?",
    "g2006_dialect_gyeongsang": "미안하다 아이가. 일이 늦게 끝나서 조금 늦겠다.",
    "g2042_dialect_gyeongsang": "주말 약속 못 만나게 됐다 아이가. 미안하다.",
    "g2078_dialect_gyeongsang": "주말 약속은 오후로 하자 아이가. 오전보다 좋다.",
    "g2222_dialect_gyeongsang": "미안하다 아이가. 그날 일이 있어서 못 가겠다.",
    "g2294_dialect_gyeongsang": "이사 도움은 어렵다 아이가. 미안하다. 그날 일이 있어서 못 가.",
    "g2330_dialect_gyeongsang": "소개팅은 지금 마음이 없다 아이가. 미안하다.",
    "g2366_dialect_gyeongsang": "여기 앉으이소. 내가 서 있겠심더.",
    "g2402_dialect_gyeongsang": "늦어서 미안합니다. 도로가 꽉 막혔심더.",
    "g2438_dialect_gyeongsang": "전화를 못 받았심더. 미안합니다. 일 중이었어요.",
    "g0243_dialect_gyeongsang": "어, 니 아이가? 이게 무슨 일이고? 반갑다.",
    "g2474_dialect_gyeongsang": "아따, 선생님, 늦어서 미안합니더. 버스가 안 왔심더.",
    "g2618_dialect_gyeongsang": "선생님, 진로 상담해 주셔서 고맙심더. 단디 도움이 됐심더.",
    "g2870_dialect_gyeongsang": "카페 신메뉴라는데 맛 좋다 아이가. 한번 가 보자.",
    "g3014_dialect_gyeongsang": "세차장 대기 시간이 얼마나 됩니꺼?",
    "g3050_dialect_gyeongsang": "아따, 주문한 거랑 다른 게 왔심더. 어떻게 된 겁니꺼?",
    "g3086_dialect_gyeongsang": "상영이 중간에 끊겼다카는데 이건 아닙니더. 따져야 합니더.",
    "g3122_dialect_gyeongsang": "객실이 너무 더럽습니더. 퍼뜩 다른 방으로 바꿔 주이소.",
    "g3158_dialect_gyeongsang": "택배가 분실됐다니 말이 됩니꺼? 빨리 찾아 주이소.",
    "g3194_dialect_gyeongsang": "시력검사 예약되나요? 언제 갈 수 있습니꺼?",
    "g3230_dialect_gyeongsang": "가스 점검 예약하고 싶습니다. 금요일에 되나 확인해 주이소.",
    "g3266_dialect_gyeongsang": "선생님 몇 시에 오십니꺼? 알려 주이소.",
    "g3302_dialect_gyeongsang": "바비큐 할 수 있습니꺼? 미리 말해 주이소.",
    "g3338_dialect_gyeongsang": "창가 자리가 좋다 아이가. 볕이 잘 들어서 좋다.",
    "g3374_dialect_gyeongsang": "세단이 좋다 아이가. 승차감이 좋아서 편하다.",
    "g3410_dialect_gyeongsang": "주말 아침 운동? 좋다 아이가. 아침 공기가 좋다.",
    "g3446_dialect_gyeongsang": "산책은 저녁이 좋다 아이가. 시원하다.",
    "g3482_dialect_gyeongsang": "일이 너무 많습니다. 뭐부터 해야 됩니꺼?",
    "g3518_dialect_gyeongsang": "자리 바꿀 수 있습니꺼? 총무팀에 문의해 보이소.",
    "g3554_dialect_gyeongsang": "야근 후 택시비 지원됩니꺼? 확인해 주이소.",
    "g3590_dialect_gyeongsang": "출장 비용 정산은 어떻게 됩니꺼? 총무팀에 물어보이소.",
    "g3626_dialect_gyeongsang": "부부 여행 어디로 갈까? 제주도가 좋다 아이가.",
    "g4008_dialect_gyeongsang": "신발 사이즈가 안 맞습니더. 바꿔 줄 수 있는지 확인해 주이소.",
    "g4014_dialect_gyeongsang": "내일 예약한 거 모레로 옮길 수 있습니꺼? 되면 좋고 안 되면 말해 주이소.",
    "g4020_dialect_gyeongsang": "도시락 쉰 개 정도 되는데 견적 좀 내 주이소. 배달도 됩니꺼?",
    "g4038_dialect_gyeongsang": "차 반납 시간을 좀 늦출 수 있습니꺼? 두 시간만 더 있으면 좋겠습니더.",
    "g4050_dialect_gyeongsang": "다음 주 상담을 화요일로 옮길 수 있습니꺼? 되면 그렇게 합시다.",
    "g4056_dialect_gyeongsang": "다음 달 미팅 언제쯤 됩니꺼? 저희는 둘째 주가 편합니다.",
    "g4062_dialect_gyeongsang": "밤 열한 시 넘어 도착할 것 같은데 체크인 됩니꺼? 미리 좀 봐 주이소.",
    "g4068_dialect_gyeongsang": "우유 배송 내일 말고 모레로 좀 옮겨 줄 수 있습니꺼? 부탁드립니더.",
    "g4074_dialect_gyeongsang": "한 시간이 넘었는데 아직도 안 왔습니꺼? 이게 장난칩니꺼? 당장 환불해 주이소.",
    "g4080_dialect_gyeongsang": "두 번 결제된 거 아닙니꺼? 왜 환불을 안 해 주시는 겁니꺼? 당장 처리해 주이소.",
    "g4086_dialect_gyeongsang": "불량품을 왜 안 바꿔 주십니꺼? 눈에 보이는데 이게 말이 됩니꺼? 당장 바꿔 주이소.",
    "g4092_dialect_gyeongsang": "어제 수리한 게 하루 만에 또 고장이 났습니꺼? 이게 수리를 한 겁니꺼? 다시 해 주이소.",
    "g4098_dialect_gyeongsang": "밤새 쿵쿵거리는데 누가 잠을 자겠습니꺼? 당장 좀 해 주이소.",
    "g4104_dialect_gyeongsang": "갑자기 사정이 생겼는데 무슨 위약금이 그렇게 많습니꺼? 말이 안 되지 않습니꺼.",
    "g4110_dialect_gyeongsang": "제가 주문한 거랑 전혀 다른 게 왔는데 이게 뭡니꺼? 당장 바꿔 놓이소.",
    "g4116_dialect_gyeongsang": "손님한테 그렇게 말하는 게 어디 있습니꺼? 당장 사람 바꿔 주이소.",
    "g4122_dialect_gyeongsang": "보름이나 지났는데 아직도 환불이 안 됐습니꺼? 이게 말이 됩니꺼? 오늘 해 놓이소.",
    "g4128_dialect_gyeongsang": "해지한다고 위약금을 이렇게 물리면 이게 도둑놈이지요! 근거 좀 대 보이소.",
    "g4134_dialect_gyeongsang": "그 자리는 내 자리다 아이가. 오늘만이라도 비워 달라니? 안 된다.",
    "g4140_dialect_gyeongsang": "미안하다, 갑자기 야근이 생겼다. 다음에는 내가 꼭 한턱 낸다 아이가.",
    "g4164_dialect_gyeongsang": "역 앞 카페가 자리도 넓고 조용하다 아이가. 거기서 만나자.",
    "g4188_dialect_gyeongsang": "죄송합니다만 오늘은 선약이 있어서 먼저 가봐야 합니다. 내일 일찍 와서 하겠심더.",
    "g4194_dialect_gyeongsang": "자료 잘 봤습니다. 흐름은 좋은데 마지막 장 숫자만 다시 봐 주이소.",
    "g4318_dialect_gyeongsang": "아따, 일이 영 꼬였네.",
    "g4319_dialect_gyeongsang": "됐다 아이가.",
    "g4320_dialect_gyeongsang": "그라.",
    "g4445_dialect_gyeongsang": "<b>{item}</b>은/는 내가 챙겨 둘게. {place}으로/로 퍼뜩 가자.",
    "m0406#1": "어, 아침부터 나오셨습니꺼? 반갑습니다.",
    "m1022#3": "약속이 있다카는데 그걸 무시하시면 어떡하십니꺼? 이건 좀 아니지 않습니꺼.",
    "m1028#3": "사진은 아까 보냈는데 확인만 계속 하지 말고 바꿔 줄 수 있습니꺼?",

    # ===== dialect_gangwon / jeju / chungcheong 소수 =====
    "g1279_dialect_gangwon": "내일 오전 열 시 예약이 맞겠지요? 확인해 주시우.",
    "g1315_dialect_gangwon": "그 가격이면 다른 것도 비교해 봐라. 나쁘지 않우.",
    "g4329_dialect_gangwon": "뭐우?",
    "g4331_dialect_gangwon": "몰라우.",
    "g4453_dialect_gangwon": "{player}은/는 어디 가시우? {item}을/를 챙겨 가시우.",
    "g4454_dialect_gangwon": "{npc}과/와 같이 {place}으로/로 가시지우.",
    "g4455_dialect_gangwon": "<color=red>{gold}</color>이/가 모자라우. {item}을/를 팔아 보시우.",
    "g4572_dialect_gangwon": "내비게이션? 길은 이정표 보면 되지, 그런 거 필요 없시우.",
    "g4573_dialect_gangwon": "지피에스? 위성이 알려 준다는데 난 그런 거 몰라우.",
    "g4574_dialect_gangwon": "드론? 하늘에 날아다니는 벌레 같은 거요? 몰라우.",
    "g4575_dialect_gangwon": "전기차? 콘센트에 꽂는 차라니. 그런 건 나는 어려우.",
    "g4452_dialect_chungcheong": "<color=#ffd700>{gold}</color>은/는 얼마나 남았는지 {npc}에게 물어보셔유.",
    "g4016_dialect_chungcheong": "안녕하세요유, 내일 예약을 모레로 바꿀 수 있는지 문의드려유.",
    "g4148_dialect_chungcheong": "고맙습니다유, 덕분에 이사가 수월했어유. 감사드려유.",
    "g4190_dialect_chungcheong": "죄송합니다유, 오늘은 약속이 있어서 야근이 어려워유. 내일 일찍 할게유.",
    "m1012#1": "안녕하세요유, 사과 한 상자 견적 좀 알려 주셔유.",
}

# ---------------------------------------------------------------------------
# 3) 사물 존칭 / 번역투
# ---------------------------------------------------------------------------
OVER_HONORIFIC_FIX = {
    "m0279#3": "확인하셨나요? 한 건만 남기고 취소 부탁드려요.",
}
TRANSLATIONESE_FIX = {
    "p0007_sports_caster": "자, 지금 힘겨운 시간을 보내는 이가 있습니다! 잠시 숨을 고르십시오! 너무 힘들면 쉬어도 됩니다! 잘하고 있습니다! 곁에서 끝까지 함께 응원합니다!",
}


RELABEL_TARGETS: dict[str, str] = {
    "m0016#3": "polite_neutral",
    "m0026#3": "polite_warm",
    "m0034#3": "polite_neutral",
    "m0037#3": "polite_neutral",
    "m0039#1": "polite_warm",
    "m0040#2": "polite_warm",
    "m0040#3": "polite_warm",
    "m0041#3": "polite_neutral",
    "m0042#3": "polite_neutral",
    "m0049#3": "formal_soft",
    "m0056#2": "polite_warm",
    "m0058#1": "polite_neutral",
    "m0058#3": "polite_neutral",
    "m0063#1": "polite_warm",
    "m0063#4": "polite_warm",
    "m0064#1": "polite_warm",
    "m0064#2": "polite_warm",
    "m0064#4": "polite_warm",
    "m0065#2": "polite_warm",
    "m0067#2": "polite_warm",
    "m0072#2": "polite_warm",
    "m0082#2": "polite_warm",
    "m0089#1": "polite_warm",
    "m0089#2": "polite_warm",
    "m0091#1": "polite_warm",
    "m0091#3": "polite_warm",
    "m0092#2": "polite_neutral",
    "m0094#2": "polite_warm",
    "m0097#1": "polite_warm",
    "m0100#2": "polite_neutral",
    "m0101#2": "polite_warm",
    "m0104#2": "polite_warm",
    "m0106#3": "polite_neutral",
    "m0119#2": "polite_neutral",
    "m0120#2": "polite_warm",
    "m0124#3": "polite_warm",
    "m0125#3": "polite_warm",
    "m0128#3": "polite_warm",
    "m0132#2": "polite_warm",
    "m0133#2": "polite_warm",
    "m0148#4": "polite_warm",
    "m0152#1": "polite_neutral",
    "m0152#2": "polite_neutral",
    "m0152#3": "polite_neutral",
    "m0160#2": "polite_warm",
    "m0171#2": "polite_warm",
    "m0171#4": "polite_warm",
    "m0174#2": "polite_warm",
    "m0175#2": "polite_neutral",
    "m0179#2": "polite_warm",
    "m0181#2": "polite_neutral",
    "m0182#2": "polite_warm",
    "m0183#2": "polite_warm",
    "m0187#2": "polite_warm",
    "m0197#2": "polite_warm",
    "m0198#2": "polite_warm",
    "m0202#2": "polite_warm",
    "m0203#3": "polite_warm",
    "m0206#2": "polite_neutral",
    "m0211#3": "polite_warm",
    "m0214#3": "polite_warm",
    "m0216#2": "polite_neutral",
    "m0217#1": "polite_warm",
    "m0217#2": "polite_warm",
    "m0222#1": "polite_warm",
    "m0222#3": "polite_warm",
    "m0224#3": "polite_warm",
    "m0227#3": "polite_warm",
    "m0230#2": "polite_warm",
    "m0232#3": "polite_neutral",
    "m0234#3": "polite_neutral",
    "m0235#3": "polite_neutral",
    "m0237#3": "polite_neutral",
    "m0244#3": "polite_neutral",
    "m0246#3": "polite_neutral",
    "m0248#3": "polite_neutral",
    "m0252#3": "polite_neutral",
    "m0253#3": "polite_neutral",
    "m0255#3": "polite_neutral",
    "m0256#3": "polite_neutral",
    "m0257#2": "polite_neutral",
    "m0257#3": "polite_neutral",
    "m0258#3": "polite_neutral",
    "m0259#3": "polite_neutral",
    "m0261#3": "polite_neutral",
    "m0263#3": "polite_neutral",
    "m0264#3": "polite_neutral",
    "m0267#3": "polite_neutral",
    "m0274#3": "polite_neutral",
    "m0275#3": "polite_neutral",
    "m0278#3": "polite_neutral",
    "m0288#3": "polite_neutral",
    "m0294#2": "polite_warm",
    "m0305#2": "polite_warm",
    "m0310#2": "polite_warm",
    "m0319#2": "polite_warm",
    "m0339#1": "polite_warm",
    "m0339#3": "polite_warm",
    "m0349#1": "polite_warm",
    "m0349#3": "polite_warm",
    "m0353#2": "polite_warm",
    "m0359#2": "polite_warm",
    "m0361#2": "polite_warm",
    "m0361#4": "polite_warm",
    "m0362#2": "polite_warm",
    "m0362#4": "polite_warm",
    "m0379#2": "polite_warm",
    "m0380#1": "polite_neutral",
    "m0380#2": "polite_neutral",
    "m0380#3": "polite_neutral",
    "m0380#4": "polite_neutral",
    "m0381#2": "polite_warm",
    "m0381#4": "polite_warm",
    "m0382#2": "polite_warm",
    "m0382#4": "polite_warm",
    "m0383#3": "polite_neutral",
    "m0384#3": "polite_neutral",
    "m0385#3": "polite_neutral",
    "m0388#2": "polite_neutral",
    "m0388#3": "polite_neutral",
    "m0391#1": "polite_neutral",
    "m0391#2": "polite_neutral",
    "m0391#3": "polite_neutral",
    "m0393#2": "polite_neutral",
    "m0393#3": "polite_neutral",
    "m0394#3": "polite_neutral",
    "m0397#1": "polite_neutral",
    "m0398#1": "polite_warm",
    "m0400#1": "polite_warm",
    "m0401#2": "polite_neutral",
    "m0407#2": "polite_warm",
    "m0410#2": "polite_neutral",
    "m0416#1": "polite_neutral",
    "m0419#3": "polite_warm",
    "m0429#3": "polite_neutral",
    "m0431#1": "polite_warm",
    "m0432#4": "polite_warm",
    "m0434#3": "polite_warm",
    "m0438#3": "polite_warm",
    "m0441#1": "polite_neutral",
    "m0449#2": "polite_neutral",
    "m0449#3": "polite_neutral",
    "m0465#3": "polite_warm",
    "m0466#4": "polite_warm",
    "m0470#3": "polite_warm",
    "m0486#3": "polite_neutral",
    "m0501#1": "polite_warm",
    "m0511#1": "polite_warm",
    "m0511#3": "polite_warm",
    "m0522#2": "polite_warm",
    "m0534#3": "polite_warm",
    "m0541#3": "polite_warm",
    "m0543#2": "polite_warm",
    "m0549#4": "polite_warm",
    "m0565#2": "polite_warm",
    "m0581#3": "polite_neutral",
    "m0584#2": "polite_warm",
    "m0584#4": "polite_warm",
    "m0598#3": "polite_warm",
    "m0609#3": "polite_warm",
    "m0617#3": "polite_warm",
    "m0618#3": "polite_warm",
    "m0626#4": "polite_warm",
    "m0645#3": "polite_warm",
    "m0666#1": "polite_warm",
    "m0673#3": "polite_warm",
    "m0699#4": "polite_warm",
    "m0704#1": "polite_neutral",
    "m0713#3": "polite_neutral",
    "m0718#1": "polite_neutral",
    "m0740#4": "polite_warm",
    "m0742#1": "polite_neutral",
    "m0745#1": "polite_neutral",
    "m0746#3": "polite_warm",
    "m0748#1": "polite_warm",
    "m0749#3": "polite_neutral",
    "m0750#3": "polite_warm",
    "m0752#1": "polite_warm",
    "m0754#3": "polite_neutral",
    "m0756#1": "polite_neutral",
    "m0756#3": "polite_neutral",
    "m0760#1": "polite_warm",
    "m0761#3": "polite_neutral",
    "m0763#1": "polite_neutral",
    "m0764#3": "polite_warm",
    "m0766#3": "polite_warm",
    "m0767#1": "polite_warm",
    "m0769#1": "polite_warm",
    "m0770#3": "polite_warm",
    "m0771#3": "polite_neutral",
    "m0773#1": "polite_warm",
    "m0774#3": "polite_warm",
    "m0776#3": "polite_warm",
    "m0782#1": "polite_neutral",
    "m0786#1": "polite_warm",
    "m0789#1": "polite_neutral",
    "m0793#1": "polite_neutral",
    "m0793#3": "polite_neutral",
    "m0795#1": "polite_warm",
    "m0797#1": "polite_neutral",
    "m0800#1": "polite_neutral",
    "m0811#1": "polite_warm",
    "m0816#2": "polite_warm",
    "m0834#3": "polite_warm",
    "m0838#3": "polite_warm",
    "m0845#3": "polite_warm",
    "m0848#4": "polite_neutral",
    "m0867#2": "polite_warm",
    "m0870#2": "polite_warm",
    "m0876#3": "polite_warm",
    "m0877#4": "polite_warm",
    "m0882#4": "polite_warm",
    "m0927#2": "polite_warm",
    "m0930#2": "polite_warm",
    "m0932#2": "polite_neutral",
    "m0933#3": "polite_warm",
    "m0935#2": "polite_warm",
    "m0935#3": "polite_warm",
    "m0940#2": "polite_warm",
    "m0942#2": "polite_warm",
    "m0943#3": "polite_warm",
    "m0948#2": "polite_warm",
    "m0951#2": "polite_warm",
    "m0952#2": "polite_warm",
    "m0954#4": "polite_warm",
    "m0955#2": "polite_warm",
    "m0955#4": "polite_warm",
    "m0957#4": "polite_warm",
    "m0958#2": "polite_warm",
    "m0960#4": "polite_warm",
    "m0963#2": "polite_warm",
    "m0963#4": "polite_warm",
    "m0965#1": "polite_warm",
    "m0967#1": "polite_neutral",
    "m0969#1": "polite_warm",
    "m0970#1": "polite_warm",
    "m0970#3": "polite_warm",
    "m0972#3": "polite_neutral",
    "m0973#3": "polite_warm",
    "m0974#2": "polite_warm",
    "m0976#1": "polite_neutral",
    "m0976#3": "polite_neutral",
    "m0978#2": "polite_warm",
    "m0979#1": "polite_warm",
    "m0981#1": "polite_neutral",
    "m0982#3": "polite_warm",
    "m0983#2": "polite_warm",
    "m0985#1": "polite_warm",
    "m0986#1": "polite_warm",
    "m0988#1": "polite_warm",
    "m0989#1": "polite_warm",
    "m0990#2": "polite_warm",
    "m0992#1": "polite_warm",
    "m0993#1": "polite_warm",
    "m0993#4": "polite_warm",
    "m0994#3": "polite_warm",
    "m0996#1": "polite_warm",
    "m0997#4": "polite_warm",
    "m0998#1": "polite_warm",
    "m1000#1": "polite_warm",
    "m1019#3": "polite_warm",
    "m1021#1": "polite_neutral",
    "m1027#3": "polite_neutral",
    "m1029#3": "polite_neutral",
    "m1032#3": "polite_neutral",
    "m1035#3": "polite_warm",
    "m1037#3": "polite_warm",
    "m1040#3": "polite_neutral",
}


if __name__ == "__main__":
    raise SystemExit(main())
