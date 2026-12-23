#!/usr/bin/env python3
"""ko-maltu-db 캐릭터 시트(v0.7.0) 공용 라이브러리 (표준 라이브러리만 사용).

`data/sheets/`의 가상 캐릭터 시트 100종(80 train / 20 eval_unseen)을 읽고,
시트 렌더링(text/json), 레코드→시트 결정적 배정, 시트 규칙 위반 분석을 제공한다.
`validate.py`, `export_sft.py`, `export_dpo.py`, `eval_sheet.py`가 함께 사용한다.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
SHEETS_DIRNAME = "sheets"
SHEET_FILE_TRAIN = "virtual_sheets_train.jsonl"
SHEET_FILE_EVAL = "virtual_sheets_eval_unseen.jsonl"
SHEET_FILES: dict[str, str] = {
    "train": SHEET_FILE_TRAIN,
    "eval_unseen": SHEET_FILE_EVAL,
}
SHEET_SPLITS: tuple[str, ...] = ("train", "eval_unseen")

# 36종 말투 (schema/maltu.schema.json · taxonomy.md와 동일 순서)
STYLES: tuple[str, ...] = (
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
    "historical_king",
    "historical_scholar",
    "chuuni_dramatic",
    "sports_caster",
    "developer_slang",
    "office_meme",
)

WORLDVIEWS: tuple[str, ...] = (
    "현대 일상",
    "판타지",
    "사극",
    "SF",
    "학원",
    "오피스",
    "시장·골목",
    "레트로",
)

# 시트 `taboo_words` 중 현대 슬랭으로 분류되는 단어 목록.
# (export_dpo.py의 `modern_slang` 합성 오답과 eval_sheet.py의 슬랭 검출에 사용)
MODERN_SLANG_LEXICON: frozenset[str] = frozenset(
    {
        "레전드",
        "갓생",
        "킹받다",
        "어쩔",
        "인정",
        "찐",
        "힙",
        "대박",
        "미쳤다",
        "ㅋㅋ",
        "ㅇㅈ",
        "쩐다",
        "댕댕이",
        "억텐",
        "오글",
    }
)

_SENTENCE_SPLIT_RE = re.compile(r"[.!?…]+")
_TRAILING_QUOTES = " \t\n\"'“”‘’()[]"


def load_sheets(
    data_dir: Path = DATA_DIR, split: str = "all"
) -> list[dict[str, Any]]:
    """data/sheets/ 에서 캐릭터 시트를 읽어 sheet_id 순으로 돌려준다.

    split: "train" | "eval_unseen" | "all"
    """
    sheets_dir = Path(data_dir) / SHEETS_DIRNAME
    if split == "all":
        names = [SHEET_FILE_TRAIN, SHEET_FILE_EVAL]
    elif split in SHEET_FILES:
        names = [SHEET_FILES[split]]
    else:
        raise ValueError(f"unknown sheet split: {split}")

    sheets: list[dict[str, Any]] = []
    for name in names:
        path = sheets_dir / name
        if not path.exists():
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
                if isinstance(rec, dict):
                    sheets.append(rec)
    sheets.sort(key=lambda s: str(s.get("sheet_id", "")))
    return sheets


def sheet_index(sheets: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {str(s["sheet_id"]): s for s in sheets if isinstance(s.get("sheet_id"), str)}


def sheets_by_style(sheets: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    out: dict[str, list[dict[str, Any]]] = {}
    for sheet in sheets:
        style = sheet.get("style")
        if isinstance(style, str):
            out.setdefault(style, []).append(sheet)
    for style in out:
        out[style].sort(key=lambda s: str(s.get("sheet_id", "")))
    return out


def record_style_for_sheet(track: str, rec: dict[str, Any]) -> str | None:
    """레코드에 배정할 시트의 style을 정한다.

    - rewrite / generative: 레코드의 `style`
    - multiturn: 첫 번째 응답자(B) 턴의 `style` (없으면 첫 턴 style)
    """
    if track == "multiturn":
        turns = rec.get("turns")
        if isinstance(turns, list):
            for turn in turns:
                if isinstance(turn, dict) and turn.get("speaker") == "B" and isinstance(turn.get("style"), str):
                    return turn["style"]
            for turn in turns:
                if isinstance(turn, dict) and isinstance(turn.get("style"), str):
                    return turn["style"]
        return None
    style = rec.get("style")
    return style if isinstance(style, str) else None


def assign_sheet_for_record(
    rec: dict[str, Any],
    track: str,
    sheets: list[dict[str, Any]],
) -> dict[str, Any] | None:
    """레코드를 같은 style의 시트 중 하나에 결정적으로 배정한다.

    레코드 id(rewrite/generative는 `id`, multiturn은 `id`)의 SHA-1 해시를
    그 style의 시트 수로 나눈 나머지로 고른다. 데이터 순서와 무관하게 항상 같은
    시트가 배정되어 SFT·DPO·평가가 같은 스플릿으로 나뉜다.
    """
    style = record_style_for_sheet(track, rec)
    if style is None:
        return None
    candidates = [s for s in sheets if s.get("style") == style]
    if not candidates:
        return None
    candidates.sort(key=lambda s: str(s.get("sheet_id", "")))
    rec_id = rec.get("id")
    if not isinstance(rec_id, str):
        rec_id = json.dumps(rec, ensure_ascii=False, sort_keys=True)
    digest = hashlib.sha1(rec_id.encode("utf-8")).hexdigest()
    idx = int(digest, 16) % len(candidates)
    return candidates[idx]


def render_sheet_text(sheet: dict[str, Any]) -> str:
    """시트를 사람이 읽기 좋은 구조화 텍스트 프롬프트로 렌더링한다."""
    rules = sheet.get("addressing_rules", {})
    forbidden = ", ".join(str(x) for x in rules.get("forbidden_terms", []))
    lines = [
        f"[캐릭터 시트 {sheet.get('sheet_id', '')}]",
        f"이름: {sheet.get('name', '')}",
        f"세계관: {sheet.get('worldview', '')}",
        f"말투(style): {sheet.get('style', '')}",
        f"관계: {sheet.get('relationship', '')}",
        f"호칭: 자칭={rules.get('self_term', '')} / 대상={rules.get('target_term', '')} / 금지 호칭={forbidden}",
        "성격: " + ", ".join(str(x) for x in sheet.get("personality_traits", [])),
        "말버릇: " + ", ".join(str(x) for x in sheet.get("speech_habits", [])),
        "금기어: " + ", ".join(str(x) for x in sheet.get("taboo_words", [])),
        "허용 종결어미: " + ", ".join(str(x) for x in sheet.get("allowed_endings", [])),
        "금지 종결어미: " + ", ".join(str(x) for x in sheet.get("forbidden_endings", [])),
        f"최대 문장 길이: {sheet.get('max_sentence_chars', '')}자",
        f"예시 대사: {sheet.get('sample_line', '')}",
    ]
    return "\n".join(lines)


def render_sheet(sheet: dict[str, Any], fmt: str = "text") -> str:
    """시트를 프롬프트용 문자열로 렌더링한다. fmt: "text" | "json"."""
    if fmt == "json":
        return json.dumps(sheet, ensure_ascii=False, separators=(",", ":"))
    if fmt == "text":
        return render_sheet_text(sheet)
    raise ValueError(f"unknown sheet format: {fmt}")


def _sentence_segments(text: str) -> list[str]:
    """문장부호(. ! ? …)로 나눈 비어 있지 않은 문장 조각의 목록."""
    segs = [seg.strip(_TRAILING_QUOTES) for seg in _SENTENCE_SPLIT_RE.split(text)]
    return [seg for seg in segs if seg]


def analyze_text(sheet: dict[str, Any], text: Any) -> dict[str, Any]:
    """텍스트 1개를 시트 규칙에 비추어 자세히 분석한다."""
    t = text if isinstance(text, str) else ""
    stripped = t.strip()
    rules = sheet.get("addressing_rules", {}) if isinstance(sheet.get("addressing_rules"), dict) else {}
    self_term = str(rules.get("self_term", ""))
    target_term = str(rules.get("target_term", ""))
    forbidden_terms = [str(x) for x in rules.get("forbidden_terms", []) if isinstance(x, str)]
    taboo_words = [str(x) for x in sheet.get("taboo_words", []) if isinstance(x, str)]
    allowed_endings = [str(x) for x in sheet.get("allowed_endings", []) if isinstance(x, str)]
    forbidden_endings = [str(x) for x in sheet.get("forbidden_endings", []) if isinstance(x, str)]
    max_chars = sheet.get("max_sentence_chars")
    max_chars = max_chars if isinstance(max_chars, int) and not isinstance(max_chars, bool) else 0

    taboo_hits = [w for w in taboo_words if w and w in stripped]
    slang_hits = [w for w in taboo_hits if w in MODERN_SLANG_LEXICON]
    forbidden_term_hits = [w for w in forbidden_terms if w and w in stripped]

    segments = _sentence_segments(stripped)
    last_seg = segments[-1] if segments else ""
    allowed_matched = any(e and last_seg.endswith(e) for e in allowed_endings)
    forbidden_ending_hits = [
        e for e in forbidden_endings if e and any(seg.endswith(e) for seg in segments)
    ]
    ending_ok = allowed_matched and not forbidden_ending_hits

    valid_terms_used = [term for term in (self_term, target_term) if term and term in stripped]
    addressing_ok = (not forbidden_term_hits) and bool(valid_terms_used)

    length = len(stripped)
    over_max = bool(max_chars) and length > max_chars

    return {
        "text": stripped,
        "length": length,
        "max_sentence_chars": max_chars,
        "over_max": over_max,
        "taboo_hits": taboo_hits,
        "slang_hits": slang_hits,
        "forbidden_term_hits": forbidden_term_hits,
        "forbidden_ending_hits": forbidden_ending_hits,
        "allowed_ending_matched": allowed_matched,
        "valid_terms_used": valid_terms_used,
        "taboo_detected": bool(taboo_hits or forbidden_term_hits),
        "slang_detected": bool(slang_hits),
        "ending_ok": ending_ok,
        "addressing_ok": addressing_ok,
        "any_violation": bool(
            taboo_hits or forbidden_term_hits or forbidden_ending_hits or not allowed_matched or over_max or not addressing_ok
        ),
    }


def check_sheet_sample(sheet: dict[str, Any]) -> list[str]:
    """시트의 `sample_line`이 시트 규칙을 0건 위반으로 지키는지 검사한다."""
    sid = str(sheet.get("sheet_id", "?"))
    a = analyze_text(sheet, sheet.get("sample_line", ""))
    errors: list[str] = []
    if not isinstance(sheet.get("sample_line"), str):
        return [f"sheet {sid}: 'sample_line' missing"]
    if a["taboo_hits"]:
        errors.append(f"sheet {sid}: sample_line contains taboo_words {a['taboo_hits']}")
    if a["forbidden_term_hits"]:
        errors.append(f"sheet {sid}: sample_line contains forbidden_terms {a['forbidden_term_hits']}")
    if a["forbidden_ending_hits"]:
        errors.append(f"sheet {sid}: sample_line ends with forbidden_endings {a['forbidden_ending_hits']}")
    if not a["allowed_ending_matched"]:
        errors.append(f"sheet {sid}: sample_line does not end with any allowed_endings {sheet.get('allowed_endings')}")
    if not a["addressing_ok"]:
        errors.append(
            f"sheet {sid}: sample_line must use self_term/target_term and no forbidden_terms "
            f"(used={a['valid_terms_used']}, forbidden={a['forbidden_term_hits']})"
        )
    if a["over_max"]:
        errors.append(
            f"sheet {sid}: sample_line length {a['length']} > max_sentence_chars {a['max_sentence_chars']}"
        )
    return errors
