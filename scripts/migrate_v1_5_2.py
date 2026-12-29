#!/usr/bin/env python3
"""ko-maltu-db v1.5.2 마이그레이션: 잔여 역할 반전 전수 청소.

v1.5.1 이후 전수 스캔에서 남은 상황↔대사 역할 반전(화자·청자 뒤집힘)과
리라이트 질문 이탈을 바로잡는다. 레코드 수(10,866건)·데이터 JSONL 39개·캐릭터 시트
100종·provenance(human 108 / synthetic_edited 10,758)는 그대로 유지한다.

- TEXT_FIX: record_id → 새 text (95건 = seed customer_support 역전 75 + protest_vs_apology 3 +
  ask_vs_offer 1 + rewrite 질문→조언 이탈 9 + generative customer_support 역전 7)
- 사람 검수 108건(`provenance: "human"`) 중 text가 바뀌는 레코드(s0083_customer_support)는
  REVIEW_NOTES_V152에 사유를 투명하게 기록하고, `eval/human_golden_candidates_styles_108.csv`·`.md`의
  `current_text`·`review_notes`와 `data/human_regression/golden_108_v1.5.1.jsonl`을 동기화한다.

사용:
    python3 scripts/migrate_v1_5_2.py --check   # 파일을 쓰지 않고 현황만 출력
    python3 scripts/migrate_v1_5_2.py           # 적용 (멱등: 이미 v1.5.2이면 무변경)
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
EVAL_DIR = ROOT / "eval"
SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

# ===========================================================================
# 1) seed/ customer_support 역전 75건 — 상황·base_text는 고객(화자) 입장인데
#    대사가 응대자(직원) 시점("네, 고객님… 도와드리겠습니다")으로 뒤집혀 있던 건.
#    → 고객(화자) 입장의 정중하고 친절한 요청/문의로 재작성.
# ===========================================================================
TEXT_FIX: dict[str, str] = {
    "s0036_customer_support": "안녕하세요, 방금 받은 택배를 열어 보니 주문한 물건이 아니라 다른 물건이 와 있었어요. 확인하시고 맞는 상품으로 다시 보내 주실 수 있을까요?",
    "s0037_customer_support": "여보세요, 예약하고 싶은데요. 며칠 전부터 목이 아프고 열이 나서요. 오늘 오후에 진료 예약이 가능할까요?",
    "s0038_customer_support": "저기요, 죄송한데 이 음료가 제가 주문한 게 아니라서요. 다른 걸로 바꿔 주실 수 있을까요? 확인해 주시면 감사하겠습니다.",
    "s0041_customer_support": "안녕하세요! 물건 잘 보고 있어요. 혹시 가격을 조금만 조정해 주실 수 있을까요? 상태가 좋아서 마음에 듭니다.",
    "s0059_customer_support": "안녕하세요, 전원이 안 들어와서 A/S 맡기고 싶은데요. 접수는 어떻게 하면 될까요? 구입 영수증도 챙겨 왔습니다.",
    "s0060_customer_support": "안녕하세요, 정기 구독을 해지하고 싶은데요. 앱에서 어떻게 해야 하는지 안내해 주실 수 있을까요?",
    "s0062_customer_support": "안녕하세요, 오후 두 시로 예약돼 있는데요. 한 시간 늦춰서 세 시로 옮길 수 있을까요? 예약 확인 부탁드립니다.",
    "s0063_customer_support": "아, 죄송합니다만 방금 카드가 두 번 결제된 것 같아요. 확인하시고 한 번은 취소해 주실 수 있을까요?",
    "s0064_customer_support": "안녕하세요, 일주일 전에 환불 요청을 했는데 아직 처리가 안 됐어요. 환불 처리 상황을 확인해 주실 수 있을까요?",
    "s0065_customer_support": "안녕하세요, 오늘 체크인 예약이 있는데요. 혹시 체크인을 조금 일찍 할 수 있을까요?",
    "s0066_customer_support": "안녕하세요, 다음 주로 잡아 둔 상담 예약이 있는데요. 다른 날로 바꿀 수 있을까요? 가능한 날짜를 안내해 주시면 감사하겠습니다.",
    "s0067_customer_support": "안녕하세요, 방금 식사하고 결제했는데 현금영수증 발급해 주실 수 있을까요? 휴대폰 번호로 받고 싶어요. 확인해 주시면 감사하겠습니다.",
    "s0068_customer_support": "안녕하세요, 방금 주문한 상품의 배송지를 다른 주소로 바꾸고 싶은데요. 아직 발송 전이면 변경할 수 있을까요? 새 주소를 말씀드리겠습니다.",
    "s0069_customer_support": "안녕하세요, 혹시 이 텀블러 세척해 주실 수 있을까요? 커피 냄새가 좀 배어서요. 번거롭게 해서 죄송합니다.",
    "s0070_customer_support": "안녕하세요, 처음 방문했는데요. 오늘 오후에 커트 예약이 가능할까요? 가능한 시간대를 알려 주시면 감사하겠습니다.",
    "s0071_customer_support": "안녕하세요, 와이셔츠 다섯 장을 맡기려고 하는데요. 언제쯤 찾을 수 있을까요? 급하지는 않습니다.",
    "s0072_customer_support": "안녕하세요, 지금 쓰는 요금제를 더 저렴한 걸로 바꾸고 싶어요. 변경 가능한 요금제를 안내해 주실 수 있을까요?",
    "s0073_customer_support": "안녕하세요, 빌린 렌터카 반납 시간을 한 시간만 늦춰도 될까요? 추가 요금이 있는지도 알려 주시면 감사하겠습니다.",
    "s0074_customer_support": "안녕하세요, 오늘 하루 체험권으로 이용할 수 있는지 문의드려요. 처음 가 보는 거라 준비물이 있는지도 알려 주시면 감사하겠습니다.",
    "s0075_customer_support": "안녕하세요, 내일 오전 열 시로 치과 예약이 잡혀 있는지 확인 부탁드려요. 시간이 맞는지 궁금합니다.",
    "s0076_customer_support": "안녕하세요, 이거 부산까지 보내려고 하는데 며칠쯤 걸릴까요? 오늘 접수하면 언제쯤 도착하는지 궁금합니다.",
    "s0077_customer_support": "안녕하세요, 오후에 세차 예약이 가능한지 문의드려요. 몇 시쯤 맡기면 될까요?",
    "s0078_customer_support": "안녕하세요, 내일 회의실을 두 시간 정도 빌리고 싶은데요. 오전에 예약이 가능할까요? 이용 가능한 시간을 알려 주시면 감사하겠습니다.",
    "s0079_customer_support": "안녕하세요, 혹시 안전결제로 거래할 수 있을까요? 절차가 어떻게 되는지 안내해 주시면 감사하겠습니다.",
    "s0080_customer_support": "사장님, 이거 두 봉지 사 가면 좀 깎아 주세요. 달면 많이 사 갈게요.",
    "s0081_customer_support": "안녕하세요, 결제 직전인데 쿠폰이 적용이 안 돼요. 왜 그런지 확인해 주실 수 있을까요?",
    "s0082_customer_support": "안녕하세요, 거의 새 상품이라고 하셔서요. 혹시 반값에 거래 가능할까요? 상태가 좋다면 바로 거래하고 싶습니다.",
    "s0083_customer_support": "저기요, 이 제품 무이자 할부 되나요? 최대 몇 개월까지 되는지 확인해 주시면 감사하겠습니다.",
    "s0084_customer_support": "안녕하세요, 방금 주문했는데 아직 조리 전이면 취소할 수 있을까요? 실수로 잘못 주문했어요. 확인 부탁드려요.",
    "s0085_customer_support": "사장님, 오늘 들어온 시금치 한 단 얼마예요? 가격 좀 말씀해 주세요.",
    "s0086_customer_support": "안녕하세요, 직거래가 어려워서요. 택배 거래로 바꿀 수 있을까요? 안전결제로 진행하고 싶습니다.",
    "s0087_customer_support": "안녕하세요, 아까 카드 결제했는데 영수증을 잃어버려서요. 다시 발급받을 수 있을까요?",
    "s0088_customer_support": "안녕하세요, 환불받을 계좌번호를 잘못 적은 것 같아서요. 다시 확인해 주실 수 있을까요? 은행과 예금주를 알려드리겠습니다.",
    "s0089_customer_support": "안녕하세요, 방금 받은 배달 음식에 주문한 사이드가 빠져서 왔어요. 확인하시고 보내 주실 수 있을까요?",
    "s0090_customer_support": "안녕하세요, 얼음을 빼 달라고 했는데 얼음이 가득 담겨 왔어요. 확인해 주시고 얼음 빼고 다시 만들어 주실 수 있을까요?",
    "s0091_customer_support": "안녕하세요, 받은 환불금이 실제로 낸 금액보다 적게 들어왔어요. 내역 확인해 주실 수 있을까요?",
    "s0092_customer_support": "저기요, 예약 시간보다 삼십 분이나 늦게 들어왔어요. 이게 어떻게 된 건지 확인해 주실 수 있을까요?",
    "s0093_customer_support": "안녕하세요, 주문한 유리 제품이 깨진 채로 도착했어요. 사진은 여기 첨부했고요, 새 제품으로 교환해 주실 수 있을까요?",
    "s0094_customer_support": "안녕하세요, 맡긴 옷에 얼룩이 그대로 남아 있어요. 다시 세탁해 주실 수 있을까요? 오늘 맡기러 가도 될까요?",
    "s0095_customer_support": "안녕하세요, 수리 맡긴 기기가 하루 만에 또 고장 났어요. 다시 점검받을 수 있을까요? 어떻게 처리되는지 안내 부탁드립니다.",
    "s0096_customer_support": "안녕하세요, 주문한 지 한 시간이 넘었는데 아직 도착하지 않았어요. 언제쯤 오는지 확인해 주실 수 있을까요?",
    "s0097_customer_support": "안녕하세요, 거의 새것이라고 하셨는데 사용감이 심해요. 사진도 보내드릴 테니 확인해 주시고, 어떻게 처리할 수 있는지 말씀해 주시겠어요?",
    "s0098_customer_support": "저기요, 받은 음료 양이 너무 적어서요. 확인해 주실 수 있을까요? 다른 잔으로 받을 수 있을까요?",
    "s0099_customer_support": "안녕하세요, 예약을 취소했는데 위약금이 전액 나왔어요. 어떤 기준으로 청구된 건지 확인해 주실 수 있을까요?",
    "s0100_customer_support": "안녕하세요, 제 택배가 아닌 다른 물건이 왔어요. 운송장 확인해 보시고 올바른 물건으로 다시 보내 주실 수 있을까요?",
    "s0101_customer_support": "안녕하세요, 여기 방문객인데 주차 할인이 되는지 문의드려요. 영수증을 보여드리면 되는 건가요?",
    "s0102_customer_support": "안녕하세요, 내과 초진 예약이 가능한지 문의드려요. 가능한 날짜가 있을까요?",
    "s0103_customer_support": "안녕하세요, 수강 상담 예약이 가능한지 문의드려요. 토요일 오전에 시간이 될까요?",
    "s0104_customer_support": "안녕하세요, 아파트 공사 소음이 언제까지 이어지는지 문의드려요. 소음이 큰 작업은 몇 시에 하는지도 알려 주시면 감사하겠습니다.",
    "s0105_customer_support": "안녕하세요, 저녁에 갈 예정인데요. 식당에 주차할 곳이 있는지 문의드려요.",
    "s0106_customer_support": "안녕하세요, 부재중 택배를 어디에 두고 가셨는지 궁금해서요. 확인해 주실 수 있을까요?",
    "s0107_customer_support": "안녕하세요, 지하철에서 우산을 두고 내렸는데요. 혹시 습득된 우산이 있는지 문의드려요. 색상과 특징을 말씀드릴게요.",
    "s0108_customer_support": "안녕하세요, 멤버십 회원 등급이 언제 오르는지 문의드려요. 이번 달에 많이 사서요.",
    "s0109_customer_support": "안녕하세요, 배송 시간대를 저녁으로 지정할 수 있는지 문의드려요. 오후 여섯 시부터 아홉 시 사이로 받을 수 있으면 좋겠습니다.",
    "s0110_customer_support": "안녕하세요, 반품한 상품의 환불이 언제 들어오는지 문의드려요. 입금 예정일을 알려 주시면 감사하겠습니다.",
    "s0111_customer_support": "여보세요, 오늘 몇 시까지 영업하세요? 주문은 몇 시까지 받는지도 알려 주시면 감사하겠습니다.",
    "s0124_customer_support": "안녕하세요, 예약한 병원 진료를 다음 주로 바꾸고 싶은데요. 가능한 날짜가 있을까요? 화요일 오전이나 수요일 오후로 잡을 수 있으면 좋겠습니다.",
    "s0125_customer_support": "안녕하세요, 내일 입어야 하는 정장인데요. 오늘 밤까지 맡길 수 있을까요? 급해서요.",
    "s0126_customer_support": "안녕하세요, 방금 주문한 배달 주소를 잘못 적었어요. 아직 조리 전이면 주소를 바꿀 수 있을까요? 새 주소를 말씀드리겠습니다.",
    "s0127_customer_support": "안녕하세요, 담당자님. 신청한 온라인 강의를 취소하고 환불받을 수 있을까요? 수강 시작 전입니다. 환불 가능 여부와 절차를 안내해 주시기 바랍니다. 감사합니다.",
    "s0128_customer_support": "안녕하세요, 산 물건에 하자가 있어서요. 확인해 보시고 환불받을 수 있을까요? 사진 첨부드립니다.",
    "s0129_customer_support": "사장님, 이 생선 두 마리에 만 원은 너무 비싸지 않아요? 두 마리 사 갈 테니 조금만 깎아 주세요.",
    "s0130_customer_support": "안녕하세요, 행사용으로 음료를 많이 주문하려고 하는데요. 단체 할인이 되는지 문의드려요. 수량은 오십 개 정도 생각하고 있습니다.",
    "s0131_customer_support": "안녕하세요, 아까 계좌이체로 보냈는데 입금이 확인이 안 되신다고 해서요. 입금 내역 확인해 주실 수 있을까요?",
    "s0132_customer_support": "안녕하세요, 방금 배달된 음식에서 머리카락이 나왔어요. 확인하시고 환불해 주실 수 있을까요?",
    "s0133_customer_support": "안녕하세요, 포장이 엉망이어서 국물이 다 쏟아진 채로 도착했어요. 확인하시고 새로 보내 주실 수 있을까요?",
    "s0134_customer_support": "안녕하세요, 맡긴 니트가 줄어서 돌아왔어요. 확인해 주시고 어떻게 처리할 수 있는지 알려 주시면 감사하겠습니다.",
    "s0135_customer_support": "안녕하세요, 해지한 구독 서비스에서 구독료가 또 빠져나갔어요. 확인하시고 환불해 주실 수 있을까요?",
    "s0136_customer_support": "저기요, 여기 사전 정산을 하면 할인이 되나요? 어떻게 하면 되는지 안내해 주시면 감사하겠습니다.",
    "s0137_customer_support": "안녕하세요, 어젯밤 택시에 휴대폰을 두고 내렸는데요. 혹시 찾을 수 있을까요? 탑승 시간과 하차 위치를 알려드리겠습니다.",
    "s0138_customer_support": "안녕하세요, 담당자님. 다음 달에 회사 단체로 체험 프로그램을 예약할 수 있을까요? 인원은 스무 명 정도이고, 원하는 날짜와 인원을 안내드리겠습니다. 확인 부탁드립니다.",
    "s0139_customer_support": "안녕하세요, 여기 최소 주문 금액이 얼마인지 문의드려요. 배달비도 알려 주시면 감사하겠습니다.",
    "s0140_customer_support": "안녕하세요, 예약한 병원 검사 시간을 오후로 바꿀 수 있을까요? 오후 두 시나 세 시 반이면 좋을 것 같습니다.",
    "s0141_customer_support": "안녕하세요, 주말에 네 명으로 예약해 둔 식당인데요. 인원을 여섯 명으로 늘릴 수 있을까요?",
    "s0142_customer_support": "안녕하세요, 예약한 렌터카 픽업 시간을 한 시간 늦춰도 될까요? 예약 번호를 알려드리겠습니다.",
}

# ===========================================================================
# 2) generative protest_vs_apology 3건 — 항의·환불 요청 상황인데 사장님/직원 사과 말투.
# ===========================================================================
TEXT_FIX.update({
    "g3117_market_merchant": "아이고, 사장님, 음식에서 이물질이 나왔어요! 이게 뭔데요? 바로 환불해 주세요!",
    "g3119_parttime_clerk": "잠시만요, 음식에서 이물질이 나왔는데요. 이게 무엇인지 확인해 주시고 바로 환불해 주세요.",
    "g3155_parttime_clerk": "아이고, 제 택배가 분실됐어요. 앱에서 접수하라고만 하지 마시고 여기서 바로 조사해 주세요.",
})

# ===========================================================================
# 3) ask_vs_offer 1건 — 강아지 밥 부탁 상황인데 "내가 맡아서 챙겨 주게"로 뒤집힘.
# ===========================================================================
TEXT_FIX.update({
    "p0067_elder_grandpa": "이번 주말에 여행을 가는데 강아지 밥 좀 챙겨 줄 수 있겠나? 미안하네. 사료는 다 정리해 놓을게.",
})

# ===========================================================================
# 4) rewrite 질문→조언/딴소리 이탈 9건 — base_text의 질문/제안/인사에 답하지 않고
#    상대에게 조언하거나 판매·운행 권유로 새던 리라이트.
# ===========================================================================
TEXT_FIX.update({
    "p0090_market_merchant": "주말엔 가까운 산이 좋아요. 저는 북한산 자락이 가깝고 좋던데, 아침 장 보러 오시는 길에 싱싱한 과일도 챙겨 가세요.",
    "p0060_market_merchant": "주말에는 길이 막히니까 여덟 시 전에 출발하세요. 아침 일찍 나가시면 덜 막혀요.",
    "p0061_taxi_driver": "토요일 저녁 좋지요. 길이 막히는 시간이니까 조금 일찍 출발하시는 게 어때요?",
    "p0056_parttime_clerk": "안녕! 오늘도 일찍 왔네요. 좋은 하루 보내요!",
    "p0090_boss_oldschool": "주말엔 가까운 산이 좋지. 나는 관악산이 좋더군. 아침 일찍 출발해라.",
    "p0090_taxi_driver": "주말엔 가까운 산이 좋아요. 차로 입구까지 모셔다 드릴까요? 이른 시간에 가시면 한적해요.",
    "p0094_market_merchant": "좋아요, 같이 가요. 오늘 싱싱한 과일이 많이 들어왔어요. 한 박스 골라 드릴게요.",
    "p0055_taxi_driver": "어이구, 오랜만에 뵙네요. 저는 요즘도 여전히 택시 운전하고 있어요. 그쪽은 어떻게 지내셨어요?",
    "p0056_boss_oldschool": "오, 오늘도 일찍 왔구나. 아침부터 부지런하네. 어서 들어가자.",
})

# ===========================================================================
# 5) generative/personas customer_support 추가 역전 7건 — 비상담 상황인데 상담원 응대체.
# ===========================================================================
TEXT_FIX.update({
    "g2608_customer_support": "여행에서 찍어 준 사진이 정말 잘 나왔어요. 예쁘게 찍어 주셔서 감사합니다. 다음에 또 부탁드릴게요.",
    "g2860_customer_support": "어제 강아지랑 산책하다가 웃긴 일이 있었어요. 풀숲에서 고양이가 튀어나오니까 강아지가 그 자리에서 얼어붙어서 꼼짝도 안 하더라고요. 말씀드리면 웃으실 거예요.",
    "g2896_customer_support": "주말에 집에서 파스타를 처음 만들어 봤는데 진짜 맛있게 나왔어요! 사진도 보내 드릴게요. 다음엔 직접 먹어 보세요.",
    "g2572_customer_support": "빌려준 책 덕분에 시험 보는 데 많이 도움이 됐어요. 덕분에 잘 봤어요. 정말 감사합니다.",
    "g0957_customer_support": "이번 달부터 다이어트 결심했어요! 같이 운동해 주세요. 매일 저녁에 한 시간씩 같이 걸으면 좋겠습니다.",
    "g3688_customer_support": "이번 주말에 같이 장 보러 가요! 필요한 거 있으면 말씀해 주세요. 오전에 가면 사람이 적어요.",
    "g0525_customer_support": "괜찮아요, 그거 드세요. 저는 배불러요. 신경 써 주셔서 감사합니다.",
})

# 사람 검수 108건(human) 중 text를 바꾸는 레코드의 투명한 사유 기록
REVIEW_NOTES_V152: dict[str, str] = {
    "s0083_customer_support": "v1.5.2 역할 반전 수정: 무이자 할부를 묻는 고객 상황인데 직원 응대 말투('네, 이 제품은… 확인해 드릴게요')로 뒤집혀 있어 고객이 묻는 말투로 교정 (human_kimjaehyeon 승인 원문 유지 후 화자 방향만 수정)",
}


def _iter_data_files(data_dir: Path) -> list[Path]:
    out: list[Path] = []
    for path in sorted(data_dir.rglob("*.jsonl")):
        if "sheets" in path.parts or "human_regression" in path.parts:
            continue
        out.append(path)
    return out


def migrate_data(data_dir: Path = DATA_DIR, apply: bool = False) -> dict[str, Any]:
    report: dict[str, Any] = {
        "text_fixed": 0,
        "records_changed": 0,
        "data_files_changed": 0,
        "matched_text_ids": 0,
    }
    seen_text: set[str] = set()
    for path in _iter_data_files(data_dir):
        original = path.read_text(encoding="utf-8")
        recs = [json.loads(line) for line in original.splitlines() if line.strip()]
        changed_any = False
        for i, rec in enumerate(recs):
            rid = rec.get("id")
            if rid in TEXT_FIX:
                seen_text.add(rid)
                if rec.get("text") != TEXT_FIX[rid]:
                    rec["text"] = TEXT_FIX[rid]
                    report["text_fixed"] += 1
                    recs[i] = rec
                    changed_any = True
                    report["records_changed"] += 1
        if not changed_any:
            continue
        new_text = "\n".join(
            json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in recs
        ) + "\n"
        if new_text != original:
            report["data_files_changed"] += 1
            if apply:
                path.write_text(new_text, encoding="utf-8")
    report["matched_text_ids"] = len(seen_text)
    report["missing_text_ids"] = sorted(set(TEXT_FIX) - seen_text)
    return report


def update_human_sheet(eval_dir: Path = EVAL_DIR, apply: bool = False) -> dict[str, Any]:
    """108건 검수 시트와 108건 골든 회귀 스냅샷을 v1.5.2 수정에 맞춰 갱신한다."""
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
        if rid in TEXT_FIX and rid in REVIEW_NOTES_V152:
            before = dict(row)
            row["current_text"] = TEXT_FIX[rid]
            if (row.get("edited_text") or "").strip():
                row["edited_text"] = TEXT_FIX[rid]
            row["review_notes"] = REVIEW_NOTES_V152[rid]
            if row != before:
                changed += 1
    report = {"sheet_rows_changed": changed, "files_changed": 0}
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
    # 108건 골든 회귀 스냅샷 재생성 (데이터 text·review note 반영)
    golden_text = BGR.render_jsonl(BGR.build_records(DATA_DIR, c108_csv))
    cur_golden = BGR.OUT_PATH.read_text(encoding="utf-8") if BGR.OUT_PATH.exists() else None
    report["golden_changed"] = cur_golden != golden_text
    if report["golden_changed"]:
        report["files_changed"] += 1
        if apply:
            BGR.OUT_PATH.write_text(golden_text, encoding="utf-8")
    return report


def migrate(data_dir: Path = DATA_DIR, eval_dir: Path = EVAL_DIR, apply: bool = False) -> dict[str, Any]:
    report = migrate_data(data_dir, apply=apply)
    report.update(update_human_sheet(eval_dir, apply=apply))
    return report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="ko-maltu-db v1.5.2 역할 반전 잔여 청소")
    ap.add_argument("--check", action="store_true", help="파일을 쓰지 않고 현황만 출력")
    ap.add_argument("--data-dir", default=str(DATA_DIR))
    ap.add_argument("--eval-dir", default=str(EVAL_DIR))
    args = ap.parse_args(argv)
    report = migrate(Path(args.data_dir), Path(args.eval_dir), apply=not args.check)
    print(
        f"text_fixed={report['text_fixed']} records_changed={report['records_changed']} "
        f"data_files_changed={report['data_files_changed']} sheet_rows_changed={report['sheet_rows_changed']} "
        f"sheet_files_changed={report['files_changed']} golden_changed={report['golden_changed']}"
    )
    print(
        f"text_ids={report['matched_text_ids']}/{len(TEXT_FIX)} missing_text={len(report['missing_text_ids'])}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
