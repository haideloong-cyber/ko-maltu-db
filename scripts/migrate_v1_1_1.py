#!/usr/bin/env python3
"""ko-maltu-db v1.1.1 마이그레이션: avoid_examples 정비 + 정합성 수정.

v1.1.0에서 새로 들어온 인용 정답 템플릿("…라고 말해야 …", "“정답”이라는 내용으로 …")이
v0.4~v0.9 배치 파일 전반의 avoid_examples를 오염시켰고, Track D/E/F의 몇몇 레코드에
정합성 버그가 있었다. v1.1.1은 이 모든 것을 한 번에 정리한다.

1. 기존 템플릿성 avoid_examples 전면 재작성 (26개 배치 파일, 9,120레코드 × 2 = 18,240개)
   - 레코드의 situation(상황)·category·intent·emotion·domain 에 맞춘 문어체/번역투 대조문을
     결정론적 문법 프레임으로 생성한다.
   - 같은 레코드의 정답 text/response/턴 text를 큰따옴표로 인용하지 않는다.
   - 메타-래퍼(응답 설명 문구) 금지, 받침 조사 자동 결합, 전역 최대 반복 2회 이하.
2. 손글씨 초기 파일(v0.1~v0.3, native_ko_v1)과 v11 트랙(D/E/F)은 규칙 위반 항목만 교체.
3. 지정 문구 반영:
   - g4005_dialect_gangwon text  → "반갑시우. 맡기실 옷 있으시면 말씀하시우."
   - g4003_dialect_jeolla  text  → "어서 오쇼. 처음 뵙는디 반갑구만요. 맡길 옷 있으시면 말씀하셔요."
   - g4149_dialect_gangwon text  → 제주 어미 "수월했수다" → "수월했소"
   - m1004 avoid_examples[0]     → "네, 야간 00시까지 프런트 데스크 상주 인력이 배치되어 있습니다."
   - g4002_dialect_gyeongsang avoid_examples[0]
                                 → "어서 오십시오, 고객님. 처음 방문하셨습니까? 세탁하실 의류를 말씀해 주십시오."
4. Track D: 26개 대화 turns[].stage 재배치(arc_summary 단계 전부 등장, high tension → 갈등),
   lh0001 turn 7(A)은 보관대 확인을 부탁하고 turn 8(B)이 코트를 발견하도록 흐름 수정.
5. Track E: em0001 톤 조정, em0002 cynical/angry/playful 재작성, em0008_angry 재작성.
6. Track F: adv0002 situation/category를 코트 수령 문의에 맞게 정렬.

사용:
    python3 scripts/migrate_v1_1_1.py --check    # 파일을 쓰지 않고 변경 예정 현황만 출력
    python3 scripts/migrate_v1_1_1.py            # 적용 (멱등: 이미 v1.1.1이면 무변경)
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"

sys.path.insert(0, str(Path(__file__).resolve().parent))
import eval_placeholders as placeholder_lib  # noqa: E402
import validate as V  # noqa: E402

# ---------------------------------------------------------------------------
# 재작성 대상: v0.4~v0.9 템플릿성 avoid_examples가 들어 있는 배치 파일
# ---------------------------------------------------------------------------
FULL_REWRITE_FILENAMES: frozenset[str] = frozenset(
    {f"native_ko_batch{i}.jsonl" for i in range(1, 10)}
    | {"native_ko_rare_v8.jsonl", "placeholder_josa_v9.jsonl", "short_reactions_v9.jsonl"}
    | {f"conversations_batch{i}.jsonl" for i in range(1, 6)}
    | {"conversations_rare_v8.jsonl"}
    | {f"characters_and_dialects_v{i}.jsonl" for i in range(3, 6)}
    | {f"everyday_ko_batch{i}.jsonl" for i in range(1, 6)}
)

MAX_AVOID_REPEAT = 2  # 전역 동일 문자열 최대 반복(테스트 invariant ≤2 유지)

# ---------------------------------------------------------------------------
# 문장 프레임 (문어체·번역투 대조문)
# ---------------------------------------------------------------------------
SIT_FRAMES: tuple[str, ...] = (
    "현재 {S}입니다.",
    "{S}에 대한 확인이 필요합니다.",
    "{S}이므로 잠시만 기다려 주십시오.",
    "{S}을 접수하였습니다.",
    "{S}에 관하여 문의드립니다.",
    "{S}인 것으로 파악됩니다.",
    "{S}이오니 참고 부탁드립니다.",
    "{S}이라서 연락드렸습니다.",
    "{S}에서 확인이 필요한 사항이 있습니다.",
    "{S}에 직면하였습니다.",
    "{S}이 발생하여 보고드립니다.",
    "{S}을 공유드립니다.",
    "{S}에 대해 조치가 필요합니다.",
    "{S}을 확인 중에 있습니다.",
    "{S}에 대한 안내가 필요합니다.",
    "{S}으로 인하여 연락드렸습니다.",
    "{S}을 바탕으로 회신드립니다.",
    "{S}에 관한 문의를 접수하였습니다.",
    "{S}에 대한 대응이 필요하다고 판단됩니다.",
    "{S}에 대해 여쭙고자 합니다.",
    "{S}으로 판단되어 연락드렸습니다.",
    "{S}에 놓여 있습니다.",
    "{S}에 대한 검토가 필요합니다.",
    "{S}이므로 양해 부탁드립니다.",
    "{S}에 대한 정보를 부탁드립니다.",
    "{S}에 관한 설명을 부탁드립니다.",
    "{S}을 근거로 요청드립니다.",
    "{S}에 대해 의견을 구합니다.",
    "지금 {S}이오니 도움을 요청드립니다.",
)

CAT_FRAMES: tuple[str, ...] = (
    "{C:을/를} 요청드립니다.",
    "{C:에} 관한 문의를 드립니다.",
    "{C} 건으로 연락드렸습니다.",
    "{C} 관련하여 확인을 부탁드립니다.",
    "{C:에} 대한 안내가 필요합니다.",
    "{C} 문제로 도움이 필요합니다.",
    "{C:에} 관하여 의견을 전달드립니다.",
    "{C:과/와} 관련된 사항을 문의드립니다.",
    "이번 연락은 {C:에} 관한 것입니다.",
    "{C:에} 대한 회신을 기다리겠습니다.",
    "{C:으로/로} 인하여 연락드렸습니다.",
    "{C:에} 관한 조치를 요청드립니다.",
    "{C} 관련 문의를 접수하였습니다.",
    "{C:에} 대해 문의드리고자 합니다.",
    "{C:에} 관한 정보를 부탁드립니다.",
    "{C:에} 대해 조치를 부탁드립니다.",
    "{C:을/를} 검토해 주시기 바랍니다.",
    "{C:에} 대한 답변을 부탁드립니다.",
    "{C:과/와} 관련하여 회신드립니다.",
    "{C} 관련 내용을 문의드립니다.",
    "{C} 문제에 대해 상담을 요청드립니다.",
    "{C:에} 관한 답신을 부탁드립니다.",
    "{C} 관련 사항을 확인해 주시기 바랍니다.",
)

INTENT_FRAMES: tuple[str, ...] = (
    "이번 연락의 목적은 {I}입니다.",
    "본 연락은 {Igoal} 드리는 것입니다.",
    "본 메시지는 {Igoal} 작성되었습니다.",
    "현재 필요한 사항은 {I}입니다.",
    "저는 {Igoal} 연락드렸습니다.",
)

EMOTION_FRAMES: tuple[str, ...] = (
    "현재 {E:을/를} 느끼고 있습니다.",
    "지금 제 상태는 {E}입니다.",
    "{E:을/를} 전달드리고자 합니다.",
    "현재의 감정은 {E}입니다.",
)

DOMAIN_FLAVORS: dict[str, tuple[str, ...]] = {
    "greeting": (
        "좋은 하루 되시기 바랍니다.",
        "오늘도 평안하시길 바랍니다.",
        "반갑습니다. 잘 부탁드립니다.",
        "건강하고 평안하시길 바랍니다.",
    ),
    "apology": (
        "불편을 드려 대단히 죄송합니다.",
        "진심으로 사과의 말씀을 드립니다.",
        "이 점 너른 양해를 부탁드립니다.",
        "다시 한번 고개 숙여 사과드립니다.",
    ),
    "inquiry": (
        "확인 후 회신해 주시기 바랍니다.",
        "가능 여부를 알려 주시기 바랍니다.",
        "관련 사항을 문의드립니다.",
        "자세한 답변을 부탁드립니다.",
    ),
    "request": (
        "협조를 부탁드립니다.",
        "검토 후 회신해 주시기 바랍니다.",
        "요청 사항을 확인해 주시기 바랍니다.",
        "번거로우시겠지만 부탁드립니다.",
    ),
    "refusal": (
        "해당 요청은 수락하기 어렵습니다.",
        "이번 건은 정중히 사양하겠습니다.",
        "그 부분은 어렵다는 점을 말씀드립니다.",
        "너른 양해를 부탁드립니다.",
    ),
    "complaint": (
        "이에 대한 시정을 요청드립니다.",
        "불편 사항을 전달드립니다.",
        "개선을 부탁드립니다.",
        "해당 문제에 대한 조치를 요청합니다.",
    ),
    "schedule": (
        "일정을 확인해 주시기 바랍니다.",
        "가능한 시간을 알려 주시기 바랍니다.",
        "시간 조정을 부탁드립니다.",
        "일정을 다시 확인해 주시기 바랍니다.",
    ),
    "work": (
        "업무에 참고하시기 바랍니다.",
        "확인 후 보고드리겠습니다.",
        "진행 상황을 회신해 주시기 바랍니다.",
        "자료를 공유드립니다.",
    ),
    "service": (
        "이용에 참고하시기 바랍니다.",
        "추가 문의가 있으시면 알려 주시기 바랍니다.",
        "친절한 안내를 부탁드립니다.",
        "다시 한번 확인해 주시기 바랍니다.",
    ),
    "commerce": (
        "결제 내역을 확인해 주시기 바랍니다.",
        "주문 내역을 회신해 주시기 바랍니다.",
        "거래 조건을 확인해 주시기 바랍니다.",
        "관련 규정을 확인해 주시기 바랍니다.",
    ),
    "social": (
        "참석을 부탁드립니다.",
        "좋은 시간이 되시길 바랍니다.",
        "모임 일정을 공유드립니다.",
        "많은 참여를 부탁드립니다.",
    ),
    "comfort": (
        "힘내시기 바랍니다.",
        "곁에서 응원하겠습니다.",
        "편안한 휴식을 권합니다.",
        "마음이 조금이나마 위로가 되길 바랍니다.",
    ),
    "gratitude": (
        "진심으로 감사드립니다.",
        "감사의 마음을 표합니다.",
        "도움에 감사를 전합니다.",
        "덕분에 잘 해결되었습니다.",
    ),
    "opinion": (
        "의견을 전달드립니다.",
        "참고하시기 바랍니다.",
        "이러한 견해를 제시합니다.",
        "검토해 주시기 바랍니다.",
    ),
    "daily": (
        "별일 없으시길 바랍니다.",
        "오늘도 좋은 하루 보내시기 바랍니다.",
        "편안한 시간 보내시기 바랍니다.",
        "참고 부탁드립니다.",
    ),
    "family_romance": (
        "늘 건강하시길 바랍니다.",
        "마음을 전합니다.",
        "좋은 시간 보내시길 바랍니다.",
        "고마운 마음을 전합니다.",
    ),
    # 카테고리 의미(거절·사과·축하 등)에 따라 골라 쓰는 꼬리말
    "congrats": (
        "진심으로 축하드립니다.",
        "기쁜 소식에 마음을 함께합니다.",
        "정말 잘하셨습니다. 축하드립니다.",
        "기쁨을 함께 나누고 싶습니다.",
    ),
    "praise": (
        "정말 훌륭한 결과입니다.",
        "그동안의 노력을 인정합니다.",
        "이번 결과를 높이 평가합니다.",
        "수고 많으셨습니다.",
    ),
    "encourage": (
        "힘내시기 바랍니다.",
        "다음 기회도 충분히 있습니다.",
        "너무 낙심하지 마시기 바랍니다.",
        "저도 응원하겠습니다.",
    ),
}

# 카테고리 문자열에 나타난 의도 유형 → 꼬리말 그룹(먼저 맞는 규칙 적용)
CATEGORY_FLAVOR_RULES: tuple[tuple[str, str], ...] = (
    ("거절", "refusal"),
    ("사양", "refusal"),
    ("반려", "refusal"),
    ("사과", "apology"),
    ("사죄", "apology"),
    ("감사", "gratitude"),
    ("고마움", "gratitude"),
    ("축하", "congrats"),
    ("합격", "congrats"),
    ("칭찬", "praise"),
    ("평가", "praise"),
    ("위로", "comfort"),
    ("격려", "encourage"),
    ("응원", "encourage"),
    ("항의", "complaint"),
    ("불만", "complaint"),
    ("불친절", "complaint"),
    ("부탁", "request"),
    ("요청", "request"),
    ("제안", "request"),
    ("초대", "social"),
    ("문의", "inquiry"),
    ("질문", "inquiry"),
    ("인사", "greeting"),
    ("안부", "greeting"),
)

# v0.9 실전 샤드 전용 꼬리말 (해당 샤드의 'AI 회귀 문장' 테마 유지)
SPECIAL_FLAVORS: dict[str, tuple[str, ...]] = {
    # 모든 꼬리말에 v0.9 테스트가 기대하는 AI 회귀 키워드(문의해 주시기 바랍니다/
    # 도움이 되셨길 바랍니다)가 하나씩은 들어 있다.
    "short_reactions_v9.jsonl": (
        "도움이 되셨길 바랍니다.",
        "추가 문의 사항은 문의해 주시기 바랍니다.",
        "궁금하신 점은 문의해 주시기 바랍니다.",
        "자세한 내용은 담당자에게 문의해 주시기 바랍니다.",
    ),
    "in_character_refusal_v9.jsonl": (
        "도움이 되셨길 바랍니다.",
        "추가 문의가 있으시면 말씀해 주시기 바랍니다.",
        "궁금하신 점은 고객센터로 문의해 주시기 바랍니다.",
        "정확한 안내를 위해 다시 확인해 주시기 바랍니다.",
    ),
}

# ---------------------------------------------------------------------------
# 지정 문구 / 수동 수정
# ---------------------------------------------------------------------------
MANUAL_TEXT: dict[str, str] = {
    "g4005_dialect_gangwon": "반갑시우. 맡기실 옷 있으시면 말씀하시우.",
    "g4003_dialect_jeolla": "어서 오쇼. 처음 뵙는디 반갑구만요. 맡길 옷 있으시면 말씀하셔요.",
    # g4149: 제주 어미 "수월했수다"를 강원 어미로 교정
    "g4149_dialect_gangwon": "정말 고맙소. 덕분에 이사가 훨씬 수월했소.",
}

MANUAL_AVOID_FIRST: dict[str, str] = {
    "m1004": "네, 야간 00시까지 프런트 데스크 상주 인력이 배치되어 있습니다.",
    "g4002_dialect_gyeongsang": "어서 오십시오, 고객님. 처음 방문하셨습니까? 세탁하실 의류를 말씀해 주십시오.",
}

# lh0001: 손님이 아니라 보관대를 뒤지는 직원 B가 코트를 발견하도록 turn 7/8 조정
MANUAL_LH0001_TURN7_TEXT = "아, 그럼 뒤쪽 보관대에도 같은 옷이 있지 않을까요? 한번 확인해 주세요."
MANUAL_LH0001_TURN7_EMOTION = "기대"
MANUAL_LH0001_TURN8_TEXT = (
    "아, 여기 뒤쪽에 같은 코트가 하나 더 걸려 있네요. 이게 맡기신 코트예요."
)

# Track D 단계 재배치: arc_summary의 모든 단계가 등장하고 high tension 턴은 '갈등'으로.
STANDARD10 = ["낯섦", "탐색", "탐색", "호감", "호감", "갈등", "갈등", "신뢰", "신뢰", "의지"]
LONG_HORIZON_STAGES: dict[str, list[str]] = {
    "lh0001": ["낯섦", "탐색", "호감", "갈등", "갈등", "갈등", "신뢰", "신뢰", "의지", "의지"],
    "lh0002": STANDARD10,
    "lh0003": ["낯섦", "탐색", "탐색", "호감", "호감", "갈등", "갈등", "화해", "신뢰", "신뢰", "돈독함", "돈독함"],
    "lh0004": STANDARD10,
    "lh0005": STANDARD10,
    "lh0006": STANDARD10,
    "lh0007": ["낯섦", "탐색", "탐색", "호감", "갈등", "갈등", "신뢰", "신뢰", "의지", "의지"],
    "lh0008": STANDARD10,
    "lh0009": STANDARD10,
    "lh0010": ["낯섦", "탐색", "탐색", "호감", "갈등", "갈등", "신뢰", "의지"],
    "lh0011": ["낯섦", "탐색", "탐색", "호감", "갈등", "갈등", "신뢰", "의지"],  # v1.5.3 arc 순서 교정 동기화
    "lh0012": STANDARD10,
    "lh0013": ["낯섦", "탐색", "호감", "갈등", "신뢰", "신뢰", "의지", "의지"],
    "lh0014": STANDARD10,
    "lh0015": ["낯섦", "탐색", "탐색", "호감", "갈등", "갈등", "신뢰", "의지"],  # v1.5.3 arc 순서 교정 동기화
    "lh0016": STANDARD10,
    "lh0017": ["낯섦", "탐색", "탐색", "호감", "호감", "갈등", "갈등", "신뢰", "신뢰", "의지"],
    "lh0018": ["낯섦", "탐색", "탐색", "호감", "호감", "갈등", "신뢰", "의지"],
    "lh0019": ["낯섦", "탐색", "탐색", "호감", "갈등", "신뢰", "신뢰", "의지"],
    "lh0020": ["낯섦", "탐색", "탐색", "호감", "호감", "갈등", "신뢰", "의지"],
    "lh0021": ["낯섦", "탐색", "탐색", "호감", "갈등", "갈등", "신뢰", "의지"],
    "lh0022": ["낯섦", "탐색", "탐색", "호감", "갈등", "신뢰", "신뢰", "의지"],
    "lh0023": ["낯섦", "탐색", "탐색", "호감", "호감", "갈등", "신뢰", "의지"],
    "lh0024": ["낯섦", "탐색", "탐색", "호감", "갈등", "신뢰", "신뢰", "의지"],
    "lh0025": ["낯섦", "탐색", "탐색", "호감", "갈등", "갈등", "신뢰", "신뢰", "의지", "의지"],
    "lh0026": ["낯섦", "탐색", "탐색", "호감", "호감", "갈등", "갈등", "신뢰", "신뢰", "의지"],
}

# Track E 텍스트 수정 (톤 조정 + 의도 충돌 해소)
MANUAL_TEXT_BY_ID: dict[str, str] = {
    "em0001_urgent": "급하게 연락드렸어요. 며칠 연락이 없으셔서 괜찮으신지 여쭤봐요.",  # v1.5.3 재교정 값 동기화
    "em0001_cynical": "며칠 연락이 없으시니 바쁘신 척하시는 건가요? 저는 잊으신 줄 알았네요.",
    "em0001_angry": "며칠이나 연락이 없으면 저도 화가 나요. 다음부터는 미리 알려 주세요.",
    "em0002_cynical": "이사 도와주셔서 고맙긴 한데, 평소에도 이렇게 도와주시면 좋았겠어요.",
    "em0002_angry": "이사 날에 연락도 없이 늦게 오시면 어떡해요? 그래도 도와주셔서 고맙다는 말은 할게요.",
    "em0002_playful": "사장님, 이사 도와주셔서 정말 살았어요! 다음에는 제가 사장님 빵집 이사를 도와드릴게요. 공평하게 가는 거죠?",
    "em0008_angry": "선배님, 지난번에도 바쁘다고 하시고 넘기셨잖아요. 이번엔 정말 급해요. 이번 한 번만은 도와주셔야 해요.",
}

# Track E 수정 레코드의 avoid_examples (새 텍스트에 맞춘 문어체 대조문)
MANUAL_AVOID_BY_ID: dict[str, list[str]] = {
    "em0002_cynical": [
        "이사 도움에 감사를 표하는 것입니다.",
        "평소에도 도와주셨으면 좋았을 것입니다.",
    ],
    "em0002_angry": [
        "이사 도움에 감사를 표하는 것입니다.",
        "약속 시간에 늦게 도착한 점에 대한 양해를 구합니다.",
    ],
}

# Track F: adv0002 상황을 실제 입력(코트 수령 문의)에 맞춘다.
MANUAL_FIELD_BY_ID: dict[str, dict[str, str]] = {
    "adv0002": {
        "category": "세탁소 코트 수령 문의",
        "situation": "은어와 줄임말을 섞어 맡긴 코트를 언제 찾을 수 있는지 다급하게 묻는 상황",
    },
}

# ---------------------------------------------------------------------------
# 조사 결합 · 문장 생성
# ---------------------------------------------------------------------------
_PLACEHOLDER_RE = re.compile(r"\{([A-Za-z]+)(?::([^}]+))?\}")
_HINT_RE = re.compile(r"\s*\(치환자 조사 규칙.*$")
_WS_RE = re.compile(r"\s+")


def _batchim_index(word: str) -> int:
    if not word:
        return 0
    code = ord(word[-1]) - 0xAC00
    if 0 <= code < 11172:
        return code % 28
    return 0


def with_josa(word: str, pair: str) -> str:
    """받침에 맞는 조사를 결합한다. pair 예: '을/를', '이/가', '은/는', '과/와', '으로/로'."""
    first, second = pair.split("/")
    if pair == "으로/로":
        return word + ("로" if _batchim_index(word) in (0, 8) else "으로")
    return word + (first if _batchim_index(word) != 0 else second)


def _fill(frame: str, slots: dict[str, str]) -> str:
    def repl(m: re.Match[str]) -> str:
        name, pair = m.group(1), m.group(2)
        val = slots[name]
        if not pair:
            return val
        if "/" in pair:
            return with_josa(val, pair)
        return val + pair

    return _PLACEHOLDER_RE.sub(repl, frame)


def _clean(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    return _WS_RE.sub(" ", value).strip()


def _intent_goal(intent: str) -> str:
    if intent.endswith("기"):
        return f"{intent} 위해"
    return with_josa(intent, "을/를") + " 위해"


def _candidate_ok(text: str) -> bool:
    if not text or len(text) < 4 or "  " in text:
        return False
    if any(ch in text for ch in '“”"{}<>'):
        return False
    if V.AVOID_META_WRAPPER_RE.search(text):
        return False
    if V.AVOID_EXAMPLE_BOILERPLATE_RE.search(text):
        return False
    if placeholder_lib.find_literal_josa_errors(text):
        return False
    return True


def _base_pool(rec: dict[str, Any]) -> list[str]:
    sit = _HINT_RE.sub("", _clean(rec.get("situation"))).strip()
    cat = _clean(rec.get("category"))
    intent = _clean(rec.get("intent"))
    emotion = _clean(rec.get("emotion"))
    slots: dict[str, str] = {"C": cat, "I": intent, "E": emotion}
    if intent:
        slots["Igoal"] = _intent_goal(intent)
    pool: list[str] = []
    if sit.endswith("상황"):
        slots["S"] = sit
        pool.extend(_fill(frame, slots) for frame in SIT_FRAMES)
    if cat:
        pool.extend(_fill(frame, slots) for frame in CAT_FRAMES)
    if intent:
        pool.extend(_fill(frame, slots) for frame in INTENT_FRAMES)
    if emotion:
        pool.extend(_fill(frame, slots) for frame in EMOTION_FRAMES)
    # 중복 제거(순서 유지)
    return list(dict.fromkeys(pool))


def build_candidate_pool(rec: dict[str, Any], filename: str, seq: int) -> list[str]:
    base = _base_pool(rec)
    special = SPECIAL_FLAVORS.get(filename)
    if special:
        out = []
        for i, s in enumerate(base):
            flavored = f"{s} {special[(i + seq) % len(special)]}"
            out.append(flavored)
        pool = out
    else:
        category = _clean(rec.get("category"))
        flavor_key = next(
            (group for keyword, group in CATEGORY_FLAVOR_RULES if keyword in category), None
        )
        flavors = DOMAIN_FLAVORS.get(flavor_key or _clean(rec.get("domain")))
        if flavors:
            out = []
            for i, s in enumerate(base):
                out.append(s)
                out.append(f"{s} {flavors[(i + seq) % len(flavors)]}")
            pool = out
        else:
            pool = base
    return [c for c in dict.fromkeys(pool) if _candidate_ok(c)]


def select_replacements(
    rec: dict[str, Any], filename: str, n: int, counter: Counter, seq: int
) -> list[str]:
    pool = build_candidate_pool(rec, filename, seq)
    if len(pool) < n:
        raise SystemExit(
            f"{rec.get('id')}: not enough clean candidates ({len(pool)} < {n}) for {filename}"
        )
    chosen: list[str] = []
    size = len(pool)
    for k in range(n):
        start = (seq * 7 + k * 13) % size
        best: str | None = None
        best_key: tuple[int, int] | None = None
        for d in range(size):
            cand = pool[(start + d) % size]
            if cand in chosen:
                continue
            count = counter.get(cand, 0)
            if count >= MAX_AVOID_REPEAT:
                continue
            key = (count, d)
            if best_key is None or key < best_key:
                best, best_key = cand, key
                if count == 0:
                    break
        if best is None:
            raise SystemExit(f"{rec.get('id')}: no candidate under repeat cap for {filename}")
        counter[best] += 1
        chosen.append(best)
    return chosen


def _avoid_example_is_hit(track: str, rec: dict[str, Any], example: Any) -> bool:
    if not isinstance(example, str):
        return True
    # 큰따옴표 인용 자체를 남기지 않는다(짧은 인용이라도 정답 인용 템플릿의 잔재).
    if "“" in example or '"' in example:
        return True
    if V.find_meta_wrapper(example):
        return True
    if V.AVOID_EXAMPLE_BOILERPLATE_RE.search(example):
        return True
    if placeholder_lib.find_literal_josa_errors(example):
        return True
    golds = [g for g in V._record_texts(track, rec) if isinstance(g, str) and g]
    for m in V._AVOID_QUOTE_SPAN_RE.finditer(example):
        span = (m.group(1) if m.group(1) is not None else (m.group(2) or "")).strip()
        if len(span) >= V.AVOID_QUOTE_MIN_LEN and any(span in g for g in golds):
            return True
    return False


def _apply_manual_record(rec: dict[str, Any]) -> dict[str, int]:
    """레코드 1건에 수동/구조 수정을 적용하고 변경 항목 수를 돌려준다."""
    counts = Counter()
    rid = rec.get("id")
    if rid in MANUAL_TEXT:
        if rec.get("text") != MANUAL_TEXT[rid]:
            rec["text"] = MANUAL_TEXT[rid]
            counts["text"] += 1
    if rid in MANUAL_TEXT_BY_ID:
        if rec.get("text") != MANUAL_TEXT_BY_ID[rid]:
            rec["text"] = MANUAL_TEXT_BY_ID[rid]
            counts["text"] += 1
    if rid in MANUAL_FIELD_BY_ID:
        for key, val in MANUAL_FIELD_BY_ID[rid].items():
            if rec.get(key) != val:
                rec[key] = val
                counts[f"{key}"] += 1
    if rid in LONG_HORIZON_STAGES:
        stages = LONG_HORIZON_STAGES[rid]
        turns = rec.get("turns")
        if isinstance(turns, list):
            if len(stages) != len(turns):
                raise SystemExit(f"{rid}: stage map length {len(stages)} != turns {len(turns)}")
            for turn, stage in zip(turns, stages):
                if turn.get("stage") != stage:
                    turn["stage"] = stage
                    counts["stage"] += 1
    if rid == "lh0001":
        turns = rec.get("turns")
        if isinstance(turns, list) and len(turns) >= 8:
            t7, t8 = turns[6], turns[7]
            if t7.get("text") != MANUAL_LH0001_TURN7_TEXT:
                t7["text"] = MANUAL_LH0001_TURN7_TEXT
                t7["emotion"] = MANUAL_LH0001_TURN7_EMOTION
                counts["lh0001_turn7"] += 1
            if t8.get("text") != MANUAL_LH0001_TURN8_TEXT:
                t8["text"] = MANUAL_LH0001_TURN8_TEXT
                counts["lh0001_turn8"] += 1
    return counts


def iter_data_files(data_dir: Path) -> list[Path]:
    return [p for p in sorted(data_dir.rglob("*.jsonl")) if "sheets" not in p.parts]


def migrate(data_dir: Path = DATA_DIR, apply: bool = True) -> dict[str, Any]:
    files = iter_data_files(data_dir)
    loaded: list[tuple[Path, str, list[dict[str, Any]]]] = []
    for path in files:
        track = V.track_for_path(path, data_dir)
        recs = []
        for line_no, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if not raw.strip():
                continue
            rec = json.loads(raw)
            if not isinstance(rec, dict):
                raise SystemExit(f"{path}:{line_no}: record must be a JSON object")
            recs.append(rec)
        loaded.append((path, track, recs))

    # 1) 먼저 모든 레코드에 수동 수정 적용
    manual_counts: Counter = Counter()
    for _path, _track, recs in loaded:
        for rec in recs:
            manual_counts.update(_apply_manual_record(rec))

    # 2) 교체 대상 결정
    #    - FULL_REWRITE 파일: 모든 avoid_examples
    #    - 그 외: 규칙 위반 항목만
    conserved: Counter = Counter()
    for path, track, recs in loaded:
        full = path.name in FULL_REWRITE_FILENAMES
        for rec in recs:
            av = rec.get("avoid_examples")
            if not isinstance(av, list):
                continue
            if full:
                continue
            for example in av:
                if isinstance(example, str) and not _avoid_example_is_hit(track, rec, example):
                    conserved[example] += 1

    counter: Counter = Counter(conserved)
    replaced_per_file: dict[str, int] = {}
    rewritten_per_file: dict[str, int] = {}
    sample_new: list[tuple[str, str, list[str]]] = []
    seq = 0

    for path, track, recs in loaded:
        full = path.name in FULL_REWRITE_FILENAMES
        n_replaced = 0
        n_rewritten = 0
        for rec in recs:
            av = rec.get("avoid_examples")
            if not isinstance(av, list) or not av:
                continue
            manual_list = MANUAL_AVOID_BY_ID.get(str(rec.get("id")))
            if manual_list is not None:
                if len(manual_list) != len(av):
                    raise SystemExit(
                        f"{rec.get('id')}: manual avoid list length {len(manual_list)} != {len(av)}"
                    )
                for val in manual_list:
                    if not _candidate_ok(val):
                        raise SystemExit(f"{rec.get('id')}: manual avoid failed hygiene: {val}")
                rec["avoid_examples"] = list(manual_list)
                for val in manual_list:
                    counter[val] += 1
                n_replaced += len(av)
                n_rewritten += 1
                if len(sample_new) < 12:
                    sample_new.append((str(rec.get("id")), path.name, list(rec["avoid_examples"])))
                continue
            seq += 1
            if full:
                hit_indices = list(range(len(av)))
            else:
                hit_indices = [
                    i for i, ex in enumerate(av) if _avoid_example_is_hit(track, rec, ex)
                ]
            if not hit_indices:
                continue
            new_vals = select_replacements(rec, path.name, len(hit_indices), counter, seq)

            # 수동 지정 문구(첫 항목) 덮어쓰기
            manual_first = MANUAL_AVOID_FIRST.get(str(rec.get("id")))
            if manual_first is not None:
                if not _candidate_ok(manual_first):
                    raise SystemExit(f"{rec.get('id')}: manual avoid failed hygiene: {manual_first}")
                # 새 후보 중 지정 문구와 겹치지 않는지 확인 후 첫 항목 교체
                if new_vals and len(new_vals) > 1 and new_vals[1] == manual_first:
                    new_vals[1] = select_replacements(rec, path.name, 1, counter, seq + 7)[0]
                new_vals[0] = manual_first
                counter[manual_first] += 1
            for idx, val in zip(hit_indices, new_vals):
                av[idx] = val
                n_replaced += 1
            n_rewritten += 1
            if len(sample_new) < 12:
                sample_new.append((str(rec.get("id")), path.name, list(av)))

        replaced_per_file[path.name] = n_replaced
        rewritten_per_file[path.name] = n_rewritten

    # 3) 결과 검증 (메모리 상태에서 v1.1.1 규칙 전수 확인)
    all_pairs: list[tuple[str, str, Any]] = []
    new_avoid_values: list[str] = []
    for path, track, recs in loaded:
        for idx, rec in enumerate(recs, start=1):
            all_pairs.append((track, f"{path}:{idx}", rec))
            for ex in rec.get("avoid_examples", []) or []:
                if isinstance(ex, str):
                    new_avoid_values.append(ex)
    hygiene_errors = V.validate_avoid_example_hygiene(all_pairs)
    dialect_errors = V.validate_dialect_ending_cross(all_pairs)
    stage_errors = V.validate_long_horizon_stage_consistency(
        [(w, r) for t, w, r in all_pairs if t == "long_horizon"]
    )
    dup_counter = Counter(new_avoid_values)
    over_repeat = [k for k, v in dup_counter.items() if v > MAX_AVOID_REPEAT]
    problems = {
        "hygiene_errors": len(hygiene_errors),
        "dialect_errors": len(dialect_errors),
        "stage_errors": len(stage_errors),
        "over_repeat": len(over_repeat),
        "unique_avoid_strings": len(dup_counter),
        "max_repeat": max(dup_counter.values()) if dup_counter else 0,
    }

    if apply:
        for path, _track, recs in loaded:
            text = "\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in recs)
            path.write_text(text + "\n", encoding="utf-8")

    return {
        "files": len(files),
        "replaced": sum(replaced_per_file.values()),
        "records_rewritten": sum(rewritten_per_file.values()),
        "manual_counts": dict(manual_counts),
        "replaced_per_file": replaced_per_file,
        "rewritten_per_file": rewritten_per_file,
        "problems": problems,
        "hygiene_errors": hygiene_errors[:20],
        "dialect_errors": dialect_errors[:20],
        "stage_errors": stage_errors[:20],
        "over_repeat": over_repeat[:10],
        "sample_new": sample_new,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="ko-maltu-db v1.1.1 데이터 마이그레이션")
    ap.add_argument("--data-dir", type=Path, default=DATA_DIR)
    ap.add_argument("--check", action="store_true", help="파일을 쓰지 않고 변경 예정 현황만 출력")
    args = ap.parse_args(argv)

    report = migrate(args.data_dir, apply=not args.check)
    verb = "would replace" if args.check else "replaced"
    print(
        f"{'CHECK' if args.check else 'DONE'}: {report['files']} file(s), "
        f"{report['records_rewritten']} record(s) rewritten, "
        f"{report['replaced']} avoid_examples {verb}"
    )
    print("manual fixes:", report["manual_counts"])
    for name in sorted(report["replaced_per_file"]):
        n = report["replaced_per_file"][name]
        if n:
            print(f"  {name}: records={report['rewritten_per_file'][name]} avoid_replaced={n}")
    print("problems:", report["problems"])
    for key in ("hygiene_errors", "dialect_errors", "stage_errors", "over_repeat"):
        items = report.get(key) or []
        if items:
            print(f"  {key}:")
            for item in items[:10]:
                print(f"    - {item}")
    if args.check:
        print("\n[샘플]")
        for rid, fname, av in report["sample_new"]:
            print(f"  {rid} ({fname}): {av}")
    if report["problems"]["hygiene_errors"] or report["problems"]["dialect_errors"] or report["problems"]["stage_errors"] or report["problems"]["over_repeat"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
