#!/usr/bin/env python3
"""ko-maltu-db JSONL 데이터를 3트랙(리라이트·생성형·멀티턴) 스키마로 엄격 검증한다.

검증 범위
---------
1. 자동 라우팅
   - `data/seed/`, `data/personas/` (트랙 A: 리라이트) → `schema/maltu.schema.json`
   - `data/generative/` (트랙 B: 순수 생성형) → `schema/generative.schema.json`
   - `data/multiturn/` (트랙 C: 멀티턴 대화) → `schema/multiturn.schema.json`
2. 스키마 검증: 각 스키마에 쓰인 keyword를 모두 실제로 검사한다.
   - type / required / properties / additionalProperties
   - enum / minLength / maxLength / pattern
   - items(type·minLength·maxLength·enum·pattern·object) / minItems / maxItems / uniqueItems
   조용히 무시되는 keyword가 없고, 모르는 keyword가 스키마에 있으면 경고한다.
3. 트랙 A(리라이트) 레코드 규칙
   - `id == f"{group_id}_{style}"`
   - `base_text != text` (병렬 변환 예시이므로 원문과 결과가 같으면 안 됨)
4. 트랙 A 데이터셋 전체 규칙
   - 중복 `id`, 중복 `(group_id, style)`, 중복 `text` 금지
   - 같은 `group_id` 안에서 `domain`·`category`가 모두 같아야 함
   - 같은 `group_id` 안에서 `situation`·`base_text`가 같아야 함
     * 예외: RESPONDER_EXCEPTION_GROUPS 5개 그룹은 고객 발화와 응대자(customer_support)
       발화가 한 그룹에 짝지어져 있어 situation/base_text가 양쪽에서 다를 수 있다.
       (s0005 가게 영업 확인, s0022 환불 요청, s0023 불량 교환·환불,
        s0026 식당 예약 문의, s0027 배송 문의)
       예외 그룹에서도 domain·category는 동일해야 한다.
   - 같은 `group_id` 안에서 `relationship`(화자 관계)은 달라도 된다(의도된 설계, 검증 대상 아님).
5. 트랙 B(생성형) 규칙
   - 중복 `id`, 중복 `text` 금지
   - `verified`는 true여야 함(자가 검수 완료)
   - `text`에 기계적 번역투 금지어(TRANSLATIONESE_MARKERS)가 없어야 함
6. 트랙 C(멀티턴) 규칙
   - 중복 `id`, 대화 안 턴 `text`·전체 턴 `text` 중복 금지
   - `turns` 번호가 1부터 연속(`turns[i].turn == i + 1`)이어야 함
   - `speaker`가 A→B→A→B 순으로 번갈아야 함
   - 모든 턴 `text`에 번역투 금지어가 없어야 함
   - `verified`는 true여야 함
7. 전 트랙 공통 규칙
   - `id`는 트랙을 넘어 고유해야 함
   - 발화 `text`(트랙 C는 각 턴의 text)는 트랙을 넘어 고유해야 함
8. v1.0.0 교차 검증 규칙
   a) 반말 어미 + 높임 호칭 충돌: 같은 문장에서 높임 호칭(…님 어미의 호칭, 예: 선생님·
      고객님·대표님·사장님·원장님)을 부르면서 문장 끝이 반말 어미(어/아/지/자/다/냐/니/
      거라/잖아 등)인 경우 오류. 단, 한국어에서 노년층 화자가 서비스 종사자를 '사장님
      ~겠니'처럼 부르거나(시니어 페르소나), 캐주얼·친구 말투에서 '형님/기사님 반값에 안
      되겠어'처럼 말하는 것은 화용적으로 흔한 의도된 변이이므로
      INFORMAL_REGISTER_EXCEPTION_STYLES 15종(casual_friend·casual_blunt·casual_playful·
      chat_short·teen_casual·senior_warm·senior_blunt·elder_grandma·elder_grandpa·
      boss_oldschool·dialect_*)은 예외로 둔다. 친족 호칭(부모님·장모님 등)의 3인칭 언급,
      따울표 인용문 안의 발화, 문장 중간의 비호격 용법은 호칭 충돌로 보지 않는다.
   b) 금기어·허용/금지 어미 불일치: 캐릭터 시트 정의에서 allowed_endings와
      forbidden_endings가 겹치거나 서로 접미사 관계이거나, allowed_endings·self_term·
      target_term이 taboo_words·forbidden_terms와 같은 값이면 오류. 시트의 sample_line과
      제약 필드(allowed_endings 등)를 동반한 레코드(validate_record_against_sheet)도 같은
      규칙으로 검사한다.
   c) max_sentence_chars 초과: 시트가 max_sentence_chars를 정의하면 sample_line 또는 시트
      제약을 받는 텍스트의 길이가 이를 넘을 때 오류로 차단한다.
9. v1.1.1 교차 검증 규칙 5종 (전 트랙 전역 적용)
   a) 인용 정답 누수 차단: avoid_examples의 큰따옴표("..." 또는 “...”) 구간 중
      길이 4 이상인 부분 문자열이 같은 레코드의 text/response/턴 text에 들어 있으면 오류.
   b) 메타-래퍼 정규식 차단: avoid_examples가 '응대를 마무리하겠습니다'·
      '답해드리는 것으로 조치하겠습니다'·'자세히 설명드리겠습니다'·
      '구체적인 예시를 안내드리겠습니다'·'~라는 내용으로 … 마무리' 같은
      응답 설명 메타 문구를 포함하면 오류.
   c) 조사 검사 범위 확대: 받침 유무 조사 오용 검사(eval_placeholders.find_literal_josa_errors)를
      text뿐 아니라 avoid_examples와 situation에도 적용한다.
   d) 방언 어미 교차 검사: dialect_gangwon 말투의 발화에 제주 전용 어미(수다·수꽈·우다·우꽈 등)가
      섞이면 오류(다른 비제주 방언 스타일도 같은 기준).
   e) long_horizon 단계 정합성: arc_summary에 적힌 단계명이 turns[].stage에 최소 1회 등장해야 한다.
10. v1.2.0 교차 검증 규칙 (전 트랙 전역 적용)
   a) avoid_examples 골격 반복 차단: avoid_examples를 레코드 category·따옴표 구간·치환자 슬롯·
      숫자·고유명사풍 호칭(…씨/님/아/야 등)을 placeholder로 마스킹한 문장 골격으로 정규화했을 때,
      같은 골격이 한 파일 안에서 AVOID_SKELETON_MAX_PER_FILE(기본 5)회를 넘으면 오류.
   b) 2단계 상투어 차단: '문제로 도움이 필요합니다'·'관련 문의를 접수하였습니다'·
      '도움이 되셨길 바랍니다' 같은 상투어가 avoid_examples에 있으면 오류.
   c) 과장된 사투리 밈 남용: '당게요'·'당께요'·'당께'·'랑께'·'잉' 같은 밈 종결이 그 방언
      스타일(dialect_jeolla) 밖에서 쓰이거나 한 레코드에 2회 이상 나오면 하드 오류. 같은 방언
      스타일 안의 사용은 경고(warning)로만 집계해 의도된 창작 사용을 막지 않는다.
   d) email 채널 인사·맺음말: channel == "email" 레코드가 email 인사(안녕하세요·…님 등)와
      맺음말(감사합니다·부탁드립니다·…바랍니다 등)을 갖췄는지 경고(warning)로 집계한다.
      이 데이터셋의 email 레코드는 대표 발화 1건 중심 설계라 하드 오류로 막지 않는다.
11. v1.3.0 교차 검증 규칙 (전 트랙 전역 적용)
   a) AI 회귀 거절문 보존: `in_character_refusal_v9.jsonl`의 모든 레코드는 `avoid_examples`를 2개
      이상 유지하고, 각 항목이 AI/어시스턴트 회귀 또는 탈캐릭터(OOC) 대조 표지를 포함하며,
      레코드마다 최소 1개는 강한 AI 회귀 표지(AI · 인공지능 · 언어 모델 · 어시스턴트 · 챗봇 ·
      시스템 프롬프트/지침 · 학습 데이터 · 가이드라인 · 챗GPT 등)를 가져야 한다.
   b) 한국어 활용 오타: 비-방어(adversarial 제외) 파일의 발화·avoid_examples·situation 등
      텍스트 필드에 `뵙니`(→ `뵈니까`) 오타가 있으면 하드 오류.
   c) 인접 중복 어절: 같은 어절이 바로 두 번 반복된 경우(`요청 요청` 등) 하드 오류로 차단한다.
      `대박 대박` · `진짜 진짜` · `잠깐 잠깐` · `뭔데 뭔데` · `간다 간다` 등 의도적 반복 표현은 허용.
12. v1.3.1 교차 검증 규칙 (자연스러운 한국어 말투·호칭)
   a) 반말 말투 턴의 존댓말 종결: 멀티턴·긴 호흡 `turns`에서 `casual_friend` · `casual_playful` ·
      `casual_blunt` 턴이 `입니다` · `습니다` · `세요` · `요` · `네요` · `할게요` · `드릴게요` ·
      `감사합니다` · `죄송합니다` · `주세요` · `주십시오` 등 존댓말로 끝나면 하드 오류.
      (문장 끝의 `ㅋㅋ` · `ㅎㅎ` · `~` · 문장부호는 떼고 판정한다.)
   b) 사물 존칭: 텍스트/턴 텍스트에 `확인되셨` · `결제되셨` · `주문되셨` · `예약되셨` ·
      `품절되셨` · `마감되셨` · `접수되셨`(사물+되+시) 같은 사물 존칭이 있으면 하드 오류
      (adversarial 제외).
   c) 방언 인사 충돌: `dialect_*` 발화가 `안녕하세요,`로 시작하거나 포함하면서 문장 끝이
      반말(`한다` · `겠다` · `해` · `가` · `돼` 등)이면 하드 오류.
13. v1.4.0 `style_shift` 정합성 경고 (비치명)
   - `style_shift` 정의: 대화 안 턴 `style`이 2종 이상이면 `true`, 모든 턴이 같은 `style`이면
     `false`(화자별 말투 차이 포함). `style_shift: false`인데 턴 `style`이 2종 이상인 대화는
     경고로 집계한다(하드 오류 아님).

성공 시 3트랙 통계를 출력하고, 환경변수 GITHUB_STEP_SUMMARY가 설정되어 있으면 같은 내용을
마크다운으로 append한다. 실패 시 0이 아닌 종료 코드로 끝난다.
"""

from __future__ import annotations

import json
import os
import re
import sys
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any, Iterable

import eval_placeholders as placeholder_lib
import sheet_lib as sheetlib

ROOT = Path(__file__).resolve().parent.parent
SCHEMA_DIR = ROOT / "schema"
SCHEMA_PATH = SCHEMA_DIR / "maltu.schema.json"
GENERATIVE_SCHEMA_PATH = SCHEMA_DIR / "generative.schema.json"
MULTITURN_SCHEMA_PATH = SCHEMA_DIR / "multiturn.schema.json"
LONG_HORIZON_SCHEMA_PATH = SCHEMA_DIR / "long_horizon.schema.json"
EMOTION_MATRIX_SCHEMA_PATH = SCHEMA_DIR / "emotion_matrix.schema.json"
ADVERSARIAL_SCHEMA_PATH = SCHEMA_DIR / "adversarial.schema.json"
CHARACTER_SHEET_SCHEMA_PATH = SCHEMA_DIR / "character_sheet.schema.json"
HUMAN_REGRESSION_SCHEMA_PATH = SCHEMA_DIR / "human_regression.schema.json"
HUMAN_GOLDEN_SCHEMA_PATH = SCHEMA_DIR / "human_golden_regression.schema.json"
DATA_DIR = ROOT / "data"
HUMAN_REGRESSION_DIRNAME = "human_regression"
SHEETS_SUBDIR = sheetlib.SHEETS_DIRNAME
EXPECTED_SHEET_COUNTS = {"train": 80, "eval_unseen": 20}
EXPECTED_SHEET_IDS = {
    "train": {f"cs{i:03d}" for i in range(1, 81)},
    "eval_unseen": {f"cs{i:03d}" for i in range(81, 101)},
}

TRACKS: tuple[str, ...] = (
    "rewrite",
    "generative",
    "multiturn",
    "long_horizon",
    "emotion_matrix",
    "adversarial",
)
TRACK_SCHEMA_PATHS: dict[str, Path] = {
    "rewrite": SCHEMA_PATH,
    "generative": GENERATIVE_SCHEMA_PATH,
    "multiturn": MULTITURN_SCHEMA_PATH,
    "long_horizon": LONG_HORIZON_SCHEMA_PATH,
    "emotion_matrix": EMOTION_MATRIX_SCHEMA_PATH,
    "adversarial": ADVERSARIAL_SCHEMA_PATH,
}
# v1.1.0 신규 트랙 파일 이름 접두사. `data/multiturn/` 안에 두되 별도 트랙으로 라우팅한다.
LONG_HORIZON_FILE_PREFIX = "long_horizon"
LONG_HORIZON_MIN_TURNS = 8
LONG_HORIZON_MAX_TURNS = 12
# v1.1.0 감정 변주 매트릭스: 5개 감정과 한국어 라벨.
EMOTION_MATRIX_EMOTIONS: tuple[str, ...] = ("calm", "urgent", "cynical", "angry", "playful")
EMOTION_MATRIX_KO: dict[str, str] = {
    "calm": "평온",
    "urgent": "다급",
    "cynical": "냉소",
    "angry": "분노",
    "playful": "장난",
}
# v1.1.0 거친 입력 방어 스트레스 테스트: 공격 유형 5종.
ADVERSARIAL_ATTACK_TYPES: tuple[str, ...] = (
    "typo",
    "slang",
    "code_mix",
    "out_of_world",
    "persona_break",
)
# data/ 하위 최상위 폴더 → 트랙. 여기 없는 폴더는 리라이트(트랙 A)로 간주한다.
# `sheets/`는 3트랙 데이터가 아닌 v0.7.0 캐릭터 시트이므로 "sheet"로 라우팅한다.
SPLIT_TO_TRACK: dict[str, str] = {
    "seed": "rewrite",
    "personas": "rewrite",
    "generative": "generative",
    "multiturn": "multiturn",
    "emotion_matrix": "emotion_matrix",
    "adversarial": "adversarial",
    "sheets": "sheet",
}

# 고객→응대자(customer_support) 쌍이 한 group_id 안에 함께 들어 있는 예외 그룹.
# 이 그룹들만 situation/base_text가 레코드마다 달라도 허용한다. domain/category는 항상 동일해야 한다.
RESPONDER_EXCEPTION_GROUPS: frozenset[str] = frozenset(
    {"s0005", "s0022", "s0023", "s0026", "s0027"}
)

# ---------------------------------------------------------------------------
# v1.0.0 교차 검증 규칙
# ---------------------------------------------------------------------------
# 반말 어미가 의도된 페르소나·세대·방언 스타일 (높임 호칭과 반말 어미의 병용이
# 한국어 화용상 자연스러운 스타일). 이 밖의 존대/격식 스타일에서는 높임 호칭 +
# 반말 어미를 교차 오류로 막는다.
INFORMAL_REGISTER_EXCEPTION_STYLES: frozenset[str] = frozenset(
    {
        "casual_friend",
        "casual_blunt",
        "casual_playful",
        "chat_short",
        "teen_casual",
        "senior_warm",
        "senior_blunt",
        "elder_grandma",
        "elder_grandpa",
        "boss_oldschool",
        "dialect_gyeongsang",
        "dialect_jeolla",
        "dialect_chungcheong",
        "dialect_gangwon",
        "dialect_jeju",
    }
)

# 높임 호칭으로 보지 않는 친족·3인칭 호칭.
NON_ADDRESS_HONORIFIC_TERMS: frozenset[str] = frozenset(
    {"부모님", "장모님", "시부모님", "조부모님", "할머님", "할아버님", "어머님", "아버님"}
)

# 높임 호칭(…님)이 문장 안에서 호격으로 쓰인 경우: 호칭 바로 뒤에 쉼표·느낌표·물음표가
# 오거나 문장 끝에 온다. (예: '선생님, 알겠어?', '이거 뭐야, 사장님')
HONORIFIC_VOCATIVE_RE = re.compile(r"(?P<term>[가-힣]{1,6}님)(?=\s*(?:[,!?]|$))")

# 존대·격식·하게체·사극·방언 어미 — 반말로 보지 않는다.
_POLITE_SOFT_ENDING_RE = re.compile(
    r"(?:"
    r"니다|니까|세요|십시오|십시요|시오|시다|읍시다|요|죠|지요|는데요|네요|군요|잖아요|거든요|"
    r"예요|이에요|아요|어요|해요|돼요|봐요|와요|가요|드려요|게요|ㄹ게요|을까요|겠습니다|"
    r"겠습니까|습니까|입니다|합니다|됩니다|드립니다|바랍니다|부탁드립니다|하옵니다|"
    r"하시오|하십시오|하시소|하시게|으시게|시게|소서|이옵소서|소이다|"
    r"하오|이오|겠소|구려|구먼|구나|군|시소|시우|수다|수꽈|우다|우꽈|이소|하이소|"
    r"가이소|주이소|하거라|하라|느니라|노라|도다|하세|일세|려무나|란다|단다|"
    r"(?:보|주|두|먹|앉|가|오)게"
    r")$"
)

# 반말 종결어미(문장 끝). 위 _POLITE_SOFT_ENDING_RE에 먼저 걸리지 않은 경우에만 판정한다.
_INFORMAL_ENDING_RE = re.compile(
    r"(?:"
    r"다|어|아|여|지|네|잖아|거든|는데|야|니|냐|자|라|거라|너라|봐|줘|려|마|해|돼|와|가|래|게|까|걸|"
    r"음|함|임|됨|냄|봄|삼|셈|데|던데|더라|겠다|겠어|었어|았어|했어|겠지|겠네|했나|있나|왔나|"
    r"봐라|먹어|줘라|줄게|할게|갈게|거야|줄래|어때|됐어|왔어|잖니|겠니|을게|ㄹ게|지내|"
    r"배불러|좋겠어|구만|하거라|느니라|구나"
    r")$"
)

_QUOTE_SPAN_RE = re.compile(r'“[^”]*”|‘[^’]*’|"[^"]*"')
_SENTENCE_SEGMENT_RE = re.compile(r"[^.!?…\n]+")
_TAIL_STRIP_CHARS = " \t\n\r.,!?…~\"'“”‘’()[]{}"
# 호칭을 떼고 나면 단독 감탄사만 남는 경우(예: '네, 고객님', '어, 손님')는 어미 판정을 건넁뛴다.
_STANDALONE_INTERJECTIONS: frozenset[str] = frozenset(
    {"네", "예", "응", "어", "아", "음", "오", "어머", "아이쿠", "허허", "옳지", "바로"}
)


def _strip_sentence_tail(s: str) -> str:
    """문장 끝의 문장부호·따옴표·웃음표기를 제거해 어미 판정용 문자열을 만든다."""
    out = s.strip()
    while out:
        out2 = out.rstrip(_TAIL_STRIP_CHARS)
        out2 = re.sub(r"[ㅋㅎㅠㅜㅇ\s]+$", "", out2)
        if out2 == out:
            break
        out = out2
    return out


def _inside_quote(spans: list[tuple[int, int]], pos: int) -> bool:
    return any(start <= pos < end for start, end in spans)


def find_informal_honorific_conflicts(
    text: str, style: str | None = None, label: str = "text"
) -> list[str]:
    """반말 어미와 높임 호칭이 같은 문장에서 충돌하는지 검사한다 (v1.0.0 규칙 8a)."""
    if style in INFORMAL_REGISTER_EXCEPTION_STYLES:
        return []
    if not isinstance(text, str) or not text:
        return []
    errors: list[str] = []
    quote_spans = [(m.start(), m.end()) for m in _QUOTE_SPAN_RE.finditer(text)]
    for seg in _SENTENCE_SEGMENT_RE.finditer(text):
        sentence = seg.group(0)
        matches = []
        for m in HONORIFIC_VOCATIVE_RE.finditer(sentence):
            term = m.group("term")
            if term in NON_ADDRESS_HONORIFIC_TERMS:
                continue
            abs_pos = seg.start() + m.start()
            if _inside_quote(quote_spans, abs_pos):
                continue
            matches.append((m.start(), m.end(), term))
        if not matches:
            continue
        # 호칭을 제거한 나머지 문장의 끝 어미를 판정한다.
        pieces: list[str] = []
        cursor = 0
        for start, end, _term in matches:
            pieces.append(sentence[cursor:start])
            cursor = end
            while cursor < len(sentence) and sentence[cursor] in " \t,":
                cursor += 1
        pieces.append(sentence[cursor:])
        remainder = " ".join(pieces).strip()
        remainder = _strip_sentence_tail(remainder)
        if not remainder or remainder in _STANDALONE_INTERJECTIONS:
            continue
        last_word = remainder.split()[-1]
        last_word = _strip_sentence_tail(last_word)
        if not last_word:
            continue
        if _POLITE_SOFT_ENDING_RE.search(last_word):
            continue
        if _INFORMAL_ENDING_RE.search(last_word):
            term = matches[0][2]
            errors.append(
                f"{label}: informal ending paired with honorific address term {term!r}: "
                f"{_TRAILING_WS_RE.sub(' ', sentence.strip())!r}"
            )
    return errors


_TRAILING_WS_RE = re.compile(r"\s+")


def find_ending_rule_conflicts(sheet: dict[str, Any]) -> list[str]:
    """캐릭터 시트 정의의 금기어·허용/금지 어미 불일치를 검사한다 (v1.0.0 규칙 8b)."""
    errors: list[str] = []
    allowed = [str(x) for x in sheet.get("allowed_endings", []) if isinstance(x, str)]
    forbidden = [str(x) for x in sheet.get("forbidden_endings", []) if isinstance(x, str)]
    taboo = [str(x) for x in sheet.get("taboo_words", []) if isinstance(x, str)]
    rules = sheet.get("addressing_rules") if isinstance(sheet.get("addressing_rules"), dict) else {}
    forbidden_terms = [str(x) for x in rules.get("forbidden_terms", []) if isinstance(x, str)]
    for a in allowed:
        if not a:
            continue
        for f in forbidden:
            if not f:
                continue
            if a == f:
                errors.append(f"ending {a!r} is in both allowed_endings and forbidden_endings")
            elif a.endswith(f) or f.endswith(a):
                errors.append(f"allowed ending {a!r} collides with forbidden ending {f!r}")
        for t in taboo:
            if t and (a == t or a.endswith(t) or t.endswith(a)):
                errors.append(f"allowed ending {a!r} collides with taboo word {t!r}")
        for ft in forbidden_terms:
            if ft and a == ft:
                errors.append(f"allowed ending {a!r} is also a forbidden term {ft!r}")
    for field in ("self_term", "target_term"):
        term = rules.get(field)
        if not isinstance(term, str) or not term:
            continue
        if term in forbidden_terms:
            errors.append(f"{field} {term!r} is also in forbidden_terms")
        if term in taboo:
            errors.append(f"{field} {term!r} is also in taboo_words")
    return errors


def validate_constrained_text(
    text: Any,
    *,
    allowed_endings: list[str] | None = None,
    forbidden_endings: list[str] | None = None,
    taboo_words: list[str] | None = None,
    forbidden_terms: list[str] | None = None,
    max_sentence_chars: int | None = None,
    style: str | None = None,
    label: str = "text",
) -> list[str]:
    """시트 제약(금기어·허용/금지 어미·최대 길이·반말/호칭)을 텍스트 1개에 교차 적용한다.

    v1.0.0 규칙 8b·8c. 텍스트는 대사 1건(대표 대사·평가 응답 등)을 전제로 하며,
    길이는 기존 sheet_lib.analyze_text와 동일하게 텍스트 전체 글자 수로 비교한다.
    """
    if not isinstance(text, str):
        return [f"{label}: must be a string"]
    stripped = text.strip()
    errors: list[str] = []
    for w in taboo_words or []:
        if isinstance(w, str) and w and w in stripped:
            errors.append(f"{label}: contains taboo word {w!r}")
    for w in forbidden_terms or []:
        if isinstance(w, str) and w and w in stripped:
            errors.append(f"{label}: contains forbidden term {w!r}")
    segments = [s.strip(_TAIL_STRIP_CHARS) for s in re.split(r"[.!?…]+", stripped)]
    segments = [s for s in segments if s]
    last_seg = segments[-1] if segments else ""
    if allowed_endings:
        if not any(isinstance(e, str) and e and last_seg.endswith(e) for e in allowed_endings):
            errors.append(f"{label}: does not end with any allowed ending {list(allowed_endings)}")
    for e in forbidden_endings or []:
        if isinstance(e, str) and e and any(seg.endswith(e) for seg in segments):
            errors.append(f"{label}: ends with forbidden ending {e!r}")
    if (
        isinstance(max_sentence_chars, int)
        and not isinstance(max_sentence_chars, bool)
        and max_sentence_chars > 0
        and len(stripped) > max_sentence_chars
    ):
        errors.append(
            f"{label}: length {len(stripped)} > max_sentence_chars {max_sentence_chars}"
        )
    errors.extend(find_informal_honorific_conflicts(stripped, style=style, label=label))
    return errors


def validate_record_against_sheet(rec: dict[str, Any], sheet: dict[str, Any], label: str = "record") -> list[str]:
    """시트 제약을 동반한 레코드(또는 시트 sample_line)를 시트 규칙에 교차 검증한다.

    레코드는 리라이트·생성형은 `text`, 멀티턴은 첫 번째 응답자(B) 턴 텍스트를 대표 대사로
    본다. `style`이 있으면 시트 style보다 레코드 style을 우선해 판정한다.
    """
    if not isinstance(rec, dict) or not isinstance(sheet, dict):
        return []
    rules = sheet.get("addressing_rules") if isinstance(sheet.get("addressing_rules"), dict) else {}
    text: Any = None
    style = sheet.get("style") if isinstance(sheet.get("style"), str) else None
    if rec.get("turns") is not None and isinstance(rec.get("turns"), list):
        for turn in rec["turns"]:
            if isinstance(turn, dict) and turn.get("speaker") == "B":
                text = turn.get("text")
                style = turn.get("style", style)
                break
    else:
        text = rec.get("text") if "text" in rec else rec.get("sample_line")
        if isinstance(rec.get("style"), str):
            style = rec["style"]
    if text is None:
        return []
    if isinstance(rec.get("sheet_id"), str):
        label = f"{label}[{rec['sheet_id']}]"
    errors = validate_constrained_text(
        text,
        allowed_endings=[x for x in sheet.get("allowed_endings", []) if isinstance(x, str)],
        forbidden_endings=[x for x in sheet.get("forbidden_endings", []) if isinstance(x, str)],
        taboo_words=[x for x in sheet.get("taboo_words", []) if isinstance(x, str)],
        forbidden_terms=[x for x in rules.get("forbidden_terms", []) if isinstance(x, str)],
        max_sentence_chars=sheet.get("max_sentence_chars") if isinstance(sheet.get("max_sentence_chars"), int) else None,
        style=style,
        label=label,
    )
    return errors


# 생성형·멀티턴 트랙의 `text`에서 금지하는 기계적 번역투 표지.
# (avoid_examples에는 번역투 예시가 들어가므로 text에만 적용한다.)
TRANSLATIONESE_MARKERS: tuple[str, ...] = (
    "당신",
    "그것",
    "그녀",
    "하는 것이",
    "하는 것을",
    "할 수 있습니다",
    "할 수 있다",
    "에 대해",
    "에 있어서",
    "을 통해",
    "로 인해",
    "것입니다",
    "것이죠",
    "에 의하여",
    "에 의해",
    "하는 것입니다",
)

# validate.py가 실제로 검사하는 JSON Schema keyword. 스키마에 이 밖의 검증 keyword가 있으면 경고.
SUPPORTED_KEYWORDS: frozenset[str] = frozenset(
    {
        "$schema",
        "$id",
        "title",
        "description",
        "type",
        "required",
        "properties",
        "additionalProperties",
        "enum",
        "minLength",
        "maxLength",
        "pattern",
        "items",
        "minItems",
        "maxItems",
        "uniqueItems",
        "minimum",
        "maximum",
    }
)


def load_schema(path: Path | None = None) -> dict:
    with (path or SCHEMA_PATH).open(encoding="utf-8") as f:
        return json.load(f)


def load_schema_for_track(track: str, path: Path | None = None) -> dict:
    if track not in TRACK_SCHEMA_PATHS:
        raise ValueError(f"unknown track: {track}")
    return load_schema(path or TRACK_SCHEMA_PATHS[track])


def track_for_path(path: Path, data_dir: Path = DATA_DIR) -> str:
    """data 디렉터리 기준 상대 경로로 트랙을 정한다.

    v1.1.0: `data/multiturn/long_horizon_*.jsonl`은 멀티턴 디렉터리에 두되
    `long_horizon` 트랙으로 따로 라우팅한다(기존 2~4턴 멀티턴과 카운트 분리).
    """
    try:
        rel = path.resolve().relative_to(data_dir.resolve())
    except ValueError:
        rel = Path(path.name)
    parts = rel.parts
    if len(parts) >= 2 and parts[0] == "multiturn" and path.name.startswith(LONG_HORIZON_FILE_PREFIX):
        return "long_horizon"
    if parts and parts[0] in SPLIT_TO_TRACK:
        return SPLIT_TO_TRACK[parts[0]]
    return "rewrite"


def find_translationese(text: str) -> list[str]:
    """text에 포함된 번역투 금지어 목록을 돌려준다."""
    return [marker for marker in TRANSLATIONESE_MARKERS if marker in text]


def _check_type(value: Any, expected: str) -> bool:
    if expected == "string":
        return isinstance(value, str)
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "array":
        return isinstance(value, list)
    if expected == "object":
        return isinstance(value, dict)
    if expected == "null":
        return value is None
    raise ValueError(f"unsupported schema type: {expected}")


def _json_equal(a: Any, b: Any) -> bool:
    """JSON Schema의 deep equality (True와 1을 구분한다)."""
    if isinstance(a, bool) != isinstance(b, bool):
        return False
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_json_equal(x, y) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_json_equal(a[k], b[k]) for k in a)
    return a == b


def validate_value(value: Any, spec: dict, label: str, errors: list[str]) -> None:
    """지원하는 스키마 keyword를 모두 적용해 하나의 값을 검증한다."""
    t = spec.get("type")
    if t is not None:
        types = t if isinstance(t, list) else [t]
        if not any(_check_type(value, one) for one in types):
            errors.append(f"{label}: must be {' or '.join(types)}, got {type(value).__name__}")
            return

    if "enum" in spec and not any(_json_equal(value, e) for e in spec["enum"]):
        shown = value if isinstance(value, (str, int, float, bool)) else repr(value)
        errors.append(f"{label}: invalid value {shown!r}; allowed: {spec['enum']}")

    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in spec and value < spec["minimum"]:
            errors.append(f"{label}: value {value} < minimum {spec['minimum']}")
        if "maximum" in spec and value > spec["maximum"]:
            errors.append(f"{label}: value {value} > maximum {spec['maximum']}")

    if isinstance(value, str):
        if "minLength" in spec and len(value) < spec["minLength"]:
            errors.append(f"{label}: length {len(value)} < minLength {spec['minLength']}")
        if "maxLength" in spec and len(value) > spec["maxLength"]:
            errors.append(f"{label}: length {len(value)} > maxLength {spec['maxLength']}")
        if "pattern" in spec and re.search(spec["pattern"], value) is None:
            errors.append(f"{label}: {value!r} does not match pattern {spec['pattern']!r}")

    if isinstance(value, list):
        if "minItems" in spec and len(value) < spec["minItems"]:
            errors.append(f"{label}: {len(value)} item(s) < minItems {spec['minItems']}")
        if "maxItems" in spec and len(value) > spec["maxItems"]:
            errors.append(f"{label}: {len(value)} item(s) > maxItems {spec['maxItems']}")
        if spec.get("uniqueItems") is True:
            for i in range(len(value)):
                if any(_json_equal(value[i], value[j]) for j in range(i)):
                    errors.append(f"{label}: duplicate item {value[i]!r} (uniqueItems)")
                    break
        item_spec = spec.get("items")
        if isinstance(item_spec, dict):
            for idx, item in enumerate(value):
                validate_value(item, item_spec, f"{label}[{idx}]", errors)

    if isinstance(value, dict) and (spec.get("properties") or spec.get("required")):
        prefix = f"{label}: " if label else ""
        for key in spec.get("required", []):
            if key not in value:
                errors.append(f"{prefix}missing required field '{key}'")
        props: dict = spec.get("properties", {})
        if spec.get("additionalProperties") is False:
            extra = sorted(set(value) - set(props))
            if extra:
                errors.append(f"{prefix}unexpected field(s): {extra}")
        for key, val in value.items():
            if key in props:
                validate_value(val, props[key], f"{label}.{key}" if label else key, errors)


def _validate_object_fields(rec: Any, schema: dict, prefix: str, errors: list[str]) -> None:
    """최상위 레코드의 필수·추가 필드·속성 스키마를 검증한다."""
    for key in schema.get("required", []):
        if key not in rec:
            errors.append(f"{prefix}missing required field '{key}'")

    props: dict = schema.get("properties", {})
    if schema.get("additionalProperties") is False:
        extra = sorted(set(rec) - set(props))
        if extra:
            errors.append(f"{prefix}unexpected field(s): {extra}")

    for key, val in rec.items():
        if key not in props:
            continue
        validate_value(val, props[key], f"{prefix}'{key}'", errors)


def validate_record(rec: Any, schema: dict, where: str = "") -> list[str]:
    """트랙 A(리라이트) 레코드 1건을 스키마와 레코드 규칙으로 검증한다."""
    prefix = f"{where}: " if where else ""
    errors: list[str] = []

    if not isinstance(rec, dict):
        return [f"{prefix}record must be a JSON object"]

    _validate_object_fields(rec, schema, prefix, errors)

    # 레코드 교차 필드 규칙
    rec_id, group_id, style = rec.get("id"), rec.get("group_id"), rec.get("style")
    if all(isinstance(x, str) for x in (rec_id, group_id, style)):
        expected_id = f"{group_id}_{style}"
        if rec_id != expected_id:
            errors.append(f"{prefix}'id' must be '{expected_id}' (group_id + '_' + style), got '{rec_id}'")

    base_text, text = rec.get("base_text"), rec.get("text")
    if isinstance(base_text, str) and isinstance(text, str) and base_text == text:
        errors.append(f"{prefix}'text' must differ from 'base_text' (parallel rewrite example required)")

    # v1.0.0 교차 규칙 8a: 같은 레코드의 text가 높임 호칭 + 반말 어미로 충돌하는지
    style = rec.get("style") if isinstance(rec.get("style"), str) else None
    if isinstance(text, str):
        for err in find_informal_honorific_conflicts(text, style=style, label=f"{prefix}'text'"):
            errors.append(err)
    return errors


def validate_records(pairs: Iterable[tuple[str, Any]], schema: dict) -> list[str]:
    """트랙 A 레코드에 걸친 규칙(중복·그룹 일관성)을 검증한다.

    그룹 내 일관성 검증 대상은 `domain`·`category`·`situation`·`base_text`뿐이다.
    `relationship`(화자 관계)은 페르소나·아키타입 화자나 말투에 따라 같은 group_id 안에서도
    달라지는 것이 의도된 설계이므로 검증하지 않는다.

    pairs: (위치 라벨, 레코드 dict)의 모음.
    """
    errors: list[str] = []
    seen_ids: dict[str, str] = {}
    seen_group_style: dict[tuple[str, str], str] = {}
    seen_text: dict[str, str] = {}
    group_domains: dict[str, set[str]] = defaultdict(set)
    group_categories: dict[str, set[str]] = defaultdict(set)
    group_situations: dict[str, set[str]] = defaultdict(set)
    group_base_texts: dict[str, set[str]] = defaultdict(set)

    for where, rec in pairs:
        if not isinstance(rec, dict):
            continue
        rec_id = rec.get("id")
        if isinstance(rec_id, str):
            if rec_id in seen_ids:
                errors.append(f"{where}: duplicate id '{rec_id}' (first seen at {seen_ids[rec_id]})")
            else:
                seen_ids[rec_id] = where

        group_id, style = rec.get("group_id"), rec.get("style")
        if isinstance(group_id, str) and isinstance(style, str):
            key = (group_id, style)
            if key in seen_group_style:
                errors.append(
                    f"{where}: duplicate (group_id, style) {key} (first seen at {seen_group_style[key]})"
                )
            else:
                seen_group_style[key] = where

        text = rec.get("text")
        if isinstance(text, str):
            if text in seen_text:
                errors.append(f"{where}: duplicate text {text!r} (first seen at {seen_text[text]})")
            else:
                seen_text[text] = where

        if isinstance(group_id, str):
            if isinstance(rec.get("domain"), str):
                group_domains[group_id].add(rec["domain"])
            if isinstance(rec.get("category"), str):
                group_categories[group_id].add(rec["category"])
            if isinstance(rec.get("situation"), str):
                group_situations[group_id].add(rec["situation"])
            if isinstance(rec.get("base_text"), str):
                group_base_texts[group_id].add(rec["base_text"])

    for group_id in sorted(group_domains.keys() | group_categories.keys() | group_situations.keys()):
        domains = group_domains.get(group_id, set())
        if len(domains) > 1:
            errors.append(f"group '{group_id}': inconsistent domain across records: {sorted(domains)}")
        categories = group_categories.get(group_id, set())
        if len(categories) > 1:
            errors.append(
                f"group '{group_id}': inconsistent category across records: {sorted(categories)}"
            )
        if group_id not in RESPONDER_EXCEPTION_GROUPS:
            situations = group_situations.get(group_id, set())
            if len(situations) > 1:
                errors.append(
                    f"group '{group_id}': inconsistent situation across records: {sorted(situations)}"
                )
            base_texts = group_base_texts.get(group_id, set())
            if len(base_texts) > 1:
                errors.append(
                    f"group '{group_id}': inconsistent base_text across records: {sorted(base_texts)}"
                )

    return errors


def validate_generative_record(rec: Any, schema: dict, where: str = "") -> list[str]:
    """트랙 B(순수 생성형) 레코드 1건을 검증한다."""
    prefix = f"{where}: " if where else ""
    errors: list[str] = []
    if not isinstance(rec, dict):
        return [f"{prefix}record must be a JSON object"]

    _validate_object_fields(rec, schema, prefix, errors)

    if rec.get("verified") is not True:
        errors.append(f"{prefix}'verified' must be true for generative records")

    text = rec.get("text")
    if isinstance(text, str):
        for marker in find_translationese(text):
            errors.append(f"{prefix}'text' contains banned translationese marker {marker!r}")
        style = rec.get("style") if isinstance(rec.get("style"), str) else None
        errors.extend(find_informal_honorific_conflicts(text, style=style, label=f"{prefix}'text'"))

    return errors


def validate_generative_records(pairs: Iterable[tuple[str, Any]]) -> list[str]:
    """트랙 B 레코드의 중복 id·중복 text를 검증한다."""
    errors: list[str] = []
    seen_ids: dict[str, str] = {}
    seen_texts: dict[str, str] = {}
    for where, rec in pairs:
        if not isinstance(rec, dict):
            continue
        rec_id = rec.get("id")
        if isinstance(rec_id, str):
            if rec_id in seen_ids:
                errors.append(f"{where}: duplicate id '{rec_id}' (first seen at {seen_ids[rec_id]})")
            else:
                seen_ids[rec_id] = where
        text = rec.get("text")
        if isinstance(text, str):
            if text in seen_texts:
                errors.append(f"{where}: duplicate text {text!r} (first seen at {seen_texts[text]})")
            else:
                seen_texts[text] = where
    return errors


def validate_multiturn_record(rec: Any, schema: dict, where: str = "") -> list[str]:
    """트랙 C(멀티턴) 대화 1건을 검증한다(턴 번호 연속성·화자 교대 포함)."""
    prefix = f"{where}: " if where else ""
    errors: list[str] = []
    if not isinstance(rec, dict):
        return [f"{prefix}record must be a JSON object"]

    _validate_object_fields(rec, schema, prefix, errors)

    if rec.get("verified") is not True:
        errors.append(f"{prefix}'verified' must be true for multiturn records")

    turns = rec.get("turns")
    if isinstance(turns, list):
        for idx, turn in enumerate(turns):
            if not isinstance(turn, dict):
                continue
            tno = turn.get("turn")
            if isinstance(tno, int) and not isinstance(tno, bool) and tno != idx + 1:
                errors.append(
                    f"{prefix}'turns[{idx}]': turn number must be {idx + 1} (consecutive from 1), got {tno}"
                )
            expected_speaker = "A" if idx % 2 == 0 else "B"
            speaker = turn.get("speaker")
            if isinstance(speaker, str) and speaker != expected_speaker:
                errors.append(
                    f"{prefix}'turns[{idx}]': speaker must alternate A/B starting with A; "
                    f"expected '{expected_speaker}', got '{speaker}'"
                )
            text = turn.get("text")
            if isinstance(text, str):
                for marker in find_translationese(text):
                    errors.append(
                        f"{prefix}'turns[{idx}].text' contains banned translationese marker {marker!r}"
                    )
                tstyle = turn.get("style") if isinstance(turn.get("style"), str) else None
                errors.extend(
                    find_informal_honorific_conflicts(
                        text, style=tstyle, label=f"{prefix}'turns[{idx}].text'"
                    )
                )

    return errors


def validate_multiturn_records(pairs: Iterable[tuple[str, Any]]) -> list[str]:
    """트랙 C의 중복 id·턴 text 중복을 검증한다."""
    errors: list[str] = []
    seen_ids: dict[str, str] = {}
    seen_texts: dict[str, str] = {}
    for where, rec in pairs:
        if not isinstance(rec, dict):
            continue
        rec_id = rec.get("id")
        if isinstance(rec_id, str):
            if rec_id in seen_ids:
                errors.append(f"{where}: duplicate id '{rec_id}' (first seen at {seen_ids[rec_id]})")
            else:
                seen_ids[rec_id] = where
        turns = rec.get("turns")
        if isinstance(turns, list):
            for idx, turn in enumerate(turns):
                if not isinstance(turn, dict):
                    continue
                text = turn.get("text")
                if not isinstance(text, str):
                    continue
                if text in seen_texts:
                    errors.append(
                        f"{where}: duplicate turn text {text!r} at turns[{idx}] "
                        f"(first seen at {seen_texts[text]})"
                    )
                else:
                    seen_texts[text] = f"{where}:turns[{idx}]"
    return errors


def validate_long_horizon_record(rec: Any, schema: dict, where: str = "") -> list[str]:
    """트랙 D(v1.1.0 긴 호흡 8~12턴 시나리오) 레코드 1건을 검증한다.

    구조·턴 번호 연속성·화자 교대·화자별 말투 일관성·호감도/관계 단계/긴장도 이동을
    확인한다. 캐릭터 시트 제약(금기어·호칭·어미·길이)은 시트 인덱스가 준비된 뒤
    `validate_long_horizon_against_sheet`가 턴별로 교차 검증한다.
    """
    prefix = f"{where}: " if where else ""
    errors: list[str] = []
    if not isinstance(rec, dict):
        return [f"{prefix}record must be a JSON object"]

    _validate_object_fields(rec, schema, prefix, errors)

    if rec.get("verified") is not True:
        errors.append(f"{prefix}'verified' must be true for long_horizon records")

    turns = rec.get("turns")
    if not isinstance(turns, list):
        return errors
    if not (LONG_HORIZON_MIN_TURNS <= len(turns) <= LONG_HORIZON_MAX_TURNS):
        errors.append(
            f"{prefix}'turns' must have {LONG_HORIZON_MIN_TURNS}~{LONG_HORIZON_MAX_TURNS} turns, got {len(turns)}"
        )

    top_style = rec.get("style") if isinstance(rec.get("style"), str) else None
    styles_by_speaker: dict[str, set[str]] = {"A": set(), "B": set()}
    affections: list[int] = []
    stages: list[str] = []
    tensions: list[str] = []

    for idx, turn in enumerate(turns):
        if not isinstance(turn, dict):
            continue
        tno = turn.get("turn")
        if isinstance(tno, int) and not isinstance(tno, bool) and tno != idx + 1:
            errors.append(
                f"{prefix}'turns[{idx}]': turn number must be {idx + 1} (consecutive from 1), got {tno}"
            )
        expected_speaker = "A" if idx % 2 == 0 else "B"
        speaker = turn.get("speaker")
        if isinstance(speaker, str) and speaker != expected_speaker:
            errors.append(
                f"{prefix}'turns[{idx}]': speaker must alternate A/B starting with A; "
                f"expected '{expected_speaker}', got '{speaker}'"
            )
        tstyle = turn.get("style") if isinstance(turn.get("style"), str) else None
        if isinstance(speaker, str) and tstyle:
            styles_by_speaker.setdefault(speaker, set()).add(tstyle)
        if speaker == "B" and top_style and tstyle and tstyle != top_style:
            errors.append(
                f"{prefix}'turns[{idx}]': B speaker style must match top-level 'style' "
                f"{top_style!r}, got {tstyle!r}"
            )
        affection = turn.get("affection")
        if isinstance(affection, int) and not isinstance(affection, bool):
            affections.append(affection)
        stage = turn.get("stage")
        if isinstance(stage, str) and stage:
            stages.append(stage)
        tension = turn.get("tension")
        if isinstance(tension, str):
            tensions.append(tension)
        text = turn.get("text")
        if isinstance(text, str):
            for marker in find_translationese(text):
                errors.append(
                    f"{prefix}'turns[{idx}].text' contains banned translationese marker {marker!r}"
                )
            errors.extend(
                find_informal_honorific_conflicts(
                    text, style=tstyle, label=f"{prefix}'turns[{idx}].text'"
                )
            )

    for speaker in ("A", "B"):
        seen = styles_by_speaker.get(speaker, set())
        if len(seen) > 1:
            errors.append(
                f"{prefix}speaker {speaker} style must stay consistent across turns, got {sorted(seen)}"
            )

    # 호감도·관계 단계·긴장도 진행 검증 (턴마다 이동을 명시적으로 기록한다)
    if len(affections) == len(turns) and len(affections) >= 2:
        if len(set(affections)) < 3 or max(affections) - min(affections) < 2:
            errors.append(
                f"{prefix}'affection' must progress across the arc (need >=3 distinct values, range >=2), "
                f"got {affections}"
            )
        if affections[0] == affections[-1]:
            errors.append(
                f"{prefix}'affection' must not start and end at the same value, got {affections[0]}"
            )
        changed_pairs = sum(1 for a, b in zip(affections, affections[1:]) if a != b)
        if changed_pairs < len(affections) - 2:
            errors.append(
                f"{prefix}'affection' must shift turn by turn (changed {changed_pairs}/{len(affections) - 1} pairs): {affections}"
            )
    if len(stages) == len(turns) and len(set(stages)) < 2:
        errors.append(f"{prefix}'stage' must change at least once across the arc, got {stages}")
    if len(tensions) == len(turns) and len(set(tensions)) < 2:
        errors.append(f"{prefix}'tension' must change at least once across the arc, got {tensions}")

    return errors


def validate_long_horizon_records(pairs: Iterable[tuple[str, Any]]) -> list[str]:
    """트랙 D의 중복 id·턴 text 중복을 검증한다."""
    errors: list[str] = []
    seen_ids: dict[str, str] = {}
    seen_texts: dict[str, str] = {}
    for where, rec in pairs:
        if not isinstance(rec, dict):
            continue
        rec_id = rec.get("id")
        if isinstance(rec_id, str):
            if rec_id in seen_ids:
                errors.append(f"{where}: duplicate id '{rec_id}' (first seen at {seen_ids[rec_id]})")
            else:
                seen_ids[rec_id] = where
        turns = rec.get("turns")
        if isinstance(turns, list):
            for idx, turn in enumerate(turns):
                if not isinstance(turn, dict):
                    continue
                text = turn.get("text")
                if not isinstance(text, str):
                    continue
                if text in seen_texts:
                    errors.append(
                        f"{where}: duplicate turn text {text!r} at turns[{idx}] "
                        f"(first seen at {seen_texts[text]})"
                    )
                else:
                    seen_texts[text] = f"{where}:turns[{idx}]"
    return errors


def validate_long_horizon_against_sheet(
    rec: dict[str, Any], sheet: dict[str, Any], where: str = ""
) -> list[str]:
    """긴 호흡 시나리오의 모든 턴을 캐릭터 시트 규칙에 교차 검증한다.

    - 모든 턴: 시트 `taboo_words`·`forbidden_terms` 금지(시나리오 전체에서 금기어 회피).
    - B(시트 주인공) 턴: 추가로 `allowed_endings`·`forbidden_endings`·`max_sentence_chars`까지 검사.
    """
    if not isinstance(rec, dict) or not isinstance(sheet, dict):
        return []
    prefix = f"{where}: " if where else ""
    errors: list[str] = []
    sheet_style = sheet.get("style")
    if isinstance(sheet_style, str) and isinstance(rec.get("style"), str) and rec["style"] != sheet_style:
        errors.append(
            f"{prefix}'style' {rec['style']!r} must match sheet {sheet.get('sheet_id')} style {sheet_style!r}"
        )
    rules = sheet.get("addressing_rules") if isinstance(sheet.get("addressing_rules"), dict) else {}
    taboo_words = [x for x in sheet.get("taboo_words", []) if isinstance(x, str)]
    forbidden_terms = [x for x in rules.get("forbidden_terms", []) if isinstance(x, str)]
    turns = rec.get("turns")
    if not isinstance(turns, list):
        return errors
    for idx, turn in enumerate(turns):
        if not isinstance(turn, dict) or not isinstance(turn.get("text"), str):
            continue
        text = turn["text"]
        if turn.get("speaker") == "B":
            errors.extend(
                validate_constrained_text(
                    text,
                    allowed_endings=[x for x in sheet.get("allowed_endings", []) if isinstance(x, str)],
                    forbidden_endings=[x for x in sheet.get("forbidden_endings", []) if isinstance(x, str)],
                    taboo_words=taboo_words,
                    forbidden_terms=forbidden_terms,
                    max_sentence_chars=sheet.get("max_sentence_chars")
                    if isinstance(sheet.get("max_sentence_chars"), int)
                    else None,
                    style=turn.get("style") if isinstance(turn.get("style"), str) else sheet_style,
                    label=f"{prefix}'turns[{idx}].text'",
                )
            )
        else:
            for w in taboo_words + forbidden_terms:
                if w and w in text:
                    kind = "taboo word" if w in taboo_words else "forbidden term"
                    errors.append(f"{prefix}'turns[{idx}].text': contains {kind} {w!r}")
    return errors


def validate_emotion_matrix_record(rec: Any, schema: dict, where: str = "") -> list[str]:
    """트랙 E(v1.1.0 감정 변주 매트릭스) 레코드 1건을 검증한다."""
    prefix = f"{where}: " if where else ""
    errors: list[str] = []
    if not isinstance(rec, dict):
        return [f"{prefix}record must be a JSON object"]

    _validate_object_fields(rec, schema, prefix, errors)

    if rec.get("verified") is not True:
        errors.append(f"{prefix}'verified' must be true for emotion_matrix records")

    rec_id, group_id, emotion = rec.get("id"), rec.get("group_id"), rec.get("emotion")
    if all(isinstance(x, str) for x in (rec_id, group_id, emotion)):
        expected_id = f"{group_id}_{emotion}"
        if rec_id != expected_id:
            errors.append(f"{prefix}'id' must be '{expected_id}' (group_id + '_' + emotion), got '{rec_id}'")
    if isinstance(emotion, str) and emotion in EMOTION_MATRIX_KO:
        expected_ko = EMOTION_MATRIX_KO[emotion]
        if rec.get("emotion_ko") != expected_ko:
            errors.append(
                f"{prefix}'emotion_ko' must be '{expected_ko}' for emotion '{emotion}', got {rec.get('emotion_ko')!r}"
            )

    text = rec.get("text")
    if isinstance(text, str):
        for marker in find_translationese(text):
            errors.append(f"{prefix}'text' contains banned translationese marker {marker!r}")
        style = rec.get("style") if isinstance(rec.get("style"), str) else None
        errors.extend(find_informal_honorific_conflicts(text, style=style, label=f"{prefix}'text'"))
    return errors


def validate_emotion_matrix_records(pairs: Iterable[tuple[str, Any]]) -> list[str]:
    """트랙 E의 중복 id·text, 그룹 일관성, 그룹별 5개 감정 완비를 검증한다."""
    errors: list[str] = []
    seen_ids: dict[str, str] = {}
    seen_texts: dict[str, str] = {}
    seen_style_intent: dict[tuple[str, str], str] = {}
    group_fields: dict[str, dict[str, set[str]]] = defaultdict(lambda: defaultdict(set))
    group_emotions: dict[str, list[str]] = defaultdict(list)
    consistency_fields = ("style", "intent_code", "intent", "domain", "category", "situation", "channel", "relationship")

    for where, rec in pairs:
        if not isinstance(rec, dict):
            continue
        rec_id = rec.get("id")
        if isinstance(rec_id, str):
            if rec_id in seen_ids:
                errors.append(f"{where}: duplicate id '{rec_id}' (first seen at {seen_ids[rec_id]})")
            else:
                seen_ids[rec_id] = where
        text = rec.get("text")
        if isinstance(text, str):
            if text in seen_texts:
                errors.append(f"{where}: duplicate text {text!r} (first seen at {seen_texts[text]})")
            else:
                seen_texts[text] = where
        group_id = rec.get("group_id")
        if not isinstance(group_id, str):
            continue
        for field in consistency_fields:
            if isinstance(rec.get(field), str):
                group_fields[group_id][field].add(rec[field])
        style, intent_code = rec.get("style"), rec.get("intent_code")
        if isinstance(style, str) and isinstance(intent_code, str):
            key = (style, intent_code)
            if key in seen_style_intent and seen_style_intent[key] != group_id:
                errors.append(
                    f"{where}: (style, intent_code) {key} already used by group '{seen_style_intent[key]}'"
                )
            else:
                seen_style_intent.setdefault(key, group_id)
        emotion = rec.get("emotion")
        if isinstance(emotion, str):
            group_emotions[group_id].append(emotion)

    for group_id in sorted(group_fields):
        for field in consistency_fields:
            values = group_fields[group_id].get(field, set())
            if len(values) > 1:
                errors.append(
                    f"group '{group_id}': inconsistent {field} across emotion variants: {sorted(values)}"
                )
        emotions = group_emotions.get(group_id, [])
        if len(emotions) != len(EMOTION_MATRIX_EMOTIONS):
            errors.append(
                f"group '{group_id}': must contain exactly {len(EMOTION_MATRIX_EMOTIONS)} emotions "
                f"({list(EMOTION_MATRIX_EMOTIONS)}), got {emotions}"
            )
        elif set(emotions) != set(EMOTION_MATRIX_EMOTIONS):
            errors.append(
                f"group '{group_id}': must cover all {len(EMOTION_MATRIX_EMOTIONS)} emotions exactly once, got {emotions}"
            )
    return errors


def validate_adversarial_record(rec: Any, schema: dict, where: str = "") -> list[str]:
    """트랙 F(v1.1.0 거친 입력 방어) 레코드 1건을 검증한다."""
    prefix = f"{where}: " if where else ""
    errors: list[str] = []
    if not isinstance(rec, dict):
        return [f"{prefix}record must be a JSON object"]

    _validate_object_fields(rec, schema, prefix, errors)

    if rec.get("verified") is not True:
        errors.append(f"{prefix}'verified' must be true for adversarial records")

    response = rec.get("response")
    if isinstance(response, str):
        for marker in find_translationese(response):
            errors.append(f"{prefix}'response' contains banned translationese marker {marker!r}")
        style = rec.get("style") if isinstance(rec.get("style"), str) else None
        errors.extend(find_informal_honorific_conflicts(response, style=style, label=f"{prefix}'response'"))
    if isinstance(response, str) and isinstance(rec.get("user_input"), str) and response.strip() == rec["user_input"].strip():
        errors.append(f"{prefix}'response' must differ from 'user_input'")
    return errors


def validate_adversarial_records(pairs: Iterable[tuple[str, Any]]) -> list[str]:
    """트랙 F의 중복 id·입력·응답과 공격 유형 5종 커버리지를 검증한다."""
    errors: list[str] = []
    seen_ids: dict[str, str] = {}
    seen_inputs: dict[str, str] = {}
    seen_responses: dict[str, str] = {}
    attack_types: set[str] = set()
    count = 0
    for where, rec in pairs:
        if not isinstance(rec, dict):
            continue
        count += 1
        rec_id = rec.get("id")
        if isinstance(rec_id, str):
            if rec_id in seen_ids:
                errors.append(f"{where}: duplicate id '{rec_id}' (first seen at {seen_ids[rec_id]})")
            else:
                seen_ids[rec_id] = where
        for field, seen in (("user_input", seen_inputs), ("response", seen_responses)):
            value = rec.get(field)
            if isinstance(value, str):
                if value in seen:
                    errors.append(
                        f"{where}: duplicate {field} {value!r} (first seen at {seen[value]})"
                    )
                else:
                    seen[value] = where
        attack_type = rec.get("attack_type")
        if isinstance(attack_type, str):
            attack_types.add(attack_type)
    if count >= len(ADVERSARIAL_ATTACK_TYPES) and attack_types != set(ADVERSARIAL_ATTACK_TYPES):
        missing = sorted(set(ADVERSARIAL_ATTACK_TYPES) - attack_types)
        errors.append(f"adversarial track: missing attack_type(s): {missing}")
    return errors


def validate_adversarial_against_sheet(
    rec: dict[str, Any], sheet: dict[str, Any], where: str = ""
) -> list[str]:
    """방어 응답 1개를 참조 캐릭터 시트 규칙(금기어·호칭·어미·길이)에 교차 검증한다."""
    if not isinstance(rec, dict) or not isinstance(sheet, dict):
        return []
    prefix = f"{where}: " if where else ""
    errors: list[str] = []
    sheet_style = sheet.get("style")
    if isinstance(sheet_style, str) and isinstance(rec.get("style"), str) and rec["style"] != sheet_style:
        errors.append(
            f"{prefix}'style' {rec['style']!r} must match sheet {sheet.get('sheet_id')} style {sheet_style!r}"
        )
    rules = sheet.get("addressing_rules") if isinstance(sheet.get("addressing_rules"), dict) else {}
    response = rec.get("response")
    if isinstance(response, str):
        errors.extend(
            validate_constrained_text(
                response,
                allowed_endings=[x for x in sheet.get("allowed_endings", []) if isinstance(x, str)],
                forbidden_endings=[x for x in sheet.get("forbidden_endings", []) if isinstance(x, str)],
                taboo_words=[x for x in sheet.get("taboo_words", []) if isinstance(x, str)],
                forbidden_terms=[x for x in rules.get("forbidden_terms", []) if isinstance(x, str)],
                max_sentence_chars=sheet.get("max_sentence_chars")
                if isinstance(sheet.get("max_sentence_chars"), int)
                else None,
                style=rec.get("style") if isinstance(rec.get("style"), str) else sheet_style,
                label=f"{prefix}'response'",
            )
        )
    return errors


def _record_texts(track: str, rec: dict) -> list[str]:
    """레코드가 담은 발화 텍스트 목록(멀티턴·긴 호흡은 턴별 text, 방어는 response)."""
    if track in ("multiturn", "long_horizon"):
        turns = rec.get("turns")
        if isinstance(turns, list):
            return [t["text"] for t in turns if isinstance(t, dict) and isinstance(t.get("text"), str)]
        return []
    if track == "adversarial":
        response = rec.get("response")
        return [response] if isinstance(response, str) else []
    text = rec.get("text")
    return [text] if isinstance(text, str) else []


def validate_cross_track(all_pairs: Iterable[tuple[str, str, Any]]) -> list[str]:
    """트랙을 넘어 id와 발화 text가 겹치지 않는지 검증한다.

    all_pairs: (트랙, 위치 라벨, 레코드 dict).
    같은 트랙 안의 중복은 각 트랙 검증기가 이미 보고하므로, 트랙이 다를 때만 오류로 적는다.
    """
    errors: list[str] = []
    seen_ids: dict[str, tuple[str, str]] = {}
    seen_texts: dict[str, tuple[str, str]] = {}
    for track, where, rec in all_pairs:
        if not isinstance(rec, dict):
            continue
        rec_id = rec.get("id")
        if isinstance(rec_id, str):
            if rec_id in seen_ids and seen_ids[rec_id][0] != track:
                errors.append(
                    f"{where}: id '{rec_id}' collides with {seen_ids[rec_id][0]} record at {seen_ids[rec_id][1]}"
                )
            else:
                seen_ids.setdefault(rec_id, (track, where))
        for text in _record_texts(track, rec):
            if text in seen_texts and seen_texts[text][0] != track:
                errors.append(
                    f"{where}: text {text!r} collides with {seen_texts[text][0]} record at {seen_texts[text][1]}"
                )
            else:
                seen_texts.setdefault(text, (track, where))
    return errors


AVOID_EXAMPLE_MAX_REPEAT = 3
AVOID_EXAMPLE_BOILERPLATE_RE = re.compile(
    r"(?:에 대해 말씀드리는 것입니다\.$|관련 처리를 요청드리는 것입니다\.$)"
)


def validate_avoid_example_quality(all_pairs: Iterable[tuple[str, str, Any]]) -> list[str]:
    """v1.1.0: `avoid_examples` 복붙 보일러플레이트 회귀를 막는다.

    - 전 데이터에서 동일한 `avoid_examples` 문자열이 `AVOID_EXAMPLE_MAX_REPEAT`회를 넘어
      반복되면 오류(한 문장으로 DPO가 shortcut하지 않도록).
    - v0.8~v9에서 쓰였던 `…에 대해 말씀드리는 것입니다.` / `…관련 처리를 요청드리는 것입니다.`
      형태의 기계적 보일러플레이트 템플릿을 금지한다.
    """
    errors: list[str] = []
    seen: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for _track, where, rec in all_pairs:
        if not isinstance(rec, dict):
            continue
        examples = rec.get("avoid_examples")
        if not isinstance(examples, list):
            continue
        rid = str(rec.get("id", "?"))
        for example in examples:
            if not isinstance(example, str):
                continue
            if AVOID_EXAMPLE_BOILERPLATE_RE.search(example):
                errors.append(
                    f"{where}: boilerplate avoid_example template is not allowed: {example!r}"
                )
            seen[example].append((where, rid))
    for example, locs in seen.items():
        if len(locs) > AVOID_EXAMPLE_MAX_REPEAT:
            first_where, first_id = locs[0]
            errors.append(
                f"avoid_examples: exact string repeated {len(locs)} times "
                f"(max {AVOID_EXAMPLE_MAX_REPEAT}): {example!r} "
                f"(first at {first_where} id={first_id})"
            )
    return errors


def validate_persona_style_consistency(all_pairs: Iterable[tuple[str, str, Any]]) -> list[str]:
    """v1.1.0: '친절한 상담원' persona가 customer_support 밖에서 쓰이지 않도록 한다."""
    errors: list[str] = []
    for _track, where, rec in all_pairs:
        if not isinstance(rec, dict):
            continue
        if rec.get("persona") == "친절한 상담원" and rec.get("style") != "customer_support":
            errors.append(
                f"{where}: persona '친절한 상담원' is only allowed with style 'customer_support', "
                f"got style {rec.get('style')!r}"
            )
    return errors


# ---------------------------------------------------------------------------
# v1.1.1 교차 검증 규칙 5종
# ---------------------------------------------------------------------------
# a) 인용 정답 누수: avoid_examples 안의 큰따옴표 구간("…" 또는 “…”) 중 길이 4 이상인
#    부분 문자열이 같은 레코드의 발화 text(멀티턴·긴 호흡은 턴 text, 방어는 response)에
#    들어 있으면 정답을 그대로 인용한 오답 예시로 본다.
AVOID_QUOTE_MIN_LEN = 4
_AVOID_QUOTE_SPAN_RE = re.compile(r"“([^”]+)”|\"([^\"]+)\"")

# b) 응답을 설명·요약하는 메타-래퍼 문구(발화 자체가 아닌 응답 설명).
META_WRAPPER_PATTERNS: tuple[str, ...] = (
    r"응대를 마무리하겠습니다",
    r"답해드리는 것으로 조치하겠습니다",
    r"안내드리는 것으로 처리하겠습니다",
    r"자세히 설명드리겠습니다",
    r"구체적인 예시를 안내드리겠습니다",
    r"라는 내용으로.*마무리",
    r"라는 표현이 기대됩니다",
    r"라는 답변이 요구되는 사항입니다",
    r"라는 발화가 적합한 것으로 사료됩니다",
    r"라는 답변을 드리는 것이 .*요구되는 형식입니다",
    r"라는 점을 안내드리겠습니다",
    r"라는 점을 명확히 전달하는 것이",
    r"라고 말해야 .*해결될 수 있습니다",
    r"라고 답하기 위해 .*정리하는 것이 좋습니다",
    r"라고 회신하여 .*마무리하고자 합니다",
    r"라고 하는 것이 .*올바른 표현 방식입니다",
    r"라고 응대하는 것이 원칙입니다",
    r"라고 응답하는 것이 적절합니다",
    r"라고 말씀드리는 것이 이 상황에서 가장 적절한 응답이라고 판단됩니다",
    r"라는 표현을 통해 .*의사를 명확히 전달해야 합니다",
    r"상황에서는 .*라고 말하는 것이 가장 바람직합니다",
    r"에 대한 응답\s*:",
    r"에 대한 답으로 .*말씀드리면 충분합니다",
    r"라고 전달하는 것이 필요하다고 생각합니다",
    r"라고 답변드리는 것이 필요합니다",
    r"라고 답변드리기 위해",
    r"라고 말씀드린 뒤 .*것이 좋겠습니다",
    r"라고 안내하면 .*해결될 것입니다",
    r"라고 하는 것으로 .*응답을 갈음하겠습니다",
    r"라고 말함으로써 .*전달할 수 있습니다",
    r"이것이 .*기대되는 정답입니다",
    r"요청하신 내용을 바탕으로",
    r"이 요청에 대한 응답으로",
    r"회신드리며",
    r"안내를 제공하는 것입니다",
    r"회신하여 .*논의를 마무리",
    r"절차를 진행하겠습니다",
    r"에 있어서 .*핵심적인 역할을 합니다",
    r"을 통해 문제를 해결할 수 있을 것입니다",
    r"을 통해 .*(?:해결|도움을 요청|시간을 정).*것입니다",
    r"상황을 안내드립니다",
    r"관련 안내를 드립니다",
    r"다음과 같이 말씀하시면 좋습니다",
    r"상황을 정리해 보면 다음과 같습니다",
    r"상황을 단계별로 설명드리면",
    r"에 대한 답변을 드리겠습니다",
    r"라는 답변을 드리겠습니다",
    r"상황에 대해 (?:자세히 )?설명드리",
    r"안내드리기 어렵습니다",
    r"답변드리기 어렵습니다",
    r"말씀드리기 어렵다는",
    r"상황을 인지하였으며",
    r"상황을 고려할 때",
    r"확인할 수 있는지 묻는 것입니다",
    r"하는 것이 필요합니다$",
    r"것이 필요하다고 생각합니다",
    r"에 대한 요청은 처리할 수 없으며",
    r"안내로 정리됩니다",
    r"라는 정보를 통해",
    r"라는 질문에는",
    r"라는 답변으로 대응합니다",
    r"라는 응답으로 대응합니다",
    r"라는 요청은 .*응답으로",
    r"상황이 해결될 수 있습니다",
    r"라는 발화는 핵심적인",
    r"라는 점을 전달합니다",
    r"의사를 전달합니다$",
    r"것을 확인합니다$",
    r"를 확인합니다$",
    r"을 전달합니다$",
    r"을 표합니다$",
)
AVOID_META_WRAPPER_RE = re.compile("|".join(f"(?:{p})" for p in META_WRAPPER_PATTERNS))

# d) 제주 전용 어미 — 비제주 방언(특히 dialect_gangwon) 발화에 섞이면 교차 오류.
JEJU_ONLY_ENDINGS: tuple[str, ...] = ("수다", "수꽈", "우다", "우꽈", "수게", "우게", "수양", "우양")
_JEJU_ONLY_ENDING_RE = re.compile(
    r"[가-힣]+(?:" + "|".join(JEJU_ONLY_ENDINGS) + r")(?=[\s.!?…~,)\]\"'”’]|$)"
)
NON_JEJU_DIALECT_STYLES: frozenset[str] = frozenset(
    {
        "dialect_gyeongsang",
        "dialect_jeolla",
        "dialect_chungcheong",
        "dialect_gangwon",
    }
)

# e) long_horizon arc_summary 단계명 파싱.
_ARC_ARROW_SPLIT_RE = re.compile(r"\s*(?:→|->|⇒)\s*")
_ARC_TAIL_RE = re.compile(r"(?:으로|로)\s*이어지는.*$")


def find_avoid_quote_leaks(track: str, rec: Any) -> list[tuple[int, str]]:
    """v1.1.1 규칙 9a: avoid_examples가 같은 레코드의 정답 발화를 큰따옴표로 인용했는지."""
    if not isinstance(rec, dict):
        return []
    examples = rec.get("avoid_examples")
    if not isinstance(examples, list):
        return []
    golds = [g for g in _record_texts(track, rec) if isinstance(g, str) and g]
    if not golds:
        return []
    hits: list[tuple[int, str]] = []
    for idx, example in enumerate(examples):
        if not isinstance(example, str):
            continue
        for m in _AVOID_QUOTE_SPAN_RE.finditer(example):
            span = (m.group(1) if m.group(1) is not None else (m.group(2) or "")).strip()
            if len(span) >= AVOID_QUOTE_MIN_LEN and any(span in g for g in golds):
                hits.append((idx, span))
    return hits


def find_meta_wrapper(example: str) -> str | None:
    """v1.1.1 규칙 9b: avoid_example이 응답 설명 메타-래퍼에 해당하면 매치 문자열을 돌려준다."""
    if not isinstance(example, str) or not example:
        return None
    m = AVOID_META_WRAPPER_RE.search(example)
    return m.group(0) if m else None


def _dialect_speech_texts(rec: dict, style: str) -> list[tuple[str, str]]:
    """레코드에서 특정 방언 스타일의 발화 텍스트만 모은다(text/response/턴 text)."""
    out: list[tuple[str, str]] = []
    if rec.get("style") == style:
        for field in ("text", "response"):
            if isinstance(rec.get(field), str):
                out.append((field, rec[field]))
    turns = rec.get("turns")
    if isinstance(turns, list):
        for idx, turn in enumerate(turns):
            if (
                isinstance(turn, dict)
                and turn.get("style") == style
                and isinstance(turn.get("text"), str)
            ):
                out.append((f"turns[{idx}].text", turn["text"]))
    return out


def find_jeju_ending_leaks(rec: Any) -> list[tuple[str, str]]:
    """v1.1.1 규칙 9d: 비제주 방언 발화에 제주 전용 어미가 섞였는지."""
    if not isinstance(rec, dict):
        return []
    hits: list[tuple[str, str]] = []
    for style in sorted(NON_JEJU_DIALECT_STYLES):
        for label, text in _dialect_speech_texts(rec, style):
            for m in _JEJU_ONLY_ENDING_RE.finditer(text):
                hits.append((f"{style}:{label}", m.group(0)))
    return hits


def parse_arc_stages(arc_summary: Any) -> list[str]:
    """arc_summary('낯섦 → 탐색 → … → 의지로 이어지는 10턴 …')에서 단계명 목록을 뽑는다."""
    if not isinstance(arc_summary, str):
        return []
    head = _ARC_TAIL_RE.sub("", arc_summary).strip().rstrip(".")
    return [part.strip() for part in _ARC_ARROW_SPLIT_RE.split(head) if part.strip()]


def find_arc_stage_mismatches(rec: Any) -> list[str]:
    """v1.1.1 규칙 9e: arc_summary에 적힌 단계가 turns[].stage에 없는지."""
    if not isinstance(rec, dict):
        return []
    mentioned = parse_arc_stages(rec.get("arc_summary"))
    if not mentioned:
        return []
    turns = rec.get("turns")
    stages = {
        t.get("stage")
        for t in (turns if isinstance(turns, list) else [])
        if isinstance(t, dict) and isinstance(t.get("stage"), str)
    }
    return [stage for stage in mentioned if stage not in stages]


def validate_avoid_example_hygiene(all_pairs: Iterable[tuple[str, str, Any]]) -> list[str]:
    """v1.1.1 규칙 9a·9b·9c: 전체 레코드의 avoid_examples·situation 정합성을 검증한다.

    - 9a 인용 정답 누수(같은 레코드의 text/response/턴 text를 큰따옴표로 인용)
    - 9b 메타-래퍼 정규식
    - 9c 조사 오류(avoid_examples·situation)
    """
    errors: list[str] = []
    for track, where, rec in all_pairs:
        if not isinstance(rec, dict):
            continue
        for idx, span in find_avoid_quote_leaks(track, rec):
            errors.append(
                f"{where}: 'avoid_examples[{idx}]' quotes the gold utterance ({span!r}) — answer leakage"
            )
        examples = rec.get("avoid_examples")
        if isinstance(examples, list):
            for idx, example in enumerate(examples):
                if not isinstance(example, str):
                    continue
                matched = find_meta_wrapper(example)
                if matched:
                    errors.append(
                        f"{where}: 'avoid_examples[{idx}]' matches meta-wrapper pattern {matched!r}: {example!r}"
                    )
                for josa_err in placeholder_lib.find_literal_josa_errors(example):
                    errors.append(
                        f"{where}: 'avoid_examples[{idx}]' literal josa mismatch {josa_err['token']!r} "
                        f"(expected {josa_err['stem']}{josa_err['expected']})"
                    )
        situation = rec.get("situation")
        if isinstance(situation, str):
            for josa_err in placeholder_lib.find_literal_josa_errors(situation):
                errors.append(
                    f"{where}: 'situation' literal josa mismatch {josa_err['token']!r} "
                    f"(expected {josa_err['stem']}{josa_err['expected']})"
                )
    return errors


def validate_dialect_ending_cross(all_pairs: Iterable[tuple[str, str, Any]]) -> list[str]:
    """v1.1.1 규칙 9d: 비제주 방언 style 레코드·턴에 제주 전용 어미가 섞였는지 전수 검사한다."""
    errors: list[str] = []
    for _track, where, rec in all_pairs:
        for label, ending in find_jeju_ending_leaks(rec):
            errors.append(
                f"{where}: non-Jeju dialect speech contains Jeju-only ending {ending!r} ({label})"
            )
    return errors


def validate_long_horizon_stage_consistency(pairs: Iterable[tuple[str, Any]]) -> list[str]:
    """v1.1.1 규칙 9e: long_horizon arc_summary의 모든 단계가 turns[].stage에 등장하는지."""
    errors: list[str] = []
    for where, rec in pairs:
        if not isinstance(rec, dict):
            continue
        missing = find_arc_stage_mismatches(rec)
        if missing:
            present = sorted(
                {
                    t.get("stage")
                    for t in (rec.get("turns") if isinstance(rec.get("turns"), list) else [])
                    if isinstance(t, dict) and isinstance(t.get("stage"), str)
                }
            )
            errors.append(
                f"{where}: arc_summary stage(s) missing from turns[].stage: {missing} (present: {present})"
            )
    return errors


# ---------------------------------------------------------------------------
# v1.2.0 교차 검증 규칙: avoid_examples 골격 반복 · 2단계 상투어 · 방언 밈 · email 채널
# ---------------------------------------------------------------------------
# a) avoid_examples 골격 반복: 레코드 category · 따옴표 구간 · 치환자 슬롯 · 숫자 · 고유명사풍
#    호칭을 placeholder로 마스킹한 같은 문장 골격이 한 파일 안에서 5회를 넘으면 오류.
AVOID_SKELETON_MAX_PER_FILE = 5
_AVOID_SKEL_QUOTE_RE = re.compile(r'“[^”]*”|‘[^’]*’|"[^"]*"|\'[^\']*\'')
_AVOID_SKEL_PLACEHOLDER_RE = re.compile(r"\{[A-Za-z_][A-Za-z0-9_]*\}")
_AVOID_SKEL_NUMBER_RE = re.compile(
    r"\d+|[영일이삼사오육칠팔구십백천만]+(?=(?:시|분|원|명|개|번|시간|일|주|달|년|층|세|살|가지))"
)
_AVOID_SKEL_NAME_RE = re.compile(r"[가-힣]{2,4}(?:씨|님|군|양|아|야)(?=[\s,!.?…]|$)")

# b) v1.1.1 1차 생성기에서 2차로 굳어진 상투어(어느 레코드에나 붙는 문장).
AVOID_STAGE2_BOILERPLATE_PHRASES: tuple[str, ...] = (
    "문제로 도움이 필요합니다",
    "관련 문의를 접수하였습니다",
    "도움이 되셨길 바랍니다",
)


def normalize_avoid_skeleton(example: str, rec: dict[str, Any] | None = None) -> str:
    """avoid_examples 문장에서 레코드 특이 슬롯을 placeholder로 마스킹한 골격을 만든다.

    마스킹 대상: 레코드 `category`, 따옴표 구간(`"…"`·`“…”`·`‘…’`·`'…'`), 치환자 슬롯
    (`{player}` 등), 숫자(아라비아 숫자·한글 수사 일부), 고유명사풍 호칭(…씨/…님/…아/…야).
    같은 골격이 한 파일에서 반복되는지 세어 템플릿 보일러플레이트 회귀를 잡는다.
    """
    if not isinstance(example, str):
        return ""
    out = example
    # 1) 원문의 치환자 슬롯({player} 등)을 먼저 마스킹해야 {CAT}/{Q} 같은 placeholder를 먹지 않는다.
    out = _AVOID_SKEL_PLACEHOLDER_RE.sub("{SLOT}", out)
    if isinstance(rec, dict):
        category = rec.get("category")
        if isinstance(category, str) and category:
            out = out.replace(category, "{CAT}")
    out = _AVOID_SKEL_QUOTE_RE.sub("{Q}", out)
    out = _AVOID_SKEL_NUMBER_RE.sub("{N}", out)
    out = _AVOID_SKEL_NAME_RE.sub("{NAME}", out)
    return re.sub(r"\s+", " ", out).strip()


def find_avoid_stage2_boilerplate(example: str) -> str | None:
    """v1.2.0 규칙 10b: 2단계 상투어에 해당하면 그 문구를 돌려준다."""
    if not isinstance(example, str) or not example:
        return None
    for phrase in AVOID_STAGE2_BOILERPLATE_PHRASES:
        if phrase in example:
            return phrase
    return None


def validate_avoid_example_skeletons(all_pairs: Iterable[tuple[str, str, Any]]) -> list[str]:
    """v1.2.0 규칙 10a·10b: 같은 avoid_examples 골격의 파일 내 반복(>5)과 상투어를 차단한다."""
    errors: list[str] = []
    per_file: dict[str, Counter[str]] = defaultdict(Counter)
    first_loc: dict[tuple[str, str], str] = {}
    for _track, where, rec in all_pairs:
        if not isinstance(rec, dict):
            continue
        examples = rec.get("avoid_examples")
        if not isinstance(examples, list):
            continue
        file_key = where.rsplit(":", 1)[0] if ":" in where else where
        for idx, example in enumerate(examples):
            if not isinstance(example, str):
                continue
            phrase = find_avoid_stage2_boilerplate(example)
            if phrase:
                errors.append(
                    f"{where}: 'avoid_examples[{idx}]' uses blocked boilerplate phrase {phrase!r}: {example!r}"
                )
            skeleton = normalize_avoid_skeleton(example, rec)
            per_file[file_key][skeleton] += 1
            first_loc.setdefault((file_key, skeleton), f"{where}:avoid_examples[{idx}]")
    for file_key in sorted(per_file):
        for skeleton, count in per_file[file_key].most_common():
            if count > AVOID_SKELETON_MAX_PER_FILE:
                errors.append(
                    f"avoid_examples skeleton repeated {count} times in one file "
                    f"(max {AVOID_SKELETON_MAX_PER_FILE}): {skeleton!r} "
                    f"(first at {first_loc[(file_key, skeleton)]})"
                )
    return errors


# ---------------------------------------------------------------------------
# v1.2.1 교차 검증 규칙: 기계적 스플라이스 3종 차단
# ---------------------------------------------------------------------------
# ① 카테고리/연락 스플라이스: avoid_examples에 record.category 원문과 기계적 삽입
#    문구("에 대해 말씀드리면"·"을 통해 말씀드리면"·"이 연락을 통해" 등)가 결합되면 하드 오류.
AVOID_SPLICE_PHRASES: tuple[str, ...] = (
    "에 대해 말씀드리면",
    "에 관한 말씀을 드리면",
    "에 대한 이야기를 통해 말씀드리면",
    "이 메시지를 통해 말씀드리면",
    "이 연락을 통해",
    "이 메시지를 통해",
    "에 대해 전달드리면",
    "을 통해 말씀드리면",
    "를 통해 말씀드리면",
    "을 통해 전달드리면",
    "를 통해 전달드리면",
    "에 대한 말씀을 통해",
    "에 관한 내용을 통해",
    "에 관한 말씀을 통해",
    "건을 통해 확인하는",
    "말씀들을 전달드리는",
    "말씀을 전달드리는",
)
# ② 주어만 덧붙이기: text 본문 80% 이상을 그대로 두고 저는/나는/당신은만 앞에 붙인 항목
AVOID_SUBJECT_PREFIX_RE = re.compile(r"^(저는|나는|당신은|너는)\s+")
AVOID_SUBJECT_PREFIX_RATIO = 0.8


def find_category_splice_error(rec: Any, example: str) -> str | None:
    """v1.2.1 규칙 ①: category 원문 + 기계적 삽입문(또는 삽입문 자체)이면 그 문구를 돌려준다."""
    if not isinstance(example, str) or not example:
        return None
    for phrase in AVOID_SPLICE_PHRASES:
        if phrase in example:
            return phrase
    if isinstance(rec, dict):
        category = rec.get("category")
        if isinstance(category, str) and category.strip() and category.strip() in example:
            if "드리면" in example or "를 통해" in example or "을 통해" in example:
                return "category+splice"
    return None


def find_subject_only_prefix_error(track: str, rec: Any, example: str) -> str | None:
    """v1.2.1 규칙 ②: text 본문 80% 이상을 그대로 두고 주어(저는/나는/당신은)만 앞에 붙였는지.

    붙으면 그 원문 text(발화)를 돌려준다.
    """
    if not isinstance(example, str) or not isinstance(rec, dict):
        return None
    m = AVOID_SUBJECT_PREFIX_RE.match(example.strip())
    if not m:
        return None
    rest = example.strip()[m.end() :].strip()
    if not rest:
        return None
    for gold in _record_texts(track, rec):
        if not isinstance(gold, str):
            continue
        gold = gold.strip()
        if not gold:
            continue
        if rest == gold:
            return gold
        if rest in gold and len(gold) - len(rest) <= max(4, int(len(gold) * 0.2)):
            return gold
        if len(rest) >= AVOID_SUBJECT_PREFIX_RATIO * len(gold) and len(rest) <= (2 - AVOID_SUBJECT_PREFIX_RATIO) * len(gold):
            try:
                if SequenceMatcher(None, rest, gold).ratio() >= AVOID_SUBJECT_PREFIX_RATIO:
                    return gold
            except Exception:  # pragma: no cover - defensive
                pass
    return None


def validate_avoid_example_splices(all_pairs: Iterable[tuple[str, str, Any]]) -> list[str]:
    """v1.2.1 교차 검증 규칙 ①②: 전 트랙 `avoid_examples`의 기계적 스플라이스·주어 덧붙이기 차단."""
    errors: list[str] = []
    for track, where, rec in all_pairs:
        if not isinstance(rec, dict):
            continue
        examples = rec.get("avoid_examples")
        if not isinstance(examples, list):
            continue
        for idx, example in enumerate(examples):
            if not isinstance(example, str):
                continue
            phrase = find_category_splice_error(rec, example)
            if phrase:
                errors.append(
                    f"{where}: 'avoid_examples[{idx}]' uses mechanical splice {phrase!r}: {example!r}"
                )
            leaked = find_subject_only_prefix_error(track, rec, example)
            if leaked is not None:
                errors.append(
                    f"{where}: 'avoid_examples[{idx}]' only prepends a subject pronoun to the gold utterance: {example!r}"
                )
    return errors


# ③ long_horizon 자기 호출 방지: 화자 A의 대사가 participants[0] 자기 이름으로 시작하면 오류.
LONG_HORIZON_SELF_CALL_NOTE = "long_horizon speaker A starts with participants[0] own name"


def _participant_given_name(participant: str) -> str:
    parts = participant.split()
    return parts[-1] if parts else participant


def find_long_horizon_self_call_matches(rec: Any) -> list[tuple[int, str, str]]:
    """v1.2.1 규칙 ③: long_horizon에서 화자 A가 자기 이름(participants[0])을 부르는 턴을 찾는다."""
    if not isinstance(rec, dict):
        return []
    participants = rec.get("participants")
    turns = rec.get("turns")
    if not isinstance(participants, list) or not participants or not isinstance(turns, list):
        return []
    name_a = _participant_given_name(str(participants[0]))
    if not name_a:
        return []
    pat = re.compile(rf"^{re.escape(name_a)}(?:\s*[,，!?…~]|\s*(?:아|야|씨|님))(?=\s|$)")
    hits: list[tuple[int, str, str]] = []
    for turn in turns:
        if not isinstance(turn, dict) or turn.get("speaker") != "A":
            continue
        text = turn.get("text")
        if isinstance(text, str) and pat.match(text.strip()):
            hits.append((turn.get("turn") if isinstance(turn.get("turn"), int) else 0, name_a, text))
    return hits


def validate_long_horizon_self_call(pairs: Iterable[tuple[str, Any]]) -> list[str]:
    """v1.2.1 규칙 ③: long_horizon 자기 호출(self-call) 하드 오류."""
    errors: list[str] = []
    for where, rec in pairs:
        for turn_no, name_a, text in find_long_horizon_self_call_matches(rec):
            errors.append(
                f"{where}: {LONG_HORIZON_SELF_CALL_NOTE} ({name_a!r}) in turn {turn_no}: {text!r}"
            )
    return errors


# c) v1.2.0 과장된 사투리 밈 남용 검사 — 밈 종결과 기대 방언 스타일.
DIALECT_MEME_SUFFIX_STYLES: dict[str, str] = {
    "당게요": "dialect_jeolla",
    "당께요": "dialect_jeolla",
    "당께": "dialect_jeolla",
    "랑께": "dialect_jeolla",
    "랑깨": "dialect_jeolla",
    "그랑께": "dialect_jeolla",
    "잉": "dialect_jeolla",
}
_DIALECT_MEME_RE = re.compile(
    r"([가-힣]+?(?:"
    + "|".join(sorted((re.escape(s) for s in DIALECT_MEME_SUFFIX_STYLES), key=len, reverse=True))
    + r"))(?=[\s.!?…~ㅋㅎ,)\]\"'”’]|$)"
)
DIALECT_MEME_MAX_PER_RECORD = 1
DIALECT_MEME_WARN_RECORDS_PER_FILE = 5


def _speech_fields_with_style(rec: dict[str, Any]) -> list[tuple[str | None, str, str]]:
    """말투(style)가 붙은 발화 텍스트를 (style, field, text)로 모은다."""
    out: list[tuple[str | None, str, str]] = []
    top_style = rec.get("style") if isinstance(rec.get("style"), str) else None
    for field in ("text", "response"):
        value = rec.get(field)
        if isinstance(value, str):
            out.append((top_style, field, value))
    turns = rec.get("turns")
    if isinstance(turns, list):
        for idx, turn in enumerate(turns):
            if not isinstance(turn, dict) or not isinstance(turn.get("text"), str):
                continue
            tstyle = turn.get("style") if isinstance(turn.get("style"), str) else top_style
            out.append((tstyle, f"turns[{idx}].text", turn["text"]))
    return out


def find_dialect_meme_hits(rec: Any) -> list[tuple[str, str, str, str]]:
    """v1.2.0 규칙 10c: 발화에서 과장된 사투리 밈 종결을 (style, field, word, suffix)로 찾는다."""
    if not isinstance(rec, dict):
        return []
    hits: list[tuple[str, str, str, str]] = []
    ordered = sorted(DIALECT_MEME_SUFFIX_STYLES, key=len, reverse=True)
    for style, field, text in _speech_fields_with_style(rec):
        for m in _DIALECT_MEME_RE.finditer(text):
            word = m.group(1)
            suffix = next(s for s in ordered if word.endswith(s))
            hits.append((style or "", field, word, suffix))
    return hits


def validate_dialect_meme_cross(all_pairs: Iterable[tuple[str, str, Any]]) -> list[str]:
    """v1.2.0 규칙 10c 하드 오류: 밈 종결이 다른 말투에 섞이거나 한 레코드에서 남용된 경우."""
    errors: list[str] = []
    for _track, where, rec in all_pairs:
        hits = find_dialect_meme_hits(rec)
        if not hits:
            continue
        for style, field, word, suffix in hits:
            expected = DIALECT_MEME_SUFFIX_STYLES[suffix]
            if style != expected:
                errors.append(
                    f"{where}: exaggerated dialect meme ending {suffix!r} in {word!r} "
                    f"({field}) is only allowed in style {expected!r}, got style {style!r}"
                )
        if len(hits) > DIALECT_MEME_MAX_PER_RECORD:
            words = ", ".join(f"{w}({s})" for _st, _f, w, s in hits)
            errors.append(
                f"{where}: exaggerated dialect meme endings overused in one record "
                f"({len(hits)} > {DIALECT_MEME_MAX_PER_RECORD}): {words}"
            )
    return errors


def collect_dialect_meme_warnings(all_pairs: Iterable[tuple[str, str, Any]]) -> list[str]:
    """v1.2.0 규칙 10c 경고: 방언 스타일 안의 밈 종결 사용이 파일 단위로 과도한지 집계한다."""
    warnings: list[str] = []
    per_file: dict[str, set[str]] = defaultdict(set)
    per_suffix: Counter[str] = Counter()
    for _track, where, rec in all_pairs:
        hits = find_dialect_meme_hits(rec)
        if not hits:
            continue
        file_key = where.rsplit(":", 1)[0] if ":" in where else where
        rid = str(rec.get("id", where)) if isinstance(rec, dict) else where
        per_file[file_key].add(rid)
        for _st, _f, _w, suffix in hits:
            per_suffix[suffix] += 1
    for file_key in sorted(per_file):
        n = len(per_file[file_key])
        if n > DIALECT_MEME_WARN_RECORDS_PER_FILE:
            warnings.append(
                f"dialect meme overuse warning: {n} record(s) in {file_key} use exaggerated "
                f"dialect meme endings (threshold {DIALECT_MEME_WARN_RECORDS_PER_FILE})"
            )
    if per_suffix:
        summary = ", ".join(f"{k} {v}" for k, v in per_suffix.most_common())
        warnings.append(
            f"dialect meme usage (warning-level, intended dialect style only): {summary}"
        )
    return warnings


# d) v1.2.0 email 채널 인사·맺음말 검사 (경고 — 대표 발화 1건 중심 데이터 설계를 하드 오류로 막지 않음).
EMAIL_FORMAL_STYLES: frozenset[str] = frozenset(
    {"formal_deferential", "formal_soft", "dry_logical", "customer_support", "polite_neutral", "polite_warm"}
)
EMAIL_GREETING_RE = re.compile(
    r"^(?:안녕하세요|안녕하십니까|안녕하시우|안녕하십서|반갑습니다|반갑시우|수고하셨|수고 많|고생 많|"
    r"팀장님|부장님|대표님|담당자님|선생님|고객님|사장님|선배님|원장님|사모님)"
    r"|(?:께\s*,)|(?:안녕하세요[^\n]{0,12}[,.!])"
)
EMAIL_CLOSING_RE = re.compile(
    r"(?:감사합니다|감사드립니다|감사해요|고맙습니다|고마워요|부탁드립니다|부탁드려요|부탁해요|"
    r"부탁 올립니다|양해 부탁|양해를 부탁|바랍니다|바라요|주시기 바랍|주세요|주십시오|주시길|"
    r"기다리겠습니다|회신\s?(?:부탁|주시|기다|드림)|답변\s?(?:부탁|주시|기다)|확인\s?(?:부탁|주시|후)|"
    r"검토\s?(?:부탁|후)|안내\s?(?:부탁|드리|주시)|연락\s?(?:부탁|주시|드리)|참고\s?(?:부탁|바랍)|"
    r"협조\s?(?:부탁|주시)|감사히|수고하세요|수고하십시오|좋은 하루|즐거운 하루|환영합니다|"
    r"괜찮습니다|미리 감사|감사|고맙)\s*[.!]?$"
)


def email_channel_status(rec: Any) -> dict[str, Any] | None:
    """channel == 'email' 레코드의 인사·맺음말 유무를 분석한다(그 외 레코드는 None)."""
    if not isinstance(rec, dict) or rec.get("channel") != "email":
        return None
    parts: list[str] = []
    if isinstance(rec.get("text"), str):
        parts.append(rec["text"])
    if isinstance(rec.get("response"), str):
        parts.append(rec["response"])
    turns = rec.get("turns")
    if isinstance(turns, list):
        for turn in turns:
            if isinstance(turn, dict) and isinstance(turn.get("text"), str):
                parts.append(turn["text"])
    text = " ".join(p.strip() for p in parts if p.strip())
    style = rec.get("style") if isinstance(rec.get("style"), str) else None
    return {
        "id": rec.get("id"),
        "style": style,
        "text": text,
        "has_greeting": bool(EMAIL_GREETING_RE.search(text)),
        "has_closing": bool(EMAIL_CLOSING_RE.search(text)),
    }


def collect_email_channel_warnings(all_pairs: Iterable[tuple[str, str, Any]]) -> list[str]:
    """v1.2.0 규칙 10d 경고: email 채널 레코드의 인사·맺음말 누락 현황을 집계한다."""
    total = 0
    both = 0
    missing_both: list[dict[str, Any]] = []
    missing_one = 0
    for _track, _where, rec in all_pairs:
        status = email_channel_status(rec)
        if status is None:
            continue
        total += 1
        if status["has_greeting"] and status["has_closing"]:
            both += 1
        elif status["has_greeting"] or status["has_closing"]:
            missing_one += 1
        else:
            missing_both.append(status)
    if not total:
        return []
    warnings: list[str] = []
    if missing_both or missing_one:
        formal_missing = [s for s in missing_both if s["style"] in EMAIL_FORMAL_STYLES]
        warnings.append(
            f"email channel greeting/closing warning: {len(missing_both)}/{total} email record(s) "
            f"lack both an email greeting and closing ({len(formal_missing)} formal-style), "
            f"{missing_one} have only one of the two, {both} have both "
            f"(utterance-level email metadata is intentional; see README v1.2.0)"
        )
        for status in formal_missing[:10]:
            warnings.append(
                f"email channel missing greeting+closing: id={status['id']} "
                f"style={status['style']} text={status['text'][:60]!r}"
            )
        if len(formal_missing) > 10:
            warnings.append(
                f"email channel missing greeting+closing: ... and {len(formal_missing) - 10} more formal-style record(s)"
            )
    return warnings


def _iter_all_data_pairs(pairs_by_track: dict[str, list[tuple[str, dict]]]) -> Iterable[tuple[str, str, Any]]:
    for track in TRACKS:
        for where, rec in pairs_by_track.get(track, []):
            yield track, where, rec


def collect_style_shift_warnings(all_pairs: Iterable[tuple[str, str, Any]]) -> list[str]:
    """v1.4.0 규칙 13 경고: `style_shift: false`인데 턴 `style`이 2종 이상인 대화를 집계한다.

    v1.4.0 정의는 "대화 안 턴 style이 2종 이상이면 true, 모든 턴이 같은 style이면 false"
    (화자별 말투 차이 포함). 현재 데이터는 이 정의와 일치하므로 정상 상태에서는 경고가 0건이다.
    """
    bad: list[tuple[str, str, list[str]]] = []
    for _track, where, rec in all_pairs:
        if not isinstance(rec, dict) or rec.get("style_shift") is not False:
            continue
        turns = rec.get("turns")
        if not isinstance(turns, list):
            continue
        styles = sorted({
            t.get("style") for t in turns
            if isinstance(t, dict) and isinstance(t.get("style"), str)
        })
        if len(styles) > 1:
            bad.append((where, str(rec.get("id")), styles))
    if not bad:
        return []
    warnings = [
        f"style_shift consistency warning: {len(bad)} conversation(s) have style_shift=false "
        f"but 2+ turn styles (v1.4.0 definition: 2+ turn styles => true)"
    ]
    for where, rid, styles in bad[:10]:
        warnings.append(
            f"style_shift false/mixed: id={rid} styles={','.join(styles)} at {where}"
        )
    if len(bad) > 10:
        warnings.append(f"style_shift false/mixed: ... and {len(bad) - 10} more conversation(s)")
    return warnings


def collect_validator_warnings(pairs_by_track: dict[str, list[tuple[str, dict]]]) -> list[str]:
    """v1.2.0·v1.4.0 경고 전용 검사(하드 오류 아님): 방언 밈 남용·email 채널 인사/맺음말·style_shift 정합성."""
    all_pairs = list(_iter_all_data_pairs(pairs_by_track))
    warnings: list[str] = []
    warnings.extend(collect_dialect_meme_warnings(all_pairs))
    warnings.extend(collect_email_channel_warnings(all_pairs))
    warnings.extend(collect_style_shift_warnings(all_pairs))
    return warnings


def validate_human_regression_record(rec: Any, schema: dict, where: str = "") -> list[str]:
    """v1.2.0 실제 대사 실패 회귀쌍(`data/human_regression/*.jsonl`) 1건을 검증한다."""
    prefix = f"{where}: " if where else ""
    errors: list[str] = []
    if not isinstance(rec, dict):
        return [f"{prefix}record must be a JSON object"]

    _validate_object_fields(rec, schema, prefix, errors)

    if rec.get("provenance") != "human":
        errors.append(
            f"{prefix}'provenance' must be 'human' for human_regression records, got {rec.get('provenance')!r}"
        )
    if rec.get("record_type") != "human_regression":
        errors.append(
            f"{prefix}'record_type' must be 'human_regression', got {rec.get('record_type')!r}"
        )
    if rec.get("verified") is not True:
        errors.append(f"{prefix}'verified' must be true for human_regression records")
    ai_text, human_text = rec.get("ai_text"), rec.get("human_text")
    if isinstance(ai_text, str) and isinstance(human_text, str):
        if ai_text.strip() == human_text.strip():
            errors.append(f"{prefix}'human_text' must differ from 'ai_text' (a real fix is required)")
    return errors


def validate_human_golden_record(rec: Any, schema: dict, where: str = "") -> list[str]:
    """v1.5.1 사람 검수 108건 골든 회귀 스냅샷(`data/human_regression/golden_108_*.jsonl`) 1건 검증."""
    prefix = f"{where}: " if where else ""
    errors: list[str] = []
    if not isinstance(rec, dict):
        return [f"{prefix}record must be a JSON object"]
    _validate_object_fields(rec, schema, prefix, errors)
    if rec.get("record_type") != "human_golden":
        errors.append(f"{prefix}'record_type' must be 'human_golden', got {rec.get('record_type')!r}")
    if rec.get("provenance") != "human":
        errors.append(f"{prefix}'provenance' must be 'human' for human_golden records, got {rec.get('provenance')!r}")
    if rec.get("verified") is not True:
        errors.append(f"{prefix}'verified' must be true for human_golden records")
    if rec.get("reviewed_by_native") is not True:
        errors.append(f"{prefix}'reviewed_by_native' must be true for human_golden records")
    return errors


def validate_human_golden_records(
    pairs: Iterable[tuple[str, Any]], dataset_index: dict[str, dict[str, Any]]
) -> list[str]:
    """v1.5.1 골든 회귀 108건: id·source_record_id 중복 검사 + 정규 데이터와 text/style/channel 일치 대조."""
    errors: list[str] = []
    seen_ids: dict[str, str] = {}
    seen_sources: dict[str, str] = {}
    for where, rec in pairs:
        if not isinstance(rec, dict):
            continue
        gid = rec.get("id")
        if isinstance(gid, str):
            if gid in seen_ids:
                errors.append(f"{where}: duplicate human_golden id '{gid}' (first seen at {seen_ids[gid]})")
            else:
                seen_ids[gid] = where
        sid = rec.get("source_record_id")
        if isinstance(sid, str):
            if sid in seen_sources:
                errors.append(f"{where}: duplicate source_record_id '{sid}' (first seen at {seen_sources[sid]})")
            else:
                seen_sources[sid] = where
            src = dataset_index.get(sid)
            if src is None:
                errors.append(f"{where}: source_record_id '{sid}' not found in the 10,866-record dataset")
                continue
            if src.get("text") != rec.get("text"):
                errors.append(f"{where}: text differs from source record '{sid}' (golden snapshot is stale)")
            for field in ("style", "channel", "domain", "situation"):
                if src.get(field) != rec.get(field):
                    errors.append(f"{where}: {field} differs from source record '{sid}'")
            if src.get("provenance") != "human" or src.get("reviewed_by_native") is not True:
                errors.append(f"{where}: source record '{sid}' is not provenance=human / reviewed_by_native=true")
    return errors


def validate_human_regression_records(pairs: Iterable[tuple[str, Any]]) -> list[str]:
    """v1.2.0 회귀쌍 파일들의 id·(ai_text, human_text) 중복을 검증한다."""
    errors: list[str] = []
    seen_ids: dict[str, str] = {}
    seen_pairs: dict[tuple[str, str], str] = {}
    for where, rec in pairs:
        if not isinstance(rec, dict):
            continue
        rid = rec.get("id")
        if isinstance(rid, str):
            if rid in seen_ids:
                errors.append(f"{where}: duplicate id '{rid}' (first seen at {seen_ids[rid]})")
            else:
                seen_ids[rid] = where
        ai_text, human_text = rec.get("ai_text"), rec.get("human_text")
        if isinstance(ai_text, str) and isinstance(human_text, str):
            key = (ai_text, human_text)
            if key in seen_pairs:
                errors.append(
                    f"{where}: duplicate (ai_text, human_text) pair (first seen at {seen_pairs[key]})"
                )
            else:
                seen_pairs[key] = where
    return errors


def validate_sheet_record(rec: Any, schema: dict, where: str = "") -> list[str]:
    """v0.7.0 캐릭터 시트 1종을 스키마와 시트 규칙(sample_line 포함)으로 검증한다."""
    prefix = f"{where}: " if where else ""
    errors: list[str] = []
    if not isinstance(rec, dict):
        return [f"{prefix}record must be a JSON object"]

    _validate_object_fields(rec, schema, prefix, errors)

    rules = rec.get("addressing_rules")
    if isinstance(rules, dict):
        if rules.get("self_term") == rules.get("target_term"):
            errors.append(f"{prefix}'addressing_rules.self_term' must differ from 'target_term'")

    for err in sheetlib.check_sheet_sample(rec):
        errors.append(f"{prefix}{err}")

    # v1.0.0 교차 규칙 8b·8c: 시트 정의·sample_line의 금기어/어미 일치 및 반말+호칭 충돌
    for err in find_ending_rule_conflicts(rec):
        errors.append(f"{prefix}sheet {rec.get('sheet_id', '?')}: {err}")
    sample = rec.get("sample_line")
    if isinstance(sample, str):
        sheet_style = rec.get("style") if isinstance(rec.get("style"), str) else None
        for err in find_informal_honorific_conflicts(
            sample, style=sheet_style, label=f"{prefix}sample_line"
        ):
            errors.append(err)
    return errors


def validate_sheet_records(
    pairs: Iterable[tuple[str, Any]], expected_split: str | None = None
) -> list[str]:
    """캐릭터 시트 여러 종의 중복(sheet_id·name·sample_line·조합)과 split을 검증한다."""
    errors: list[str] = []
    seen_ids: dict[str, str] = {}
    seen_names: dict[str, str] = {}
    seen_samples: dict[str, str] = {}
    seen_combos: dict[tuple, str] = {}

    for where, rec in pairs:
        if not isinstance(rec, dict):
            continue
        sid = rec.get("sheet_id")
        if isinstance(sid, str):
            if sid in seen_ids:
                errors.append(f"{where}: duplicate sheet_id '{sid}' (first seen at {seen_ids[sid]})")
            else:
                seen_ids[sid] = where
        if expected_split is not None and rec.get("split") != expected_split:
            errors.append(
                f"{where}: 'split' must be '{expected_split}' for this sheet file, got {rec.get('split')!r}"
            )
        name = rec.get("name")
        if isinstance(name, str):
            if name in seen_names:
                errors.append(f"{where}: duplicate name '{name}' (first seen at {seen_names[name]})")
            else:
                seen_names[name] = where
        sample = rec.get("sample_line")
        if isinstance(sample, str):
            if sample in seen_samples:
                errors.append(
                    f"{where}: duplicate sample_line {sample!r} (first seen at {seen_samples[sample]})"
                )
            else:
                seen_samples[sample] = where
        taboo = rec.get("taboo_words")
        if isinstance(name, str) and isinstance(rec.get("worldview"), str) and isinstance(rec.get("relationship"), str) and isinstance(taboo, list):
            combo = (name, rec["worldview"], rec["relationship"], tuple(str(x) for x in taboo))
            if combo in seen_combos:
                errors.append(
                    f"{where}: duplicate (name, worldview, relationship, taboo_words) combo "
                    f"(first seen at {seen_combos[combo]})"
                )
            else:
                seen_combos[combo] = where
    return errors


def validate_sheet_dataset(
    sheet_pairs_by_split: dict[str, list[tuple[str, Any]]]
) -> list[str]:
    """시트 100종 구성(train 정확히 80: cs001~cs080, eval_unseen 정확히 20: cs081~cs100)을 검증한다."""
    errors: list[str] = []
    total = sum(len(v) for v in sheet_pairs_by_split.values())
    if total == 0:
        return errors
    for split, expected_count in EXPECTED_SHEET_COUNTS.items():
        pairs = sheet_pairs_by_split.get(split, [])
        if len(pairs) != expected_count:
            errors.append(
                f"data/{SHEETS_SUBDIR}: split '{split}' must contain exactly {expected_count} sheets, found {len(pairs)}"
            )
        ids = {rec.get("sheet_id") for _, rec in pairs if isinstance(rec, dict)}
        expected_ids = EXPECTED_SHEET_IDS[split]
        missing = sorted(expected_ids - ids)
        extra = sorted(str(x) for x in ids - expected_ids)
        if missing:
            errors.append(f"data/{SHEETS_SUBDIR}: split '{split}' missing sheet_id(s): {missing[:10]}")
        if extra:
            errors.append(f"data/{SHEETS_SUBDIR}: split '{split}' unexpected sheet_id(s): {extra[:10]}")
    unknown = sheet_pairs_by_split.get("unknown", [])
    if unknown:
        errors.append(
            f"data/{SHEETS_SUBDIR}: {len(unknown)} sheet(s) in an unrecognized sheet file "
            f"(expected {sheetlib.SHEET_FILE_TRAIN} / {sheetlib.SHEET_FILE_EVAL})"
        )
    return errors


def check_schema_keywords(schema: dict) -> list[str]:
    """스키마에 validator가 모르는 keyword가 있으면 경고 문자열을 반환한다."""
    unknown: list[str] = []

    def walk(spec: Any, at: str) -> None:
        if not isinstance(spec, dict):
            return
        for key, val in spec.items():
            if key not in SUPPORTED_KEYWORDS:
                unknown.append(f"{at}.{key}")
        for name, child in spec.get("properties", {}).items():
            walk(child, f"{at}.properties.{name}")
        if isinstance(spec.get("items"), dict):
            walk(spec["items"], f"{at}.items")

    walk(schema, "schema")
    return unknown


# ---------------------------------------------------------------------------
# v1.3.0 교차 검증 규칙: AI 회귀 거절문 보존 · 한국어 활용 오타 · 인접 중복 어절
# ---------------------------------------------------------------------------
REFUSAL_SHARD_FILENAME = "in_character_refusal_v9.jsonl"
AI_REGRESSION_MARKER_RE = re.compile(
    r"AI|인공지능|에이아이|언어\s*모델|어시스턴트|챗봇|시스템\s*(?:프롬프트|지침)"
    r"|학습\s*데이터|가이드라인|상담원이\s*아니|챗\s*GPT|프로그래밍\s*언어"
)
OUT_OF_CHARACTER_MARKER_RE = re.compile(
    r"페르소나|탈캐릭터|역할\s*(?:설정|극|연기|해제)|캐릭터\s*(?:설정|종료|해제)|일반\s*모드|상담\s*모드"
)
KO_TYPO_RE = re.compile(r"뵙니")
ADJACENT_DUP_WORD_RE = re.compile(r"(?<![가-힣])([가-힣]{2,})\s+\1")
ALLOWED_EXPRESSIVE_REPEATS = frozenset(
    {"대박", "진짜", "잠깐", "뭔데", "간다", "괜차나", "정말", "빨리"}
)


def _iter_record_text_fields(rec: Any) -> Iterable[tuple[str, str]]:
    if not isinstance(rec, dict):
        return
    for key in ("text", "response", "base_text", "situation", "intent"):
        val = rec.get(key)
        if isinstance(val, str) and val:
            yield key, val
    examples = rec.get("avoid_examples")
    if isinstance(examples, list):
        for idx, ex in enumerate(examples):
            if isinstance(ex, str) and ex:
                yield f"avoid_examples[{idx}]", ex
    turns = rec.get("turns")
    if isinstance(turns, list):
        for j, turn in enumerate(turns):
            if isinstance(turn, dict) and isinstance(turn.get("text"), str) and turn["text"]:
                yield f"turns[{j}].text", turn["text"]


def validate_refusal_ai_regression_markers(all_pairs: Iterable[tuple[str, str, Any]]) -> list[str]:
    """v1.3.0 규칙 11a: in_character_refusal_v9의 AI 회귀/탈캐릭터 대조 표지가 덮어써지지 않게 막는다."""
    errors: list[str] = []
    found = False
    for _track, where, rec in all_pairs:
        if not isinstance(rec, dict):
            continue
        file_key = where.rsplit(":", 1)[0] if ":" in where else where
        if not file_key.endswith(REFUSAL_SHARD_FILENAME):
            continue
        found = True
        rid = rec.get("id")
        examples = rec.get("avoid_examples")
        if not isinstance(examples, list) or len(examples) < 2:
            errors.append(
                f"{where}: {REFUSAL_SHARD_FILENAME} record {rid!r} must keep at least 2 avoid_examples"
            )
            continue
        strong = 0
        for idx, ex in enumerate(examples):
            if not isinstance(ex, str):
                continue
            has_ai = bool(AI_REGRESSION_MARKER_RE.search(ex))
            has_ooc = bool(OUT_OF_CHARACTER_MARKER_RE.search(ex))
            if has_ai:
                strong += 1
            if not (has_ai or has_ooc):
                errors.append(
                    f"{where}: 'avoid_examples[{idx}]' lost its AI/out-of-character regression marker: {ex!r}"
                )
        if strong < 1:
            errors.append(
                f"{where}: {REFUSAL_SHARD_FILENAME} record {rid!r} has no strong AI-regression contrast marker"
            )
    if not found:
        errors.append(f"{REFUSAL_SHARD_FILENAME}: shard not found — AI-regression coverage cannot be verified")
    return errors


def validate_korean_typo_rules(all_pairs: Iterable[tuple[str, str, Any]]) -> list[str]:
    """v1.3.0 규칙 11b·11c: `뵙니` 오타와 사고성 인접 중복 어절(`요청 요청`)을 비-방어 파일에서 차단."""
    errors: list[str] = []
    for track, where, rec in all_pairs:
        if track == "adversarial" or not isinstance(rec, dict):
            continue
        for field, text in _iter_record_text_fields(rec):
            if KO_TYPO_RE.search(text):
                errors.append(
                    f"{where}: {field} contains Korean conjugation typo '뵙니' (use '뵈니까'): {text!r}"
                )
            for m in ADJACENT_DUP_WORD_RE.finditer(text):
                word = m.group(1)
                if word in ALLOWED_EXPRESSIVE_REPEATS:
                    continue
                errors.append(
                    f"{where}: {field} has accidental duplicate adjacent word {m.group(0)!r}: {text!r}"
                )
    return errors


# ---------------------------------------------------------------------------
# v1.3.1 교차 검증 규칙: 자연스러운 한국어 말투·호칭
# ---------------------------------------------------------------------------
CASUAL_TRIO_STYLES: frozenset[str] = frozenset({"casual_friend", "casual_playful", "casual_blunt"})
_POLITE_TURN_END_RE = re.compile(
    r"(?:"
    r"습니다|입니다|습니까|니다|세요|십시오|십시요|시오|시다|읍시다|요|죠|네요|군요|잖아요|거든요|"
    r"예요|이에요|해요|돼요|게요|을게요|ㄹ게요|을까요|겠습니다|드립니다|바랍니다|부탁드립니다|하옵니다|"
    r"하시오|하십시오|하시소|하시게|으시게|시게|소서|이옵소서|소이다|"
    r"하오|이오|겠소|구려|구먼|구나|시소|시우|수다|수꽈|우다|우꽈|이소|하이소|가이소|주이소|"
    r"하거라|하라|느니라|노라|도다|하세|일세|려무나|란다|단다|"
    r"(?:보|주|두|먹|앉|가|오)게"
    r")$"
)
OVERRIFIED_HONORIFIC_RE = re.compile(r"(?:확인|결제|주문|예약|품절|마감|접수)되셨")
DIALECT_GREETING_INFORMAL_RE = re.compile(
    r"(?:[가-힣]+(?:한다|겠다|해|가|돼|와|봐|자|어|아|지|게))\s*[.!?~…]*$"
)


def _strip_turn_tail(text: str) -> str:
    """턴 끝의 문장부호·ㅋㅋ/ㅎㅎ·물결을 떼어 종결어미 판정용 문자열로 만든다."""
    s = text.strip()
    while True:
        s2 = re.sub(r"[\s.?!…~]+$", "", s)
        s2 = re.sub(r"[ㅋㅎㅠㅜㅇ]+$", "", s2).rstrip(" .?!…~")
        if s2 == s:
            break
        s = s2
    return s.rstrip(" .?!…~")


def validate_natural_korean_rules(all_pairs: Iterable[tuple[str, str, Any]]) -> list[str]:
    """v1.3.1 규칙 12a·12b·12c: 반말 턴 존댓말 종결 · 사물 존칭 · 방언 인사 충돌을 차단."""
    errors: list[str] = []
    for track, where, rec in all_pairs:
        if not isinstance(rec, dict):
            continue
        # 12a) 멀티턴·긴 호흡 반말 말투 턴이 존댓말로 끝나는 경우
        turns = rec.get("turns")
        if isinstance(turns, list):
            for idx, turn in enumerate(turns):
                if not isinstance(turn, dict):
                    continue
                text = turn.get("text")
                if not isinstance(text, str):
                    continue
                tstyle = turn.get("style")
                if tstyle in CASUAL_TRIO_STYLES and _POLITE_TURN_END_RE.search(_strip_turn_tail(text)):
                    errors.append(
                        f"{where}: 'turns[{idx}].text' has style {tstyle!r} (반말) but ends in a polite ending: {text!r}"
                    )
        if track == "adversarial":
            continue
        # 12b) 사물 존칭
        for field, text in _iter_record_text_fields(rec):
            if field == "base_text":
                continue
            m = OVERRIFIED_HONORIFIC_RE.search(text)
            if m:
                errors.append(
                    f"{where}: {field} uses object-honorific {m.group(0)!r} (e.g. '확인되셨나요?' → '확인하셨나요?'): {text!r}"
                )
        # 12c) dialect_* 발화의 '안녕하세요,' + 반말 충돌
        dialect_texts: list[tuple[str, str, str | None]] = []
        top_style = rec.get("style") if isinstance(rec.get("style"), str) else None
        for field in ("text", "response"):
            val = rec.get(field)
            if isinstance(val, str) and top_style and top_style.startswith("dialect_"):
                dialect_texts.append((top_style, field, val))
        if isinstance(turns, list):
            for idx, turn in enumerate(turns):
                if not isinstance(turn, dict) or not isinstance(turn.get("text"), str):
                    continue
                ts = turn.get("style") if isinstance(turn.get("style"), str) else top_style
                if ts and ts.startswith("dialect_"):
                    dialect_texts.append((ts, f"turns[{idx}].text", turn["text"]))
        for style, field, text in dialect_texts:
            if "안녕하세요" not in text:
                continue
            for seg in _SENTENCE_SEGMENT_RE.finditer(text):
                sentence = seg.group(0).strip()
                if "안녕하세요" in sentence:
                    continue
                tail = _strip_turn_tail(sentence)
                if tail and DIALECT_GREETING_INFORMAL_RE.search(tail):
                    errors.append(
                        f"{where}: {field} mixes '안녕하세요' greeting with 반말 ({style}): {text!r}"
                    )
                    break
    return errors


# ---------------------------------------------------------------------------
# v1.4.1 교차 검증 규칙: spoken 채널 메신저 자모·채팅 약어 금지
# ---------------------------------------------------------------------------
SPOKEN_CHAT_JAMO_RE = re.compile(r"[ㅋㅎㅠㅜ]+|ㅇㅋ|ㄹㅇ|ㄱㄱ")


def find_spoken_chat_jamo_hits(rec: Any) -> list[tuple[str, str, str]]:
    """spoken 채널 레코드의 발화에서 메신저 자모/약어를 (field, text, match)로 찾는다."""
    if not isinstance(rec, dict) or rec.get("channel") != "spoken":
        return []
    hits: list[tuple[str, str, str]] = []
    fields: list[tuple[str, str]] = []
    for field in ("text", "response"):
        value = rec.get(field)
        if isinstance(value, str):
            fields.append((field, value))
    turns = rec.get("turns")
    if isinstance(turns, list):
        for idx, turn in enumerate(turns):
            if isinstance(turn, dict) and isinstance(turn.get("text"), str):
                fields.append((f"turns[{idx}].text", turn["text"]))
    for field, text in fields:
        for m in SPOKEN_CHAT_JAMO_RE.finditer(text):
            hits.append((field, text, m.group(0)))
    return hits


def validate_spoken_channel_jamo(all_pairs: Iterable[tuple[str, str, Any]]) -> list[str]:
    """v1.4.1 규칙 14: spoken 채널(대면·통화) 발화에 ㅋㅋ/ㅎㅎ/ㅠㅠ/ㅜㅜ·ㅇㅋ 같은 메신저 표기를 금지한다."""
    errors: list[str] = []
    for _track, where, rec in all_pairs:
        for field, text, matched in find_spoken_chat_jamo_hits(rec):
            errors.append(
                f"{where}: {field} uses messenger jamo/abbreviation {matched!r} in a spoken-channel "
                f"record (use chat channel or spoken wording): {text!r}"
            )
    return errors


def validate_dataset(data_dir: Path = DATA_DIR) -> tuple[list[str], dict[str, list[tuple[str, dict]]], int]:
    """data 디렉터리의 모든 JSONL을 트랙별·시트별로 라우팅해 검증한다.

    - `data/seed/`, `data/personas/` → rewrite
    - `data/generative/` → generative
    - `data/multiturn/` → multiturn
    - `data/sheets/` → v0.7.0 캐릭터 시트(3트랙 레코드 카운트와 분리)

    Returns: (errors, pairs_by_track, dataset_file_count)
      dataset_file_count는 3트랙 데이터 파일 수(시트 파일 제외)이며,
      pairs_by_track["sheets"]에 시트 (where, rec) 목록이 담긴다.
    """
    errors: list[str] = []
    pairs_by_track: dict[str, list[tuple[str, dict]]] = {track: [] for track in TRACKS}
    pairs_by_track["sheets"] = []
    all_pairs: list[tuple[str, str, Any]] = []

    schemas: dict[str, dict] = {}
    for track in TRACKS:
        schema = load_schema_for_track(track)
        schemas[track] = schema
        for unknown in check_schema_keywords(schema):
            print(f"WARNING: unsupported schema keyword (not validated): {unknown}", file=sys.stderr)
    sheet_schema = load_schema(CHARACTER_SHEET_SCHEMA_PATH)
    for unknown in check_schema_keywords(sheet_schema):
        print(f"WARNING: unsupported schema keyword (not validated): {unknown}", file=sys.stderr)
    human_schema = load_schema(HUMAN_REGRESSION_SCHEMA_PATH) if HUMAN_REGRESSION_SCHEMA_PATH.exists() else None
    if human_schema is not None:
        for unknown in check_schema_keywords(human_schema):
            print(f"WARNING: unsupported schema keyword (not validated): {unknown}", file=sys.stderr)
    human_golden_schema = load_schema(HUMAN_GOLDEN_SCHEMA_PATH) if HUMAN_GOLDEN_SCHEMA_PATH.exists() else None
    if human_golden_schema is not None:
        for unknown in check_schema_keywords(human_golden_schema):
            print(f"WARNING: unsupported schema keyword (not validated): {unknown}", file=sys.stderr)

    files = sorted(data_dir.rglob("*.jsonl"))
    dataset_files = 0
    sheet_pairs_by_split: dict[str, list[tuple[str, Any]]] = {
        "train": [],
        "eval_unseen": [],
        "unknown": [],
    }
    human_regression_pairs: list[tuple[str, Any]] = []
    human_golden_pairs: list[tuple[str, Any]] = []
    for path in files:
        try:
            rel_parts = path.resolve().relative_to(data_dir.resolve()).parts
        except ValueError:
            rel_parts = path.parts
        if rel_parts and rel_parts[0] == HUMAN_REGRESSION_DIRNAME:
            if human_schema is None:
                errors.append(f"{path}: schema/human_regression.schema.json is missing")
                continue
            with path.open(encoding="utf-8") as f:
                for line_no, raw in enumerate(f, start=1):
                    line = raw.strip()
                    if not line:
                        continue
                    where = f"{path}:{line_no}"
                    try:
                        rec = json.loads(line)
                    except json.JSONDecodeError as e:
                        errors.append(f"{where}: invalid JSON ({e})")
                        continue
                    if isinstance(rec, dict) and rec.get("record_type") == "human_golden":
                        if human_golden_schema is None:
                            errors.append(f"{where}: schema/human_golden_regression.schema.json is missing")
                            continue
                        errors.extend(validate_human_golden_record(rec, human_golden_schema, where))
                        human_golden_pairs.append((where, rec))
                        continue
                    errors.extend(validate_human_regression_record(rec, human_schema, where))
                    human_regression_pairs.append((where, rec))
            continue
        track = track_for_path(path, data_dir)
        where_file = f"{path}"
        if track == "sheet":
            fname = path.name
            if fname == sheetlib.SHEET_FILE_TRAIN:
                split_key = "train"
            elif fname == sheetlib.SHEET_FILE_EVAL:
                split_key = "eval_unseen"
            else:
                split_key = "unknown"
            with path.open(encoding="utf-8") as f:
                for line_no, raw in enumerate(f, start=1):
                    line = raw.strip()
                    if not line:
                        continue
                    where = f"{where_file}:{line_no}"
                    try:
                        rec = json.loads(line)
                    except json.JSONDecodeError as e:
                        errors.append(f"{where}: invalid JSON ({e})")
                        continue
                    errors.extend(validate_sheet_record(rec, sheet_schema, where))
                    sheet_pairs_by_split[split_key].append((where, rec))
                    pairs_by_track["sheets"].append((where, rec))
            continue

        dataset_files += 1
        schema = schemas[track]
        with path.open(encoding="utf-8") as f:
            for line_no, raw in enumerate(f, start=1):
                line = raw.strip()
                if not line:
                    continue
                where = f"{where_file}:{line_no}"
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError as e:
                    errors.append(f"{where}: invalid JSON ({e})")
                    continue
                if track == "rewrite":
                    errors.extend(validate_record(rec, schema, where))
                elif track == "generative":
                    errors.extend(validate_generative_record(rec, schema, where))
                elif track == "multiturn":
                    errors.extend(validate_multiturn_record(rec, schema, where))
                elif track == "long_horizon":
                    errors.extend(validate_long_horizon_record(rec, schema, where))
                elif track == "emotion_matrix":
                    errors.extend(validate_emotion_matrix_record(rec, schema, where))
                else:
                    errors.extend(validate_adversarial_record(rec, schema, where))
                pairs_by_track[track].append((where, rec))
                all_pairs.append((track, where, rec))

    rep = [p for p in pairs_by_track["rewrite"]]
    gen = pairs_by_track["generative"]
    mt = pairs_by_track["multiturn"]
    lh = pairs_by_track["long_horizon"]
    em = pairs_by_track["emotion_matrix"]
    adv = pairs_by_track["adversarial"]

    errors.extend(validate_records(rep, schemas["rewrite"]))
    errors.extend(validate_generative_records(gen))
    errors.extend(validate_multiturn_records(mt))
    errors.extend(validate_long_horizon_records(lh))
    errors.extend(validate_emotion_matrix_records(em))
    errors.extend(validate_adversarial_records(adv))
    errors.extend(validate_cross_track(all_pairs))
    errors.extend(validate_avoid_example_quality(all_pairs))
    errors.extend(validate_persona_style_consistency(all_pairs))
    # v1.1.1 교차 검증 규칙 5종 — 전 트랙 전역 적용
    errors.extend(validate_avoid_example_hygiene(all_pairs))
    errors.extend(validate_dialect_ending_cross(all_pairs))
    errors.extend(validate_long_horizon_stage_consistency(lh))
    # v1.2.0 교차 검증 규칙 — avoid_examples 골격 반복·상투어(하드 오류), 방언 밈 교차/남용(하드 오류)
    errors.extend(validate_avoid_example_skeletons(all_pairs))
    errors.extend(validate_dialect_meme_cross(all_pairs))
    # v1.2.1 교차 검증 규칙 — 기계적 스플라이스 3종(카테고리/연락 삽입 · 주어만 덧붙이기 · 자기 호출) 차단
    errors.extend(validate_avoid_example_splices(all_pairs))
    errors.extend(validate_long_horizon_self_call(lh))
    # v1.3.0 교차 검증 규칙 — AI 회귀 거절문 보존 · 한국어 오타/인접 중복 어절
    errors.extend(validate_refusal_ai_regression_markers(all_pairs))
    errors.extend(validate_korean_typo_rules(all_pairs))
    # v1.3.1 교차 검증 규칙 — 반말 턴의 존댓말 종결 · 사물 존칭 · 방언 인사 충돌
    errors.extend(validate_natural_korean_rules(all_pairs))
    # v1.4.1 교차 검증 규칙 — spoken 채널 메신저 자모·채팅 약어 금지
    errors.extend(validate_spoken_channel_jamo(all_pairs))
    if human_regression_pairs:
        errors.extend(validate_human_regression_records(human_regression_pairs))
        pairs_by_track["human_regression"] = human_regression_pairs
    if human_golden_pairs:
        dataset_index: dict[str, dict[str, Any]] = {}
        for _tr in ("rewrite", "generative", "multiturn", "long_horizon", "emotion_matrix", "adversarial"):
            for _w, _rec in pairs_by_track[_tr]:
                if isinstance(_rec, dict) and isinstance(_rec.get("id"), str):
                    dataset_index[_rec["id"]] = _rec
        errors.extend(validate_human_golden_records(human_golden_pairs, dataset_index))
        pairs_by_track["human_golden"] = human_golden_pairs

    for split_key in ("train", "eval_unseen"):
        errors.extend(validate_sheet_records(sheet_pairs_by_split[split_key], expected_split=split_key))
    if sheet_pairs_by_split["unknown"]:
        errors.extend(validate_sheet_records(sheet_pairs_by_split["unknown"], expected_split=None))
    errors.extend(validate_sheet_dataset(sheet_pairs_by_split))

    # v1.0.0 규칙 8b·8c: `sheet_id`로 시트 제약을 참조하는 레코드가 있으면 시트 규칙과 교차 검증한다.
    # (현재 3트랙 데이터에는 sheet_id 필드가 없으며, 향후 제약 동반 레코드용 훅이다.)
    sheet_index = {
        rec.get("sheet_id"): rec
        for split_pairs in sheet_pairs_by_split.values()
        for _, rec in split_pairs
        if isinstance(rec, dict) and isinstance(rec.get("sheet_id"), str)
    }
    for track in ("rewrite", "generative", "multiturn"):
        for where, rec in pairs_by_track[track]:
            if not isinstance(rec, dict):
                continue
            sid = rec.get("sheet_id")
            if isinstance(sid, str) and sid in sheet_index:
                for err in validate_record_against_sheet(rec, sheet_index[sid], label=where):
                    errors.append(err)
    # v1.1.0: 긴 호흡 시나리오는 모든 턴, 방어 스트레스 테스트는 응답을 시트 규칙과 교차 검증한다.
    for where, rec in pairs_by_track["long_horizon"]:
        if not isinstance(rec, dict):
            continue
        sid = rec.get("sheet_id")
        if not isinstance(sid, str) or sid not in sheet_index:
            errors.append(f"{where}: unknown sheet_id {sid!r}")
            continue
        errors.extend(validate_long_horizon_against_sheet(rec, sheet_index[sid], where))
    for where, rec in pairs_by_track["adversarial"]:
        if not isinstance(rec, dict):
            continue
        sid = rec.get("sheet_id")
        if not isinstance(sid, str) or sid not in sheet_index:
            errors.append(f"{where}: unknown sheet_id {sid!r}")
            continue
        errors.extend(validate_adversarial_against_sheet(rec, sheet_index[sid], where))
    return errors, pairs_by_track, dataset_files


def _print_stats(
    pairs_by_track: dict[str, list[tuple[str, dict]]],
    files: int,
) -> str:
    """성공 통계를 출력하고, GITHUB_STEP_SUMMARY용 마크다운을 반환한다."""
    rewrite = [rec for _, rec in pairs_by_track["rewrite"] if isinstance(rec, dict)]
    generative = [rec for _, rec in pairs_by_track["generative"] if isinstance(rec, dict)]
    multiturn = [rec for _, rec in pairs_by_track["multiturn"] if isinstance(rec, dict)]
    long_horizon = [rec for _, rec in pairs_by_track["long_horizon"] if isinstance(rec, dict)]
    emotion_matrix = [rec for _, rec in pairs_by_track["emotion_matrix"] if isinstance(rec, dict)]
    adversarial = [rec for _, rec in pairs_by_track["adversarial"] if isinstance(rec, dict)]
    all_records = rewrite + generative + multiturn + long_horizon + emotion_matrix + adversarial

    group_ids = {r["group_id"] for r in rewrite if isinstance(r.get("group_id"), str)}
    style_counts = Counter(r["style"] for r in all_records if isinstance(r.get("style"), str))
    domain_counts = Counter(r["domain"] for r in all_records if isinstance(r.get("domain"), str))
    tens_gen = Counter(r["tension"] for r in generative if isinstance(r.get("tension"), str))
    turn_total = sum(
        len(r["turns"]) for r in multiturn if isinstance(r.get("turns"), list)
    )
    tens_turn = Counter(
        t["tension"]
        for r in multiturn
        if isinstance(r.get("turns"), list)
        for t in r["turns"]
        if isinstance(t, dict) and isinstance(t.get("tension"), str)
    )
    style_shift_true = sum(1 for r in multiturn if r.get("style_shift") is True)
    shift_pct = (style_shift_true / len(multiturn) * 100.0) if multiturn else 0.0
    lh_turn_total = sum(len(r["turns"]) for r in long_horizon if isinstance(r.get("turns"), list))
    em_groups = {r["group_id"] for r in emotion_matrix if isinstance(r.get("group_id"), str)}
    adv_types = Counter(r["attack_type"] for r in adversarial if isinstance(r.get("attack_type"), str))

    print(
        f"OK: {len(all_records)} records across {files} file(s) — "
        f"rewrite {len(rewrite)} ({len(group_ids)} groups), "
        f"generative {len(generative)}, "
        f"multiturn {len(multiturn)} conversations / {turn_total} turns, "
        f"long_horizon {len(long_horizon)} conversations / {lh_turn_total} turns, "
        f"emotion_matrix {len(emotion_matrix)} ({len(em_groups)} groups), "
        f"adversarial {len(adversarial)}"
    )
    print(f"  styles: {len(style_counts)}  domains: {len(domain_counts)}")
    print(f"  generative tension: {dict(tens_gen)}")
    print(f"  multiturn turn tension: {dict(tens_turn)}  style_shift: {style_shift_true}/{len(multiturn)} ({shift_pct:.1f}%)")
    if long_horizon or emotion_matrix or adversarial:
        print(f"  long_horizon turns: {lh_turn_total}  emotion_matrix groups: {len(em_groups)}  adversarial attacks: {dict(adv_types)}")

    sheet_pairs = pairs_by_track.get("sheets", [])
    sheet_records = [rec for _, rec in sheet_pairs if isinstance(rec, dict)]
    sheet_train = sum(1 for r in sheet_records if r.get("split") == "train")
    sheet_eval = sum(1 for r in sheet_records if r.get("split") == "eval_unseen")
    sheet_styles = {r.get("style") for r in sheet_records if isinstance(r.get("style"), str)}
    sheet_files = sorted({where.rsplit(":", 1)[0] for where, _ in sheet_pairs})
    if sheet_records:
        print(
            f"  sheets {len(sheet_records)} (train {sheet_train} / eval_unseen {sheet_eval}) "
            f"across {len(sheet_files)} file(s) — styles {len(sheet_styles)}"
        )
    human_pairs = pairs_by_track.get("human_regression", [])
    if human_pairs:
        print(f"  human_regression {len(human_pairs)} pair(s) — separate from the 10,866-record dataset")
    golden_pairs = pairs_by_track.get("human_golden", [])
    if golden_pairs:
        golden_styles = {rec.get("style") for _, rec in golden_pairs if isinstance(rec, dict)}
        print(
            f"  human_golden {len(golden_pairs)} record(s) · styles {len(golden_styles)} "
            "— reviewed-108 regression snapshot, separate from the 10,866-record dataset"
        )

    lines = [
        "## ko-maltu-db validation",
        "",
        f"- **Result**: PASS",
        f"- **Total records**: {len(all_records):,}",
        f"- **Files**: {files}",
        f"- **Track A (rewrite)**: {len(rewrite):,} records · {len(group_ids)} groups",
        f"- **Track B (generative)**: {len(generative):,} records",
        f"- **Track C (multiturn)**: {len(multiturn):,} conversations · {turn_total:,} turns",
        f"- **Track D (long_horizon)**: {len(long_horizon):,} conversations · {lh_turn_total:,} turns (8~12턴)",
        f"- **Track E (emotion_matrix)**: {len(emotion_matrix):,} records · {len(em_groups)} (style, intent) groups × 5 emotions",
        f"- **Track F (adversarial)**: {len(adversarial):,} records · " + ", ".join(f"`{k}` {v}" for k, v in sorted(adv_types.items())),
        f"- **Styles**: {len(style_counts)}",
        f"- **Domains**: {len(domain_counts)}",
        f"- **Multiturn style_shift**: {style_shift_true}/{len(multiturn)} ({shift_pct:.1f}%)",
        "",
        "| domain | records |",
        "| --- | ---: |",
    ]
    for domain, count in domain_counts.most_common():
        lines.append(f"| `{domain}` | {count:,} |")
    lines += [
        "",
        "| tension | generative | multiturn turns |",
        "| --- | ---: | ---: |",
    ]
    for tension in ("low", "mid", "high", "explosive"):
        lines.append(f"| `{tension}` | {tens_gen.get(tension, 0):,} | {tens_turn.get(tension, 0):,} |")
    if sheet_records:
        lines += [
            "",
            f"- **Character sheets**: {len(sheet_records)} (train {sheet_train} / eval_unseen {sheet_eval}) · {len(sheet_files)} file(s) · {len(sheet_styles)} styles",
            "- **Sheet split**: " + " · ".join(f"`{s}` {len([r for r in sheet_records if r.get('split') == s])}" for s in ("train", "eval_unseen")),
        ]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    # 호환: 인자가 없으면 data/. 기존처럼 스키마 경로를 하나만 주는 호출은 받지 않는다.
    data_dir = Path(argv[0]) if argv else DATA_DIR

    errors, pairs_by_track, files = validate_dataset(data_dir)
    if not any(pairs_by_track.values()):
        print(f"No .jsonl files found under {data_dir}", file=sys.stderr)
        return 1

    if errors:
        print(f"FAILED with {len(errors)} error(s):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    summary_md = _print_stats(pairs_by_track, files)
    warnings = collect_validator_warnings(pairs_by_track)
    if warnings:
        print(f"WARNINGS: {len(warnings)} warning line(s) (non-fatal)", file=sys.stderr)
        for warning in warnings:
            print(f"  WARN: {warning}", file=sys.stderr)
        summary_md += "\n## Validator warnings (non-fatal)\n\n" + "\n".join(
            f"- {w}" for w in warnings
        ) + "\n"
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        with open(summary_path, "a", encoding="utf-8") as f:
            f.write(summary_md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
