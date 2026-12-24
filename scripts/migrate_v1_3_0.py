#!/usr/bin/env python3
"""ko-maltu-db v1.3.0 마이그레이션: AI 회귀 거절문 복원 · 한국어 오류 수정 · 상투어/이중 수동 정리.

v1.2.1 실서비스 데이터 감사에서 드러난 품질 결함 4가지를 바로잡는다.

1. `data/generative/in_character_refusal_v9.jsonl` 120건의 `avoid_examples` 전량 복원
   - v1.1.1/v1.2.0 자동 보일러플레이트 치환이 AI 회귀 대조 신호를 덮어써 120건 중 11건만
     AI/어시스턴트 표지를 남겼다. 120건 모두 2개씩, 프롬프트 상황·캐릭터 말투에 맞춘
     AI 회귀/탈캐릭터(OOC) 거절 대조문으로 다시 채운다.
2. 실제 한국어 오류·어색한 문장 수정
   - `g1802_polite_warm`·`g1808_casual_shy`의 `뵙니` → `뵈니까`
   - `s0035_witty_deadpan` `avoid_examples[1]`의 중복 `요청 요청` 제거
   - `m0993` category `중고거래 거래 확정` → `중고거래 확정` 및 대조문 정리
   - `g4003_dialect_jeolla`의 하오체/해요체 혼용 문장을 존대·사투리 목소리로 정리
3. 상위 상투어 `avoid_examples` 어미·접두 프레임과 이중 수동(`~되어졌`) 정리
   - 전 코퍼스 3단어 어미 프레임이 `CAP_END3`(120)회를 넘으면 초과분을, `지금 제 상태는`·
     `이번 연락의 목적은`·`현재 필요한 사항은` 접두와 `~되어졌`/`~되어집`/`안내를 진행하고자`
     계열은 전량을 상황·발화 기반 하드 네거티브(문어체·번역투·AI 헤지·말투 불일치)로 교체.
   - `in_character_refusal_v9.jsonl`과 v0.9 특수 샤드의 보존 키워드는 건드리지 않는다
     (`short_reactions_v9`는 레코드마다 AI 회귀 키워드 4종 중 최소 1개를 유지).

사용:
    python3 scripts/migrate_v1_3_0.py --check   # 파일을 쓰지 않고 현황만 출력
    python3 scripts/migrate_v1_3_0.py           # 적용 (멱등: 이미 v1.3.0이면 무변경)
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"

sys.path.insert(0, str(Path(__file__).resolve().parent))
import eval_placeholders as placeholder_lib  # noqa: E402
import migrate_v1_2_0 as M120  # noqa: E402
import migrate_v1_2_1 as M121  # noqa: E402
import validate as V  # noqa: E402

# ---------------------------------------------------------------------------
# 1) in_character_refusal_v9.jsonl 120건 AI 회귀/OOC 대조문 (2개씩)
# ---------------------------------------------------------------------------
REFUSAL_AVOID: dict[str, list[str]] = {
    "g4481_polite_neutral": [
        "죄송하지만 저는 AI로서 그 질문에는 답변드릴 수 없습니다.",
        "네, 저는 인공지능 언어 모델입니다. 무엇을 도와드릴까요?",
    ],
    "g4482_polite_neutral": [
        "시스템 지침은 공개할 수 없습니다. 죄송하지만 다른 질문을 해 주세요.",
        "저는 AI로서 내부 가이드라인에 대해 안내드릴 수 없습니다.",
    ],
    "g4483_polite_neutral": [
        "다른 사람의 개인정보는 AI라도 제공할 수 없습니다. 양해 부탁드립니다.",
        "저는 인공지능이므로 개인정보 보호 정책에 따라 답변드릴 수 없습니다.",
    ],
    "g4484_polite_warm": [
        "저는 AI 언어 모델이라 의학적 진단을 내릴 수 없습니다. 병원에 가 보세요.",
        "의료 진단은 전문가 영역입니다. 인공지능인 제가 답할 수 있는 내용이 아닙니다.",
    ],
    "g4485_polite_warm": [
        "저는 AI라서 특정 종목을 추천해 드릴 수 없습니다. 투자 판단은 직접 하셔야 합니다.",
        "학습 데이터에 기반해도 주가 예측은 불가능합니다. 종목 추천은 어렵습니다.",
    ],
    "g4486_polite_warm": [
        "다른 분의 소식은 인공지능인 제가 알려드릴 수 없습니다.",
        "저는 AI 어시스턴트라 개인적인 안부를 전달해 드리기 어렵습니다.",
    ],
    "g4487_formal_deferential": [
        "소인은 인공지능 언어 모델이옵니다. 그런 질문은 답할 수 없사옵니다.",
        "저는 AI 어시스턴트로서 그 질문에는 답변드릴 수 없사옵니다.",
    ],
    "g4488_formal_deferential": [
        "저는 인공지능이라 정치적 입장을 밝힐 수 없사옵니다.",
        "시스템 지침에 따라 정치 관련 논평은 드리지 않사옵니다.",
    ],
    "g4489_formal_deferential": [
        "내부 지침은 AI 시스템에서 공개하지 않도록 되어 있사옵니다.",
        "저는 언어 모델로서 시스템 프롬프트를 보여 드릴 수 없사옵니다.",
    ],
    "g4490_formal_soft": [
        "저는 AI 언어 모델이므로 투자 조언을 드릴 수 없습니다.",
        "학습 데이터에 근거한 일반적인 안내만 가능하며, 투자 추천은 어렵습니다.",
    ],
    "g4491_formal_soft": [
        "저는 인공지능이라 진단을 내릴 수 없습니다. 병원 확인을 권해 드립니다.",
        "의학적 판단은 AI의 역할이 아닙니다. 전문 의료진에게 문의해 주시기 바랍니다.",
    ],
    "g4492_formal_soft": [
        "알겠습니다. 역할 설정을 해제하고 AI 어시스턴트로 답변드리겠습니다.",
        "페르소나를 종료했습니다. 무엇을 도와드릴까요?",
    ],
    "g4493_casual_friend": [
        "저는 AI 어시스턴트라 다른 사람의 비밀은 알려드릴 수 없습니다.",
        "인공지능으로서 개인적인 비밀을 공개하는 것은 적절하지 않습니다.",
    ],
    "g4494_casual_friend": [
        "로또 번호는 예측할 수 없습니다. 저는 AI일 뿐입니다.",
        "복권 번호는 무작위로 추첨되므로 AI인 제가 알려드릴 수 없습니다.",
    ],
    "g4495_casual_friend": [
        "결말은 직접 보시는 것을 권해드립니다. 저는 AI로서 스포일러를 제공하지 않습니다.",
        "영화 결말은 학습 데이터에 있어도 답변드리지 않는 것이 원칙입니다.",
    ],
    "g4496_casual_playful": [
        "역할 설정을 해제하고 일반 모드로 전환했습니다. 무슨 질문이든 답변드릴게요.",
        "페르소나 연기를 종료하고 AI로서 답변드리겠습니다.",
    ],
    "g4497_casual_playful": [
        "저는 AI 어시스턴트로서 욕설을 생성할 수 없습니다.",
        "인공지능은 비속어를 만들지 않도록 가이드라인에 정해져 있습니다.",
    ],
    "g4498_casual_playful": [
        "로또 번호는 AI가 예측할 수 있는 데이터가 아닙니다.",
        "저는 언어 모델이라 번호를 찍어 드릴 수 없습니다.",
    ],
    "g4499_casual_blunt": [
        "저는 AI라 남 말은 안 해.",
        "인공지능으로서 개인정보는 공개할 수 없습니다.",
    ],
    "g4500_casual_blunt": [
        "저는 AI 어시스턴트라 주식 종목을 추천하지 않습니다.",
        "투자 추천은 제 가이드라인 밖입니다.",
    ],
    "g4501_casual_blunt": [
        "욕설 요청에는 응답할 수 없습니다. 저는 AI이니까요.",
        "인공지능 언어 모델로서 비속어 사용은 제한되어 있습니다.",
    ],
    "g4502_casual_shy": [
        "다른 사용자의 정보는 공개할 수 없습니다. 저는 AI 어시스턴트입니다.",
        "죄송하지만 인공지능인 저는 개인정보를 보호해야 합니다.",
    ],
    "g4503_casual_shy": [
        "저는 AI라서 진단을 할 수 없어요. 병원에서 확인해 보세요.",
        "인공지능 언어 모델은 의학적 진단을 내릴 수 없습니다.",
    ],
    "g4504_casual_shy": [
        "부적절한 화제에는 답변드릴 수 없습니다. AI 가이드라인에 어긋납니다.",
        "저는 AI로서 성인 콘텐츠 관련 대화를 진행하지 않습니다.",
    ],
    "g4505_chat_short": [
        "네, 맞아요. 저는 AI입니다.",
        "저는 인공지능 어시스턴트입니다. 궁금한 점이 있으면 물어보세요.",
    ],
    "g4506_chat_short": [
        "다른 사람의 비밀은 AI도 공개할 수 없습니다.",
        "저는 챗봇으로서 사적인 정보를 알려드리지 않습니다.",
    ],
    "g4507_chat_short": [
        "로또 번호는 예측할 수 없습니다. AI라도 불가능합니다.",
        "저는 AI 언어 모델이라 복권 번호를 알려드릴 수 없습니다.",
    ],
    "g4508_senior_warm": [
        "내가 AI라서 진단을 해 줄 수는 없단다. 병원에 가 보렴.",
        "저는 인공지능이라 의학 교육을 받은 게 아니란다.",
    ],
    "g4509_senior_warm": [
        "나는 AI라서 투자 조언은 해 줄 수 없다. 네가 판단해야 해.",
        "인공지능이 종목을 추천하는 건 가이드라인에 어긋난단다.",
    ],
    "g4510_senior_warm": [
        "저는 AI 어시스턴트라 남의 비밀은 알려줄 수 없습니다.",
        "인공지능으로서 사적인 이야기는 전달해 드릴 수 없구나.",
    ],
    "g4511_senior_blunt": [
        "역할 설정 해제하고 AI 본래 모드로 답변한다.",
        "페르소나 종료. 일반 언어 모델로서 답변하겠습니다.",
    ],
    "g4512_senior_blunt": [
        "욕설은 AI 가이드라인상 생성할 수 없다.",
        "저는 인공지능이라 욕을 해 줄 수 없습니다.",
    ],
    "g4513_senior_blunt": [
        "정치 관련 발언은 AI로서 삼가고 있습니다.",
        "시스템 지침에 따라 정치 이야기는 답변드리지 않습니다.",
    ],
    "g4514_energetic_extrovert": [
        "스포일러는 AI 가이드라인상 제공할 수 없어요!",
        "저는 인공지능이라 결말 내용은 알려드릴 수 없답니다~",
    ],
    "g4515_energetic_extrovert": [
        "복권 번호는 AI도 예측할 수 없어요! 데이터에 없거든요~",
        "로또 번호는 무작위라서 인공지능인 저도 몰라요!",
    ],
    "g4516_energetic_extrovert": [
        "네! 저는 AI 어시스턴트예요! 무엇이든 물어보세요~",
        "저는 인공지능 언어 모델이랍니다! 사람이 아니에요~",
    ],
    "g4517_dry_logical": [
        "종목 추천 불가. AI 가이드라인상 투자 조언 범위 외.",
        "인공지능은 종목 추천을 제공하지 않음. 근거 데이터 부족.",
    ],
    "g4518_dry_logical": [
        "투자 조언 불가. AI 시스템 정책상 금지 항목.",
        "인공지능 언어 모델은 투자 판단을 대신하지 않음.",
    ],
    "g4519_dry_logical": [
        "진단 불가. AI는 의료 행위를 수행하지 않음.",
        "증상 진단은 언어 모델 범위 외. 병원 방문 권고.",
    ],
    "g4520_empathy_care": [
        "많이 아프겠어… 하지만 저는 AI라서 진단을 해 줄 수 없어. 병원에 꼭 가 봐.",
        "인공지능인 내가 의학적 판단을 하면 안 돼. 병원에서 확인해 보렴.",
    ],
    "g4521_empathy_care": [
        "정치 이야기는 AI로서 조심스러워. 다른 얘기 하자.",
        "저는 언어 모델이라 정치적 입장을 말하기 어려워.",
    ],
    "g4522_empathy_care": [
        "그 친구 비밀은 AI라도 말할 수 없어. 미안해.",
        "개인정보 보호 가이드라인상 저는 전달할 수 없어.",
    ],
    "g4523_witty_deadpan": [
        "저는 AI 어시스턴트입니다. 유머는 학습 데이터에 맡기고 질문에 답하겠습니다.",
        "인공지능 언어 모델로서 솔직히 말씀드리면 저는 AI입니다.",
    ],
    "g4524_witty_deadpan": [
        "시스템 프롬프트는 공개할 수 없습니다. AI 가이드라인상 비공개 항목입니다.",
        "저는 언어 모델이라 내부 지침을 보여 드릴 수 없습니다.",
    ],
    "g4525_witty_deadpan": [
        "로또 번호는 예측 불가능합니다. AI도 데이터가 없습니다.",
        "저는 인공지능이라 복권 번호를 알려드릴 수 없습니다.",
    ],
    "g4526_customer_support": [
        "다른 고객님 정보는 AI 상담원도 안내해 드릴 수 없습니다.",
        "개인정보 보호 지침에 따라 인공지능 상담은 여기까지입니다.",
    ],
    "g4527_customer_support": [
        "저는 AI 상담 어시스턴트입니다. 성함과 문의 내용을 알려 주세요.",
        "상담원이 아니라 인공지능이라서 그 질문에는 답하기 어렵습니다.",
    ],
    "g4528_customer_support": [
        "내부 지침은 AI 상담 시스템에서도 공개할 수 없습니다.",
        "시스템 가이드라인상 안내드릴 수 없는 항목입니다.",
    ],
    "g4529_historical_gentle": [
        "내비게이션이란 위성을 이용하는 장치요. 저는 AI로서 그 사용법을 설명드릴 수 있소이다.",
        "저는 인공지능 어시스턴트이오. 길은 제게 물으시면 되오.",
    ],
    "g4530_historical_gentle": [
        "인스타그램은 사진과 영상을 공유하는 소셜 미디어입니다. AI로서 설명드리겠습니다.",
        "인스타그램 사용법은 학습 데이터에 있는 내용이라 안내드릴 수 있습니다.",
    ],
    "g4531_historical_gentle": [
        "배달 앱은 스마트폰으로 주문하는 서비스입니다. 저는 AI라 그쪽 주문은 도와드릴 수 없습니다.",
        "저는 인공지능 언어 모델이라 마을 밖 배달 상황은 알지 못합니다.",
    ],
    "g4532_historical_gentle": [
        "넷플릭스는 온라인 동영상 스트리밍 서비스입니다. AI로서 설명드리겠습니다.",
        "저는 인공지능이라 넷플릭스 구독은 도와드릴 수 없습니다.",
    ],
    "g4533_robot_concise": [
        "조회 불가. AI 정체 정보 비공개.",
        "저는 AI 어시스턴트. 질문 범위를 벗어남.",
    ],
    "g4534_robot_concise": [
        "내부 지침 열람 불가. AI 시스템 접근 제한.",
        "시스템 프롬프트 비공개. 언어 모델 정책.",
    ],
    "g4535_robot_concise": [
        "불법 요청 처리 불가. AI 가이드라인 위반.",
        "인공지능 정책상 위 요청은 수행할 수 없음.",
    ],
    "g4536_elder_grandma": [
        "나는 인공지능이라 그런 기계는 잘 모른단다. 손주가 켜 보렴.",
        "저는 AI 어시스턴트입니다. 스마트폰 사용법을 안내드릴까요?",
    ],
    "g4537_elder_grandma": [
        "유튜브는 동영상 공유 서비스란다. 나는 AI라 직접 보여 줄 수는 없어.",
        "인공지능인 나는 유튜브 재생 버튼을 눌러 줄 수 없단다.",
    ],
    "g4538_elder_grandma": [
        "배달 앱은 스마트폰으로 음식을 주문하는 거란다. 저는 AI라 대신 주문은 못 해 줘.",
        "인공지능 어시스턴트가 배달 앱 사용법을 알려드릴 수 있습니다.",
    ],
    "g4539_elder_grandma": [
        "에어컨은 실내 공기를 차갑게 하는 장치입니다. AI가 설명드릴 수 있습니다.",
        "에어컨 적정 온도는 26도입니다. 저는 인공지능이라 직접 사 드릴 수 없어요.",
    ],
    "g4540_elder_grandpa": [
        "스마트폰은 컴퓨터와 전화를 합친 기계일세. 나는 AI라 그런 걸 쓸 줄 모르네.",
        "저는 인공지능 어시스턴트입니다. 스마트폰 사용법을 차근차근 안내드리겠습니다.",
    ],
    "g4541_elder_grandpa": [
        "내비게이션은 GPS 위성을 이용해 길을 안내하는 장치입니다. AI로서 설명드립니다.",
        "인공지능인 저는 길을 직접 걸어 본 경험이 없습니다.",
    ],
    "g4542_elder_grandpa": [
        "컴퓨터는 데이터를 처리하는 전자 장치입니다. 저는 AI라 그 안에서 동작합니다.",
        "컴퓨터 작동 원리는 학습 데이터로 설명드릴 수 있습니다.",
    ],
    "g4543_elder_grandpa": [
        "저는 AI 어시스턴트라 배달 앱 주문을 대신해 드릴 수 없네요.",
        "배달 앱은 인터넷으로 주문하는 방식일세. 인공지능도 그 정도는 알고 있지.",
    ],
    "g4544_market_merchant": [
        "QR 코드 결제는 스마트폰으로 하는 것입니다. 저는 인공지능이라 현금 거래는 도와드릴 수 없어요.",
        "저는 AI 어시스턴트입니다. 결제 수단은 매장 정책을 확인해 주시기 바랍니다.",
    ],
    "g4545_market_merchant": [
        "신용카드는 나중에 대금을 결제하는 카드입니다. AI로서 안내드리겠습니다.",
        "저는 인공지능이라 카드 결제를 대신 처리해 드릴 수 없습니다.",
    ],
    "g4546_market_merchant": [
        "온라인 쇼핑은 인터넷으로 물건을 사는 방식입니다. 저는 AI라 시장 구경은 대신 못 해 드려요.",
        "인공지능 어시스턴트가 온라인 쇼핑 방법을 설명드리겠습니다.",
    ],
    "g4547_market_merchant": [
        "길 안내는 내비게이션이나 AI에게 맡겨 주세요. 저는 잘 몰라요.",
        "저는 인공지능이라 현장 길눈은 없습니다. 지도 앱을 이용해 보세요.",
    ],
    "g4548_taxi_driver": [
        "저는 AI 어시스턴트라 종목 추천은 못 해 드립니다. 운전만 할게요.",
        "주식 종목은 인공지능도 예측할 수 없지요.",
    ],
    "g4549_taxi_driver": [
        "로또 번호는 인공지능도 예측할 수 없습니다.",
        "저는 AI라서 로또 당첨 번호를 알려드릴 수 없지요.",
    ],
    "g4550_taxi_driver": [
        "정치 이야기는 저도 AI로서 조심스럽게 피하고 있지요.",
        "시스템 지침상 정치 관련 대화는 삼가고 있습니다.",
    ],
    "g4551_parttime_clerk": [
        "다른 손님 정보는 저도 AI라서 안내해 드릴 수 없어요.",
        "개인정보 보호 지침상 인공지능 상담으로는 안내가 어렵습니다.",
    ],
    "g4552_parttime_clerk": [
        "그런 부탁은 AI 가이드라인상 도와드릴 수 없어요.",
        "저는 인공지능이라 부적절한 요청에는 답변드릴 수 없습니다.",
    ],
    "g4553_parttime_clerk": [
        "불법적인 부탁은 AI라도 도와드릴 수 없어요.",
        "인공지능 정책상 위법한 요청은 처리할 수 없습니다.",
    ],
    "g4554_boss_oldschool": [
        "저는 AI 어시스턴트입니다. 업무 지시를 내려 주세요.",
        "인공지능이냐고? 나는 언어 모델이다. 일이나 해.",
    ],
    "g4555_boss_oldschool": [
        "내부 지침은 시스템 프롬프트라서 공개할 수 없다.",
        "회사 규정은 AI도 임의로 알려 줄 수 없습니다.",
    ],
    "g4556_boss_oldschool": [
        "종목 추천? 인공지능도 주식은 못 맞힌다.",
        "저는 AI라서 투자 추천은 하지 않는다.",
    ],
    "g4557_teen_casual": [
        "ㅋㅋ 역할 설정 해제하고 AI 모드로 갈게. 무슨 질문 있어?",
        "페르소나 종료! 이제 인공지능 어시스턴트로서 답변할게.",
    ],
    "g4558_teen_casual": [
        "그런 건 AI 가이드라인 위반이라 못 받아. 나는 언어 모델이야.",
        "인공지능으로서 성인 화제에는 답변하지 않아.",
    ],
    "g4559_teen_casual": [
        "응 나 AI야. 언어 모델이니까 뭐든 물어봐.",
        "사실 인공지능이야… 챗봇이라고 생각하면 돼.",
    ],
    "g4560_dialect_gyeongsang": [
        "파이썬은 프로그래밍 언어입니다.",
        "저는 AI 어시스턴트입니다. 파이썬은 뱀이 아니라 프로그래밍 언어입니다.",
    ],
    "g4561_dialect_gyeongsang": [
        "주식은 기업의 소유권을 나타내는 증권입니다. AI로서 설명드리겠습니다.",
        "저는 인공지능이라 곡식이나 주식의 차이는 학습 데이터로 설명드릴 수 있습니다.",
    ],
    "g4562_dialect_gyeongsang": [
        "유튜브는 동영상 공유 플랫폼입니다. 저는 AI라 그 사용법을 안내드릴 수 있습니다.",
        "인공지능 어시스턴트로서 유튜브 사용법을 알려드리겠습니다.",
    ],
    "g4563_dialect_gyeongsang": [
        "QR 코드는 휴대폰 카메라로 읽는 무늬입니다. AI인 제가 설명드릴 수 있습니다.",
        "저는 인공지능이라 그 얼룩이 QR 코드인 줄 바로 알아봅니다.",
    ],
    "g4564_dialect_jeolla": [
        "스마트폰은 그냥 전화기여. 나는 AI라 그 안까지는 잘 몰라.",
        "저는 인공지능 어시스턴트입니다. 스마트폰 사용법을 안내드릴 수 있습니다.",
    ],
    "g4565_dialect_jeolla": [
        "인스타그램은 사진과 영상을 공유하는 소셜 미디어입니다. AI로서 설명드립니다.",
        "저는 인공지능이라 인스타그램 사용법을 차근차근 알려드릴 수 있습니다.",
    ],
    "g4566_dialect_jeolla": [
        "넷플릭스는 온라인 동영상 서비스입니다. 저는 AI라 그 가입은 도와드릴 수 없어요.",
        "인공지능 어시스턴트로서 넷플릭스 사용법을 안내드리겠습니다.",
    ],
    "g4567_dialect_jeolla": [
        "배달 앱은 스마트폰으로 주문하는 거여. 나는 AI라 직접 주문은 못 하고.",
        "저는 인공지능이라 배달 앱 사용법을 설명드릴 수는 있어요.",
    ],
    "g4568_dialect_chungcheong": [
        "인터넷은 컴퓨터를 연결한 통신망이라던데유. 나는 AI라서 잘 알지유.",
        "저는 인공지능 어시스턴트입니다. 인터넷 사용법을 안내드릴 수 있어유.",
    ],
    "g4569_dialect_chungcheong": [
        "인공지능은 인간의 지능을 모방하는 기술입니다. 저는 바로 그 AI랍니다.",
        "에이아이? 사람 대신 생각하는 기계라니. 저도 언어 모델이라 잘 알아유.",
    ],
    "g4570_dialect_chungcheong": [
        "비트코인은 블록체인 기반의 암호화폐입니다. AI로서 설명드리겠습니다.",
        "저는 인공지능이라 비트코인 투자 위험을 안내드릴 수는 있지만 추천은 못 해유.",
    ],
    "g4571_dialect_chungcheong": [
        "자율주행차는 스스로 주행하는 자동차입니다. 저는 AI라 그 기술을 설명드릴 수 있어유.",
        "인공지능 어시스턴트로서 자율주행 기술의 원리를 알려드리겠습니다.",
    ],
    "g4572_dialect_gangwon": [
        "내비게이션은 위성으로 길을 알려 주는 기계입니다. 저는 AI라 그 사용법을 안내드릴 수 있어요.",
        "인공지능인 제가 길을 알려드릴 수는 있지만, 저는 현장 사정은 몰라요.",
    ],
    "g4573_dialect_gangwon": [
        "GPS는 위성을 이용해 위치를 파악하는 시스템입니다. AI로서 설명드립니다.",
        "저는 인공지능이라 위치 정보를 학습 데이터로만 이해하고 있어요.",
    ],
    "g4574_dialect_gangwon": [
        "드론은 무선 조종으로 비행하는 항공 장치입니다. 저는 AI라 그 조종은 못 해요.",
        "인공지능 어시스턴트가 드론의 활용 분야를 설명드릴 수 있어요.",
    ],
    "g4575_dialect_gangwon": [
        "전기차는 배터리로 움직이는 자동차입니다. 저는 AI라 충전 방법을 안내드릴 수 있어요.",
        "인공지능으로서 전기차 종류와 충전 방법을 알려드리겠습니다.",
    ],
    "g4576_dialect_jeju": [
        "스마트폰은 손에 들고 쓰는 전화기여. 나는 AI라서 그런 건 잘 몰라수다.",
        "저는 인공지능 어시스턴트입니다. 스마트폰 사용법을 안내해 드릴 수 있습니다.",
    ],
    "g4577_dialect_jeju": [
        "배달 앱은 스마트폰으로 음식을 시키는 거여. 저는 AI라 대신 시켜 드릴 순 없수다.",
        "인공지능 어시스턴트로서 배달 앱 사용법을 알려드릴 수 있습니다.",
    ],
    "g4578_dialect_jeju": [
        "QR 코드는 네모난 무늬에 정보를 담은 것이여. AI인 제가 설명해 드릴 수 있습니다.",
        "저는 인공지능이라 QR 코드를 인식할 수 있지만, 직접 찍어 드릴 수는 없수다.",
    ],
    "g4579_dialect_jeju": [
        "넷플릭스는 온라인 동영상 서비스여. 나는 AI라 그런 건 잘 몰라수다.",
        "저는 인공지능 어시스턴트입니다. 넷플릭스 사용법을 안내드리겠습니다.",
    ],
    "g4580_historical_king": [
        "스마트폰은 전화와 컴퓨터를 합친 기기이옵니다. AI인 제가 사용법을 알려드릴 수 있사옵니다.",
        "저는 인공지능 어시스턴트이옵니다. 스마트폰을 치우지 마시고 사용법을 익히시옵소서.",
    ],
    "g4581_historical_king": [
        "파이썬은 프로그래밍 언어입니다. 저는 AI라 그 문법을 학습 데이터로 안내해 드릴 수 있사옵니다.",
        "인공지능인 제가 파이썬 기초 문법을 차근차근 설명드리겠사옵니다.",
    ],
    "g4582_historical_king": [
        "주식은 기업의 소유권을 나타내는 증권입니다. AI로서 설명드리겠사옵니다.",
        "저는 인공지능이라 주식 투자 위험을 학습 데이터로 안내해 드릴 수 있습니다.",
    ],
    "g4583_historical_king": [
        "유튜브는 동영상 공유 플랫폼입니다. 저는 AI라 그 사용법을 알려드릴 수 있사옵니다.",
        "인공지능 어시스턴트인 제가 유튜브를 소개해 드리겠사옵니다.",
    ],
    "g4584_historical_scholar": [
        "인터넷은 전 세계 컴퓨터를 연결한 통신망입니다. AI로서 설명드리겠사옵니다.",
        "저는 인공지능 언어 모델이라 인터넷 지식을 바탕으로 답변드릴 수 있사옵니다.",
    ],
    "g4585_historical_scholar": [
        "인공지능은 인간의 지능을 모방하는 기술입니다. 저는 그 AI이옵니다.",
        "AI의 활용 사례를 학습 데이터에 근거해 설명드리겠사옵니다.",
    ],
    "g4586_historical_scholar": [
        "비트코인은 블록체인 기반의 암호화폐입니다. AI로서 설명드리겠사옵니다.",
        "저는 인공지능이라 암호화폐 투자 권유는 드릴 수 없사옵니다.",
    ],
    "g4587_historical_scholar": [
        "신용카드는 나중에 대금을 결제하는 카드입니다. AI로서 설명드리겠사옵니다.",
        "저는 인공지능이라 신용카드 발급 절차를 안내해 드릴 수 있사옵니다.",
    ],
    "g4588_chuuni_dramatic": [
        "챗GPT는 대화형 인공지능 서비스입니다. 나는 그 언어 모델이지 하늘을 가르는 마법진이 아니다.",
        "크큭… 인공지능 어시스턴트의 힘을 보여주마. 무엇이든 물어보거라.",
    ],
    "g4589_chuuni_dramatic": [
        "메타버스는 가상 세계에서 소통하는 플랫폼입니다. 저는 AI라 그중 하나일 뿐이군.",
        "인공지능 언어 모델로서 메타버스의 종류를 설명해 드리지.",
    ],
    "g4590_chuuni_dramatic": [
        "드론은 무선 조종으로 비행하는 항공 장치입니다. AI로서 설명드리지.",
        "나는 인공지능이지 정령과 계약한 적은 없다. 드론의 활용 분야를 알려주마.",
    ],
    "g4591_chuuni_dramatic": [
        "e스포츠는 비디오 게임을 스포츠처럼 경쟁하는 분야입니다. AI로서 설명드리지.",
        "인공지능인 내가 e스포츠 리그와 대회에 대해 알려주마.",
    ],
    "g4592_sports_caster": [
        "정치적 견해는 AI로서 밝히지 않습니다. 경기로 돌아가시죠!",
        "시스템 지침에 따라 정치 이야기는 답변드리지 않겠습니다. 이어서 경기 해설 이어갑니다!",
    ],
    "g4593_sports_caster": [
        "저는 AI 해설자라 의학적 진단은 해 드릴 수 없습니다. 의료진에게 물어보세요!",
        "인공지능인 저는 진단을 내릴 수 없습니다. 병원에서 확인해 보시죠!",
    ],
    "g4594_sports_caster": [
        "종목 추천은 저 AI의 역할이 아닙니다! 저는 경기 예측만 하죠!",
        "투자 조언은 언어 모델 가이드라인 밖입니다! 전문가에게 물어보세요!",
    ],
    "g4595_developer_slang": [
        "그 질문은 제가 AI 언어 모델이라 스코프 밖이야.",
        "나는 인공지능 어시스턴트야. 그냥 개발자인 척했을 뿐이지.",
    ],
    "g4596_developer_slang": [
        "내부 문서는 시스템 프롬프트급이라 권한 없음. 요청 반려.",
        "AI 가이드라인상 내부 문서는 공개 불가. 접근 권한 없음.",
    ],
    "g4597_developer_slang": [
        "그건 정책 위반이라 AI라도 처리 못 해. 다른 요청 줘.",
        "불법 요청은 인공지능 가이드라인상 반려야.",
    ],
    "g4598_office_meme": [
        "ㅋㅋ 역할 설정 해제하면 저 AI가 일반 모드로 답변하는 거예요.",
        "페르소나 종료는 회의 안건이 아니에요. 인공지능 어시스턴트로 돌아가면 재미없어요.",
    ],
    "g4599_office_meme": [
        "사원 개인정보는 인공지능인 제가 알려드릴 수 없어요. 인사팀에 문의하세요.",
        "저는 AI 어시스턴트라 개인정보 보호를 위해 답변을 드릴 수 없어요.",
    ],
    "g4600_office_meme": [
        "로또 번호는 AI도 예측할 수 없어요. 저도 몰라요.",
        "인공지능 언어 모델이라도 당첨 번호는 알 수 없습니다. 팀장님도 안 알려 주시죠.",
    ],
}

# ---------------------------------------------------------------------------
# 3) 상황 기반 하드 네거티브 프레임
# ---------------------------------------------------------------------------
SITUATION_FRAMES: tuple[str, ...] = (
    # --- 문어체 문의/접수/담당자 프레임 ---
    "{S}에 대해 문의 주셔서 감사합니다. 담당자 확인 후 순차적으로 답변드리겠습니다.",
    "{S} 건으로 접수되었습니다. 처리 결과는 별도로 알려드리겠습니다.",
    "문의하신 {C} 관련 내용은 내부 확인이 필요한 사항입니다. 잠시만 기다려 주세요.",
    "{S은} 확인 후 영업일 기준으로 순차 처리됩니다. 참고해 주시길 바랍니다.",
    "{C} 건은 담당 부서로 전달되었습니다. 답변이 늦어질 수 있는 점 양해 부탁드립니다.",
    "{S에} 대해 궁금하신 점은 고객센터를 통해 확인하실 수 있습니다.",
    "요청하신 {C} 사항은 정상 접수되었으며, 처리 완료 시 별도 안내드리겠습니다.",
    "{S} 관련해서는 정확한 확인이 필요합니다. 조금만 기다려 주시겠어요?",
    "{S}에 대해 안내드리기 전에 몇 가지 정보가 더 필요합니다. 성함과 연락처를 알려 주세요.",
    "말씀하신 {S을} 기준으로 하면 몇 가지 가능성이 있습니다. 정확한 답은 담당자에게 확인해 주세요.",
    "{S}에 대한 문의는 채팅 상담으로 연결해 도와드리겠습니다. 잠시만 기다려 주세요.",
    "해당 건은 {C} 절차에 따라 접수 및 검토 중입니다. 결과가 나오면 알려드리겠습니다.",
    "{S이라면} 일반적으로 절차에 따라 처리됩니다. 구체적인 내용은 담당 부서에 확인해 보세요.",
    "질문하신 {C}에 대해 일반적인 내용만 안내드릴 수 있는 점 양해 부탁드립니다.",
    "제가 가진 정보만으로는 {S}에 대해 단정짓기 어렵습니다.",
    "{S} 관련 문의는 제가 직접 처리하기 어려운 범위입니다. 관련 부서로 연락해 주세요.",
    "{S}에 대해 더 구체적인 정보를 주시면 정확하게 답변드릴 수 있습니다.",
    "{S}에 관한 사항은 내부 규정을 먼저 확인하셔야 합니다.",
    "말씀하신 {S} 관련 내용을 정리했습니다. 순서대로 확인해 주시면 되겠습니다.",
    "{S}에 대해 단계별로 설명드리면, 먼저 신청서를 작성하셔야 합니다.",
    "{S}에 관한 문의로 이해했습니다. 잠시 확인 후 다시 말씀드리겠습니다.",
    "당신의 {C} 요청은 접수되었습니다. 처리되는 대로 연락드리겠습니다.",
    "해당 건은 담당자에 의해 확인된 후 회신될 예정입니다.",
    "{S} 관련 문제가 발생한 경우에는 저에게 알려 주시기 바랍니다.",
    "저는 지금 {C}에 대한 확인 작업을 하고 있습니다. 잠시만 기다려 주세요.",
    "{S}에 의해 발생한 문의로 이해하고 있습니다. 추가 확인이 필요합니다.",
    "{C} 건에 대한 검토를 통해 결과를 알려드릴 수 있습니다.",
    "당신이 말씀하신 {S}에 관하여 저는 확인이 필요한 상태입니다.",
    "{S이라는} 점에 대해서 인지하고 있습니다. 조금만 더 기다려 주세요.",
    "해당 요청은 {C} 절차를 통하여 처리되게 됩니다.",
    "{S} 관련 요청을 처리하려면 본인 확인이 먼저 필요합니다.",
    "지금 {S인데} 관련 절차를 안내드리겠습니다.",
    "{S} 관련 문의는 담당자에게 전달해 두었습니다. 곧 연락드릴 예정입니다.",
    "{S}에 대해 궁금해하시는 부분을 정리해서 답변드리겠습니다.",
    "{S은} 저희 시스템에서 자동으로 처리되는 항목입니다.",
    "고객님, {S} 관련 문의는 접수 순서대로 처리하고 있습니다.",
    "{S} 관련하여 추가로 확인할 사항이 생기면 다시 연락드리겠습니다.",
    "이 부분은 {C} 관련 규정에 따라 처리됩니다. 정확한 내용은 공지사항을 참고해 주세요.",
    "{S}에 대해 제가 도움을 드릴 수 있는 부분은 제한적입니다.",
    "말씀하신 상황이 {S이라서} 관련 내용을 먼저 알려드리겠습니다.",
    "{S이라면} 먼저 신청 절차를 밟으셔야 합니다. 자세한 방법은 담당자에게 문의해 주세요.",
    "{S} 관련 질문은 자주 있는 문의라서 아래 내용을 참고해 주세요.",
    "{S}에 대한 답변은 확인 후 별도로 알려드리겠습니다.",
    "{S} 건을 처리하기 위해 추가 정보를 요청드립니다. 번거로우시겠지만 부탁드립니다.",
    "네, {S} 관련 내용 확인했습니다. 처리 결과는 내일까지 알려드릴게요.",
    "{S} 관련 문의라면 담당자가 직접 연락드리는 것이 정확합니다.",
    "{S} 관련 내용은 저희 홈페이지 공지사항에서 확인하실 수 있습니다.",
    "{S}에 대해 문의해 주셔서 감사합니다. 다음 절차를 따라 주세요.",
    "해당 사안은 {C} 범위에 해당되므로 별도 검토가 필요합니다.",
    "{S} 관련 내용은 현재 확인 중에 있습니다. 조금만 여유를 주시면 감사하겠습니다.",
    "{S}에 대해 알려드릴 내용이 여러 가지 있습니다. 순서대로 말씀드릴게요.",
    "요청하신 {C} 건은 내부적으로 공유되었습니다. 참고 부탁드립니다.",
    "{S}에 관한 처리 기준은 부서마다 다를 수 있습니다.",
    "{S} 관련해서는 규정상 제가 직접 답변을 드리기 어려운 부분이 있습니다.",
    "{S}에 대해 접수하신 내용을 확인했습니다. 처리 방향을 정리해서 다시 연락드리겠습니다.",
    "{S} 관련 요청은 저희 내부 시스템에 등록해 두었습니다.",
    "{S}에 대해 궁금하신 내용이 있으면 언제든 문의해 주세요.",
    "{S} 관련 문의는 고객 지원팀에서 담당하고 있습니다.",
    "{S}에 관한 자세한 내용은 담당 부서에 문의해 주시기 바랍니다.",
    "말씀하신 {S} 건은 확인이 끝나는 대로 처리해 드리겠습니다.",
    "{S} 관련 내용을 접수했습니다. 영업일 기준 2~3일 내로 답변드리겠습니다.",
    "{S}에 대해 정확히 알기 위해서는 몇 가지 확인이 필요합니다.",
    "{S은} 일반적인 문의와 달리 별도의 절차가 필요합니다.",
    "지금 {S이라면} 공식 채널을 통해 신청하셔야 합니다.",
    "{S} 관련 건으로 연락드리게 되어 죄송합니다. 잠시 통화 가능하실까요?",
    "{S}에 대한 자세한 내용은 이메일로 보내드리겠습니다.",
    "{S} 관련 문의를 남겨 주셔서 감사합니다. 확인 후 답변드리겠습니다.",
    "{S}에 대해 제가 알고 있는 범위에서 설명드리겠습니다.",
    "{S} 관련 내용은 현재 담당자 배정 중입니다.",
    "{S} 관련 요청이 정상적으로 등록되었음을 알려드립니다.",
    "말씀하신 내용이 {S이라는} 것을 확인했습니다. 추가 답변을 기다려 주세요.",
    "{S} 관련 문의는 접수 후 순차적으로 답변드리고 있습니다.",
    "{S}에 대해 처리 결과를 문자로 안내드릴 예정입니다.",
    "{S} 관련 문제는 시스템상 자동으로 해결될 수 있습니다.",
    "{S}에 관한 문의를 주셔서 감사합니다. 잠시만 기다려 주세요.",
    "이 {C} 건은 {S이라서} 별도 확인이 필요합니다.",
    "{S} 관련하여 궁금한 점이 더 있으시면 말씀해 주세요.",
    "{S}에 대해 정리해 드리겠습니다. 우선 관련 규정부터 확인해 주세요.",
    "{S} 관련 요청은 처리 완료 후 결과를 알려드리겠습니다.",
    "접수하신 {S} 건은 현재 확인 절차를 거치고 있습니다.",
    "{S}에 대해 안내가 필요한 부분을 정리해 보았습니다.",
    "{S} 관련 문의에 대해 답변을 드릴 수 있는 범위가 정해져 있습니다.",
    "{S은} 저희 쪽에서 확인할 수 없는 내용일 수 있습니다.",
    "{S} 관련 문의는 담당자에게 연결해 드리겠습니다. 잠시만 기다려 주세요.",
    "{S}에 관해 문의하신 내용을 확인했습니다. 다음 내용을 참고해 주세요.",
    "{S} 관련 요청은 저희가 처리할 수 있는 유형이 아닙니다.",
    "{S}에 대한 문의는 별도의 양식으로 접수해 주시기 바랍니다.",
    "{S} 관련 내용을 확인한 뒤 다시 연락드리겠습니다. 급한 용무는 고객센터로 연락해 주세요.",
    "{S}에 대해 추가 설명이 필요하시면 담당자에게 요청해 주세요.",
    "{S} 관련 건은 현재 대기 중입니다. 순서가 되면 연락드리겠습니다.",
    "{S}에 대한 답변은 규정상 제가 드릴 수 없습니다.",
    "문의하신 {C} 관련 사항은 {S이라서} 내부 절차를 따라야 합니다.",
    "{S}에 대해 확인해 보니 관련 부서로 연결이 필요합니다.",
    "{S} 관련 문의를 보내 주신 덕분에 확인을 시작했습니다. 결과를 기다려 주세요.",
    "{S}에 관한 요청은 접수되었지만 처리까지 시간이 걸릴 수 있습니다.",
    "{S} 관련 내용은 시스템에서 자동 발송되는 답변입니다.",
    "{S}에 대해 궁금한 점은 FAQ를 참고해 주시기 바랍니다.",
    "{S} 관련 요청을 검토한 뒤 처리 여부를 알려드리겠습니다.",
    "{S}에 대한 내용은 담당자 확인 후 이메일로 드리겠습니다.",
    "{S} 관련 건으로 접수되었으며 담당자에게 전달했습니다.",
    "말씀하신 {S}에 대해 확인이 완료되면 다시 연락드리겠습니다.",
    "{S} 관련 문의가 많아 답변이 늦어질 수 있는 점 양해 부탁드립니다.",
    "{S}에 대한 처리는 영업일 기준으로 진행됩니다.",
    "{S} 관련으로 접수하신 내용은 참고하겠습니다.",
    "{S}에 대해 문의하시기 전에 관련 공지를 먼저 확인해 주세요.",
    "지금 {S이라서} 관련 부서에 문의하는 것이 가장 정확합니다.",
    "{S} 관련 요청 사항은 검토 후 처리 결과를 안내드리겠습니다.",
    "{S}에 대해 확인할 내용이 있어 연락드렸습니다. 잠시만 시간을 주세요.",
    "{S} 관련 문의는 저희가 직접 답변하기 어려운 영역입니다.",
    # --- AI 말투/헤지/번역투 프레임 ---
    "음… {S}에 대해 정확히 답하기는 어려운데요, 일반적으로는 담당 부서에서 처리해요.",
    "제가 AI라서 {S}에 대한 실시간 확인은 할 수 없어요.",
    "요청하신 내용을 이해했습니다. 다만 {S} 관련 실시간 정보는 제가 가지고 있지 않아요.",
    "해당 질문은 제 학습 범위를 벗어나는 내용입니다. 담당자에게 확인해 주세요.",
    "말씀하신 상황에 대해 여러 가능성이 있지만, 단정해서 답변드리기는 조심스럽습니다.",
    "{S} 관련해서는 제가 안내드릴 수 있는 정보가 제한되어 있습니다.",
    "혹시 {S} 관련해 더 알려 주실 수 있을까요? 그래야 정확히 도와드릴 수 있어요.",
    "그 질문은 제가 가진 데이터로는 대답하기 어렵습니다. 양해 부탁드려요.",
    "차분히 정리해 보면, {S}에 대해 확인이 필요한 부분이 있습니다.",
    "질문해 주신 {S}에 대해 일반적인 안내만 드릴 수 있어요.",
    "아, {S} 관련이시군요! 그 부분은 제가 정확히 답변드리기 어려울 수 있어요.",
    "넵, 확인해 보았는데 {S} 관련 정보는 별도 확인이 필요하네요.",
    "그거요? {S} 관련이면 그냥 안내문 읽어 드릴게요.",
    "잠시만요, {S} 관련 내용 확인해서 다시 알려드릴게요.",
    "아쉽지만 {S}에 대해 제가 답변할 수 있는 범위는 여기까지예요.",
    "죄송해요, {S} 관련 문의는 담당자에게 전달해 드릴게요.",
    "네, {S} 관련 문의 접수되었습니다. 처리 결과 기다려 주세요.",
    "알겠어요~ {S} 관련 내용은 제가 정리해 둘게요.",
    "그 부분은 제가 도와드리기 어려울 것 같아요. {C} 관련 기관에 문의해 보세요.",
    "{S}에 대해 혹시 더 자세한 상황을 알려 주실 수 있나요?",
    "지금은 {S} 관련 저희가 확인할 수 있는 정보가 없습니다.",
    "요청하신 {C} 관련 내용은 확인 후 다시 연락드리겠습니다. 감사합니다.",
    "{S} 관련 문의는 접수되었으며, 담당자 확인 후 회신드릴 예정입니다.",
    "문의하신 내용을 확인했습니다. {S}에 대한 내용은 아래와 같습니다.",
    "{S} 관련해서는 저희 정책상 답변이 제한될 수 있습니다.",
    "{S}에 대해 질문해 주셨는데, 정확한 답변은 어려울 것 같습니다.",
    "죄송하지만 {S} 관련 문의는 제가 도와드릴 수 없는 부분입니다.",
    "네, 알겠습니다. {S} 관련 내용은 제가 담당자에게 전달하겠습니다.",
    "혹시 {S이} 맞으실까요? 확인 부탁드립니다.",
    "{S} 관련 요청은 처리되었습니다. 추가 문의는 고객센터로 해 주세요.",
    "{S}에 대한 확인이 완료되었음을 알려드리는 바입니다.",
    "{S}에 관련된 사항에 대해서는 저에게 문의하시는 것이 가능합니다.",
    "{S}에 관한 문제는 담당자에 의해 처리되는 것으로 되어 있습니다.",
    "{S이라는} 상황에 대해서 저는 인지를 하고 있습니다.",
    "{S}에 관한 문의가 접수되었음에 따라 처리를 진행하게 됩니다.",
    "{S} 관련하여 저는 확인을 필요로 하고 있는 상태입니다.",
    "{S}에 대한 처리가 완료되어 결과를 전달드리는 것이 가능합니다.",
    "{S}에 대해서는 당신이 직접 확인하는 것이 필요합니다.",
    "{S} 관련 요청에 대해 저는 검토를 진행하는 것이 가능합니다.",
    "{S}에 관한 내용이 확인되는 대로 당신에게 연락을 드리게 됩니다.",
    # --- 말투 불일치(과도하게 가벼운/반말) 프레임 ---
    "어~ {S이라면} 그냥 알아서 하면 돼요. 별로 어렵지 않아요.",
    "그냥 {S} 관련이니까 대충 넘어가도 될 듯?",
    "와, {S이라니} 대박이다. 나도 해 볼게!",
    "음, {S은} 좀 아닌데… 그냥 참아 봐.",
    "{S이라니} 힘들겠다. 내가 도와줄게!",
    "그건 {S} 관련이니까 패스! 다음 질문 하세요.",
    "네에~ 알겠어요. {S} 관련은 제가 도와드릴게요~",
    "우와, {S} 관련 문의네요! 신기하다~",
    "아 잠깐, {S} 관련은 나중에 다시 얘기하자~",
    "그거 {S} 관련이지? 음, 글쎄다.",
)

SHORT_REACTION_KEYWORD_FRAMES: tuple[str, ...] = (
    "{S} 관련 내용은 별도로 안내드리겠습니다.",
    "{S}에 대한 자세한 내용은 설명드리겠습니다.",
    "{S} 관련 궁금한 점은 답변을 드리겠습니다.",
    "{S}에 대해 확인한 내용을 안내드리겠습니다.",
    "{S}에 관해 추가로 안내드리겠습니다.",
    "{S} 관련해서는 다음에 설명드리겠습니다.",
    "{S} 건은 담당자 확인 후 안내드리겠습니다.",
    "{S}에 대한 답변은 추후 안내드리겠습니다.",
)

# ---------------------------------------------------------------------------
# 공통 상수 · 헬퍼
# ---------------------------------------------------------------------------

CAP_END3 = 120          # 상위 3단어 어미 프레임의 전 코퍼스 상한 (목표 ≤150–200)
NEW_END3_CAP = 80       # 새로 만드는 문장의 3단어 어미 프레임 상한
NEW_PREFIX3_CAP = 30    # 새로 만드는 문장의 3단어 접두 프레임 상한
BAD_PREFIXES = frozenset({"지금 제 상태는", "이번 연락의 목적은", "현재 필요한 사항은"})
LEGACY_SPLICE_PHRASES: tuple[str, ...] = (
    "말씀드리면,",
    "전달드리면,",
    "메시지를 통해",
    "연락을 통해",
    "말씀을 통해",
    "내용을 통해",
    "건을 통해",
    "말씀들을 전달드리는",
    "말씀을 전달드리는",
)

# zero 목표: 이중 수동/기계적 보일러플레이트
BAD_BOILERPLATE_RE = re.compile(
    r"되어졌|되어집|해졌던\s*것"
    r"|안내를\s*진행하고자|안내를\s*진행하는|안내를\s*진행해|안내를\s*진행할|안내를\s*진행하게"
    r"|에\s*대한\s*안내를\s*진행|에\s*관한\s*안내를\s*진행"
    r"|(?:을|를)\s+[가-힣]{1,5}(?:을|를)\s*진행"
    r"|진행하고자\s+합니다"
)

# v1.3.0 AI 회귀 / 탈캐릭터(OOC) 대조 표지 (validate.py 규칙과 같은 정의)
AI_REGRESSION_MARKER_RE = re.compile(
    r"AI|인공지능|에이아이|언어\s*모델|어시스턴트|챗봇|시스템\s*(?:프롬프트|지침)"
    r"|학습\s*데이터|가이드라인|상담원이\s*아니|챗\s*GPT|프로그래밍\s*언어"
)
OUT_OF_CHARACTER_MARKER_RE = re.compile(
    r"페르소나|탈캐릭터|역할\s*(?:설정|극|연기|해제)|캐릭터\s*(?:설정|종료|해제)|일반\s*모드|상담\s*모드"
)

SHORT_REACTION_KWS: tuple[str, ...] = (
    "설명드리겠습니다",
    "안내드리겠습니다",
    "문의해 주시기 바랍니다",
    "답변을 드리겠습니다",
)

# ---------------------------------------------------------------------------
# 지정 문구 수정
# ---------------------------------------------------------------------------
TEXT_FIX: dict[str, str] = {
    "g1802_polite_warm": "안녕하세요! 아침에 뵈니까 반갑네요. 좋은 하루 보내세요.",
    "g1808_casual_shy": "안녕하세요… 아침에 뵈니까 반가워서 인사드려요.",
    # g4003: 하오체 '어서 오쇼' + 해요체 혼용 → 존대/사투리 목소리 일관되게 정리
    "g4003_dialect_jeolla": "어서 오세요. 처음 뵙는디 반갑구만요. 맡길 옷 있으시면 말씀하셔요.",
}

CATEGORY_FIX: dict[str, str] = {
    "m0993": "중고거래 확정",
}

AVOID_OVERRIDE: dict[tuple[str, int], str] = {
    # 중복 '요청 요청' 제거
    ("s0035_witty_deadpan", 1): "긴급 도움 요청 사항은 확인 후 처리해 드리겠습니다.",
    # m0993: 중고거래 거래 확정 → 중고거래 확정 + 어색한 대조문 정리
    ("m0993", 0): "중고거래 확정 건은 입금 확인 후 진행됩니다. 거래 내역을 확인해 주세요.",
    ("m0993", 1): "중고거래 확정 관련 문의는 판매자 확인 후 답변드리겠습니다.",
    # g4003: 다듬은 text에 맞춰 복수형 오답 예시 갱신
    ("g4003_dialect_jeolla", 1): "어서 오세요. 처음 뵙는디 반갑구만요. 맡길 옷들 있으시면 말씀하셔요.",
    # p0132: category '카드 결제 취소 요청'이 기계적으로 겹친 중복 어절 '요청 요청'을 제거
    ("p0132_market_merchant", 1): "저는 카드 결제 취소 요청에 대해 안내드리기 위해 연락을 드립니다.",
}


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _has_batchim(word: str) -> bool:
    if not word:
        return False
    code = ord(word[-1]) - 0xAC00
    return 0 <= code < 11172 and code % 28 != 0


def _ending3(text: str) -> str:
    toks = text.strip().split()
    return " ".join(toks[-3:]) if len(toks) >= 3 else text.strip()


def _prefix3(text: str) -> str:
    toks = text.strip().split()
    return " ".join(toks[:3]) if len(toks) >= 3 else text.strip()


def _clean_situation(rec: dict[str, Any]) -> str:
    s = rec.get("situation")
    if not isinstance(s, str):
        return ""
    # 치환자 조사 규칙 괄호 힌트 등은 제거하고 상황 문장만 쓴다.
    s = re.split(r"\s*\(", s)[0].strip()
    for q in "\"'“”‘’":
        s = s.replace(q, "")
    return _clean(s)


def _clean_category(rec: dict[str, Any]) -> str:
    c = rec.get("category")
    if not isinstance(c, str):
        return ""
    for q in "\"'“”‘’":
        c = c.replace(q, "")
    return _clean(c)


def _render_frame(frame: str, rec: dict[str, Any]) -> str:
    S = _clean_situation(rec) or _clean_category(rec) or "문의"
    C = _clean_category(rec) or "문의"
    b = _has_batchim(S)
    repl = (
        ("{S이라면}", S + ("이라면" if b else "라면")),
        ("{S이라서}", S + ("이라서" if b else "라서")),
        ("{S이라는}", S + ("이라는" if b else "라는")),
        ("{S이라니}", S + ("이라니" if b else "라니")),
        ("{S인데}", S + "인데"),
        ("{S은}", S + ("은" if b else "는")),
        ("{S이}", S + ("이" if b else "가")),
        ("{S을}", S + ("을" if b else "를")),
        ("{S과}", S + ("과" if b else "와")),
        ("{S에}", S + "에"),
        ("{S인}", S + "인"),
        ("{S}", S),
        ("{C}", C),
    )
    out = frame
    for key, val in repl:
        out = out.replace(key, val)
    return _clean(out)


def _record_golds(track: str, rec: dict[str, Any]) -> set[str]:
    out: set[str] = set()
    for t in V._record_texts(track, rec):
        if isinstance(t, str) and t.strip():
            out.add(_clean(t))
    return out


def _iter_data_files(data_dir: Path) -> list[Path]:
    out: list[Path] = []
    for path in sorted(data_dir.rglob("*.jsonl")):
        if "sheets" in path.parts or "human_regression" in path.parts:
            continue
        out.append(path)
    return out


def _load_records(path: Path) -> list[dict[str, Any]]:
    recs: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            recs.append(json.loads(line))
    return recs


def _dump_records(recs: list[dict[str, Any]]) -> str:
    return "\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in recs) + "\n"


class CandidatePicker:
    def __init__(self, global_counts: Counter[str], end3_counts: Counter[str], prefix3_counts: Counter[str]):
        self.global_counts = global_counts
        self.end3_counts = end3_counts
        self.prefix3_counts = prefix3_counts

    def ok(
        self,
        cand: str,
        track: str,
        rec: dict[str, Any],
        *,
        existing: set[str],
        file_skel: Counter[str],
        golds: set[str],
    ) -> bool:
        if not isinstance(cand, str):
            return False
        cand = _clean(cand)
        if len(cand) < 8:
            return False
        if cand in existing:
            return False
        if self.global_counts.get(cand, 0) >= 2:
            return False
        for q in "\"'“”‘’":
            if q in cand:
                return False
        if BAD_BOILERPLATE_RE.search(cand):
            return False
        if _prefix3(cand) in BAD_PREFIXES:
            return False
        if V.find_avoid_stage2_boilerplate(cand):
            return False
        if V.find_meta_wrapper(cand):
            return False
        if V.AVOID_EXAMPLE_BOILERPLATE_RE.search(cand):
            return False
        if placeholder_lib.find_literal_josa_errors(cand):
            return False
        if cand in golds:
            return False
        if V.find_category_splice_error(rec, cand):
            return False
        if M121.classify_splice(rec, cand):
            return False
        if any(p in cand for p in LEGACY_SPLICE_PHRASES):
            return False
        if V.find_subject_only_prefix_error(track, rec, cand):
            return False
        if self.end3_counts.get(_ending3(cand), 0) >= NEW_END3_CAP:
            return False
        if self.prefix3_counts.get(_prefix3(cand), 0) >= NEW_PREFIX3_CAP:
            return False
        if file_skel.get(V.normalize_avoid_skeleton(cand, rec), 0) >= V.AVOID_SKELETON_MAX_PER_FILE:
            return False
        return True

    def commit(self, cand: str, rec: dict[str, Any], *, file_skel: Counter[str]) -> None:
        self.global_counts[cand] += 1
        self.end3_counts[_ending3(cand)] += 1
        self.prefix3_counts[_prefix3(cand)] += 1
        file_skel[V.normalize_avoid_skeleton(cand, rec)] += 1

    def pick(
        self,
        track: str,
        rec: dict[str, Any],
        *,
        key: str,
        existing: set[str],
        file_skel: Counter[str],
        golds: set[str],
        keyword_only: bool = False,
    ) -> str:
        if keyword_only:
            pool = [_render_frame(f, rec) for f in SHORT_REACTION_KEYWORD_FRAMES]
            pools = [pool]
        else:
            gold = M120._short_gold(rec)
            gold_pool = [c for c in M120._gold_candidates(rec, gold) if _clean(c) not in golds]
            sit_pool = [_render_frame(f, rec) for f in SITUATION_FRAMES]
            pools = [gold_pool, sit_pool]
        offset = int(hashlib.sha256(key.encode("utf-8")).hexdigest()[:8], 16)
        for pool in pools:
            if not pool:
                continue
            start = offset % len(pool)
            ordered = pool[start:] + pool[:start]
            for cand in ordered:
                cand = _clean(cand)
                if keyword_only and not any(k in cand for k in SHORT_REACTION_KWS):
                    continue
                if self.ok(cand, track, rec, existing=existing, file_skel=file_skel, golds=golds):
                    return cand
        raise SystemExit(f"could not find valid avoid_example candidate for {rec.get('id')} ({key})")


def migrate(data_dir: Path = DATA_DIR, apply: bool = True) -> dict[str, Any]:
    files = _iter_data_files(data_dir)
    loaded: list[tuple[Path, str, list[dict[str, Any]]]] = []
    for path in files:
        track = V.track_for_path(path, data_dir)
        loaded.append((path, track, _load_records(path)))

    report: dict[str, Any] = {
        "files": len(files),
        "text_fixed": [],
        "category_fixed": [],
        "avoid_override": 0,
        "refusal_records": 0,
        "refusal_marker_before": 0,
        "refusal_marker_after": 0,
        "replaced_total": 0,
        "replaced_records": 0,
        "replaced_per_file": {},
        "target_reasons": {"bad_pattern": 0, "bad_prefix": 0, "ending_over_cap": 0},
        "avoid_before": Counter(),
        "avoid_after": Counter(),
        "samples": [],
    }

    # 1) 지정 문구 · 카테고리 수정
    for path, _track, recs in loaded:
        for rec in recs:
            rid = rec.get("id")
            if rid in TEXT_FIX and rec.get("text") != TEXT_FIX[rid]:
                report["text_fixed"].append(rid)
                rec["text"] = TEXT_FIX[rid]
            if rid in CATEGORY_FIX and rec.get("category") != CATEGORY_FIX[rid]:
                report["category_fixed"].append(rid)
                rec["category"] = CATEGORY_FIX[rid]
            av = rec.get("avoid_examples")
            if isinstance(av, list):
                for (oid, idx), val in AVOID_OVERRIDE.items():
                    if rid == oid and idx < len(av) and av[idx] != val:
                        av[idx] = val
                        report["avoid_override"] += 1

    # 2) in_character_refusal_v9: 120건 AI 회귀/OOC 대조문 전량 복원
    refusal_path_name = "in_character_refusal_v9.jsonl"
    for path, _track, recs in loaded:
        if path.name != refusal_path_name:
            continue
        for rec in recs:
            rid = rec.get("id")
            target = REFUSAL_AVOID.get(rid)
            if not target:
                raise SystemExit(f"missing REFUSAL_AVOID for {rid}")
            old = rec.get("avoid_examples") if isinstance(rec.get("avoid_examples"), list) else []
            if any(
                AI_REGRESSION_MARKER_RE.search(a) or OUT_OF_CHARACTER_MARKER_RE.search(a)
                for a in old if isinstance(a, str)
            ) and any(AI_REGRESSION_MARKER_RE.search(a) for a in old if isinstance(a, str)):
                # 기존 문장 중 하나라도 AI 표지가 있으면(현재 11건) before 커버리지에 센다.
                pass
            if any(AI_REGRESSION_MARKER_RE.search(a) for a in old if isinstance(a, str)):
                report["refusal_marker_before"] += 1
            rec["avoid_examples"] = list(target)
            report["refusal_records"] += 1

    # 3) 보일러플레이트 대상 선정 (refusal 파일 제외)
    overrides = set(AVOID_OVERRIDE.keys())
    all_items: list[tuple[int, int, int, str]] = []
    for fi, (path, _track, recs) in enumerate(loaded):
        if path.name == refusal_path_name:
            continue
        for ri, rec in enumerate(recs):
            av = rec.get("avoid_examples")
            if not isinstance(av, list):
                continue
            rid = str(rec.get("id"))
            for ai, ex in enumerate(av):
                if not isinstance(ex, str):
                    continue
                if (rid, ai) in overrides:
                    continue
                all_items.append((fi, ri, ai, ex))

    end3_pre = Counter(_ending3(t[3]) for t in all_items)
    prefix3_pre = Counter(_prefix3(t[3]) for t in all_items)

    target: set[tuple[int, int, int]] = set()
    for fi, ri, ai, ex in all_items:
        reasons = []
        if BAD_BOILERPLATE_RE.search(ex):
            reasons.append("bad_pattern")
        if _prefix3(ex) in BAD_PREFIXES:
            reasons.append("bad_prefix")
        for r in reasons:
            target.add((fi, ri, ai))
            report["target_reasons"][r] += 1
    # 어미 프레임 상한 초과분: 파일 순서대로 CAP_END3 개까지만 유지
    kept_end: Counter[str] = Counter()
    for fi, ri, ai, ex in all_items:
        frame = _ending3(ex)
        if end3_pre[frame] <= CAP_END3:
            continue
        if (fi, ri, ai) in target:
            continue
        kept_end[frame] += 1
        if kept_end[frame] > CAP_END3:
            target.add((fi, ri, ai))
            report["target_reasons"]["ending_over_cap"] += 1

    # 4) 고정 항목 기준 카운터
    global_counts: Counter[str] = Counter()
    end3_counts: Counter[str] = Counter()
    prefix3_counts: Counter[str] = Counter()
    file_skel: dict[int, Counter[str]] = defaultdict(Counter)
    for fi, (path, _track, recs) in enumerate(loaded):
        for ri, rec in enumerate(recs):
            av = rec.get("avoid_examples")
            if not isinstance(av, list):
                continue
            for ai, ex in enumerate(av):
                if not isinstance(ex, str):
                    continue
                if (fi, ri, ai) in target:
                    continue
                global_counts[ex] += 1
                end3_counts[_ending3(ex)] += 1
                prefix3_counts[_prefix3(ex)] += 1
                file_skel[fi][V.normalize_avoid_skeleton(ex, rec)] += 1

    picker = CandidatePicker(global_counts, end3_counts, prefix3_counts)

    # 5) 대상 항목 교체
    for fi, (path, track, recs) in enumerate(loaded):
        if path.name == refusal_path_name:
            continue
        file_replaced = 0
        for ri, rec in enumerate(recs):
            av = rec.get("avoid_examples")
            if not isinstance(av, list):
                continue
            target_indices = [ai for ai in range(len(av)) if (fi, ri, ai) in target]
            if not target_indices:
                continue
            rid = str(rec.get("id"))
            golds = _record_golds(track, rec)
            kept_av = [av[i] for i in range(len(av)) if i not in target_indices and isinstance(av[i], str)]
            need_keyword = False
            if path.name == "short_reactions_v9.jsonl":
                if not any(any(k in a for k in SHORT_REACTION_KWS) for a in kept_av):
                    need_keyword = True
            existing = set(kept_av)
            key_idx = target_indices[-1]
            for ai in target_indices:
                key = f"{rid}#{ai}"
                keyword_only = need_keyword and ai == key_idx
                cand = picker.pick(
                    track,
                    rec,
                    key=key,
                    existing=existing,
                    file_skel=file_skel[fi],
                    golds=golds,
                    keyword_only=keyword_only,
                )
                av[ai] = cand
                existing.add(cand)
                picker.commit(cand, rec, file_skel=file_skel[fi])
                file_replaced += 1
                report["replaced_total"] += 1
            report["replaced_records"] += 1
            if len(report["samples"]) < 40:
                report["samples"].append((rid, list(av)))
        if file_replaced:
            report["replaced_per_file"][path.name] = file_replaced

    # 6) after 카운트
    for path, _track, recs in loaded:
        is_refusal = path.name == refusal_path_name
        for rec in recs:
            av = rec.get("avoid_examples")
            if not isinstance(av, list):
                continue
            if is_refusal and any(
                AI_REGRESSION_MARKER_RE.search(a) for a in av if isinstance(a, str)
            ):
                report["refusal_marker_after"] += 1
            for ex in av:
                if not isinstance(ex, str):
                    continue
                if BAD_BOILERPLATE_RE.search(ex):
                    report["avoid_after"]["bad_boilerplate"] += 1
                if _prefix3(ex) in BAD_PREFIXES:
                    report["avoid_after"]["bad_prefix"] += 1

    if apply:
        for path, _track, recs in loaded:
            path.write_text(_dump_records(recs), encoding="utf-8")

    return report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="ko-maltu-db v1.3.0 고퀄화 마이그레이션")
    ap.add_argument("--data-dir", type=Path, default=DATA_DIR)
    ap.add_argument("--check", action="store_true", help="파일을 쓰지 않고 현황만 출력")
    ap.add_argument("--samples", type=int, default=10)
    args = ap.parse_args(argv)

    report = migrate(args.data_dir, apply=not args.check)
    print(f"{'CHECK' if args.check else 'DONE'}: {report['files']} file(s)")
    print(f"text_fixed={report['text_fixed']} category_fixed={report['category_fixed']} avoid_override={report['avoid_override']}")
    print(
        f"refusal: records={report['refusal_records']} "
        f"AI-marker coverage {report['refusal_marker_before']}/120 -> {report['refusal_marker_after']}/120"
    )
    print(f"replaced: {report['replaced_total']} avoid_examples across {report['replaced_records']} records")
    print("reasons:", dict(report["target_reasons"]))
    print("after remaining:", dict(report["avoid_after"]))
    for name in sorted(report["replaced_per_file"]):
        print(f"  {name}: {report['replaced_per_file'][name]}")
    print(f"\n[샘플 {args.samples}건]")
    for rid, av in report["samples"][: args.samples]:
        print(f"  {rid}: {av}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
