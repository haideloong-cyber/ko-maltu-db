#!/usr/bin/env python3
"""ko-maltu-db 레코드로 LLM Few-shot 말투 변환 프롬프트를 만든다.

각 예시에는 원문(base_text) → 변환문(text) 쌍과 함께 `avoid_examples`를
negative anchor(피해야 할 표현)로 포함한다.

사용 예:
    python3 scripts/build_fewshot.py --style casual_friend --limit 3
    python3 scripts/build_fewshot.py --style polite_warm --domain work --limit 2
    python3 scripts/build_fewshot.py --style casual_friend --category "약속 취소" --limit 3
    python3 scripts/build_fewshot.py --style polite_neutral --limit 3 \
        --base-text "오늘 약속 30분 늦을 것 같아요." --out prompt.md
    python3 scripts/build_fewshot.py --style casual_friend --list-filters   # 사용 가능한 domain/category 목록
"""

from __future__ import annotations

import argparse
import json
import random
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
TAXONOMY_PATH = ROOT / "taxonomy.md"

SYSTEM_INSTRUCTION = (
    "당신은 한국어 문장을 지정된 말투(style)로 자연스럽게 다시 쓰는 편집자입니다. "
    "원문(base_text)의 핵심 의미·정보량·의도는 유지하고, 실제 한국인이 그 상황에서 입으로 말하거나 "
    "메신저로 보낼 법한 자연스러운 문장으로만 바꾸세요. "
    "번역투·기계적 표현은 피하고, 각 예시의 '피해야 할 표현(avoid_examples)'과 같은 어투는 절대 쓰지 마세요. "
    "출력은 변환된 문장 하나만 쓰고 설명은 덧붙이지 마세요."
)


def load_taxonomy_styles(path: Path = TAXONOMY_PATH) -> dict[str, dict[str, str]]:
    """taxonomy.md의 표에서 style 코드별 이름·특징·사용 맥락을 읽는다."""
    info: dict[str, dict[str, str]] = {}
    if not path.exists():
        return info
    row_re = re.compile(r"^\|\s*`([a-z0-9_]+)`\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*$")
    for line in path.read_text(encoding="utf-8").splitlines():
        m = row_re.match(line.strip())
        if m:
            code = m.group(1)
            name, feature, usage = (g.strip() for g in m.groups()[1:])
            info[code] = {"name": name, "feature": feature, "usage": usage}
    return info


def load_records(data_dir: Path = DATA_DIR) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for path in sorted(data_dir.rglob("*.jsonl")):
        rel_parts = path.resolve().relative_to(data_dir.resolve()).parts
        if rel_parts and rel_parts[0] == "sheets":
            # v0.7.0 캐릭터 시트는 리라이트 Few-shot 예시 대상이 아니다.
            continue
        if rel_parts and rel_parts[0] == "emotion_matrix":
            # v1.1.0 감정 변주 매트릭스는 `base_text`가 없는 별도 트랙이라 제외한다.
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
                rec["_source_file"] = str(path.relative_to(ROOT))
                records.append(rec)
    return records


def select_examples(
    records: list[dict[str, Any]],
    style: str,
    *,
    category: str | None = None,
    domain: str | None = None,
    limit: int = 5,
    seed: int = 42,
) -> list[dict[str, Any]]:
    """대상 스타일의 레코드 중 서로 다른 group_id에서 예시를 고른다."""
    pool = [
        r
        for r in records
        if r.get("style") == style
        and isinstance(r.get("group_id"), str)
        and (category is None or r.get("category") == category)
        and (domain is None or r.get("domain") == domain)
    ]
    # 같은 상황(group_id)에서 한 개씩만 뽑아 상황 다양성을 확보한다.
    by_group: dict[str, list[dict[str, Any]]] = {}
    for r in pool:
        by_group.setdefault(r["group_id"], []).append(r)

    rng = random.Random(seed)
    groups = sorted(by_group)
    rng.shuffle(groups)
    picked: list[dict[str, Any]] = []
    for gid in groups:
        candidates = sorted(by_group[gid], key=lambda r: r["id"])
        picked.append(candidates[0])
        if len(picked) >= limit:
            break
    # 출력은 group_id 순으로 정렬(재현성)
    picked.sort(key=lambda r: r["group_id"])
    return picked


def render_prompt(
    examples: list[dict[str, Any]],
    style: str,
    style_info: dict[str, dict[str, str]],
    *,
    category: str | None = None,
    domain: str | None = None,
    base_text: str | None = None,
    avoid: list[str] | None = None,
) -> str:
    info = style_info.get(style, {})
    lines: list[str] = []
    add = lines.append

    add("# 한국어 말투 변환 Few-shot 프롬프트")
    add("")
    add("## 시스템 지침")
    add("")
    add(SYSTEM_INSTRUCTION)
    add("")
    add("## 대상 말투")
    add("")
    add(f"- style 코드: `{style}`")
    if info:
        add(f"- 말투 이름: {info.get('name', '')}")
        add(f"- 대표 종결어미/특징: {info.get('feature', '')}")
        add(f"- 주로 쓰이는 관계·상황: {info.get('usage', '')}")
    if domain:
        add(f"- 제한 도메인(domain): `{domain}`")
    if category:
        add(f"- 제한 카테고리(category): {category}")
    add("")
    add(f"## Few-shot 예시 ({len(examples)}개)")
    add("")
    for idx, rec in enumerate(examples, start=1):
        add(f"### 예시 {idx} — {rec['category']} ({rec['group_id']})")
        add("")
        add(f"- 상황: {rec['situation']}")
        add(f"- 채널: `{rec['channel']}` / 관계: {rec['relationship']} / 감정: {rec['emotion']}")
        add(f"- 도메인: `{rec['domain']}` · 카테고리: {rec['category']}")
        if rec.get("persona"):
            persona = rec["persona"]
            if rec.get("region"):
                persona += f" (region: `{rec['region']}`)"
            add(f"- 페르소나: {persona}")
        add(f"- 원문(base_text): {rec['base_text']}")
        add(f"- 변환(text): {rec['text']}")
        add("- 피해야 할 표현(avoid_examples):")
        for bad in rec.get("avoid_examples", []):
            add(f"  - {bad}")
        add("")

    add("## 변환할 문장")
    add("")
    if base_text:
        add(f"- 원문(base_text): {base_text}")
    else:
        add("- 원문(base_text): (여기에 변환할 문장을 입력하세요)")
    if avoid:
        add("- 피해야 할 표현:")
        for bad in avoid:
            add(f"  - {bad}")
    else:
        add("- 피해야 할 표현: 위 예시의 avoid_examples와 같은 번역투·기계적 표현을 쓰지 마세요.")
    add("")
    add("## 출력")
    add("")
    add("변환된 문장 하나만 출력하세요.")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="ko-maltu-db Few-shot 말투 변환 프롬프트 생성기")
    ap.add_argument("--style", required=True, help="대상 말투 코드 (예: casual_friend)")
    ap.add_argument("--category", help="카테고리 필터 (예: 약속 취소)")
    ap.add_argument("--domain", help="도메인 필터 (예: schedule)")
    ap.add_argument("--limit", type=int, default=5, help="예시 개수 (기본 5)")
    ap.add_argument("--seed", type=int, default=42, help="예시 선택 셔플 시드 (기본 42)")
    ap.add_argument("--base-text", help="프롬프트 끝에 넣을 변환 대상 원문")
    ap.add_argument("--avoid", action="append", default=[], help="변환 대상의 피해야 할 표현(여러 번 지정 가능)")
    ap.add_argument("--out", type=Path, help="프롬프트를 저장할 파일 경로")
    ap.add_argument("--list-filters", action="store_true", help="데이터에 있는 domain/category 목록 출력 후 종료")
    ap.add_argument("--data-dir", type=Path, default=DATA_DIR)
    args = ap.parse_args(argv)

    records = load_records(args.data_dir)
    if not records:
        print(f"No .jsonl files found under {args.data_dir}", file=sys.stderr)
        return 1

    if args.list_filters:
        domains = sorted({r["domain"] for r in records})
        print("domains: " + ", ".join(domains))
        for d in domains:
            cats = sorted({r["category"] for r in records if r["domain"] == d})
            print(f"  {d}: " + ", ".join(cats))
        return 0

    style_info = load_taxonomy_styles()
    if args.style not in style_info and not any(r["style"] == args.style for r in records):
        print(f"Unknown style: {args.style}", file=sys.stderr)
        return 1

    examples = select_examples(
        records,
        args.style,
        category=args.category,
        domain=args.domain,
        limit=args.limit,
        seed=args.seed,
    )
    if not examples:
        print(
            f"No records match style={args.style!r} category={args.category!r} domain={args.domain!r}",
            file=sys.stderr,
        )
        return 1

    prompt = render_prompt(
        examples,
        args.style,
        style_info,
        category=args.category,
        domain=args.domain,
        base_text=args.base_text,
        avoid=args.avoid,
    )
    if args.out:
        args.out.write_text(prompt, encoding="utf-8")
        print(f"Wrote {args.out} ({len(examples)} examples)", file=sys.stderr)
    else:
        print(prompt, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
