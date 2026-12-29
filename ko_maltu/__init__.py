"""ko-maltu: zero-dependency Python wrapper for the ko-maltu-db dataset.

Public API
----------
- `get_sheet(style_or_sheet_id)` — one-line character sheet lookup
- `list_styles()` — all 36 styles with sheet ids
- `get_fewshot_examples(style_or_sheet_id, k=3, emotion=None)` — matching examples
- `get_taboo_words(style_or_sheet_id)` — taboo / forbidden words helper
- `get_prompt_bundle(style_or_sheet_id, emotion=None, k=3)` — ready-to-paste prompt bundle
- `get_stats()` — dataset summary counts

Uses only the Python standard library. Data is read from `KO_MALTU_DATA_DIR`
if set, otherwise from the repository's `data/` directory (or `./data`).
"""

from __future__ import annotations

import json
import os
from collections import Counter
from pathlib import Path
from typing import Any, Iterable

__version__ = "1.6.0"

STYLES: tuple[str, ...] = (
    "polite_neutral", "polite_warm", "formal_deferential", "formal_soft",
    "casual_friend", "casual_playful", "casual_blunt", "casual_shy", "chat_short",
    "senior_warm", "senior_blunt", "energetic_extrovert", "dry_logical",
    "empathy_care", "witty_deadpan", "customer_support", "historical_gentle",
    "robot_concise", "elder_grandma", "elder_grandpa", "market_merchant",
    "taxi_driver", "parttime_clerk", "boss_oldschool", "teen_casual",
    "dialect_gyeongsang", "dialect_jeolla", "dialect_chungcheong",
    "dialect_gangwon", "dialect_jeju", "historical_king", "historical_scholar",
    "chuuni_dramatic", "sports_caster", "developer_slang", "office_meme",
)

EMOTION_MATRIX_KO: dict[str, str] = {
    "calm": "평온", "urgent": "다급", "cynical": "냉소", "angry": "분노", "playful": "장난",
}
_KO_TO_EN: dict[str, str] = {v: k for k, v in EMOTION_MATRIX_KO.items()}

__all__ = [
    "STYLES",
    "EMOTION_MATRIX_KO",
    "data_dir",
    "get_sheet",
    "list_styles",
    "get_fewshot_examples",
    "get_taboo_words",
    "get_avoid_examples",
    "get_prompt_bundle",
    "get_stats",
    "render_sheet_text",
    "__version__",
]


def data_dir(path: str | os.PathLike[str] | None = None) -> Path:
    """Resolve the ko-maltu-db `data/` directory."""
    if path is not None:
        return Path(path)
    env = os.environ.get("KO_MALTU_DATA_DIR")
    if env:
        return Path(env)
    repo_candidate = Path(__file__).resolve().parent.parent / "data"
    if repo_candidate.exists():
        return repo_candidate
    cwd_candidate = Path.cwd() / "data"
    if cwd_candidate.exists():
        return cwd_candidate
    return repo_candidate


def _iter_jsonl(path: Path) -> Iterable[dict[str, Any]]:
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            yield json.loads(line)


def _load_sheets(root: Path | None = None) -> list[dict[str, Any]]:
    base = data_dir(root) / "sheets"
    sheets: list[dict[str, Any]] = []
    if not base.exists():
        return sheets
    for path in sorted(base.glob("*.jsonl")):
        sheets.extend(_iter_jsonl(path))
    sheets.sort(key=lambda s: str(s.get("sheet_id", "")))
    return sheets


def _sheets_by_style(sheets: list[dict[str, Any]] | None = None) -> dict[str, list[dict[str, Any]]]:
    out: dict[str, list[dict[str, Any]]] = {}
    for sheet in sheets if sheets is not None else _load_sheets():
        style = sheet.get("style")
        if isinstance(style, str):
            out.setdefault(style, []).append(sheet)
    for style in out:
        out[style].sort(key=lambda s: str(s.get("sheet_id", "")))
    return out


def _resolve_sheet(style_or_sheet_id: str, root: Path | None = None) -> dict[str, Any]:
    if not isinstance(style_or_sheet_id, str) or not style_or_sheet_id.strip():
        raise ValueError("style_or_sheet_id must be a non-empty string")
    key = style_or_sheet_id.strip()
    sheets = _load_sheets(root)
    for sheet in sheets:
        if sheet.get("sheet_id") == key:
            return sheet
    if key in STYLES:
        candidates = [s for s in sheets if s.get("style") == key]
        if candidates:
            return candidates[0]
    raise KeyError(f"unknown style or sheet id: {key!r}")


def get_sheet(style_or_sheet_id: str, *, data_dir_path: str | os.PathLike[str] | None = None) -> dict[str, Any]:
    """Return a character sheet by `sheet_id` (e.g. `cs001`) or `style` (e.g. `casual_friend`).

    When a style has multiple sheets, the lowest sheet_id is returned deterministically.
    """
    return dict(_resolve_sheet(style_or_sheet_id, data_dir_path))


def list_styles(*, data_dir_path: str | os.PathLike[str] | None = None) -> list[dict[str, Any]]:
    """List all styles with their sheet ids and record counts."""
    root = data_dir(data_dir_path)
    sheets_by_style = _sheets_by_style(_load_sheets(root))
    rows: list[dict[str, Any]] = []
    for style in STYLES:
        sheet_list = sheets_by_style.get(style, [])
        rows.append({
            "style": style,
            "sheet_ids": [s["sheet_id"] for s in sheet_list],
            "sheet_count": len(sheet_list),
            "default_sheet_id": sheet_list[0]["sheet_id"] if sheet_list else None,
        })
    return rows


def _style_of(style_or_sheet_id: str, root: Path | None = None) -> tuple[str, dict[str, Any]]:
    sheet = _resolve_sheet(style_or_sheet_id, root)
    return str(sheet["style"]), sheet


def _iter_dataset_records(root: Path) -> Iterable[tuple[str, dict[str, Any]]]:
    """Yield (track, record) for all non-sheet records in data/."""
    if not root.exists():
        return
    for path in sorted(root.rglob("*.jsonl")):
        rel = path.relative_to(root).parts
        if rel and rel[0] in ("sheets", "human_regression"):
            # v1.5.1: 캐릭터 시트·human 회귀 폴더(골든 스냅샷 108건 포함)는 3트랙 데이터가 아니다.
            continue
        split = rel[0] if rel else ""
        if split == "multiturn" and path.name.startswith("long_horizon"):
            track = "long_horizon"
        elif split in ("emotion_matrix", "adversarial"):
            track = split
        elif split in ("seed", "personas"):
            track = "rewrite"
        elif split == "generative":
            track = "generative"
        elif split == "multiturn":
            track = "multiturn"
        else:
            track = "rewrite"
        for rec in _iter_jsonl(path):
            yield track, rec


def _normalize_emotion(emotion: str | None) -> str | None:
    if emotion is None:
        return None
    value = str(emotion).strip()
    if not value:
        return None
    if value in EMOTION_MATRIX_KO:
        return value
    if value in _KO_TO_EN:
        return _KO_TO_EN[value]
    return value


def _style_example_pool(style: str, root: Path) -> list[dict[str, Any]]:
    """Collect style-matched example utterances (deduped by text, sorted by id)."""
    pool: list[dict[str, Any]] = []
    seen: set[str] = set()

    def add(rec: dict[str, Any], track: str, text: Any, emotion: Any = None, **extra: Any) -> None:
        if not isinstance(text, str) or not text.strip() or text in seen:
            return
        seen.add(text)
        item = {
            "id": rec.get("id"),
            "track": track,
            "style": style,
            "text": text,
            "situation": rec.get("situation", ""),
            "category": rec.get("category", ""),
            "channel": rec.get("channel", ""),
            "emotion": emotion if emotion is not None else rec.get("emotion", ""),
            "avoid_examples": list(rec.get("avoid_examples", []) or []),
        }
        item.update(extra)
        pool.append(item)

    for track, rec in _iter_dataset_records(root):
        if track in ("rewrite", "generative"):
            if rec.get("style") == style:
                add(rec, track, rec.get("text"))
        elif track == "emotion_matrix":
            if rec.get("style") == style:
                add(
                    rec, track, rec.get("text"),
                    emotion=rec.get("emotion"),
                    emotion_ko=rec.get("emotion_ko"),
                    intent=rec.get("intent", ""),
                    intent_code=rec.get("intent_code", ""),
                )
        elif track == "long_horizon":
            if rec.get("style") == style:
                for turn in rec.get("turns", []) or []:
                    if isinstance(turn, dict) and turn.get("speaker") == "B":
                        add(rec, track, turn.get("text"), emotion=turn.get("emotion"))
        elif track == "adversarial":
            if rec.get("style") == style:
                add(rec, track, rec.get("response"), emotion="")
    pool.sort(key=lambda r: str(r.get("id", "")))
    return pool


def get_fewshot_examples(
    style_or_sheet_id: str,
    k: int = 3,
    emotion: str | None = None,
    *,
    data_dir_path: str | os.PathLike[str] | None = None,
) -> list[dict[str, Any]]:
    """Return up to `k` style-matched example utterances.

    If `emotion` is given (English matrix emotion such as `calm` or Korean `평온`),
    emotion-matching examples are placed first.
    """
    root = data_dir(data_dir_path)
    style, _sheet = _style_of(style_or_sheet_id, root)
    pool = _style_example_pool(style, root)
    norm = _normalize_emotion(emotion)
    if norm:
        match = [
            e for e in pool
            if e.get("emotion") == norm or e.get("emotion") == EMOTION_MATRIX_KO.get(norm, "")
        ]
        rest = [e for e in pool if e not in match]
        ordered = match + rest
    else:
        ordered = pool
    k = max(0, int(k))
    return [dict(e) for e in ordered[:k]]


def get_avoid_examples(
    style_or_sheet_id: str,
    k: int = 5,
    *,
    data_dir_path: str | os.PathLike[str] | None = None,
) -> list[str]:
    """Return up to `k` distinct `avoid_examples` from style-matched records + sheet."""
    root = data_dir(data_dir_path)
    style, sheet = _style_of(style_or_sheet_id, root)
    out: list[str] = []
    seen: set[str] = set()
    for track, rec in _iter_dataset_records(root):
        if rec.get("style") != style:
            continue
        for item in rec.get("avoid_examples", []) or []:
            if isinstance(item, str) and item not in seen:
                seen.add(item)
                out.append(item)
                if len(out) >= k:
                    return out
    for item in sheet.get("avoid_examples", []) or []:
        if isinstance(item, str) and item not in seen:
            seen.add(item)
            out.append(item)
            if len(out) >= k:
                return out
    return out[:k]


def get_taboo_words(style_or_sheet_id: str, *, data_dir_path: str | os.PathLike[str] | None = None) -> dict[str, Any]:
    """Return taboo words / forbidden terms / endings for a style or sheet."""
    sheet = _resolve_sheet(style_or_sheet_id, data_dir_path)
    rules = sheet.get("addressing_rules", {}) if isinstance(sheet.get("addressing_rules"), dict) else {}
    return {
        "sheet_id": sheet.get("sheet_id"),
        "style": sheet.get("style"),
        "taboo_words": list(sheet.get("taboo_words", [])),
        "forbidden_terms": list(rules.get("forbidden_terms", [])),
        "forbidden_endings": list(sheet.get("forbidden_endings", [])),
        "allowed_endings": list(sheet.get("allowed_endings", [])),
        "avoid_words": sorted(
            {str(x) for x in sheet.get("taboo_words", [])}
            | {str(x) for x in rules.get("forbidden_terms", [])}
            | {str(x) for x in sheet.get("forbidden_endings", [])}
        ),
    }


def render_sheet_text(sheet: dict[str, Any]) -> str:
    """Render a character sheet as a structured text prompt block."""
    rules = sheet.get("addressing_rules", {}) if isinstance(sheet.get("addressing_rules"), dict) else {}
    lines = [
        f"[캐릭터 시트 {sheet.get('sheet_id', '')}]",
        f"이름: {sheet.get('name', '')}",
        f"세계관: {sheet.get('worldview', '')}",
        f"말투(style): {sheet.get('style', '')}",
        f"관계: {sheet.get('relationship', '')}",
        f"호칭: 자칭={rules.get('self_term', '')} / 대상={rules.get('target_term', '')} / "
        f"금지 호칭={', '.join(str(x) for x in rules.get('forbidden_terms', []))}",
        "성격: " + ", ".join(str(x) for x in sheet.get("personality_traits", [])),
        "말버릇: " + ", ".join(str(x) for x in sheet.get("speech_habits", [])),
        "금기어: " + ", ".join(str(x) for x in sheet.get("taboo_words", [])),
        "허용 종결어미: " + ", ".join(str(x) for x in sheet.get("allowed_endings", [])),
        "금지 종결어미: " + ", ".join(str(x) for x in sheet.get("forbidden_endings", [])),
        f"최대 문장 길이: {sheet.get('max_sentence_chars', '')}자",
        f"예시 대사: {sheet.get('sample_line', '')}",
    ]
    return "\n".join(lines)


def _build_system_prompt(
    sheet: dict[str, Any],
    examples: list[dict[str, Any]],
    taboo: dict[str, Any],
    emotion_en: str | None,
) -> str:
    parts = [
        "당신은 아래 캐릭터 시트의 인물로 일관되게 대화합니다.",
        "말투·호칭·종결어미·금기어 규칙을 모든 발화에서 지키고, AI·번역투·세계관 밖 설명조는 쓰지 마세요.",
        "",
        render_sheet_text(sheet),
        "",
        "추가 금기·회피:",
        "- 금기어: " + ", ".join(taboo["taboo_words"]),
        "- 금지 호칭: " + ", ".join(taboo["forbidden_terms"]),
        "- 금지 종결어미: " + ", ".join(taboo["forbidden_endings"]),
        f"- 최대 문장 길이: {sheet.get('max_sentence_chars', '')}자",
    ]
    if emotion_en:
        ko = EMOTION_MATRIX_KO.get(emotion_en, emotion_en)
        parts += [
            "",
            f"현재 감정: {emotion_en} ({ko}). 같은 핵심 의도를 유지하되 이 감정에 맞는 어휘와 호흡으로 말하세요.",
        ]
    if examples:
        parts += ["", "Few-shot 예시 (같은 style):"]
        for idx, ex in enumerate(examples, start=1):
            parts.append(
                f"{idx}. [{ex.get('track')}] ({ex.get('situation', '')}) → {ex.get('text', '')}"
            )
    avoid = []
    for ex in examples:
        for a in ex.get("avoid_examples", []) or []:
            if isinstance(a, str) and a not in avoid:
                avoid.append(a)
    if avoid:
        parts += ["", "피해야 할 표현 (avoid_examples):"]
        parts += [f"- {a}" for a in avoid[:8]]
    parts += [
        "",
        "규칙: 위 말투·호칭·종결어미·금기어를 지키며, 캐릭터를 벗어나지 말고 짧고 자연스럽게 응답하세요.",
    ]
    return "\n".join(parts)


def get_prompt_bundle(
    style_or_sheet_id: str,
    emotion: str | None = None,
    k: int = 3,
    *,
    data_dir_path: str | os.PathLike[str] | None = None,
) -> dict[str, Any]:
    """Return a ready-to-paste prompt bundle for a style or sheet id.

    Keys: `sheet_id`, `style`, `emotion`, `character_sheet`, `system_prompt`,
    `few_shot_examples`, `taboo_words`, `forbidden_terms`, `forbidden_endings`,
    `allowed_endings`, `avoid_words`, `avoid_examples`.
    """
    root = data_dir(data_dir_path)
    style, sheet = _style_of(style_or_sheet_id, root)
    norm_emotion = _normalize_emotion(emotion)
    examples = get_fewshot_examples(sheet["sheet_id"], k=k, emotion=norm_emotion, data_dir_path=root)
    taboo = get_taboo_words(sheet["sheet_id"], data_dir_path=root)
    avoid_examples = get_avoid_examples(sheet["sheet_id"], k=8, data_dir_path=root)
    system_prompt = _build_system_prompt(sheet, examples, taboo, norm_emotion)
    return {
        "sheet_id": sheet["sheet_id"],
        "style": style,
        "emotion": norm_emotion,
        "emotion_ko": EMOTION_MATRIX_KO.get(norm_emotion) if norm_emotion else None,
        "character_sheet": sheet,
        "system_prompt": system_prompt,
        "few_shot_examples": examples,
        "taboo_words": taboo["taboo_words"],
        "forbidden_terms": taboo["forbidden_terms"],
        "forbidden_endings": taboo["forbidden_endings"],
        "allowed_endings": taboo["allowed_endings"],
        "avoid_words": taboo["avoid_words"],
        "avoid_examples": avoid_examples,
    }


def get_stats(*, data_dir_path: str | os.PathLike[str] | None = None) -> dict[str, Any]:
    """Return a compact dataset summary (counts by track/style)."""
    root = data_dir(data_dir_path)
    by_track = {"rewrite": 0, "generative": 0, "multiturn": 0,
                "long_horizon": 0, "emotion_matrix": 0, "adversarial": 0}
    style_counts: Counter[str] = Counter()
    multiturn_turns = 0
    long_horizon_turns = 0
    files = 0
    for track, rec in _iter_dataset_records(root):
        by_track[track] += 1
        if isinstance(rec.get("style"), str):
            style_counts[rec["style"]] += 1
        if isinstance(rec.get("turns"), list):
            if track == "long_horizon":
                long_horizon_turns += len(rec["turns"])
            elif track == "multiturn":
                multiturn_turns += len(rec["turns"])
    for path in sorted(root.rglob("*.jsonl")):
        rel = path.relative_to(root).parts
        if rel and rel[0] in ("sheets", "human_regression"):
            continue
        files += 1
    sheets = _load_sheets(root)
    return {
        "data_dir": str(root),
        "files": files,
        "total_records": sum(by_track.values()),
        "track_counts": by_track,
        "styles": len(style_counts),
        "sheets": len(sheets),
        "multiturn_turns": multiturn_turns,
        "long_horizon_turns": long_horizon_turns,
    }
