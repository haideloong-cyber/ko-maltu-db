#!/usr/bin/env python3
"""ko-maltu-db v0.9.0 치환자·UI 태그·조사 쌍 자동 검증기 (표준 라이브러리만 사용).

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

사용:
    python3 scripts/eval_placeholders.py
    python3 scripts/eval_placeholders.py --self-test
    python3 scripts/eval_placeholders.py --self-test --json report.json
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
    # 예측문의 태그 문법·짝 검사
    tag_syntax = find_syntax_errors(pred_text)
    tag_syntax = [e for e in tag_syntax if "tag" in e]
    if tag_syntax:
        issues.append({"type": "tag_malformed", "items": tag_syntax})

    # 조사 쌍 형식 정합성
    josa_errs = find_josa_errors(pred_text)
    if josa_errs:
        issues.append({"type": "josa_format", "items": josa_errs})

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
        "josa_format_ok": "josa_format" not in types,
        "josa_pair_ok": not ({"josa_format", "josa_pair_missing"} & types),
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
        "checks": checks,
        "all_passed": all_ok,
    }
    return (0 if all_ok else 1), report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="ko-maltu-db v0.9.0 치환자·UI 태그·조사 쌍 자동 검증기"
    )
    ap.add_argument("--dataset", type=Path, default=DEFAULT_DATASET, help="치환자 샤드 JSONL (기본: v9 샤드)")
    ap.add_argument("--predictions", type=Path, help='예측 JSONL ({"id", "text"} 또는 {"id", "pred"})')
    ap.add_argument("--self-test", action="store_true", help="데이터셋 정합성 + probe 자체 검증")
    ap.add_argument("--json", type=Path, metavar="PATH", help="결과 JSON 저장")
    ap.add_argument("--show-violations", type=int, default=0, metavar="N")
    args = ap.parse_args(argv)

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
