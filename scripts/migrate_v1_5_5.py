#!/usr/bin/env python3
"""ko-maltu-db v1.5.5 마이그레이션: Cycle 4 — 생성형 응대자 화법 전수 정리 · avoid_examples 반복 가족/첫 글자 정비 · Track C/F 미세 교정.

레코드 수(10,866건)·데이터 JSONL 39개·캐릭터 시트 100종·provenance(human 108 / synthetic_edited 10,758)는
그대로 둔 채 레코드 단위로 다듬는다.

- GEN_TEXT_FIX: Track B 생성형(ask/요청 상황)에서 화자가 응대자·조언자·제3자 안내자로 뒤집힌
  레코드 1xx건을 화자(요청·문의·항의하는 쪽) 입장으로 교정. v1.5.4 감사 기준선의 응대자 화법
  68건/43그룹과 같은 그룹의 질문형·미탐지 반전(예: 충전기 대여 8건 전원 반전, 시청 길 안내 6건,
  반려동물·카드 정지·세탁 변색·피부과·사무실 자리·인수인계·출장 정산 등)을 함께 정리.
- TURN_FIX: Track C m0952(3턴 연속 '저는 …' 시작)·m0660(3턴 연속 '많이 …' 시작)의 턴 시작어 반복을
  자연스럽게 분산.
- RESPONSE_FIX: Track F out_of_world·persona_break 40건 재판독 결과 교정 필요 0건(빈 표 유지).
- AVOID_FAMILY_REPLACE: avoid↔gold 0.9+ 근접쌍 중 `-들` 삽입(deul) 356쌍·'진행' 삽입(jinhaeng) 342쌍
  같은 반복 가족을 약 1/3만 남기고(해시 결정적 유지), 나머지는 레코드 category 기반의
  번역투·상투적 AI 화법 회피 예시로 교체(20,476건 전량 고유 유지).
- AVOID_START_REBALANCE: DPO rejected 첫 글자 `주` 쏠림 완화 — '주말에/주말에는/주말 '로 시작하는
  avoid_examples를 '이번·다음·지난 주말, 토요일, 일요일, 쉬는 날, 휴일' 변주로 분산.

사용:
    python3 scripts/migrate_v1_5_5.py --check
    python3 scripts/migrate_v1_5_5.py
"""

from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import sys
import csv
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import validate as _V  # noqa: E402

DATA_DIR = ROOT / "data"
EVAL_DIR = ROOT / "eval"

# human 승인 108건 중 v1.5.5에서 응대자 화법을 교정하는 레코드(검수 시트·골든 스냅샷 동기화 대상)
HUMAN_TEXT_FIX: frozenset[str] = frozenset({"g3943_elder_grandma"})
REVIEW_NOTES_V155: dict[str, str] = {
    "g3943_elder_grandma": (
        "v1.5.5 응대자 화법 수정: 계좌이체 입금 확인을 부탁하는 상황인데 화자가 조언자·응대자 말투"
        "('~기다려 보렵')로 뒤집혀 있어 화자가 입금 확인을 부탁하는 말투로 교정"
        " (human_kimjaehyeon 승인 원문 유지 후 화자 방향만 수정)"
    ),
}

# Track B 생성형 응대자 화법 → 화자 입장 교정 (record_id → text)
GEN_TEXT_FIX: dict[str, str] = {
    # 친구와 주말에 만날 날짜
    "g0309_customer_support": "주말에 만나는 날짜를 맞춰 볼게요. 토요일과 일요일 중 언제가 편하세요?",
    # 부모님 선물 추천 (친구에게 묻기)
    "g0467_market_merchant": "부모님 선물로 뭐가 좋을까요? 시장에 좋은 게 많던데 같이 골라 줘요.",
    "g0471_taxi_driver": "부모님 선물로 뭐가 좋을까요? 승객들이 따뜻한 목도리가 인기라던데, 뭐가 나을지 알려 주세요.",
    # 오전 병원 예약을 오후로
    "g1966_taxi_driver": "오전 병원 예약을 오후로 옮길 수 있는지 알려 주세요. 사정이 생겼어요.",
    # 병원 정기검진 예약 재확인
    "g2030_empathy_care": "내일 검진 예약 시간이 맞는지 미리 확인하고 싶어요. 확인해 주실 수 있을까요?",
    # 다음 주 출장 일정 조율 (상사에게)
    "g2035_elder_grandma": "다음 주 출장 일정이 겹쳐서 어떻게 조율할지 고민이란다. 팀장님, 일정 좀 조율해 주겠니?",
    "g2036_elder_grandpa": "다음 주 출장 일정이 겹치구먼. 팀장님과 일정을 조율해 주게.",
    "g2038_taxi_driver": "사장님, 다음 주 출장 일정이 겹치는데 조율 좀 해 주실 수 있어요? 공항 가는 날도 겹쳐요.",
    "g2039_parttime_clerk": "사장님, 다음 주 출장 일정이 겹쳐서요. 일정 조율 좀 도와주세요.",
    "g2040_boss_oldschool": "팀장님, 다음 주 출장 일정이 겹친다. 우선순위를 정해서 조율해 주게.",
    # 예약금 환불 규정
    "g2071_elder_grandma": "어머, 예약금 환불이 가능한지 궁금하구나. 좀 알려 주겠니?",
    "g2072_elder_grandpa": "예약금 환불 규정이 어떻게 되는지 알겠나?",
    # 길을 잃어 시청 가는 길 묻기 (8건 중 6건이 길을 알려주는 응대자 반전)
    "g2107_elder_grandma": "어머, 시청으로 가는 길을 좀 알려 주실 수 있겠어요? 길을 잃어서 한참 헤매고 있단다.",
    "g2108_elder_grandpa": "길을 잃었구먼. 시청으로 가는 길이 이쪽이 맞나?",
    "g2109_market_merchant": "아이고, 시청에 가는 길 좀 알려 주세요. 이 앞 골목으로 쭉 들어가면 되나요?",
    "g2110_taxi_driver": "시청까지 가려는데 이 길로 쭉 가면 되나요? 사거리에서 어느 쪽으로 가야 하는지 알려 주세요.",
    "g2111_parttime_clerk": "저기요, 시청에 가는 길을 알려 주세요. 이 앞 편의점 지나서 왼쪽으로 가면 되나요?",
    "g2112_boss_oldschool": "여보게, 자네 시청이 어디쯤 있는지 아나? 이 길로 쭉 가면 큰길이 나오는가?",
    # 배터리가 다 돼서 동료에게 충전기 빌려 달라 부탁 (8건 전원 반전)
    "g2145_market_merchant": "아이고, 미안한데요, 혹시 충전기 좀 빌려 주실 수 있어요? 배터리가 다 돼서요.",
    "g2146_taxi_driver": "혹시 충전기 좀 빌려 주세요. 핸드폰 배터리가 다 돼서요.",
    "g2147_parttime_clerk": "어머, 혹시 충전기 좀 빌려 주실 수 있어요? 배터리가 다 돼서요.",
    "g2148_boss_oldschool": "야, 나 배터리가 다 돼서 그런데, 충전기 좀 빌려 줘라.",
    "g2149_teen_casual": "혹시 충전기 좀 빌려 주실 수 있어요? ㅠ 배터리가 완전 다 됐어요!",
    "g2150_dialect_gyeongsang": "배터리가 다 됐는데 충전기 좀 빌려 줄 수 있나?",
    "g2151_dialect_jeolla": "배터리가 다 돼서 그런디, 충전기 좀 빌려 줄 수 있겠어?",
    "g2152_dialect_chungcheong": "배터리가 다 돼유. 충전기 좀 빌려 주시유.",
    # 시간이 없어 동료에게 택배 부치기 부탁
    "g2182_taxi_driver": "미안한데 이 소포 좀 대신 부쳐 주실 수 있어요? 오늘 안에 편의점에 맡겨야 해서요.",
    # 벽시계 걸기 도움 부탁
    "g2215_elder_grandma": "이웃에 사는 사람인데, 벽에 시계 좀 걸어 줄 수 있겠니? 혼자서는 힘들단다.",
    "g2216_elder_grandpa": "잠깐 시간 좀 내 주겠나? 벽에 시계를 걸어야 하는데 손이 모자라구먼.",
    # 주차장 요금 문의
    "g2935_elder_grandma": "어머, 여기 주차 요금이 얼마인지 알려 주겠니? 잠깐 차를 대려고 한단다.",
    "g2936_elder_grandpa": "여기 주차 요금이 얼마인지 알겠나? 잠깐 차를 세우려고 하는데 말이야.",
    # 식당 반려동물 동반 가능 여부
    "g2937_market_merchant": "식당에 반려동물 데리고 가도 되는지 아세요? 미리 확인해 주세요.",
    "g2938_taxi_driver": "식당에 강아지랑 같이 가도 되는지 아세요? 미리 말해야 하는지 궁금해요.",
    "g2939_parttime_clerk": "저기요, 식당에 반려동물 데리고 가도 되나요? 미리 알려 주세요.",
    "g2940_boss_oldschool": "여보게, 식당에 강아지 데리고 가도 되나, 자네? 미리 확인해 봐라.",
    # 환불 가능 기간 문의
    "g2950_sports_caster": "환불 가능 기간이 언제까지인지 확인 요청입니다! 알려 주시겠습니까!",
    "g2951_developer_slang": "환불 가능 기간이 언제까지인지 확인 부탁드립니다. 결제 로그는 제가 가지고 있어요.",
    "g2952_office_meme": "환불 가능 기간이 언제까지인지 아세요? ㅋㅋ 영수증도 챙겨 놨어요.",
    # 버스 막차 시간 문의
    "g2966_empathy_care": "막차를 놓치면 곤란해서요. 이 버스 막차가 몇 시인지 확인해 주실 수 있을까요?",
    "g2967_witty_deadpan": "막차 시간이 제 기억 속에서 증발했습니다. 몇 시인지 알려 주시겠습니까?",
    # 도서관 열람실 이용 시간
    "g2971_elder_grandma": "어머, 도서관 열람실이 몇 시까지 하는지 좀 알려 주겠니? 밤늦게까지 공부하려고 한단다.",
    "g2972_elder_grandpa": "여보게, 도서관 열람실이 몇 시까지 여는지 알겠나? 저녁에 갈까 하네.",
    "g2973_market_merchant": "도서관 열람실이 몇 시까지 여는지 아세요? 저녁에 좀 가 보려고요.",
    "g2974_taxi_driver": "도서관 열람실이 몇 시까지 여는지 어디서 확인해야 해요?",
    "g2975_parttime_clerk": "저기요, 도서관 열람실이 몇 시까지 여는지 좀 알려 주세요.",
    "g2976_boss_oldschool": "여보게, 도서관 열람실이 몇 시까지 하는지 아나? 문 닫는 시간을 좀 알아봐 주게.",
    # 카페 단체석 예약 가능 여부
    "g3007_elder_grandma": "어머, 카페 단체석을 예약하고 싶은데 가능한지 좀 알려 주겠니? 토요일 오후에 여덟 명이 모인단다.",
    "g3008_elder_grandpa": "토요일 오후에 카페 단체석을 예약할 수 있는지 알겠나? 여덟 명이 가려고 하네.",
    # 세차장 대기 시간 문의
    "g3009_market_merchant": "세차장 대기 시간이 얼마나 되는지 아세요? 지금 가면 기다려야 할까요?",
    "g3010_taxi_driver": "세차장 대기 시간이 얼마나 되는지 아세요? 지금 가도 되나 해서요.",
    "g3011_parttime_clerk": "저기요, 세차장 대기 시간이 얼마나 되는지 알려 주세요. 지금 가면 금방 되나요?",
    "g3012_boss_oldschool": "세차장 대기 시간이 얼마나 되는지 좀 알려 다오. 지금 가면 기다려야 하나?",
    # 통학버스 노선 문의
    "g3022_sports_caster": "통학버스 노선이 어디까지 가는지 궁금합니다! 정류장 확인 요청이 시작됩니다!",
    "g3023_developer_slang": "통학버스 노선이 어디까지 가는지 학교 앱 API에서 확인할 수 있나요?",
    "g3024_office_meme": "통학버스 노선이 어디까지 가는지 아세요? ㅋㅋ 저도 궁금하네요.",
    # 분실한 카드 정지
    "g3043_elder_grandma": "어머, 내가 카드를 잃어버렸어. 지금 바로 정지해 줄 수 있겠니?",
    "g3044_elder_grandpa": "카드를 잃어버렸구먼. 지금 바로 정지할 수 있나?",
    "g3045_market_merchant": "아이고, 카드를 잃어버렸어요. 지금 바로 정지해 주세요.",
    "g3046_taxi_driver": "카드를 잃어버렸습니다. 지금 바로 정지할 수 있어요?",
    "g3047_parttime_clerk": "어머, 제가 카드를 잃어버렸어요. 지금 바로 정지해 주세요.",
    "g3048_boss_oldschool": "야, 내 카드를 잃어버렸다. 지금 바로 정지 좀 해 줘라.",
    # 미용실 시술 불만
    "g3074_empathy_care": "머리가 마음에 안 들어서요. 정말 속상하네요. 다시 손봐 주실 수 있을까요?",
    "g3075_witty_deadpan": "거울이 오늘따라 무뚝뚝합니다. 재시술을 요청하고 싶습니다.",
    "g3077_historical_gentle": "시술이 마음에 들지 않소. 다시 손봐 주시겠소?",
    "g3079_elder_grandma": "저기, 머리가 마음에 안 드는데 다시 좀 손봐 줄 수 있겠니?",
    "g3080_elder_grandpa": "머리가 마음에 안 들구먼. 다시 손봐 줄 수 있나?",
    # 영화 상영 중단 항의
    "g3081_market_merchant": "영화가 중간에 끊겼어요. 이게 무슨 일이에요? 바로 환불해 주세요.",
    "g3082_taxi_driver": "영화가 중간에 끊겼는데 환불 좀 해 주세요. 직원 불러 주세요.",
    "g3083_parttime_clerk": "잠깐만요, 영화가 중간에 끊겼어요. 바로 환불해 주세요.",
    "g3084_boss_oldschool": "음, 영화가 중간에 끊기다니 말이 안 된다. 환불해라.",
    # 구독 자동결제 항의
    "g3142_senior_warm": "구독 서비스가 자동으로 결제됐어요. 취소했는데 환불해 주세요.",
    # 세탁 변색 항의
    "g3146_empathy_care": "세탁 맡긴 아끼는 옷이 변색돼서 정말 속상하네요. 어떻게 보상해 주실 수 있을까요?",
    "g3149_historical_gentle": "세탁 맡긴 옷이 변색돼서 왔소. 어떻게 보상해 주시겠소?",
    "g3151_elder_grandma": "어머, 세탁 맡긴 옷이 변색돼서 돌아왔구나. 보상해 주실 수 있겠니?",
    "g3152_elder_grandpa": "옷이 변색돼서 돌아왔구먼. 보상해 줄 수 있나?",
    # 택배 분실 항의
    "g3154_taxi_driver": "택배가 분실됐는데 어떻게 된 건지 알려 주세요. 조사 좀 해 주셔야겠어요.",
    "g3156_boss_oldschool": "참, 내 택배가 분실됐다. 지금 바로 조사해 줘라. 기록부터 남겨라.",
    "g3157_teen_casual": "헐, 제 택배가 분실됐어요 ㅠ 완전 황당하네요! 빨리 조사해 주세요!",
    "g3159_dialect_jeolla": "아이고, 내 택배가 분실됐어요. 빨리 찾아 주쇼.",
    "g3160_dialect_chungcheong": "아이고, 제 택배가 분실됐어유. 빨리 찾아 주시유.",
    # 중고거래 사기 항의
    "g3167_developer_slang": "중고거래에서 물건을 못 받았어요. 판매자 신고 이슈 접수 좀 부탁드립니다. 로그도 캡처해 뒀어요.",
    "g3168_office_meme": "중고거래 사기 당했어요 ㅋㅋㅋ 너무 황당하네요. 플랫폼에 바로 신고해 주세요!",
    # 수선 옷 망가짐 항의
    "g3179_senior_blunt": "수선 맡긴 옷이 망가졌다. 어서 보상해 줘라.",
    "g3182_empathy_care": "수선 맡긴 옷이 망가져서 돌아왔어요. 정말 속상하네요. 보상해 주실 수 있을까요?",
    "g3183_witty_deadpan": "수선이 수리를 넘어 재창조를 했습니다. 보상을 요청하고 싶습니다.",
    # 수영장 강습 예약
    "g3187_elder_grandma": "어머, 수영 강습을 예약하고 싶은데 지금 접수되는지 알려 주겠니?",
    "g3188_elder_grandpa": "수영 강습을 예약할 수 있는지 알겠나? 지금 접수 중인가?",
    "g3189_market_merchant": "수영 강습을 예약하고 싶은데 지금 접수 가능한지 아세요?",
    "g3190_taxi_driver": "수영장 강습을 예약하려고 하는데 지금 접수 가능한지 어디에 물어봐야 해요?",
    "g3191_parttime_clerk": "저기요, 수영 강습을 예약할 수 있는지 알려 주세요. 지금 접수되나요?",
    # 재활의학과 진료 예약
    "g3223_elder_grandma": "허리가 아파서 그런데 재활의학과 진료 예약이 가능한지 알려 주겠니?",
    "g3224_elder_grandpa": "재활의학과 진료를 예약할 수 있는지 알겠나?",
    # 피부과 상담 예약
    "g3259_elder_grandma": "어머, 피부과 상담 예약을 하고 싶은데 지금 예약되는지 알려 주겠니?",
    "g3260_elder_grandpa": "피부과 상담 예약이 가능한지 알겠나?",
    "g3261_market_merchant": "피부과 상담 예약이 가능한지 아세요? 오늘 예약하려고요.",
    "g3262_taxi_driver": "피부과 상담 예약을 하려는데 전화로 접수하면 되는지 어디에 물어봐야 해요?",
    "g3263_parttime_clerk": "저기요, 피부과 상담 예약을 하고 싶은데 오늘 예약 가능한지 알려 주세요.",
    "g3264_boss_oldschool": "여보게, 피부과 상담 예약을 하고 싶은데 오늘 예약이 되나? 접수 좀 해 주게.",
    # 택배 방문 예정 시간
    "g3295_elder_grandma": "오늘 택배가 오기로 했는데 몇 시쯤 오는지 알려 주겠니?",
    "g3296_elder_grandpa": "오늘 오는 택배가 몇 시쯤 오는지 알겠나?",
    # 펜션 바비큐 시설
    "g3297_market_merchant": "펜션 바비큐 시설을 이용할 수 있는지 아세요? 숯이랑 그릴이 있는지 궁금해요.",
    "g3298_taxi_driver": "펜션 바비큐 시설을 이용할 수 있는지 여쭤보려고요. 어디에 물어봐야 해요?",
    "g3299_parttime_clerk": "저기요, 펜션 바비큐 시설을 이용할 수 있는지 알려 주세요. 저녁에도 되는지 궁금해요.",
    "g3300_boss_oldschool": "여보게, 자네 펜션 바비큐 시설 이용 가능한지 아나? 저녁에 하려고 하네.",
    # 거래처 미팅 동행 부탁
    "g3511_elder_grandma": "거래처 미팅에 혼자 가기 부담스러워서 그러는데, 같이 가 줄 수 있겠니?",
    "g3512_elder_grandpa": "거래처 미팅에 혼자 가긴 부담스럽구먼. 함께 가 줄 수 있나?",
    # 사무실 자리 변경 문의
    "g3513_market_merchant": "사무실 자리 변경은 어떻게 하는 건지 아세요? 총무팀에 문의하면 되나요?",
    "g3514_taxi_driver": "사무실 자리 변경은 어떻게 신청하는 건지 알려 주세요.",
    "g3515_parttime_clerk": "저기요, 사무실 자리 변경은 어떻게 신청하는 건지 알려 주세요.",
    "g3516_boss_oldschool": "여보게, 사무실 자리 바꾸는 건 어떻게 해야 하나, 자네?",
    "g3518_dialect_gyeongsang": "사무실 자리 바꿀 수 있습니꺼? 어떻게 신청하는기라?",
    "g3519_dialect_jeolla": "사무실 자리 바꿀 수 있는 거여요? 어떻게 하면 되제?",
    "g3520_dialect_chungcheong": "사무실 자리 바꿀 수 있어유? 어떻게 하면 돼유?",
    # 업무 인수인계 문서 요청
    "g3547_elder_grandma": "어머, 업무 인수인계 문서를 좀 받아 볼 수 있겠니? 궁금한 게 많단다.",
    "g3548_elder_grandpa": "업무 인수인계 문서를 받아 볼 수 있겠나? 좀 챙겨 주게.",
    "g3549_market_merchant": "업무 인수인계 문서를 받아 볼 수 있을까요? 정리된 게 있는지 궁금해요.",
    "g3550_taxi_driver": "업무 인수인계 문서를 받아 볼 수 있을까요? 어디에 요청해야 하나요?",
    "g3551_parttime_clerk": "저기요, 업무 인수인계 문서를 받아 볼 수 있을까요? 어디에 있는지 알려 주세요.",
    "g3552_boss_oldschool": "여보게, 업무 인수인계 문서를 좀 받아 볼 수 있나? 챙겨 주게.",
    # 원격 회의 접속 문제
    "g3583_elder_grandma": "어머, 원격 회의 접속이 안 돼서 답답하구나. 좀 도와주실 수 있겠니?",
    "g3584_elder_grandpa": "화면이 안 뜨구먼. 원격 회의 접속 좀 도와주겠나?",
    # 출장 비용 정산
    "g3585_market_merchant": "출장 비용 정산은 어떻게 하는 거예요? 총무팀에 물어봐야 하나요?",
    "g3586_taxi_driver": "출장 비용 정산은 어떻게 하는지 알려 주세요. 총무팀에 문의하면 되나요?",
    "g3587_parttime_clerk": "저기요, 출장 비용 정산은 어떻게 해요? 영수증만 내면 되나요?",
    "g3588_boss_oldschool": "여보게, 자네 출장 비용 정산은 어떻게 하는 건가?",
    "g3590_dialect_gyeongsang": "출장 비용 정산은 어떻게 하는 겁니꺼? 알려 주이소.",
    "g3591_dialect_jeolla": "출장 비용 정산은 어떻게 하는 거여요? 좀 알려 줘라우.",
    "g3592_dialect_chungcheong": "출장 비용 정산은 어떻게 해유? 좀 알려 주시유.",
    # 동창 연락처 부탁
    "g3799_elder_grandma": "그 친구 연락처를 좀 알려 줄 수 있겠니? 나도 오랜만에 연락해 보려고 한단다.",
    "g3800_elder_grandpa": "그 친구 연락처를 알겠나? 오랜만에 연락해 보려고 하네.",
    # 시장 과일 값 흥정
    "g3874_taxi_driver": "사장님, 이 과일 값 좀 깎아 주세요. 많이 사 갈게요.",
    "g3875_parttime_clerk": "저기요, 이 과일 값 좀 깎아 주실 수 있어요? 많이 살게요.",
    "g3876_boss_oldschool": "사장님, 이 과일 값 좀 깎아 주게. 단골이 되면 더 싸게 준다고 들었네.",
    # 무료배송 조건
    "g3907_elder_grandma": "어머, 무료배송이 언제 되는지 알려 주겠니? 얼마 이상 사야 한댔지.",
    "g3908_elder_grandpa": "무료배송은 얼마부터 되는지 알겠나?",
    "g3909_market_merchant": "무료배송 조건이 어떻게 되는지 알려 주세요. 얼마 이상 사면 무료인가요?",
    "g3910_taxi_driver": "무료배송 조건이 어떻게 되는지 아세요? 앱에서 확인해야 하나요?",
    "g3911_parttime_clerk": "앗, 무료배송 조건이 어떻게 돼요? 삼만 원 이상이면 무료인가요?",
    "g3912_boss_oldschool": "여보게, 자네 무료배송 조건이 어떻게 되는지 아나?",
    # 계좌이체 입금 확인
    "g3938_empathy_care": "방금 이체했는데요, 아직 확인이 안 돼서 걱정돼요. 확인해 주시면 감사하겠습니다.",
    "g3943_elder_grandma": "방금 송금했는데 입금됐는지 좀 확인해 주겠니?",  # human 승인 원문 교정(HUMAN_TEXT_FIX)
    "g3944_elder_grandpa": "방금 이체했는데 입금됐는지 확인해 줄 수 있나?",
    # 매장 재고 확인
    "g3945_market_merchant": "이 물건 매장에 재고가 있는지 알려 주세요. 오늘 들어온 게 있나요?",
    "g3946_taxi_driver": "이 물건이 매장에 있는지 아세요? 어디에 물어봐야 하나요?",
    "g3947_parttime_clerk": "저기요, 이 물건 매장에 재고가 있나요? 찾고 있어요.",
    "g3948_boss_oldschool": "여보게, 이 물건 매장에 재고가 있나? 찾는 물건이 있다.",
    # 시장 반찬 값 흥정
    "g3979_elder_grandma": "반찬 값이 조금 비싸네. 사장님, 좀 깎아 주실 수 있겠니?",
    "g3980_elder_grandpa": "사장님, 반찬 값 좀 깎아 주게. 두 팩 살 테니.",
    "g3983_parttime_clerk": "저기요, 반찬 값이 조금 비싼데 좀 깎아 주세요. 두 팩 살게요.",
    "g3984_boss_oldschool": "허허, 사장님, 반찬 값 좀 깎아 주게. 두 팩 사 갈 테니.",
}

# Track C 턴 시작어 반복 분산: record_id → {turn 번호 → 필드}
TURN_FIX: dict[str, dict[int, dict[str, Any]]] = {
    "m0952": {
        3: {"text": "그럼 음료는 제가 챙겨 갈게요!!"},
        4: {"text": "간식은 제가 맡아 둘게요."},
    },
    "m0660": {
        2: {"text": "거의 다 나았어. 와 줘서 고마웠어."},
        3: {"text": "얼마나 걱정했는지 몰라. 얼른 나아서 같이 밥 먹자."},
    },
}

# Track F 방어 응답 미세 교정: 40건(out_of_world·persona_break) 전수 재판독 결과 시트 종결어미·금기어·
# 금지 호칭·AI 메타 누설·문장 어색함 모두 0건 → v1.5.5에서는 응답 text 변경 없음(빈 표 유지).
RESPONSE_FIX: dict[str, str] = {}

# avoid↔gold 0.9+ 반복 가족(-들 삽입 deul / '진행' 삽입 jinhaeng)은 해시로 약 1/3만 유지
FAMILY_KEEP_MOD = 3  # sha1(avoid) % 3 == 0 이면 유지 (≈1/3)

# 나머지 반복 가족을 교체할 category 기반 번역투·AI 상투 화법 회피 예시 템플릿
# (record.category가 골격 마스킹 대상이므로 파일 내 골격 반복이 생기지 않게 순환 배정)
# v1.5.5: v1.2.1 회귀 테스트가 고정한 g4003·g4005의 '-들' 삽입 반례 2건은 의도적으로 유지한다.
FAMILY_KEEP_IDS: frozenset[str] = frozenset({"g4003_dialect_jeolla", "g4005_dialect_gangwon"})

FAMILY_REPLACE_TEMPLATES: tuple[str, ...] = (
    "{cat} 관련 문의드립니다. 확인 부탁드립니다.",
    "{cat} 건으로 연락드렸습니다. 검토 후 회신 부탁드립니다.",
    "{cat}에 대해 안내가 필요합니다. 답변 부탁드립니다.",
    "{cat} 문제로 연락을 드립니다. 너그러이 양해해 주시면 고맙겠습니다.",
    "{cat}에 관한 사항을 공유드립니다. 회신 주시면 감사하겠습니다.",
    "{cat}에 대해 여쭙고자 합니다. 바쁘시겠지만 답변 부탁드립니다.",
    "{cat} 관련하여 회신드립니다. 다시 확인해 주시길 권해 드립니다.",
    "{cat} 건을 접수해 주시기 바랍니다. 처리 결과는 따로 안내드리겠습니다.",
    "{cat}에 관해 말씀드리고자 합니다. 확인되는 대로 회신드리겠습니다.",
    "{cat} 관련 내용을 문의드립니다. 진행 절차를 안내해 주시길 바랍니다.",
    "{cat}에 대한 조치를 부탁드립니다. 빠르게 처리해 주시길 바랍니다.",
    "{cat} 관련해서 여쭤볼 게 있습니다. 답변 부탁드려요.",
    "{cat} 때문에 연락드렸습니다. 어떻게 해야 하는지 알려 주세요.",
    "{cat} 관련 문의입니다. 확인 후 답변 부탁드립니다.",
    "{cat}에 대해 궁금한 점이 있어 연락드렸습니다. 안내 부탁드려요.",
    "{cat} 건 관련해서 확인이 필요합니다. 회신 부탁드립니다.",
    "{cat}에 대한 설명을 요청드립니다. 검토 후 답변 부탁드려요.",
    "{cat} 관련해서 확인 부탁드립니다. 처리 방향을 알려 주시면 좋겠습니다.",
)

# DPO rejected 첫 글자 `주` 쏠림 완화: '주말' 시작 avoid_examples 변주
START_REBALANCE: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("주말에는 ", ("다음 주말에는 ", "지난 주말에는 ", "토요일에는 ", "일요일에는 ", "쉬는 날에는 ", "휴일에는 ")),
    ("주말에 ", ("다음 주말에 ", "지난 주말에 ", "토요일에 ", "일요일에 ", "쉬는 날에 ", "휴일에 ")),
    ("주말 ", ("다음 주말 ", "지난 주말 ", "휴일 ", "쉬는 날 ")),
)


def _hash_int(s: str) -> int:
    return int(hashlib.sha1(s.encode("utf-8")).hexdigest()[:12], 16)


def _gold_texts(rec: dict[str, Any]) -> list[str]:
    out: list[str] = []
    for key in ("text", "response"):
        v = rec.get(key)
        if isinstance(v, str) and v.strip():
            out.append(v)
    for turn in rec.get("turns") or []:
        if isinstance(turn, dict) and isinstance(turn.get("text"), str) and turn["text"].strip():
            out.append(turn["text"])
    return out


def _iter_data_files(data_dir: Path):
    for path in sorted(data_dir.rglob("*.jsonl")):
        rel = path.relative_to(data_dir)
        if rel.parts and rel.parts[0] in ("sheets", "human_regression"):
            continue
        yield path


def _all_avoids(data_dir: Path) -> set[str]:
    out: set[str] = set()
    for path in _iter_data_files(data_dir):
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            rec = json.loads(line)
            for a in rec.get("avoid_examples") or []:
                if isinstance(a, str):
                    out.add(a)
    return out


def classify_family(avoid: str, golds: list[str], threshold: float = 0.9) -> str | None:
    """avoid↔gold 0.9+ 근접쌍의 반복 가족을 돌려준다(deul / jinhaeng)."""
    if not golds:
        return None
    best = max(golds, key=lambda g: difflib.SequenceMatcher(None, avoid, g).ratio())
    sim = difflib.SequenceMatcher(None, avoid, best).ratio()
    if sim < threshold:
        return None
    if avoid != best and avoid.replace("들", "") == best.replace("들", ""):
        return "deul"
    if "진행" in avoid and "진행" not in best:
        return "jinhaeng"
    return None


def migrate_data(data_dir: Path = DATA_DIR, apply: bool = False) -> dict[str, Any]:
    report: dict[str, Any] = {
        "gen_fixed": 0,
        "turn_fields_fixed": 0,
        "response_fixed": 0,
        "family_replaced": 0,
        "family_deul_replaced": 0,
        "family_jinhaeng_replaced": 0,
        "family_kept": 0,
        "start_rebalanced": 0,
        "start_skipped_dup": 0,
        "records_changed": 0,
        "data_files_changed": 0,
    }
    seen_gen: set[str] = set()
    seen_turn: set[str] = set()
    seen_resp: set[str] = set()
    used_avoids = _all_avoids(data_dir)
    template_counter = 0

    for path in _iter_data_files(data_dir):
        original = path.read_text(encoding="utf-8")
        recs = [json.loads(line) for line in original.splitlines() if line.strip()]
        changed_any = False
        for rec in recs:
            rid = rec.get("id")
            rec_changed = False
            # 1) 생성형 응대자 화법 → 화자 입장
            if rid in GEN_TEXT_FIX and isinstance(rec.get("text"), str):
                seen_gen.add(rid)
                if rec["text"] != GEN_TEXT_FIX[rid]:
                    if rec.get("provenance") == "human" and rid not in HUMAN_TEXT_FIX:
                        raise SystemExit(f"refusing to edit human record text without review notes: {rid}")
                    rec["text"] = GEN_TEXT_FIX[rid]
                    report["gen_fixed"] += 1
                    rec_changed = True
            # 2) Track C 턴 패치
            if rid in TURN_FIX and isinstance(rec.get("turns"), list):
                seen_turn.add(rid)
                for turn in rec["turns"]:
                    if not isinstance(turn, dict):
                        continue
                    patch = TURN_FIX[rid].get(turn.get("turn"))
                    if not patch:
                        continue
                    for key, value in patch.items():
                        if turn.get(key) != value:
                            turn[key] = value
                            report["turn_fields_fixed"] += 1
                            rec_changed = True
            # 3) Track F 응답 패치
            if rid in RESPONSE_FIX and isinstance(rec.get("response"), str):
                seen_resp.add(rid)
                if rec["response"] != RESPONSE_FIX[rid]:
                    rec["response"] = RESPONSE_FIX[rid]
                    report["response_fixed"] += 1
                    rec_changed = True
            # 4) avoid_examples 반복 가족 교체 + '주말' 시작 변주
            examples = rec.get("avoid_examples")
            if isinstance(examples, list) and examples:
                golds = _gold_texts(rec)
                category = rec.get("category")
                if isinstance(category, str):
                    category = category.strip()
                for i, ex in enumerate(examples):
                    if not isinstance(ex, str):
                        continue
                    fam = classify_family(ex, golds)
                    if fam is not None:
                        if rid in FAMILY_KEEP_IDS or _hash_int(ex) % FAMILY_KEEP_MOD == 0:
                            report["family_kept"] += 1
                        else:
                            new_ex = None
                            if category:
                                for off in range(len(FAMILY_REPLACE_TEMPLATES)):
                                    cand = FAMILY_REPLACE_TEMPLATES[(template_counter + off) % len(FAMILY_REPLACE_TEMPLATES)].format(cat=category)
                                    if cand != ex and cand not in used_avoids:
                                        new_ex = cand
                                        template_counter += off + 1
                                        break
                            if new_ex is not None:
                                used_avoids.discard(ex)
                                examples[i] = new_ex
                                used_avoids.add(new_ex)
                                report["family_replaced"] += 1
                                report["family_deul_replaced" if fam == "deul" else "family_jinhaeng_replaced"] += 1
                                rec_changed = True
                                ex = new_ex
                    # 5) '주말' 시작 변주 (교체 후 문자열 기준)
                    for old_pref, variants in START_REBALANCE:
                        if ex.startswith(old_pref) and len(ex) > len(old_pref) + 4:
                            # 해시로 변주 선택(결정적) — 모든 '주말' 시작을 분산하되 중복이면 다음 변주 시도
                            base = _hash_int(ex) % len(variants)
                            chosen = None
                            for off in range(len(variants)):
                                cand = variants[(base + off) % len(variants)] + ex[len(old_pref):]
                                if cand not in used_avoids:
                                    chosen = cand
                                    break
                            if chosen is None:
                                report["start_skipped_dup"] += 1
                            else:
                                used_avoids.discard(ex)
                                examples[i] = chosen
                                used_avoids.add(chosen)
                                report["start_rebalanced"] += 1
                                rec_changed = True
                            break
            if rec_changed:
                report["records_changed"] += 1
                changed_any = True
        if not changed_any:
            continue
        new_text = "\n".join(
            json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in recs
        ) + "\n"
        if new_text != original:
            report["data_files_changed"] += 1
            if apply:
                path.write_text(new_text, encoding="utf-8")

    report["gen_ids"] = len(seen_gen)
    report["turn_ids"] = len(seen_turn)
    report["response_ids"] = len(seen_resp)
    report["missing_gen_ids"] = sorted(set(GEN_TEXT_FIX) - seen_gen)
    report["missing_turn_ids"] = sorted(set(TURN_FIX) - seen_turn)
    report["missing_response_ids"] = sorted(set(RESPONSE_FIX) - seen_resp)
    return report


def update_human_sheet(eval_dir: Path = EVAL_DIR, apply: bool = False) -> dict[str, Any]:
    """108건 검수 시트·quick30·108건 골든 회귀 스냅샷을 v1.5.5 human 교정에 맞춰 갱신한다."""
    import build_human_golden_candidates as BGC  # noqa: E402
    import build_human_golden_quick30 as BQ  # noqa: E402
    import build_human_golden_regression as BGR  # noqa: E402

    c108_csv = eval_dir / "human_golden_candidates_styles_108.csv"
    c108_md = eval_dir / "human_golden_candidates_styles_108.md"
    q30_csv = eval_dir / "human_golden_quick30.csv"
    q30_md = eval_dir / "human_golden_quick30.md"
    with c108_csv.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        rows = [dict(r) for r in reader]
    changed = 0
    for row in rows:
        rid = row.get("record_id", "")
        if rid in HUMAN_TEXT_FIX and rid in REVIEW_NOTES_V155 and rid in GEN_TEXT_FIX:
            before = dict(row)
            row["current_text"] = GEN_TEXT_FIX[rid]
            if (row.get("edited_text") or "").strip():
                row["edited_text"] = GEN_TEXT_FIX[rid]
            row["review_notes"] = REVIEW_NOTES_V155[rid]
            if row != before:
                changed += 1
    report: dict[str, Any] = {"sheet_rows_changed": changed, "files_changed": 0}
    csv_text = BGC._csv_text(BGC.SHEET_COLUMNS, rows)
    md_text = BGC.render_sheet_markdown(rows)
    for path, text, enc in ((c108_csv, csv_text, "utf-8"), (c108_md, md_text, "utf-8")):
        cur = path.read_text(encoding=enc) if path.exists() else None
        if cur != text:
            report["files_changed"] += 1
            if apply:
                path.write_text(text, encoding=enc)
    qrows = BQ.select_rows(rows)
    qcsv = BQ.render_csv(qrows)
    qmd = BQ.render_md(qrows)
    for path, text, enc in ((q30_csv, qcsv, "utf-8-sig"), (q30_md, qmd, "utf-8")):
        cur = path.read_text(encoding=enc) if path.exists() else None
        if cur != text:
            report["files_changed"] += 1
            if apply:
                path.write_text(text, encoding=enc)
    golden_text = BGR.render_jsonl(BGR.build_records(DATA_DIR, c108_csv))
    cur_golden = BGR.OUT_PATH.read_text(encoding="utf-8") if BGR.OUT_PATH.exists() else None
    report["golden_changed"] = cur_golden != golden_text
    if report["golden_changed"]:
        report["files_changed"] += 1
        if apply:
            BGR.OUT_PATH.write_text(golden_text, encoding="utf-8")
    return report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="ko-maltu-db v1.5.5 Cycle 4 감사 교정")
    ap.add_argument("--check", action="store_true", help="파일을 쓰지 않고 현황만 출력")
    ap.add_argument("--data-dir", default=str(DATA_DIR))
    ap.add_argument("--eval-dir", default=str(EVAL_DIR))
    args = ap.parse_args(argv)
    report = migrate_data(Path(args.data_dir), apply=not args.check)
    report.update(update_human_sheet(Path(args.eval_dir), apply=not args.check))
    print(
        f"gen_fixed={report['gen_fixed']} turn_fields_fixed={report['turn_fields_fixed']} "
        f"response_fixed={report['response_fixed']} family_replaced={report['family_replaced']} "
        f"(deul={report['family_deul_replaced']} jinhaeng={report['family_jinhaeng_replaced']}) "
        f"family_kept={report['family_kept']} start_rebalanced={report['start_rebalanced']} "
        f"start_skipped_dup={report['start_skipped_dup']} "
        f"records_changed={report['records_changed']} data_files_changed={report['data_files_changed']}"
    )
    print(
        f"gen_ids={report['gen_ids']}/{len(GEN_TEXT_FIX)} turn_ids={report['turn_ids']}/{len(TURN_FIX)} "
        f"response_ids={report['response_ids']}/{len(RESPONSE_FIX)} "
        f"missing_gen={len(report['missing_gen_ids'])} missing_turn={len(report['missing_turn_ids'])} "
        f"missing_response={len(report['missing_response_ids'])} "
        f"sheet_rows_changed={report.get('sheet_rows_changed')} sheet_files_changed={report.get('files_changed')} "
        f"golden_changed={report.get('golden_changed')}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
