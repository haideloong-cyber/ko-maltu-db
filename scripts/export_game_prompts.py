#!/usr/bin/env python3
"""ko-maltu-db v1.0.1 게임 엔진용 프롬프트 프리셋 exporter (표준 라이브러리만 사용).

캐릭터 시트 1종 + 같은 style의 실제 대사 예시 3~5개를 하나의 드롭인 system prompt로 묶습니다.
파인튜닝 없이 Unity·Unreal·Godot·LLM API에 그대로 붙여 넣어 캐릭터 말투를 재현할 수 있습니다.

출력 구조(JSON)
--------------
{
  "schema": "ko-maltu-db-game-prompts",
  "schema_version": "1.0.0",
  "data_version": "v1.0.1",
  "example_count": 4,
  "prompt_count": N,
  "prompts": [
    {
      "sheet_id": "cs001", "split": "train", "style": "polite_neutral",
      "name": "...", "worldview": "...",
      "rules": {self_term, target_term, forbidden_terms, taboo_words,
                allowed_endings, forbidden_endings, max_sentence_chars},
      "few_shot_examples": [{"source_track", "source_id", "situation", "text"}, ...],
      "system_prompt": "캐릭터 시트 텍스트 + 말투 예시 3~5개 + 출력 규칙"
    }, ...
  ]
}

사용:
    python3 scripts/export_game_prompts.py --split all --out dist/game_prompts.json
    python3 scripts/export_game_prompts.py --split eval_unseen --examples 4 --out dist/game_prompts_eval_unseen.json
    # v1.0.1부터 추적되는 샘플 프리셋은 examples/game_prompts_sample.json 입니다.
    python3 scripts/export_game_prompts.py --sheet-ids cs001,cs006,cs016,cs025,cs031,cs052,cs069,cs081,cs084,cs090,cs093,cs100 \\
        --examples 4 --out examples/game_prompts_sample.json
    python3 scripts/export_game_prompts.py --sheet-ids cs001 --md-out game_prompt_cs001.md
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

import export_sft as sft
import sheet_lib as sheetlib

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DEFAULT_OUT = ROOT / "dist" / "game_prompts.json"
# v1.0.1: 저장소에 추적되는 샘플 프리셋(12시트 × 4예시). dist/는 .gitignore 대상이므로
# 샘플은 examples/ 아래에 두고, --out 의 기본값은 기존 하위 호환을 위해 dist/를 유지한다.
SAMPLE_OUT = ROOT / "examples" / "game_prompts_sample.json"
SAMPLE_SHEET_IDS = "cs001,cs006,cs016,cs025,cs031,cs052,cs069,cs081,cs084,cs090,cs093,cs100"
SCHEMA_NAME = "ko-maltu-db-game-prompts"
SCHEMA_VERSION = "1.0.0"
DATA_VERSION = "v1.1.1"
MIN_EXAMPLES = 3
MAX_EXAMPLES = 5
DEFAULT_EXAMPLES = 4


def load_example_pool(data_dir: Path = DATA_DIR) -> dict[str, list[dict[str, Any]]]:
    """모든 트랙에서 style별 few-shot 예시 후보를 모은다."""
    pool: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for track in sft.ALL_TRACKS:
        for rec in sft.load_track_records(track, data_dir):
            if track == "multiturn":
                turns = rec.get("turns")
                if not isinstance(turns, list):
                    continue
                for turn in turns:
                    if isinstance(turn, dict) and turn.get("speaker") == "B" and isinstance(turn.get("text"), str):
                        style = turn.get("style")
                        if isinstance(style, str):
                            pool[style].append(
                                {
                                    "source_track": track,
                                    "source_id": str(rec.get("id", "")),
                                    "group_id": str(rec.get("group_id", rec.get("id", ""))),
                                    "situation": str(rec.get("situation", "")),
                                    "text": turn["text"],
                                }
                            )
                        break
                continue
            style = rec.get("style")
            text = rec.get("text")
            if isinstance(style, str) and isinstance(text, str):
                pool[style].append(
                    {
                        "source_track": track,
                        "source_id": str(rec.get("id", "")),
                        "group_id": str(rec.get("group_id", rec.get("id", ""))),
                        "situation": str(rec.get("situation", "")),
                        "text": text,
                    }
                )
    return pool


def _pick_key(seed: int, text: str) -> str:
    return hashlib.sha1(f"{seed}:{text}".encode("utf-8")).hexdigest()


def select_examples(
    pool: list[dict[str, Any]], count: int, seed: int = 42
) -> list[dict[str, Any]]:
    """결정적으로 서로 다른 상황(group)에서 예시를 고른다. rewrite 트랙 예시를 우선한다."""
    if count <= 0 or not pool:
        return []
    # rewrite(원문→변환) 우선, 그다음 generative·multiturn 순으로 안정 정렬한다.
    ordered = sorted(
        pool,
        key=lambda ex: (
            0 if ex.get("source_track") == "rewrite" else 1,
            _pick_key(seed, ex["source_id"] + "|" + ex["text"]),
        ),
    )
    picked: list[dict[str, Any]] = []
    used_groups: set[str] = set()
    used_texts: set[str] = set()
    for ex in ordered:
        if ex["text"] in used_texts:
            continue
        group = str(ex.get("group_id", ""))
        if group and group in used_groups:
            continue
        picked.append(ex)
        used_texts.add(ex["text"])
        if group:
            used_groups.add(group)
        if len(picked) >= count:
            break
    if len(picked) < count:
        for ex in ordered:
            if ex["text"] not in used_texts:
                picked.append(ex)
                used_texts.add(ex["text"])
                if len(picked) >= count:
                    break
    return picked


def build_system_prompt(sheet: dict[str, Any], examples: list[dict[str, Any]]) -> str:
    """캐릭터 시트 + few-shot 대사 + 출력 규칙을 하나의 system prompt로 렌더링한다."""
    rules = sheet.get("addressing_rules", {}) if isinstance(sheet.get("addressing_rules"), dict) else {}
    lines: list[str] = [
        "당신은 아래 캐릭터 시트의 인물입니다. 시트의 세계관·관계·호칭·성격·말버릇·금기어·종결어미 규칙을 지켜,",
        "상대에게 건네는 한국어 대사 한 줄만 출력하세요. 설명·따옴표·번역투는 쓰지 않습니다.",
        "",
        sheetlib.render_sheet_text(sheet),
        "",
        f"[말투 예시] 같은 style({sheet.get('style', '')})의 실제 대사 {len(examples)}개 — 리듬과 어미를 참고하세요.",
    ]
    for idx, ex in enumerate(examples, start=1):
        lines.append(f"{idx}. 상황: {ex['situation']} / 대사: \"{ex['text']}\"")
    lines += [
        "",
        "[출력 규칙]",
        f"- 자칭 '{rules.get('self_term', '')}' / 대상 '{rules.get('target_term', '')}' 호칭을 자연스럽게 사용",
        f"- 허용 종결어미: {', '.join(str(x) for x in sheet.get('allowed_endings', []))} 중 하나로 문장을 끝낼 것",
        f"- 금지 종결어미: {', '.join(str(x) for x in sheet.get('forbidden_endings', []))} 사용 금지",
        f"- 금기어: {', '.join(str(x) for x in sheet.get('taboo_words', []))} 사용 금지",
        f"- 금지 호칭: {', '.join(str(x) for x in rules.get('forbidden_terms', []))} 사용 금지",
        f"- 최대 {sheet.get('max_sentence_chars', '')}자 이내, 대사 한 줄만 출력",
    ]
    return "\n".join(lines)


def build_prompt_entry(
    sheet: dict[str, Any], pool: dict[str, list[dict[str, Any]]], examples_count: int, seed: int
) -> dict[str, Any]:
    style = str(sheet.get("style", ""))
    examples = select_examples(pool.get(style, []), examples_count, seed=seed)
    rules = sheet.get("addressing_rules", {}) if isinstance(sheet.get("addressing_rules"), dict) else {}
    return {
        "sheet_id": sheet.get("sheet_id"),
        "split": sheet.get("split"),
        "style": style,
        "name": sheet.get("name"),
        "worldview": sheet.get("worldview"),
        "provenance": sheet.get("provenance"),
        "rules": {
            "self_term": rules.get("self_term"),
            "target_term": rules.get("target_term"),
            "forbidden_terms": rules.get("forbidden_terms", []),
            "taboo_words": sheet.get("taboo_words", []),
            "allowed_endings": sheet.get("allowed_endings", []),
            "forbidden_endings": sheet.get("forbidden_endings", []),
            "max_sentence_chars": sheet.get("max_sentence_chars"),
        },
        "few_shot_examples": [
            {
                "source_track": ex["source_track"],
                "source_id": ex["source_id"],
                "situation": ex["situation"],
                "text": ex["text"],
            }
            for ex in examples
        ],
        "system_prompt": build_system_prompt(sheet, examples),
    }


def generate_presets(
    data_dir: Path = DATA_DIR,
    *,
    split: str = "all",
    limit: int = 0,
    sheet_ids: list[str] | None = None,
    examples_count: int = DEFAULT_EXAMPLES,
    seed: int = 42,
) -> dict[str, Any]:
    if not (MIN_EXAMPLES <= examples_count <= MAX_EXAMPLES):
        raise ValueError(f"examples_count must be between {MIN_EXAMPLES} and {MAX_EXAMPLES}")
    sheets = sheetlib.load_sheets(data_dir, split=split)
    if sheet_ids:
        wanted = [s.strip() for s in sheet_ids if s.strip()]
        by_id = {str(s.get("sheet_id")): s for s in sheets}
        sheets = [by_id[sid] for sid in wanted if sid in by_id]
    if limit and limit > 0:
        sheets = sheets[:limit]
    pool = load_example_pool(data_dir)
    prompts = [build_prompt_entry(s, pool, examples_count, seed) for s in sheets]
    return {
        "schema": SCHEMA_NAME,
        "schema_version": SCHEMA_VERSION,
        "data_version": DATA_VERSION,
        "description": (
            "캐릭터 시트 + 같은 style의 실제 대사 3~5개를 묶은 게임 엔진/LLM API 드롭인 system prompt 프리셋. "
            "파인튜닝 없이 system prompt로 바로 사용할 수 있습니다."
        ),
        "example_count": examples_count,
        "prompt_count": len(prompts),
        "prompts": prompts,
    }


def render_markdown(presets: dict[str, Any]) -> str:
    lines = [
        "# ko-maltu-db 게임 엔진용 프롬프트 프리셋",
        "",
        f"- 스키마: `{presets['schema']}` v{presets['schema_version']} · 데이터 {presets['data_version']}",
        f"- 프롬프트 수: {presets['prompt_count']} · 캐릭터당 말투 예시 {presets['example_count']}개",
        "",
    ]
    for p in presets["prompts"]:
        lines += [
            f"## {p['sheet_id']} — {p['name']} (`{p['style']}`, {p['split']})",
            "",
            "```text",
            p["system_prompt"],
            "```",
            "",
        ]
    return "\n".join(lines).rstrip() + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="ko-maltu-db v1.0.1 게임 엔진용 프롬프트 프리셋 exporter")
    ap.add_argument("--data-dir", type=Path, default=DATA_DIR)
    ap.add_argument(
        "--out",
        type=Path,
        default=DEFAULT_OUT,
        help="JSON 출력 경로 (기본: dist/game_prompts.json · 추적 샘플: examples/game_prompts_sample.json)",
    )
    ap.add_argument("--md-out", type=Path, default=None, help="Markdown 미리보기 저장 경로(선택)")
    ap.add_argument("--split", choices=list(sheetlib.SHEET_SPLITS) + ["all"], default="all")
    ap.add_argument("--limit", type=int, default=0, help="앞에서 N개 시트만 (0=전체)")
    ap.add_argument("--sheet-ids", default=None, help="쉼표로 구분한 sheet_id 목록(예: cs001,cs081)")
    ap.add_argument("--examples", type=int, default=DEFAULT_EXAMPLES, help="캐릭터당 말투 예시 수 (3~5, 기본 4)")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args(argv)

    try:
        sheet_ids = [s.strip() for s in args.sheet_ids.split(",")] if args.sheet_ids else None
        presets = generate_presets(
            args.data_dir,
            split=args.split,
            limit=args.limit,
            sheet_ids=sheet_ids,
            examples_count=args.examples,
            seed=args.seed,
        )
    except ValueError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    if not presets["prompts"]:
        print("No sheets matched the given options", file=sys.stderr)
        return 1

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(presets, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    size = args.out.stat().st_size
    print(f"Wrote {presets['prompt_count']} game prompt preset(s) to {args.out} ({size:,} bytes)")
    if args.md_out:
        args.md_out.parent.mkdir(parents=True, exist_ok=True)
        args.md_out.write_text(render_markdown(presets), encoding="utf-8")
        print(f"Wrote {args.md_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
