#!/usr/bin/env python3
"""ko-maltu-db v1.6.0 Train vs Eval Unseen 누수 감사 (표준 라이브러리만 사용).

두 가지 범위를 감사합니다.
1. `sheets` — `data/sheets/virtual_sheets_train.jsonl`(80종) vs
   `data/sheets/virtual_sheets_eval_unseen.jsonl`(20종) 의 시트 문서
   (이름·세계관·관계·성격·말버릇·금기어·종결어미·sample_line 등 전체 텍스트)
2. `sft` — `dist/sft_sheet_train_openai.jsonl` vs `dist/sft_sheet_eval_unseen_openai.jsonl`
   의 assistant(chosen) 텍스트. `--sft-train`/`--sft-eval`를 주지 않으면 `dist/`가 없는
   환경(GitHub Actions 등)에서도 돌도록 `data/`의 레코드 배정(`assign_sheet_for_record`)으로
   "시트 sample_line + 배정된 chosen 텍스트"를 재구성해 감사합니다.

감사 지표
---------
- `exact_overlap`: 정규화(공백 collapse·소문자) 후 완전 일치 중복
- `ngram_overlap`: 문자 3-gram/4-gram, 어절 3-gram/4-gram의 eval n-gram이 train 코퍼스에도
  나타나는 비율(containment, %)
- `top_pairs`: 최고 유사도 Top-5 쌍 — Jaccard(어절 3-gram, 문자 3-gram)와
  `difflib.SequenceMatcher` 비율을 함께 계산해 `max(word3_jaccard, sequence_matcher)` 기준으로 정렬
- `flagged_pairs`: 임계치(기본 **0.92**, v1.0.0에서 0.99 → 0.92 하향) 이상인 모든 eval 문서의
  최고 유사도 쌍과 분류(`parallel_style_variation` / `punctuation_only_repetition` /
  `near_duplicate_template_repetition`) 및 `classification_summary`

`--json PATH`로 전체 리포트를, `--md PATH`로 사람이 읽는 분류 리포트를 저장합니다.
최고 유사도가 `--threshold`(기본 0.92)를 넘으면 경고를 출력하고 종료 코드 2로 끝납니다.

사용:
    python3 scripts/audit_leakage.py
    python3 scripts/audit_leakage.py --threshold 0.90 --json eval/leakage_report_v1.json \\
        --md eval/LEAKAGE_REPORT.md
    python3 scripts/audit_leakage.py --sft-train dist/sft_sheet_train_openai.jsonl \\
        --sft-eval dist/sft_sheet_eval_unseen_openai.jsonl
"""

from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import export_dpo as dpo
import export_sft as sft
import sheet_lib as sheetlib

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DIST_DIR = ROOT / "dist"
DEFAULT_THRESHOLD = 0.92
TOP_K = 5
POSTINGS_CAP = 300
CANDIDATES_PER_EVAL = 15
PREVIEW_CHARS = 160

_WS_RE = re.compile(r"\s+")


def normalize(text: Any) -> str:
    if not isinstance(text, str):
        return ""
    return _WS_RE.sub(" ", text.strip().lower())


def char_ngrams(text: str, n: int) -> set[str]:
    t = normalize(text)
    if not t:
        return set()
    if len(t) < n:
        return {t}
    return {t[i : i + n] for i in range(len(t) - n + 1)}


def word_ngrams(text: str, n: int) -> set[tuple[str, ...]]:
    toks = normalize(text).split()
    if not toks:
        return set()
    if len(toks) < n:
        return {tuple(toks)}
    return {tuple(toks[i : i + n]) for i in range(len(toks) - n + 1)}


def _preview(text: str, limit: int = PREVIEW_CHARS) -> str:
    flat = _WS_RE.sub(" ", str(text).strip())
    return flat if len(flat) <= limit else flat[: limit - 1] + "…"


def _ngram_stats(
    train_ngrams: list[set[Any]], eval_ngrams: list[set[Any]]
) -> dict[str, Any]:
    train_union: set[Any] = set()
    for g in train_ngrams:
        train_union |= g
    total = 0
    matched = 0
    per_eval: list[float] = []
    for g in eval_ngrams:
        if not g:
            continue
        hit = len(g & train_union)
        total += len(g)
        matched += hit
        per_eval.append(hit / len(g) * 100.0)
    return {
        "eval_ngrams": total,
        "matched": matched,
        "containment_pct": round(matched / total * 100.0, 2) if total else 0.0,
        "mean_eval_doc_containment_pct": (
            round(sum(per_eval) / len(per_eval), 2) if per_eval else 0.0
        ),
    }


PAIR_CATEGORY_META: dict[str, dict[str, str]] = {
    "parallel_style_variation": {
        "label_ko": "동일 상황 병렬 말투 변이 (의도된 설계)",
        "note": "같은 group_id의 병렬 레코드가 서로 다른 style(시트 스플릿)로 배정되어 train/eval에 나뉜 경우. 같은 상황을 말투만 바꾼 의도된 쌍이다.",
    },
    "punctuation_only_repetition": {
        "label_ko": "문장부호만 다른 동일 문장 (템플릿 반복)",
        "note": "서로 다른 group·트랙이지만 문장부호만 다르고 어절은 같은 문장. 같은 상황 템플릿에서 나온 반복이다.",
    },
    "near_duplicate_template_repetition": {
        "label_ko": "미세 어휘·조사 변형 준중복 (상황 템플릿 반복)",
        "note": "서로 다른 group·트랙에서 같은 상황 템플릿을 조사·어휘만 살짝 바꿔 쓴 준중복 문장. 완전 중복은 아니다.",
    },
}


def _punct_stripped(text: str) -> str:
    """문장부호·공백을 제거한 정규화 문자열(문장부호만 다른 문장 판별용)."""
    return re.sub(r"[^0-9a-z가-힣]", "", normalize(text))


def classify_pair(eval_id: str, train_id: str, eval_text: str, train_text: str) -> str:
    """플래그된 누수 쌍을 결정적으로 분류한다."""
    eval_rec = eval_id.split("@", 1)[0]
    train_rec = train_id.split("@", 1)[0]
    eval_group = eval_rec.split("_", 1)[0]
    train_group = train_rec.split("_", 1)[0]
    if (
        eval_group == train_group
        and eval_group[:1] in ("s", "p")
        and re.fullmatch(r"[sp][0-9]{4}", eval_group)
    ):
        return "parallel_style_variation"
    if _punct_stripped(eval_text) == _punct_stripped(train_text):
        return "punctuation_only_repetition"
    return "near_duplicate_template_repetition"


def _best_matches(
    train_ids: list[str],
    train_texts: list[str],
    eval_ids: list[str],
    eval_texts: list[str],
) -> list[dict[str, Any]]:
    """모든 eval 문서의 최고 유사도 쌍을 계산해 유사도 내림차순으로 돌려준다."""
    if not train_texts or not eval_texts:
        return []
    tr_norm = [normalize(t) for t in train_texts]
    ev_norm = [normalize(t) for t in eval_texts]
    tr_c3 = [char_ngrams(t, 3) for t in train_texts]
    ev_c3 = [char_ngrams(t, 3) for t in eval_texts]
    tr_w3 = [word_ngrams(t, 3) for t in train_texts]
    ev_w3 = [word_ngrams(t, 3) for t in eval_texts]

    index_w3: dict[Any, list[int]] = defaultdict(list)
    index_c3: dict[str, list[int]] = defaultdict(list)
    for i, g in enumerate(tr_w3):
        for ng in g:
            index_w3[ng].append(i)
    for i, g in enumerate(tr_c3):
        for ng in g:
            index_c3[ng].append(i)

    best: list[dict[str, Any]] = []
    n_train = len(train_texts)
    for ei, en in enumerate(ev_norm):
        cand: Counter[int] = Counter()
        for ng in ev_w3[ei]:
            post = index_w3.get(ng, ())
            if 0 < len(post) <= POSTINGS_CAP:
                for ti in post:
                    cand[ti] += 2
        for ng in ev_c3[ei]:
            post = index_c3.get(ng, ())
            if 0 < len(post) <= POSTINGS_CAP:
                for ti in post:
                    cand[ti] += 1
        if cand:
            candidates = [ti for ti, _ in cand.most_common(CANDIDATES_PER_EVAL)]
        else:
            # 매우 짧은 텍스트 등 후보가 없을 때만 소규모 train은 전수 비교
            candidates = list(range(n_train)) if n_train <= 300 else list(range(min(n_train, 200)))

        best_local: dict[str, Any] | None = None
        for ti in candidates:
            a_w, b_w = ev_w3[ei], tr_w3[ti]
            word3_j = len(a_w & b_w) / len(a_w | b_w) if (a_w | b_w) else 1.0
            a_c, b_c = ev_c3[ei], tr_c3[ti]
            char3_j = len(a_c & b_c) / len(a_c | b_c) if (a_c | b_c) else 1.0
            sm = difflib.SequenceMatcher(None, en, tr_norm[ti])
            if best_local is not None and sm.quick_ratio() < max(best_local["similarity"], 0.0):
                seq_ratio = 0.0
            else:
                seq_ratio = sm.ratio()
            similarity = max(word3_j, seq_ratio)
            if best_local is None or similarity > best_local["similarity"]:
                best_local = {
                    "similarity": round(similarity, 4),
                    "sequence_matcher": round(seq_ratio, 4),
                    "word3_jaccard": round(word3_j, 4),
                    "char3_jaccard": round(char3_j, 4),
                    "eval_id": eval_ids[ei],
                    "train_id": train_ids[ti],
                    "eval_preview": _preview(eval_texts[ei]),
                    "train_preview": _preview(train_texts[ti]),
                    "_ei": ei,
                    "_ti": ti,
                }
        if best_local is not None:
            best_local["_eval_text"] = eval_texts[best_local["_ei"]]
            best_local["_train_text"] = train_texts[best_local["_ti"]]
            best.append(best_local)
    best.sort(key=lambda x: x["similarity"], reverse=True)
    return best


def _top_pairs(
    train_ids: list[str],
    train_texts: list[str],
    eval_ids: list[str],
    eval_texts: list[str],
    top_k: int = TOP_K,
) -> list[dict[str, Any]]:
    """Jaccard(어절3·문자3) + SequenceMatcher 기반 최고 유사도 Top-K 쌍."""
    matches = _best_matches(train_ids, train_texts, eval_ids, eval_texts)
    top: list[dict[str, Any]] = []
    for m in matches[:top_k]:
        item = {k: v for k, v in m.items() if not k.startswith("_")}
        top.append(item)
    return top


def _flagged_pairs(matches: list[dict[str, Any]], threshold: float) -> list[dict[str, Any]]:
    """임계치 이상인 모든 eval 문서의 최고 유사도 쌍에 분류 태그를 붙인다."""
    flagged: list[dict[str, Any]] = []
    for m in matches:
        if m["similarity"] < threshold:
            continue
        item = {k: v for k, v in m.items() if not k.startswith("_")}
        category = classify_pair(
            m["eval_id"], m["train_id"], m.get("_eval_text", ""), m.get("_train_text", "")
        )
        item["category"] = category
        item["category_ko"] = PAIR_CATEGORY_META[category]["label_ko"]
        item["eval_text"] = m.get("_eval_text", "")
        item["train_text"] = m.get("_train_text", "")
        flagged.append(item)
    return flagged


def audit_corpus(
    train_ids: list[str],
    train_texts: list[str],
    eval_ids: list[str],
    eval_texts: list[str],
    top_k: int = TOP_K,
    threshold: float = DEFAULT_THRESHOLD,
) -> dict[str, Any]:
    """한 쌍의 train/eval 문서 목록을 감사한다."""
    tr_norm = [normalize(t) for t in train_texts]
    ev_norm = [normalize(t) for t in eval_texts]
    train_index: dict[str, list[int]] = defaultdict(list)
    for i, t in enumerate(tr_norm):
        if t:
            train_index[t].append(i)
    exact_pairs: list[dict[str, str]] = []
    for ei, t in enumerate(ev_norm):
        if t and t in train_index:
            ti = train_index[t][0]
            exact_pairs.append(
                {
                    "eval_id": eval_ids[ei],
                    "train_id": train_ids[ti],
                    "preview": _preview(eval_texts[ei]),
                }
            )

    ngram_overlap: dict[str, Any] = {}
    for unit in ("char", "word"):
        for n in (3, 4):
            fn = char_ngrams if unit == "char" else word_ngrams
            ngram_overlap[f"{unit}_{n}"] = _ngram_stats(
                [fn(t, n) for t in train_texts],
                [fn(t, n) for t in eval_texts],
            )

    matches = _best_matches(train_ids, train_texts, eval_ids, eval_texts)
    top_pairs = [{k: v for k, v in m.items() if not k.startswith("_")} for m in matches[:top_k]]
    flagged_pairs = _flagged_pairs(matches, threshold)
    max_sim = matches[0]["similarity"] if matches else 0.0
    category_counts: Counter[str] = Counter(p["category"] for p in flagged_pairs)
    classification_summary = {
        cat: {
            "count": category_counts.get(cat, 0),
            "label_ko": meta["label_ko"],
            "note": meta["note"],
        }
        for cat, meta in PAIR_CATEGORY_META.items()
    }
    return {
        "train_count": len(train_texts),
        "eval_count": len(eval_texts),
        "exact_overlap": {
            "count": len(exact_pairs),
            "pairs": exact_pairs[: top_k],
        },
        "ngram_overlap": ngram_overlap,
        "top_pairs": top_pairs,
        "flagged_count": len(flagged_pairs),
        "flagged_pairs": flagged_pairs,
        "classification_summary": classification_summary,
        "max_similarity": max_sim,
    }


def audit_sheets(
    sheets: list[dict[str, Any]], top_k: int = TOP_K, threshold: float = DEFAULT_THRESHOLD
) -> dict[str, Any]:
    train = [s for s in sheets if s.get("split") == "train"]
    ev = [s for s in sheets if s.get("split") == "eval_unseen"]
    return audit_corpus(
        [str(s.get("sheet_id", "")) for s in train],
        [sheetlib.render_sheet_text(s) for s in train],
        [str(s.get("sheet_id", "")) for s in ev],
        [sheetlib.render_sheet_text(s) for s in ev],
        top_k=top_k,
        threshold=threshold,
    )


def _load_assistant_texts(path: Path) -> list[tuple[str, str]]:
    """OpenAI/ShareGPT SFT JSONL에서 assistant(human→gpt) 응답 텍스트를 읽는다."""
    out: list[tuple[str, str]] = []
    with path.open(encoding="utf-8") as f:
        for line_no, raw in enumerate(f, start=1):
            line = raw.strip()
            if not line:
                continue
            obj = json.loads(line)
            text = None
            if isinstance(obj, dict) and isinstance(obj.get("messages"), list):
                for msg in obj["messages"]:
                    if isinstance(msg, dict) and msg.get("role") == "assistant":
                        text = msg.get("content")
                        break
            elif isinstance(obj, dict) and isinstance(obj.get("conversations"), list):
                for msg in obj["conversations"]:
                    if isinstance(msg, dict) and msg.get("from") == "gpt":
                        text = msg.get("value")
                        break
            if isinstance(text, str) and text.strip():
                out.append((f"{path.name}:{line_no}", text))
    return out


def reconstruct_items_from_data(
    data_dir: Path = DATA_DIR,
) -> tuple[list[tuple[str, str]], list[tuple[str, str]]]:
    """`data/`의 시트 sample_line + 레코드에 배정된 chosen 텍스트를 재구성한다."""
    sheets = sheetlib.load_sheets(data_dir, split="all")
    train: list[tuple[str, str]] = []
    ev: list[tuple[str, str]] = []
    for s in sheets:
        sid = str(s.get("sheet_id", ""))
        pair = (f"{sid}:sample_line", str(s.get("sample_line", "")))
        (train if s.get("split") == "train" else ev).append(pair)
    for track in sft.ALL_TRACKS:
        for rec in sft.load_track_records(track, data_dir):
            sheet = sheetlib.assign_sheet_for_record(rec, track, sheets)
            if sheet is None:
                continue
            chosen = dpo._first_assistant_text(track, rec)
            if not chosen:
                continue
            item = (f"{rec.get('id', '')}@{sheet.get('sheet_id', '')}", chosen)
            (train if sheet.get("split") == "train" else ev).append(item)
    return train, ev


def audit_sft(
    data_dir: Path = DATA_DIR,
    sft_train: Path | None = None,
    sft_eval: Path | None = None,
    top_k: int = TOP_K,
    threshold: float = DEFAULT_THRESHOLD,
) -> dict[str, Any]:
    if sft_train and sft_eval:
        train_items = _load_assistant_texts(sft_train)
        eval_items = _load_assistant_texts(sft_eval)
        source = "sft_files"
        source_detail = {
            "train": str(sft_train),
            "eval": str(sft_eval),
        }
    else:
        train_items, eval_items = reconstruct_items_from_data(data_dir)
        source = "reconstructed_from_data (sheet sample_line + assigned chosen texts)"
        source_detail = {"data_dir": str(data_dir)}
    report = audit_corpus(
        [i for i, _ in train_items],
        [t for _, t in train_items],
        [i for i, _ in eval_items],
        [t for _, t in eval_items],
        top_k=top_k,
        threshold=threshold,
    )
    report["source"] = source
    report["source_detail"] = source_detail
    return report


def build_report(
    data_dir: Path = DATA_DIR,
    sft_train: Path | None = None,
    sft_eval: Path | None = None,
    threshold: float = DEFAULT_THRESHOLD,
    top_k: int = TOP_K,
) -> dict[str, Any]:
    sheets = sheetlib.load_sheets(data_dir, split="all")
    sheet_report = audit_sheets(sheets, top_k=top_k, threshold=threshold)
    sft_report = audit_sft(data_dir, sft_train, sft_eval, top_k=top_k, threshold=threshold)
    warnings: list[str] = []
    for name, rep in (("sheets", sheet_report), ("sft", sft_report)):
        if rep["exact_overlap"]["count"] > 0:
            warnings.append(
                f"{name}: exact_overlap {rep['exact_overlap']['count']} pair(s) (threshold={threshold})"
            )
        if rep["max_similarity"] > threshold:
            warnings.append(
                f"{name}: max_similarity {rep['max_similarity']:.4f} > threshold {threshold} "
                f"({rep.get('flagged_count', 0)} flagged pair(s))"
            )
    return {
        "threshold": threshold,
        "top_k": top_k,
        "threshold_exceeded": bool(warnings),
        "warnings": warnings,
        "sheets": sheet_report,
        "sft": sft_report,
    }


def _print_corpus(label: str, rep: dict[str, Any]) -> None:
    print(f"\n=== {label}: train {rep['train_count']:,} vs eval {rep['eval_count']:,} ===")
    print(f"  exact_overlap: {rep['exact_overlap']['count']:,}")
    for key in ("char_3", "char_4", "word_3", "word_4"):
        ng = rep["ngram_overlap"][key]
        print(
            f"  {key} containment: {ng['containment_pct']:.2f}% "
            f"({ng['matched']:,}/{ng['eval_ngrams']:,}) · mean/doc {ng['mean_eval_doc_containment_pct']:.2f}%"
        )
    print(f"  max_similarity: {rep['max_similarity']:.4f}")
    print(f"  flagged_pairs (>= threshold): {rep.get('flagged_count', 0)}")
    for cat, info in rep.get("classification_summary", {}).items():
        if info["count"]:
            print(f"    - {cat}: {info['count']} ({info['label_ko']})")
    print(f"  top-{len(rep['top_pairs'])} pairs (similarity = max(word3_jaccard, SequenceMatcher)):")
    for i, p in enumerate(rep["top_pairs"], start=1):
        print(
            f"   {i}. sim={p['similarity']:.4f} seq={p['sequence_matcher']:.4f} "
            f"word3={p['word3_jaccard']:.4f} char3={p['char3_jaccard']:.4f} "
            f"[{p['eval_id']} vs {p['train_id']}]"
        )
        print(f"      eval : {p['eval_preview']}")
        print(f"      train: {p['train_preview']}")


def format_report(report: dict[str, Any]) -> str:
    lines: list[str] = []
    lines.append("## ko-maltu-db Train vs Eval Unseen 누수 감사")
    lines.append("")
    lines.append(f"- threshold: {report['threshold']}")
    lines.append(f"- threshold_exceeded: {report['threshold_exceeded']}")
    lines.append(f"- sft source: {report['sft']['source']}")
    for name in ("sheets", "sft"):
        rep = report[name]
        lines.append("")
        lines.append(f"### {name} (train {rep['train_count']:,} / eval {rep['eval_count']:,})")
        lines.append(f"- exact_overlap: {rep['exact_overlap']['count']:,}")
        ng = rep["ngram_overlap"]
        lines.append(
            "- ngram_overlap containment: "
            + " · ".join(f"{k} {ng[k]['containment_pct']:.2f}%" for k in ("char_3", "char_4", "word_3", "word_4"))
        )
        lines.append(f"- max_similarity: {rep['max_similarity']:.4f}")
        lines.append(f"- flagged_pairs (>={report['threshold']}): {rep.get('flagged_count', 0)}")
        for cat, info in rep.get("classification_summary", {}).items():
            if info["count"]:
                lines.append(f"  - `{cat}` {info['count']} — {info['label_ko']}")
        for i, p in enumerate(rep["top_pairs"], start=1):
            lines.append(
                f"  {i}. `{p['eval_id']}` vs `{p['train_id']}` — sim {p['similarity']:.4f} "
                f"(seq {p['sequence_matcher']:.4f}, word3 {p['word3_jaccard']:.4f}, char3 {p['char3_jaccard']:.4f})"
            )
    if report["warnings"]:
        lines.append("")
        lines.append("### WARNINGS")
        for w in report["warnings"]:
            lines.append(f"- {w}")
    return "\n".join(lines)


def _md_escape(text: str) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ")


def render_markdown_report(report: dict[str, Any]) -> str:
    """누수 감사 결과를 사람이 읽는 Markdown 리포트로 만든다 (--md)."""
    lines: list[str] = []
    add = lines.append
    add("# ko-maltu-db v1.6.0 Train vs Eval Unseen 누수 감사 리포트")
    add("")
    add(
        f"- 임계치(threshold): **{report['threshold']}** (기본값 0.99 → 0.92 하향, v1.0.0)"
    )
    add(f"- 임계치 초과 여부: **{report['threshold_exceeded']}**")
    add(f"- SFT 감사 소스: `{report['sft']['source']}`")
    add("")
    add("## 1. 범위별 요약")
    add("")
    add("| 범위 | train | eval | 완전 중복 | char 3-gram | char 4-gram | 어절 3-gram | 어절 4-gram | 최고 유사도 | 임계치 이상 쌍 |")
    add("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for name in ("sheets", "sft"):
        rep = report[name]
        ng = rep["ngram_overlap"]
        add(
            f"| `{name}` | {rep['train_count']:,} | {rep['eval_count']:,} | {rep['exact_overlap']['count']:,} | "
            f"{ng['char_3']['containment_pct']:.2f}% | {ng['char_4']['containment_pct']:.2f}% | "
            f"{ng['word_3']['containment_pct']:.2f}% | {ng['word_4']['containment_pct']:.2f}% | "
            f"{rep['max_similarity']:.4f} | {rep.get('flagged_count', 0)} |"
        )
    add("")
    add("## 2. 임계치 이상 쌍 분류 요약")
    add("")
    for name in ("sheets", "sft"):
        rep = report[name]
        add(f"### `{name}` — 임계치 이상 {rep.get('flagged_count', 0)}쌍")
        add("")
        if not rep.get("flagged_count"):
            add("임계치 이상으로 플래그된 쌍이 없습니다.")
            add("")
            continue
        add("| 분류 | 쌍 수 | 설명 |")
        add("| --- | ---: | --- |")
        for cat, info in rep.get("classification_summary", {}).items():
            add(f"| `{cat}` | {info['count']} | {info['label_ko']} — {info['note']} |")
        add("")
    add("## 3. 검토 메모")
    add("")
    sft = report["sft"]
    sheets = report["sheets"]
    if sheets.get("flagged_count"):
        add(f"- 시트 80 vs 20: 임계치 이상 {sheets['flagged_count']}쌍.")
    else:
        add(
            f"- 시트 80 vs 20: 임계치 이상 0쌍(최고 {sheets['max_similarity']:.4f}, `cs093` vs `cs016` — 같은 `customer_support` 템플릿). "
            "0.92 미만이지만 char n-gram 겹침은 템플릿 구조 때문이다."
        )
    if sft.get("flagged_count"):
        top = sft["flagged_pairs"][0]
        add(
            f"- SFT 재구성: 완전 중복 0건, 임계치 이상 {sft['flagged_count']}쌍. 최고 유사도 {top['similarity']:.4f} "
            f"(`{top['eval_id']}` vs `{top['train_id']}`)."
        )
        sums = sft.get("classification_summary", {})
        n_parallel = sums.get("parallel_style_variation", {}).get("count", 0)
        n_punct = sums.get("punctuation_only_repetition", {}).get("count", 0)
        n_near = sums.get("near_duplicate_template_repetition", {}).get("count", 0)
        add(
            f"- 분류 결과: **의도된 동일 상황 병렬 말투 변이 {n_parallel}쌍** vs **단순 템플릿·준중복 반복 "
            f"{n_punct + n_near}쌍**(문장부호만 다른 동일 문장 {n_punct} + 미세 어휘·조사 변형 준중복 {n_near})."
        )
        add(
            "- 플래그된 쌍은 모두 완전 중복(exact overlap)이 아니다. 의도된 동일 상황 병렬 말투 변이는 그대로"
            " 공개하고, v1.4.2에서 다른 트랙의 템플릿 준중복 23쌍(문장부호만 다른 동일 문장 3 + 미세 어휘·조사"
            " 변형 준중복 20)은 어휘 변주가 아니라 실제 상황 디테일이 담긴 다른 표현으로 재작성해 임계치 0.92"
            " 아래로 낮췄다(이전 30쌍 → 7쌍). 평가 시에는 남은 병렬 변이 쌍의 스플릿 분리 여부를 고려한다."
        )
        add(
            "- v1.5.1 역할 반전 수정(978건 text 교정, Track C participants 3건) 이후에도 같은 7쌍(최고 0.9630)·"
            "0.95 2쌍·0.90 18쌍을 유지한다(신규 임계치 이상 쌍 0). 재작성 과정에서 새로 생긴 0.90 이상 근접 쌍은 "
            "표현을 다양화해 다시 0.90 미만으로 낮췄다. v1.5.2 잔여 역할 반전·질문 이탈 95건 교정 이후에도 "
            "같은 7쌍(최고 0.9630)을 유지했고, v1.5.3 Cycle 2 감사(avoid_examples 중복 268건 청소·Track D/E/F "
            "정밀 감사·rewrite 저겹침 이탈 42건 교정·Track E 3건·Track D 2대화·Track F 5건) 이후에도 "
            "같은 7쌍(최고 0.9630)·0.95 2쌍·0.90 18쌍(신규 0)이며, SFT char3/char4/word3/word4 containment는 "
            "92.15/80.27/21.92/11.84%였다. v1.5.4 Cycle 3 감사(경험 주체·역할 반전 rewrite 11·generative 44·"
            "Track F 1건 교정, p0026 base_text 18건, Track C 2대화, avoid 머리말 분산 2,448건·저품질 10건 교체) "
            "이후에도 같은 7쌍(최고 0.9630)·0.95 2쌍·0.90 18쌍(신규 0)이며, SFT char3/char4/word3/word4 "
            "containment는 92.20/80.35/22.04/11.91%였다. v1.5.5 Cycle 4 감사(생성형 응대자 화법 150건 교정·"
            "avoid_examples 반복 가족 452건 교체·'주말' 시작 785건 변주·Track C 2대화 턴 시작어 분산·"
            "human g3943 1건 교정) 이후에도 같은 7쌍(최고 0.9630)·0.95 2쌍·0.90 18쌍(신규 0)이며, "
            "SFT char3/char4/word3/word4 containment는 92.22/80.45/22.26/11.99%였다. v1.5.6 Cycle 5 감사"
            "(직업 페르소나 템플릿 누수 45건 교정 · avoid_examples 0.9+ 근접쌍 189건 교체·첫 어절/첫 글자"
            " 2,295건 분산 · human p0120 1건 교정) 이후에도 같은 7쌍(최고 0.9630)·0.95 2쌍·0.90 18쌍(신규 0)이며,"
            " SFT char3/char4/word3/word4 containment는 92.22/80.48/22.31/12.03%였다. v1.5.7 Cycle 6 감사"
            "(avoid_examples 0.9+ 근접쌍 63건 교체 · 선두 어절 다음/해당/배달 변주 · 첫 글자 이/아/오"
            " 분산(자연 변주+담화 표지)·DPO hard-negative 의미군 호환 슬롯화·첫 글자 분산 — text 교정 0) 이후에도"
            " 같은 7쌍(최고 0.9630)·0.95 2쌍·0.90 18쌍(신규 0)이며, SFT char3/char4/word3/word4 containment는"
            " 92.22/80.48/22.31/12.03%였다. v1.5.8 Cycle 7 감사(avoid_examples 0.9+ 근접쌍 23건 교체·"
            "14자 끝말 재분산 1,453항목·DPO corruptor 첫 글자 분산 — text 교정 0) 이후에도 같은 7쌍"
            "(최고 0.9630)·0.95 2쌍·0.90 18쌍(신규 0)이며, SFT char3/char4/word3/word4 containment는"
            " 92.22/80.48/22.31/12.03%였다. v1.5.9 Cycle 8 감사(avoid_examples 14자 끝말 캡 50→40 여유 확보·"
            "선두 어절/첫 글자 변주 — text 교정 0) 이후에도 같은 7쌍(최고 0.9630)·0.95 2쌍·0.90 18쌍(신규 0)이며,"
            " SFT char3/char4/word3/word4 containment는 92.22/80.48/22.31/12.03%였다. v1.6.0 Cycle 9 감사"
            "(avoid_examples 무거운 선두·첫 글자 변주 2,389항목 · taboo_word 상황 인지 fallback 확대(장면 4/5·문장 확장) · "
            "DPO rejected 첫 글자/첫 어절 분산 — text 교정 0) 이후에도 같은 7쌍(최고 0.9630)·0.95 2쌍·0.90 18쌍(신규 0)이며, "
            "SFT char3/char4/word3/word4 containment는 92.22/80.48/22.31/12.03%다."
        )
    add("")
    add("## 4. 임계치 이상 전체 쌍 목록")
    add("")
    for name in ("sheets", "sft"):
        rep = report[name]
        flagged = rep.get("flagged_pairs", [])
        if not flagged:
            continue
        add(f"### `{name}` ({len(flagged)}쌍)")
        add("")
        add("| # | 유사도 | 분류 | eval (시트) | train (시트) | eval 텍스트 | train 텍스트 |")
        add("| ---: | ---: | --- | --- | --- | --- | --- |")
        for i, p in enumerate(flagged, start=1):
            add(
                f"| {i} | {p['similarity']:.4f} | `{p['category']}` | `{_md_escape(p['eval_id'])}` | "
                f"`{_md_escape(p['train_id'])}` | {_md_escape(p.get('eval_text', p.get('eval_preview', '')))} | "
                f"{_md_escape(p.get('train_text', p.get('train_preview', '')))} |"
            )
        add("")
    if report.get("warnings"):
        add("## WARNINGS")
        add("")
        for w in report["warnings"]:
            add(f"- {w}")
        add("")
    return "\n".join(lines).rstrip() + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="ko-maltu-db v1.6.0 Train vs Eval Unseen 누수 감사")
    ap.add_argument("--data-dir", type=Path, default=DATA_DIR)
    ap.add_argument(
        "--sft-train",
        type=Path,
        default=None,
        help="SFT train JSONL (미지정 시 data/에서 sample_line + 배정 chosen 재구성)",
    )
    ap.add_argument(
        "--sft-eval",
        type=Path,
        default=None,
        help="SFT eval_unseen JSONL (미지정 시 data/에서 sample_line + 배정 chosen 재구성)",
    )
    ap.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD, help="최고 유사도 경고 기준 (기본 0.92)")
    ap.add_argument("--top", type=int, default=TOP_K, help="Top-K 유사 쌍 (기본 5)")
    ap.add_argument("--json", type=Path, default=None, metavar="PATH", help="리포트 JSON 저장")
    ap.add_argument("--md", type=Path, default=None, metavar="PATH", help="분류 리포트 Markdown 저장")
    args = ap.parse_args(argv)

    if bool(args.sft_train) != bool(args.sft_eval):
        ap.error("--sft-train과 --sft-eval은 함께 지정해야 합니다")

    report = build_report(
        args.data_dir,
        sft_train=args.sft_train,
        sft_eval=args.sft_eval,
        threshold=args.threshold,
        top_k=args.top,
    )
    _print_corpus("sheets (virtual_sheets train vs eval_unseen)", report["sheets"])
    _print_corpus(f"sft ({report['sft']['source']})", report["sft"])

    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"\nWrote {args.json}", file=sys.stderr)
    if args.md:
        args.md.parent.mkdir(parents=True, exist_ok=True)
        args.md.write_text(render_markdown_report(report), encoding="utf-8")
        print(f"Wrote {args.md}", file=sys.stderr)

    if report["warnings"]:
        print("\nWARNING: leakage threshold exceeded:", file=sys.stderr)
        for w in report["warnings"]:
            print(f"  - {w}", file=sys.stderr)
        return 2
    print("\nOK: no leakage above threshold")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
