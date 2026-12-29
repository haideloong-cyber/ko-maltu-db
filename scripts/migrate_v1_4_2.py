#!/usr/bin/env python3
"""ko-maltu-db v1.4.2 마이그레이션: 어색한 웃음 꼬리 · 잔여 채널 불일치 · 비격식 이메일 · 누수 준중복 정비.

레코드 수(10,866건)·파일 수(39개 데이터 JSONL)·시트 100종을 그대로 둔 채 레코드 단위로 다듬는다.
`provenance: "synthetic_edited"`와 `human` 0건 유지.

1. 어색한 쉼표 웃음 꼬리 정리 (113레코드: 단일 87 + 멀티턴 26턴)
   - v1.4.1에서 spoken 자모(`ㅋㅋ/ㅎㅎ`)를 빼며 생긴 `, 하하.` / `, 후후.` / `, 허허.` /
     `, 호호.` / `, 히히.` 형태의 부자연스러운 꼬리를 레코드별 문맥·말투에 맞게 다시 쓴다.
     (일률 치환이 아니라 표로 레코드마다 문장을 확정)
2. 잔여 `situation` ↔ `channel` 불일치 38건
   - 단톡방 첫인사·채팅 예약 확인 14건(spoken → chat)
   - 엘리베이터 인사·부모님 전화·전화 착오 사과·식당 대면 24건(chat → spoken)
     · spoken으로 바뀌는 레코드 중 자모가 남은 4건(g0202·g1522·g0642·g0586)은 구두 표현으로 정리
3. 비격식 `email` 4건 정비
   - g0282_casual_playful(거래처 첫 인사 메일) · g0598_casual_friend(사업 제안 거절 메일)
   - s0127_senior_blunt(학원 환불 문의 메일) · s0138_senior_blunt(농장 체험 예약 문의 메일)
4. `train` ↔ `eval_unseen` 근접 템플릿 준중복 23쌍 정비 (의도된 병렬 변이 7쌍은 유지)
   - `near_duplicate_template_repetition` 20 + `punctuation_only_repetition` 3
   - 각 쌍의 한쪽 레코드만 실제 상황 디테일이 담긴 다른 표현으로 다시 쓴다(어휘 변주 아님).

사용:
    python3 scripts/migrate_v1_4_2.py --check   # 파일을 쓰지 않고 현황만 출력
    python3 scripts/migrate_v1_4_2.py           # 적용 (멱등: 이미 v1.4.2이면 무변경)
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"


# ===========================================================================
# 편집 표 — v1.4.2 감사에서 레코드 단위로 확정한 수정안
# ===========================================================================

# 1) 웃음 꼬리 정리 — 단일 레코드(id -> 새 text)
LAUGH_TEXT_EDITS: dict[str, str] = {
    # Track B 생성형
    "g1290_casual_playful": "오후에 세차 예약돼요? 차가 지금 진흙 목욕 중이라 좀 씻겨야 해요.",
    "g1861_teen_casual": "엄마, 주말 잘 보내고 있어요? 완전 보고 싶어요, 진짜.",
    "g1929_market_merchant": "어서 오세요! 새로 이사 오셨네요. 이 동네 살기 참 좋아요.",
    # Track A 페르소나
    "p0002_office_meme": "사장님, 단골이니까 조금만 깎아 주세요. 많이 사 갈게요. 이번 달 가계부도 예산 초과 직전이라... 이건 좀 살려 주세요.",
    "p0008_office_meme": "이거 진짜 맛있어요! 꼭 한번 드셔 보세요. 점심시간이 이래서 소중하죠. 오늘의 칼퇴 보상 같은 맛이에요.",
    "p0016_office_meme": "오늘 저녁은 김치찌개 어때요? 뜨끈한 국물에 밥 한 공기면 오늘의 칼퇴가 보상받는 느낌이에요.",
    "p0017_office_meme": "앗, 죄송해요! 번호를 잘못 눌렀어요. 회의 중에 폰이 울려서 깜짝 놀랐네요. 괜한 전화로 시간 뺏어서 죄송합니다. 그럼 끊을게요.",
    "p0018_office_meme": "와, 이 사진 진짜 잘 나왔어요! 분위기 있네요. 이건 사내 게시판에 올려도 되겠는걸요. 상 받겠는데요.",
    "p0021_office_meme": "문 앞에 택배 와 있네요. 혹시 몰라 알려드려요. 저도 방금 퇴근해서 봤어요.",
    "p0023_office_meme": "내일 쉬는 날이에요! 너무 좋아요! 오늘 칼퇴하고 바로 누워야겠어요! 아무도 못 말려요.",
    "p0024_office_meme": "죄송한데요, 혹시 전동드릴 좀 빌려 주실 수 있어요? 금방 돌려드릴게요. 퇴근하고 집에 못이 좀 쌓여서요. 액자 하나 달려고요.",
    "p0026_office_meme": "안녕하세요! 새로 이사 오셨군요. 동네 적응 완료되면 퇴근길에 커피 한 잔 해요.",
    "p0027_office_meme": "토요일 오후 두 시 어때요? 주말에 회의는 없으니까요.",
    "p0035_office_meme": "감사합니다! 덕분에 칼퇴 가능해졌어요. 오늘은 진짜 칼이다.",
    "p0036_office_meme": "점심 완전 맛있었어요! 덕분에 오후도 버텨요.",
    "p0039_parttime_clerk": "네, 오늘 날씨 진짜 좋아요! 이런 날은 알바 땡기죠.",
    "p0039_office_meme": "오늘 날씨 미쳤다… 이런 날 사무실에 있으면 범죄 아닌가요.",
    "p0040_office_meme": "저녁 메뉴요? 월급날이면 고기, 월급 전이면 라면이죠.",
    "p0046_office_meme": "안쪽이 좋아요. 창가는 옆자리 사람 스크린이 다 보여요. 오늘도 칼퇴하려면 안쪽이 낫죠.",
    "p0047_office_meme": "오늘 작업은 여기까지 했습니다… 내일 마무리하고 칼퇴할게요.",
    "p0049_office_meme": "엄마, 요즘 어떻게 지내세요? 저는 회사 잘 다니고 있어요. 월급도 받고요. 밥도 잘 먹어요.",
    "p0050_office_meme": "오늘 저녁은 김치찌개 어때요? 퇴근하고 끓이면 딱이죠.",
    "p0051_office_meme": "이번 주 토요일 생일 파티 하는데 와요! 월급 받은 기념으로 쏩니다. 기대해도 좋아요.",
    "p0052_office_meme": "이번 달 회비 내 주세요! 회식 가려면 돈이 필요하잖아요.",
    "p0053_teen_casual": "오늘 저녁 일곱 시에 네 명 예약돼요? 제 생일이라서요!",
    "p0076_teen_casual": "늦어서 미안! 지금 막 도착했어. 헐, 다들 기다렸네.",
    "p0078_teen_casual": "헐, 어젯밤에 시끄럽게 해서 미안해요. 조심할게요!",
    "p0078_office_meme": "어젯밤에 시끄럽게 해서 죄송해요. 야근하고 늦게 들어가서 정신이 없었어요.",
    "p0092_teen_casual": "국밥 완전 좋아! 저도 같이 가요!",
    "p0092_office_meme": "국밥집이요? 점심에 팀장님 몰래 다녀올까요.",
    "p0081_teen_casual": "우산 같이 씌워 주셔서 진짜 감사해요! 덕분에 비를 피했어요.",
    "p0081_office_meme": "우산 같이 씌워 주셔서 감사해요! 덕분에 비 안 맞고 퇴근했어요.",
    "p0083_office_meme": "하하, 응원해 주셔서 감사해요! 덕분에 힘이 많이 났어요!",
    "p0055_teen_casual": "헐, 오랜만이다! 완전 반갑다. 잘 지냈어?",
    "p0056_teen_casual": "오케이, 안녕! 오늘 진짜 일찍 왔네.",
    "p0056_office_meme": "오늘도 일찍 등교 완료! 이러다 출석 1등 하겠어요. 출근도 이렇게만 하면 좋겠네요.",
    "p0057_teen_casual": "안녕하세요! 오늘도 수고 많으세요. 감사해요!",
    "p0057_office_meme": "오늘도 출근하셨군요! 수고 많으세요.",
    "p0058_teen_casual": "원장님 안녕하세요! 오랜만에 뵙네요.",
    "p0059_teen_casual": "헐, 오랜만이에요! 이쪽으로 다니시는군요. 완전 반가워요!",
    "p0059_developer_slang": "어, 오랜만이에요. 이쪽으로 회사 옮기셨네요? 새 브랜치인가요.",
    "p0066_teen_casual": "혹시 주말에 정원수 가지치기 좀 도와주실 수 있어요? 저 진짜 잘 몰라서요.",
    "p0066_office_meme": "주말에 정원수 가지치기 좀 도와주실 수 있을까요? 주말에 같이 하면 금방 끝날 것 같아요.",
    "p0060_office_meme": "주말인데 오전 열 시는 좀 이르잖아요. 열한 시 어때요?",
    "p0130_teen_casual": "사장님, 이 옷 조금만 깎아 주세요! 완전 갖고 싶어요.",
    "p0132_office_meme": "아이고, 방금 결제한 거 취소해 주세요! 카운터에 영수증 가져왔어요.",
    "p0124_teen_casual": "이번 설에는 처가부터 가요! 완전 좋아요!",
    "p0097_teen_casual": "헐, 도서관 책 대출 기간 연장할 수 있어요?",
    "p0097_office_meme": "도서관 책 대출 기간 연장할 수 있어요? 점심시간에 문의해 볼게요.",
    "p0112_teen_casual": "전단에 사진이 조금 더 크면 완전 좋을 것 같아요!",
    "p0113_teen_casual": "아이 학원은 아이가 원하는 걸 해 주는 게 완전 맞아요! 억지로 하면 금방 그만둬요.",
    "p0113_office_meme": "하하, 아이 학원은 아이가 원하는 걸 해 주는 게 좋아요. 저도 어릴 때 억지로 한 건 다 그만뒀어요.",
    "p0107_teen_casual": "헐, 조식 시간이 몇 시까지예요?",
    "p0108_teen_casual": "헐, 사물함은 어떻게 이용해요?",
    "p0109_teen_casual": "헐, 이 약은 하루에 몇 번 먹어요?",
    # Track A 시드
    "s0069_casual_playful": "사장님, 이 텀블러 좀 깨끗하게 씻겨 주세요! 커피 향이 과하게 배어서 다른 음료 맛이 안 나요.",
    "s0070_casual_playful": "안녕하세요, 오늘 오후에 커트 좀 해 주세요! 머리가 폭발 직전이에요. 제발 살려 주세요.",
    "s0071_casual_playful": "와이셔츠 다섯 장 부탁해요! 내일 회사에서 입어야 해서 빠르면 금상첨화예요.",
    "s0074_casual_playful": "안녕하세요, 오늘 체험권으로 하루 공짜로 운동해 볼 수 있나요? 살 좀 빼야 해서요!",
    "s0076_casual_playful": "이거 부산까지 슝 보내면 며칠 만에 가나요? 빨리 왔으면 좋겠어요!",
    "s0077_casual_playful": "사장님, 오후에 세차 한 번 맡길 수 있을까요? 제 차가 진흙 목욕 중이라서요!",
    "s0080_casual_playful": "사장님, 두 봉지 사면 덤 좀 주셔야죠! 단골 예우 부탁드려요.",
    "s0083_casual_playful": "이거 무이자 할부 마법 쓸 수 있나요? 목돈 나가는 건 슬프니까요!",
    "s0085_casual_playful": "사장님, 이 시금치 한 단에 얼마예요? 오늘 저녁 나물 사러 왔어요!",
    "s0087_casual_playful": "영수증이 저를 두고 야반도주했어요! 다시 받을 수 있을까요?",
    "s0094_casual_playful": "얼룩이 옷에 눌러앉았네요. 다시 한번 세탁해 주세요!",
    "s0095_casual_playful": "수리 완료 하루 만에 동일 오류가 컴백했네요! 다시 봐 주세요.",
    "s0098_casual_playful": "음료가 다이어트 중인가요? 양이 너무 적어요!",
    "s0101_casual_playful": "방문객 주차 할인되는 거죠? 주차비가 커피값을 넘으면 안 되는데!",
    "s0105_casual_playful": "주차 자리 있나요? 차가 오늘 외출하고 싶다고 난리예요!",
    "s0111_casual_playful": "오늘 국수집 몇 시까지 문 열어요? 늦게 가면 문 닫을까 봐요!",
    "s0112_casual_playful": "선생님!! 길에서 선생님을 다 뵙네요. 그동안 잘 지내셨어요?",
    "s0129_casual_playful": "생선 두 마리가 이 가격이라니. 사장님, 덤 좀 얹어 주세요!",
    "s0134_casual_playful": "니트가 다이어트에 성공해서 돌아왔네요! 이건 너무해요.",
    "s0136_casual_playful": "사전 정산하면 공짜로 나갈 수 있는 건가요? 궁금해서요!",
    "s0141_casual_playful": "친구가 둘이 더 온다고 해서요. 예약 자리 두 개만 추가해 주세요!",
    "s0145_casual_playful": "이 가격은 손님 지갑에 너무 무거워요! 조금 낮춰 보면 어때요?",
    "s0148_casual_playful": "집안일도 팀플이잖아요! 역할 다시 짜 보면 어때요?",
    "s0157_casual_playful": "이런 데서 다 만나네요. 우연이 이렇게 반갑네요!",
    "s0158_casual_playful": "헐, 여기서 다 만나요. 완전 반갑다!",
    "s0161_casual_playful": "우리 집 꼬맹이 봐 주셔서 완전 감동이에요. 감사합니다!",
    "s0051_casual_playful": "안녕하세요! 처음 뵙겠습니다. 반가워요, 잘 부탁드려요!",
    "s0010_casual_playful": "가져가! 나 다이어트 중이야. 대신 다음엔 네가 사는 거다?",
    "s0017_casual_playful": "엄마, 나 잘 살아 있어! 요즘 뭐 하면서 지내? 밥은 꼬박꼬박 먹고?",
    "s0038_casual_playful": "앗, 저 이거 주문 안 했는데요? 아메리카노인 줄 알았는데 라떼가 왔어요! 다른 걸로 바꿔 주시면 안 될까요?",
    "s0050_casual_playful": "안녕하세요! 혹시 저희 사진 좀 찍어 주실 수 있나요? 제가 찍는 건 항상 기울어져서요.",
    "s0052_casual_playful": "안녕하세요! 이번에 새로 나왔어요. 분위기 좋네요. 잘 부탁드려요!",
}

# 1) 웃음 꼬리 정리 — 멀티턴("id#turn" -> 새 text)
LAUGH_TURN_EDITS: dict[str, str] = {
    "m0190#4": "좋아! 퇴원하는 날 바로 연락해. 그때 밥 한 끼 맛있는 걸로 받을게.",
    "m0191#4": "그럼 다음에 내 이사 때도 와서 도와줘야 해. 알았지?",
    "m0201#2": "가까운 길이야 뭐. 다음엔 기름값 받을 거야, 각오해.",
    "m0402#2": "진짜 반가워요! 이 시간에 어디 가세요?",
    "m0407#2": "네, 안녕하세요. 오늘도 삼십 분은 기다려야 해요.",
    "m0408#1": "출근길에 팀장님 마주치면 인사 준비 단단히 해야 해요. 아침부터 긴장되네요.",
    "m0425#1": "어, 이웃 아주머니! 여기서 다 뵙네요. 반가워요!",
    "m0430#1": "안녕! 같은 반이네, 반가워.",
    "m0433#3": "완전 반갑다! 다음에 밥 한번 먹자.",
    "m0438#3": "완전 고마워요. 밤새 일하시네요, 힘드시겠어요.",
    "m0452#3": "완전 좋아요! 그럼 예약할게요!",
    "m0486#3": "오 그거 좋네요. 그럼 하나 주세요!",
    "m0487#3": "완전 감사해요! 이제 알겠어요!",
    "m0511#3": "감사해요! 좋은 일에 쓸게요!",
    "m0519#1": "라면 하나 더 사 줘, 딱 하나만!",
    "m0598#3": "완전 맛있었어요! 엄마가 해 준 저녁이 최고예요!",
    "m0604#2": "당연하지! 생일이잖아!",
    "m0609#3": "네, 할아버지! 맛있는 거 먹을게요!",
    "m0667#2": "좋아요! 카메라 챙겨 갑시다!",
    "m0670#1": "야, 여기 꽃 엄청 예쁘게 폈어. 완전 봄 같다.",
    "m0671#1": "밥 먹고 소파에 앉았더니 더 졸리다. 이건 점심이 문제야.",
    "m0678#2": "나도! 하나 사서 나눠 먹자!",
    "m0685#2": "오메, 그거 사야겠다. 얼른 가자.",
    "m0689#3": "완전 신나서 박수 쳤어. 앵콜 외쳐야겠다.",
    "m0976#3": "좋아요. 그럼 듬뿍 담아 주세요!",
    "m0030#1": "우리 고양이 오늘 사람처럼 자는 거 봐. 완전 사람 자세야.",
}

# 2) 채널 정리
CHANNEL_TO_CHAT_IDS: list[str] = [
    # 동호회 단톡방 첫인사 (7)
    "g0265_parttime_clerk",
    "g0266_sports_caster",
    "g0267_dialect_chungcheong",
    "g0269_historical_scholar",
    "g0270_chuuni_dramatic",
    "g0271_dialect_gangwon",
    "g0272_dialect_jeju",
    # 치과 예약 채팅 확인 (7)
    "g1273_parttime_clerk",
    "g1274_sports_caster",
    "g1275_dialect_chungcheong",
    "g1277_historical_scholar",
    "g1278_chuuni_dramatic",
    "g1279_dialect_gangwon",
    "g1280_dialect_jeju",
]

CHANNEL_TO_SPOKEN_IDS: list[str] = [
    # 아침 엘리베이터 이웃 인사 (3)
    "g0202_casual_friend",
    "g0205_witty_deadpan",
    "g0206_chat_short",
    # 부모님께 전화 (3)
    "g0274_casual_friend",
    "g0277_witty_deadpan",
    "g0278_chat_short",
    # 부모님께 안부 전화 + 용돈 (3)
    "g1522_office_meme",
    "g1524_robot_concise",
    "g1528_senior_blunt",
    # 부모님 전화 (시드 1)
    "s0017_chat_short",
    # 잘못 건 전화 사과 (3)
    "g0642_casual_playful",
    "g0644_teen_casual",
    "g0648_casual_shy",
    # 식당 품절 메뉴 안내 (3)
    "g0586_office_meme",
    "g0588_robot_concise",
    "g0592_senior_blunt",
    # 식당 현금영수증 요청 (4)
    "g1033_witty_deadpan",
    "g1034_chat_short",
    "g1038_casual_playful",
    "g1040_teen_casual",
    # 식당 메뉴 선택 의견 (3)
    "g1354_casual_friend",
    "g1357_witty_deadpan",
    "g1358_chat_short",
    # 식당 메뉴 추천 멀티턴 (1)
    "m0301",
]

# 2) spoken으로 바뀌며 남은 메신저 자모를 구두 표현으로 정리
SPOKEN_JAMO_EDITS: dict[str, str] = {
    "g0202_casual_friend": "어 형님, 안녕하세요! 아침부터 바쁘시네요.",
    "g1522_office_meme": "엄마, 요즘 어떻게 지내세요? 용돈 조금 보내 드렸어요. 맛있는 거 사 드세요.",
    "g0642_casual_playful": "앗, 번호 잘못 눌렀어요! 죄송해요.",
    "g0586_office_meme": "앗, 그 메뉴는 방금 품절됐어요… 다른 메뉴는 어떠세요?",
}

# 3) 비격식 email 4건 정비
EMAIL_TEXT_EDITS: dict[str, str] = {
    "g0282_casual_playful": "안녕하세요, 담당자님! 이번에 함께 일하게 됐어요. 앞으로 편히 말걸어 주세요 ! 잘 부탁드려요!",
    "g0598_casual_friend": "안녕하세요, 담당자님. 좋은 제안 주셔서 고마워요. 다만 이번 건은 저희 쪽 사정으로 어려울 것 같아요. 양해 부탁 드려요.",
    "s0127_senior_blunt": "안녕하세요. 신청한 온라인 강의를 환불하려고 한다. 절차가 어떻게 되는지 알려 다오.",
    "s0138_senior_blunt": "안녕하세요. 다음 달에 회사 단체로 체험 프로그램을 예약하려고 한다. 방법을 알려 다오.",
}

# 4) train ↔ eval_unseen 준중복 23쌍 — 실제 상황 디테일이 담긴 다른 표현으로 재작성
LEAKAGE_TEXT_EDITS: dict[str, str] = {
    # eval_unseen 쪽 재작성 (20)
    "g1851_witty_deadpan": "육아휴직 중인 동료가 길에서 포착됐습니다. 복귀 시점을 여쭤보시겠습니까?",
    "g1534_casual_friend": "이번 주말에 처가 한번 다녀오자. 오랜만에 인사도 드리고.",
    "g1772_developer_slang": "시금치 한 단 단가랑 원산지, 두 필드만 확인 부탁드립니다.",
    "s0117_casual_friend": "부재중에 우리 집 택배 받아줘서 진짜 고마워. 다음에 맛있는 거 사 줄게.",
    "s0079_energetic_extrovert": "안전결제로 거래되는 거죠?! 안전하게 사고 싶어서요!!",
    "g1800_casual_shy": "저기… 죄송한데요, 환불 계좌번호를 잘못 적어 버린 것 같아요… 다시 한번 확인해 주실 수 있을까요?",
    "g1192_empathy_care": "기대하고 샀는데 받아 보니 상태가 너무 달라서 서운했어요. 혹시 환불이나 교환도 가능할까요?",
    "s0109_formal_deferential": "혹시 배송 시간을 저녁으로 지정해 주실 수 있는지 여쭙고자 합니다.",
    "g1185_historical_gentle": "새것에 가깝다고 하셨는데 흠집이 이리 많사오니, 어찌 된 영문이오?",
    "s0047_formal_deferential": "죄송하지만 십만 원만 잠시 빌려주실 수 있겠습니까? 다음 주에 꼭 갚겠습니다.",
    "g2059_casual_blunt": "삼십 분 늦었어요. 미안해요, 길이 완전히 막혀서요.",
    "s0029_witty_deadpan": "초안 잘 봤습니다. 3페이지 예시만 보강하면 완벽에 가깝겠네요.",
    "g1749_customer_support": "상태가 거의 새것이라고 들었습니다. 혹시 제시하신 가격의 절반으로도 거래가 될까요?",
    "g1934_dialect_gyeongsang": "아이, 새로 이사 오셨나? 반갑다. 이 동네 참 살기 좋다.",
    "g0326_energetic_extrovert": "토요일 등산은 아침 일곱 시에 모여요!! 일찍 출발해서 꼭대기까지 올라가요!!",
    "s0076_witty_deadpan": "이 상자가 부산 바다 구경을 떠납니다. 도착까지 며칠이나 걸릴까요?",
    "s0016_polite_neutral": "안녕하세요! 정말 오랜만이에요. 그동안 어떻게 지내셨어요?",
    "s0065_historical_gentle": "혹시 체크인을 조금 앞당겨도 되겠소? 사정이 있어 일찍 왔소.",
    "s0123_casual_friend": "다음 달 동창 모임, 둘째 주 토요일 어때? 다들 시간 비워 둬.",
    "g1837_polite_neutral": "좋은 아침이에요! 오늘도 일찍 등교하셨네요.",
    "g0098_historical_gentle": "점심은 무엇으로 하겠소? 나는 국밥 생각이 간절하구려.",
    # train 쪽 재작성 (2) — 반대쪽(방언 스타일)의 자연스러움을 유지하기 위해 train 레코드를 고침
    "g1642_casual_friend": "토요일에 생일 파티 하는데 꼭 오기! 내가 제대로 준비해 둘게.",
    "g1892_elder_grandpa": "어, 오랜만이다. 이쪽으로 자리 옮겼나? 반갑구먼.",
}


# ===========================================================================
# 적용
# ===========================================================================

_ALL_TEXT_EDITS: dict[str, str] = {}
for _table in (LAUGH_TEXT_EDITS, SPOKEN_JAMO_EDITS, EMAIL_TEXT_EDITS, LEAKAGE_TEXT_EDITS):
    for _rid, _text in _table.items():
        if _rid in _ALL_TEXT_EDITS and _ALL_TEXT_EDITS[_rid] != _text:
            raise SystemExit(f"conflicting text edit for {_rid}")
        _ALL_TEXT_EDITS[_rid] = _text


def _iter_data_files(data_dir: Path) -> list[Path]:
    out: list[Path] = []
    for path in sorted(data_dir.rglob("*.jsonl")):
        if "sheets" in path.parts or "human_regression" in path.parts:
            continue
        out.append(path)
    return out


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _dump_jsonl(path: Path, recs: list[dict[str, Any]]) -> None:
    text = "\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in recs)
    path.write_text(text + "\n", encoding="utf-8")


def _apply_to_record(rec: dict[str, Any], report: dict[str, Any]) -> bool:
    rid = rec.get("id")
    if not isinstance(rid, str):
        return False
    before = json.dumps(rec, ensure_ascii=False, sort_keys=True)

    if rid in CHANNEL_TO_CHAT_IDS and rec.get("channel") != "chat":
        rec["channel"] = "chat"
        report["channel_chat"] += 1
    if rid in CHANNEL_TO_SPOKEN_IDS and rec.get("channel") != "spoken":
        rec["channel"] = "spoken"
        report["channel_spoken"] += 1

    if rid in _ALL_TEXT_EDITS:
        new_text = _ALL_TEXT_EDITS[rid]
        if isinstance(rec.get("text"), str) and rec["text"] != new_text:
            rec["text"] = new_text
            report["text"] += 1
        elif isinstance(rec.get("response"), str) and rec["response"] != new_text:
            rec["response"] = new_text
            report["text"] += 1

    turns = rec.get("turns")
    if isinstance(turns, list):
        for turn in turns:
            if not isinstance(turn, dict):
                continue
            key = f"{rid}#{turn.get('turn')}"
            if key in LAUGH_TURN_EDITS and turn.get("text") != LAUGH_TURN_EDITS[key]:
                turn["text"] = LAUGH_TURN_EDITS[key]
                report["turn"] += 1

    after = json.dumps(rec, ensure_ascii=False, sort_keys=True)
    return before != after


def migrate(data_dir: Path = DATA_DIR, apply: bool = False) -> dict[str, Any]:
    report: dict[str, Any] = {
        "channel_chat": 0,
        "channel_spoken": 0,
        "text": 0,
        "turn": 0,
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
    return report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="ko-maltu-db v1.4.2 품질 개선 마이그레이션")
    ap.add_argument("--check", action="store_true", help="파일을 쓰지 않고 현황만 출력")
    ap.add_argument("--data-dir", default=str(DATA_DIR), help="데이터 디렉터리(기본 data/)")
    args = ap.parse_args(argv)
    report = migrate(Path(args.data_dir), apply=not args.check)
    print(
        f"channel_chat={report['channel_chat']} channel_spoken={report['channel_spoken']} "
        f"text={report['text']} turn={report['turn']}"
    )
    print(f"records_changed={report['records_changed']} files_changed={report['files_changed']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
