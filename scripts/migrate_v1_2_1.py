#!/usr/bin/env python3
"""ko-maltu-db v1.2.1 마이그레이션: v1.2.0 기계적 스플라이스 정리 · 지정 문구 수정.

v1.2.0의 `scripts/migrate_v1_2_0.py`는 `avoid_examples` 하드 네거티브를 만들면서
문장 앞·중간에 접두·삽입문을 기계적으로 이어 붙였다(원인 3가지).

1. `_gold_candidates()`가 `저는`, `당신의 {category}에 대해 말씀드리면`,
   `{category}을 통해 말씀드리면`, `이 연락을 통해 전달드리면` 등 9종 접두·삽입문을
   무조건 이어 붙였다.
2. `derived`가 이미 `"{category}에 대해 말씀드리면…"`을 붙인 문장 앞에 `저는/나는`을
   또 붙여 이중 스플라이싱을 만들었다.
3. `migrate()`의 `flagged_indices`가 레코드별이 아니라 파일 단위 위치 목록이라
   같은 파일 안의 다른 레코드 항목을 잘못 건드렸다.

v1.2.1은 위 3개 버그를 `scripts/migrate_v1_2_0.py`에서 고치고(실제 구문 변환만 채택),
현재 데이터에 남은 기계적 스플라이스 `avoid_examples`와 `…대응이 필요하다고 판단됩니다.`
상투어만 골라 **문법적으로 깨끗한 문어체/번역투 문장**으로 다시 쓴다. v1.2.0의 좋은 변경
(Track E 47건 검수, 전라 밈 정리, `validate.py` 10a~10d, `human_regression` 스캐폴드)은
그대로 보존한다.

추가 지정 문구 수정:
- `lh0003` Turn 1: 화자 A(민재)가 자기 이름을 부르던 `민재, 오늘은 같이…` → `도현아, 오늘은 같이…`
- `g0203_polite_warm`: `아침에 뵙니 반갑네요.` → `아침에 뵈니까 반갑네요.`
- `em0002_playful`: `다음에는 저희 빵집 일손이 필요하시면 제가 도와드릴게요.` →
  `다음에 저희 빵집에 오시면 갓 구운 빵 하나 꼭 챙겨 드릴게요.`
- `g4201_polite_neutral`: 스플라이스 항목을 `확인하였습니다. 요청하신 사항을 처리하도록 하겠습니다.`로 교체

사용:
    python3 scripts/migrate_v1_2_1.py --check    # 파일을 쓰지 않고 현황만 출력
    python3 scripts/migrate_v1_2_1.py            # 적용 (멱등: 이미 v1.2.1이면 무변경)
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"

sys.path.insert(0, str(Path(__file__).resolve().parent))
import eval_placeholders as placeholder_lib  # noqa: E402
import migrate_v1_2_0 as M  # noqa: E402
import validate as V  # noqa: E402

MAX_AVOID_REPEAT = 2
MAX_CANDIDATE_TRIES = 120

# ---------------------------------------------------------------------------
# 지정 문구 수정 (김재현님 요청 — 그대로 반영)
# ---------------------------------------------------------------------------
TEXT_FIX: dict[str, str] = {
    "g0203_polite_warm": "안녕하세요! 아침에 뵈니까 반갑네요. 오늘도 좋은 하루 보내세요.",
    "em0002_playful": "단골님, 이사 도와주셔서 정말 살았어요! 다음에 저희 빵집에 오시면 갓 구운 빵 하나 꼭 챙겨 드릴게요.",
}

# 턴 단위 수정: (record_id, turn_number) -> (before, after)
TURN_FIX: dict[tuple[str, int], tuple[str, str]] = {
    ("lh0003", 1): (
        "민재, 오늘은 같이 오 분 페이스로 열 킬로미터 완주해 보자.",
        "도현아, 오늘은 같이 오 분 페이스로 열 킬로미터 완주해 보자.",
    ),
}

# avoid_examples 슬롯 지정 교체: (record_id, index) -> 정확한 문장
AVOID_EXACT: dict[tuple[str, int], str] = {
    ("g4201_polite_neutral", 0): "확인하였습니다. 요청하신 사항을 처리하도록 하겠습니다.",
}

# ---------------------------------------------------------------------------
# 스플라이스 패턴 탐지
# ---------------------------------------------------------------------------
# 1) 절 삽입형: "…에 대해 말씀드리면,", "…에 관한 말씀을 드리면,", "…을 통해 말씀드리면,"
#    "…에 대한 이야기를 통해 말씀드리면,", "이 메시지를 통해 말씀드리면,",
#    "이 연락을 통해 전달드리면,", "…에 대해 전달드리면," 및 모든 "…드리면,"
SPLICE_CLAUSE_RE = re.compile(
    r"(?:에 대해 말씀드리면,|에 관한 말씀을 드리면,|에 대한 이야기를 통해 말씀드리면,"
    r"|이 메시지를 통해 말씀드리면,|이 연락을 통해 전달드리면,|에 대해 전달드리면,"
    r"|(?:을|를) 통해 말씀드리면,|(?:을|를) 통해 전달드리면,|드리면,)"
)
# 2) 경유 삽입형 / 어색한 "말씀" 결합형: "…메시지를 통해", "…연락을 통해",
#    "…말씀을 통해", "…내용을 통해", "…건을 통해", "…말씀을/말씀들을 전달드리는"
SPLICE_THROUGH_RE = re.compile(
    r"(?:메시지를 통해|연락을 통해|말씀을 통해|내용을 통해|건을 통해"
    r"|말씀들을 전달드리는|말씀들을 전달하는|말씀을 전달드리는)"
)
# 3) "당신의 {category} …" 접두형
SPLICE_DANGSIN_PREFIX_RE = re.compile(r"^당신의 ")
# 4) 주어 접두·삽입형
SPLICE_PRON_PREFIX_RE = re.compile(r"^(저는|나는|당신은|너는)\s+")
SPLICE_LEAD_PRON_RE = re.compile(r"^(.{1,20}?)(?:[,，.!?…~]\s*|\s+)(저는|나는|당신은|너는)\s+(.*)$")
# 5) 상투어 "…대응이 필요하다고 판단됩니다."
JUDGMENT_BOILERPLATE_RE = re.compile(r"대응이 필요하다고 판단됩니다")

SPLICE_KINDS: tuple[str, ...] = (
    "clause_splice",
    "through_splice",
    "dangsin_prefix",
    "pron_prefix",
    "lead_pron_prefix",
    "judgment_boilerplate",
)


def _gold_like(rest: str, golds: list[str], tcs: set[str]) -> bool:
    """pron 뒤에 남은 문장이 원래 발화(또는 그 구문 변형)를 거의 그대로 유지하는지."""
    rest = rest.strip()
    if not rest:
        return False
    if rest in tcs:
        return True
    for g in golds:
        g = g.strip()
        if not g:
            continue
        if rest == g:
            return True
        if rest in g and len(g) - len(rest) <= 12:
            return True
        if len(g) >= 8 and rest.startswith(g):
            # 원문 뒤에 v0.9 키워드 꼬리말("추가 문의 사항은…")이 붙은 스플라이스
            return True
        if g in rest and len(rest) - len(g) <= 40:
            return True
        try:
            if SequenceMatcher(None, rest, g).ratio() >= 0.8:
                return True
        except Exception:  # pragma: no cover - defensive
            pass
    return False


def transform_candidates(rec: dict[str, Any]) -> list[str]:
    """레코드의 실제 발화(들)에서 구문 변환으로만 만든 깨끗한 하드 네거티브 후보."""
    golds = M._short_gold(rec).strip()
    ordered: list[str] = []
    style = rec.get("style") if isinstance(rec.get("style"), str) else ""
    if style.startswith("dialect") and isinstance(rec.get("base_text"), str) and rec["base_text"]:
        ordered.append(rec["base_text"])
    if golds:
        ordered.append(golds)
    turns = rec.get("turns")
    if isinstance(turns, list):
        for speaker in ("B", "A"):
            for turn in turns:
                if (
                    isinstance(turn, dict)
                    and turn.get("speaker") == speaker
                    and isinstance(turn.get("text"), str)
                    and turn["text"].strip()
                ):
                    ordered.append(turn["text"])
    for field in ("response", "text", "base_text"):
        value = rec.get(field)
        if isinstance(value, str) and value.strip():
            ordered.append(value)
    out: list[str] = []
    for gold in dict.fromkeys(ordered):
        for cand in M._gold_candidates(rec, gold):
            if cand not in out:
                out.append(cand)
    return out


def _record_gold_like_pool(rec: dict[str, Any]) -> tuple[list[str], set[str]]:
    golds: list[str] = []
    turns = rec.get("turns")
    if isinstance(turns, list):
        for t in turns:
            if isinstance(t, dict) and isinstance(t.get("text"), str):
                golds.append(t["text"])
    for field in ("text", "response", "base_text"):
        value = rec.get(field)
        if isinstance(value, str):
            golds.append(value)
    tcs = set(transform_candidates(rec))
    return golds, tcs


def classify_splice(rec: dict[str, Any], example: str) -> str | None:
    """`avoid_examples` 항목이 v1.2.0 기계적 스플라이스/상투어면 그 종류를 돌려준다."""
    if not isinstance(example, str) or not example.strip():
        return None
    ex = example.strip()
    if SPLICE_CLAUSE_RE.search(ex):
        return "clause_splice"
    if SPLICE_THROUGH_RE.search(ex):
        return "through_splice"
    if SPLICE_DANGSIN_PREFIX_RE.match(ex):
        cat = rec.get("category") if isinstance(rec.get("category"), str) else ""
        if cat.strip() and cat.strip() in ex:
            return "dangsin_prefix"
        # "당신의 근황이 궁금합니다." 같은 기존의 깨끗한 문어체 대조문은 건드리지 않는다.
    if JUDGMENT_BOILERPLATE_RE.search(ex):
        return "judgment_boilerplate"
    golds, tcs = _record_gold_like_pool(rec)
    m = SPLICE_PRON_PREFIX_RE.match(ex)
    if m:
        rest = ex[m.end() :].strip()
        if _gold_like(rest, golds, tcs):
            return "pron_prefix"
        # 주어가 없는 원문 발화·그 구문 변형이 뒤따를 때만 스플라이스로 본다.
        # ("저는 부모님 안부 전화 관련 절차를…" 같은 기존 fallback 프레임은 건드리지 않는다.)
        return None
    m2 = SPLICE_LEAD_PRON_RE.match(ex)
    if m2:
        rest = m2.group(3).strip()
        if _gold_like(rest, golds, tcs):
            return "lead_pron_prefix"
    return None


# ---------------------------------------------------------------------------
# 후보 생성 · 검증
# ---------------------------------------------------------------------------
def _rotated(items: list[str], key: str) -> list[str]:
    if not items:
        return items
    offset = int(hashlib.sha256(key.encode("utf-8")).hexdigest()[:8], 16) % len(items)
    return items[offset:] + items[:offset]


def _has_keyword(values: list[str], kws: tuple[str, ...]) -> bool:
    return any(k in v for v in values for k in kws)


def _candidate_ok(
    cand: str,
    rec: dict[str, Any],
    *,
    used: set[str],
    global_counts: Counter[str],
    file_skeleton_counts: Counter[str],
) -> bool:
    if not isinstance(cand, str):
        return False
    cand = M._clean(cand)
    if len(cand) < 4:
        return False
    if cand in used:
        return False
    if global_counts.get(cand, 0) >= 1:
        return False
    if any(ch in cand for ch in "“”\"‘’'"):
        return False
    if V.find_avoid_stage2_boilerplate(cand) is not None:
        return False
    if V.find_meta_wrapper(cand) is not None:
        return False
    if placeholder_lib.find_literal_josa_errors(cand):
        return False
    if V.AVOID_EXAMPLE_BOILERPLATE_RE.search(cand):
        return False
    rec_text = rec.get("text")
    if isinstance(rec_text, str) and M._clean(cand) == M._clean(rec_text):
        return False
    # 새로 만드는 문장은 스플라이스/상투어가 아니어야 한다.
    if classify_splice(rec, cand) is not None:
        return False
    # 규칙 2(주어만 덧붙이기)에 걸리지 않아야 한다.
    if pronoun_only_prefix_of_text(rec, cand):
        return False
    if not cand:
        return False
    skeleton = V.normalize_avoid_skeleton(cand, rec)
    if file_skeleton_counts.get(skeleton, 0) >= V.AVOID_SKELETON_MAX_PER_FILE:
        return False
    return True


def pronoun_only_prefix_of_text(rec: dict[str, Any], example: str) -> bool:
    """v1.2.1 규칙: `text` 본문의 80% 이상을 그대로 두고 주어(저는/나는/당신은)만 앞에 붙였는지."""
    if not isinstance(example, str):
        return False
    m = SPLICE_PRON_PREFIX_RE.match(example.strip())
    if not m:
        return False
    rest = example.strip()[m.end() :].strip()
    texts: list[str] = []
    turns = rec.get("turns")
    if isinstance(turns, list):
        texts.extend(t["text"] for t in turns if isinstance(t, dict) and isinstance(t.get("text"), str))
    for field in ("text", "response"):
        v = rec.get(field)
        if isinstance(v, str) and v.strip():
            texts.append(v)
    for gold in texts:
        gold = gold.strip()
        if not gold:
            continue
        if rest == gold:
            return True
        if rest in gold and len(gold) - len(rest) <= max(4, int(len(gold) * 0.2)):
            return True
        if len(rest) >= 0.8 * len(gold) and len(rest) <= 1.2 * len(gold):
            try:
                if SequenceMatcher(None, rest, gold).ratio() >= 0.8:
                    return True
            except Exception:  # pragma: no cover
                pass
    return False


def fallback_candidates(rec: dict[str, Any]) -> list[str]:
    cat = rec.get("category") if isinstance(rec.get("category"), str) else ""
    if not cat.strip():
        return []
    return [M._render_frame(frame, rec) for frame in M._FALLBACK_FRAMES]


def _keyword_tiers(rec: dict[str, Any], kw_kind: str) -> tuple[list[str], list[str]]:
    frames = [M._render_frame(f, rec) for f in M._KEYWORD_FALLBACK_FRAMES[kw_kind]]
    suffixes = list(dict.fromkeys(M._KEYWORD_SUFFIXES[kw_kind]))
    base = transform_candidates(rec) + fallback_candidates(rec)
    suffixed = [M._clean(f"{cand} {suffix}") for cand in base for suffix in suffixes]
    return suffixed, frames


def pick_candidate(
    rec: dict[str, Any],
    *,
    rid_key: str,
    used: set[str],
    global_counts: Counter[str],
    file_skeleton_counts: Counter[str],
    kw_kind: str | None,
) -> str:
    tiers: list[list[str]] = []
    if kw_kind:
        suffixed, frames = _keyword_tiers(rec, kw_kind)
        tiers.extend([suffixed, frames])
    tiers.append(transform_candidates(rec))
    tiers.append(fallback_candidates(rec))
    existing = set(used)
    for tier in tiers:
        for cand in _rotated(list(tier), rid_key):
            cand = M._clean(cand)
            if _candidate_ok(
                cand,
                rec,
                used=existing,
                global_counts=global_counts,
                file_skeleton_counts=file_skeleton_counts,
            ):
                return cand
    raise SystemExit(f"could not find valid avoid_example candidate for {rid_key}")


# ---------------------------------------------------------------------------
# 파일 입출력
# ---------------------------------------------------------------------------
def iter_data_files(data_dir: Path) -> list[Path]:
    return [p for p in sorted(data_dir.rglob("*.jsonl")) if "sheets" not in p.parts]


def load_records(path: Path) -> list[dict[str, Any]]:
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            out.append(json.loads(line))
    return out


def dump_records(recs: list[dict[str, Any]]) -> str:
    return "\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in recs) + "\n"


# ---------------------------------------------------------------------------
# 마이그레이션 본체
# ---------------------------------------------------------------------------
def migrate(data_dir: Path = DATA_DIR, apply: bool = True) -> dict[str, Any]:
    files = iter_data_files(data_dir)
    loaded: list[tuple[Path, list[dict[str, Any]]]] = []
    for path in files:
        loaded.append((path, load_records(path)))

    report: dict[str, Any] = {
        "files": len(files),
        "text_fixed": [],
        "turn_fixed": [],
        "avoid_before": Counter(),
        "avoid_after": Counter(),
        "replaced_per_file": {},
        "records_per_file": {},
        "replaced_total": 0,
        "records_total": 0,
        "samples": [],
    }

    # 1) 지정 text / turn 수정
    for _path, recs in loaded:
        for rec in recs:
            rid = str(rec.get("id"))
            if rid in TEXT_FIX and rec.get("text") != TEXT_FIX[rid]:
                report["text_fixed"].append({"id": rid, "before": rec.get("text"), "after": TEXT_FIX[rid]})
                rec["text"] = TEXT_FIX[rid]
            turns = rec.get("turns")
            if isinstance(turns, list):
                for turn in turns:
                    if not isinstance(turn, dict):
                        continue
                    key = (rid, turn.get("turn"))
                    if key in TURN_FIX:
                        before, after = TURN_FIX[key]
                        if turn.get("text") == before:
                            turn["text"] = after
                            report["turn_fixed"].append({"id": rid, "turn": turn.get("turn"), "before": before, "after": after})

    # 2) 스플라이스 탐지 (before 카운트)
    classified: dict[tuple[int, int], dict[int, str]] = {}
    for f_idx, (_path, recs) in enumerate(loaded):
        for rec_idx, rec in enumerate(recs):
            av = rec.get("avoid_examples")
            if not isinstance(av, list):
                continue
            hits: dict[int, str] = {}
            for i, ex in enumerate(av):
                if not isinstance(ex, str):
                    continue
                if (str(rec.get("id")), i) in AVOID_EXACT:
                    continue
                kind = classify_splice(rec, ex)
                if kind:
                    hits[i] = kind
                    report["avoid_before"][kind] += 1
            if hits:
                classified[(f_idx, rec_idx)] = hits

    # 3) 보존 항목으로 전역 카운터 · 파일별 골격 카운터 초기화
    global_counts: Counter[str] = Counter()
    file_skeletons: dict[str, Counter[str]] = {}
    for f_idx, (path, recs) in enumerate(loaded):
        skel_counts: Counter[str] = Counter()
        for rec_idx, rec in enumerate(recs):
            av = rec.get("avoid_examples")
            if not isinstance(av, list):
                continue
            hits = classified.get((f_idx, rec_idx), {})
            for i, ex in enumerate(av):
                if not isinstance(ex, str):
                    continue
                if i in hits:
                    continue
                global_counts[ex] += 1
                skel_counts[V.normalize_avoid_skeleton(ex, rec)] += 1
        file_skeletons[path.name] = skel_counts

    # 4) 교체 적용
    for f_idx, (path, recs) in enumerate(loaded):
        is_short_reactions = path.name == "short_reactions_v9.jsonl"
        is_refusal = path.name == "in_character_refusal_v9.jsonl"
        n_replaced = 0
        n_records = 0
        for rec_idx, rec in enumerate(recs):
            av = rec.get("avoid_examples")
            if not isinstance(av, list):
                continue
            rid = str(rec.get("id"))
            hits = classified.get((f_idx, rec_idx), {})
            exact_slots = [i for i in range(len(av)) if (rid, i) in AVOID_EXACT]
            if not hits and not any(av[i] != AVOID_EXACT[(rid, i)] for i in exact_slots):
                continue

            touched = False
            # 4a) 지정 문장 슬롯 (예: g4201_polite_neutral[0])
            for i in exact_slots:
                target = AVOID_EXACT[(rid, i)]
                if av[i] != target:
                    av[i] = target
                    touched = True
                    n_replaced += 1
                    report["avoid_after"]["exact_override"] += 0
                    global_counts[target] += 1
                    file_skeletons[path.name][V.normalize_avoid_skeleton(target, rec)] += 1

            if hits:
                hit_indices = sorted(hits)
                kept = [av[i] for i in range(len(av)) if i not in hits and isinstance(av[i], str)]
                used: set[str] = set(kept)
                used.update(av[i] for i in exact_slots if isinstance(av[i], str))
                kw_kind: str | None = None
                if is_short_reactions and not _has_keyword(kept, M.SHORT_REACTION_REQUIRED_KWS):
                    kw_kind = "short_reactions"
                if is_refusal and not _has_keyword(kept, M.REFUSAL_REQUIRED_KWS):
                    kw_kind = "refusal"
                for pos, i in enumerate(hit_indices):
                    use_kw = kw_kind if pos == len(hit_indices) - 1 else None
                    cand = pick_candidate(
                        rec,
                        rid_key=f"{rid}#{i}",
                        used=used,
                        global_counts=global_counts,
                        file_skeleton_counts=file_skeletons[path.name],
                        kw_kind=use_kw,
                    )
                    av[i] = cand
                    used.add(cand)
                    global_counts[cand] += 1
                    file_skeletons[path.name][V.normalize_avoid_skeleton(cand, rec)] += 1
                    report["avoid_after"][hits[i]] += 0  # replaced entries no longer count as splices
                    n_replaced += 1
                    touched = True
                n_records += 1
                if len(report["samples"]) < 24:
                    report["samples"].append((rid, list(av)))

            if touched and rid in ("g4005_dialect_gangwon", "g4003_dialect_jeolla", "g4201_polite_neutral", "m1002"):
                report.setdefault("user_spot_checks", {})[rid] = list(av)

        if n_replaced:
            report["replaced_per_file"][path.name] = n_replaced
            report["records_per_file"][path.name] = n_records
            report["replaced_total"] += n_replaced
            report["records_total"] += n_records

    # 5) after 카운트 (남은 스플라이스 재스캔)
    for f_idx, (path, recs) in enumerate(loaded):
        for rec in recs:
            av = rec.get("avoid_examples")
            if not isinstance(av, list):
                continue
            for i, ex in enumerate(av):
                if not isinstance(ex, str):
                    continue
                if (str(rec.get("id")), i) in AVOID_EXACT:
                    continue
                kind = classify_splice(rec, ex)
                if kind:
                    report["avoid_after"][kind] += 1

    if apply:
        for path, recs in loaded:
            path.write_text(dump_records(recs), encoding="utf-8")

    return report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="ko-maltu-db v1.2.1 스플라이스 정리 마이그레이션")
    ap.add_argument("--data-dir", type=Path, default=DATA_DIR)
    ap.add_argument("--check", action="store_true", help="파일을 쓰지 않고 변경 예정 현황만 출력")
    ap.add_argument("--samples", type=int, default=12, help="미리보기 샘플 수")
    args = ap.parse_args(argv)

    report = migrate(args.data_dir, apply=not args.check)
    verb = "would replace" if args.check else "replaced"
    print(
        f"{'CHECK' if args.check else 'DONE'}: {report['files']} file(s), "
        f"{report['records_total']} record(s), {report['replaced_total']} avoid_examples {verb}"
    )
    print(f"text fixed: {len(report['text_fixed'])}, turns fixed: {len(report['turn_fixed'])}")
    print("before:", dict(report["avoid_before"]))
    print("after :", dict(report["avoid_after"]))
    for name in sorted(report["replaced_per_file"]):
        print(f"  {name}: records={report['records_per_file'][name]} replaced={report['replaced_per_file'][name]}")
    for rid, av in (report.get("user_spot_checks") or {}).items():
        print(f"  spot[{rid}]: {av}")
    print(f"\n[샘플 {args.samples}건]")
    for rid, av in report["samples"][: args.samples]:
        print(f"  {rid}: {av}")
    if sum(report["avoid_after"].values()):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
