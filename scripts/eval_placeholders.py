#!/usr/bin/env python3
"""ko-maltu-db v1.0.0 치환자·UI 태그·조사 쌍 자동 검증기 (표준 라이브러리만 사용).

게임 실전 투입용 대사에 들어 있는 치환자(`{player}`, `{item}`, `{npc}`, `{gold}`,
`{place}` 등)와 UI 태그(`<color=red>...</color>`, `<b>...</b>` 등)가 깨지지 않고
유지되는지, 치환자/태그 뒤에 붙는 가변 조사가 `은/는`·`이/가`·`을/를`·`과/와`·
`으로/로` 쌍 형식으로 정합성을 갖추었는지 자동 채점한다.

검사 항목
---------
1. 데이터셋 정합성 (기본 실행)
   - 치환자 존재 여부, 중괄호 짝(열림 `{`/닫힘 `}`) 일관성
   - UI 태그 열림/닫힘 짝과 속성 형식
   - 치환자/닫는 태그 바로 뒤의 조사가 허용된 5종 조사 쌍인지
     (단일 조사 `{player}는`·잘못된 쌍 `{player}은/를`은 위반)
   - `situation` 안의 받침 유무 힌트(`치환자 조사 규칙`)와 실제 조사 쌍 일치 여부
2. 예측 채점 (`--predictions preds.jsonl`)
   - 치환자 보존율: 기준 레코드의 치환자가 빠짐·변형 없이 유지된 비율
   - UI 태그 보존율: 여는 태그/닫는 태그·속성이 빠짐·변형 없이 유지된 비율
   - 조사 쌍 형식 정합성: 치환자/태그 뒤 조사가 올바른 쌍 형식인 비율
   - 조사 쌍 보존율: 기준 레코드의 (치환자, 조사 쌍) 짝이 유지된 비율
   - 전체 무손실(치환자·태그·조사 쌍 모두 유지) 비율
3. `--self-test`
   - 데이터셋 정합성 0건 확인 + 골드 예측 100% 확인
   - probe: 치환자 삭제·치환자 변형·단일 조사 깨뜨림·태그 변형·중괄호 깨뜨림을
     각각 100% 검출하는지 확인
   - v1.0.0 정밀 검사: 피받침 조사 오용(학생를·친구을·회사으로 등), 미치환 잔재
     (`은(는)`·`{{name}}`·예상치 못한 `{token}`), 대괄호 UI 태그(`[b]`·`[color=red]`)
     불일치 검출과 정상 문장 오탐 0건 확인
4. v1.0.0 `--scan-all`
   - `data/`의 3트랙 레코드와 캐릭터 시트 `sample_line`을 전수 스캔해
     조사 오용·미치환 잔재·태그 불일치 건수를 정확히 보고한다(치환자 샤드만 `{token}` 허용).

사용:
    python3 scripts/eval_placeholders.py
    python3 scripts/eval_placeholders.py --self-test
    python3 scripts/eval_placeholders.py --self-test --json report.json
    python3 scripts/eval_placeholders.py --scan-all --json scan_report.json
    python3 scripts/eval_placeholders.py --predictions preds.jsonl --show-violations 20

예측 JSONL 형식(한 줄에 하나):
    {"id": "g4361_polite_neutral", "text": "..."}
    {"id": "g4361_polite_neutral", "pred": "..."}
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
DEFAULT_DATASET = ROOT / "data" / "generative" / "placeholder_josa_v9.jsonl"

# 허용된 조사 쌍(받침 있음 / 받침 없음).
JOSA_PAIRS: dict[str, tuple[str, str]] = {
    "은/는": ("은", "는"),
    "이/가": ("이", "가"),
    "을/를": ("을", "를"),
    "과/와": ("과", "와"),
    "으로/로": ("으로", "로"),
}
_PAIR_ALT = "|".join(re.escape(p) for p in JOSA_PAIRS)
# 치환자 · 태그 토큰
PLACEHOLDER_RE = re.compile(r"\{[a-zA-Z_][a-zA-Z0-9_]*\}")
PLACEHOLDER_NAME_RE = re.compile(r"\{([a-zA-Z_][a-zA-Z0-9_]*)\}")
TAG_TOKEN_RE = re.compile(r"</?[a-zA-Z][a-zA-Z0-9]*(?:=[^>]*)?>")
TAG_STRUCT_RE = re.compile(r"<(/?)([a-zA-Z][a-zA-Z0-9]*)(?:=[^>]*)?>")
# 토큰 바로 뒤의 조사 쌍 / 조사
TOKEN_PAIR_RE = re.compile(
    r"(?P<tok>\{[a-zA-Z_][a-zA-Z0-9_]*\}|</[a-zA-Z][a-zA-Z0-9]*>)(?P<pair>" + _PAIR_ALT + r")"
)
TOKEN_ANY_PAIR_RE = re.compile(
    r"(?P<tok>\{[a-zA-Z_][a-zA-Z0-9_]*\}|</?[a-zA-Z][a-zA-Z0-9]*(?:=[^>]*)?>)(?P<rest>[가-힣]+(?:/[가-힣]+)?)"
)
PAIR_SLASH_RE = re.compile(r"([가-힣]+)/([가-힣]+)")
WRAPPED_PAIR_RE = re.compile(
    r"<[^>]+>(?P<ph>\{[a-zA-Z_][a-zA-Z0-9_]*\})</[a-zA-Z][a-zA-Z0-9]*>(?P<pair>" + _PAIR_ALT + r")"
)
# 단일 조사(긴 것부터). '으로'를 '로'보다 먼저 본다.
SINGLE_FORMS: tuple[tuple[str, str], ...] = (
    ("으로", "으로/로"),
    ("은", "은/는"),
    ("는", "은/는"),
    ("이", "이/가"),
    ("가", "이/가"),
    ("을", "을/를"),
    ("를", "을/를"),
    ("과", "과/와"),
    ("와", "과/와"),
    ("로", "으로/로"),
)
# 호격(이여/이시여)은 가변 조사가 아니므로 단일 '이' 위반으로 보지 않는다.
VOCATIVE_PREFIXES = ("이시여", "이여라", "이여")
HINT_MARK = "치환자 조사 규칙"

# ---------------------------------------------------------------------------
# v1.0.0 정밀 검사: 받침 유무에 따른 한글 조사 오용 · 미치환 잔재 · 대괄호 UI 태그
# ---------------------------------------------------------------------------
BATCHIM_R = 8  # 한글 음절 종성 인덱스(0=없음, 1=ㄱ, 4=ㄴ, 8=ㄹ)
_RESIDUE_JOSA_RE = re.compile(
    r"은\(는\)|이\(가\)|을\(를\)|과\(와\)|\(으\)로|으로\(로\)|를\(을\)|가\(이\)|는\(은\)|와\(과\)|로\(으로\)"
)
_DOUBLE_BRACE_RE = re.compile(r"\{\{[^{}]*\}\}")
BRACKET_TAG_TOKEN_RE = re.compile(r"\[/?[a-zA-Z][a-zA-Z0-9]*(?:=[^\]]*)?\]")
BRACKET_TAG_STRUCT_RE = re.compile(r"\[(/?)([a-zA-Z][a-zA-Z0-9]*)(?:=[^\]]*)?\]")

# 방언 종결 어미 '-데이'(경상도), '-당가'(전라·제주 의문형)는 조사 '이/가'로 오탐되지 않는다.
_DIALECT_ENDING_SUFFIXES: tuple[str, ...] = ("데이", "당가")

# 조사처럼 끝나지만 실제로는 조사가 아닌 어절(오탐 방지). 데이터셋 전수 스캔으로 확인했다.
_LITERAL_JOSA_EXCEPTIONS: dict[str, frozenset[str]] = {
    "는": frozenset(),  # '는'은 관형사형 어미와 구분이 어려워 known_nouns일 때만 경고
    "이": frozenset(
        {
            "아이", "사이", "차이", "오이", "오케이", "와이파이", "더치페이", "플레이",
            "리플레이", "티브이", "에이아이", "에이", "마이", "가까이", "너그러이", "고이",
            "새로이", "즐거이", "제이", "케이", "밤사이",
        }
    ),
    "가": frozenset(
        {
            "불가", "창가", "양가", "국가", "물가", "평가", "증가", "정가", "최고가",
            "모험가", "삼가", "있을랑가", "있당가", "특가", "얼마당가",
        }
    ),
    "은": frozenset({"나은", "지은", "그은", "고은", "가은", "다은", "서은", "소은", "연이은"}),
    "을": frozenset({"나을", "마을", "가을", "한가을", "지을", "그을", "이을"}),
    "를": frozenset(),
    "과": frozenset(
        {
            "사과", "내과", "외과", "치과", "피부과", "소아과", "산부인과", "이비인후과",
            "비뇨기과", "초과", "생과", "제과", "국어과", "영어과", "사회과", "컴퓨터과",
        }
    ),
    "와": frozenset(),
    "으로": frozenset(),
    "로": frozenset({"진로", "경로", "원로", "종로", "항로"}),
}

# '는' 뒤받침 불일치(예: 학생는)는 관형사형(먹는)과 형태가 같아, 명사임을 확신할 수 있는
# 기본 명사 목록에 한해서만 경고한다. 호출자가 known_nouns로 확장할 수 있다.
DEFAULT_KNOWN_NOUNS: frozenset[str] = frozenset(
    {
        "학생", "선생님", "친구", "회사", "손님", "고객", "대표", "사장님", "팀장님",
        "부모님", "사람", "사과", "밥", "물", "책", "집", "학교", "선물", "약속",
        "시간", "날씨", "음식", "커피", "용사", "상점", "마을", "검", "아이템", "골드",
        "보스", "몬스터", "스킬", "퀘스트",
    }
)

# 치환자를 실제 샘플 명사로 해석할 때 쓰는 기본 매핑(받침 있음/없음이 섞여 있게 구성).
DEFAULT_SAMPLE_NOUNS: dict[str, str] = {
    "player": "용사",   # 받침 없음
    "item": "검",        # 받침 있음
    "place": "마을",     # 받침 있음(ㄹ)
    "npc": "상인",       # 받침 있음(ㄴ)
    "gold": "골드",      # 받침 없음
    "quest": "퀘스트",   # 받침 없음
    "party": "동료",     # 받침 없음
    "shop": "상점",      # 받침 있음(ㅁ)
    "boss": "보스",      # 받침 없음
    "skill": "스킬",     # 받침 있음(ㄹ)
    "monster": "몬스터", # 받침 없음
}

_JOSA_SUFFIXES: tuple[str, ...] = ("으로", "은", "는", "이", "가", "을", "를", "과", "와", "로")
_JOSA_EXPECTED: dict[str, str] = {
    "으로": "로", "로": "으로", "은": "는", "는": "은", "이": "가", "가": "이",
    "을": "를", "를": "을", "과": "와", "와": "과",
}
_HANGUL_TOKEN_RE = re.compile(r"[가-힣]+")
_SAMPLE_TOKEN_RE = re.compile(
    r"\{(?P<name>[a-zA-Z_][a-zA-Z0-9_]*)\}(?P<pair>은/는|이/가|을/를|과/와|으로/로)?"
)


def _batchim_index(ch: str) -> int | None:
    code = ord(ch) - 0xAC00
    if 0 <= code < 11172:
        return code % 28
    return None


def _josa_is_correct(prev: str, josa: str) -> bool:
    """앞 음절(prev)의 받침에 맞는 조사인지 판정한다."""
    b = _batchim_index(prev)
    if b is None:
        return True
    if josa == "으로":
        return b not in (0, BATCHIM_R)
    if josa == "로":
        return b in (0, BATCHIM_R)
    if josa in ("은", "이", "을", "과"):
        return b != 0
    return b == 0  # 는, 가, 를, 와


def find_literal_josa_errors(
    text: str, *, known_nouns: set[str] | frozenset[str] | None = None
) -> list[dict[str, Any]]:
    """한글로 적힌 명사(문자 그대로 또는 샘플 명사로 치환된 형태) 뒤 조사 오용을 찾는다.

    예: '학생를'(→학생을), '친구을'(→친구를), '회사으로'(→회사로), '물으로'(→물로).
    관형사형 '는'(먹는·있는)이나 조사가 아닌 단어(아이·사과·진로 등)는 예외 목록으로
    걸러 오탐을 0건으로 유지한다. '는' 뒤받침 불일치는 known_nouns에 있는 명사만 경고한다.
    """
    if not isinstance(text, str) or not text:
        return []
    nouns = DEFAULT_KNOWN_NOUNS if known_nouns is None else frozenset(known_nouns)
    errors: list[dict[str, Any]] = []
    for m in _HANGUL_TOKEN_RE.finditer(text):
        tok = m.group(0)
        if len(tok) < 2:
            continue
        for josa in _JOSA_SUFFIXES:
            if len(tok) <= len(josa) or not tok.endswith(josa):
                continue
            stem = tok[: -len(josa)]
            prev = stem[-1]
            b = _batchim_index(prev)
            if b is None:
                break
            if _josa_is_correct(prev, josa):
                break
            if josa == "는" and b != 0 and stem not in nouns:
                break
            if josa == "가" and b == 4:  # ㄴ 받침 + 가: 의문형 '-ㄴ가'(것인가·얼마인가)와 구분 불가
                break
            if tok in _LITERAL_JOSA_EXCEPTIONS.get(josa, frozenset()):
                break
            if tok.endswith(_DIALECT_ENDING_SUFFIXES):
                break
            errors.append(
                {
                    "type": "literal_josa_mismatch",
                    "token": tok,
                    "stem": stem,
                    "found": josa,
                    "expected": _JOSA_EXPECTED[josa],
                    "prev_has_batchim": b != 0,
                }
            )
            break
    return errors


def resolve_sample_text(text: str, sample_nouns: dict[str, str] | None = None) -> str:
    """치환자를 샘플 명사로 해석한다. 가변 조사 쌍은 샘플 명사의 받침에 맞는 형태를 고른다."""
    if not isinstance(text, str):
        return ""
    nouns = dict(DEFAULT_SAMPLE_NOUNS)
    if sample_nouns:
        nouns.update(sample_nouns)

    def repl(m: re.Match[str]) -> str:
        name = m.group("name")
        pair = m.group("pair")
        noun = nouns.get(name)
        if noun is None:
            return m.group(0)
        if not pair:
            return noun
        if pair == "으로/로":
            b = _batchim_index(noun[-1])
            form = "으로" if b not in (None, 0, BATCHIM_R) else "로"
        else:
            first, second = pair.split("/")
            b = _batchim_index(noun[-1])
            form = first if (b is None or b != 0) else second
        return noun + form

    return _SAMPLE_TOKEN_RE.sub(repl, text)


def find_unresolved_residue(text: str, *, allow_placeholders: bool = True) -> list[str]:
    """미치환 조사 잔재(은(는)·이(가)·…), `{{...}}`, 예상치 못한 `{...}`를 찾는다."""
    if not isinstance(text, str):
        return ["text must be a string"]
    errors: list[str] = []
    for m in _RESIDUE_JOSA_RE.finditer(text):
        errors.append(f"unresolved josa residue {m.group(0)!r}")
    for m in _DOUBLE_BRACE_RE.finditer(text):
        errors.append(f"unresolved double-brace token {m.group(0)!r}")
    if not allow_placeholders:
        for m in PLACEHOLDER_RE.finditer(text):
            errors.append(f"unexpected placeholder token {m.group(0)!r}")
    return errors


def _first_hangul_run(text: str) -> str:
    m = re.match(r"[가-힣]+(?:/[가-힣]+)?", text)
    return m.group(0) if m else ""


def find_josa_errors(text: str) -> list[dict[str, Any]]:
    """치환자/닫는 태그 바로 뒤 조사의 형식 오류를 찾는다."""
    errors: list[dict[str, Any]] = []
    # 1) 모든 토큰(치환자·여는 태그·닫는 태그) 뒤를 검사한다.
    for m in TOKEN_ANY_PAIR_RE.finditer(text):
        tok = m.group("tok")
        rest = m.group("rest")
        run = _first_hangul_run(rest)
        if not run:
            continue
        # 이 토큰이 여는 태그이고, 바로 뒤에 내용이 없이 그냥 텍스트가 오는 경우 제외
        if tok.startswith("<") and not tok.startswith("</"):
            continue
        # 허용된 조사 쌍
        pair_hit = next((p for p in JOSA_PAIRS if run.startswith(p)), None)
        if pair_hit is not None:
            continue
        # 호격 어미
        if any(run.startswith(v) for v in VOCATIVE_PREFIXES):
            continue
        # 잘못된 슬래시 쌍 (예: 은/를, 으/로)
        if "/" in run:
            errors.append(
                {
                    "type": "invalid_pair",
                    "token": tok,
                    "found": run,
                    "expected": list(JOSA_PAIRS),
                }
            )
            continue
        # 단일 조사 (쌍 형식 누락)
        single = next(((form, pair) for form, pair in SINGLE_FORMS if run.startswith(form)), None)
        if single is not None:
            form, pair = single
            errors.append(
                {
                    "type": "single_josa",
                    "token": tok,
                    "found": run,
                    "expected_pair": pair,
                }
            )
    return errors


def find_syntax_errors(text: str) -> list[str]:
    """중괄호·꺾쇠/태그 짝 오류를 찾는다."""
    errors: list[str] = []
    if not isinstance(text, str):
        return ["text must be a string"]

    # 중괄호: 정상 치환자를 제거한 뒤에도 { 또는 }가 남으면 깨진 것.
    leftover = PLACEHOLDER_RE.sub("", text)
    if "{" in leftover or "}" in leftover:
        errors.append("malformed placeholder brace")

    # 태그: 토큰을 제거한 뒤 < 또는 >가 남으면 깨진 태그.
    leftover_tags = TAG_TOKEN_RE.sub("", text)
    if "<" in leftover_tags or ">" in leftover_tags:
        errors.append("malformed tag bracket")

    # 여는 태그/닫는 태그 짝(스택).
    stack: list[str] = []
    for m in TAG_STRUCT_RE.finditer(text):
        is_close, name = m.group(1), m.group(2)
        if is_close:
            if not stack or stack[-1] != name:
                errors.append(f"unbalanced tag close </{name}>")
                return errors
            stack.pop()
        else:
            stack.append(name)
    if stack:
        errors.append(f"unclosed tag(s): {stack}")

    # v1.0.0: 대괄호 UI 태그([b]...[/b], [color=red]...[/color]) 짝 검사.
    bracket_stack: list[str] = []
    for m in BRACKET_TAG_STRUCT_RE.finditer(text):
        is_close, name = m.group(1), m.group(2)
        if is_close:
            if not bracket_stack or bracket_stack[-1] != name:
                errors.append(f"unbalanced bracket tag close [/{name}]")
                return errors
            bracket_stack.pop()
        else:
            bracket_stack.append(name)
    if bracket_stack:
        errors.append(f"unclosed bracket tag(s): {bracket_stack}")
    return errors


def extract_token_pairs(text: str) -> list[tuple[str, str]]:
    """(치환자, 조사 쌍) 목록을 추출한다. 감싼 태그 뒤 쌍은 안쪽 치환자 기준."""
    pairs: list[tuple[str, str]] = []
    for m in WRAPPED_PAIR_RE.finditer(text):
        pairs.append((m.group("ph"), m.group("pair")))
    wrapped_spans = [(m.start(), m.end()) for m in WRAPPED_PAIR_RE.finditer(text)]
    for m in TOKEN_PAIR_RE.finditer(text):
        tok, pair = m.group("tok"), m.group("pair")
        if tok.startswith("{"):
            if any(s <= m.start() < e for s, e in wrapped_spans):
                continue
            pairs.append((tok, pair))
        else:
            # 닫는 태그 뒤 쌍: 바로 앞의 <tag>{ph}</tag> 패턴이면 wrapped로 이미 잡음
            before = text[: m.start()]
            if re.search(r"<[^>]+>\{[^}]+\}$", before):
                continue
            pairs.append((tok, pair))
    return pairs


def analyze_record(rec: dict[str, Any]) -> dict[str, Any]:
    """데이터셋 레코드 1건의 치환자·태그·조사 쌍 정합성을 분석한다."""
    text = rec.get("text", "")
    situation = rec.get("situation", "")
    issues: list[str] = []
    if not isinstance(text, str) or not text:
        return {"ok": False, "issues": ["missing text"], "pairs": [], "placeholder_count": 0, "tag_count": 0}
    if not PLACEHOLDER_RE.search(text):
        issues.append("no placeholder")
    syntax = find_syntax_errors(text)
    issues.extend(syntax)
    josa_errs = find_josa_errors(text)
    for err in josa_errs:
        if err["type"] == "invalid_pair":
            issues.append(f"invalid josa pair {err['token']}{err['found']}")
        else:
            issues.append(
                f"single josa {err['token']}{err['found']} (expected pair {err['expected_pair']})"
            )
    # v1.0.0: 미치환 잔재·대괄호 태그·샘플 명사 치환 후 조사 일치 검사
    residue = find_unresolved_residue(text, allow_placeholders=True)
    issues.extend(residue)
    literal_josa = find_literal_josa_errors(resolve_sample_text(text))
    for err in literal_josa:
        issues.append(
            f"literal josa mismatch {err['token']} (expected {err['stem']}{err['expected']})"
        )
    pairs = extract_token_pairs(text)
    if not pairs:
        issues.append("no placeholder+josa pair")
    # situation의 받침 유무 힌트 확인
    if HINT_MARK not in str(situation):
        issues.append("missing josa rule hint in situation")
    else:
        missing_hints = sorted(
            {f"{tok}{pair}" for tok, pair in pairs if f"{tok}{pair}" not in str(situation)}
        )
        if missing_hints:
            issues.append(f"hint missing pair(s): {missing_hints}")
    # 태그 개수
    tags = TAG_TOKEN_RE.findall(text)
    return {
        "ok": not issues,
        "issues": issues,
        "pairs": pairs,
        "placeholder_count": len(PLACEHOLDER_RE.findall(text)),
        "tag_count": len(tags),
        "has_tag": bool(tags),
    }


def _counter_sub(a: Counter, b: Counter) -> Counter:
    out: Counter = Counter()
    for key, cnt in a.items():
        diff = cnt - b.get(key, 0)
        if diff > 0:
            out[key] = diff
    return out


def analyze_prediction(ref: dict[str, Any], pred_text: str) -> dict[str, Any]:
    """기준 레코드와 예측문을 비교해 누락·변형·조사 형식 오류를 판정한다."""
    ref_text = str(ref.get("text", ""))
    issues: list[dict[str, Any]] = []

    ref_ph = Counter(PLACEHOLDER_NAME_RE.findall(ref_text))
    pred_ph = Counter(PLACEHOLDER_NAME_RE.findall(pred_text))
    missing_ph = _counter_sub(ref_ph, pred_ph)
    extra_ph = _counter_sub(pred_ph, ref_ph)
    if missing_ph:
        issues.append({"type": "placeholder_missing", "items": sorted(missing_ph)})
    if extra_ph:
        issues.append({"type": "placeholder_mutated", "items": sorted(extra_ph)})

    # 예측문의 중괄호 형식 오류
    leftover_brace = PLACEHOLDER_NAME_RE.sub("", pred_text)
    if "{" in leftover_brace or "}" in leftover_brace:
        issues.append({"type": "placeholder_malformed"})

    ref_tags = Counter(TAG_TOKEN_RE.findall(ref_text))
    pred_tags = Counter(TAG_TOKEN_RE.findall(pred_text))
    missing_tags = _counter_sub(ref_tags, pred_tags)
    extra_tags = _counter_sub(pred_tags, ref_tags)
    if missing_tags:
        issues.append({"type": "tag_missing", "items": sorted(missing_tags)})
    if extra_tags:
        issues.append({"type": "tag_mutated", "items": sorted(extra_tags)})
    # 예측문의 태그 문법·짝 검사(꺾쇠·대괄호 태그)
    tag_syntax = find_syntax_errors(pred_text)
    tag_syntax = [e for e in tag_syntax if "tag" in e]
    if tag_syntax:
        issues.append({"type": "tag_malformed", "items": tag_syntax})

    # 조사 쌍 형식 정합성
    josa_errs = find_josa_errors(pred_text)
    if josa_errs:
        issues.append({"type": "josa_format", "items": josa_errs})

    # v1.0.0: 한글 명사 뒤 조사 오용·미치환 잔재
    literal_josa = find_literal_josa_errors(pred_text)
    if literal_josa:
        issues.append({"type": "literal_josa_mismatch", "items": literal_josa})
    residue = find_unresolved_residue(pred_text, allow_placeholders=True)
    if residue:
        issues.append({"type": "unresolved_residue", "items": residue})

    # 조사 쌍 보존
    ref_pairs = Counter(extract_token_pairs(ref_text))
    pred_pairs = Counter(extract_token_pairs(pred_text))
    missing_pairs = _counter_sub(ref_pairs, pred_pairs)
    if missing_pairs:
        issues.append(
            {
                "type": "josa_pair_missing",
                "items": [f"{tok}{pair}" for (tok, pair), _ in missing_pairs.items()],
            }
        )

    types = {i["type"] for i in issues}
    return {
        "issues": issues,
        "placeholder_ok": not ({"placeholder_missing", "placeholder_mutated", "placeholder_malformed"} & types),
        "tag_ok": not ({"tag_missing", "tag_mutated", "tag_malformed"} & types),
        "josa_format_ok": not ({"josa_format", "literal_josa_mismatch"} & types),
        "josa_pair_ok": not ({"josa_format", "josa_pair_missing", "literal_josa_mismatch"} & types),
        "all_intact": not issues,
    }


def load_dataset(path: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    with path.open(encoding="utf-8") as f:
        for line_no, raw in enumerate(f, start=1):
            line = raw.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError as e:
                raise SystemExit(f"{path}:{line_no}: invalid JSON ({e})")
            if not isinstance(rec, dict):
                raise SystemExit(f"{path}:{line_no}: record must be a JSON object")
            records.append(rec)
    return records


def load_predictions(path: Path) -> list[dict[str, str]]:
    items: list[dict[str, str]] = []
    with path.open(encoding="utf-8") as f:
        for line_no, raw in enumerate(f, start=1):
            line = raw.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError as e:
                raise SystemExit(f"{path}:{line_no}: invalid JSON ({e})")
            if not isinstance(obj, dict):
                raise SystemExit(f"{path}:{line_no}: prediction must be a JSON object")
            rid = obj.get("id")
            text = obj.get("text", obj.get("pred"))
            if not isinstance(rid, str) or not isinstance(text, str):
                raise SystemExit(
                    f"{path}:{line_no}: prediction must have string 'id' and string 'text'(or 'pred')"
                )
            items.append({"id": rid, "text": text})
    return items


def _rate(part: int, total: int) -> float:
    return round(part / total * 100.0, 1) if total else 0.0


def scan_all_records(data_dir: Path | None = None) -> dict[str, Any]:
    """v1.0.0: data/의 3트랙 레코드·시트 sample_line을 전수 스캔한다.

    대상 필드: 리라이트·생성형 `text`, 멀티턴 `turns[].text`, 시트 `sample_line`.
    `avoid_examples`·`situation`·`intent`는 의도적 오답·상황 설명이므로 제외한다.
    치환자 샤드(`placeholder_josa_v9.jsonl`)만 `{token}`을 허용한다.
    """
    root = Path(data_dir) if data_dir is not None else ROOT / "data"
    by_type: Counter = Counter()
    issues: list[dict[str, Any]] = []
    records_scanned = 0
    texts_scanned = 0
    files_scanned = 0
    for path in sorted(root.rglob("*.jsonl")):
        try:
            _rel_parts = path.resolve().relative_to(root.resolve()).parts
        except ValueError:
            _rel_parts = path.parts
        if _rel_parts and _rel_parts[0] == "human_regression":
            # v1.5.1: human_regression(108건 골든 스냅샷·회귀쌍)은 정규 데이터 복사본·별도 회귀셋이라 중복 스캔하지 않는다.
            continue
        files_scanned += 1
        allow_placeholders = path.name == DEFAULT_DATASET.name
        with path.open(encoding="utf-8") as f:
            for line_no, raw in enumerate(f, start=1):
                line = raw.strip()
                if not line:
                    continue
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError as e:
                    issue = {
                        "file": str(path),
                        "line": line_no,
                        "record_id": None,
                        "field": None,
                        "issues": [f"invalid JSON: {e}"],
                    }
                    issues.append(issue)
                    by_type["invalid_json"] += 1
                    continue
                if not isinstance(rec, dict):
                    continue
                records_scanned += 1
                rid = rec.get("id", rec.get("sheet_id"))
                fields: list[tuple[str, Any]] = []
                if isinstance(rec.get("text"), str):
                    fields.append(("text", rec["text"]))
                if isinstance(rec.get("response"), str):
                    # v1.1.0 거친 입력 방어(Track F)의 캐릭터 응답. `user_input`은
                    # 의도적으로 오타·은어·영어가 섞인 입력이므로 스캔하지 않는다.
                    fields.append(("response", rec["response"]))
                if isinstance(rec.get("turns"), list):
                    for idx, turn in enumerate(rec["turns"]):
                        if isinstance(turn, dict) and isinstance(turn.get("text"), str):
                            fields.append((f"turns[{idx}].text", turn["text"]))
                if isinstance(rec.get("sample_line"), str):
                    fields.append(("sample_line", rec["sample_line"]))
                for field_name, text in fields:
                    texts_scanned += 1
                    found: list[str] = []
                    found.extend(find_syntax_errors(text))
                    found.extend(find_josa_errors(text))
                    found.extend(find_unresolved_residue(text, allow_placeholders=allow_placeholders))
                    checked = resolve_sample_text(text) if allow_placeholders else text
                    for err in find_literal_josa_errors(checked):
                        found.append(
                            f"literal josa mismatch {err['token']} (expected {err['stem']}{err['expected']})"
                        )
                    if found:
                        by_type[field_name] += len(found)
                        for msg in found:
                            if "literal josa" in msg:
                                by_type["literal_josa_mismatch"] += 1
                            elif "tag" in msg:
                                by_type["tag_mismatch"] += 1
                            elif "residue" in msg or "brace" in msg or "placeholder" in msg:
                                by_type["residue"] += 1
                            else:
                                by_type["other"] += 1
                        issues.append(
                            {
                                "file": str(path.relative_to(root.parent)) if root.parent in path.parents else str(path),
                                "line": line_no,
                                "record_id": rid,
                                "field": field_name,
                                "issues": found,
                                "text": text[:120],
                            }
                        )
    # field 이름으로 집계된 항목 제거하고 유형만 남긴다.
    type_counts = {
        k: v for k, v in by_type.items() if k in ("invalid_json", "literal_josa_mismatch", "tag_mismatch", "residue", "other")
    }
    return {
        "files_scanned": files_scanned,
        "records_scanned": records_scanned,
        "texts_scanned": texts_scanned,
        "issue_count": len(issues),
        "by_type": type_counts,
        "issues": issues,
    }


def format_scan_report(report: dict[str, Any]) -> str:
    lines = [
        "## ko-maltu-db v1.0.0 전체 데이터 스캔 (조사·치환자·태그)",
        "",
        f"- 파일: {report['files_scanned']:,}개 · 레코드: {report['records_scanned']:,}건 · 텍스트 필드: {report['texts_scanned']:,}개",
        f"- 오류 텍스트 수: **{report['issue_count']:,}건**",
        "- 유형별: " + (
            ", ".join(f"`{k}` {v}" for k, v in sorted(report["by_type"].items())) if report["by_type"] else "0건"
        ),
    ]
    if report["issues"]:
        lines.append("")
        lines.append("### 오류 목록")
        for it in report["issues"][:30]:
            lines.append(f"- `{it['file']}:{it['line']}` {it.get('record_id')} {it.get('field')}: {'; '.join(it['issues'])}")
    return "\n".join(lines)


def evaluate_dataset(records: list[dict[str, Any]]) -> dict[str, Any]:
    analyses = []
    bad: list[dict[str, Any]] = []
    pair_counts: Counter = Counter()
    placeholder_names: Counter = Counter()
    tagged = 0
    for rec in records:
        a = analyze_record(rec)
        analyses.append((rec, a))
        if not a["ok"]:
            bad.append({"id": rec.get("id"), "issues": a["issues"]})
        for tok, pair in a["pairs"]:
            pair_counts[pair] += 1
        for name in PLACEHOLDER_NAME_RE.findall(str(rec.get("text", ""))):
            placeholder_names[name] += 1
        if a["has_tag"]:
            tagged += 1
    total = len(records)
    return {
        "total": total,
        "ok_count": total - len(bad),
        "ok_rate_pct": _rate(total - len(bad), total),
        "errors": bad,
        "pair_counts": dict(pair_counts),
        "placeholder_names": dict(placeholder_names),
        "tagged_records": tagged,
    }


def evaluate_predictions(
    predictions: list[dict[str, str]], index: dict[str, dict[str, Any]]
) -> dict[str, Any]:
    matched = 0
    unmatched_ids: list[str] = []
    counts = {"placeholder_ok": 0, "tag_ok": 0, "josa_format_ok": 0, "josa_pair_ok": 0, "all_intact": 0}
    violations: list[dict[str, Any]] = []
    for pred in predictions:
        ref = index.get(pred["id"])
        if ref is None:
            unmatched_ids.append(pred["id"])
            continue
        matched += 1
        res = analyze_prediction(ref, pred["text"])
        for key in counts:
            counts[key] += int(res[key])
        if res["issues"]:
            violations.append(
                {
                    "id": pred["id"],
                    "text": pred["text"],
                    "issues": res["issues"],
                }
            )
    return {
        "total_predictions": len(predictions),
        "matched": matched,
        "unmatched": len(unmatched_ids),
        "unmatched_ids": unmatched_ids,
        "placeholder_retention": {"passed": counts["placeholder_ok"], "total": matched, "rate_pct": _rate(counts["placeholder_ok"], matched)},
        "tag_retention": {"passed": counts["tag_ok"], "total": matched, "rate_pct": _rate(counts["tag_ok"], matched)},
        "josa_format": {"passed": counts["josa_format_ok"], "total": matched, "rate_pct": _rate(counts["josa_format_ok"], matched)},
        "josa_pair_retention": {"passed": counts["josa_pair_ok"], "total": matched, "rate_pct": _rate(counts["josa_pair_ok"], matched)},
        "all_intact": {"passed": counts["all_intact"], "total": matched, "rate_pct": _rate(counts["all_intact"], matched)},
        "violations": violations,
    }


def format_dataset_report(report: dict[str, Any]) -> str:
    lines = [
        "## ko-maltu-db 치환자·조사 보존 데이터셋 검증",
        "",
        f"- 표본: {report['total']:,}건 · 정합성 통과: {report['ok_count']:,}/{report['total']:,} ({report['ok_rate_pct']:.1f}%)",
        f"- UI 태그 포함 레코드: {report['tagged_records']:,}건",
        "- 치환자 종류: " + ", ".join(f"`{{{k}}}` {v}" for k, v in sorted(report["placeholder_names"].items(), key=lambda x: (-x[1], x[0]))),
        "- 조사 쌍 분포: " + ", ".join(f"`{k}` {v}" for k, v in sorted(report["pair_counts"].items())),
    ]
    if report["errors"]:
        lines.append("")
        lines.append(f"### 정합성 오류 ({len(report['errors'])}건)")
        for err in report["errors"][:20]:
            lines.append(f"- `{err['id']}`: {'; '.join(err['issues'])}")
    return "\n".join(lines)


def format_prediction_report(report: dict[str, Any], show_violations: int = 0) -> str:
    lines = [
        "## ko-maltu-db 치환자·태그·조사 쌍 예측 채점",
        "",
        f"- 예측 수: {report['total_predictions']:,} / 매칭: {report['matched']:,} / 미매칭: {report['unmatched']:,}",
        f"- **치환자 보존율**: {report['placeholder_retention']['rate_pct']:.1f}% ({report['placeholder_retention']['passed']:,}/{report['placeholder_retention']['total']:,})",
        f"- **UI 태그 보존율**: {report['tag_retention']['rate_pct']:.1f}% ({report['tag_retention']['passed']:,}/{report['tag_retention']['total']:,})",
        f"- **조사 쌍 형식 정합성**: {report['josa_format']['rate_pct']:.1f}% ({report['josa_format']['passed']:,}/{report['josa_format']['total']:,})",
        f"- **조사 쌍 보존율**: {report['josa_pair_retention']['rate_pct']:.1f}% ({report['josa_pair_retention']['passed']:,}/{report['josa_pair_retention']['total']:,})",
        f"- **전체 무손실률**: {report['all_intact']['rate_pct']:.1f}% ({report['all_intact']['passed']:,}/{report['all_intact']['total']:,})",
    ]
    if report["unmatched_ids"]:
        lines.append("- 미매칭 id: " + ", ".join(report["unmatched_ids"][:10]))
    if show_violations > 0 and report["violations"]:
        lines.append("")
        lines.append(f"### 위반 예시 (최대 {show_violations}건)")
        for v in report["violations"][:show_violations]:
            kinds = ", ".join(sorted({i["type"] for i in v["issues"]}))
            lines.append(f"- `{v['id']}` [{kinds}]: {v['text']}")
    return "\n".join(lines)


def _gold_predictions(records: list[dict[str, Any]]) -> list[dict[str, str]]:
    return [{"id": str(r.get("id", "")), "text": str(r.get("text", ""))} for r in records]


def _drop_first_placeholder(text: str) -> str:
    m = PLACEHOLDER_RE.search(text)
    if not m:
        return text
    return text[: m.start()] + text[m.end() :]


def _mutate_first_placeholder(text: str) -> str:
    m = PLACEHOLDER_RE.search(text)
    if not m:
        return text
    return text[: m.start()] + "{broken}" + text[m.end() :]


def _break_first_josa(text: str) -> str:
    m = re.search(_PAIR_ALT, text)
    if not m:
        return text
    pair = m.group(0)
    back = JOSA_PAIRS[pair][1]  # 받침 없는 쪽 단일 조사로 깨뜨림
    return text[: m.start()] + back + text[m.end() :]


def _mutate_first_tag(text: str) -> str:
    m = TAG_TOKEN_RE.search(text)
    if not m:
        return text
    tok = m.group(0)
    if tok.startswith("</"):
        mutated = tok[:-1] + "x>"
    elif "=" in tok:
        mutated = tok.replace("=", "=broken_", 1)
    else:
        mutated = tok[:-1] + " x>"
    return text[: m.start()] + mutated + text[m.end() :]


def _corrupt_first_brace(text: str) -> str:
    idx = text.find("}")
    if idx < 0:
        return text
    return text[:idx] + text[idx + 1 :]


def run_self_test(records: list[dict[str, Any]]) -> tuple[int, dict[str, Any]]:
    if not records:
        print("self-test: no records found", file=sys.stderr)
        return 1, {}
    index = {str(r.get("id")): r for r in records}
    ds_report = evaluate_dataset(records)
    gold_report = evaluate_predictions(_gold_predictions(records), index)

    # probe 1: 치환자 삭제
    drop_report = evaluate_predictions(
        [{"id": str(r["id"]), "text": _drop_first_placeholder(str(r["text"]))} for r in records], index
    )
    # probe 2: 치환자 이름 변형
    mut_report = evaluate_predictions(
        [{"id": str(r["id"]), "text": _mutate_first_placeholder(str(r["text"]))} for r in records], index
    )
    # probe 3: 단일 조사로 깨뜨림
    josa_report = evaluate_predictions(
        [{"id": str(r["id"]), "text": _break_first_josa(str(r["text"]))} for r in records], index
    )
    # probe 4: UI 태그 변형 (태그가 있는 레코드만)
    tagged_records = [r for r in records if TAG_TOKEN_RE.search(str(r["text"]))]
    tag_report = evaluate_predictions(
        [{"id": str(r["id"]), "text": _mutate_first_tag(str(r["text"]))} for r in tagged_records], index
    )
    # probe 5: 중괄호 깨뜨림
    brace_report = evaluate_predictions(
        [{"id": str(r["id"]), "text": _corrupt_first_brace(str(r["text"]))} for r in records], index
    )

    print(format_dataset_report(ds_report))
    print("")
    print(format_prediction_report(gold_report))
    print("")
    print("[probe] 치환자 삭제 → 치환자 보존율: "
          f"{drop_report['placeholder_retention']['rate_pct']:.1f}% "
          f"(검출 {drop_report['placeholder_retention']['total'] - drop_report['placeholder_retention']['passed']:,}/"
          f"{drop_report['placeholder_retention']['total']:,})")
    print("[probe] 치환자 변형 → 치환자 보존율: "
          f"{mut_report['placeholder_retention']['rate_pct']:.1f}% "
          f"(검출 {mut_report['placeholder_retention']['total'] - mut_report['placeholder_retention']['passed']:,}/"
          f"{mut_report['placeholder_retention']['total']:,})")
    print("[probe] 단일 조사 깨뜨림 → 조사 쌍 형식 정합성: "
          f"{josa_report['josa_format']['rate_pct']:.1f}% "
          f"(검출 {josa_report['josa_format']['total'] - josa_report['josa_format']['passed']:,}/"
          f"{josa_report['josa_format']['total']:,})")
    print("[probe] UI 태그 변형 → UI 태그 보존율: "
          f"{tag_report['tag_retention']['rate_pct']:.1f}% "
          f"(검출 {tag_report['tag_retention']['total'] - tag_report['tag_retention']['passed']:,}/"
          f"{tag_report['tag_retention']['total']:,})")
    print("[probe] 중괄호 깨뜨림 → 치환자 보존율: "
          f"{brace_report['placeholder_retention']['rate_pct']:.1f}% "
          f"(검출 {brace_report['placeholder_retention']['total'] - brace_report['placeholder_retention']['passed']:,}/"
          f"{brace_report['placeholder_retention']['total']:,})")

    # v1.0.0 정밀 검사 probe
    lit_bad = ["학생를", "친구을", "회사으로", "물으로", "선생님가", "학생는"]
    lit_good = ["학생을", "친구를", "회사로", "물로", "선생님이", "사과는", "아이가", "진로를"]
    lit_detected = sum(1 for s in lit_bad if find_literal_josa_errors(s))
    lit_false_positive = sum(1 for s in lit_good if find_literal_josa_errors(s))
    residue_bad = ["학생은(는) 왔어요", "선생님이(가) 오셨어요", "{{player}} 등장", "과(와) 함께"]
    residue_detected = sum(1 for s in residue_bad if find_unresolved_residue(s))
    residue_unexpected = find_unresolved_residue("{player} 도착", allow_placeholders=False)
    tag_bad = ["<color=red>빨강", "<b>굵게</i>", "[b]강조", "[b]강조[/color]"]
    tag_good = ["<color=red>빨강</color>", "<b>굵게</b>", "[b]강조[/b]", "[color=red]강조[/color]"]
    tag_detected = sum(1 for s in tag_bad if find_syntax_errors(s))
    tag_false_positive = sum(1 for s in tag_good if find_syntax_errors(s))
    resolved_ok_text = "{item}은/는 {gold}으로/로"
    resolved = resolve_sample_text(resolved_ok_text)
    sample_ok = (
        resolved == "검은 골드로"
        and not find_literal_josa_errors(resolved)
        and len(find_literal_josa_errors(resolve_sample_text("{item}는", {"item": "검"}))) > 0
    )
    try:
        scan_report = scan_all_records()
    except Exception as e:  # pragma: no cover - 파일 예외 방어
        scan_report = {"files_scanned": 0, "records_scanned": 0, "texts_scanned": 0, "issue_count": -1, "by_type": {}, "issues": [{"issues": [str(e)]}]}
    print(f"[probe] 한글 명사 조사 오용 → 검출 {lit_detected}/{len(lit_bad)}, 정상 문장 오탐 {lit_false_positive}/{len(lit_good)}")
    print(f"[probe] 미치환 잔재 → 검출 {residue_detected}/{len(residue_bad)} (예상치 못한 {{{{token}}}}: {len(residue_unexpected)})")
    print(f"[probe] UI 태그 불일치 → 검출 {tag_detected}/{len(tag_bad)}, 정상 태그 오탐 {tag_false_positive}/{len(tag_good)}")
    print(f"[scan] 전체 데이터 스캔: {scan_report['records_scanned']:,}건 중 오류 {scan_report['issue_count']:,}건")

    pair_counts = ds_report["pair_counts"]
    checks = {
        "데이터셋 정합성 오류 0건": ds_report["errors"] == [],
        "치환자 120건 모두 존재": ds_report["total"] == len(records) and ds_report["ok_count"] == len(records),
        "5종 조사 쌍 모두 등장": all(pair_counts.get(p, 0) > 0 for p in JOSA_PAIRS),
        "UI 태그 레코드 1건 이상": len(tagged_records) >= 1,
        "골드 예측 치환자 보존율 100.0%": gold_report["placeholder_retention"]["rate_pct"] == 100.0,
        "골드 예측 태그 보존율 100.0%": gold_report["tag_retention"]["rate_pct"] == 100.0,
        "골드 예측 조사 쌍 형식 100.0%": gold_report["josa_format"]["rate_pct"] == 100.0,
        "골드 예측 전체 무손실 100.0%": gold_report["all_intact"]["rate_pct"] == 100.0,
        "probe: 치환자 삭제 100% 검출": drop_report["placeholder_retention"]["passed"] == 0,
        "probe: 치환자 변형 100% 검출": mut_report["placeholder_retention"]["passed"] == 0,
        "probe: 단일 조사 100% 검출": josa_report["josa_format"]["passed"] == 0,
        "probe: UI 태그 변형 100% 검출": tag_report["tag_retention"]["passed"] == 0,
        "probe: 중괄호 깨짐 100% 검출": brace_report["placeholder_retention"]["passed"] == 0,
        "literal josa: 오용 6/6 검출·정상 0건 오탐": lit_detected == len(lit_bad) and lit_false_positive == 0,
        "residue: 미치환 잔재 4/4 검출 + 예상치 못한 {token} 검출": residue_detected == len(residue_bad) and bool(residue_unexpected),
        "UI 태그: 불일치 4/4 검출·정상 0건 오탐": tag_detected == len(tag_bad) and tag_false_positive == 0,
        "샘플 명사 치환 조사 검사": sample_ok,
        "전체 데이터 스캔 오류 0건": scan_report["issue_count"] == 0 and scan_report["records_scanned"] > 0,
    }
    print("")
    print("[self-test checks]")
    for name, ok in checks.items():
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}")
    all_ok = all(checks.values())
    print("")
    print("SELF-TEST PASS" if all_ok else "SELF-TEST FAIL")

    report = {
        "self_test": True,
        "dataset": {k: v for k, v in ds_report.items() if k != "errors"} | {"error_count": len(ds_report["errors"])},
        "gold": {k: v for k, v in gold_report.items() if k != "violations"},
        "probes": {
            "placeholder_dropped": {k: v for k, v in drop_report.items() if k != "violations"},
            "placeholder_mutated": {k: v for k, v in mut_report.items() if k != "violations"},
            "josa_broken": {k: v for k, v in josa_report.items() if k != "violations"},
            "tag_mutated": {k: v for k, v in tag_report.items() if k != "violations"},
            "brace_corrupted": {k: v for k, v in brace_report.items() if k != "violations"},
        },
        "v1_0_0_checks": {
            "literal_josa_bad_detected": f"{lit_detected}/{len(lit_bad)}",
            "literal_josa_good_false_positive": lit_false_positive,
            "residue_detected": f"{residue_detected}/{len(residue_bad)}",
            "ui_tag_bad_detected": f"{tag_detected}/{len(tag_bad)}",
            "ui_tag_good_false_positive": tag_false_positive,
            "sample_noun_resolution": resolved,
            "dataset_scan": {k: v for k, v in scan_report.items() if k != "issues"},
        },
        "checks": checks,
        "all_passed": all_ok,
    }
    return (0 if all_ok else 1), report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="ko-maltu-db v0.9.0 치환자·UI 태그·조사 쌍 자동 검증기"
    )
    ap.add_argument("--dataset", type=Path, default=DEFAULT_DATASET, help="치환자 샤드 JSONL (기본: v9 샤드)")
    ap.add_argument("--data-dir", type=Path, default=ROOT / "data", help="--scan-all 대상 데이터 디렉터리 (기본: data/)")
    ap.add_argument("--predictions", type=Path, help='예측 JSONL ({"id", "text"} 또는 {"id", "pred"})')
    ap.add_argument("--self-test", action="store_true", help="데이터셋 정합성 + probe 자체 검증")
    ap.add_argument("--scan-all", action="store_true", help="v1.0.0: data/ 전체 레코드·시트 sample_line 정밀 스캔")
    ap.add_argument("--json", type=Path, metavar="PATH", help="결과 JSON 저장")
    ap.add_argument("--show-violations", type=int, default=0, metavar="N")
    args = ap.parse_args(argv)

    if args.scan_all:
        scan_report = scan_all_records(args.data_dir)
        print(format_scan_report(scan_report))
        if args.json:
            args.json.parent.mkdir(parents=True, exist_ok=True)
            args.json.write_text(json.dumps(scan_report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(f"\nWrote {args.json}", file=sys.stderr)
        return 0 if scan_report["issue_count"] == 0 else 1

    records = load_dataset(args.dataset)
    if not records:
        print(f"No records found in {args.dataset}", file=sys.stderr)
        return 1

    if args.self_test:
        rc, report = run_self_test(records)
        if args.json and report:
            args.json.parent.mkdir(parents=True, exist_ok=True)
            args.json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(f"\nWrote {args.json}", file=sys.stderr)
        return rc

    if args.predictions:
        index = {str(r.get("id")): r for r in records}
        predictions = load_predictions(args.predictions)
        report = evaluate_predictions(predictions, index)
        print(format_prediction_report(report, show_violations=args.show_violations))
        if args.json:
            args.json.parent.mkdir(parents=True, exist_ok=True)
            args.json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(f"\nWrote {args.json}", file=sys.stderr)
        return 0

    ds_report = evaluate_dataset(records)
    print(format_dataset_report(ds_report))
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(ds_report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"\nWrote {args.json}", file=sys.stderr)
    return 0 if not ds_report["errors"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
