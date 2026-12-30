#!/usr/bin/env python3
"""ko-maltu-db 100시트 원클릭 스킬 ZIP 빌더 (Claude · ChatGPT · Cursor).

`data/sheets/`의 캐릭터 시트 100종(train 80 + eval_unseen 20)과 36개 말투 규칙·사람 검수
few-shot 예시를 묶어 Claude Skill / ChatGPT Custom GPT·Projects / Cursor Rules에
바로 얹을 수 있는 ZIP을 결정적으로 만든다. 표준 라이브러리만 사용한다.

산출물(기본 `dist/skills/ko-maltu-db-skills-<version>.zip`):
    README.md                             1분 설치 가이드 (한국어 · English)
    index.json                            100시트 × 36말투 인덱스
    claude/SKILL.md                       Claude Skill 정의 (YAML frontmatter)
    claude/CLAUDE.md                      Claude Code 프로젝트 메모리
    claude/sheets/cs001.md ~ cs100.md     시트별 프롬프트 카드 100장
    chatgpt/INSTRUCTIONS.md               Custom GPT / 프로젝트 지침 요약
    chatgpt/ko_maltu_100_sheets.md        100시트 업로드용 마크다운 팩
    chatgpt/ko_maltu_100_sheets.json      100시트 구조화 JSON 팩
    cursor/.cursorrules                   Cursor 프로젝트 룰
    cursor/.cursor/rules/ko-maltu-style.mdc  Cursor MDC 룰
    styles/36_styles.md · .json           36개 말투 규칙 + human Before → After 예시

사용:
    python3 scripts/build_skill_bundle.py             # ZIP 생성
    python3 scripts/build_skill_bundle.py --check     # 저장된 ZIP과 바이트 일치 확인
    python3 scripts/build_skill_bundle.py --out PATH  # 다른 경로에 생성
    python3 scripts/build_skill_bundle.py --list      # ZIP 없이 포함 파일 목록만 출력
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import sys
import zipfile
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
ROOT = SCRIPT_DIR.parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import build_showcase as BS  # noqa: E402  (표준 라이브러리만 쓰는 순수 모듈)
import ko_maltu  # noqa: E402

BUNDLE_VERSION = BS.RELEASE_VERSION          # v1.6.1
DATASET_VERSION = BS.DATASET_VERSION          # v1.6.0
DEFAULT_OUT = ROOT / "dist" / "skills" / f"ko-maltu-db-skills-{BUNDLE_VERSION}.zip"
ZIP_DATE = (2026, 12, 30, 0, 0, 0)
REPO_URL = "https://github.com/haideloong-cyber/ko-maltu-db"
HF_URL = "https://huggingface.co/datasets/haideloong-cyber/ko-maltu-db"

# style → 대표 종결어미·특징 한 줄 (taxonomy.md 요약)
STYLE_SIGNATURE: dict[str, str] = {
    "polite_neutral": "~해요, ~예요, ~인가요? — 초면·일반 서비스의 무난한 해요체",
    "polite_warm": "완충 표현(혹시, 죄송한데) + 부드러운 마무리 — 친한 동료·이웃·단골",
    "formal_deferential": "~합니다, ~습니까?, ~주시겠습니까? — 공식 이메일·보고",
    "formal_soft": "~드릴게요, ~부탁드립니다 — 협업 메신저·실무 연락",
    "casual_friend": "~야, ~어, ~지? 생략과 리듬감 — 동갑·친한 친구",
    "casual_playful": "가벼운 과장, ㅋㅋ, 반문, 리액션 — 아주 친한 친구·연인",
    "casual_blunt": "짧은 단문, 감정 절제, 결론 위주 — 털털한 친구",
    "casual_shy": "망설임(혹시…, 그게…), 완곡한 질문 — 낯가리는 상대",
    "chat_short": "주어/조사 생략, 짧은 호흡(가능?, 잠만) — 카톡·디스코드",
    "senior_warm": "~하게, ~그려, 여유 있는 호흡 — 삼촌·이모·동네 어른",
    "senior_blunt": "짧고 퉁명스럽지만 정이 묻는 표현 — 무뚝뚝한 어른",
    "energetic_extrovert": "감탄사, 밝은 리액션, 높은 에너지 — 분위기 메이커",
    "dry_logical": "사실·근거·우선순위 중심, 감정어 최소 — 분석가·이성적 동료",
    "empathy_care": "감정 먼저 수용(그럴 수 있죠, 고생 많았어요) — 위로·상담",
    "witty_deadpan": "진지한 어조로 가볍게 비트는 농담 — 무표정 위트",
    "customer_support": "명확한 안내 + 대안 제시 + 확인 질문 — CS·예약 응대",
    "historical_gentle": "~하오, ~이오, ~겠소 — 사극 패러디·하오체",
    "robot_concise": "감정어 제거, 핵심만 — 기계·비서체",
    "elder_grandma": "~했어?, ~란다, ~려무나 — 정겨운 할머니",
    "elder_grandpa": "~구먼, ~하게, ~했나? — 구수한 할아버지",
    "market_merchant": "~보세요, ~드셔 보세요 — 전통시장·동네 상인",
    "taxi_driver": "짧고 실무적인 해요체(~죠, ~에요) — 베테랑 택시기사",
    "parttime_clerk": "밝고 간결한 해요체(~해요, ~습니다) — 편의점·카페 알바",
    "boss_oldschool": "거, ~하게, ~했나?, ~야지 — 옛날 감성 부장님·선배",
    "teen_casual": "짧은 반말, 헐, 대박 — 10대·학생 구어",
    "dialect_gyeongsang": "~나?, ~노?, ~이소, ~심더, 묵다·퍼뜩·단디·마이 — 경상도 사투리",
    "dialect_jeolla": "~잉, ~여, ~쇼, 묵다·그려·아따·시방 — 전라도 사투리",
    "dialect_chungcheong": "~유, ~그려유, ~슈, ~겨?, 여까지 — 충청도 사투리",
    "dialect_gangwon": "~우/소, ~시우, ~재?, ~래요?, 마카·고맙소 — 강원도 사투리",
    "dialect_jeju": "~수다, ~수꽈?, ~우다, ~우꽈?, ~ㅂ서, 혼저·호꼼·하영 — 제주도 사투리",
    "historical_king": "과인, ~하거라, ~느니라, 윤허, 무엄 — 사극·조선 왕",
    "historical_scholar": "~하오, ~이옵소서, ~할 터이오 — 조선 선비",
    "chuuni_dramatic": "크큭…, 운명, 어둠, 봉인 — 중2병",
    "sports_caster": "자!, 결정적입니다!, 아~ 여기서! — 스포츠 중계 캐스터",
    "developer_slang": "리팩토링, 핫픽스, 롤백, 빌드, 머지 — 개발자",
    "office_meme": "칼퇴, 월급루팡, 이건 좀…, 넵, 현타 — 직장인 드립·슬랙 톤",
}


# ---------------------------------------------------------------------------
# 데이터 로드
# ---------------------------------------------------------------------------
def load_sheets(root: Path = ROOT) -> list[dict[str, Any]]:
    sheets: list[dict[str, Any]] = []
    for name in ("virtual_sheets_train.jsonl", "virtual_sheets_eval_unseen.jsonl"):
        path = root / "data" / "sheets" / name
        with path.open(encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    sheets.append(json.loads(line))
    sheets.sort(key=lambda s: str(s.get("sheet_id", "")))
    if len(sheets) != 100:
        raise SystemExit(f"캐릭터 시트가 100종이 아닙니다: {len(sheets)}")
    ids = [s["sheet_id"] for s in sheets]
    if len(set(ids)) != 100:
        raise SystemExit("캐릭터 시트 sheet_id 중복이 있습니다")
    return sheets


def load_human_examples(root: Path = ROOT) -> dict[str, list[dict[str, Any]]]:
    """사람 검수(`provenance: human`) 레코드 108건을 style 별로 모은다."""
    out: dict[str, list[dict[str, Any]]] = {}
    for path in sorted((root / "data").rglob("*.jsonl")):
        rel = path.relative_to(root / "data").parts
        if rel and rel[0] in ("sheets", "human_regression"):
            continue
        with path.open(encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                rec = json.loads(line)
                if rec.get("provenance") == "human" and isinstance(rec.get("text"), str):
                    out.setdefault(rec.get("style", ""), []).append(rec)
    for style in out:
        out[style].sort(key=lambda r: str(r.get("id", "")))
    return out


def load_styles() -> list[dict[str, Any]]:
    pairs = {p["style"]: p for p in BS.load_showcase_pairs(BS.DATA_DIR)}
    out = []
    for style, ko_name, group in BS.STYLE_ORDER:
        p = pairs[style]
        out.append({
            "style": style,
            "ko_name": ko_name,
            "group": group,
            "signature": STYLE_SIGNATURE[style],
            "human_before": p["before"],
            "human_after": p["after"],
            "human_record_id": p["id"],
        })
    return out


# ---------------------------------------------------------------------------
# 문자열 조립
# ---------------------------------------------------------------------------
def _palette_snippet() -> str:
    rows = ["| 그룹 | 말투 | 이름 | 대표 종결어미·특징 |", "| --- | --- | --- | --- |"]
    for style, ko_name, group in BS.STYLE_ORDER:
        rows.append(f"| {group} | `{style}` | {ko_name} | {STYLE_SIGNATURE[style]} |")
    return "\n".join(rows)


def _sheet_card(sheet: dict[str, Any], style_info: dict[str, dict[str, Any]], bundle: dict[str, Any], human_examples: list[dict[str, Any]] | None = None) -> str:
    rules = sheet.get("addressing_rules", {}) or {}
    st = style_info.get(sheet.get("style", ""), {})
    lines = [
        f"# {sheet['sheet_id']} · {sheet['name']}",
        "",
        f"- **split**: `{sheet.get('split', '')}` · **style**: `{sheet.get('style', '')}` ({st.get('ko_name', '')} · {st.get('group', '')})",
        f"- **세계관**: {sheet.get('worldview', '')} · **관계**: {sheet.get('relationship', '')}",
        f"- **호칭**: 자칭 `{rules.get('self_term', '')}` / 대상 `{rules.get('target_term', '')}` / 금지 호칭: {', '.join(rules.get('forbidden_terms', []))}",
        f"- **허용 종결어미**: {', '.join(sheet.get('allowed_endings', []))} · **금지 종결어미**: {', '.join(sheet.get('forbidden_endings', []))}",
        f"- **금기어**: {', '.join(sheet.get('taboo_words', []))} · **최대 문장 길이**: {sheet.get('max_sentence_chars', '')}자",
        f"- **예시 대사**: {sheet.get('sample_line', '')}",
        "",
        "## 시스템 프롬프트 (그대로 붙여넣기)",
        "",
        "```text",
        bundle["system_prompt"],
        "```",
        "",
    ]
    if st:
        lines += [
            f"## 같은 말투 규칙 — {st['style']} ({st['ko_name']})",
            "",
            f"- {st['signature']}",
            f"- 사람 검수 Before → After: `{st['human_before']}` → **{st['human_after']}** (`{st['human_record_id']}`, provenance: human)",
            "",
        ]
    if human_examples:
        lines += ["## 사람 검수(human) 예시", ""]
        for i, ex in enumerate(human_examples, start=1):
            sit = ex.get("situation") or ex.get("category") or ""
            lines.append(f"{i}. ({sit}) → {ex.get('text', '')}")
        lines.append("")
    return "\n".join(lines)


def _claude_skill_md(sheets: list[dict[str, Any]], styles: list[dict[str, Any]]) -> str:
    return "\n".join([
        "---",
        "name: ko-maltu-db",
        "description: 한국어 캐릭터 말투 100종(캐릭터 시트 cs001~cs100)과 36가지 말투 규칙으로 대사를 쓰고 고칠 때 사용. Use when writing or rewriting Korean dialogue in a specific character persona, dialect, or style from ko-maltu-db (100 character sheets, 36 styles).",
        "---",
        "",
        "# ko-maltu-db — 한국어 캐릭터 말투 100시트 스킬",
        "",
        f"한국어 말투 데이터셋 **ko-maltu-db {DATASET_VERSION}**의 캐릭터 시트 **100종**(train 80 + eval_unseen 20)과 **36개 말투 규칙**입니다. "
        "사용자가 특정 캐릭터·직업·사투리·말투로 한국어 대사를 요청하면 이 스킬의 시트 카드를 찾아 규칙을 그대로 지키며 씁니다.",
        "",
        "## 언제 쓰나",
        "",
        "- 한국어 대사·채팅·편지·게임 캐릭터 대사를 특정 말투로 써 달라고 할 때",
        "- 시트 번호(`cs001`~`cs100`)나 이름(예: 세탁소 직원, 조선 왕, 전라도 사투리)을 말할 때",
        "- 말투를 고칠 때 (번역투 제거, 종결어미·호칭·금기어 교정)",
        "",
        "## 찾는 법",
        "",
        "1. `index.json`에서 `sheet_id`·`style`·`name` 검색 (예: 사용자가 \"세탁소\" → `cs001`, \"판타지\" → `index.json`의 worldview 필터).",
        "2. 해당 `claude/sheets/<sheet_id>.md`를 읽고 **시스템 프롬프트**와 규칙을 따른다.",
        "3. 시트 번호가 없으면 요청과 가장 가까운 `style`을 고르고, `styles/36_styles.md`의 규칙을 적용한다.",
        "",
        "## 모든 응답에 지킬 규칙 (시트 공통)",
        "",
        "- 시트의 `allowed_endings`로 문장을 끝내고 `forbidden_endings`는 쓰지 않는다.",
        "- `addressing_rules.forbidden_terms`(예: 당신, 귀하)를 호칭으로 쓰지 않고 `self_term`/`target_term`을 지킨다.",
        "- `taboo_words`(세계관 밖 단어·현대 슬랭)를 쓰지 않는다.",
        "- 문장 하나는 `max_sentence_chars`를 넘기지 않는다.",
        "- 번역투(하는 것이 가능합니다, 당신은 ~할 수 있습니다, 것으로 보입니다)와 AI 설명조를 쓰지 않는다.",
        "- 말투 표지(과인, 크큭, 방언 어미 등)는 1~2회씩 절제해서 쓴다. 과장·희화화 금지.",
        "- 출력은 대사 그대로. 따옴표·설명·해설을 덧붙이지 않는다(요청받은 경우 제외).",
        "",
        "## 36개 말투 요약",
        "",
        _palette_snippet(),
        "",
        "## 산출물 정보",
        "",
        f"- 시트 {len(sheets)}종 · 말투 {len(styles)}종 · 데이터 레코드 10,866건 · `provenance: human` 108건",
        f"- 출처: {REPO_URL} · Hugging Face: {HF_URL}",
        "- 라이선스: 데이터·문서 CC-BY-4.0, 코드 MIT. 출처(ko-maltu-db, haideloong-cyber)를 밝혀 주세요.",
        "",
    ])


def _claude_claude_md(sheets: list[dict[str, Any]]) -> str:
    rows = ["| sheet_id | 이름 | style | 세계관 | 관계 |", "| --- | --- | --- | --- | --- |"]
    for s in sheets:
        rows.append(f"| `{s['sheet_id']}` | {s['name']} | `{s['style']}` | {s.get('worldview', '')} | {s.get('relationship', '')} |")
    return "\n".join([
        "# ko-maltu-db 캐릭터 말투 규칙 (Claude Code 프로젝트 메모리)",
        "",
        "이 프로젝트의 한국어 캐릭터 대사는 `ko-maltu-db` 캐릭터 시트를 따라 쓴다.",
        "",
        "## 규칙",
        "",
        "1. 사용자가 캐릭터·시트(`cs001`~`cs100`)·말투를 지정하면 `claude/sheets/<sheet_id>.md`의 시스템 프롬프트와 규칙을 먼저 읽는다.",
        "2. 시트가 없으면 아래 표에서 가장 가까운 시트를 고르고, `claude/SKILL.md`의 공통 규칙과 `styles/36_styles.md`를 따른다.",
        "3. `allowed_endings` 준수 · `forbidden_endings` 금지 · `forbidden_terms` 호칭 금지 · `taboo_words` 금지 · `max_sentence_chars` 이하 한 문장.",
        "4. 번역투·AI 설명조 금지. 대사만 출력한다.",
        "",
        "## 100시트 인덱스",
        "",
        *rows,
        "",
    ])


def _chatgpt_instructions(styles: list[dict[str, Any]]) -> str:
    return "\n".join([
        "# ko-maltu-db — ChatGPT Custom GPT / 프로젝트 지침 (Instructions)",
        "",
        "아래 `Instructions` 블록을 Custom GPT의 **Instructions**(또는 ChatGPT 프로젝트 지침)에 붙여넣고, "
        "`ko_maltu_100_sheets.md`(또는 `ko_maltu_100_sheets.json`)을 **Knowledge / 프로젝트 파일**에 올리세요.",
        "",
        "## 복사용 Instructions",
        "",
        "```text",
        "당신은 ko-maltu-db 한국어 캐릭터 말투 전문가입니다. Knowledge에 올라온 100개 캐릭터 시트(cs001~cs100)와 36개 말투 규칙을 따릅니다.",
        "1) 사용자가 캐릭터·시트 번호·말투를 지정하면 Knowledge에서 해당 시트를 찾아 그 규칙을 그대로 지킵니다.",
        "2) 시트가 없으면 요청과 가장 가까운 시트를 고르고, 고른 시트 번호와 말투를 한 줄로 밝힙니다.",
        "3) 모든 대사에서: allowed_endings로 끝내고 forbidden_endings 금지 · forbidden_terms 호칭 금지(self_term/target_term 사용) · taboo_words 금지 · 한 문장은 max_sentence_chars 이하.",
        "4) 번역투(하는 것이 가능합니다, 당신은 ~할 수 있습니다, ~것으로 보입니다)와 AI 설명조를 쓰지 않습니다.",
        "5) 말투 표지(과인, 크큭, 방언 어미, 밈 등)는 1~2회씩만 절제해서 씁니다. 지역·나이·직업을 희화화하지 않습니다.",
        "6) 출력은 대사만. 설명이나 따옴표를 붙이지 않습니다(요청받은 경우 제외).",
        "```",
        "",
        "## 36개 말투 요약",
        "",
        _palette_snippet(),
        "",
        "## 업로드 파일",
        "",
        "- `chatgpt/ko_maltu_100_sheets.md` — 100개 시트 카드 (Knowledge 업로드용, 사람이 읽기 좋은 마크다운)",
        "- `chatgpt/ko_maltu_100_sheets.json` — 같은 내용의 구조화 JSON (검색·자동화용)",
        "",
        f"출처: {REPO_URL} · 데이터 CC-BY-4.0 · 코드 MIT",
        "",
    ])


def _chatgpt_pack_md(sheets: list[dict[str, Any]], style_info: dict[str, dict[str, Any]]) -> str:
    lines = [
        f"# ko-maltu-db — 100개 캐릭터 시트 팩 ({DATASET_VERSION})",
        "",
        "캐릭터 시트 100종(train 80 + eval_unseen 20) · 36개 말투 · 사람 검수(human) 108건 포함.",
        "각 시트의 규칙(종결어미·호칭·금기어·최대 문장 길이·예시 대사)을 그대로 따르세요.",
        "",
        "## 36개 말투 요약",
        "",
        _palette_snippet(),
        "",
        "## 100개 캐릭터 시트",
        "",
    ]
    for s in sheets:
        rules = s.get("addressing_rules", {}) or {}
        st = style_info.get(s.get("style", ""), {})
        lines += [
            f"### {s['sheet_id']} · {s['name']}",
            "",
            f"- split: {s.get('split', '')} · style: `{s.get('style', '')}` ({st.get('ko_name', '')}) · 세계관: {s.get('worldview', '')} · 관계: {s.get('relationship', '')}",
            f"- 호칭: 자칭 {rules.get('self_term', '')} / 대상 {rules.get('target_term', '')} / 금지 {', '.join(rules.get('forbidden_terms', []))}",
            f"- 성격: {', '.join(s.get('personality_traits', []))} · 말버릇: {', '.join(s.get('speech_habits', []))}",
            f"- 허용 종결어미: {', '.join(s.get('allowed_endings', []))} · 금지 종결어미: {', '.join(s.get('forbidden_endings', []))}",
            f"- 금기어: {', '.join(s.get('taboo_words', []))} · 최대 문장 길이: {s.get('max_sentence_chars', '')}자",
            f"- 예시 대사: {s.get('sample_line', '')}",
            "",
        ]
    return "\n".join(lines)


def _chatgpt_pack_json(sheets: list[dict[str, Any]], styles: list[dict[str, Any]]) -> str:
    payload = {
        "name": "ko-maltu-db-100-sheets",
        "bundle_version": BUNDLE_VERSION,
        "dataset_version": DATASET_VERSION,
        "source": REPO_URL,
        "license": "CC-BY-4.0 (data/docs) / MIT (code)",
        "counts": {"sheets": len(sheets), "styles": len(styles), "records": 10866, "human": 108},
        "styles": styles,
        "sheets": sheets,
    }
    return json.dumps(payload, ensure_ascii=False, indent=1) + "\n"


def _cursorrules(styles: list[dict[str, Any]]) -> str:
    return "\n".join([
        "# ko-maltu-db — Korean character voice rules (100 sheets · 36 styles)",
        "When writing or rewriting Korean dialogue for a character, persona, dialect, or style:",
        "1. If a sheet id (cs001~cs100) or character is named, read its sheet card in `claude/sheets/<sheet_id>.md` (or `chatgpt/ko_maltu_100_sheets.json`).",
        "2. Find sheets by id/style/worldview in `index.json` (100 sheets × 36 styles).",
        "3. Obey the sheet: allowed_endings only, never forbidden_endings; use self_term/target_term, never forbidden_terms; never taboo_words; keep each sentence ≤ max_sentence_chars.",
        "4. No translationese or AI explanation tone (하는 것이 가능합니다, 당신은 ~할 수 있습니다, ~것으로 보입니다). Output dialogue only.",
        "5. Use style markers (과인, 크큭, dialect endings, memes) sparingly — 1–2 per line. Never caricature regions, ages, or jobs.",
        "6. No sheet named? Pick the nearest style from the 36 below and say which style you used.",
        "",
        "## 36 styles",
        _palette_snippet(),
        "",
        "Source: " + REPO_URL + " · data CC-BY-4.0 · code MIT",
        "",
    ])


def _cursor_mdc(styles: list[dict[str, Any]]) -> str:
    return "\n".join([
        "---",
        "description: ko-maltu-db Korean character voice rules — 100 character sheets (cs001~cs100) and 36 styles; enforce endings, addressing, taboo words and sentence length when writing Korean dialogue",
        "globs: [\"**/*\"]",
        "alwaysApply: false",
        "---",
        "",
        "# ko-maltu-db Korean dialogue rules",
        "",
        "Use when generating or editing Korean dialogue in a character voice.",
        "",
        "- Sheet lookup: `index.json` (100 sheets × 36 styles); per-sheet card: `claude/sheets/csXXX.md`; full pack: `chatgpt/ko_maltu_100_sheets.md`.",
        "- Per sheet, enforce: `allowed_endings` (must end with one), `forbidden_endings`, `addressing_rules.self_term` / `target_term` / `forbidden_terms`, `taboo_words`, `max_sentence_chars`.",
        "- Reject translationese / AI tone: \"하는 것이 가능합니다\", \"당신은 ~할 수 있습니다\", \"~것으로 보입니다\", \"에 대해\", \"을 통해\".",
        "- Style markers 1–2 times max; no caricature of regions, ages, or jobs.",
        "- Output dialogue only unless asked otherwise.",
        "",
        "## 36 styles",
        "",
        _palette_snippet(),
        "",
        "Source: " + REPO_URL + " · data CC-BY-4.0 · code MIT",
        "",
    ])


def _styles_md(styles: list[dict[str, Any]]) -> str:
    lines = [
        f"# ko-maltu-db 36개 말투 규칙 + 사람 검수 Before → After ({DATASET_VERSION})",
        "",
        "사람 검수(`provenance: human`) 골든셋에서 말투당 1건씩 뽑은 실제 Before(건조한 표준문) → After(말투 적용) 쌍입니다.",
        "",
        "| # | 말투 (style) | 이름 | 그룹 | 대표 종결어미·특징 | Before | After |",
        "| ---: | --- | --- | --- | --- | --- | --- |",
    ]
    for i, st in enumerate(styles, start=1):
        lines.append(
            f"| {i} | `{st['style']}` | {st['ko_name']} | {st['group']} | {st['signature']} | {st['human_before']} | **{st['human_after']}** |"
        )
    lines += ["", f"출처: {REPO_URL} · 데이터·문서 CC-BY-4.0 · 코드 MIT", ""]
    return "\n".join(lines)


def _styles_json(styles: list[dict[str, Any]]) -> str:
    return json.dumps({"bundle_version": BUNDLE_VERSION, "dataset_version": DATASET_VERSION, "styles": styles},
                      ensure_ascii=False, indent=1) + "\n"


def _readme_md(sheets: list[dict[str, Any]], styles: list[dict[str, Any]]) -> str:
    return "\n".join([
        f"# ko-maltu-db Skills — 100시트 원클릭 스킬 번들 ({BUNDLE_VERSION})",
        "",
        "한국어 캐릭터 말투 데이터셋 **ko-maltu-db**의 캐릭터 시트 **100종**과 말투 **36종**을 "
        "**Claude · ChatGPT · Cursor**에 바로 얹어 쓰는 번들입니다. 압축을 풀고 아래 위치에 복사하거나 업로드만 하면 됩니다(1분).",
        "",
        "```text",
        "claude/SKILL.md                 ← Claude Skill 정의",
        "claude/CLAUDE.md                ← Claude Code 프로젝트 메모리",
        "claude/sheets/cs001.md ~ cs100.md  ← 시트별 프롬프트 카드 100장",
        "chatgpt/INSTRUCTIONS.md         ← Custom GPT / 프로젝트 Instructions",
        "chatgpt/ko_maltu_100_sheets.md/.json ← Knowledge 업로드용 100시트 팩",
        "cursor/.cursorrules             ← Cursor 프로젝트 룰",
        "cursor/.cursor/rules/ko-maltu-style.mdc ← Cursor MDC 룰",
        "styles/36_styles.md/.json       ← 36개 말투 규칙 + human Before → After",
        "index.json                      ← 100시트 × 36말투 인덱스",
        "```",
        "",
        "## 1. Claude (1분)",
        "",
        "**Claude Code / Agent Skills**",
        "",
        "```bash",
        "mkdir -p ~/.claude/skills/ko-maltu-db",
        "cp -r claude/* ~/.claude/skills/ko-maltu-db/      # SKILL.md + sheets/ 100장",
        "```",
        "",
        "- 프로젝트에만 쓰려면 `.claude/skills/ko-maltu-db/`에 복사하세요.",
        "- 사용: \"cs001 세탁소 직원 말투로 답해줘\" / \"전라도 사투리로 다시 써줘\" → Claude가 `SKILL.md`를 읽고 해당 시트 카드를 따릅니다.",
        "",
        "**Claude Projects / 일반 채팅**",
        "",
        "- 프로젝트 지식에 `claude/CLAUDE.md`와 필요한 `claude/sheets/csXXX.md`(또는 `chatgpt/ko_maltu_100_sheets.md` 전체)를 업로드하세요.",
        "- 프로젝트 지침에 `chatgpt/INSTRUCTIONS.md`의 \"복사용 Instructions\" 블록을 붙여넣으세요.",
        "",
        "## 2. ChatGPT (1분)",
        "",
        "**Custom GPT**",
        "",
        "1. GPT 만들기 → **Instructions**에 `chatgpt/INSTRUCTIONS.md`의 \"복사용 Instructions\" 블록을 붙여넣기",
        "2. **Knowledge**에 `chatgpt/ko_maltu_100_sheets.md` (또는 `.json`) 업로드",
        "",
        "**ChatGPT 프로젝트**",
        "",
        "- 프로젝트 파일에 `chatgpt/ko_maltu_100_sheets.md` 업로드 → 프로젝트 지침에 같은 Instructions 블록을 붙여넣기.",
        "",
        "## 3. Cursor (1분)",
        "",
        "```bash",
        "# 프로젝트 루트에서",
        "cp cursor/.cursorrules .",
        "mkdir -p .cursor/rules && cp cursor/.cursor/rules/ko-maltu-style.mdc .cursor/rules/",
        "cp -r claude/sheets ./ko-maltu-sheets   # 시트 카드가 필요할 때 (index.json 경로도 함께 복사)",
        "cp index.json .",
        "```",
        "",
        "- `.cursorrules`와 `.cursor/rules/ko-maltu-style.mdc`가 36개 말투 규칙과 100시트 인덱스(`index.json`)를 가리킵니다.",
        "- 사용: 채팅에서 \"cs081 치과 접수 데스크 말투로 한국어 응대 문구 써줘\"처럼 시트를 지정하면 Cursor가 해당 카드를 읽습니다.",
        "",
        "## 사용 예시",
        "",
        "- `cs001 세탁소 직원`: \"손님, 맡기신 코트는 오늘 오후 네 시에 찾으실 수 있어요.\" (polite_neutral)",
        "- `cs081 치과 접수`: \"환자분, 예약 시간은 오후 세 시예요. 신분증을 보여 주실 수 있을까요?\" (polite_neutral)",
        "- 시트 없이: \"36개 말투 중 historical_king으로 이 문장을 바꿔줘\" → `styles/36_styles.md`의 규칙과 예시 적용",
        "",
        "## English (quick start)",
        "",
        "- **Claude Code**: `mkdir -p ~/.claude/skills/ko-maltu-db && cp -r claude/* ~/.claude/skills/ko-maltu-db/` — Claude loads `SKILL.md` and the per-sheet cards in `claude/sheets/`.",
        "- **Claude Projects / ChatGPT**: upload `chatgpt/ko_maltu_100_sheets.md` to knowledge; paste the \"복사용 Instructions\" block from `chatgpt/INSTRUCTIONS.md` into instructions.",
        "- **Cursor**: copy `cursor/.cursorrules` to the project root and `cursor/.cursor/rules/ko-maltu-style.mdc` to `.cursor/rules/`; copy `index.json`.",
        "- Then ask by sheet id: \"Write this line as cs001 (laundry clerk, polite_neutral)\" or by style: \"Rewrite in dialect_jeolla\".",
        "",
        "## 번들 정보",
        "",
        f"- 시트 {len(sheets)}종 (train {sum(1 for s in sheets if s.get('split') == 'train')} · eval_unseen {sum(1 for s in sheets if s.get('split') == 'eval_unseen')}) · 말투 {len(styles)}종 · 데이터 레코드 10,866건 · human 검수 108건",
        f"- 데이터 버전: {DATASET_VERSION} · 번들 버전: {BUNDLE_VERSION}",
        f"- GitHub: {REPO_URL} · Hugging Face: {HF_URL}",
        "- 라이선스: 데이터·문서 CC-BY-4.0, 코드 MIT — 출처(ko-maltu-db, haideloong-cyber)를 밝혀 주세요.",
        "",
    ])


# ---------------------------------------------------------------------------
# 엔트리 수집 · ZIP 쓰기
# ---------------------------------------------------------------------------
def build_entries(root: Path = ROOT) -> dict[str, bytes]:
    sheets = load_sheets(root)
    styles = load_styles()
    style_info = {s["style"]: s for s in styles}
    bundles = {s["sheet_id"]: ko_maltu.get_prompt_bundle(s["sheet_id"], k=3, data_dir_path=root / "data") for s in sheets}
    human_by_style = load_human_examples(root)

    entries: dict[str, bytes] = {}
    entries["README.md"] = _readme_md(sheets, styles).encode("utf-8")
    entries["claude/SKILL.md"] = _claude_skill_md(sheets, styles).encode("utf-8")
    entries["claude/CLAUDE.md"] = _claude_claude_md(sheets).encode("utf-8")
    for s in sheets:
        human_examples = human_by_style.get(s.get("style", ""), [])[:3]
        entries[f"claude/sheets/{s['sheet_id']}.md"] = _sheet_card(s, style_info, bundles[s["sheet_id"]], human_examples).encode("utf-8")
    entries["chatgpt/INSTRUCTIONS.md"] = _chatgpt_instructions(styles).encode("utf-8")
    entries["chatgpt/ko_maltu_100_sheets.md"] = _chatgpt_pack_md(sheets, style_info).encode("utf-8")
    entries["chatgpt/ko_maltu_100_sheets.json"] = _chatgpt_pack_json(sheets, styles).encode("utf-8")
    entries["cursor/.cursorrules"] = _cursorrules(styles).encode("utf-8")
    entries["cursor/.cursor/rules/ko-maltu-style.mdc"] = _cursor_mdc(styles).encode("utf-8")
    entries["styles/36_styles.md"] = _styles_md(styles).encode("utf-8")
    entries["styles/36_styles.json"] = _styles_json(styles).encode("utf-8")

    style_to_sheets: dict[str, list[str]] = {s["style"]: [] for s in styles}
    for s in sheets:
        style_to_sheets.setdefault(s["style"], []).append(s["sheet_id"])
    index = {
        "name": "ko-maltu-db-skills",
        "bundle_version": BUNDLE_VERSION,
        "dataset_version": DATASET_VERSION,
        "source": REPO_URL,
        "huggingface": HF_URL,
        "license": {"data": "CC-BY-4.0", "code": "MIT"},
        "counts": {
            "sheets": len(sheets),
            "train": sum(1 for s in sheets if s.get("split") == "train"),
            "eval_unseen": sum(1 for s in sheets if s.get("split") == "eval_unseen"),
            "styles": len(styles),
            "records": 10866,
            "human": 108,
        },
        "styles": [
            {
                "style": st["style"],
                "ko_name": st["ko_name"],
                "group": st["group"],
                "signature": st["signature"],
                "sheet_ids": style_to_sheets.get(st["style"], []),
                "sheet_count": len(style_to_sheets.get(st["style"], [])),
            }
            for st in styles
        ],
        "sheets": [
            {
                "sheet_id": s["sheet_id"],
                "split": s.get("split"),
                "name": s.get("name"),
                "style": s.get("style"),
                "worldview": s.get("worldview"),
                "relationship": s.get("relationship"),
                "self_term": (s.get("addressing_rules") or {}).get("self_term"),
                "target_term": (s.get("addressing_rules") or {}).get("target_term"),
                "forbidden_terms": (s.get("addressing_rules") or {}).get("forbidden_terms", []),
                "taboo_words": s.get("taboo_words", []),
                "allowed_endings": s.get("allowed_endings", []),
                "forbidden_endings": s.get("forbidden_endings", []),
                "max_sentence_chars": s.get("max_sentence_chars"),
                "sample_line": s.get("sample_line"),
                "card": f"claude/sheets/{s['sheet_id']}.md",
            }
            for s in sheets
        ],
    }
    entries["index.json"] = (json.dumps(index, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
    return entries


def zip_bytes(entries: dict[str, bytes]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for name in sorted(entries):
            info = zipfile.ZipInfo(name, date_time=ZIP_DATE)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            info.create_system = 3
            zf.writestr(info, entries[name], compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    return buf.getvalue()


def build_bundle(out_path: Path = DEFAULT_OUT, root: Path = ROOT) -> dict[str, Any]:
    entries = build_entries(root)
    data = zip_bytes(entries)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(data)
    return {
        "path": out_path,
        "sha256": hashlib.sha256(data).hexdigest(),
        "size": len(data),
        "entries": len(entries),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="ko-maltu-db 100시트 스킬 ZIP 빌더 (Claude · ChatGPT · Cursor)")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--check", action="store_true", help="저장된 ZIP과 바이트 일치 확인만 한다")
    ap.add_argument("--list", action="store_true", help="ZIP 없이 포함 파일 목록만 출력")
    args = ap.parse_args(argv)

    if args.list:
        for name in sorted(build_entries()):
            print(name)
        return 0

    if args.check:
        if not args.out.exists():
            print(f"MISSING {args.out}")
            return 1
        data = zip_bytes(build_entries())
        if data != args.out.read_bytes():
            print(f"DIFF {args.out} (expected sha256 {hashlib.sha256(data).hexdigest()[:12]}…)")
            return 1
        print(f"OK: {args.out.name} matches ({len(data):,} bytes, sha256 {hashlib.sha256(data).hexdigest()[:12]}…)")
        return 0

    res = build_bundle(args.out)
    print(f"wrote {res['path']} ({res['size']:,} bytes, {res['entries']} entries, sha256 {res['sha256']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
