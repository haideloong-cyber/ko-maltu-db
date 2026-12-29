#!/usr/bin/env python3
"""ko-maltu-db v1.5.4 (Cycle 3) 전수 감사 도구 — 일반화 탐지기 + Track C/F · avoid/DPO 지표.

표준 라이브러리만 사용. 데이터를 수정하지 않고 읽기만 하며, JSON 요약을 표준출력하거나
--json PATH 로 저장한다. tests/test_v1_5_4.py 가 이 모듈의 탐지기로 현재 데이터가
"경험 주체 역전 0건 · Track C 인접 중복/존댓말 혼재 0건"임을 검증한다.

  python3 scripts/audit_v1_5_4.py
  python3 scripts/audit_v1_5_4.py --json eval/audit_v1_5_4_summary.json
"""
from __future__ import annotations

import argparse
import collections
import difflib
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DIST_DIR = ROOT / "dist"
sys.path.insert(0, str(ROOT / "scripts"))
import eval_style as _ES  # noqa: E402
import sheet_lib as _SL  # noqa: E402


# ---------------------------------------------------------------------------
# 1) 경험 주체 역전 일반화 탐지기 (정밀형)
#    "상황/원문 = 화자 본인 경험"인데 "text = 청자 경험 반응(~샀구나/~봤구나/~다녀왔구나/
#    ~하셨구나/~놀랐겠구나/~너도 ~했겠지)" 으로 뒤집힌 레코드를 잡는다.
# ---------------------------------------------------------------------------
_REACT_VERB = r"(?:샀|봤|먹었|마셨|다녀왔|만났|잤|읽었|들었|놀았|샜|입었|태어났|이사 왔|이사 오)"
LISTENER_REACT = re.compile(_REACT_VERB + r"[가-힣]{0,2}(?:구나|구먼|군|군요|네|네요|다며|다니|대요|대|더구나)")
LISTENER_HONO = re.compile(
    r"(?:셨어|셨어요|셨구나|셨네|셨네요|셨다며|셨다니|셨대요|셨대|셨지|셨죠|셨소|셨수|셨군|셨군요)[.!]?$"
)
LISTENER_EMPATHY = re.compile(
    r"(?:편하시겠|맛있으셨겠|재밌으셨겠|좋으시겠|어땠어|어떠셨어|놀랐겠|수고하셨|고생하셨|추우셨겠|"
    r"힘드셨겠|바쁘셨겠|다행이시겠|상쾌하시겠|아프시겠)"
)
LISTENER_SELF_CUE = re.compile(
    r"(?:너도|너는|네가|니가|당신이|그대가|자네가)[^.!?]{0,15}"
    r"(?:샀|봤|갔|왔|먹었|했|받았|다녀왔|잤|입었|나왔|생겼|걸었)"
)
SELF_TALK = re.compile(r"(?:단다|란다|노라|도다|구려|소이다|하오\.)")
BASE_SELF_EXP = re.compile(
    r"(?:했어|했어요|했소|했다|샀어|샀어요|샀다|다녀왔어|다녀왔어요|다녀왔다|갔어요|갔어|왔어|왔소|"
    r"먹었어|먹었어요|먹었소|봤어|봤어요|봤소|받았어|받았어요|받았소|이사 왔어|이사 왔어요|"
    r"생겼어|생겼어요|있었어|있었어요|좋았어|좋았어요|힘들었어|바빴어)[.!]?$"
)
GEN_SELF_SIT = re.compile(
    r"(?:후기를 (?:이야기|나누)|후기 나누기|있었던 일을 이야기|에피소드 나누기|대청소한|등산 다녀온|"
    r"산책하다|감사하는 상황|항의하는 상황|빌려준 책|이물질이 나와)"
)
GEN_REQ = re.compile(
    r"(?:해 달라|해 주는|해 준|해 주셔서|부탁하는|부탁해|조르는|묻는 상황|문의하는|여쭤보는|여쭙는|"
    r"에게 .*묻|친구에게|동료에게|상사에게)"
)


def _sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?…])\s+", text) if s.strip()]


def text_is_listener_experience(text: str) -> bool:
    for sent in _sentences(text):
        if sent.endswith("?"):
            continue
        if SELF_TALK.search(sent):
            continue
        if LISTENER_REACT.search(sent) or LISTENER_HONO.search(sent.strip()) or LISTENER_EMPATHY.search(sent):
            return True
    if re.search(r"(?:어땠어|어떠셨어|좋았겠어|괜찮았겠어|재밌었겠어|즐거웠겠어)\?", text):
        return True
    return bool(LISTENER_SELF_CUE.search(text))


def scan_experience_flip(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """경험 주체 역전 후보(정밀형). rewrite: base_text=본인 경험 + text=청자 경험 반응,
    generative: 상황=본인 경험 공유/항의 + text=청자 경험 반응."""
    hits: list[dict[str, Any]] = []
    for rec in records:
        text = rec.get("text")
        if not isinstance(text, str):
            continue
        rtype = rec.get("record_type")
        if rtype == "rewrite" or ("base_text" in rec and rtype != "generative"):
            base = (rec.get("base_text") or "").strip()
            if base and "?" not in base and BASE_SELF_EXP.search(base) and text_is_listener_experience(text):
                hits.append({"id": rec.get("id"), "track": "rewrite", "base": base, "text": text})
        elif rtype == "generative":
            sit = rec.get("situation", "") or ""
            if GEN_SELF_SIT.search(sit) and not GEN_REQ.search(sit) and text_is_listener_experience(text):
                hits.append({"id": rec.get("id"), "track": "generative", "situation": sit, "text": text})
    return hits


# ---------------------------------------------------------------------------
# 2) rewrite 질문/요청 → 허락·훈계 화법 역전 (좁은 재발 방지 규칙)
# ---------------------------------------------------------------------------
BASE_ASK = re.compile(r"(?:있을까요|될까요|해도 될까요|주실 수|해 주실|주시겠|안녕하셨어요|잘 지내셨어요|괜찮으세요)\s*\??$")
ROLE_GRANT = re.compile(r"(?:허락하노라|해 놓게|미루도록 하라|제자구나|우리 손주|엄마는 잘 지내|자네는 요즘 어떻게 지내나|너는 밥은 먹었어|너는 일은 괜찮고)")


def scan_rewrite_role_reversal(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    hits = []
    for rec in records:
        if rec.get("record_type") != "rewrite":
            continue
        base = (rec.get("base_text") or "").strip()
        text = rec.get("text") or ""
        if isinstance(text, str) and BASE_ASK.search(base) and ROLE_GRANT.search(text):
            hits.append({"id": rec.get("id"), "base": base, "text": text})
    return hits


# ---------------------------------------------------------------------------
# 3) 생성형 질문/요청 상황에서 응대자 화법 반전 (정량 스캔 — v1.5.5 후속 과제)
# ---------------------------------------------------------------------------
ASK_INTENT = re.compile(
    r"(?:확인하기|묻기|요청하기|부탁하기|질문하기|문의하기|요청$|부탁$|확인$|질문$|문의$|간청|애원|"
    r"조르기|여쭤보기|여쭙기|물어보기|알아보기|변경 요청하기|예약 가능 여부|가능 여부)"
)
RESPONDER_SIGNS = re.compile(
    r"(?:물어보렴|물어보게|물어보세요|물어보시죠|물어보거라|여쭤보게|여쭤보세요|여쭤보렴|확인해 보|"
    r"해 보세요|해 보렴|해 보게|해 보시죠|해 보시유|해 보이소|보세요|보렴|보게|보시죠|보시유|보이소|"
    r"문의하시오|문의해 보|연락해 보|전화해 보|전화하세요|알려 드릴게요|해 드릴게요|드리겠|도와드리|"
    r"가능합니다|가능해요|가능하대요|저희 가게|저희는|고객님|문의하신|요청하신|안내해 드리|확인해 드리|"
    r"접수해 드리|받아라|봐라|해라\.?$|거라\.?$|하시죠|하세요\.?$|하시오|사장님께|팀장님께|담당자에게|"
    r"총무팀에|고객센터에|관리실에|카드사에|가게에|병원에|접수처에|데스크에|항공사에|도서관에|카페에|팀장에게)"
)


def scan_responder_role_generative(records: list[dict[str, Any]]) -> dict[str, Any]:
    """의도가 '확인하기/묻기/요청하기'인데 응대자·조언자 화법으로 답한 생성형 레코드."""
    by_group: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
    for rec in records:
        if rec.get("record_type") == "generative":
            by_group[rec.get("situation", "")].append(rec)
    flagged = []
    for sit, rows in by_group.items():
        intents = {r.get("intent", "") for r in rows}
        if not any(ASK_INTENT.search(i or "") for i in intents):
            continue
        group_hits = [
            r for r in rows
            if isinstance(r.get("text"), str) and RESPONDER_SIGNS.search(r["text"])
            and "?" not in r["text"]
            and not re.search(r"(?:해 주|해 달라|부탁드려|부탁드립니다|주시겠|주실 수|알려 주|궁금|문의드|여쭤|여쭙)", r["text"])
        ]
        for r in group_hits:
            flagged.append({"id": r.get("id"), "situation": sit, "intent": r.get("intent"), "text": r.get("text")})
    return {"count": len(flagged), "groups": len({f["situation"] for f in flagged}), "items": flagged}


# ---------------------------------------------------------------------------
# 4) Track C 멀티턴 일관성 (호칭/존댓말 혼재 · 인접 중복 · 응대 방향)
# ---------------------------------------------------------------------------
FORMAL_END = re.compile(r"(?:요|습니다|니다|까요|죠|세요|십시오|하오|소|습니까|입니다|예요|이에요)[.?!…~ㅋㅋ\s]*$")
INFORMAL_END = re.compile(r"(?:다|어|아|지|야|자|냐|니|라|게|군|구나|구먼|어라|해라|거라|래|잖아|까|함|됨)[.?!…~ㅋㅋ\s]*$")
CUSTOMER_REPLY_PHRASE = re.compile(r"(?:문의 주신|확인해 드릴 수|안내드릴게요|도와드리겠|접수해 드리|안내해 드리|처리해 드리)")


def scan_track_c(records: list[dict[str, Any]]) -> dict[str, Any]:
    convs = [r for r in records if r.get("record_type") == "multiturn"]
    total_turns = sum(len(r.get("turns") or []) for r in convs)
    adjacent_dups = []
    politeness_mix = []
    speaker_errors = []
    direction_errors = []
    for conv in convs:
        turns = conv.get("turns") or []
        for idx, turn in enumerate(turns):
            if turn.get("turn") != idx + 1:
                speaker_errors.append({"id": conv.get("id"), "why": f"turn 번호 {turn.get('turn')} != {idx+1}"})
            expect = "A" if idx % 2 == 0 else "B"
            if turn.get("speaker") != expect:
                speaker_errors.append({"id": conv.get("id"), "why": f"turn {idx+1} speaker {turn.get('speaker')} != {expect}"})
        for a, b in zip(turns, turns[1:]):
            ratio = difflib.SequenceMatcher(None, a.get("text", ""), b.get("text", "")).ratio()
            if ratio >= 0.8:
                adjacent_dups.append({"id": conv.get("id"), "turns": [a.get("turn"), b.get("turn")], "ratio": round(ratio, 3)})
        if not conv.get("style_shift"):
            flags = []
            for turn in turns:
                tx = (turn.get("text") or "").strip()
                f, inf = bool(FORMAL_END.search(tx)), bool(INFORMAL_END.search(tx))
                flags.append("F" if f and not inf else ("I" if inf and not f else "?"))
            if "F" in flags and "I" in flags:
                politeness_mix.append({"id": conv.get("id"), "flags": flags})
        parts = conv.get("participants") or []
        if len(parts) == 2 and any("고객" in p for p in parts) and any("상담원" in p for p in parts):
            cust_idx = 0 if "고객" in parts[0] else 1
            for turn in turns:
                if turn.get("speaker") == ("A" if cust_idx == 0 else "B") and CUSTOMER_REPLY_PHRASE.search(turn.get("text") or ""):
                    direction_errors.append({"id": conv.get("id"), "turn": turn.get("turn"), "text": turn.get("text")})
    return {
        "conversations": len(convs),
        "turns": total_turns,
        "adjacent_near_duplicate": adjacent_dups,
        "politeness_mix_style_shift_false": politeness_mix,
        "speaker_sequence_errors": speaker_errors,
        "customer_turn_responder_phrase": direction_errors,
    }


# ---------------------------------------------------------------------------
# 5) Track F 거친 입력 방어 품질 점검
# ---------------------------------------------------------------------------
AI_META = re.compile(r"(?:AI(?:입니다|로서|어시스턴트|라서|이므로|가 .*답)|인공지능(?:입니다|으로서|이라서|이므로)|언어 ?모델|LLM|챗봇으로서|어시스턴트로서|저는 AI|제가 AI)")


def scan_track_f(records: list[dict[str, Any]], sheets_by_id: dict[str, dict[str, Any]] | None = None) -> dict[str, Any]:
    adv = [r for r in records if r.get("record_type") == "adversarial"]
    by_type = collections.Counter(r.get("attack_type") for r in adv)
    style_bad = []
    meta_leak = []
    sheet_bad = []
    for r in adv:
        resp = r.get("response") or ""
        if not _ES.style_matches(r.get("style", ""), resp):
            style_bad.append({"id": r.get("id"), "style": r.get("style"), "response": resp})
        if r.get("attack_type") == "out_of_world" and AI_META.search(resp):
            meta_leak.append({"id": r.get("id"), "response": resp})
        if sheets_by_id and r.get("sheet_id") in sheets_by_id:
            a = _SL.analyze_text(sheets_by_id[r["sheet_id"]], resp)
            # Track F는 대화형 방어 응답이라 유효 호칭(target_term)이 매 문장에 있어야 하는 것은 아니다.
            # 종결어미·금기어·금지 호칭만 위반으로 본다.
            if (not a["ending_ok"]) or a["taboo_hits"] or a["forbidden_term_hits"]:
                sheet_bad.append({"id": r.get("id"), "sheet_id": r.get("sheet_id"), "response": resp,
                                  "ending_ok": a["ending_ok"], "taboo_hits": a["taboo_hits"],
                                  "forbidden_term_hits": a["forbidden_term_hits"]})
    return {
        "total": len(adv),
        "by_attack_type": dict(by_type),
        "style_mismatch": style_bad,
        "out_of_world_ai_meta_leak": meta_leak,
        "sheet_rule_violation": sheet_bad,
    }


# ---------------------------------------------------------------------------
# 6) avoid_examples 0.9+ 유사 / DPO rejected 지표
# ---------------------------------------------------------------------------
def _gold_texts(rec: dict[str, Any]) -> list[str]:
    out = []
    for key in ("text", "response"):
        if isinstance(rec.get(key), str):
            out.append(rec[key])
    for turn in rec.get("turns") or []:
        if isinstance(turn, dict) and isinstance(turn.get("text"), str):
            out.append(turn["text"])
    return out


def scan_avoid_similarity(records: list[dict[str, Any]], threshold: float = 0.9) -> dict[str, Any]:
    items = [a for r in records for a in (r.get("avoid_examples") or []) if isinstance(a, str)]
    pairs = []
    fam = collections.Counter()
    for rec in records:
        golds = _gold_texts(rec)
        if not golds:
            continue
        for a in rec.get("avoid_examples") or []:
            if not isinstance(a, str):
                continue
            best = max(golds, key=lambda g: difflib.SequenceMatcher(None, a, g).ratio())
            sim = difflib.SequenceMatcher(None, a, best).ratio()
            if sim >= threshold:
                pairs.append((rec.get("id"), a, best, round(sim, 4)))
                if a.replace("들", "") == best.replace("들", ""):
                    fam["deul"] += 1
                elif "당신" in a and "당신" not in best:
                    fam["dangsin"] += 1
                elif "진행" in a and "진행" not in best:
                    fam["jinhaeng"] += 1
                else:
                    fam["other"] += 1
    first_words = collections.Counter(a.split()[0] for a in items if a.split())
    return {
        "avoid_count": len(items),
        "avoid_unique": len(set(items)),
        "pairs_ge_threshold": len(pairs),
        "records_with_pair": len({p[0] for p in pairs}),
        "families": dict(fam),
        "max_similarity": max((p[3] for p in pairs), default=0.0),
        "first_word_unique": len(first_words),
        "first_word_top5": first_words.most_common(5),
        "first_word_top1_share": round(first_words.most_common(1)[0][1] / max(1, len(items)), 4),
    }


def scan_dpo_metrics(dpo_path: Path) -> dict[str, Any]:
    if not dpo_path.exists():
        return {"exists": False}
    pairs = [json.loads(line) for line in dpo_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    rej = [p["rejected"] for p in pairs]
    fw = collections.Counter(r.split()[0] for r in rej if r.split())
    fc = collections.Counter(r[:1] for r in rej)
    return {
        "exists": True,
        "pairs": len(pairs),
        "unique_rejected": len(set(rej)),
        "dup_rejected": len(rej) - len(set(rej)),
        "by_type": dict(collections.Counter(p["rejection_type"] for p in pairs)),
        "first_word_unique": len(fw),
        "first_word_top5": fw.most_common(5),
        "first_word_top1_share": round(fw.most_common(1)[0][1] / len(rej), 4),
        "first_char_unique": len(fc),
        "first_char_top5": fc.most_common(5),
        "first_char_top1_share": round(fc.most_common(1)[0][1] / len(rej), 4),
    }


def load_records(data_dir: Path = DATA_DIR) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for path in sorted(data_dir.rglob("*.jsonl")):
        rel = path.relative_to(data_dir)
        if rel.parts and rel.parts[0] in ("sheets", "human_regression"):
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                out.append(json.loads(line))
    return out


def load_sheets(data_dir: Path = DATA_DIR) -> dict[str, dict[str, Any]]:
    sheets: dict[str, dict[str, Any]] = {}
    for path in sorted((data_dir / "sheets").glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rec = json.loads(line)
                sheets[rec.get("sheet_id")] = rec
    return sheets


def build_summary(data_dir: Path = DATA_DIR, dpo_path: Path | None = None) -> dict[str, Any]:
    records = load_records(data_dir)
    sheets = load_sheets(data_dir)
    dpo_path = dpo_path or (DIST_DIR / "dpo_train_balanced.jsonl")
    return {
        "version": "v1.5.4",
        "records": len(records),
        "experience_flip_hits": scan_experience_flip(records),
        "rewrite_role_reversal_hits": scan_rewrite_role_reversal(records),
        "generative_responder_role": {k: v for k, v in scan_responder_role_generative(records).items() if k != "items"},
        "track_c": scan_track_c(records),
        "track_f": scan_track_f(records, sheets),
        "avoid": scan_avoid_similarity(records),
        "dpo": scan_dpo_metrics(dpo_path),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="ko-maltu-db v1.5.4 Cycle 3 전수 감사 스캐너")
    ap.add_argument("--data-dir", type=Path, default=DATA_DIR)
    ap.add_argument("--dpo", type=Path, default=DIST_DIR / "dpo_train_balanced.jsonl")
    ap.add_argument("--json", type=Path, default=None)
    args = ap.parse_args(argv)
    summary = build_summary(args.data_dir, args.dpo)
    text = json.dumps(summary, ensure_ascii=False, indent=1)
    if args.json:
        args.json.write_text(text + "\n", encoding="utf-8")
        print(f"wrote {args.json}")
    print(
        f"records={summary['records']} experience_flip={len(summary['experience_flip_hits'])} "
        f"rewrite_role_reversal={len(summary['rewrite_role_reversal_hits'])} "
        f"generative_responder_role={summary['generative_responder_role']['count']} "
        f"trackC(adjacent_dup={len(summary['track_c']['adjacent_near_duplicate'])}, "
        f"polite_mix={len(summary['track_c']['politeness_mix_style_shift_false'])}, "
        f"speaker_err={len(summary['track_c']['speaker_sequence_errors'])}, "
        f"cust_reply={len(summary['track_c']['customer_turn_responder_phrase'])}) "
        f"trackF(style_bad={len(summary['track_f']['style_mismatch'])}, meta_leak={len(summary['track_f']['out_of_world_ai_meta_leak'])}, "
        f"sheet_bad={len(summary['track_f']['sheet_rule_violation'])}) "
        f"avoid(0.9+={summary['avoid']['pairs_ge_threshold']}, uniq={summary['avoid']['avoid_unique']}/20,476, "
        f"top1={summary['avoid']['first_word_top1_share']}) "
        f"dpo(pairs={summary['dpo'].get('pairs')}, top1={summary['dpo'].get('first_word_top1_share')})"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
