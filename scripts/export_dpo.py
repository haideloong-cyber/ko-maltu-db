#!/usr/bin/env python3
"""ko-maltu-db DPO 선호도 페어 변환기 (v0.8.0, 표준 라이브러리만 사용).

v0.8.0 핵심 변경
----------------
1. **DPO 리밸런싱** — v0.7.0의 19,144쌍은 `avoid_example`(번역투) 97.9% 편중이었습니다.
   v0.8.0은 시트 규칙 위반 반례(`wrong_addressing`·`taboo_word`·`modern_slang`·`ending_mismatch`)를
   시트 `sample_line` 1개씩(400쌍)뿐 아니라 **실제 3트랙 레코드(10,240건)의 상황·대화에 배정된
   캐릭터 시트를 적용해 대폭 증강**하고, 스플릿별로 시트 위반 반례 비중이 **30%(허용 25~35%)**가
   되도록 결정적으로 선별합니다.
2. **2단계 학습용 분리 출력 (`--stage 1|2|balanced|all`, 기본 `balanced`)**:
   - `--stage 1`  → `dist/dpo_stage1_translationese.jsonl` (train 스플릿, 번역투 `avoid_example` 전용)
   - `--stage 2`  → `dist/dpo_stage2_sheet_compliance.jsonl` (train 스플릿, 시트 위반 4종 전용)
   - `--stage balanced` (기본) → `dist/dpo_train_balanced.jsonl` + `dist/dpo_eval_unseen_balanced.jsonl`
   - `--stage all` → 위 4개 파일을 모두 출력

데이터 소스
-----------
1. `avoid_example` — 기존 3트랙 10,240건의 모든 `avoid_examples`를 `rejected`로 승격.
   `prompt`는 배정된 캐릭터 시트 + 해당 레코드의 SFT 사용자 프롬프트, `chosen`은 정답 발화
   (리라이트/생성형은 `text`, 멀티턴은 첫 응답자 B 턴), `rejected`는 `avoid_examples` 항목.
2. 시트 규칙 위반 합성 오답 4종 — `sample_line` 기반(시트당 1개씩 400쌍) + 실제 레코드 기반 증강:
   - `wrong_addressing`: 유효 호칭(`self_term`/`target_term`)을 `forbidden_terms`로 교체 (또는 삽입)
   - `taboo_word`: 세계관 금기어(현대 슬랭 제외)를 문장에 삽입
   - `modern_slang`: 현대 슬랭을 문장에 삽입
   - `ending_mismatch`: 허용 종결어미를 `forbidden_endings`로 교체
   합성 반례는 `chosen`이 해당 지표에서 깨끗한 레코드만 골라 만들고, 생성 직후
   `sheet_lib.analyze_text`로 의도한 위반이 실제 검출되는지 확인한 뒤 채택합니다.

출력 레코드 형식 (한 줄에 하나)
--------------------------------
`{"prompt", "chosen", "rejected", "rejection_type", "sheet_id", "split"}`

사용:
    python3 scripts/export_dpo.py --stage all          # 4개 파일 모두 (v0.8.0 기본 배포)
    python3 scripts/export_dpo.py                      # balanced 2개 파일
    python3 scripts/export_dpo.py --stage 1            # 번역투 전용 (train)
    python3 scripts/export_dpo.py --stage 2            # 시트 준수 전용 (train)
    python3 scripts/export_dpo.py --sheet-split eval_unseen --out dist/eval.jsonl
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

import export_sft as sft
import sheet_lib as sheetlib

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DEFAULT_OUT_DIR = ROOT / "dist"

SHEET_SPLIT_CHOICES: tuple[str, ...] = ("train", "eval_unseen", "all")
SHEET_FORMAT_CHOICES: tuple[str, ...] = ("text", "json")
STAGE_CHOICES: tuple[str, ...] = ("1", "2", "balanced", "all")
SHEET_VIOLATION_TYPES: tuple[str, ...] = (
    "wrong_addressing",
    "taboo_word",
    "modern_slang",
    "ending_mismatch",
)
REJECTION_TYPES: tuple[str, ...] = ("avoid_example",) + SHEET_VIOLATION_TYPES
DEFAULT_TARGET_SHARE: float = 0.30
TARGET_SHARE_RANGE: tuple[float, float] = (0.25, 0.35)


def _first_assistant_text(track: str, rec: dict[str, Any]) -> str:
    if track == "multiturn":
        turns = rec.get("turns")
        if isinstance(turns, list):
            for turn in turns:
                if isinstance(turn, dict) and turn.get("speaker") == "B" and isinstance(turn.get("text"), str):
                    return turn["text"]
        return ""
    text = rec.get("text")
    return text if isinstance(text, str) else ""


def build_prompt(track: str, rec: dict[str, Any], sheet: dict[str, Any], sheet_format: str = "text") -> str:
    """DPO prompt: 캐릭터 시트 + 레코드의 태스크 컨텍스트."""
    block = sheetlib.render_sheet(sheet, sheet_format)
    messages = sft.record_messages(track, rec)
    if track == "multiturn":
        context = messages[0]["content"]
        first_user = messages[1]["content"] if len(messages) > 1 else ""
        return (
            block
            + "\n\n"
            + context
            + "\n\n[A] "
            + first_user
            + "\n→ [B]의 다음 응답을 캐릭터 시트 규칙에 맞게 이어서 써 주세요."
        )
    user_content = messages[1]["content"] if len(messages) > 1 else ""
    return block + "\n\n[요청]\n" + user_content


def synthetic_prompt(sheet: dict[str, Any], sheet_format: str = "text") -> str:
    block = sheetlib.render_sheet(sheet, sheet_format)
    rules = sheet.get("addressing_rules", {})
    request = (
        "[요청]\n"
        f"{sheet.get('name', '')}이(가) {sheet.get('relationship', '')} 관계에서 "
        f"{rules.get('target_term', '')}에게 건네는 대표 대사 한 문장을, "
        "캐릭터 시트의 호칭·종결어미·금기어 규칙을 지켜 써 주세요."
    )
    return block + "\n\n" + request


def _strip_trailing_punct(text: str) -> str:
    return text.rstrip(" .?!~…\"'“”‘’()[]")


# v1.5.4: 시트 위반 hard-negative를 문법이 성립하는 문장으로 만들기 위한 도우미들.
_HANGUL_PARTICLES: tuple[str, ...] = (
    "에게서", "에게", "한테", "에서", "으로", "까지", "부터",
    "은", "는", "이", "가", "을", "를", "의", "에", "께", "도", "만", "와", "과",
)
_EDGE_PUNCT = ",.!?…~\"'“”‘’()[]"
# v1.5.7: DPO rejected 첫 글자 쏠림(이/오/아) 회복 — 이 문자로 시작하는 chosen은
# 접두·호명 배치를 선택해 첫 글자를 다른 음절로 분산한다.
# v1.5.8: `안`(안녕하세요 380쌍 → 첫 어절 top-1)과 `그`(그 648쌍 → 첫 글자 top-1)도
# 무거운 첫 글자로 편입해 접두·호명 배치로 분산한다.
_HEAVY_FIRST_CHARS: frozenset[str] = frozenset({"이", "오", "아", "안", "그"})
_NOUN_STOPWORDS: frozenset[str] = frozenset({
    "오늘", "내일", "어제", "지금", "이번", "다음", "주말", "오후", "오전", "정말", "너무",
    "좀", "한번", "하나", "둘", "셋", "네", "다섯", "여섯", "일곱", "여덟", "아홉", "열",
    "안녕하세요", "저기요", "있어요", "있습니다", "합니다", "이에요", "예요", "수", "거",
    "것", "때", "중", "혹시", "잠시", "조금", "진짜", "완전", "다들", "우리", "저희",
    # v1.5.6: 부사·대명사·지시어·감탄사 — 명사 자리에 들어가면 "많이→드래곤은" 같은 이질 치환이 된다
    "이거", "그거", "저거", "여기", "거기", "저기", "아무", "뭐", "누구", "어디", "어느", "무슨",
    "많이", "일찍", "아직", "금방", "바로", "새로", "서로", "같이", "특히", "크게", "먼저", "벌써",
    "잠깐", "아주", "매우", "계속", "다시", "자꾸", "항상", "가끔", "이제", "요즘", "빨리", "늦게",
    "함께", "따로", "모두", "이런", "그런", "저런", "어떤", "매일", "혼자", "직접", "역시", "아마",
    "이따", "곧", "또", "안", "못", "잘", "더", "덜", "예", "아", "어", "음", "와", "오", "헐",
    "아이고", "어머", "야", "자", "이봐요", "그래서", "그리고", "그러면", "그냥", "당장", "이미", "아까",
})
# v1.5.5: 금기어 치환 슬롯 보호 목록 — 시간·장소·신체·추상·부사 어절을 명사 자리에서 제외해
# "덕분에→마법에", "오후에→드래곤에", "허리가→마법이" 같은 문맥 이질성 치환을 줄인다.
_PROTECTED_SLOT_NOUNS: frozenset[str] = frozenset({
    # 시간·날짜
    "오늘", "내일", "어제", "지금", "방금", "아까", "이번", "다음", "지난", "주말", "주중", "평일",
    "오전", "오후", "아침", "점심", "저녁", "밤", "낮", "새벽", "하루", "이틀", "사흘", "일주일",
    "한 달", "올해", "작년", "내년", "시간", "분", "시", "날", "요일", "월요일", "화요일", "수요일",
    "목요일", "금요일", "토요일", "일요일", "주", "달", "월", "년", "때", "동안", "그동안", "오랜만에",
    # 장소
    "여기", "거기", "저기", "앞", "뒤", "옆", "위", "아래", "안", "밖", "안쪽", "바깥", "동네", "집",
    "회사", "학교", "병원", "가게", "매장", "시장", "카페", "식당", "은행", "역", "공항", "정류장",
    "사무실", "자리", "길", "편의점", "미용실", "세탁소", "도서관", "수영장", "주차장", "펜션",
    # 신체
    "허리", "머리", "배", "다리", "어깨", "목", "등", "손", "발", "눈", "귀", "코", "이", "팔",
    "무릎", "가슴", "속", "얼굴", "피부", "기운", "몸",
    # 추상·사건·말
    "상황", "문제", "요청", "확인", "가능", "여부", "일정", "예약", "주문", "배송", "금액", "비용",
    "절차", "방법", "내용", "사항", "정보", "안내", "연락", "질문", "답변", "말", "이야기", "얘기",
    "생각", "기분", "마음", "느낌", "계획", "결정", "선택", "이유", "사유", "조건", "기준", "규정",
    "결과", "처리", "조치", "준비", "도움", "부탁", "감사", "사과", "양해", "약속", "기회", "관련",
    "덕분", "덕분에", "별일", "고생", "만큼", "정도", "느낌", "부분", "점", "거", "것", "수", "때문",
    "기준", "원인", "효과", "영향", "관심", "사정", "형편", "분위기", "표정", "목소리", "이름",
    "회비", "위약금", "환불금", "거스름돈", "요금", "값", "가격", "할인", "혜택", "포인트", "적립",
    "신경", "주차", "곳", "데", "편", "쪽", "소리", "얼굴", "표정", "눈치", "버릇", "습관", "정도",
    # v1.5.6: 단위·수량 명사와 문맥을 이루는 흔한 사물·사건 명사 — 명사 치환 이질성 축소
    "원", "명", "개", "번", "분", "시", "일", "월", "년", "살", "층", "잔", "그릇", "마리",
    "봉지", "근", "장", "줄", "권", "대", "위", "등", "전액", "청구", "답장", "번호", "밥값",
    "세차", "쿠폰", "얼음", "바람", "공사", "날씨", "생일", "종일", "기억", "달력", "장소", "배달",
    "음식", "아이", "커트", "작업", "방문객", "와이셔츠", "시금치", "김치찌개", "국밥", "텀블러",
    "우산", "택배", "드라이버", "전동드릴", "커피", "냉장고", "세탁기", "에어컨", "리모컨", "전기",
    "요금제", "무선", "데이터", "배터리", "충전기", "핸드폰", "휴대폰", "번호표", "영수증", "신용카드",
})
# v1.5.5: 금기어가 명사 자리에 들어가기 어려운 조사(장소·도구·소유·연결)는 건너뛴다.
_WEAK_SLOT_PARTICLES: frozenset[str] = frozenset({
    "에", "에서", "으로", "까지", "부터", "에게", "께", "에게서", "한테", "의", "와", "과",
})
_ADVERB_TAIL_RE = re.compile(r"(?:적으로|하게|히|씩|쯤|째|번|대로|만큼|처럼|보다|부터|까지)$")
_VERB_TAIL_RE = re.compile(
    r"(요|다|까|까요|죠|니|나|지|게|면|고|서|며|야|어|아|해|워|와|여|습니다|입니다|니다|시오|"
    r"하오|거라|해라|구나|구먼|군|네|데|러|려|던|었|았|겠|시|세요|셔|어서|아서|으면|려면|"
    r"니까|는데|도록|함|됨|임|ㅋㅋ|ㅇㅋ|해유|어유|시유|셔유|예유|유|소|오|수다|수꽈|수까|"
    r"은|운|인|한|는|을|할|갈|올|볼|줄|알|같은|"
    # v1.5.6: 연결어미·활용형("늦춰도", "가다가", "다음엔")이 명사로 오인되지 않게 한다
    r"다가|으려고|려고|으니까|면서|으면서|지만|은데|던데|어도|아도|해도|라도|든지|든가|거나|어야|아야|여야|"
    r"에는|에서는|으로는|로는|이나|이라도|이나마|이든|이던|이었|였|았|었|엔)$"
)


# v1.5.7: 금기어 의미군 × 호환 슬롯 클래스 — 의미가 어울리지 않는 명사 자리 치환을 막고,
# 호환 슬롯이 없으면 문맥 fallback 문장으로 보낸다.
_TABOO_SEMANTIC_GROUP: dict[str, str] = {
    "마법": "fantasy", "드래곤": "fantasy", "포션": "fantasy", "마법진": "fantasy", "광선검": "fantasy",
    "주술": "fantasy", "초능력": "fantasy", "우주선": "fantasy",
    "스마트폰": "tech", "인터넷": "tech", "와이파이": "tech", "로봇": "tech", "복사기": "tech",
    "전자결재": "tech", "전기": "tech", "자동문": "tech", "기차": "tech", "드론": "tech",
    "챗봇": "tech", "스마트워치": "tech", "빨래방앱": "tech", "앱": "tech", "홀로그램": "tech",
    "사이보그": "tech",
    "주식": "econ", "신탁": "econ",
}
# 슬롯 명사 → 의미 클래스 (여기 없는 명사는 호환 슬롯으로 보지 않는다)
_SLOT_LEXICON: dict[str, str] = {}
for _cls, _words in {
    "person": (
        "사람", "사람들", "손님", "손님들", "가족", "친구", "동료", "팀장", "팀장님", "기사", "기사님",
        "의사", "약사", "간호사", "이웃님", "상사", "배달원", "회원", "어른", "할머니", "할아버지",
        "동생", "주인", "직원", "선생님", "아이", "아이들", "자녀", "엄마", "아빠", "부모님", "후배",
        "선배", "손주", "사장님", "사장", "원장", "부장", "과장", "대리", "팀원", "고객", "알바",
        "아르바이트", "아들", "딸", "남편", "아내", "언니", "오빠", "형", "누나", "조카", "사원", "멤버",
    ),
    "thing": (
        "물건", "선물", "사진", "가방", "음료", "서류", "자료", "보고서", "국물", "케이크", "지갑",
        "제품", "강아지", "신발", "과일", "상자", "소포", "계란", "빵", "김치", "운동화", "시계", "조각",
        "생선", "고기", "도시락", "도구", "간식", "책", "컵", "꽃", "옷", "사과", "케이블", "열쇠", "봉투",
        "케이스", "피자", "치킨", "반찬", "재료", "약", "밥", "술", "쿠키", "과자", "머리카락", "유리",
        "니트", "화분", "선풍기", "가전제품", "식사", "메뉴", "도넛", "아메리카노", "라면",
        "샌드위치", "필통", "노트", "공책", "펜", "마우스", "키보드", "이불", "베개", "수건", "양말",
        "모자", "장갑", "목걸이", "반지", "화장품", "사탕", "초콜릿", "아이스크림", "우유", "주스",
    ),
    "abstract": (
        "회의", "마감", "환불", "이사", "기간", "오타", "오류", "모임", "계약", "여행", "야근", "영화",
        "색상", "포장", "학원", "인사", "등급", "업무", "재택근무", "식대", "운동", "상태", "사용감",
        "발표", "진료", "구독", "주소", "방식", "상담", "분담", "근무", "파티", "공기", "불편", "수수료",
        "취소", "등산", "강의", "정산", "회식", "산책", "체크인", "반납", "적용", "예산", "사회", "시험",
        "불량", "고민", "순서", "휴가", "이슈", "고장", "인원", "제안", "돌봄", "사이즈", "강습", "상품권",
        "예정일", "집안일", "미팅", "선약", "참석", "숙제", "연회", "진행", "축의금", "농담", "소개팅",
        "노선", "문서", "연락처", "흐름", "소식", "소음", "정리", "집들이", "수업", "기한", "수술", "장사",
        "출발", "신청", "내역", "양식", "결제", "냄새", "용량", "나들이", "숙소", "정신", "실수", "차액",
        "순간", "의견", "일정표", "문의", "활동", "뒷정리", "편집", "정원", "대청소", "변경", "발급",
        "교환", "보름", "월급", "면접", "소풍", "캠핑", "드라마", "검진", "시술", "연차", "출근", "퇴근",
        "장보기", "설거지", "청소", "빨래", "요리", "공부", "작업", "과제", "조별과제", "회의록", "보고",
        "확인", "검토", "수정", "작성", "제출", "공지", "설명", "축하", "위로", "격려", "조언", "부탁",
        "약속", "드라이브", "등원", "하원", "등교", "퇴근길", "출근길", "복귀", "이동", "수리",
        "설치", "배차", "운행", "정차", "예매", "발권", "탑승", "하차", "환승",
    ),
    "tech": (
        "전화", "문자", "메시지", "화면", "앱", "인터넷", "컴퓨터", "노트북", "핸드폰", "휴대폰",
        "파일", "영상", "링크", "코드", "로그", "버그", "프로그램", "기기", "설치", "접속", "계정",
        "비밀번호", "이메일", "배터리", "충전기", "와이파이", "데이터", "알림", "사진첩", "카메라",
    ),
    "money": (
        "가격", "요금", "환불", "결제", "계좌", "카드", "송금", "입금", "잔액", "비용", "금액", "월급",
        "세금", "보험", "쿠폰", "포인트", "적립", "위약금", "배송비", "택배비", "정산금", "식대", "용돈",
        "과태료", "전기요금", "할인", "영수증", "현금영수증", "수수료", "구독료", "예산", "차액", "할부",
        "배달비", "무료배송", "상품권", "축의금", "보증금", "예약금", "수강료", "회비", "급여", "보상",
    ),
    "place": (
        "회의실", "집", "회사", "학교", "병원", "약국", "가게", "매장", "시장", "카페", "식당", "은행",
        "역", "공항", "공원", "사무실", "주차장", "강의실", "거실", "주방", "화장실", "마당", "객실",
        "열람실", "사물함", "뒷줄", "자리", "국밥집", "빵집", "고깃집", "한정식집", "수영장", "도서관",
        "미용실", "세탁소", "편의점", "펜션", "숙소", "정류장", "터미널", "매표소", "입구", "출구",
    ),
}.items():
    for _w in _words:
        _SLOT_LEXICON.setdefault(_w, _cls)
# 의미군별 호환 슬롯 클래스 점수 (0이면 호환 슬롯 아님 → 문맥 fallback)
# v1.5.7: 의미군 충돌("드래곤 소음"·"인터넷을 떨어뜨렸네")을 막기 위해 판타지=사물,
# 현대기술=기술, 경제=금전 클래스만 호환으로 둔다.
_TABOO_SLOT_COMPAT: dict[str, dict[str, int]] = {
    "fantasy": {"thing": 3},
    "tech": {"tech": 3},
    "econ": {"money": 3},
}


def _slot_compat_score(word: str, noun: str) -> int:
    """금기어 의미군과 슬롯 명사 의미 클래스의 호환 점수(호환 없으면 0)."""
    group = _TABOO_SEMANTIC_GROUP.get(word)
    if not group:
        return 0
    cls = _SLOT_LEXICON.get(noun)
    if not cls:
        return 0
    return _TABOO_SLOT_COMPAT.get(group, {}).get(cls, 0)


def _has_batchim(text: str) -> bool:
    if not text:
        return False
    o = ord(text[-1])
    return 0xAC00 <= o <= 0xD7A3 and (o - 0xAC00) % 28 != 0


def _adjust_particle(word: str, particle: str) -> str:
    """금기어로 치환된 명사에 맞춰 조사(은/는·이/가·을/를·과/와·으로/로)를 고친다."""
    if particle in ("은", "는"):
        return "은" if _has_batchim(word) else "는"
    if particle in ("이", "가"):
        return "이" if _has_batchim(word) else "가"
    if particle in ("을", "를"):
        return "을" if _has_batchim(word) else "를"
    if particle in ("과", "와"):
        return "과" if _has_batchim(word) else "와"
    if particle == "으로":
        return "으로" if _has_batchim(word) else "로"
    if particle == "아":
        return "아" if _has_batchim(word) else "야"
    if particle == "야":
        return "아" if _has_batchim(word) else "야"
    return particle


def _split_particle(token: str) -> tuple[str, str, str]:
    """어절 → (명사 어간, 조사, 뒤 문장부호). 조사가 없으면 ("", "")을 돌려준다."""
    core = token.rstrip(_EDGE_PUNCT)
    tail = token[len(core):]
    for p in _HANGUL_PARTICLES:
        # v1.5.6: 1음절 명사("원만"=원+만)도 조사를 분리해 "천 마법"처럼 단위 명사가 통째로 치환되지 않게 한다.
        if len(core) > len(p) and core.endswith(p):
            noun = core[: -len(p)]
            if all("가" <= ch <= "힣" for ch in noun):
                return noun, p, tail
    return core, "", tail


def _inject_word(line: str, word: str, sheet: dict[str, Any] | None = None) -> str:
    """v1.5.7: 조사가 붙은 호환 슬롯 명사 하나에 금기어를 넣고, 없으면 문맥 fallback.

    v1.5.6까지의 2차(조사 없는 어절) 치환은 용언·부사("챙겨→드래곤", "잘못→신탁")를
    명사로 오인해 비문을 만들었다. v1.5.7은 (1) 조사가 붙은 명사 어절만 후보로 보고
    (2) 금기어 의미군(판타지/현대기술/경제)과 호환되는 슬롯 클래스(사람·사물·추상·기술·
    금전·장소) 점수가 가장 높은 자리를 고르고 (3) 호환 슬롯이 없으면 문맥 fallback 문장을 붙인다.
    """
    if word in ("킹받다", "어쩔"):
        prefix = "정말 킹받다. " if word == "킹받다" else "어쩔 수 없다. "
        return prefix + line
    tokens = line.split(" ")
    best: tuple[int, int] | None = None
    for i, tok in enumerate(tokens):
        if i == 0 and ("," in tok or "!" in tok or "?" in tok):
            continue  # 호칭 어절은 건드리지 않는다
        noun, particle, tail = _split_particle(tok)
        if not particle or len(noun) < 2 or noun in _NOUN_STOPWORDS:
            continue
        if noun in _PROTECTED_SLOT_NOUNS or particle in _WEAK_SLOT_PARTICLES:
            continue
        if _ADVERB_TAIL_RE.search(noun):
            continue
        if not all("가" <= ch <= "힣" for ch in noun):
            continue
        score = _slot_compat_score(word, noun)
        if score <= 0:
            continue
        if best is None or score > best[0]:
            best = (score, i)
    if best is not None:
        i = best[1]
        noun, particle, tail = _split_particle(tokens[i])
        new_tokens = list(tokens)
        new_tokens[i] = word + _adjust_particle(word, particle) + tail
        return " ".join(new_tokens)
    return _taboo_fallback(line, word, sheet)


# v1.5.5: 1음절 대명사(나·저·내·제·너)는 실제 대명사 활용형 뒤에서만 호칭으로 본다.
# ("나을 듯하오"의 '나을'을 '나+을'로 오인해 '당신을 듯하오'가 되던 것 방지)
_PRONOUN_TAILS: dict[str, frozenset[str]] = {
    "나": frozenset({"", "는", "가", "를", "도", "에게", "한테", "만", "부터", "까지", "랑", "와", "의"}),
    "저": frozenset({"", "는", "가", "를", "도", "에게", "한테", "만", "와", "의"}),
    "내": frozenset({"", "가", "게", "게는"}),
    "제": frozenset({"", "가", "게"}),
    "너": frozenset({"", "는", "가", "를", "도", "에게", "한테", "만", "와", "의"}),
}


def _replace_standalone_term(line: str, term: str, wrong: str) -> str | None:
    """v1.5.4: 낱말 경계를 지켜 호칭을 바꾼다(예전 substring 치환은 '저녁'→'자네녁' 같은 비문을 냈다).

    v1.5.5: 1음절 대명사는 대명사 활용형(나는·제가·내게…)일 때만 치환한다.
    """
    if not term:
        return None
    particle_group = "|".join(re.escape(p) for p in _HANGUL_PARTICLES) + "|아|야|님"
    if len(term) == 1 and term in _PRONOUN_TAILS:
        allowed = "|".join(sorted((re.escape(x) for x in _PRONOUN_TAILS[term] if x), key=len, reverse=True))
        pattern = re.compile(r"(?<![가-힣])" + re.escape(term) + r"(?P<particle>" + allowed + r")(?![가-힣])$")
        m = pattern.search(line)
        if not m:
            return None
        particle = m.group("particle") or ""
        replacement = wrong + (_adjust_particle(wrong, particle) if particle else "")
        return line[: m.start()] + replacement
    pattern = re.compile(
        r"(?<![가-힣])" + re.escape(term) + r"(?:(?P<particle>" + particle_group + r")(?![가-힣])|(?![가-힣]))"
    )
    m = pattern.search(line)
    if not m:
        return None
    particle = m.group("particle") or ""
    replacement = wrong + (_adjust_particle(wrong, particle) if particle else "")
    return line[: m.start()] + replacement + line[m.end():]


def _pick_by_rotation(options: list[str], line: str) -> str:
    if not options:
        return ""
    return options[len(line) % len(options)]


def corrupt_wrong_addressing(sheet: dict[str, Any], line: str | None = None) -> str:
    """호칭 실수: 유효 호칭을 forbidden_terms로 바꾼다(없으면 명사 어절을 치환).

    v1.5.7: 첫 글자가 쏠린 문자(이/오/아)로 시작하는 문장은 호명을 문장 앞에 두어 첫 글자를 분산한다.
    """
    src = str(sheet["sample_line"]) if line is None else str(line)
    rules = sheet.get("addressing_rules", {})
    forbidden = [str(x) for x in rules.get("forbidden_terms", []) if x]
    if not forbidden:
        return src
    wrong = _pick_by_rotation(forbidden, src)
    target = str(rules.get("target_term", ""))
    self_term = str(rules.get("self_term", ""))
    if src[:1] in _HEAVY_FIRST_CHARS:
        return _fallback_wrong_addressing(sheet, src, wrong, prefer_head=True)
    new_line = _replace_standalone_term(src, target, wrong)
    if new_line is None:
        new_line = _replace_standalone_term(src, self_term, wrong)
    if new_line is None:
        new_line = _fallback_wrong_addressing(sheet, src, wrong)
    return new_line


# v1.5.6: 호칭 이중 접두 방지 — 문장 안의 기존 호격을 먼저 찾고, 없으면 문장 뒤 호명이나 앞 호명을 고른다.
_NON_VOCATIVE_HEADS: frozenset[str] = frozenset({
    "네", "예", "아", "어", "오", "음", "그", "그래", "그래요", "아이고", "어머", "어머나", "혹시",
    "죄송합니다", "죄송해요", "미안해요", "미안합니다", "실례지만", "여보세요", "안녕하세요",
    "저기", "잠깐만요", "잠시만요", "부탁드립니다", "감사합니다", "고맙습니다", "그런데", "근데",
})


def _fallback_wrong_addressing(sheet: dict[str, Any], src: str, wrong: str, prefer_head: bool = False) -> str:
    tokens = src.split(" ")
    max_chars = sheet.get("max_sentence_chars") if isinstance(sheet, dict) else None
    budget = max_chars if isinstance(max_chars, int) and not isinstance(max_chars, bool) and max_chars > 0 else 0
    # v1.5.7: 첫 글자 분산(prefer_head) — 문장 앞 호격 교체나 앞 호명을 먼저 쓴다.
    if prefer_head:
        for i, tok in enumerate(tokens[:3]):
            if tok.endswith(",") and len(tok) > 1:
                head = tok[:-1].rstrip()
                if head in _NON_VOCATIVE_HEADS or head.endswith(("습니다", "니다", "요", "까")):
                    continue
                new_tokens = list(tokens)
                new_tokens[i] = wrong + ","
                return " ".join(new_tokens)
        head_cand = f"{wrong}, {src}"
        if not budget or len(head_cand.strip()) <= budget:
            return head_cand
    # 1) 문장 앞쪽(첫 3어절)에 이미 자리 잡은 호격을 바꾸면 이중 호명이 생기지 않는다.
    for i, tok in enumerate(tokens[:3]):
        if i == 0 and not tok.endswith(","):
            continue
        if tok.endswith(",") and len(tok) > 1:
            head = tok[:-1].rstrip()
            if head in _NON_VOCATIVE_HEADS or head.endswith(("습니다", "니다", "요", "까")):
                continue
            new_tokens = list(tokens)
            new_tokens[i] = wrong + ","
            return " ".join(new_tokens)
    # 2) 문장이 호격으로 시작하면(첫 어절 쉼표) 그 호격을 교체한다.
    if tokens and tokens[0].endswith(",") and len(tokens[0]) > 1 and not tokens[0].endswith("니다,"):
        head = tokens[0][:-1].rstrip()
        if head not in _NON_VOCATIVE_HEADS:
            return wrong + ", " + " ".join(tokens[1:])
    # 3) 문장 끝 호격(자연스러운 호명)이 길이 예산 안에 들면 뒤에 붙이고, 아니면 앞에 붙인다.
    base = src.rstrip()
    m = re.search(r"([.!?…])$", base)
    if m:
        tail_cand = base[:-1].rstrip() + ", " + wrong + m.group(1)
        if not budget or len(tail_cand.strip()) <= budget:
            return tail_cand
    return f"{wrong}, {src}"


def _pick_word(sheet: dict[str, Any], want_slang: bool, line: str = "") -> str | None:
    words = [str(x) for x in sheet.get("taboo_words", []) if isinstance(x, str)]
    cands = [w for w in words if (w in sheetlib.MODERN_SLANG_LEXICON) == want_slang and w not in line]
    if not cands:
        return None
    return _pick_by_rotation(cands, line)


# v1.5.5: 대명사형·종결어미형 금기어는 명사 치환 대신 제 자리에 넣는다.
_SELF_TO_GWOIN: dict[str, str] = {
    "나는": "과인은", "내가": "과인이", "나도": "과인도", "나를": "과인을", "나에게": "과인에게",
    "나한테": "과인에게", "저는": "과인은", "제가": "과인이", "저를": "과인을", "저도": "과인도",
    "저에게": "과인에게", "저한테": "과인에게", "나는요": "과인은", "저": "과인", "제": "과인의",
    "내": "과인의", "나": "과인", "우리는": "과인은", "우리": "과인", "저희는": "과인은", "저희": "과인",
}
_ENDING_TABOO_CLAUSES: dict[str, str] = {"하오": "그렇게 하오.", "하거라": "그렇게 하거라."}
# v1.5.6: 종결어미 금기어(하오·하거라) 문장을 여러 변형으로 분산
# v1.5.7: 고정 종결 "그렇게 하오."·"그렇게 하거라."를 변형에서 제거하고 짧은 변형 추가 → 잔여 0
_ENDING_TABOO_CLAUSE_VARIANTS: dict[str, tuple[str, ...]] = {
    "하오": (
        "확인하오.", "알겠소? 그리 하오.", "잘 들어 두오.", "다시 말하오.",
        "오늘은 여기까지 하오.", "이만 마치겠소. 그리 하오.", "부디 조심하오.", "알아서 하오.", "명심하오.",
        "그리 하오.", "잘 챙기시오.", "여기까지 하오.",
    ),
    "하거라": (
        "확인하거라.", "알아서 하거라.", "명심하거라.", "어서 다녀오거라.",
        "조심하거라.", "잘 챙기거라.", "다시는 그러지 말거라.", "힘내거라.", "부디 행복하거라.",
        "잘 들어 두거라.", "어서 가거라.",
    ),
}
# v1.5.5: 현대 슬랭은 명사 자리 치환 대신 감탄구 문장으로 문맥 이질성을 없앤다.
# v1.5.6: 변형을 늘리고, 대부분 문장 뒤에 붙여 DPO rejected 첫 어절이 원문의 첫 어절로 분산되게 한다.
_SLANG_PREFIX_TEMPLATES: dict[str, tuple[str, ...]] = {
    "레전드": ("진짜 레전드다. ", "완전 레전드지. ", "레전드급이다. ", "참 레전드다. ", "그야말로 레전드다. ",
            "이건 레전드지. ", "오늘도 레전드다. ", "역시 레전드다. ", "레전드 소리 듣겠다. ", "그건 레전드다. "),
    "갓생": ("갓생 사는 중이다. ", "오늘도 갓생 산다. ", "제대로 갓생 산다. ", "참 갓생 산다. ",
           "갓생 간다. ", "오늘도 갓생이다. ", "나름 갓생 산다. ", "갓생 좀 산다. "),
    "킹받다": ("정말 킹받다. ", "아, 킹받다. ", "진짜 킹받다. ", "그냥 킹받다. ",
            "킹받다. ", "아, 킹받다 진짜. ", "완전 킹받다. ", "좀 킹받다. "),
    "어쩔": ("어쩔 거야? ", "그럼 어쩔 거야? ", "어쩔 수 없다. ", "참 어쩔 수 없다. ",
           "그래서 어쩔래? ", "어쩔 거냐고. ", "그래서 어쩔 건데? ", "어쩔 수 없지. "),
    "대박": ("대박이다. ", "와, 대박이다. ", "진짜 대박이다. ", "완전 대박이다. "),
    "미쳤다": ("미쳤다. ", "정말 미쳤다. ", "진짜 미쳤다. ", "완전 미쳤다. "),
    "인정": ("인정한다. ", "그건 인정이다. ", "인정이다. ", "충분히 인정한다. "),
    "찐": ("찐이다. ", "이건 찐이다. ", "진짜 찐이다. "),
    "힙": ("힙하다. ", "꽤 힙하다. ", "완전 힙하다. "),
    "쩐다": ("쩐다. ", "진짜 쩐다. ", "완전 쩐다. "),
    "ㅋㅋ": ("ㅋㅋ ", "ㅋㅋㅋ ", "아 ㅋㅋ "),
    "ㅇㅈ": ("ㅇㅈ. ", "아 ㅇㅈ. ", "완전 ㅇㅈ. "),
    "댕댕이": ("댕댕이다. ", "댕댕이 같다. ", "댕댕이네. "),
    "억텐": ("억텐이다. ", "억텐 온다. ", "완전 억텐이다. "),
    "오글": ("오글거린다. ", "완전 오글거린다. ", "오글오글하다. "),
}
_SLANG_SUFFIX_TEMPLATES: dict[str, tuple[str, ...]] = {
    w: tuple(s.strip() for s in variants) for w, variants in _SLANG_PREFIX_TEMPLATES.items()
}

# v1.5.8: 금기어 fallback 문맥 문장 풀을 250+종으로 대폭 확장(단일 문장 최대 반복 ≤25회).
# 기존 8종은 유지하고 금기어별 자연스러운 문맥 문장을 추가한다. v1.5.6의 단일 접두를 없앤 구조는 그대로다.
_TABOO_CLAUSE_TEMPLATES: dict[str, tuple[str, ...]] = {
    "마법": (
        "마법 같은 일이다.", "마법에 걸린 것 같다.", "여긴 마법이 통한다.", "그야말로 마법이다.",
        "마법 부리지 마라.", "마법이 따로 없다.", "마법을 부려 봐라.", "이게 무슨 마법이냐.",
        "마법인 줄 알았네.", "마법이 따로 없군.", "마법을 걸어 봐라.", "마법도 이만한 게 없다.",
        "마법에 홀린 기분이다.", "마법이 통하는구나.", "마법 같은 하루다.", "마법이 따로 있나.",
        "마법 한 번 부려 보지.", "마법으로 해결할 일이다.", "마법에 기대지 마라.", "마법인가 봐.",
        "마법을 믿는 건가.", "마법처럼 사라졌다.", "마법이 걸린 모양이다.", "마법이라도 부려야겠다.",
        "마법도 못 할 짓이다.", "마법 같은 소리 하지 마라.", "마법을 써도 안 된다.", "마법이 필요하다.",
        "여기서 마법이 펼쳐진다.", "마법으로 통한다.", "마법에 눈먼 사람이다.", "마법을 건 드는구나.",
        "마법이 없어도 된다.", "마법인 줄 모르겠네.", "마법 같은 이야기다.", "마법을 찾아 헤맨다.",
        "마법도 소용없다.", "마법이 시작됐다.", "마법이 끝났다.", "마법 같은 순간이다.",
        "마법을 부리면 어떠냐.", "마법에 빠졌구나.", "마법은 여기까지다.", "마법이 어디 있냐.",
        "마법을 알려 주마.", "마법으로 보인다.", "마법이 아니면 뭐냐.", "마법을 걸었다.",
        "마법에 통했다.", "마법이 통하지 않는다.", "마법 같은 일이잖아.", "마법이 흐른다.",
        "마법으로 친다.", "마법이 뭔지 아느냐.", "마법 하나만 부려 보자.", "마법으로 돌린 건가.",
        "마법에 걸렸나.", "마법이 일어났다.", "마법을 쓸 줄 아는구나.", "마법이 걸린 듯하다.",
        "마법으로 해결됐다.", "마법 같은 기분이다.", "마법도 안 통한다.", "마법을 건 사람은 누구냐.",
        "마법에 속을 뻔했다.", "마법이 판친다.", "마법을 부리는 기분이다.", "마법에 홀렸다.",
        "마법이 기다린다.", "마법을 부르는 소리다.",
        "마법이 왔다.", "마법이 터졌다.", "마법이 났다.", "마법이 보인다.",
        "마법이 아니다.", "마법을 쓴다.", "마법에 빠진다.", "마법이 넘친다.",
        "마법이 흔하다.", "마법이 깃들었다.", "마법이 돌았다.", "마법이 통한다.",
        "마법을 걸다.", "마법 아닌가.", "마법이다.", "마법이 강하다.", "마법이 쉽다.", "마법을 건다.",
        "마법이지.", "마법이네.", "마법이야.", "마법이군.", "마법이오.",
    ),
    "드래곤": (
        "드래곤이 나타났다!", "드래곤보다 무섭다.", "드래곤 한 마리쯤이다.", "드래곤도 놀랄 일이다.",
        "드래곤이 울부짖는다.", "드래곤에게 물어봐라.", "드래곤도 모를 일이다.", "드래곤이 지나갔다.",
        "드래곤이 왔다.", "드래곤이 뜬다.", "드래곤도 울고 갈 일이다.", "드래곤이 어디에 있나.",
        "드래곤을 불러라.", "드래곤이 숨을 쉰다.", "드래곤의 시간이다.", "드래곤이 노려본다.",
        "드래곤도 지쳤다.", "드래곤이 웃는다.", "드래곤이 묻는다.", "드래곤이 답한다.",
        "드래곤이 알려 준다.", "드래곤이 본다.", "드래곤이 지켜본다.", "드래곤이 달려온다.",
        "드래곤이 날아간다.", "드래곤이 불을 뿜는다.", "드래곤이 잠들었다.", "드래곤이 깨어났다.",
        "드래곤이 다가온다.", "드래곤이 기다린다.", "드래곤이 막았다.", "드래곤이 문을 연다.",
        "드래곤 같은 위엄이다.", "드래곤도 두렵겠다.", "드래곤이 울음을 터뜨린다.", "드래곤이 살아 있다.",
        "드래곤이 말을 건다.", "드래곤이 고개를 끄덕인다.", "드래곤이 보고 있다.", "드래곤이 들었다.",
        "드래곤이 떴다.", "드래곤이 떠난다.", "드래곤이 놀란다.", "드래곤이 화났다.",
        "드래곤이 웃음 짓는다.", "드래곤이 궁금해한다.", "드래곤이 물러간다.", "드래곤이 돌아왔다.",
        "드래곤이 춤을 춘다.", "드래곤이 노래한다.", "드래곤이 된 기분이다.", "드래곤의 숨결이다.",
        "드래곤이 지나간다.", "드래곤 한 마리 추가다.", "드래곤도 고개를 숙인다.", "드래곤이 물었다.",
        "드래곤이 간다.", "드래곤 같은 포스다.", "드래곤의 권위다.", "드래곤이 기지개를 켠다.",
        "드래곤이 폭발한다.", "드래곤이 출동이다.", "드래곤이 대답한다.", "드래곤이 공감한다.",
        "드래곤이 확인한다.", "드래곤이 손을 든다.", "드래곤이 웃어 준다.", "드래곤이 나타났네.",
        "드래곤이 여기 있다.", "드래곤이 쳐다본다.", "드래곤이 말한다.", "드래곤이 알았다.",
        "드래곤이 부른다.", "드래곤이 준비한다.", "드래곤이 포효한다.", "드래곤이 사라졌다.",
        "드래곤이 파티를 연다.", "드래곤이 뛰어오른다.",
        "드래곤 왔다.", "드래곤이다.", "드래곤을 보라.", "드래곤이 크다.",
        "드래곤이 산다.", "드래곤이 났다.", "드래곤이 웃겠다.", "드래곤에 홀렸다.",
        "드래곤이 먹었다.", "드래곤이 있었나.",
        "드래곤이네.", "드래곤이지.", "드래곤이군.", "드래곤이야.", "드래곤이오.",
    ),
    "스마트폰": (
        "스마트폰 얘기가 나왔다.", "스마트폰 때문에 난리다.", "스마트폰도 이긴다.", "스마트폰 없이 못 산다.",
        "스마트폰 쪽은 모른다.", "스마트폰을 두고 왔다.", "스마트폰이 말썽이다.", "스마트폰 좀 봐라.",
        "스마트폰이 울린다.", "스마트폰을 찾는다.", "스마트폰이 먹통이다.", "스마트폰을 꺼 냈다.",
        "스마트폰이 뜨겁다.", "스마트폰 배터리가 없다.", "스마트폰을 어디 뒀나.", "스마트폰이 벌써 방전이다.",
        "스마트폰만 쳐다본다.", "스마트폰에서 소리가 난다.", "스마트폰이 네 번째다.", "스마트폰 액정이 나갔다.",
        "스마트폰을 든다.", "스마트폰이 들썩인다.", "스마트폰이 대답한다.", "스마트폰이 기다린다.",
        "스마트폰이 시킨 일이다.", "스마트폰이 지배한다.", "스마트폰 없이는 안 된다.", "스마트폰이 더 급하다.",
        "스마트폰을 내려놔라.", "스마트폰 때문이다.", "스마트폰이 신호를 보낸다.", "스마트폰이 조용하다.",
        "스마트폰이 또 울린다.", "스마트폰에 빠졌구나.", "스마트폰이 쉬지를 않는다.", "스마트폰을 확인해라.",
        "스마트폰이 1순위다.", "스마트폰으로 다 된다.", "스마트폰을 꺼라.", "스마트폰이 앞서 간다.",
    ),
    "인터넷": (
        "인터넷 얘기가 나왔다.", "인터넷 때문에 난리다.", "인터넷 없이 못 산다.", "인터넷이 터졌다.",
        "인터넷이 끊겼다.", "인터넷을 찾는다.", "인터넷도 모르겠다.", "인터넷 좀 봐라.",
        "인터넷이 안 된다.", "인터넷이 느리다.", "인터넷이 막혔다.", "인터넷이 살아났다.",
        "인터넷을 켰다.", "인터넷을 껐다.", "인터넷에서 봤다.", "인터넷에서 찾았다.",
        "인터넷이 시끄럽다.", "인터넷이 난리다.", "인터넷이 부른다.", "인터넷이 문제다.",
        "인터넷을 확인해라.", "인터넷을 뒤져라.", "인터넷이 대답한다.", "인터넷이 알려 준다.",
        "인터넷이 더 빠르다.", "인터넷이 끊기면 큰일이다.", "인터넷이 또 먹통이다.", "인터넷 접속이 안 된다.",
        "인터넷을 다시 켜라.", "인터넷이 지켜본다.", "인터넷에 물어봐라.", "인터넷에 올라왔다.",
        "인터넷이 떠들썩하다.", "인터넷이 요동친다.", "인터넷이 들썩인다.", "인터넷이 앞선다.",
        "인터넷에 퍼졌다.", "인터넷이 증명한다.", "인터넷이 웃는다.", "인터넷이 곧 답이다.",
        "인터넷이 통한다.", "인터넷 세상이다.", "인터넷이 문제없다.",
    ),
    "신탁": (
        "신탁을 맡긴다.", "신탁이 부른다.", "신탁이 답을 준다.", "신탁에 맡겨라.",
        "신탁도 모르겠다.", "신탁이 열렸다.", "신탁을 확인해라.", "신탁이 말한다.",
        "신탁이 속삭인다.", "신탁이 알려 준다.", "신탁에 물어봐라.", "신탁이 결정한다.",
        "신탁이 기다린다.", "신탁을 따르라.", "신탁이 지켜본다.", "신탁이 웃는다.",
        "신탁이 반겼다.", "신탁이 답한다.", "신탁이 가르친다.", "신탁이 경고한다.",
        "신탁이 기록한다.", "신탁이 약속한다.", "신탁이 조언한다.", "신탁이 다 안다.",
        "신탁이 앞장선다.", "신탁이 조용하다.", "신탁이 손짓한다.", "신탁이 기억한다.",
    ),
    "주식": (
        "주식 얘기가 나왔다.", "주식으로 한몫 잡았다.", "주식 창이 열렸다.", "주식 때문에 난리다.",
        "주식 놀이하자는 건가.", "주식보다 어렵다.", "주식 도박은 안 된다.", "주식 공부나 해라.",
        "주식이 오른다.", "주식이 떨어진다.", "주식이 불안하다.", "주식에 빠졌나.",
        "주식에 손댔나.", "주식은 어렵다.", "주식이 시끄럽다.", "주식으로 먹고산다.",
        "주식이 또 흔들린다.", "주식이 터졌다.", "주식이 마음을 흔든다.", "주식이 떠든다.",
        "주식이 문제다.", "주식이 급등했다.", "주식 판이 열렸다.", "주식이 웃는다.",
        "주식이 판친다.", "주식이 끌어당긴다.", "주식에 푹 빠졌다.", "주식이 기다린다.",
    ),
    "로봇": (
        "로봇이 나타났다.", "로봇보다 정확하다.", "로봇이 대신한다.", "로봇도 울겠다.",
        "로봇에게 물어봐라.", "로봇이 말썽이다.", "로봇이 지나갔다.", "로봇 좀 봐라.",
        "로봇이 고개를 끄덕인다.", "로봇이 대답한다.", "로봇이 일한다.", "로봇이 웃는다.",
        "로봇이 기다린다.", "로봇이 지켜본다.", "로봇이 확인한다.", "로봇이 부른다.",
        "로봇이 멈췄다.", "로봇이 출동한다.", "로봇도 지쳤다.", "로봇이 왔다.",
    ),
    "와이파이": (
        "와이파이 얘기가 나왔다.", "와이파이가 터진다.", "와이파이 없이 못 산다.", "와이파이 때문에 난리다.",
        "와이파이를 찾는다.", "와이파이가 끊겼다.", "와이파이도 모르겠다.", "와이파이 좀 잡아라.",
        "와이파이가 안 잡힌다.", "와이파이가 느리다.", "와이파이를 켰다.", "와이파이가 살아났다.",
        "와이파이가 또 끊겼다.", "와이파이를 확인해라.", "와이파이가 문제다.", "와이파이 비밀번호가 뭐냐.",
        "와이파이부터 잡아라.", "와이파이가 필수다.", "와이파이가 기다린다.", "와이파이 좀 봐.",
    ),
}
# v1.5.8: 접두 배치도 같은 문맥 문장 풀에서 고른다(접두용 별도 축소 풀을 없앤다).
_TABOO_FALLBACK_PREFIX_TEMPLATES: dict[str, tuple[str, ...]] = {
    w: tuple(c + " " for c in clauses) for w, clauses in _TABOO_CLAUSE_TEMPLATES.items()
}
_GWOIN_SUFFIX_TEMPLATES: tuple[str, ...] = (
    "과인이 직접 챙기겠다.", "잘 들어라, 과인이 말하노라.", "과인이 허락하노라.", "과인이 지켜보겠다.",
    "과인이 맡겠다.", "과인이 명하노라.", "과인의 뜻을 받들라.", "과인이 어찌 모르겠느냐.",
    "과인이 기억하겠다.", "과인이 기다리겠다.", "과인이 나서겠다.", "과인이 돌아보겠다.",
    "과인이 직접 처리한다.", "과인이 책임지겠다.", "과인이 뒤를 보겠다.", "과인이 손수 챙기겠다.",
    "과인이 지시한다.", "과인이 약속하겠다.", "과인이 결정하겠다.", "과인이 알고 있다.",
    "과인이 살펴보겠다.", "과인이 나서서 돕겠다.", "과인이 다시 말하겠다.", "과인이 여기서 끝내겠다.",
)
# v1.5.8: 재발했던 `과인이 이리 말하노라.` 접두를 제거하고 접두 변형을 16종으로 확대한다.
_GWOIN_PREFIX_TEMPLATES: tuple[str, ...] = (
    "과인이 묻노라. ", "과인이 명하노라. ", "들어라, 과인이 말한다. ", "과인이 허락한다. ",
    "과인이 직접 나선다. ", "과인이 지시하노라. ", "과인이 알리노라. ", "과인이 나서겠다. ",
    "과인이 말하겠다. ", "과인이 직접 챙긴다. ", "과인이 허락하겠다. ", "과인이 알겠다. ",
    "과인이 기억한다. ", "과인이 살펴보겠다. ", "과인이 결정한다. ", "과인이 부르겠다. ",
)


def _rotate_by_hash(options: tuple[str, ...] | list[str], line: str, salt: str = "") -> list[str]:
    if not options:
        return []
    opts = list(options)
    k = int(hashlib.sha1((salt + line).encode("utf-8")).hexdigest()[:8], 16) % len(opts)
    return opts[k:] + opts[:k]


def _fit_append(sheet: dict[str, Any] | None, src: str, clauses: list[str]) -> str | None:
    max_chars = sheet.get("max_sentence_chars") if isinstance(sheet, dict) else None
    budget = max_chars if isinstance(max_chars, int) and not isinstance(max_chars, bool) and max_chars > 0 else 0
    base = src.rstrip()
    for c in clauses:
        cand = (base + " " + c.strip()).strip()
        if not budget or len(cand) <= budget:
            return cand
    parts = re.split(r"(?<=[.!?…])\s+", base)
    while len(parts) >= 2:
        parts = parts[:-1]
        prefix = " ".join(parts).rstrip()
        if not prefix:
            break
        for c in clauses:
            cand = (prefix + " " + c.strip()).strip()
            if not budget or len(cand) <= budget:
                return cand
    return None


def _fit_prepend(sheet: dict[str, Any] | None, src: str, clauses: list[str]) -> str | None:
    max_chars = sheet.get("max_sentence_chars") if isinstance(sheet, dict) else None
    budget = max_chars if isinstance(max_chars, int) and not isinstance(max_chars, bool) and max_chars > 0 else 0
    base = src.rstrip()
    for c in clauses:
        cand = (c.strip() + " " + base).strip()
        if not budget or len(cand) <= budget:
            return cand
    parts = re.split(r"(?<=[.!?…])\s+", base)
    while len(parts) >= 2:
        parts = parts[:-1]
        rest = " ".join(parts).rstrip()
        if not rest:
            break
        for c in clauses:
            cand = (c.strip() + " " + rest).strip()
            if not budget or len(cand) <= budget:
                return cand
    return None


def _taboo_clauses(word: str) -> tuple[str, ...]:
    if word in _TABOO_CLAUSE_TEMPLATES:
        return _TABOO_CLAUSE_TEMPLATES[word]
    # 사전에 없는 금기어(스마트워치·광선검 등)는 조사 없이 결합하는 범용 문장으로 만든다(v1.5.8: 8→26종).
    return (
        f"{word} 얘기가 나왔다.",
        f"{word} 때문에 난리다.",
        f"{word}도 이긴다.",
        f"{word} 없이 못 산다.",
        f"{word} 쪽은 모른다.",
        f"{word} 여부를 따지자.",
        f"{word} 문제로 난리다.",
        f"{word} 소리가 들린다.",
        f"{word} 얘기는 그만하자.",
        f"{word} 쪽은 글쎄다.",
        f"{word} 여부가 궁금하다.",
        f"{word} 때문에 골치다.",
        f"{word} 소문이 돈다.",
        f"{word} 걱정이 앞선다.",
        f"{word} 문제는 나중이다.",
        f"{word} 쪽은 손사래다.",
        f"{word} 때문에 정신없다.",
        f"{word} 여부를 확인하자.",
        f"{word} 얘기를 꺼냈다.",
        f"{word} 쪽을 보자.",
        f"{word} 문제로 티격태격이다.",
        f"{word} 소리가 여기저기서 난다.",
        f"{word} 때문에 한바탕 났다.",
        f"{word} 얘기가 흘러나왔다.",
        f"{word} 쪽이 의심스럽다.",
        f"{word} 걱정은 접어 두자.",
    )


def _taboo_fitting_clauses(clauses: tuple[str, ...], line: str, sheet: dict[str, Any] | None) -> tuple[str, ...]:
    """v1.5.8: 길이 예산 안에 바로 들어오는 문장만 먼저 후보로 삼는다(짧은 문장 쏠림 방지).

    예산 안에 들어오는 문장이 하나도 없으면 원래 풀을 그대로 돌려줘 기존 절삭 경로를 쓰게 한다.
    """
    max_chars = sheet.get("max_sentence_chars") if isinstance(sheet, dict) else None
    budget = max_chars if isinstance(max_chars, int) and not isinstance(max_chars, bool) and max_chars > 0 else 0
    if not budget:
        return clauses
    base = line.rstrip()
    fit = tuple(c for c in clauses if len((base + " " + c.strip()).strip()) <= budget)
    return fit or clauses


def _taboo_fallback(line: str, word: str, sheet: dict[str, Any] | None = None) -> str:
    """v1.5.8: 금기어 fallback — 문장 뒤·앞 중 길이에 맞는 문맥 문장을 붙인다.

    v1.5.7은 첫 글자가 이/오/아로 쏠린 문장에 앞 접두를 먼저 시도해 첫 글자를 분산했다.
    v1.5.8은 무거운 첫 글자(이/오/아/안/그)에 앞 접두를 먼저 시도하고, 길이 예산에 바로 맞는
    문장들 중에서 해시 회전으로 골라 380+종 풀을 고르게 쓴다.
    """
    prefer_prepend = line[:1] in _HEAVY_FIRST_CHARS
    if word == "과인":
        g_fit = _taboo_fitting_clauses(_GWOIN_SUFFIX_TEMPLATES, line, sheet)
        gp_fit = _taboo_fitting_clauses(tuple(c.strip() for c in _GWOIN_PREFIX_TEMPLATES), line, sheet)
        gp_fit = tuple(c + " " for c in gp_fit)
        if prefer_prepend:
            out = _fit_prepend(sheet, line, _rotate_by_hash(gp_fit, line, "gp"))
            if out:
                return out
        out = _fit_append(sheet, line, _rotate_by_hash(g_fit, line, "g"))
        if out:
            return out
        out = _fit_prepend(sheet, line, _rotate_by_hash(gp_fit, line, "gp"))
        if out:
            return out
        return line
    clauses = _taboo_clauses(word)
    fit_clauses = _taboo_fitting_clauses(clauses, line, sheet)
    prefix_opts = tuple(c + " " for c in fit_clauses)
    if prefer_prepend:
        out = _fit_prepend(sheet, line, _rotate_by_hash(prefix_opts, line, "p"))
        if out:
            return out
    out = _fit_append(sheet, line, _rotate_by_hash(fit_clauses, line, "s"))
    if out:
        return out
    out = _fit_prepend(sheet, line, _rotate_by_hash(prefix_opts, line, "p"))
    if out:
        return out
    return line


def _pick_by_hash(options: tuple[str, ...] | list[str], line: str) -> str:
    """v1.5.5: 길이 회전 대신 해시로 고른다(같은 문장 길이에 편중되지 않게)."""
    if not options:
        return ""
    return options[int(hashlib.sha1(line.encode("utf-8")).hexdigest()[:8], 16) % len(options)]


def _replace_self_with_gwoin(line: str) -> str | None:
    tokens = line.split(" ")
    for i, tok in enumerate(tokens):
        core = tok.rstrip(_EDGE_PUNCT)
        tail = tok[len(core):]
        if core in _SELF_TO_GWOIN:
            new_tokens = list(tokens)
            new_tokens[i] = _SELF_TO_GWOIN[core] + tail
            return " ".join(new_tokens)
    return None


def corrupt_taboo_word(sheet: dict[str, Any], line: str | None = None) -> str:
    """세계관 금기어를 문장에 끼워 넣는다(슬랭 제외). v1.5.6: 금기어 유형별 문맥 문장 변형·길이 예산."""
    src = str(sheet["sample_line"]) if line is None else str(line)
    word = _pick_word(sheet, want_slang=False, line=src)
    if not word:
        return src
    if word == "과인":
        rep = _replace_self_with_gwoin(src)
        if rep is not None:
            return rep
        return _taboo_fallback(src, word, sheet)
    if word in _ENDING_TABOO_CLAUSES:
        out = _fit_append(sheet, src, _rotate_by_hash(_ENDING_TABOO_CLAUSE_VARIANTS.get(word, (_ENDING_TABOO_CLAUSES[word],)), src, "e"))
        return out if out else src
    return _inject_word(src, word, sheet)


def corrupt_modern_slang(sheet: dict[str, Any], line: str | None = None) -> str:
    """현대 슬랭을 문장에 끼워 넣는다. v1.5.6: 문장 뒤 감탄구를 기본(첫 어절 분산)으로, 길이 초과 시 절삭·앞 접두 순."""
    src = str(sheet["sample_line"]) if line is None else str(line)
    word = _pick_word(sheet, want_slang=True, line=src)
    if not word:
        return src
    suffix = _SLANG_SUFFIX_TEMPLATES.get(word)
    prefix = _SLANG_PREFIX_TEMPLATES.get(word)
    s_clauses = _rotate_by_hash(suffix, src, "ss") if suffix else []
    p_clauses = _rotate_by_hash(prefix, src, "pp") if prefix else []
    # 4/5는 문장 뒤(첫 어절을 원문 그대로 둠), 1/5은 문장 앞 접두.
    # v1.5.7: 첫 글자가 이/오/아로 쏠린 문장은 앞 접두를 택해 첫 글자를 분산한다.
    prefer_suffix = (int(hashlib.sha1(("pos:" + src).encode("utf-8")).hexdigest()[:8], 16) % 5) != 0
    if src[:1] in _HEAVY_FIRST_CHARS:
        prefer_suffix = False
    order = ((s_clauses, p_clauses) if prefer_suffix else (p_clauses, s_clauses))
    for clauses in order:
        if not clauses:
            continue
        out = _fit_append(sheet, src, clauses) if clauses is s_clauses else _fit_prepend(sheet, src, clauses)
        if out:
            return out
    return _inject_word(src, word, sheet)


# v1.5.4: 금지 종결어미를 문법적으로 성립하는 짧은 문장으로 뒤에 붙인다.
# (예전에는 허용 어미 '요'를 '습니다'로 글자만 바꿔 "있어습니다"·"수고하셨하오" 같은 비문이 나왔다.)
_FORBIDDEN_ENDING_CLAUSES: dict[str, str] = {
    "습니다": "다시 한번 확인하겠습니다.",
    "합니다": "다시 한번 확인합니다.",
    "하오": "다시 한번 확인하오.",
    "해요": "다시 한번 확인해요.",
    "잖아": "알고 있잖아.",
    "해라": "다시 한번 확인해라.",
    "하거라": "다시 한번 확인하거라.",
    "하십시오": "다시 한번 확인하십시오.",
    "ㅋㅋ": "ㅋㅋ",
}
# v1.5.5: 시트 max_sentence_chars 안에 들어오도록 길이순 짧은 금지 종결어미 문장 후보.
_FORBIDDEN_ENDING_SHORT: dict[str, tuple[str, ...]] = {
    "습니다": ("확인하겠습니다.", "알겠습니다."),
    "합니다": ("확인합니다.", "그렇게 합니다."),
    "하오": ("확인하오.",),
    "해요": ("확인해요.",),
    "잖아": ("그러잖아.", "알고 있잖아."),
    "해라": ("확인해라.", "해라."),
    "하거라": ("확인하거라.",),
    "하십시오": ("확인하십시오.",),
    "ㅋㅋ": ("ㅋㅋ",),
}


def corrupt_ending_mismatch(sheet: dict[str, Any], line: str | None = None) -> str:
    """금지 종결어미 위반: 허용 종결어미 문장에 금지 종결어미 문장을 덧붙여 문법을 유지한다.

    v1.5.5: 시트 `max_sentence_chars`를 넘지 않도록 (1) 기본 템플릿 → (2) 짧은 템플릿 →
    (3) 마지막 문장을 짧은 금지 종결어미 문장으로 대체(절삭) 순으로 고른다. 모두 불가하면 src를 돌려줘
    페어 후보에서 제외되게 한다.
    """
    src = str(sheet["sample_line"]) if line is None else str(line)
    forbidden_endings = [str(x) for x in sheet.get("forbidden_endings", []) if x]
    allowed_endings = [str(x) for x in sheet.get("allowed_endings", []) if x]
    if not forbidden_endings:
        return src
    core = _strip_trailing_punct(src)
    matched = None
    for ending in sorted(allowed_endings, key=len, reverse=True):
        if ending and core.endswith(ending):
            matched = ending
            break
    if matched is None:
        return src
    wrong = _pick_by_rotation(forbidden_endings, src)
    clauses = [_FORBIDDEN_ENDING_CLAUSES.get(wrong, f"다시 한번 확인{wrong}.")] + list(
        _FORBIDDEN_ENDING_SHORT.get(wrong, ())
    )
    max_chars = sheet.get("max_sentence_chars")
    budget = max_chars if isinstance(max_chars, int) and not isinstance(max_chars, bool) and max_chars > 0 else 0
    base = src.rstrip()
    # v1.5.7: 첫 글자가 이/오/아로 쏠린 문장은 금지 종결 문장을 문장 앞에 두어 첫 글자를 분산
    if src[:1] in _HEAVY_FIRST_CHARS:
        out = _fit_prepend(sheet, src, _rotate_by_hash(clauses, src, "em"))
        if out:
            return out
    for clause in clauses:
        cand = base + " " + clause
        if not budget or len(cand.strip()) <= budget:
            return cand
    # 절삭: 마지막 문장을 짧은 금지 종결어미 문장으로 대체
    parts = re.split(r"(?<=[.!?…])\s+", base)
    if len(parts) >= 2:
        prefix = " ".join(parts[:-1]).rstrip()
        for clause in clauses:
            cand = prefix + " " + clause
            if (not budget) or len(cand.strip()) <= budget:
                return cand
    return src


CORRUPTORS = {
    "wrong_addressing": corrupt_wrong_addressing,
    "taboo_word": corrupt_taboo_word,
    "modern_slang": corrupt_modern_slang,
    "ending_mismatch": corrupt_ending_mismatch,
}


def _matches_violation(rtype: str, analysis: dict[str, Any]) -> bool:
    """생성된 rejected가 의도한 지표 기준으로 실제 위반인지 확인한다."""
    if rtype == "wrong_addressing":
        return not analysis["addressing_ok"]
    if rtype == "taboo_word":
        return any(w not in sheetlib.MODERN_SLANG_LEXICON for w in analysis["taboo_hits"])
    if rtype == "modern_slang":
        return bool(analysis["slang_hits"])
    if rtype == "ending_mismatch":
        return not analysis["ending_ok"]
    return False


def _chosen_clean_for(rtype: str, analysis: dict[str, Any]) -> bool:
    """chosen이 해당 지표에서 깨끗한지(대조가 성립하는지) 확인한다.

    v1.5.5: `max_sentence_chars`를 넘는 chosen은 어느 지표에서도 깨끗한 대조가 아니므로 제외한다.
    """
    if analysis.get("over_max"):
        return False
    if rtype == "wrong_addressing":
        return bool(analysis["addressing_ok"])
    if rtype == "taboo_word":
        return not analysis["taboo_hits"] and not analysis["forbidden_term_hits"]
    if rtype == "modern_slang":
        return not analysis["slang_hits"]
    if rtype == "ending_mismatch":
        return bool(analysis["ending_ok"])
    return False


def synthetic_pairs_for_sheet(
    sheet: dict[str, Any], sheet_format: str = "text"
) -> list[dict[str, str]]:
    """시트 1종의 sample_line을 망가뜨린 합성 위반 오답 4종 DPO 페어."""
    sid = str(sheet.get("sheet_id", ""))
    split = str(sheet.get("split", "train"))
    chosen = str(sheet.get("sample_line", ""))
    prompt = synthetic_prompt(sheet, sheet_format)
    pairs: list[dict[str, str]] = []
    for rtype in SHEET_VIOLATION_TYPES:
        rejected = CORRUPTORS[rtype](sheet)
        if not rejected or rejected == chosen:
            continue
        if not _matches_violation(rtype, sheetlib.analyze_text(sheet, rejected)):
            continue
        pairs.append(
            {
                "prompt": prompt,
                "chosen": chosen,
                "rejected": rejected,
                "rejection_type": rtype,
                "sheet_id": sid,
                "split": split,
            }
        )
    return pairs


def build_synthetic_pairs(
    sheets: list[dict[str, Any]], sheet_format: str = "text"
) -> list[dict[str, str]]:
    """시트 100종 sample_line 기반 합성 위반 오답(400쌍)."""
    pairs: list[dict[str, str]] = []
    for sheet in sheets:
        pairs.extend(synthetic_pairs_for_sheet(sheet, sheet_format))
    return pairs


def build_record_sheet_pairs(
    data_dir: Path = DATA_DIR,
    all_sheets: list[dict[str, Any]] | None = None,
    sheet_format: str = "text",
) -> list[dict[str, str]]:
    """실제 3트랙 레코드(상황·대화) 기반 시트 위반 반례 후보를 만든다.

    레코드에 배정된 시트(`assign_sheet_for_record`)를 기준으로:
    - `chosen`은 레코드의 정답 발화
    - 해당 지표에서 `chosen`이 깨끗한 레코드만 사용
    - `rejected`는 시트 규칙을 깨뜨린 변형이며 `analyze_text`로 위반 검출을 확인한 것만 채택
    """
    if all_sheets is None:
        all_sheets = sheetlib.load_sheets(data_dir, split="all")
    pairs: list[dict[str, str]] = []
    seen: set[tuple[str, str, str, str]] = set()
    prompt_cache: dict[tuple[str, str, str], str] = {}

    for track in sft.ALL_TRACKS:
        for rec in sft.load_track_records(track, data_dir):
            sheet = sheetlib.assign_sheet_for_record(rec, track, all_sheets)
            if sheet is None:
                continue
            chosen = _first_assistant_text(track, rec)
            if not chosen:
                continue
            a0 = sheetlib.analyze_text(sheet, chosen)
            sid = str(sheet.get("sheet_id", ""))
            split = str(sheet.get("split", "train"))
            rec_id = str(rec.get("id", ""))
            for rtype in SHEET_VIOLATION_TYPES:
                if not _chosen_clean_for(rtype, a0):
                    continue
                rejected = CORRUPTORS[rtype](sheet, chosen)
                if not rejected or rejected == chosen:
                    continue
                a1 = sheetlib.analyze_text(sheet, rejected)
                if not _matches_violation(rtype, a1):
                    continue
                if a1.get("over_max"):
                    continue  # v1.5.5: rejected도 시트 최대 문장 길이 안에 들어오는 것만 채택
                dedupe_key = (sid, rtype, chosen, rejected)
                if dedupe_key in seen:
                    continue
                seen.add(dedupe_key)
                cache_key = (track, rec_id, sheet_format)
                prompt = prompt_cache.get(cache_key)
                if prompt is None:
                    prompt = build_prompt(track, rec, sheet, sheet_format)
                    prompt_cache[cache_key] = prompt
                pairs.append(
                    {
                        "prompt": prompt,
                        "chosen": chosen,
                        "rejected": rejected,
                        "rejection_type": rtype,
                        "sheet_id": sid,
                        "split": split,
                    }
                )
    return pairs


def build_avoid_example_pairs(
    data_dir: Path = DATA_DIR,
    all_sheets: list[dict[str, Any]] | None = None,
    sheet_format: str = "text",
) -> list[dict[str, str]]:
    """기존 3트랙 10,240건의 모든 avoid_examples를 rejected로 승격한다."""
    if all_sheets is None:
        all_sheets = sheetlib.load_sheets(data_dir, split="all")
    pairs: list[dict[str, str]] = []
    for track in sft.ALL_TRACKS:
        for rec in sft.load_track_records(track, data_dir):
            sheet = sheetlib.assign_sheet_for_record(rec, track, all_sheets)
            if sheet is None:
                continue
            chosen = _first_assistant_text(track, rec)
            if not chosen:
                continue
            prompt = build_prompt(track, rec, sheet, sheet_format)
            sid = str(sheet.get("sheet_id", ""))
            split = str(sheet.get("split", "train"))
            avoid = rec.get("avoid_examples") or []
            for ex in avoid:
                if not isinstance(ex, str) or not ex.strip():
                    continue
                pairs.append(
                    {
                        "prompt": prompt,
                        "chosen": chosen,
                        "rejected": ex,
                        "rejection_type": "avoid_example",
                        "sheet_id": sid,
                        "split": split,
                    }
                )
    return pairs


def select_rebalanced_pairs(
    candidates: list[dict[str, str]],
    avoid_counts_by_split: dict[str, int],
    target_share: float = DEFAULT_TARGET_SHARE,
) -> list[dict[str, str]]:
    """스플릿별로 시트 위반 반례가 `target_share` 비중이 되도록 결정적으로 선별한다.

    시트(`sheet_id`) × 위반 유형(`rejection_type`) 버킷을 라운드로빈으로 돌며
    가능한 한 모든 시트와 유형에 고르게 배분한다.
    """
    if not (0.0 < target_share < 1.0):
        raise ValueError("target_share must be between 0 and 1")
    buckets: dict[str, dict[str, dict[str, list[dict[str, str]]]]] = defaultdict(
        lambda: defaultdict(lambda: defaultdict(list))
    )
    for pair in candidates:
        buckets[pair["split"]][pair["sheet_id"]][pair["rejection_type"]].append(pair)

    selected: list[dict[str, str]] = []
    for split in sheetlib.SHEET_SPLITS:
        avoid_n = int(avoid_counts_by_split.get(split, 0))
        if avoid_n <= 0:
            continue
        target = round(avoid_n * target_share / (1.0 - target_share))
        if target <= 0:
            continue
        split_buckets = buckets.get(split)
        if not split_buckets:
            continue
        sheets = sorted(split_buckets.keys())
        offsets = {sid: i for i, sid in enumerate(sheets)}
        # 버킷 순서를 결정적으로 유지(리스트 앞에서부터 pop)
        queues = {
            sid: {t: list(split_buckets[sid].get(t, [])) for t in SHEET_VIOLATION_TYPES}
            for sid in sheets
        }
        chosen_for_split = 0
        round_idx = 0
        progress = True
        while chosen_for_split < target and progress:
            progress = False
            for sid in sheets:
                for k in range(len(SHEET_VIOLATION_TYPES)):
                    t = SHEET_VIOLATION_TYPES[(k + round_idx + offsets[sid]) % len(SHEET_VIOLATION_TYPES)]
                    bucket = queues[sid][t]
                    if not bucket:
                        continue
                    selected.append(bucket.pop(0))
                    chosen_for_split += 1
                    progress = True
                    if chosen_for_split >= target:
                        break
                if chosen_for_split >= target:
                    break
            round_idx += 1
    return selected


def build_balanced_pairs(
    data_dir: Path = DATA_DIR,
    sheet_split: str = "all",
    sheet_format: str = "text",
    include_synthetic: bool = True,
    include_avoid: bool = True,
    rebalance: bool = True,
    target_share: float = DEFAULT_TARGET_SHARE,
) -> list[dict[str, str]]:
    """리밸런싱된 DPO 페어(avoid_example + 시트 위반 반례)를 만든다."""
    if sheet_split not in SHEET_SPLIT_CHOICES:
        raise ValueError(f"unknown sheet split: {sheet_split}")
    all_sheets = sheetlib.load_sheets(data_dir, split="all")

    avoid_pairs: list[dict[str, str]] = []
    if include_avoid:
        avoid_pairs = build_avoid_example_pairs(data_dir, all_sheets, sheet_format)

    sheet_pairs: list[dict[str, str]] = []
    if include_synthetic:
        sample_pairs = build_synthetic_pairs(all_sheets, sheet_format)
        if rebalance:
            record_pairs = build_record_sheet_pairs(data_dir, all_sheets, sheet_format)
            candidates = sample_pairs + record_pairs
            if include_avoid:
                avoid_counts = Counter(p["split"] for p in avoid_pairs)
                sheet_pairs = select_rebalanced_pairs(candidates, dict(avoid_counts), target_share)
            else:
                sheet_pairs = candidates
        else:
            sheet_pairs = sample_pairs

    pairs = avoid_pairs + sheet_pairs
    if sheet_split != "all":
        pairs = [p for p in pairs if p["split"] == sheet_split]
    return pairs


def build_all_pairs(
    data_dir: Path = DATA_DIR,
    sheet_split: str = "all",
    sheet_format: str = "text",
    include_synthetic: bool = True,
    include_avoid: bool = True,
    rebalance: bool = True,
    target_share: float = DEFAULT_TARGET_SHARE,
) -> list[dict[str, str]]:
    """`build_balanced_pairs`의 이전 이름 호환 래퍼."""
    return build_balanced_pairs(
        data_dir,
        sheet_split=sheet_split,
        sheet_format=sheet_format,
        include_synthetic=include_synthetic,
        include_avoid=include_avoid,
        rebalance=rebalance,
        target_share=target_share,
    )


def split_for_stage(pairs: list[dict[str, str]], stage: str) -> list[dict[str, str]]:
    """stage별로 페어를 고른다(stage 1·2는 train 스플릿 전용 학습 파일)."""
    if stage == "1":
        return [p for p in pairs if p["split"] == "train" and p["rejection_type"] == "avoid_example"]
    if stage == "2":
        return [p for p in pairs if p["split"] == "train" and p["rejection_type"] in SHEET_VIOLATION_TYPES]
    if stage == "balanced":
        return list(pairs)
    if stage == "all":
        return list(pairs)
    raise ValueError(f"unknown stage: {stage}")


def sheet_violation_share(pairs: list[dict[str, str]]) -> float:
    if not pairs:
        return 0.0
    n = sum(1 for p in pairs if p["rejection_type"] in SHEET_VIOLATION_TYPES)
    return n / len(pairs) * 100.0


def write_jsonl(pairs: list[dict[str, str]], out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as f:
        for pair in pairs:
            f.write(json.dumps(pair, ensure_ascii=False, separators=(",", ":")) + "\n")


def summarize(pairs: list[dict[str, str]]) -> dict[str, Any]:
    by_type = Counter(p["rejection_type"] for p in pairs)
    by_split = Counter(p["split"] for p in pairs)
    per_split = {}
    for split in sheetlib.SHEET_SPLITS:
        sp = [p for p in pairs if p["split"] == split]
        per_split[split] = {
            "total": len(sp),
            "sheet_violation": sum(1 for p in sp if p["rejection_type"] in SHEET_VIOLATION_TYPES),
            "sheet_violation_share_pct": round(sheet_violation_share(sp), 2),
        }
    return {
        "total": len(pairs),
        "by_rejection_type": {t: by_type.get(t, 0) for t in REJECTION_TYPES},
        "by_split": {s: by_split.get(s, 0) for s in sheetlib.SHEET_SPLITS},
        "sheet_violation": sum(1 for p in pairs if p["rejection_type"] in SHEET_VIOLATION_TYPES),
        "sheet_violation_share_pct": round(sheet_violation_share(pairs), 2),
        "per_split": per_split,
    }


def _write_stage_outputs(
    pairs: list[dict[str, str]],
    stage: str,
    out_dir: Path,
    sheet_split: str,
) -> list[Path]:
    outputs: list[Path] = []
    train_pairs = [p for p in pairs if p["split"] == "train"]
    eval_pairs = [p for p in pairs if p["split"] == "eval_unseen"]

    if stage == "balanced":
        if sheet_split in ("all", "train"):
            path = out_dir / "dpo_train_balanced.jsonl"
            write_jsonl(train_pairs, path)
            outputs.append(path)
        if sheet_split in ("all", "eval_unseen"):
            path = out_dir / "dpo_eval_unseen_balanced.jsonl"
            write_jsonl(eval_pairs, path)
            outputs.append(path)
        return outputs

    if stage == "1":
        selected = [p for p in train_pairs if p["rejection_type"] == "avoid_example"]
        path = out_dir / "dpo_stage1_translationese.jsonl"
        write_jsonl(selected, path)
        outputs.append(path)
        return outputs

    if stage == "2":
        selected = [p for p in train_pairs if p["rejection_type"] in SHEET_VIOLATION_TYPES]
        path = out_dir / "dpo_stage2_sheet_compliance.jsonl"
        write_jsonl(selected, path)
        outputs.append(path)
        return outputs

    if stage == "all":
        stage1 = [p for p in train_pairs if p["rejection_type"] == "avoid_example"]
        stage2 = [p for p in train_pairs if p["rejection_type"] in SHEET_VIOLATION_TYPES]
        for filename, subset in (
            ("dpo_stage1_translationese.jsonl", stage1),
            ("dpo_stage2_sheet_compliance.jsonl", stage2),
            ("dpo_train_balanced.jsonl", train_pairs),
            ("dpo_eval_unseen_balanced.jsonl", eval_pairs),
        ):
            path = out_dir / filename
            write_jsonl(subset, path)
            outputs.append(path)
        return outputs

    raise ValueError(f"unknown stage: {stage}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="ko-maltu-db DPO 선호도 페어 변환기 (v0.8.0)")
    ap.add_argument("--data-dir", type=Path, default=DATA_DIR)
    ap.add_argument("--out", type=Path, default=None, help="단일 출력 JSONL 경로")
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR, help="기본 출력 디렉터리 (기본: dist/)")
    ap.add_argument(
        "--stage",
        choices=list(STAGE_CHOICES),
        default="balanced",
        help="출력 단계: 1=번역투 전용(train), 2=시트 준수 전용(train), balanced=리밸런싱 train+eval(기본), all=4개 파일 모두",
    )
    ap.add_argument(
        "--sheet-split",
        choices=list(SHEET_SPLIT_CHOICES),
        default="all",
        help="사용할 시트 스플릿 (기본: all)",
    )
    ap.add_argument(
        "--sheet-format",
        choices=list(SHEET_FORMAT_CHOICES),
        default="text",
        help="prompt에 넣을 시트 렌더링 형식 (기본: text)",
    )
    ap.add_argument("--no-synthetic", action="store_true", help="시트 위반 반례(4종)를 제외")
    ap.add_argument("--no-avoid", action="store_true", help="avoid_examples 승격 페어를 제외")
    ap.add_argument(
        "--target-share",
        type=float,
        default=DEFAULT_TARGET_SHARE,
        help="리밸런싱 시트 위반 반례 목표 비중 (기본 0.30, 허용 0.25~0.35)",
    )
    ap.add_argument("--show", type=int, default=0, metavar="N", help="처음 N건 미리보기")
    args = ap.parse_args(argv)

    if not (TARGET_SHARE_RANGE[0] <= args.target_share <= TARGET_SHARE_RANGE[1]):
        print(
            f"WARNING: --target-share {args.target_share} is outside the recommended "
            f"{TARGET_SHARE_RANGE[0]:.2f}~{TARGET_SHARE_RANGE[1]:.2f} range",
            file=sys.stderr,
        )

    pairs = build_balanced_pairs(
        args.data_dir,
        sheet_split=args.sheet_split,
        sheet_format=args.sheet_format,
        include_synthetic=not args.no_synthetic,
        include_avoid=not args.no_avoid,
        rebalance=not args.no_synthetic,
        target_share=args.target_share,
    )
    if not pairs:
        print("No DPO pairs generated.", file=sys.stderr)
        return 1

    if args.out:
        if args.stage == "1":
            out_pairs = [p for p in pairs if p["split"] == "train" and p["rejection_type"] == "avoid_example"]
        elif args.stage == "2":
            out_pairs = [p for p in pairs if p["split"] == "train" and p["rejection_type"] in SHEET_VIOLATION_TYPES]
        else:
            out_pairs = pairs
        write_jsonl(out_pairs, args.out)
        outputs = [args.out]
        shown_pairs = out_pairs
    else:
        outputs = _write_stage_outputs(pairs, args.stage, args.out_dir, args.sheet_split)
        shown_pairs = pairs
        if args.stage == "all":
            shown_pairs = pairs

    summary = summarize(pairs if not args.out else shown_pairs)
    print(f"Wrote {summary['total']:,} DPO pairs -> " + ", ".join(str(o) for o in outputs))
    print("  by rejection_type: " + ", ".join(f"{k}={v:,}" for k, v in summary["by_rejection_type"].items()))
    print("  by split: " + ", ".join(f"{k}={v:,}" for k, v in summary["by_split"].items()))
    print(
        "  sheet-violation share: "
        f"{summary['sheet_violation_share_pct']:.2f}% ({summary['sheet_violation']:,}/{summary['total']:,})"
    )
    for split, sp in summary["per_split"].items():
        print(
            f"    {split}: total={sp['total']:,}, sheet_violation={sp['sheet_violation']:,} "
            f"({sp['sheet_violation_share_pct']:.2f}%)"
        )
    if args.show > 0:
        for i, pair in enumerate(shown_pairs[: args.show], start=1):
            print(f"\n=== pair {i} ===")
            print(json.dumps(pair, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
