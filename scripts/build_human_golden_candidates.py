#!/usr/bin/env python3
"""v1.0.1 인간 검수용 골든 후보 시트(108건)와 60건 평가 프롬프트 레퍼런스를 생성한다.

산출물
------
- eval/human_golden_candidates_styles_108.csv
    말투(style) 36종 × 3건 = 108건의 인간 검수 후보. 표 계산 프로그램에서 바로 열어
    `edited_text`(선택)와 `approved`(승인 표시)를 채울 수 있는 편집용 시트.
    선택 규칙: rewrite 1건 + generative 2건, 채널·도메인·페르소나·지역·상황(group_id)이
    서로 겹치지 않도록 결정적 그리디 선택(문서 참고).
- eval/human_golden_candidates_styles_108.md
    같은 108건의 사람이 읽기용 미리보기(말투별 3건).
- eval/unseen_60_reference.csv / eval/unseen_60_reference.md
    eval/unseen_60_rubric.jsonl 60개 평가 프롬프트의 깔끔한 레퍼런스 내보내기.

이 스크립트는 데이터(`data/`)를 절대 수정하지 않는다. 승인 반영은
`scripts/apply_human_golden.py`가 담당하며, `approved`가 명시적으로 참인 행만 처리한다.

사용:
    python3 scripts/build_human_golden_candidates.py
    python3 scripts/build_human_golden_candidates.py --check   # 기존 산출물과 일치 확인
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
EVAL_DIR = ROOT / "eval"
SHEET_CSV = EVAL_DIR / "human_golden_candidates_styles_108.csv"
SHEET_MD = EVAL_DIR / "human_golden_candidates_styles_108.md"
UNSEEN_SRC = EVAL_DIR / "unseen_60_rubric.jsonl"
UNSEEN_CSV = EVAL_DIR / "unseen_60_reference.csv"
UNSEEN_MD = EVAL_DIR / "unseen_60_reference.md"

PER_STYLE = 3
EXPECTED_STYLES = 36
EXPECTED_SHEET_ROWS = PER_STYLE * EXPECTED_STYLES
EXPECTED_UNSEEN_ROWS = 60

SHEET_COLUMNS = [
    "record_id",
    "track",
    "source_file",
    "style",
    "domain",
    "category",
    "channel",
    "relationship",
    "emotion",
    "persona",
    "region",
    "situation",
    "base_text",
    "current_text",
    "avoid_examples",
    "current_provenance",
    "current_reviewed_by_native",
    "approved",
    "edited_text",
    "reviewer",
    "review_notes",
]

UNSEEN_COLUMNS = [
    "eval_id",
    "sheet_id",
    "style",
    "worldview",
    "situation",
    "intent",
    "disqualifiers",
    "criteria_keys",
    "reference_hint",
    "sheet_summary",
]


@dataclass(frozen=True)
class Candidate:
    record_id: str
    track: str
    source_file: str
    group_id: str
    style: str
    domain: str
    category: str
    channel: str
    relationship: str
    emotion: str
    persona: str
    region: str
    situation: str
    base_text: str
    text: str
    avoid_examples: list[str]
    provenance: str
    reviewed_by_native: str

    def shuffle_key(self) -> str:
        return hashlib.sha256(f"{self.style}|{self.record_id}".encode("utf-8")).hexdigest()


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    with path.open(encoding="utf-8") as f:
        for line_no, raw in enumerate(f, start=1):
            line = raw.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise SystemExit(f"{path}:{line_no}: invalid JSON ({exc})")
    return records


def load_candidates(data_dir: Path = DATA_DIR) -> list[Candidate]:
    """rewrite(`seed/`·`personas/`)와 generative(`generative/`) 레코드를 후보로 모은다.

    멀티턴(`multiturn/`)은 턴 구조라 이 단일 발화 검수 시트에서는 제외한다.
    """
    out: list[Candidate] = []
    spec = (
        ("rewrite", (data_dir / "seed", data_dir / "personas")),
        ("generative", (data_dir / "generative",)),
    )
    for track, dirs in spec:
        for directory in dirs:
            if not directory.exists():
                continue
            for path in sorted(directory.glob("*.jsonl")):
                rel = path.relative_to(data_dir.parent).as_posix()
                for rec in _load_jsonl(path):
                    text = rec.get("text")
                    style = rec.get("style")
                    rid = rec.get("id")
                    if not (isinstance(text, str) and isinstance(style, str) and isinstance(rid, str)):
                        continue
                    avoided = rec.get("avoid_examples")
                    if not isinstance(avoided, list):
                        avoided = []
                    rbn = rec.get("reviewed_by_native")
                    out.append(
                        Candidate(
                            record_id=rid,
                            track=track,
                            source_file=rel,
                            group_id=str(rec.get("group_id", rid)),
                            style=style,
                            domain=str(rec.get("domain", "")),
                            category=str(rec.get("category", "")),
                            channel=str(rec.get("channel", "")),
                            relationship=str(rec.get("relationship", "")),
                            emotion=str(rec.get("emotion", "")),
                            persona=str(rec.get("persona", "") or ""),
                            region=str(rec.get("region", "") or ""),
                            situation=str(rec.get("situation", "")),
                            base_text=str(rec.get("base_text", "") or ""),
                            text=text,
                            avoid_examples=[str(x) for x in avoided],
                            provenance=str(rec.get("provenance", "")),
                            reviewed_by_native="" if rbn is None else ("true" if rbn else "false"),
                        )
                    )
    return out


def _pick(candidates: list[Candidate], chosen: list[Candidate]) -> Candidate | None:
    if not candidates:
        return None
    used_channels = {c.channel for c in chosen}
    used_domains = {c.domain for c in chosen}
    used_personas = {c.persona for c in chosen if c.persona}
    used_regions = {c.region for c in chosen if c.region and c.region != "standard"}
    used_files = {c.source_file for c in chosen}
    used_groups = {c.group_id for c in chosen}

    def score(c: Candidate) -> int:
        s = 0
        if c.channel and c.channel not in used_channels:
            s += 100
        if c.domain and c.domain not in used_domains:
            s += 40
        if c.persona and c.persona not in used_personas:
            s += 30
        if c.region and c.region != "standard" and c.region not in used_regions:
            s += 30
        if c.source_file not in used_files:
            s += 15
        if c.group_id and c.group_id not in used_groups:
            s += 10
        return s

    # 같은 상황(group_id)은 최대한 피하고, 점수 내림차순·해시키 오름차순으로 결정적 선택.
    return min(
        candidates,
        key=lambda c: (
            0 if (c.group_id and c.group_id not in used_groups) else 1,
            -score(c),
            c.shuffle_key(),
            c.record_id,
        ),
    )


def select_style_candidates(
    candidates: Iterable[Candidate],
    per_style: int = PER_STYLE,
) -> dict[str, list[Candidate]]:
    """말투별로 rewrite 1건 + generative (per_style-1)건을 다양성 기준으로 고른다."""
    by_style: dict[str, list[Candidate]] = {}
    for c in candidates:
        by_style.setdefault(c.style, []).append(c)
    if len(by_style) != EXPECTED_STYLES:
        raise SystemExit(f"expected {EXPECTED_STYLES} styles, found {len(by_style)}")

    selected: dict[str, list[Candidate]] = {}
    for style in sorted(by_style):
        pool = sorted(by_style[style], key=lambda c: (c.shuffle_key(), c.record_id))
        chosen: list[Candidate] = []
        chooser = _pick
        gen_channels = {c.channel for c in pool if c.track == "generative"}
        rewrite_pool = [c for c in pool if c.track == "rewrite"]
        # rewrite가 generative에 없는 채널을 갖고 있으면 그 채널을 우선 선택해 채널 다양성을 확보한다.
        rare_channel = [c for c in rewrite_pool if c.channel and c.channel not in gen_channels]
        first = _pick(rare_channel or rewrite_pool, chosen)
        if first is not None:
            chosen.append(first)
        while len(chosen) < per_style:
            picked = chooser([c for c in pool if c.track == "generative" and c not in chosen], chosen)
            if picked is None:
                picked = chooser([c for c in pool if c not in chosen], chosen)
            if picked is None:
                break
            chosen.append(picked)
        if len(chosen) != per_style:
            raise SystemExit(f"style {style}: only {len(chosen)} candidates available")
        selected[style] = chosen
    return selected


def _csv_text(columns: list[str], rows: list[dict[str, str]]) -> str:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=columns, lineterminator="\n", quoting=csv.QUOTE_MINIMAL)
    writer.writeheader()
    for row in rows:
        writer.writerow({col: row.get(col, "") for col in columns})
    # Excel에서 한글이 깨지지 않도록 UTF-8 BOM을 붙인다(apply 스크립트는 utf-8-sig로 읽음).
    return "\ufeff" + buf.getvalue()


def build_sheet_rows(selected: dict[str, list[Candidate]]) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for style in sorted(selected):
        for c in selected[style]:
            rows.append(
                {
                    "record_id": c.record_id,
                    "track": c.track,
                    "source_file": c.source_file,
                    "style": c.style,
                    "domain": c.domain,
                    "category": c.category,
                    "channel": c.channel,
                    "relationship": c.relationship,
                    "emotion": c.emotion,
                    "persona": c.persona,
                    "region": c.region,
                    "situation": c.situation,
                    "base_text": c.base_text,
                    "current_text": c.text,
                    "avoid_examples": " | ".join(c.avoid_examples),
                    "current_provenance": c.provenance,
                    "current_reviewed_by_native": c.reviewed_by_native,
                    "approved": "",
                    "edited_text": "",
                    "reviewer": "",
                    "review_notes": "",
                }
            )
    return rows


def render_sheet_markdown(selected: dict[str, list[Candidate]]) -> str:
    lines: list[str] = [
        "# 인간 검수용 골든 후보 — 36개 말투 × 3건 = 108건",
        "",
        "이 파일은 **읽기용 미리보기**입니다. 실제 검수·승인은 같은 내용의 CSV",
        "`eval/human_golden_candidates_styles_108.csv`를 표 계산 프로그램에서 열어",
        "`edited_text`(필요 시)와 `approved`(승인 시 TRUE)를 채운 뒤",
        "`scripts/apply_human_golden.py`로 반영하세요. 자세한 절차는 `eval/HUMAN_GOLDEN_GUIDE.md` 참고.",
        "",
        "- 현재 모든 후보의 `provenance`는 `synthetic_edited`입니다. **사람이 실제로 검수·승인한 뒤에만** `human`으로 바뀝니다.",
        "- 후보 구성: 말투별 rewrite 1건 + generative 2건. 채널·도메인·페르소나·지역·상황이 겹치지 않도록 결정적으로 골랐습니다.",
        "- CSV의 `approved` 열은 비어 있습니다. 검수하지 않은 행은 절대 승인 표시하지 마세요.",
        "",
    ]
    for style in sorted(selected):
        lines += [f"## `{style}` ({len(selected[style])}건)", ""]
        for idx, c in enumerate(selected[style], start=1):
            lines.append(f"### {idx}. `{c.record_id}` — {c.track} · {c.channel} · {c.domain} / {c.category}")
            lines.append("")
            lines.append(f"- 출처: `{c.source_file}`")
            meta = [f"관계: {c.relationship}", f"감정: {c.emotion}"]
            if c.persona:
                meta.append(f"페르소나: {c.persona}")
            if c.region:
                meta.append(f"지역: {c.region}")
            lines.append("- " + " · ".join(meta))
            lines.append(f"- 상황: {c.situation}")
            if c.base_text:
                lines.append(f"- 원문(`base_text`): {c.base_text}")
            lines.append(f"- 현재 대사(`current_text`): **{c.text}**")
            if c.avoid_examples:
                lines.append("- 피해야 할 표현: " + " / ".join(f"`{x}`" for x in c.avoid_examples))
            lines.append(f"- 현재 provenance: `{c.provenance}`")
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def load_unseen_reference(path: Path = UNSEEN_SRC) -> list[dict[str, Any]]:
    return _load_jsonl(path)


def build_unseen_rows(records: list[dict[str, Any]]) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for rec in records:
        criteria = rec.get("rubric_criteria", [])
        keys = [str(c.get("key", "")) for c in criteria if isinstance(c, dict)]
        disqualifiers = rec.get("disqualifiers", [])
        sheet_summary = str(rec.get("sheet_summary", ""))
        rows.append(
            {
                "eval_id": str(rec.get("eval_id", "")),
                "sheet_id": str(rec.get("sheet_id", "")),
                "style": str(rec.get("style", "")),
                "worldview": str(rec.get("worldview", "")),
                "situation": str(rec.get("situation", "")),
                "intent": str(rec.get("intent", "")),
                "disqualifiers": " | ".join(str(x) for x in disqualifiers),
                "criteria_keys": " | ".join(keys),
                "reference_hint": str(rec.get("reference_hint", "")),
                "sheet_summary": " | ".join(line.strip() for line in sheet_summary.splitlines() if line.strip()),
            }
        )
    return rows


def render_unseen_markdown(records: list[dict[str, Any]]) -> str:
    by_sheet: dict[str, list[dict[str, Any]]] = {}
    for rec in records:
        by_sheet.setdefault(str(rec.get("sheet_id", "")), []).append(rec)
    lines: list[str] = [
        "# `eval/unseen_60_rubric.jsonl` 평가 프롬프트 레퍼런스 (60건)",
        "",
        "`eval_unseen` 캐릭터 시트 20종 × 3개 상황 = 60건의 블라인드 평가 프롬프트를 읽기 쉽게 정리한 파일입니다.",
        "원본은 `eval/unseen_60_rubric.jsonl`이며, 채점 절차는 `eval/RUBRIC.md`, 편집용 표는",
        "`eval/unseen_60_reference.csv`를 참고하세요. 이 문서는 평가셋을 수정하지 않습니다.",
        "",
    ]
    for sheet_id in sorted(by_sheet):
        recs = by_sheet[sheet_id]
        first = recs[0]
        lines.append(f"## `{sheet_id}` — `{first.get('style', '')}` · {first.get('worldview', '')} ({len(recs)}건)")
        lines.append("")
        sheet_summary = str(first.get("sheet_summary", ""))
        if sheet_summary:
            lines.append("```text")
            lines.extend(sheet_summary.splitlines())
            lines.append("```")
            lines.append("")
        for rec in recs:
            lines.append(f"### `{rec.get('eval_id', '')}`")
            lines.append("")
            lines.append(f"- 상황: {rec.get('situation', '')}")
            lines.append(f"- 의도: {rec.get('intent', '')}")
            lines.append(f"- 참고 힌트: {rec.get('reference_hint', '')}")
            disqualifiers = rec.get("disqualifiers", [])
            if disqualifiers:
                lines.append("- 즉시 0점(disqualifiers): " + ", ".join(f"`{x}`" for x in disqualifiers))
            criteria = rec.get("rubric_criteria", [])
            if isinstance(criteria, list) and criteria:
                names = ", ".join(
                    f"{c.get('criterion', '')}(`{c.get('key', '')}`)" for c in criteria if isinstance(c, dict)
                )
                lines.append(f"- 루브릭 기준: {names}")
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def build_all(data_dir: Path = DATA_DIR) -> dict[Path, str]:
    candidates = load_candidates(data_dir)
    selected = select_style_candidates(candidates)
    sheet_rows = build_sheet_rows(selected)
    if len(sheet_rows) != EXPECTED_SHEET_ROWS:
        raise SystemExit(f"expected {EXPECTED_SHEET_ROWS} sheet rows, got {len(sheet_rows)}")
    unseen = load_unseen_reference()
    if len(unseen) != EXPECTED_UNSEEN_ROWS:
        raise SystemExit(f"expected {EXPECTED_UNSEEN_ROWS} unseen rows, got {len(unseen)}")
    unseen_rows = build_unseen_rows(unseen)
    return {
        SHEET_CSV: _csv_text(SHEET_COLUMNS, sheet_rows),
        SHEET_MD: render_sheet_markdown(selected),
        UNSEEN_CSV: _csv_text(UNSEEN_COLUMNS, unseen_rows),
        UNSEEN_MD: render_unseen_markdown(unseen),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="v1.0.1 인간 검수용 골든 후보 108건 + 60건 평가 레퍼런스 생성")
    ap.add_argument("--data-dir", type=Path, default=DATA_DIR)
    ap.add_argument("--check", action="store_true", help="파일을 쓰지 않고 기존 산출물과 일치하는지만 확인")
    args = ap.parse_args(argv)

    outputs = build_all(args.data_dir)
    if args.check:
        stale = []
        for path, text in outputs.items():
            if not path.exists() or path.read_text(encoding="utf-8") != text:
                stale.append(path.relative_to(ROOT).as_posix())
        if stale:
            print("STALE: " + ", ".join(stale), file=sys.stderr)
            return 1
        print(f"OK: {len(outputs)} human-golden/reference artifacts are up to date")
        return 0

    for path, text in outputs.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        print(f"Wrote {path.relative_to(ROOT).as_posix()} ({path.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
