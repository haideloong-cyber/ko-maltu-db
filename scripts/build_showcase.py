#!/usr/bin/env python3
"""ko-maltu-db 쇼케이스 산출물 생성 — 36개 말투 Before → After (GIF · 갤러리 PNG · docs/SHOWCASE.md).

`data/`의 **사람 검수(`provenance: "human"`) 리라이트 레코드 36건**(36개 말투 × 1건,
`base_text` → `text`)을 원문 그대로 읽어 세 산출물을 결정적으로 만든다.

  1. docs/assets/style_before_after_showcase.gif — 대표 12개 말투의 Before → After 전환 애니메이션
  2. docs/assets/style_gallery_36.png          — 36개 말투 전체 Before → After 고해상도 포스터
  3. docs/SHOWCASE.md                          — 36개 말투 표 + 실측 지표 + 정직한 한계

이미지 렌더링에는 Pillow(PIL)와 한글 폰트(Noto Sans CJK KR 등)가 필요하다.
SHOWCASE.md는 표준 라이브러리만으로 만들 수 있다(`--md-only`).

사용:
    python3 scripts/build_showcase.py             # 세 산출물 모두 생성
    python3 scripts/build_showcase.py --check     # 저장된 산출물과 바이트 일치 확인
    python3 scripts/build_showcase.py --md-only   # SHOWCASE.md만 생성 (Pillow 불필요)
"""

from __future__ import annotations

import argparse
import io
import json
import os
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
ASSETS_DIR = ROOT / "docs" / "assets"
GIF_PATH = ASSETS_DIR / "style_before_after_showcase.gif"
GALLERY_PATH = ASSETS_DIR / "style_gallery_36.png"
SHOWCASE_MD = ROOT / "docs" / "SHOWCASE.md"

RELEASE_VERSION = "v1.6.1"
DATASET_VERSION = "v1.6.0"
# v1.6.1 시점 전체 unittest 수 (구 939 + tests/test_showcase_and_skills.py 신규분).
# 테스트를 더하거나 줄이면 이 값만 고친다.
TESTS_COUNT = 955

# ---------------------------------------------------------------------------
# 36개 말투 메타데이터 — taxonomy.md 표 그대로 (한국어 이름 · 그룹)
# ---------------------------------------------------------------------------
STYLE_ORDER: list[tuple[str, str, str]] = [
    # (style, 한국어 이름, 그룹)
    ("polite_neutral", "기본 해요체", "일상 18종"),
    ("polite_warm", "다정한 해요체", "일상 18종"),
    ("formal_deferential", "합쇼체(정중)", "일상 18종"),
    ("formal_soft", "부드러운 비즈니스체", "일상 18종"),
    ("casual_friend", "편한 친구 반말", "일상 18종"),
    ("casual_playful", "장난기 반말", "일상 18종"),
    ("casual_blunt", "시크·담백 반말", "일상 18종"),
    ("casual_shy", "소심·조심스러운 말투", "일상 18종"),
    ("chat_short", "메신저 단축체", "일상 18종"),
    ("senior_warm", "다정한 어른 말투", "일상 18종"),
    ("senior_blunt", "투박한 어른 말투", "일상 18종"),
    ("energetic_extrovert", "하이텐션 외향형", "일상 18종"),
    ("dry_logical", "건조한 논리형", "일상 18종"),
    ("empathy_care", "공감·위로형", "일상 18종"),
    ("witty_deadpan", "무표정 위트형", "일상 18종"),
    ("customer_support", "친절한 상담원체", "일상 18종"),
    ("historical_gentle", "사극/하오체", "일상 18종"),
    ("robot_concise", "간결한 기계/비서체", "일상 18종"),
    ("elder_grandma", "정겨운 할머니", "캐릭터·사투리 12종"),
    ("elder_grandpa", "구수한 할아버지", "캐릭터·사투리 12종"),
    ("market_merchant", "전통시장/동네 상인", "캐릭터·사투리 12종"),
    ("taxi_driver", "베테랑 택시기사", "캐릭터·사투리 12종"),
    ("parttime_clerk", "편의점/카페 알바", "캐릭터·사투리 12종"),
    ("boss_oldschool", "옛날 감성 부장님/선배", "캐릭터·사투리 12종"),
    ("teen_casual", "10대/학생 구어", "캐릭터·사투리 12종"),
    ("dialect_gyeongsang", "경상도 사투리", "캐릭터·사투리 12종"),
    ("dialect_jeolla", "전라도 사투리", "캐릭터·사투리 12종"),
    ("dialect_chungcheong", "충청도 사투리", "캐릭터·사투리 12종"),
    ("dialect_gangwon", "강원도 사투리", "캐릭터·사투리 12종"),
    ("dialect_jeju", "제주도 사투리", "캐릭터·사투리 12종"),
    ("historical_king", "사극·조선 왕", "콘셉트 6종"),
    ("historical_scholar", "조선 선비", "콘셉트 6종"),
    ("chuuni_dramatic", "중2병", "콘셉트 6종"),
    ("sports_caster", "스포츠 중계 캐스터", "콘셉트 6종"),
    ("developer_slang", "개발자", "콘셉트 6종"),
    ("office_meme", "직장인 드립/슬랙 톤", "콘셉트 6종"),
]
STYLE_NAMES: dict[str, str] = {s: ko for s, ko, _ in STYLE_ORDER}
STYLE_GROUPS: dict[str, str] = {s: g for s, _, g in STYLE_ORDER}

# GIF에 담을 대표 12개 말투 (Before → After 대비가 뚜렷한 순서)
GIF_FEATURED: list[str] = [
    "dialect_jeolla",
    "dialect_gyeongsang",
    "historical_king",
    "chuuni_dramatic",
    "sports_caster",
    "developer_slang",
    "elder_grandma",
    "customer_support",
    "teen_casual",
    "boss_oldschool",
    "dialect_jeju",
    "robot_concise",
]

# ---------------------------------------------------------------------------
# 실측 지표 (v1.6.0 데이터 기준 · 모두 저장소 산출물로 검증된 값)
# ---------------------------------------------------------------------------
METRICS: list[tuple[str, str, str]] = [
    ("말투(style)", "36종", "일상 18 · 캐릭터·사투리 12 · 콘셉트 6 (`taxonomy.md`)"),
    ("레코드", "10,866건 · 데이터 JSONL 39개", "`python3 scripts/validate.py` → `OK: 10866 records across 39 file(s)`"),
    ("캐릭터 시트", "100종 (train 80 · eval_unseen 20)", "`data/sheets/virtual_sheets_*.jsonl`"),
    ("사람 검수 골든셋 (`human`)", "108건 = 36개 말투 × 3건", "원문 통과 94 + 직접 수정 14 · `reviewed_by_native: true`"),
    ("`synthetic_edited`", "10,758건", "`human: 108 / synthetic_edited: 10,758` — 정직 태깅"),
    ("`avoid_examples`", "20,476 / 20,476 고유 (중복 0)", "v1.5.3에서 중복 268쌍 → 0"),
    ("DPO 선호도 페어", "28,605페어 · 시트 위반 8,581(30.00%)", "train 23,694 / eval_unseen 4,911"),
    ("`eval_style.py --self-test`", "골드 3지표 모두 100.0% (5,000/5,000)", "`avoid_examples` 회피 · 스타일 어미 적합 · `base_text` 복사 회피"),
    ("자동 테스트", f"{TESTS_COUNT}개 PASS", "`python3 -m unittest discover -s tests` (v1.6.1 시점)"),
]

# v1.4.2 → v1.6.0 실측 개선 (CHANGELOG · QUALITY_AUDIT 원문 수치)
IMPROVEMENTS: list[tuple[str, str, str]] = [
    ("역할 반전 교정", "981레코드(v1.5.1) → 잔여 95건(v1.5.2)", "상황↔대사 화자 뒤바뀜 0건 · 경험 주체 역전 56건(v1.5.4)"),
    ("`avoid_examples` 중복", "268 → 0 (v1.5.3)", "20,476 / 20,476 전량 고유"),
    ("`avoid_examples` 0.9+ 유사쌍", "766 → 3쌍 (최고 0.987)", "v1.5.4 766 → v1.5.5 280 → v1.5.6 90 → v1.5.7 26 → v1.5.8 3"),
    ("DPO `rejected` 첫 글자 top-1", "이 1,022(4.31%) → 저 424(1.79%)", "고유 첫 글자 411 → 438 (v1.5.6 → v1.6.0)"),
    ("DPO `rejected` 첫 어절 top-1", "안녕하세요 1.60% → 제가 184(0.78%)", "고유 첫 어절 2,138 → 2,552 · `dup_rejected` 0"),
    ("DPO `taboo_word` 상황 인지 fallback", "697(35.6%) → 1,396쌍(71.2%)", "fallback 문장 761 → 1,130종 · 최대 반복 13 → 6"),
    ("DPO `ending_mismatch` 길이 초과", "319 → 0 (v1.5.5)", "시트 위반 4종 `rejected_over_max` · `chosen_over_max` · 위반 미검출 0"),
    ("직업 페르소나 템플릿 누수", "45건 → 0 (v1.5.6)", "생성형 응대자 화법 150건(v1.5.5) · 직업 템플릿 45건(v1.5.6) 전수 교정"),
    ("누수 감사 임계치 0.92 이상", "30쌍 → 7쌍 (최고 0.9630)", "v1.4.2 준중복 23쌍 정비 · 이후 7쌍은 의도된 병렬 변이로 분류"),
    ("사람 검수 골든셋", "human 0건 → 108건 (v1.5.0)", "36개 전 말투 × 3건 · `golden_108_v1.5.1.jsonl` 회귀 스냅샷"),
]

LIMITATIONS: list[str] = [
    "4B~8B 모델의 학습 전(base) / LoRA SFT(sft) / SFT+DPO(dpo) 실측 점수는 이 작업 환경에 GPU가 없어 **미실행(TBD)**입니다. "
    "`eval/BENCHMARK.md`의 결과표는 추정치 없이 TBD 그대로 두었습니다. 재현 스크립트는 `eval/run_baseline.py`·`scripts/eval_predictions.py`에 있습니다.",
    "`eval_style.py --self-test`의 100.0%는 **데이터셋 골드 문장**을 예측으로 넣었을 때의 경량 규칙 휴리스틱 점수입니다. "
    "모델 성능이나 사람의 자연스러움 평가 점수가 아닙니다.",
    "`human` 108건은 김재현님이 직접 검수한 골든셋이고, 나머지 10,758건은 `provenance: \"synthetic_edited\"`로 정직하게 태깅되어 있습니다.",
]

# 아래 이미지 색상 팔레트 (RGB)
BG = (11, 18, 32)
PANEL = (19, 28, 46)
PANEL_BEFORE = (17, 25, 41)
PANEL_AFTER = (20, 35, 58)
BORDER = (34, 48, 74)
INK = (241, 245, 249)
MUTED = (148, 163, 184)
DIM = (100, 116, 139)
ACCENT = {
    "일상 18종": (56, 189, 248),
    "캐릭터·사투리 12종": (167, 139, 250),
    "콘셉트 6종": (245, 158, 11),
}
WHITE = (255, 255, 255)


# ---------------------------------------------------------------------------
# 데이터 로드
# ---------------------------------------------------------------------------
def load_showcase_pairs(data_dir: Path = DATA_DIR) -> list[dict[str, Any]]:
    """사람 검수(human) 리라이트 레코드 36건을 말투 순서대로 돌려준다."""
    found: dict[str, dict[str, Any]] = {}
    for path in sorted(data_dir.rglob("*.jsonl")):
        rel = path.relative_to(data_dir).parts
        if rel and rel[0] in ("sheets", "human_regression"):
            continue
        with path.open(encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                rec = json.loads(line)
                if rec.get("provenance") == "human" and isinstance(rec.get("base_text"), str) and isinstance(rec.get("text"), str):
                    style = rec.get("style")
                    if style in STYLE_NAMES and style not in found:
                        found[style] = rec
    missing = [s for s, _, _ in STYLE_ORDER if s not in found]
    if missing:
        raise SystemExit(f"human 리라이트 레코드가 없는 말투: {missing}")
    pairs = []
    for style, ko_name, group in STYLE_ORDER:
        rec = found[style]
        pairs.append({
            "style": style,
            "ko_name": ko_name,
            "group": group,
            "id": rec["id"],
            "before": rec["base_text"],
            "after": rec["text"],
        })
    return pairs


# ---------------------------------------------------------------------------
# Pillow · 폰트 도우미
# ---------------------------------------------------------------------------
def _require_pil():
    try:
        from PIL import Image, ImageDraw, ImageFont  # type: ignore
    except Exception as exc:  # pragma: no cover - Pillow 미설치 환경 안내
        raise SystemExit(
            "Pillow(PIL)가 필요합니다: `pip install pillow` 후 다시 실행하세요 "
            f"(SHOWCASE.md만 필요하면 --md-only). 원인: {exc}"
        )
    return Image, ImageDraw, ImageFont


def _find_font(preferred: str) -> str:
    candidates = [
        os.environ.get("KO_MALTU_FONT", ""),
        "/usr/share/fonts/pickle-hwp/" + preferred,
        "/usr/share/fonts/opentype/noto/" + preferred,
        "/usr/share/fonts/truetype/noto/" + preferred,
        "/usr/share/fonts/truetype/custom/" + preferred,
        "/System/Library/Fonts/AppleSDGothicNeo.ttc",
        "/Library/Fonts/AppleSDGothicNeo.ttc",
        "C:/Windows/Fonts/malgun.ttf",
        "C:/Windows/Fonts/malgunbd.ttf",
    ]
    for c in candidates:
        if c and Path(c).exists():
            return c
    raise SystemExit(f"한글 폰트를 찾지 못했습니다({preferred}). KO_MALTU_FONT 환경변수로 경로를 지정하세요.")


def _wrap(text: str, font, max_width: float) -> list[str]:
    """공백 기준 줄바꿈(긴 토큰은 글자 단위로 쪼갬)."""
    words = text.split(" ")
    lines: list[str] = []
    cur = ""
    for word in words:
        cand = word if not cur else cur + " " + word
        if font.getlength(cand) <= max_width:
            cur = cand
            continue
        if cur:
            lines.append(cur)
            cur = ""
        if font.getlength(word) <= max_width:
            cur = word
            continue
        buf = ""
        for ch in word:
            if font.getlength(buf + ch) <= max_width or not buf:
                buf += ch
            else:
                lines.append(buf)
                buf = ch
        cur = buf
    if cur or not lines:
        lines.append(cur)
    return lines


def _rounded_rect(draw, box, radius: int, fill=None, outline=None, width: int = 1):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def _badge_pills(draw, x: int, y: int, badges: list[tuple[str, str]], font_num, font_lbl, height: int = 44) -> int:
    """[36 Styles] [100 Sheets] … 배지 줄을 그린다."""
    for num, label in badges:
        num_w = font_num.getlength(num)
        lbl_w = font_lbl.getlength(label)
        w = int(num_w + lbl_w + 36)
        _rounded_rect(draw, (x, y, x + w, y + height), height // 2, fill=PANEL, outline=BORDER, width=1)
        draw.text((x + 14, y + height // 2), num, font=font_num, fill=INK, anchor="lm")
        draw.text((x + 14 + num_w + 7, y + height // 2), label, font=font_lbl, fill=MUTED, anchor="lm")
        x += w + 10
    return x


# ---------------------------------------------------------------------------
# 1. 갤러리 PNG (36개 말투 전체 포스터)
# ---------------------------------------------------------------------------
def render_gallery(pairs: list[dict[str, Any]]) -> bytes:
    Image, ImageDraw, ImageFont = _require_pil()
    sans_path = _find_font("NotoSansCJKkr-Regular.ttf")
    serif_path = _find_font("NotoSerifCJKkr-Regular.ttf") if Path("/usr/share/fonts/pickle-hwp/NotoSerifCJKkr-Regular.ttf").exists() else sans_path

    W = 1800
    M = 64
    f_kicker = ImageFont.truetype(sans_path, 22)
    f_title = ImageFont.truetype(serif_path, 60)
    f_sub = ImageFont.truetype(sans_path, 25)
    f_badge_num = ImageFont.truetype(sans_path, 26)
    f_badge_lbl = ImageFont.truetype(sans_path, 19)
    f_col = ImageFont.truetype(sans_path, 20)
    f_group = ImageFont.truetype(sans_path, 26)
    f_name = ImageFont.truetype(sans_path, 24)
    f_code = ImageFont.truetype(sans_path, 15)
    f_label = ImageFont.truetype(sans_path, 15)
    f_before = ImageFont.truetype(sans_path, 22)
    f_after = ImageFont.truetype(sans_path, 22)
    f_footer = ImageFont.truetype(sans_path, 17)

    # 레이아웃 계산
    LEFT_W = 330
    GAP = 18
    BEFORE_X = M + LEFT_W + GAP
    BEFORE_W = 600
    AFTER_X = BEFORE_X + BEFORE_W + GAP
    AFTER_W = W - M - AFTER_X
    PAD = 22
    LINE_H = 33

    rows_layout: list[dict[str, Any]] = []
    y = 0
    header_h = 330
    col_header_h = 56
    y = header_h + col_header_h
    for group in ("일상 18종", "캐릭터·사투리 12종", "콘셉트 6종"):
        group_rows = []
        band_y = y
        y += 58  # 그룹 밴드
        for p in [q for q in pairs if q["group"] == group]:
            blines = _wrap(p["before"], f_before, BEFORE_W - 2 * PAD)
            alines = _wrap(p["after"], f_after, AFTER_W - 2 * PAD - 8)
            n = max(len(blines), len(alines))
            h = max(84, n * LINE_H + 62)
            group_rows.append({**p, "blines": blines, "alines": alines, "y": y, "h": h})
            y += h + 10
        rows_layout.append({"group": group, "y": band_y, "rows": group_rows})
        y += 22
    footer_h = 70
    H = y + footer_h

    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    # 헤더
    d.text((M, 46), "KO-MALTU-DB · DATA SHOWCASE", font=f_kicker, fill=(56, 189, 248))
    d.text((M, 78), "같은 뜻, 36가지 한국어 말투", font=f_title, fill=INK, stroke_width=1, stroke_fill=INK)
    d.text((M, 164), "사람이 직접 검수한 human 골든셋(108건)에서 — 건조한 표준문(Before)이 한국어 말투(After)로 바뀌는 실제 데이터", font=f_sub, fill=MUTED)
    badges = [("36", "Styles"), ("100", "Sheets"), ("10,866", "Records"), ("108", "Human-reviewed"), (f"{TESTS_COUNT:,}", "Tests")]
    _badge_pills(d, M, 210, badges, f_badge_num, f_badge_lbl, height=48)
    d.text((M, 274), f"데이터 v{DATASET_VERSION.lstrip('v')} · 모든 Before/After 문장은 data/ 원문 그대로(수정 없음) · CC-BY-4.0", font=f_footer, fill=DIM)

    # 열 머리글
    hy = header_h
    _rounded_rect(d, (M, hy, W - M, hy + 42), 10, fill=PANEL, outline=BORDER, width=1)
    d.text((M + 24, hy + 21), "말투 (style)", font=f_col, fill=MUTED, anchor="lm")
    d.text((BEFORE_X + PAD, hy + 21), "BEFORE · 건조한 표준문 (base_text)", font=f_col, fill=MUTED, anchor="lm")
    d.text((AFTER_X + PAD, hy + 21), "AFTER · 말투 적용 (text)", font=f_col, fill=INK, anchor="lm")

    for sec in rows_layout:
        accent = ACCENT[sec["group"]]
        gy = sec["y"]
        d.rectangle((M, gy + 10, M + 6, gy + 42), fill=accent)
        d.text((M + 20, gy + 26), sec["group"], font=f_group, fill=accent if False else INK, anchor="lm", stroke_width=0)
        d.text((M + 20 + f_group.getlength(sec["group"]) + 14, gy + 26), f"· {len(sec['rows'])}개 말투", font=f_sub, fill=DIM, anchor="lm")
        for row in sec["rows"]:
            ry, rh = row["y"], row["h"]
            # 왼쪽 말투 이름
            d.text((M, ry + 16), row["ko_name"], font=f_name, fill=INK)
            d.text((M, ry + 50), row["style"], font=f_code, fill=accent)
            d.text((M, ry + rh - 22), f"{row['id']}", font=f_code, fill=DIM)
            # BEFORE 패널
            _rounded_rect(d, (BEFORE_X, ry, BEFORE_X + BEFORE_W, ry + rh), 12, fill=PANEL_BEFORE, outline=BORDER, width=1)
            d.text((BEFORE_X + PAD, ry + 14), "BEFORE", font=f_label, fill=DIM)
            for i, ln in enumerate(row["blines"]):
                d.text((BEFORE_X + PAD, ry + 38 + i * LINE_H), ln, font=f_before, fill=(176, 190, 210))
            # AFTER 패널
            _rounded_rect(d, (AFTER_X, ry, AFTER_X + AFTER_W, ry + rh), 12, fill=PANEL_AFTER, outline=accent, width=1)
            d.rectangle((AFTER_X, ry + 12, AFTER_X + 5, ry + rh - 12), fill=accent)
            d.text((AFTER_X + PAD + 8, ry + 14), f"AFTER · {row['style']}", font=f_label, fill=accent)
            for i, ln in enumerate(row["alines"]):
                d.text((AFTER_X + PAD + 8, ry + 38 + i * LINE_H), ln, font=f_after, fill=INK)

    fy = H - footer_h + 14
    d.line((M, fy, W - M, fy), fill=BORDER, width=1)
    d.text((M, fy + 18), "출처: data/ (provenance: human, 36개 말투 × 1건) · github.com/haideloong-cyber/ko-maltu-db · 생성: scripts/build_showcase.py", font=f_footer, fill=DIM)
    d.text((W - M, fy + 18), "ko-maltu-db", font=f_code, fill=(56, 189, 248), anchor="ra")

    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


# ---------------------------------------------------------------------------
# 2. Before → After 애니메이션 GIF (대표 12개 말투)
# ---------------------------------------------------------------------------
def _gif_frame(Image, ImageDraw, ImageFont, fonts, pair: dict[str, Any], idx: int, total: int, fade: float, static_after: bool):
    """fade 0.0 = BEFORE만, 1.0 = AFTER만. 그 사이는 교차 페이드."""
    W, H = 1000, 600
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    f_title, f_badge_num, f_badge_lbl, f_chip, f_code, f_label, f_before, f_after, f_idx = fonts

    # 헤더: 제목 + 배지
    d.text((40, 26), "ko-maltu-db · 36가지 말투", font=f_title, fill=INK)
    d.text((40, 64), "같은 뜻을 말투만 바꿔서 — Before → After", font=f_badge_lbl, fill=MUTED)
    _badge_pills(d, 40, 92, [("36", "Styles"), ("100", "Sheets"), ("10,866", "Records"), (f"{TESTS_COUNT:,}", "Tests"),
                            (f"v{DATASET_VERSION.lstrip('v')}", "data")], f_badge_num, f_badge_lbl, height=36)

    accent = ACCENT[pair["group"]]
    # 카드
    cx0, cy0, cx1, cy1 = 40, 152, W - 40, H - 70
    _rounded_rect(d, (cx0, cy0, cx1, cy1), 20, fill=PANEL, outline=accent, width=2)

    # 카드 상단: 말투 이름 + 그룹 + 번호
    d.text((cx0 + 28, cy0 + 26), pair["ko_name"], font=f_chip, fill=INK)
    kw = f_chip.getlength(pair["ko_name"])
    d.text((cx0 + 28 + kw + 14, cy0 + 33), pair["style"], font=f_code, fill=accent)
    d.text((cx1 - 28, cy0 + 30), f"{idx + 1:02d} / {total:02d}", font=f_idx, fill=DIM, anchor="ra")

    inner_x = cx0 + 28
    inner_w = cx1 - cx0 - 56

    # BEFORE 블록 (교차 페이드로 어두워짐)
    b_col = (int(176 + (86 - 176) * fade), int(190 + (100 - 190) * fade), int(210 + (116 - 210) * fade))
    d.text((inner_x, cy0 + 74), "BEFORE · 건조한 표준문", font=f_label, fill=DIM)
    blines = _wrap(pair["before"], f_before, inner_w)
    by = cy0 + 100
    for i, ln in enumerate(blines):
        d.text((inner_x, by + i * 36), ln, font=f_before, fill=b_col)

    # 가운데 화살표
    ay = cy0 + 100 + max(len(blines), 2) * 36 + 18
    arrow_col = (int(100 + (245 - 100) * fade), int(116 + (158 - 116) * fade), int(139 + (11 - 139) * fade))
    d.text((cx0 + (cx1 - cx0) // 2, ay), "▼  말투 적용", font=f_label, fill=arrow_col, anchor="mm")

    # AFTER 블록 (fade 만큼 나타남)
    alines = _wrap(pair["after"], f_after, inner_w - 6)
    a_col = (int(19 + (241 - 19) * fade), int(28 + (245 - 28) * fade), int(46 + (249 - 46) * fade))
    lab_col = (int(60 + (accent[0] - 60) * fade), int(74 + (accent[1] - 74) * fade), int(100 + (accent[2] - 100) * fade))
    d.text((inner_x, ay + 26), f"AFTER · {pair['style']}", font=f_label, fill=lab_col)
    # AFTER 영역 배경
    box_top = ay + 46
    box_bot = min(cy1 - 22, box_top + len(alines) * 42 + 24)
    box_fill = (int(19 + (20 - 19) * fade), int(28 + (35 - 28) * fade), int(46 + (58 - 46) * fade))
    _rounded_rect(d, (inner_x - 12, box_top, cx1 - 28, box_bot), 12, fill=box_fill,
                  outline=(int(34 + (accent[0] - 34) * fade), int(48 + (accent[1] - 48) * fade), int(74 + (accent[2] - 74) * fade)), width=1)
    for i, ln in enumerate(alines):
        d.text((inner_x, box_top + 12 + i * 42), ln, font=f_after, fill=a_col)

    # 하단 진행 막대
    bar_x0, bar_x1, bar_y = 40, W - 40, H - 38
    seg_gap = 6
    seg_w = (bar_x1 - bar_x0 - seg_gap * (total - 1)) / total
    for i in range(total):
        sx0 = bar_x0 + i * (seg_w + seg_gap)
        if i < idx:
            col = (71, 85, 105)
        elif i == idx:
            col = accent
        else:
            col = (30, 41, 59)
        _rounded_rect(d, (sx0, bar_y, sx0 + seg_w, bar_y + 6), 3, fill=col)
    return img


def render_gif(pairs: list[dict[str, Any]]) -> bytes:
    Image, ImageDraw, ImageFont = _require_pil()
    sans_path = _find_font("NotoSansCJKkr-Regular.ttf")
    pair_by_style = {p["style"]: p for p in pairs}
    featured = [pair_by_style[s] for s in GIF_FEATURED]

    fonts = (
        ImageFont.truetype(sans_path, 28),   # title
        ImageFont.truetype(sans_path, 20),   # badge num
        ImageFont.truetype(sans_path, 15),   # badge lbl / sub
        ImageFont.truetype(sans_path, 30),   # chip (말투 이름)
        ImageFont.truetype(sans_path, 18),   # code
        ImageFont.truetype(sans_path, 16),   # label
        ImageFont.truetype(sans_path, 27),   # before
        ImageFont.truetype(sans_path, 29),   # after
        ImageFont.truetype(sans_path, 17),   # index
    )

    frames: list[Any] = []
    durations: list[int] = []
    total = len(featured)
    for i, pair in enumerate(featured):
        # BEFORE 홀드
        fr = _gif_frame(Image, ImageDraw, ImageFont, fonts, pair, i, total, 0.0, False)
        frames.append(fr.convert("P", palette=Image.ADAPTIVE, colors=64))
        durations.append(1000)
        # 교차 페이드 4단계
        for step in (0.25, 0.5, 0.75, 1.0):
            fr = _gif_frame(Image, ImageDraw, ImageFont, fonts, pair, i, total, step, step >= 1.0)
            frames.append(fr.convert("P", palette=Image.ADAPTIVE, colors=64))
            durations.append(90)
        # AFTER 홀드 (프레임 재사용 — 마지막 페이드 프레임)
        durations[-1] = 2100

    buf = io.BytesIO()
    frames[0].save(
        buf,
        format="GIF",
        save_all=True,
        append_images=frames[1:],
        duration=durations,
        loop=0,
        optimize=True,
        disposal=2,
    )
    return buf.getvalue()


# ---------------------------------------------------------------------------
# 3. docs/SHOWCASE.md
# ---------------------------------------------------------------------------
def _md_escape(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def render_showcase_md(pairs: list[dict[str, Any]]) -> str:
    repo = "https://github.com/haideloong-cyber/ko-maltu-db"
    zip_url = f"{repo}/releases/download/{RELEASE_VERSION}/ko-maltu-db-skills-{RELEASE_VERSION}.zip"
    lines: list[str] = []
    lines += [
        f"# ko-maltu-db 쇼케이스 — 36가지 말투 Before → After ({DATASET_VERSION})",
        "",
        "같은 뜻의 건조한 표준문(`base_text`)이 36가지 한국어 말투(`text`)로 바뀌는 실제 데이터입니다. "
        "아래 모든 Before/After 쌍은 **사람이 직접 검수한 `provenance: \"human\"` 골든셋 108건**에서 36개 말투 대표 1건씩(총 36건)을 "
        "**원문 그대로** 옮겼습니다.",
        "",
        "![36가지 말투 Before → After 애니메이션](assets/style_before_after_showcase.gif)",
        "",
        "![36가지 말투 한눈에 보기](assets/style_gallery_36.png)",
        "",
        "> 생성 스크립트: `python3 scripts/build_showcase.py` (이미지 산출물 `--check`, SHOWCASE.md는 `--md-only`) · "
        f"PNG `docs/assets/style_gallery_36.png` · GIF `docs/assets/style_before_after_showcase.gif`",
        "",
        "## 한눈에 보는 실측 수치",
        "",
        "| 항목 | 값 | 근거 |",
        "| --- | --- | --- |",
    ]
    for name, value, src in METRICS:
        lines.append(f"| {name} | **{value}** | {src} |")
    lines += [
        "",
        f"### v1.4.2 → v{DATASET_VERSION.lstrip('v')} 개선 (실측)",
        "",
        "| 항목 | 전후 | 비고 |",
        "| --- | --- | --- |",
    ]
    for name, value, note in IMPROVEMENTS:
        lines.append(f"| {name} | **{value}** | {note} |")
    lines += [
        "",
        "## 36개 말투 전체 Before → After",
        "",
        f"총 36개 말투 · 출처는 `data/`의 `provenance: \"human\"` 리라이트 레코드 36건(말투당 1건)입니다.",
        "",
        "| # | 말투 (style) | 이름 | 그룹 | Before — 건조한 표준문 | After — 말투 적용 |",
        "| ---: | --- | --- | --- | --- | --- |",
    ]
    for i, p in enumerate(pairs, start=1):
        lines.append(
            f"| {i} | `{p['style']}` | {p['ko_name']} | {p['group']} | {_md_escape(p['before'])} | {_md_escape(p['after'])} |"
        )
    lines += [
        "",
        "## 정직한 한계",
        "",
    ]
    for item in LIMITATIONS:
        lines.append(f"- {item}")
    lines += [
        "",
        "## 바로 써 보기",
        "",
        f"- **원클릭 스킬 ZIP**: [`ko-maltu-db-skills-{RELEASE_VERSION}.zip`]({zip_url}) — 100개 캐릭터 시트를 Claude · ChatGPT · Cursor에 바로 얹는 규칙·프롬프트 카드 번들.",
        "- **파이썬 한 줄**: `python3 -m ko_maltu prompt casual_friend --emotion playful --k 3`",
        "- **이미지 다시 만들기**: `python3 scripts/build_showcase.py` · `python3 scripts/build_skill_bundle.py`",
        "- **전체 문서**: [README.md](../README.md) · [CHANGELOG.md](../CHANGELOG.md) · [eval/QUALITY_AUDIT_v1.6.0.md](../eval/QUALITY_AUDIT_v1.6.0.md)",
        "- **라이선스**: 데이터·문서 CC-BY-4.0 · 코드 MIT (출처: ko-maltu-db, haideloong-cyber)",
        "",
    ]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="ko-maltu-db 36개 말투 Before → After 쇼케이스 생성")
    ap.add_argument("--check", action="store_true", help="저장된 산출물과 일치하는지 확인만 하고 쓰지 않는다")
    ap.add_argument("--md-only", action="store_true", help="SHOWCASE.md만 생성(Pillow 불필요)")
    ap.add_argument("--data-dir", type=Path, default=DATA_DIR)
    args = ap.parse_args(argv)

    pairs = load_showcase_pairs(args.data_dir)
    outputs: dict[Path, bytes] = {}
    outputs[SHOWCASE_MD] = render_showcase_md(pairs).encode("utf-8")
    if not args.md_only:
        outputs[GALLERY_PATH] = render_gallery(pairs)
        outputs[GIF_PATH] = render_gif(pairs)

    if args.check:
        bad = []
        for path, data in outputs.items():
            if not path.exists():
                bad.append(f"MISSING {path.relative_to(ROOT)}")
            elif path.read_bytes() != data:
                bad.append(f"DIFF {path.relative_to(ROOT)}")
        if bad:
            print("SHOWCASE CHECK FAILED:")
            for b in bad:
                print("  -", b)
            return 1
        print(f"OK: {len(outputs)} showcase file(s) match (pairs={len(pairs)}, tests={TESTS_COUNT})")
        return 0

    for path, data in outputs.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        print(f"wrote {path.relative_to(ROOT)} ({len(data):,} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
