#!/usr/bin/env python3
"""ko-maltu-db v1.6.1 시각화 차트 4종 생성 (표준 라이브러리만, 순수 SVG).

외부 패키지(matplotlib 등) 없이 `data/`의 현재 데이터를 읽어
`docs/assets/` 아래에 SVG 4종을 결정적으로 만든다.

  1. style_distribution.svg   — 36개 말투 분포 (레코드 text + 멀티턴 턴 발화 수)
  2. channel_track_matrix.svg — 트랙 × 채널(spoken/chat/email) 매트릭스
  3. provenance_coverage.svg  — human 108(36개 전 스타일) vs synthetic_edited 10,758 구성
  4. quality_trajectory.svg   — v1.3.2 → v1.6.1 핵심 품질 지표 추이

사용:
    python3 scripts/generate_charts.py            # docs/assets/*.svg 생성
    python3 scripts/generate_charts.py --check    # 기존 산출물과 일치 확인
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from html import escape
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUT_DIR = ROOT / "docs" / "assets"
EVAL_DIR = ROOT / "eval"

FONT = "'Apple SD Gothic Neo', 'Noto Sans KR', 'Malgun Gothic', 'NanumGothic', sans-serif"
INK = "#1f2933"
MUTED = "#5b6770"
GRID = "#e3e8ee"
BLUE = "#3f6fb5"
BLUE_LIGHT = "#a9c3e6"
TEAL = "#2f8f83"
ORANGE = "#d9822b"
RED = "#c0504d"
PURPLE = "#7b5ea7"

# v1.5.5 시점 자동 테스트 수(신규 tests/test_v1_5_5.py 포함). 다른 값으로 바꿀 때 여기만 수정한다.
TESTS_V152 = 734  # v1.5.4 시점 누적 테스트 수(구 테스트가 GC.TESTS_V152·TESTS_V154를 참조)
TESTS_V153 = 700
TESTS_V154 = TESTS_V152
TESTS_V155 = 767  # v1.5.5 시점 전체 unittest 수
TESTS_V156 = 803  # v1.5.6 시점 전체 unittest 수
TESTS_V157 = 833  # v1.5.7 시점 전체 unittest 수 (tests/test_v1_5_7.py +30)
TESTS_V158 = 866  # v1.5.8 시점 전체 unittest 수 (tests/test_v1_5_8.py +33)
TESTS_V159 = 901  # v1.5.9 시점 전체 unittest 수 (tests/test_v1_5_9.py +35)
TESTS_V160 = 939  # v1.6.0 시점 전체 unittest 수 (tests/test_v1_6_0.py +38)
TESTS_V161 = 955  # v1.6.1 시점 전체 unittest 수 (tests/test_showcase_and_skills.py +16)


def _attr(text: str) -> str:
    return escape(str(text), quote=True)


def _svg_open(width: int, height: int, title: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" role="img" aria-label="{_attr(title)}">\n'
        f"<title>{escape(title)}</title>\n"
        f'<rect x="0" y="0" width="{width}" height="{height}" fill="#ffffff"/>\n'
        f'<g font-family="{FONT}" fill="{INK}">\n'
    )


def _text(x: float, y: float, s: str, size: int = 13, fill: str = INK, weight: str = "400",
          anchor: str = "start") -> str:
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" '
        f'font-weight="{weight}" text-anchor="{anchor}">{escape(str(s))}</text>\n'
    )


def _rect(x: float, y: float, w: float, h: float, fill: str, rx: float = 3, opacity: float = 1.0) -> str:
    return (
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w, 0):.1f}" height="{max(h, 0):.1f}" '
        f'fill="{fill}" rx="{rx}" opacity="{opacity}"/>\n'
    )


# ---------------------------------------------------------------------------
# 데이터 집계
# ---------------------------------------------------------------------------
def load_records(data_dir: Path = DATA_DIR) -> list[tuple[str, dict[str, Any]]]:
    """(subdir, record) 목록 — 시트·human_regression 폴더는 제외한다."""
    out: list[tuple[str, dict[str, Any]]] = []
    for path in sorted(data_dir.rglob("*.jsonl")):
        rel = path.relative_to(data_dir).parts
        if rel and rel[0] in ("sheets", "human_regression"):
            continue
        sub = rel[0] if rel else ""
        with path.open(encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    out.append((sub, json.loads(line)))
    return out


TRACK_LABEL = {
    "rewrite": "Track A · 리라이트",
    "generative": "Track B · 생성형",
    "multiturn": "Track C · 멀티턴(턴)",
    "emotion_matrix": "Track E · 감정 변주",
    "adversarial": "Track F · 거친 입력 방어",
}


def collect(data_dir: Path = DATA_DIR) -> dict[str, Any]:
    records = load_records(data_dir)
    style_counts: Counter[str] = Counter()
    style_only_records: Counter[str] = Counter()  # 레코드 style 필드 기준(Track C 대화 단위 포함)
    channel_matrix: dict[str, Counter[str]] = defaultdict(Counter)
    prov = Counter()
    human_detail = Counter()
    for sub, rec in records:
        if sub in ("seed", "personas"):
            track = "rewrite"
        elif sub == "generative":
            track = "generative"
        elif sub in ("emotion_matrix", "adversarial"):
            track = sub
        else:
            track = "multiturn"  # data/multiturn (long_horizon 포함)
        prov[rec.get("provenance", "(미기재)")] += 1
        if rec.get("provenance") == "human":
            human_detail[f"track:{track}"] += 1
            human_detail[f"channel:{rec.get('channel')}"] += 1
            human_detail["styles:" + str(rec.get("style"))] += 1
        turns = rec.get("turns")
        if isinstance(turns, list) and turns:
            for t in turns:
                if isinstance(t, dict):
                    style_counts[t.get("style") or rec.get("style")] += 1
                    channel_matrix[track][rec.get("channel") or "unknown"] += 1
            if isinstance(rec.get("style"), str):
                style_only_records[rec["style"]] += 1
            continue
        if isinstance(rec.get("style"), str):
            style_counts[rec["style"]] += 1
            style_only_records[rec["style"]] += 1
        channel_matrix[track][rec.get("channel") or "unknown"] += 1
    return {
        "records": records,
        "style_counts": style_counts,
        "style_only_records": style_only_records,
        "channel_matrix": channel_matrix,
        "provenance": prov,
        "human_detail": human_detail,
    }


# ---------------------------------------------------------------------------
# 1. style_distribution.svg
# ---------------------------------------------------------------------------
def chart_style_distribution(data: dict[str, Any]) -> str:
    counts: Counter[str] = data["style_counts"]
    items = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    total_utt = sum(counts.values())
    width, top, row_h = 1000, 118, 21
    height = top + row_h * len(items) + 46
    parts = [_svg_open(width, height, "ko-maltu-db 36개 말투 분포")]
    parts.append(_text(32, 40, "36개 말투 분포", 24, weight="700"))
    parts.append(_text(32, 64, f"발화 수 기준 — 레코드 text 9,800 + 멀티턴·긴호흡 턴 3,552 = {total_utt:,}건 (v1.6.1)", 13, MUTED))
    parts.append(_text(32, 84, "막대 길이 = 해당 말투의 발화 수(레코드+턴). 막대 끝 숫자가 실제 건수.", 12, MUTED))

    x0, bar_max = 232, 610
    max_v = max(v for _, v in items)
    # 세로 격자
    for frac in (0.25, 0.5, 0.75, 1.0):
        gx = x0 + bar_max * frac
        parts.append(f'<line x1="{gx:.1f}" y1="{top - 4}" x2="{gx:.1f}" y2="{top + row_h * len(items)}" stroke="{GRID}" stroke-width="1"/>\n')
        parts.append(_text(gx, top - 10, f"{int(round(max_v * frac)):,}", 10, MUTED, anchor="middle"))
    for i, (style, n) in enumerate(items):
        y = top + i * row_h
        w = bar_max * n / max_v
        color = BLUE if i >= 3 else TEAL
        parts.append(_text(x0 - 10, y + 15, f"{i + 1:2d}. {style}", 12, INK, anchor="end"))
        parts.append(_rect(x0, y + 3, w, row_h - 7, color, rx=2.5))
        parts.append(_text(x0 + w + 6, y + 15, f"{n:,}", 11, MUTED))
    parts.append(_text(32, height - 16, "데이터: data/ (v1.6.1 · 내용은 v1.6.0과 동일) · 생성: scripts/generate_charts.py (순수 SVG, 표준 라이브러리만)", 11, MUTED))
    parts.append("</g>\n</svg>\n")
    return "".join(parts)


# ---------------------------------------------------------------------------
# 2. channel_track_matrix.svg
# ---------------------------------------------------------------------------
def chart_channel_track_matrix(data: dict[str, Any]) -> str:
    cm = data["channel_matrix"]
    tracks = ["rewrite", "generative", "multiturn", "emotion_matrix", "adversarial"]
    channels = ["spoken", "chat", "email"]
    width, height = 1000, 430
    parts = [_svg_open(width, height, "트랙 × 채널 분포 매트릭스")]
    parts.append(_text(32, 40, "트랙 × 채널 분포", 24, weight="700"))
    parts.append(_text(32, 64, "행 = 트랙(A 리라이트·B 생성형·C 멀티턴 턴·E 감정 변주·F 거친 입력 방어), 열 = 채널(spoken/chat/email). 셀 색 = 행 안 비율.", 12, MUTED))
    x0, y0 = 250, 112
    cw, rh = 170, 52
    # 헤더
    for j, ch in enumerate(channels):
        parts.append(_text(x0 + j * cw + cw / 2, y0 - 12, ch, 13, MUTED, weight="700", anchor="middle"))
    parts.append(_text(x0 + 3 * cw + 60, y0 - 12, "합계", 13, MUTED, weight="700", anchor="start"))
    for i, tr in enumerate(tracks):
        y = y0 + i * rh
        row = cm.get(tr, Counter())
        tot = sum(row.values()) or 1
        parts.append(_text(x0 - 14, y + rh / 2 + 4, TRACK_LABEL.get(tr, tr), 13, INK, anchor="end"))
        for j, ch in enumerate(channels):
            n = row.get(ch, 0)
            share = n / tot
            # 흰→파랑 계열 명도
            base = 0.16 + 0.74 * share
            fill = f"rgb({int(255 - (255 - 63) * base)},{int(255 - (255 - 111) * base)},{int(255 - (255 - 181) * base)})"
            tx = "#ffffff" if share > 0.45 else INK
            parts.append(_rect(x0 + j * cw + 4, y + 4, cw - 8, rh - 8, fill, rx=4))
            parts.append(_text(x0 + j * cw + cw / 2, y + rh / 2 + 4, f"{n:,}", 14, tx, weight="700", anchor="middle"))
            parts.append(_text(x0 + j * cw + cw / 2, y + rh / 2 + 19, f"{share * 100:.0f}%", 10, tx, anchor="middle"))
        parts.append(_text(x0 + 3 * cw + 60, y + rh / 2 + 4, f"{sum(row.values()):,}", 14, INK, weight="700"))
    parts.append(_text(32, height - 14, "Track C·E·F는 대화 단위가 아니라 턴(발화) 단위로 셌다 · 생성: scripts/generate_charts.py", 11, MUTED))
    parts.append("</g>\n</svg>\n")
    return "".join(parts)


# ---------------------------------------------------------------------------
# 3. provenance_coverage.svg
# ---------------------------------------------------------------------------
def chart_provenance_coverage(data: dict[str, Any]) -> str:
    prov = data["provenance"]
    hd = data["human_detail"]
    human = prov.get("human", 0)
    syn = prov.get("synthetic_edited", 0)
    total = human + syn
    width, height = 1000, 470
    parts = [_svg_open(width, height, "provenance 구성 — human 108 vs synthetic_edited 10,758")]
    parts.append(_text(32, 40, "provenance 구성 — human 108 vs synthetic_edited 10,758", 24, weight="700"))
    parts.append(_text(32, 64, "검수 108건은 36개 말투 × 3건(리라이트 1 + 생성형 2). 나머지는 정직하게 synthetic_edited로 표기.", 12, MUTED))

    # 전체 비율 막대(10,866건)
    bx, by, bw, bh = 32, 92, 936, 46
    hw = bw * human / total
    parts.append(_rect(bx, by, bw, bh, "#dde5ee", rx=6))
    parts.append(_rect(bx, by, max(hw, 5), bh, TEAL, rx=6))
    parts.append(_text(bx + bw * syn / total / 2, by + 29, f"synthetic_edited  {syn:,}건 ({(100 * syn / total):.1f}%)", 14, INK, weight="700", anchor="middle"))
    # human 라벨은 막대 오른쪽 위 화살표 주석
    parts.append(f'<line x1="{bx + bw - 2:.1f}" y1="{by + bh + 6}" x2="{bx + bw - 40:.1f}" y2="{by + bh + 26}" stroke="{TEAL}" stroke-width="1.5"/>\n')
    parts.append(_text(bx + bw - 40, by + bh + 40, f"human 108건 ({100 * human / total:.1f}%) →", 12, TEAL, weight="700", anchor="end"))

    # human 108 구성 패널
    px, py = 32, 196
    parts.append(_rect(px, py, 440, 224, "#f5f8fb", rx=8))
    parts.append(_text(px + 18, py + 28, "human 108건 구성", 16, weight="700"))
    human_styles = sum(1 for k in hd if k.startswith("styles:") and hd[k] > 0)
    rw = hd.get("track:rewrite", 0)
    ge = hd.get("track:generative", 0)
    lines = [
        f"· 36개 전 말투 × 3건 = 108건 (커버리지 {human_styles}/36 = {human_styles / 36 * 100:.0f}%)",
        f"· 리라이트 {rw}건 + 생성형 {ge}건",
        "· 검수 결과: 원문 통과 94건 + 사람 직접 수정 14건",
        f"· 채널: spoken {hd.get('channel:spoken', 0)} · chat {hd.get('channel:chat', 0)} · email {hd.get('channel:email', 0)}",
        "· v1.5.1 8건 · v1.5.2 95건 · v1.5.3 43건 · v1.5.4 경험·역할 반전 56건 · avoid 머리말 2,448건 · v1.5.5 응대자 화법 150건 · avoid 반복 가족 452건 · v1.5.6 직업 템플릿 누수 45건 · avoid 반복 가족 189건 · v1.5.7 avoid 0.9+ 63쌍 교체 · 첫 글자 이/아/오 분산 1,003항목 · v1.5.8 taboo 문맥 fallback 99→395종 · avoid 0.9+ 23쌍 교체 · 14자 끝말 재분산 1,453항목 · v1.5.9 14자 끝말 캡 40 여유(최대 36) · avoid 첫 어절/첫 글자 분산 · taboo 상황 인지 fallback 697쌍 · v1.6.0 avoid 선두·첫 글자 변주 2,389항목 · taboo 상황 인지 fallback 1,396쌍(71.2%) · DPO 첫 글자/첫 어절 분산",
    ]
    for i, ln in enumerate(lines):
        parts.append(_text(px + 18, py + 58 + i * 28, ln, 13, INK))

    # synthetic_edited 구성 패널
    qx = 492
    parts.append(_rect(qx, py, 476, 224, "#f5f8fb", rx=8))
    parts.append(_text(qx + 18, py + 28, "synthetic_edited 10,758건 구성", 16, weight="700"))
    slines = [
        "· Track A 리라이트 5,000 − human 36 = 4,964건",
        "· Track B 생성형 4,600 − human 72 = 4,528건",
        "· Track C 멀티턴 1,040 대화 · Track D 긴 호흡 26 대화",
        "· Track E 감정 변주 100건 · Track F 거친 입력 방어 100건",
        "· 캐릭터 시트 100종(별도) — 전부 synthetic_edited",
    ]
    for i, ln in enumerate(slines):
        parts.append(_text(qx + 18, py + 58 + i * 28, ln, 13, INK))

    parts.append(_text(32, height - 16, "데이터: data/ (v1.6.1 · 내용은 v1.6.0과 동일) · provenance는 모든 레코드에 명시 · 생성: scripts/generate_charts.py", 11, MUTED))
    parts.append("</g>\n</svg>\n")
    return "".join(parts)


# ---------------------------------------------------------------------------
# 4. quality_trajectory.svg
# ---------------------------------------------------------------------------
def chart_quality_trajectory() -> str:
    versions = ["v1.3.2", "v1.4.2", "v1.4.4", "v1.5.0", "v1.5.1", "v1.5.2", "v1.5.3", "v1.5.4", "v1.5.5", "v1.5.6", "v1.5.7", "v1.5.8", "v1.5.9", "v1.6.0", "v1.6.1"]
    panels = [
        ("자동 테스트 수 (unittest)", [441, 516, 571, 610, 640, 668, TESTS_V153, TESTS_V154, TESTS_V155, TESTS_V156, TESTS_V157, TESTS_V158, TESTS_V159, TESTS_V160, TESTS_V161], BLUE, "{:,}", True),
        ("spoken 웃음 꼬리(,ㅋ·,ㅎ) 잔존", [113, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0], RED, "{:,}", False),
        ("누수 감사 임계치(0.92) 이상 쌍", [30, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7], ORANGE, "{:,}", False),
        ("방언 레코드 region 누락", [13, 13, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0], PURPLE, "{:,}", False),
        ("사람 검수 골든 레코드(human)", [0, 0, 0, 108, 108, 108, 108, 108, 108, 108, 108, 108, 108, 108, 108], TEAL, "{:,}", True),
    ]
    width = 1000
    top = 118
    ph, gap = 96, 18
    height = top + len(panels) * (ph + gap) + 56
    parts = [_svg_open(width, height, "v1.3.2 → v1.6.1 핵심 품질 지표 추이")]
    parts.append(_text(32, 40, "v1.3.2 → v1.6.1 핵심 품질 지표 추이", 24, weight="700"))
    parts.append(_text(32, 64, "각 패널의 세로축은 0 ~ 그 지표의 최댓값. 점 위 숫자가 해당 버전의 실측값(하락 지표는 낮을수록 개선).", 12, MUTED))

    x0, x1 = 310, 900
    n = len(versions)
    xs = [x0 + (x1 - x0) * i / (n - 1) for i in range(n)]
    # 버전 축 라벨은 마지막 패널 아래에
    for pi, (title, vals, color, fmt, _) in enumerate(panels):
        y = top + pi * (ph + gap)
        parts.append(_rect(24, y, width - 48, ph, "#f7f9fc", rx=8))
        parts.append(_text(40, y + 26, title, 14, INK, weight="700"))
        vmax = max(vals) or 1
        base_y = y + ph - 16
        top_y = y + 16
        span = base_y - top_y
        # 기준선
        parts.append(f'<line x1="{x0}" y1="{base_y:.1f}" x2="{x1}" y2="{base_y:.1f}" stroke="{GRID}" stroke-width="1"/>\n')
        parts.append(_text(x0 - 10, top_y + 4, f"{vmax:,}", 10, MUTED, anchor="end"))
        parts.append(_text(x0 - 10, base_y + 3, "0", 10, MUTED, anchor="end"))
        pts = []
        for i, v in enumerate(vals):
            py = base_y - span * (v / vmax)
            pts.append((xs[i], py, v))
        poly = " ".join(f"{px:.1f},{py:.1f}" for px, py, _ in pts)
        parts.append(f'<polyline points="{poly}" fill="none" stroke="{color}" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round"/>\n')
        for i, (px, py, v) in enumerate(pts):
            parts.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="4.5" fill="#ffffff" stroke="{color}" stroke-width="2.5"/>\n')
            parts.append(_text(px, py - 9, fmt.format(v), 11, color, weight="700", anchor="middle"))
        # 첫/끝 강조
        parts.append(_text(xs[0], y + ph - 2, "시작", 9, MUTED, anchor="middle"))
        parts.append(_text(xs[-1], y + ph - 2, "v1.6.1", 9, MUTED, anchor="middle"))
    # 공통 x축 버전 라벨
    ax_y = top + len(panels) * (ph + gap) + 8
    for i, v in enumerate(versions):
        parts.append(_text(xs[i], ax_y, v, 12, INK, weight="700" if i == n - 1 else "400", anchor="middle"))
    parts.append(_text(32, height - 14, "출처: CHANGELOG.md·eval/QUALITY_AUDIT_v1.6.0.md · 생성: scripts/generate_charts.py", 11, MUTED))
    parts.append("</g>\n</svg>\n")
    return "".join(parts)


def build_all(data_dir: Path = DATA_DIR) -> dict[Path, str]:
    data = collect(data_dir)
    return {
        OUT_DIR / "style_distribution.svg": chart_style_distribution(data),
        OUT_DIR / "channel_track_matrix.svg": chart_channel_track_matrix(data),
        OUT_DIR / "provenance_coverage.svg": chart_provenance_coverage(data),
        OUT_DIR / "quality_trajectory.svg": chart_quality_trajectory(),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="ko-maltu-db v1.6.1 시각화 차트 4종(순수 SVG) 생성")
    ap.add_argument("--check", action="store_true", help="파일을 쓰지 않고 기존 산출물과 일치 확인")
    ap.add_argument("--data-dir", type=Path, default=DATA_DIR)
    ap.add_argument("--out-dir", type=Path, default=OUT_DIR)
    args = ap.parse_args(argv)
    outputs = build_all(args.data_dir)
    if args.out_dir != OUT_DIR:
        outputs = {args.out_dir / p.name: t for p, t in outputs.items()}
    if args.check:
        bad = []
        for path, text in outputs.items():
            cur = path.read_text(encoding="utf-8") if path.exists() else None
            if cur != text:
                bad.append(path.name)
        if bad:
            print(f"MISMATCH: {', '.join(bad)}", file=sys.stderr)
            return 1
        print(f"OK: {len(outputs)} chart(s) match")
        return 0
    for path, text in outputs.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        print(f"wrote {path.relative_to(ROOT)} ({len(text.encode('utf-8')):,} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
