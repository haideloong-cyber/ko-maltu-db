#!/usr/bin/env python3
"""ko-maltu-db 경량 스타일·번역투 평가 하네스 (표준 라이브러리만 사용, 외부 의존성 0).

기준 데이터셋(`data/**/*.jsonl`)의 레코드와 예측 결과(`id` → 문장)를 매칭해
세 가지 지표를 계산한다.

1. `avoid_examples` 회피율
   - 예측문이 해당 레코드 `avoid_examples`의 번역투 문장을 그대로 포함(또는 동일하게) 쓰거나,
   - 정답(`text`)에는 없는 `avoid_examples` 고유 4-gram(번역투 핵심 구문)을 절반 이상
     겹쳐 쓰면 위반으로 본다.
2. 스타일 어미 적합도
   - `style`별 기대 종결어미·표식 패턴(`STYLE_PATTERNS`)에 하나 이상 맞는 비율.
   - `chat_short`은 35자 이하의 짧은 메신저 문장도 적합으로 인정한다.
   - 스타일 그룹(일상 18종 / 캐릭터·사투리 12종 / 콘셉트 6종)별 요약도 함께 출력한다.
3. `base_text` 복사 회피율
   - 예측문이 `base_text`와 같으면(앞뒤·중복 공백만 무시) 복사 위반.

사용:
    python3 scripts/eval_style.py --self-test
    python3 scripts/eval_style.py --predictions preds.jsonl
    python3 scripts/eval_style.py --predictions preds.jsonl --show-violations 20
    python3 scripts/eval_style.py --predictions preds.jsonl --json report.json

예측 JSONL 형식(한 줄에 하나):
    {"id": "s0001_polite_neutral", "text": "..."}
    {"id": "s0001_polite_neutral", "pred": "..."}
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"

# 말투별 기대 종결어미·표식 패턴(정규식, 하나라도 search되면 적합).
# 데이터셋 골드 문장을 기준으로 재현율 위주로 설계했으며 말투 분류기가 아니라
# "해당 말투의 어미·표식이 나왔는가"를 보는 경량 휴리스틱이다.

STYLE_PATTERNS: dict[str, list[str]] = {
    'boss_oldschool': [
        '(거,|야지|했나|군|겠군|이리|해라|봐라|고만|두고|한잔|후배|팀|일은|마무리하고|들어가게|챙겨|해 주고|어때|그려|하게|했어|하나|맡겨|치고|나와|보게|주게|하네|했지|겠어|할 걸세|내가|자네|했나\\?|오랜만이야|먹었고|빼 주고|나와|다녀야 해|믿는 구석|사야겠군|잘하고 있으니까|맛집이지|알아보게|빨리 와|세상에|연락하고|잘하면 되지|금방 가게|먹어야지|끊게|남겨 둬야지|곤란해|내리니까|챙겨 가게|쉬어야겠어|들어가야지|돌려주지|하겠군|마라|줘라|둬라|다오|하자|보자|가자|낫지|좋지|겠구나|고맙다|미안하다|어렵다|아프다|된다|있다|없다|구나|하네|하구나|이네|해야 해|받아라|가져와라|지켜라|괜찮아|낫다|일세|연락해 ?봐|해봐)',
    ],
    'casual_blunt': [
        '(요|죠|니다|습니다|어|아|야|지|자|해|돼|와|봐|줘|마|나|네|거|듯|게|라|겠다|겠어|겨|냐|냄|음|함|임|다|래\\?|어서)[\\s.?!~…)]*$',
    ],
    'casual_friend': [
        '(어|아|야|지|자|까|해|돼|와|봐|줘|게|데|냐|니|네|군|요|죠|미안|살게|줄게|놓을게|할게|갈게|할까|어때|됐어|했어|왔어|줄래|거야|잖아|인데|거든|거지|배불러|좋겠어|돼\\?|지내|내\\?|둬|서)[\\s.?!~…)]*$',  # v1.4.2: 청유 '~둬' 허용
    ],
    'casual_playful': [
        '(ㅋ+|ㅎ+|!!|!|~|내가|쏠게|줄게|모집|해 볼게|대박|미쳤|최고|최강|완전|진짜|드립|ㅠ|하하|히히|호호|후후|허허|아휴|으휴|하아|아이고|지정되나요\\?|되나요\\?)'  # v1.4.1: spoken 채널은 ㅋㅋ 대신 구두 웃음·숨 표기를 허용,
    ],
    'casual_shy': [
        '(혹시|그게|저기|…|\\.\\.\\.|으면 좋겠|괜찮을까|죄송|미안|걱정|조심|어려우면|안 해도|바보 같|부끄|떨려|았으면|했으면|까요|을까요|게요|어요|해요|돼요|겠어요)',
    ],
    'chat_short': [
        '(ㅋㅋ|ㅊㅋ|ㄱㅅ|ㅠ|ㅇㅋ|아님|가능\\?|됨\\?|있음\\?|없음|미안|나요\\?|주세요|하자|보자|갈게|할게|쓸게|삼|임|쏨|올림|고고|ㅇㅇ|응|됨|가능|안 됨|나감|했음|갔음|함|중|임\\.|보냄|확인좀|땡김|집ㅋ|감!!|공유드려요|OK|\\d건|어요|해요|돼요|예요)',
    ],
    'chuuni_dramatic': [
        '(크큭|운명|어둠|봉인|지배자|계약|하마|느니라|군\\.\\.\\.|이지|하라|각오|해방|심연|마왕|전설|깨달아라|인간이여|흥)',
    ],
    'customer_support': [
        '(네,|네\\.|안녕하세요|도와드리|안내|가능합니다|가능하|확인해|말씀|문의|감사합니다|죄송합니다|주세요|하시면|드릴게요|드립니다|접수|예약|처리|도와|편하세요|괜찮으세요|남겨 주시|알려 주시|이용해|가능하신|도와드릴|보내 드리|걸어 드리|바꿔 드리|환불|교환해 드리|할인|도움|연결해 드리|변경해 드리|확인 후)',
    ],
    'developer_slang': [
        '(리팩토링|핫픽스|롤백|사이드이펙트|빌드|머지|커밋|배포|로그|버그|서버|API|디버깅|레거시|트래픽|캐시|스프린트|이슈|개발|테스트|코드|PR|푸시|브랜치|런타임|메모리|유지보수|ETA|인증|알림|공유해요|로그아웃|강제 종료|리뷰|패치|버전|오류|예외|쿼리|스키마|세션|토큰|끊어|앉으세요|돌려드릴게요)',
    ],
    'dialect_chungcheong': [
        '(유|슈|겨\\?|여까지|뭔 일|그려유|하셔유|해유|했지유|시유|셔유|었어유|돼유|어유|네유|셔요|하슈|가시유|맛나유|좋아유|그려요|할까유|이신가유|왔슈|거유)',
    ],
    'dialect_gangwon': [
        '(시우|소\\.|마카|고맙소|하우|래요\\?|재\\?|하오|겠소|먹었나|왔나|하십시오|시소|하시우|계시우|가시우|봤나|하시소|가시오|먹어요|좋아요|있나|했나|하시구려|그려요|오세요)',
    ],
    'dialect_gyeongsang': [
        '(나\\?|노\\?|이소|심더|했나|묵|퍼뜩|단디|마이|와라|가라|겠다|봐라|있나|카이|하모|아따|니께|빼 주|이서|아이다|맞나|하는기라|했데이|하이소|가이소|주이소|묵어라|했는가|안 카나|모르겠다|그래라|왔나\\?|이라노|놀랐다|신경 쓰지 마라|기다렸나|잘하고 있다|알아봐라|퍼뜩 와라|챙겨 주이소|연락 주이소|늦겠다|갈게|든든하다|미안하다|분위기 있다|우산 단디|내린다|챙겨 가라|기운이 하나도 없다|좋다|자야겠다|돌려줄게|해결됐습니다)',
    ],
    'dialect_jeju': [
        '(수다|수꽈|우다|우꽈|ㅂ서|십서|줍서|혼저|호꼼|하영|고치|맨도롱|마씸|우예|쿠도|수다예|하우다|고만|수과|하수다|되수다|있수다|먹었수다|가십서|오십서|하십서|맞수꽈|어디 감수꽈)',
    ],
    'dialect_jeolla': [
        '(잉|여\\b|쇼\\b|묵|그려|아따|시방|잖아요|했제|되제|봐라|줘잉|당께|입씨|하소|라우|것이여|했어유|가쇼|하쇼|먹어라|그랑께|이라우|라요|잔디|많이|오메|아이고|다녀요|해결됐어|기다렸제|쉬어|잘하고 있어|묵어 봐|어렵겠다|양해해 줘|빨리 와라|간이 다 떨어졌어|챙겨 줘잉|연락하고|신경 쓰지 마라|늦겠어|갈게|든든해|미안하다잉|분위기 그려|우산 챙겨 가야|내릴게|챙겨 가|피곤하다|좋다|자야겠다|돌려줄게|있겠어|제(?=[,.!?…~]|$)|허벌|말허|는디|은디|잖여|했어여|어여|당(?=[,.!?…~]|$)|주쇼|보쇼|앉으쇼|세여|어라우|할랑가|오소|주소|다우|하제|받어라우|줘라우|줘라잉|모르겠당|가야제|있제|챙겨 가야제)',
    ],
    'dry_logical': [
        '(습니다|입니다|합니다|됩니다|까요|나요|서요|주세요|부탁드립니다|죠|니다)[.?!…]*$',
        '(우선|기준|때문|정리하면|비교|순서|결론|예정|가능합니다|필요합니다|재고|확인 필요|이후면|안에)',
        '(수도요|어요|해요)[.?!…]*$',
    ],
    'elder_grandma': [
        '(아이고|어머|란다|려무나|먹었어|챙겨|손주|별일 없었어|그려|다녀와|해 줘요|빼 줘|많이 사|괜찮단다|걱정 말어라|했어\\?|이네|구나|단다|렴|어서 와|밥은 먹었어|먹어|해 줘|챙겨 먹어|살펴|안부|그래|다행|고마워|미안해|힘내|천천히|나와|다녀|놓이네|기다렸어|풀리네|서둘러라|연락하고|신경 쓰지 마|기다려 줘|끝이야|속상하다|챙겨 가려무나|푹 쉬어|돌려줄게|앉아 계세요|내려|아이구|겠니|있니|없니|하니|먹니|왔어|갔어|좋다|좋네|아프네|아파|땡기네|줄게|놓을게|할게|모이면|되겠니|거라|어라|하려고|그러는데|수월했어|기특하|맛있|미안하다|고맙다|부탁한다|있어\\.|없어\\.)',
    ],
    'elder_grandpa': [
        '(구먼|하게|했나|묵었나|별고|마음 놓고|그리 가면|보게|좋네|겠어|늘그막|내려가세|하세|고맙네|미안하네|그려|앉게|먹게|주게|하지|말게|돈은|조심히|연락하게|알겠나|있나|거야|낼세|오게나|와|놀랐네|챙겨 주게|주고|아니야|밝아 보이네|온다더군|괜찮네|두게|돌려주겠네|자야겠어|풀렸어|봤네|기다렸겠구먼|있어|잘하고)',
    ],
    'empathy_care': [
        '(속상|힘들|고생|괜찮|그럴 수|이해|마음|기운|쉬어|털어놓|위로|토닥|많이|얼마나|알 것 같|고마워|미안|걱정|안타깝|기죽지|힘내|감동|다 읽었어|고민 많이|수고 많았|축하|잘될 거야|믿고|편하게|억울|허무|힘 빠|잘하고|응원|기뻐|행복|고생했|어려웠|힘드셨|잘 버텨|했겠다|설치|보고 싶|아깝|당황|서운|부탁드려|좋을까|있을까요|해서요|그래|바빴|틀림없|괜찮아|기다렸|고민|챙겨|조심|편히|천천히|어색|긴장|따뜻하게|감사해요|빡빡|무리하게|편한 날|맞춰 보자|가능할까요|싶은데)',
    ],
    'energetic_extrovert': [
        '(!|!!|ㅋㅋ|대박|진짜|완전|미쳤다|최고|가자|고고|와!|야!|헐|감동|수다 떨자|신나|좋아!|최고야|사 줄게|할 수 있어|기운 내|힘내)',
    ],
    'formal_deferential': [
        '(습니다|습니까|하십시오|하시오|옵소서|여쭙|시오|보고드리|연락드리|말씀드리|드립니다|바랍니다|합니다|하십니까|보냅니다)',
    ],
    'formal_soft': [
        '[요죠][.?!…~)\\s]*$|[가-힣]까[.?!…~)\\s]*$',
        '니다[.?!…~)\\s]*$',
        '(부탁드립니다|공유|안내|드리겠습니다)',
    ],
    'historical_gentle': [
        '(하오|이오|겠소|소서|시오|구려|하시게|마오|구먼|이옵소서|터이오|하시겠소|잊지 않겠소|고맙소|미안하오|그대|허허|한 조각|손수|하시오|이리 오|받도록|먹도록|하겠소|이겠소|소이다|하오니|지냈소|없이 지냈|반갑기)',
    ],
    'historical_king': [
        '(과인|거라|노라|니라|구나|으라|도다|말라|무엄|윤허|어허|정녕|묻노라|알거라|하거라|하느니라|궁금하노라|허락하거라|엎드려|네 이르노라|근하노라)',
    ],
    'historical_scholar': [
        '(하오|이오|시오|소서|구려|겠소|이옵소서|터이오|하시게|은혜|잊지 않겠소|번거로|말아야 할 터|이리 오|하시옵소서|이겠소이다|하오이다|할 터이오|부탁드리옵|하시지요|이로소이다|하겠사오니)',
    ],
    'market_merchant': [
        '(사장님|단골|많이 사|값|빼 주|드셔|봐요|이리 와|덤|싱싱|오늘 들어온|골라 가|드릴게요|이고요|예요|세요|보세요|주세요|해요|어요|게요|드세요|맛보|골라|정육|반찬|과일|채소|근|원|맛이 끝내줘요|딱이지요|끓여서)',
    ],
    'office_meme': [
        '(칼퇴|월급루팡|현타|넵|ㅋㅋ|이건 좀|슬랙|야근|회의|출근|퇴근|월급|사수|팀장|보고서|기안|결재|워라밸|회식|원격|재택|점심|오후|퇴근하고|금요일|주말|연차|게시판|사무실|하하|히히|호호|후후|허허|아휴|으휴|하아|아이고)'  # v1.4.2: 사내 게시판·사무실 어휘 허용,  # v1.4.1: spoken 웃음·숨 표기도 허용,
    ],
    'parttime_clerk': [
        '(아,|안녕하세요|포장|결제|드셔|드릴게요|있어요|해요|습니다|감사합니다|편의점|매장|영수증|봉투|담아 드|선택해|말씀해|주세요|카페|음료|주문|픽업|포인트|적립|할인|현금|카드|교환|환불|와이파이|화장실|먹고 가|가져가|드시고|어때요|추운|춥더라고요|입고 나오세요|놀랐어요|생각날 것 같아요|챙기세요|앉으세요|설렙니다|돌려드릴게요|고마워요|죄송합니다|양해해|쉬어요|왔어요|갔어요|연락 주세요|신경 쓰지 마세요|금방 갈게요|분위기 있어요|알려 드려요|피곤해요|빨리 와 주세요|드셔 보세요|그래요|돼요|보세요|드려요|드릴게요|드릴까요|하세요|가세요|오세요|계세요|예요|이에요|거예요|거죠|잖아요|네요|았어요|었어요|했어요|할게요|볼게요|갈게요|올게요|좋아요|많아요|적어요|쉬워요|무료예요|었죠|했죠|이죠|죠)',
    ],
    'polite_neutral': [
        '[요죠][.?!…~)\\s]*$|[가-힣]까[.?!…~)\\s]*$',
    ],
    'polite_warm': [
        '[요죠][.?!…~)\\s]*$|[가-힣]까[.?!…~)\\s]*$',
        '니다[.?!…~)\\s]*$',
    ],
    'robot_concise': [
        '(요청|필요|확인|완료|예정|대기|감사|보고|접수|회신|처리|재제출|송금|발송|도착|출발|중단|진행|가능|불가|안내|요망|확인됨|오류|변경|취소|정산|교환|환불|감사드립니다|권고|존재|구매|인사|참여자|신규)[.\\s]*$',
        '(감사드립니다|권고|구매 요청|인사\\.|재제출|확인\\.|요청:|필요:)',
    ],
    'senior_blunt': [
        '(다|어라|해라|먹어|와라|마라|란다|겠다|이야|없다|돼|해|봐라|거라|아니다|왔나|있나|간다|준다|있다|싶다|보자|두라|나\\?|냐\\?|군\\.?|여라|겠군|두고 가|먹고 자|하던 대로|별거 아니다|별일 아니다|챙겨 와라|사 와라|거들어라|채워 와라|요|죠|니다|습니다|어서|모르겠어|같아서|주세요|하세요|해요|반갑습니다|부탁해요|줘라|줘|미안|사냐|다오)[\\s.?!]*$',  # v1.4.2: 투박한 부탁 어미 '~다오' 허용
    ],
    'senior_warm': [
        '(하게|그려|겠니|해라|어라|먹어|구나|거야|란다|지|야|니|단다|려무나|게나|보게|구려|더라|었어|겠어|했지|줄 수 있겠니|하는 거야|챙겨 먹어|말아라|해 줘라|주려무나|했니\\?|있겠니\\?|있겠나\\?|보겠니\\?|요|죠|니다|좋을까|될까|어때|안녕하세요|어|다|라|게|자|보자|오너라|있나|한다|많았어|수고했어|해도 된다|데려오고|할게|갈게|서)[\\s.?!]*$',
    ],
    'sports_caster': [
        '(!|자,|결정적|시작됩니다|완벽합니다|갑니다|이어집니다|중계|여기서|아~|정확한|해설|들어갑니다|나왔습니다|터집니다|성공입니다|실패입니다|역시|정말 대단합니다)',
    ],
    'taxi_driver': [
        '(어이구|뵙네요|가시면|보여요|요금|목적지|안전하게|천천히|내리실|세워 드릴|빠르게|막히|사거리|직진|우회전|좌회전|이에요|죠|가세요|나와요|태워|모시|도착|카드|현금|영수증|좀 더 가|여기서|그쪽|어디|정류장|역|병원|공항|터미널|주세요|하세요|습니다|니다|해요|어요|드세요|하고요|좋죠|끊으세요|여쭤보세요|챙겨|알려 드려요|뵙죠|놓쳤어요|자책하지|풀려요|좋죠|내려요|피곤합니다|들어가야겠습니다|돌려드릴게요|세요)',
    ],
    'teen_casual': [
        '(헐|대박|ㅋㅋ|ㅇㅋ|ㄱㅅ|완전|레전드|오랜만|진짜|미쳤|짱|학생|반|시험|학교|쌤|과제|숙제|수업|친구|놀자|가자|먹자|알았어|응|수고|파이팅|화이팅|죄송해요|어려워|이해해 줘|빨리 와|왜 그래|연락해|신경 쓰지 마|금방 감|땡기지 않냐|꺼져|먹어|돼요|올게요|죽겠어|잘 됐어|미안해|쉬어|있어|우산 챙겨|내려요|챙겨 가|녹는다|자야지|돌려드릴게요|그냥|맞아|좋아|주세요|해요|해 보세요|해 볼게요|하하|히히|호호|후후|허허|아휴|으휴|하아|아이고)'  # v1.4.2: '~해 보세요/해 볼게요' 허용  # v1.4.1: spoken 웃음·숨 표기도 허용,
    ],
    'witty_deadpan': [
        '(칩시다|모양입니다|드립니다|감사하겠습니다|자취|모집|라는|네요|시죠|겠습니다|지요|만점|생산적|브랜드|셈입니다|겁니다|아닙니다|겠죠|겠네요|하시죠|아니겠습니까|겠습니까|답니다|던가요|지갑|휴가를 가서|정상인가요|스팸함|박스|날짜부터|박아|구경|시인|연장|알아보시죠|반납하겠습니다|드립니다|있습니다|습니다|입니다|합니다|주세요|할까요|주시겠어요|건 아니지|해 줘|다닐래|해 주시고|놓자|받겠습니까)',
    ],
}


# 스타일 코드의 큰 묶음(분류표 taxonomy.md 기준).
CORE_STYLES = [
    "polite_neutral",
    "polite_warm",
    "formal_deferential",
    "formal_soft",
    "casual_friend",
    "casual_playful",
    "casual_blunt",
    "casual_shy",
    "chat_short",
    "senior_warm",
    "senior_blunt",
    "energetic_extrovert",
    "dry_logical",
    "empathy_care",
    "witty_deadpan",
    "customer_support",
    "historical_gentle",
    "robot_concise",
]
CHARACTER_DIALECT_STYLES = [
    "elder_grandma",
    "elder_grandpa",
    "market_merchant",
    "taxi_driver",
    "parttime_clerk",
    "boss_oldschool",
    "teen_casual",
    "dialect_gyeongsang",
    "dialect_jeolla",
    "dialect_chungcheong",
    "dialect_gangwon",
    "dialect_jeju",
]
CONCEPT_STYLES = [
    "historical_king",
    "historical_scholar",
    "chuuni_dramatic",
    "sports_caster",
    "developer_slang",
    "office_meme",
]
STYLE_GROUPS: dict[str, list[str]] = {
    "일상 18종": CORE_STYLES,
    "캐릭터·사투리 12종": CHARACTER_DIALECT_STYLES,
    "콘셉트 6종": CONCEPT_STYLES,
}

# 이 글자 수 이하의 짧은 메신저 문장은 어미와 무관하게 해당 말투로 인정한다.
STYLE_MAX_CHARS: dict[str, int] = {"chat_short": 35}

_NORM_RE = re.compile(r"[^0-9a-z가-힣]")
_NGRAM_N = 4
PHRASE_OVERLAP_MIN_NOVEL = 3
PHRASE_OVERLAP_MIN_SHARED = 3
PHRASE_OVERLAP_RATIO = 0.5

_COMPILED_PATTERNS: dict[str, list[re.Pattern[str]]] = {
    style: [re.compile(p) for p in patterns] for style, patterns in STYLE_PATTERNS.items()
}


def normalize_text(text: str) -> str:
    """NFKC 정규화 후 소문자로 바꾸고 한글·영숫자만 남긴다."""
    return _NORM_RE.sub("", unicodedata.normalize("NFKC", text).lower())


def _ngrams(text: str, n: int = _NGRAM_N) -> set[str]:
    if len(text) < n:
        return set()
    return {text[i : i + n] for i in range(len(text) - n + 1)}


def load_records(data_dir: Path = DATA_DIR) -> dict[str, dict[str, Any]]:
    """data/ 아래 리라이트 트랙(트랙 A) JSONL을 읽어 id → 레코드 dict로 돌려준다.

    v0.4.0부터 data/에는 생성형(`generative/`)·멀티턴(`multiturn/`) 트랙이 추가되었다.
    이 평가 하네스의 세 지표(avoid_examples·style·base_text)는 리라이트 레코드
    (group_id와 base_text가 있는 레코드)를 기준으로 설계되었으므로 다른 트랙은 건너뛴다.
    """
    records: dict[str, dict[str, Any]] = {}
    for path in sorted(data_dir.rglob("*.jsonl")):
        rel_parts = path.resolve().relative_to(data_dir.resolve()).parts
        if rel_parts and rel_parts[0] == "sheets":
            # v0.7.0 캐릭터 시트(data/sheets/)는 리라이트 트랙 평가 대상이 아니다.
            continue
        with path.open(encoding="utf-8") as f:
            for line_no, raw in enumerate(f, start=1):
                line = raw.strip()
                if not line:
                    continue
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError as e:
                    raise SystemExit(f"{path}:{line_no}: invalid JSON ({e})")
                rec_id = rec.get("id")
                if not isinstance(rec_id, str):
                    raise SystemExit(f"{path}:{line_no}: record has no string 'id'")
                if "group_id" not in rec or "base_text" not in rec:
                    continue
                records[rec_id] = rec
    return records


def load_predictions(path: Path) -> list[dict[str, str]]:
    """예측 JSONL을 읽어 [{'id': ..., 'text': ...}] 형태로 돌려준다.

    각 줄은 `{"id": "...", "text": "..."}` 또는 `{"id": "...", "pred": "..."}` 형식.
    """
    predictions: list[dict[str, str]] = []
    with path.open(encoding="utf-8") as f:
        for line_no, raw in enumerate(f, start=1):
            line = raw.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError as e:
                raise SystemExit(f"{path}:{line_no}: invalid JSON ({e})")
            rec_id = obj.get("id") if isinstance(obj, dict) else None
            if isinstance(obj, dict):
                if "text" in obj:
                    text = obj.get("text")
                else:
                    text = obj.get("pred")
            else:
                text = None
            if not isinstance(rec_id, str) or not isinstance(text, str):
                raise SystemExit(
                    f"{path}:{line_no}: prediction must be an object with string 'id' "
                    "and string 'text' (or 'pred')"
                )
            predictions.append({"id": rec_id, "text": text})
    return predictions


def style_matches(style: str, text: str) -> bool:
    """예측문이 해당 말투의 기대 종결어미·표식에 맞는지 확인한다."""
    patterns = _COMPILED_PATTERNS.get(style)
    if patterns is None:
        return True
    if any(p.search(text) for p in patterns):
        return True
    max_chars = STYLE_MAX_CHARS.get(style)
    if max_chars is not None and len(text.strip()) <= max_chars:
        return True
    return False


def avoid_violations(pred_text: str, record: dict[str, Any]) -> list[dict[str, Any]]:
    """예측문이 레코드의 avoid_examples(번역투)를 재현했는지 검사한다.

    - exact : avoid_example 문장 전체가 예측문과 같거나(정규화 후) 그 안에 포함됨
    - phrase: 정답(text)에는 없는 avoid_example 고유 4-gram(핵심 구문)의 50% 이상을
              예측문이 그대로 겹쳐 씀(고유 4-gram 3개 이상, 겹침 3개 이상, 비율 0.5 이상)
    """
    pred_norm = normalize_text(pred_text)
    gold_norm = normalize_text(record.get("text", ""))
    pred_grams = _ngrams(pred_norm)
    gold_grams = _ngrams(gold_norm)
    violations: list[dict[str, Any]] = []
    for example in record.get("avoid_examples", []):
        if not isinstance(example, str):
            continue
        ex_norm = normalize_text(example)
        if not ex_norm:
            continue
        if ex_norm == pred_norm or (len(ex_norm) >= 4 and ex_norm in pred_norm):
            violations.append({"type": "exact", "avoid_example": example})
            continue
        novel = _ngrams(ex_norm) - gold_grams
        if len(novel) >= PHRASE_OVERLAP_MIN_NOVEL:
            shared = novel & pred_grams
            if (
                len(shared) >= PHRASE_OVERLAP_MIN_SHARED
                and len(shared) / len(novel) >= PHRASE_OVERLAP_RATIO
            ):
                violations.append(
                    {
                        "type": "phrase",
                        "avoid_example": example,
                        "overlap": round(len(shared) / len(novel), 3),
                    }
                )
    return violations


def _collapse_ws(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip())


def is_base_copy(pred_text: str, record: dict[str, Any]) -> bool:
    """예측문이 base_text를 그대로 복사했는지 확인한다(공백 차이만 무시)."""
    base = record.get("base_text", "")
    if not isinstance(base, str):
        return False
    return _collapse_ws(pred_text) == _collapse_ws(base)


def _rate(passed: int, total: int) -> float:
    return round(passed / total * 100.0, 1) if total else 0.0


def evaluate(
    predictions: list[dict[str, str]],
    records: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """예측 목록을 기준 데이터셋과 매칭해 지표를 계산한다."""
    total = len(predictions)
    matched = 0
    unmatched_ids: list[str] = []
    avoid_passed = 0
    style_passed = 0
    copy_passed = 0

    by_style: dict[str, dict[str, int]] = defaultdict(lambda: {"total": 0, "passed": 0})
    by_group: dict[str, dict[str, int]] = {
        name: {"total": 0, "passed": 0} for name in STYLE_GROUPS
    }
    style_to_group = {
        style: group for group, styles in STYLE_GROUPS.items() for style in styles
    }
    violations: list[dict[str, Any]] = []

    for pred in predictions:
        rec = records.get(pred["id"])
        if rec is None:
            unmatched_ids.append(pred["id"])
            continue
        matched += 1
        text = pred["text"]
        style = rec.get("style", "")

        avoid_bad = avoid_violations(text, rec)
        avoid_ok = not avoid_bad
        style_ok = style_matches(style, text)
        copy_bad = is_base_copy(text, rec)

        avoid_passed += int(avoid_ok)
        style_passed += int(style_ok)
        copy_passed += int(not copy_bad)

        by_style[style]["total"] += 1
        by_style[style]["passed"] += int(style_ok)
        group = style_to_group.get(style)
        if group is not None:
            by_group[group]["total"] += 1
            by_group[group]["passed"] += int(style_ok)

        if avoid_bad or not style_ok or copy_bad:
            violations.append(
                {
                    "id": pred["id"],
                    "style": style,
                    "avoid_ok": avoid_ok,
                    "avoid_violations": avoid_bad,
                    "style_ok": style_ok,
                    "base_copy": copy_bad,
                    "text": text,
                }
            )

    style_rows = []
    for style in sorted(by_style):
        s = by_style[style]
        style_rows.append(
            {
                "style": style,
                "total": s["total"],
                "passed": s["passed"],
                "rate": _rate(s["passed"], s["total"]),
            }
        )
    group_rows = []
    for name in STYLE_GROUPS:
        g = by_group[name]
        group_rows.append(
            {
                "group": name,
                "total": g["total"],
                "passed": g["passed"],
                "rate": _rate(g["passed"], g["total"]),
            }
        )

    return {
        "total_predictions": total,
        "matched": matched,
        "unmatched": total - matched,
        "unmatched_ids": unmatched_ids,
        "avoid": {
            "passed": avoid_passed,
            "total": matched,
            "rate": _rate(avoid_passed, matched),
        },
        "style": {
            "passed": style_passed,
            "total": matched,
            "rate": _rate(style_passed, matched),
            "by_style": style_rows,
            "by_group": group_rows,
        },
        "copy": {
            "passed": copy_passed,
            "total": matched,
            "rate": _rate(copy_passed, matched),
        },
        "violations": violations,
    }


def format_report(report: dict[str, Any], show_violations: int = 0) -> str:
    lines: list[str] = []
    add = lines.append
    add("## ko-maltu-db 스타일·번역투 평가")
    add("")
    add(f"- 예측 수: {report['total_predictions']:,}  /  매칭: {report['matched']:,}  /  미매칭: {report['unmatched']:,}")
    add(f"- **`avoid_examples` 회피율**: {report['avoid']['rate']:.1f}% ({report['avoid']['passed']:,}/{report['avoid']['total']:,})")
    add(f"- **스타일 어미 적합도**: {report['style']['rate']:.1f}% ({report['style']['passed']:,}/{report['style']['total']:,})")
    add(f"- **`base_text` 복사 회피율**: {report['copy']['rate']:.1f}% ({report['copy']['passed']:,}/{report['copy']['total']:,})")
    add("")
    add("### 스타일 그룹별 어미 적합도")
    add("")
    add("| 스타일 그룹 | 적합 | 전체 | 비율 |")
    add("| --- | ---: | ---: | ---: |")
    for row in report["style"]["by_group"]:
        add(f"| {row['group']} | {row['passed']:,} | {row['total']:,} | {row['rate']:.1f}% |")
    add("")
    add("### 말투별 어미 적합도")
    add("")
    add("| style | 적합 | 전체 | 비율 |")
    add("| --- | ---: | ---: | ---: |")
    for row in sorted(report["style"]["by_style"], key=lambda r: (r["rate"], r["style"])):
        add(f"| `{row['style']}` | {row['passed']:,} | {row['total']:,} | {row['rate']:.1f}% |")
    if report["unmatched_ids"]:
        add("")
        shown = ", ".join(report["unmatched_ids"][:10])
        suffix = " ..." if len(report["unmatched_ids"]) > 10 else ""
        add(f"미매칭 id(데이터셋에 없음): {shown}{suffix}")
    if show_violations > 0:
        add("")
        add(f"### 위반 예시 (최대 {show_violations}건)")
        add("")
        if not report["violations"]:
            add("위반 없음")
        for item in report["violations"][:show_violations]:
            reasons = []
            if not item["avoid_ok"]:
                kinds = ",".join(v["type"] for v in item["avoid_violations"])
                reasons.append(f"avoid_examples({kinds})")
            if not item["style_ok"]:
                reasons.append("스타일 어미 불일치")
            if item["base_copy"]:
                reasons.append("base_text 복사")
            add(f"- `{item['id']}` [{'; '.join(reasons)}]: {item['text']}")
    return "\n".join(lines)


def run_self_test(records: dict[str, dict[str, Any]]) -> int:
    """데이터셋 자체 레코드를 정답으로 넣어 하네스가 정상 채점되는지 확인한다."""
    if not records:
        print("self-test: no records found", file=sys.stderr)
        return 1
    gold_predictions = [{"id": rid, "text": rec["text"]} for rid, rec in records.items()]
    gold = evaluate(gold_predictions, records)

    # 탐지기 자체 검증(probe): base_text를 그대로 넣으면 복사로, avoid_examples를 그대로 넣으면
    # 번역투 위반으로 모두 잡혀야 한다.
    base_probe = evaluate(
        [{"id": rid, "text": rec["base_text"]} for rid, rec in records.items()], records
    )
    avoid_probe = evaluate(
        [{"id": rid, "text": rec["avoid_examples"][0]} for rid, rec in records.items()], records
    )

    print("[self-test] 데이터셋 골드 텍스트로 평가")
    print(format_report({**gold, "unmatched_ids": []}))
    print("")
    print("[probe] base_text를 그대로 예측으로 넣었을 때")
    print(f"  base_text 복사 회피율: {base_probe['copy']['rate']:.1f}% "
          f"(복사 탐지 {base_probe['copy']['total'] - base_probe['copy']['passed']:,}/{base_probe['copy']['total']:,})")
    print("[probe] avoid_examples[0]을 그대로 예측으로 넣었을 때")
    print(f"  avoid_examples 회피율: {avoid_probe['avoid']['rate']:.1f}% "
          f"(위반 탐지 {avoid_probe['avoid']['total'] - avoid_probe['avoid']['passed']:,}/{avoid_probe['avoid']['total']:,})")
    print("")

    checks = {
        "전체 레코드 매칭": gold["matched"] == len(records),
        "골드 avoid_examples 회피율 100%": gold["avoid"]["rate"] == 100.0,
        "골드 base_text 복사 회피율 100%": gold["copy"]["rate"] == 100.0,
        "probe: base_text 복사 전부 탐지": base_probe["copy"]["passed"] == 0,
        "probe: avoid_examples 전부 탐지": avoid_probe["avoid"]["passed"] == 0,
    }
    for name, ok in checks.items():
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}")
    all_ok = all(checks.values())
    print("")
    print("SELF-TEST PASS" if all_ok else "SELF-TEST FAIL")
    return 0 if all_ok else 1


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="ko-maltu-db 경량 스타일·번역투 평가 하네스 (avoid_examples 회피율, 스타일 어미 적합도, base_text 복사 회피율)"
    )
    ap.add_argument("--predictions", type=Path, help="예측 JSONL 파일 ({\"id\", \"text\"} 또는 {\"id\", \"pred\"})")
    ap.add_argument("--self-test", action="store_true", help="데이터셋 골드 텍스트로 자체 점검 실행")
    ap.add_argument("--data-dir", type=Path, default=DATA_DIR, help="기준 데이터 디렉터리 (기본: data/)")
    ap.add_argument("--show-violations", type=int, default=0, metavar="N", help="위반 예시를 최대 N건 출력")
    ap.add_argument("--json", type=Path, metavar="PATH", help="평가 결과를 JSON 파일로 저장")
    args = ap.parse_args(argv)

    records = load_records(args.data_dir)
    if not records:
        print(f"No .jsonl records found under {args.data_dir}", file=sys.stderr)
        return 1

    if args.self_test:
        return run_self_test(records)

    if not args.predictions:
        ap.error("--predictions is required unless --self-test is given")
    predictions = load_predictions(args.predictions)
    report = evaluate(predictions, records)
    print(format_report(report, show_violations=args.show_violations))

    if args.json:
        args.json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"\nWrote {args.json}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
