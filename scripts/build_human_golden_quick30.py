#!/usr/bin/env python3
"""인간 검수 1호용 빠른 30건 시트를 108건 시트에서 추출한다(v1.5.0 검수 상태 반영).

산출물
------
- eval/human_golden_quick30.csv
    `eval/human_golden_candidates_styles_108.csv`(36개 말투 × 3건)에서 실전에서
    가장 자주 쓰는 핵심 말투 10종 × 3건 = **30건**만 골라낸 편집용 시트.
    열 구성은 108건 시트와 100% 동일하며, v1.5.0부터는 108건 시트의 검수 열
    (`approved`·`edited_text`·`reviewer`·`review_notes`·`current_provenance`·
    `current_text`)을 그대로 비춘다. `scripts/apply_human_golden.py
    --input eval/human_golden_quick30.csv`로 그대로 반영할 수 있다.
- eval/human_golden_quick30.md
    같은 30건의 사람이 바로 읽기 쉬운 미리보기(말투별 3건 + 빠른 승인 체크표).

이 스크립트는 데이터(`data/`)를 절대 수정하지 않는다.

사용:
    python3 scripts/build_human_golden_quick30.py
    python3 scripts/build_human_golden_quick30.py --check   # 기존 산출물과 일치 확인
"""

from __future__ import annotations

import argparse
import csv
import io
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EVAL_DIR = ROOT / "eval"
SOURCE_CSV = EVAL_DIR / "human_golden_candidates_styles_108.csv"
OUT_CSV = EVAL_DIR / "human_golden_quick30.csv"
OUT_MD = EVAL_DIR / "human_golden_quick30.md"
PER_STYLE = 3

# 실전 빈도·용도가 높은 핵심 10종(일상 존댓말·격식·친구 반말·상담·공감·메신저).
# 108건 CSV에 실제로 있는 style 키만 사용한다(polite_apology·work_colleague 등은
# 이 데이터셋의 36종 style에 없음).
QUICK_STYLES: list[tuple[str, str]] = [
    ("polite_warm", "따뜻한 존댓말 — 일상 부탁·문의·감사"),
    ("polite_neutral", "중립 존댓말 — 무난한 안내·사과·초대"),
    ("formal_soft", "부드러운 격식체 — 거래처·업무 이메일"),
    ("casual_friend", "친구 반말 — 가까운 사이 일상 대화"),
    ("casual_playful", "장난스러운 반말 — 농담·리액션·친구 대화"),
    ("casual_blunt", "툭툭 던지는 반말 — 짧고 단호한 대화"),
    ("senior_blunt", "선배·어르신 퉁명조 — 잔소리·직설"),
    ("customer_support", "고객 응대 — 상담원·업체 안내"),
    ("empathy_care", "공감·위로 — 걱정·경청·격려"),
    ("chat_short", "메신저 초단문 — 짧은 주고받기"),
]
EXPECTED_STYLES = [s for s, _ in QUICK_STYLES]
EXPECTED_ROWS = PER_STYLE * len(EXPECTED_STYLES)  # 30

CSV_COLUMNS = [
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
def _is_approved(value: str) -> bool:
    return str(value or "").strip().lower() in {"true", "1", "yes", "y", "t", "승인", "approved", "ok"}


def load_rows(path: Path = SOURCE_CSV) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return [dict(r) for r in csv.DictReader(f)]


def select_rows(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    """108건 시트에서 핵심 10종 × 3건을 그대로 추출한다(검수 열 포함)."""
    by_style: dict[str, list[dict[str, str]]] = {s: [] for s in EXPECTED_STYLES}
    for row in rows:
        style = row.get("style", "")
        if style in by_style:
            by_style[style].append(row)
    out: list[dict[str, str]] = []
    for style in EXPECTED_STYLES:
        picked = by_style[style]
        if len(picked) != PER_STYLE:
            raise ValueError(f"{style}: expected {PER_STYLE} rows, got {len(picked)}")
        for row in picked:
            clean = {col: row.get(col, "") for col in CSV_COLUMNS}
            if clean["current_provenance"] not in ("synthetic_edited", "human"):
                raise ValueError(f"{clean['record_id']}: unexpected provenance {clean['current_provenance']!r}")
            out.append(clean)
    if len(out) != EXPECTED_ROWS or len({r["record_id"] for r in out}) != EXPECTED_ROWS:
        raise ValueError(f"expected {EXPECTED_ROWS} unique rows, got {len(out)}")
    return out


def render_csv(rows: list[dict[str, str]]) -> str:
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf, fieldnames=CSV_COLUMNS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue()


def _md_escape(text: str) -> str:
    return (text or "").replace("|", "\\|").replace("\n", " ").strip()


def render_md(rows: list[dict[str, str]]) -> str:
    n_total = len(rows)
    n_appr = sum(1 for r in rows if _is_approved(r.get("approved")))
    n_edit = sum(1 for r in rows if (r.get("edited_text") or "").strip())
    n_human = sum(1 for r in rows if r.get("current_provenance") == "human")
    lines: list[str] = []
    lines.append("# 인간 검수용 빠른 골든 시트 — 핵심 말투 10종 × 3건 = 30건")
    lines.append("")
    lines.append("이 파일은 **읽기용 미리보기**입니다. 실제 검수·승인은 같은 내용의 CSV")
    lines.append("`eval/human_golden_quick30.csv`를 표 계산 프로그램에서 열어")
    lines.append("`edited_text`(필요 시)와 `approved`(승인 시 TRUE)를 채운 뒤")
    lines.append("`scripts/apply_human_golden.py --input eval/human_golden_quick30.csv`로 반영하세요.")
    lines.append("")
    lines.append("- 원본: `eval/human_golden_candidates_styles_108.csv`(36개 말투 × 3건 = 108건)에서 실전 핵심 10종 × 3건만 결정적으로 추출했습니다.")
    lines.append(
        f"- 검수 현황: **승인 {n_appr}/{n_total}** (원문 통과 {n_appr - n_edit} · 직접 수정 {n_edit}) · `current_provenance: human` {n_human}/{n_total}"
    )
    if n_appr == 0:
        lines.append("- 현재 모든 행은 `current_provenance: synthetic_edited`이며 **`approved`는 전부 빈칸(0/30 승인)**입니다. 사람이 실제로 검수·승인한 행만 `human`으로 바뀝니다.")
    elif n_appr == n_total:
        lines.append("- 30건 모두 사람 검수 완료되어 `current_provenance: human` · `reviewed_by_native: true`입니다. 검수하지 않은 행은 승인 표시하지 마세요.")
    else:
        lines.append(f"- 승인 {n_appr}/{n_total}건만 `human`으로 반영됐습니다. 검수하지 않은 행은 승인 표시하지 마세요.")
    lines.append("- 말투별 구성은 원본과 동일하게 rewrite 1건 + generative 2건입니다. `avoid_examples`는 피해야 할 표현(negative anchor)입니다.")
    lines.append("- 절차·주의 사항은 `eval/HUMAN_GOLDEN_GUIDE.md`를 참고하세요. 재생성·검증은 `python3 scripts/build_human_golden_quick30.py --check`.")
    lines.append("")
    lines.append("## 선정 말투 10종")
    lines.append("")
    lines.append("| 순서 | style | 설명 | 건수 |")
    lines.append("| ---: | --- | --- | ---: |")
    for i, (style, desc) in enumerate(QUICK_STYLES, start=1):
        lines.append(f"| {i} | `{style}` | {desc} | 3 |")
    lines.append("")
    lines.append("## 빠른 승인 체크표 (30건)")
    lines.append("")
    lines.append("| # | record_id | style | track | channel | domain | 상황 | 판정 (approved) | 수정 대사 (edited_text) |")
    lines.append("| ---: | --- | --- | --- | --- | --- | --- | --- | --- |")
    for i, r in enumerate(rows, start=1):
        verdict = "승인" if _is_approved(r.get("approved")) else ""
        edited = (r.get("edited_text") or "").strip()
        lines.append(
            "| {i} | `{rid}` | `{style}` | {track} | {channel} | {domain} | {sit} | {verdict} | {edited} |".format(
                i=i,
                rid=r["record_id"],
                style=r["style"],
                track=r["track"],
                channel=r["channel"],
                domain=r["domain"],
                sit=_md_escape(r["situation"]),
                verdict=verdict,
                edited=_md_escape(edited),
            )
        )
    lines.append("")
    for style, desc in QUICK_STYLES:
        style_rows = [r for r in rows if r["style"] == style]
        lines.append(f"## `{style}` (3건) — {desc}")
        lines.append("")
        for idx, r in enumerate(style_rows, start=1):
            lines.append(
                f"### {idx}. `{r['record_id']}` — {r['track']} · {r['channel']} · {r['domain']} / {r['category']}"
            )
            lines.append("")
            lines.append(f"- 출처: `{r['source_file']}`")
            meta = [f"관계: {r['relationship']}", f"감정: {r['emotion']}"]
            if r.get("persona"):
                meta.append(f"페르소나: {r['persona']}")
            if r.get("region"):
                meta.append(f"지역: {r['region']}")
            lines.append("- " + " · ".join(meta))
            lines.append(f"- 상황: {r['situation']}")
            if r.get("base_text"):
                lines.append(f"- 원문(`base_text`): {r['base_text']}")
            lines.append(f"- 현재 대사(`current_text`): **{r['current_text']}**")
            av = [a.strip() for a in (r.get("avoid_examples") or "").split("|") if a.strip()]
            lines.append("- 피해야 할 표현: " + " / ".join(f"`{a}`" for a in av))
            approved = _is_approved(r.get("approved"))
            edited = (r.get("edited_text") or "").strip()
            if approved:
                status = "승인 (직접 수정)" if edited else "승인 (원문 통과)"
            else:
                status = "미승인"
            reviewer = (r.get("reviewer") or "").strip() or "-"
            lines.append(f"- 검수: **{status}** · reviewer: `{reviewer}` · provenance: `{r.get('current_provenance', '')}`")
            if edited:
                lines.append(f"- 사람 수정 대사(`edited_text`): **{edited}**")
            notes = (r.get("review_notes") or "").strip()
            if notes:
                lines.append(f"- 검수 메모: {notes}")
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def build() -> tuple[str, str, list[dict[str, str]]]:
    rows = select_rows(load_rows())
    return render_csv(rows), render_md(rows), rows


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="v1.3.2 인간 검수용 빠른 30건 시트 생성/검증")
    ap.add_argument("--check", action="store_true", help="기존 산출물과 일치하는지 확인만 함")
    args = ap.parse_args(argv)

    csv_text, md_text, rows = build()
    if args.check:
        ok = True
        for path, expected in ((OUT_CSV, csv_text), (OUT_MD, md_text)):
            if not path.exists():
                print(f"MISSING: {path.relative_to(ROOT)}", file=sys.stderr)
                ok = False
                continue
            actual = path.read_text(encoding="utf-8-sig")
            if actual != expected:
                print(f"STALE: {path.relative_to(ROOT)} (regenerate with python3 scripts/build_human_golden_quick30.py)", file=sys.stderr)
                ok = False
        if ok:
            print(f"OK: human_golden_quick30 up to date ({len(rows)} rows, {len(EXPECTED_STYLES)} styles)")
            return 0
        return 1

    # CSV는 원본 108건 시트와 같이 UTF-8 BOM(utf-8-sig)으로 저장한다.
    OUT_CSV.write_text(csv_text, encoding="utf-8-sig")
    OUT_MD.write_text(md_text, encoding="utf-8")
    print(f"Wrote {OUT_CSV.relative_to(ROOT)} ({len(rows)} rows) and {OUT_MD.relative_to(ROOT)}")
    print("Styles: " + ", ".join(EXPECTED_STYLES))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
