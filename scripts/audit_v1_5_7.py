#!/usr/bin/env python3
"""ko-maltu-db v1.5.7 (Cycle 6) 전수 감사 도구 — 호환 슬롯 금기어 정밀 감사 + Track C/F · avoid/DPO 첫 글자 지표.

표준 라이브러리만 사용. 데이터를 수정하지 않고 읽기만 하며, JSON 요약을 표준출력하거나
--json PATH 로 저장한다. tests/test_v1_5_5.py 가 이 모듈의 탐지기로 현재 데이터가
"생성형 응대자 화법 0건 · Track C 턴 시작어 반복 0건 · DPO ending_mismatch 초과 0건"임을 검증한다.

v1.5.5 탐지기 정의 (v1.5.4 baseline 68건/43그룹의 same-family):
  ASK_INTENT 그룹(의도가 확인·요청·부탁·항의 등)의 생성형 레코드 중, 화자가 응대자·조언자·제3자
  안내자로 뒤집힌 것만 잡는다.
    R1 제3자 안내(referral): 고객센터·가게·병원·총무팀·담당자·안내문 등에 "물어보라/전화하라/문의하라"
    R2 청자 상태 귀속(listener state): 속상하시겠·변색됐다니·겹친다니·길을 잃으셨구나 등
    R3 응대자 자칭·서비스 답변(service answer): 저희 가게는·제 차에·가능하대요·모셔다 드릴까요·결제일로부터
    R4 조언 화법(advice): 해 보세요·해 보렴·보렴·보게·물어보게·받아라 (제3자 안내 없는 단순 명령형 제외)
  제외(오탐, 근거를 문서화):
    - 화자가 상대(기관·단체·동료)에게 직접 하는 도발적 명령형(확인해라·환불해라·교환해라·전화해 봐라·
      해 주거라·주게·말해라 등)은 화자 페르소나(blunt/king/boss)의 직접 요구이지 응대자 화법이 아니다.
    - 호격 '여보게'의 부분 일치('보게'), '나도 보게 보내 줘' 같은 연결어미, 청자에게 묻는 질문형
      ('가능해요?', '돼요?')은 응대자 화법이 아니다.

  python3 scripts/audit_v1_5_7.py
  python3 scripts/audit_v1_5_7.py --json eval/audit_v1_5_7_summary.json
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
# 1) 생성형 응대자 화법 탐지기 (v1.5.5 same-family 정제형)
# ---------------------------------------------------------------------------
ASK_INTENT = re.compile(
    r"(?:확인하기|묻기|요청하기|부탁하기|질문하기|문의하기|요청$|부탁$|확인$|질문$|문의$|간청|애원|"
    r"조르기|여쭤보기|여쭙기|물어보기|알아보기|변경 요청하기|예약 가능 여부|가능 여부)"
)
# R1 제3자 안내(referral)
_TP = (
    r"(?:고객센터|카드사|가게|병원|접수처|데스크|총무팀|IT팀|지원팀|관리실|담당자|직원|기사님|미용실|"
    r"세탁소|영화관|택배사|플랫폼|항공사|도서관|카페|센터|사장님|팀장님?|원장님|관장님|동료|이웃|사람들|"
    r"친구|엄마|아빠|선생님)"
)
_VERB = r"(?:물어보|문의|전화|연락|말해|말씀|신고|접수|요청|따져|알아보|부탁|찾아보)"
R1_REFERRAL = re.compile(
    _TP + r"(?:에게|께|에|한테)(?:는|도|은)?\s*" + _VERB
    + r"|" + _TP + r"(?:에게|께|에|한테)(?:는|도|은)?\s*(?:좀\s*)?(?:보|확인|얘기|이야기)(?:세요|렴|게|시오|시죠|시유|이소)"
)
R1_NOTICE = re.compile(
    r"(?:안내문|안내판|공지|매뉴얼)[^!?]{0,30}(?:확인|보|읽어)(?:세요|렴|게|시오|봐라|보라)|"
    r"(?:안내문|안내판|공지|앱|매뉴얼)\s*(?:을|를)?\s*(?:한번\s*)?(?:확인해|보세요|보렴|보게|읽어)"
)
# R2 청자 상태 귀속(listener state)
#   "~다니"는 감탄 의문("~다니요?")·"~다니 말이 됩니까?"처럼 화자 본인 항의면 제외한다.
R2_LISTENER_STATE = re.compile(
    r"(?:속상하시겠|속상하겠|힘드시겠|힘들겠|놀랐겠|안타깝소|안됐구먼|부담스럽겠|다급하구먼|다급하구나|"
    r"답답하시겠|아쉽겠|고생하셨|수고하셨|길을 잃으셨|잃으셨구나|잃어버리셨|"
    r"(?:변색|끊겼|겹친|망가졌|분실)다니(?!요| 말이)|잘못 오셨|싶으시구나|찾으시구나|원하시구나|"
    r"기다리고 있구나|그렇게 말하시니|그렇다니)"
)
# R3 응대자 자칭·서비스 답변(service answer)
R3_SERVICE = re.compile(
    r"(?:저희 (?:가게|매장|회사|집|차)|제 (?:가게|차)에|가능하대요|가능하다던데요|된대요|한대요|"
    r"접수 중이래요|안내가 시작|모셔다 드릴|태워 드릴|불러 달라고|정지해 줄 거|깎아 주실 거|"
    r"인기라더군요|인기라던데요|결제일로부터|영업합니다|판매합니다|예약받습니다|대여해 드립니다|"
    r"확인할 수 있어요|확인 가능해요|확인하실 수 있어요)"
)
# R4 조언 화법(advice) — 화자가 청자에게 '너는 ~해 봐'라고 조언하는 말투.
#   '확인해 보이소/보시유/보세요'(직접 부탁), '한번 물어보게'(직접 요청)는 화자가 상대에게 하는 요구라 제외한다.
R4_ADVICE = re.compile(
    r"(?:해 보세요|해 보렴|해 보게|해 보시죠|찾아보렴|받아라|"
    r"(?<![가-힣])보렴|(?<![가-힣])보시오)"
)
# 오탐 제외: 화자가 상대에게 직접 하는 명령형(확인해라/환불해라/주거라/봐라 등)은 별도 패턴을 두지 않는다.


_ASK_BACK_RE = re.compile(r"\s*(?:하면\s*(?:되|돼|될)|해도\s*(?:되|돼)|해야\s*(?:하|되)|하면\s*좋|해\s*주실|해\s*줄|해\s*줘)")


def responder_role_evidence(text: str) -> str | None:
    """생성형 레코드 text에서 응대자·조언자 화법 증거를 찾는다(없으면 None)."""
    if not isinstance(text, str) or not text:
        return None
    # R1 제3자 안내: '총무팀에 문의하면 되나요?'처럼 청자에게 되묻는 형태는 화자 질문이므로 제외
    for m in R1_REFERRAL.finditer(text):
        if _ASK_BACK_RE.match(text[m.end(): m.end() + 10]):
            continue
        return "referral"
    if R1_NOTICE.search(text):
        return "notice"
    for m in R2_LISTENER_STATE.finditer(text):
        # 화자 본인 주어(내가/제가/나는/저는)가 바로 앞에 있으면 청자 귀속이 아니다
        if re.search(r"(?:내가|제가|나는|저는|내|제)\s*$", text[max(0, m.start() - 6): m.start()]):
            continue
        return "listener_state"
    if R3_SERVICE.search(text):
        return "service_answer"
    if R4_ADVICE.search(text):
        return "advice"
    return None


def scan_responder_role_generative(records: list[dict[str, Any]], include_items: bool = True) -> dict[str, Any]:
    """의도가 '확인·요청·부탁·항의'인데 화자가 응대자·조언자 화법으로 말한 생성형 레코드."""
    by_group: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
    for rec in records:
        if rec.get("record_type") == "generative":
            by_group[rec.get("situation", "")].append(rec)
    flagged: list[dict[str, Any]] = []
    for sit, rows in by_group.items():
        intents = {r.get("intent", "") for r in rows}
        if not any(ASK_INTENT.search(i or "") for i in intents):
            continue
        for r in rows:
            ev = responder_role_evidence(r.get("text") or "")
            if ev:
                flagged.append(
                    {"id": r.get("id"), "situation": sit, "intent": r.get("intent"),
                     "style": r.get("style"), "evidence": ev, "text": r.get("text")}
                )
    out: dict[str, Any] = {
        "count": len(flagged),
        "groups": len({f["situation"] for f in flagged}),
    }
    if include_items:
        out["items"] = flagged
    return out


def scan_generative_statement_answers(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """보조 스캔: ASK_INTENT 그룹인데 콜백 응답(에코 질문 '…요?' + 단정 답변) 형식인 레코드."""
    by_group: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
    for rec in records:
        if rec.get("record_type") == "generative":
            by_group[rec.get("situation", "")].append(rec)
    hits: list[dict[str, Any]] = []
    for sit, rows in by_group.items():
        if not any(ASK_INTENT.search(r.get("intent", "") or "") for r in rows):
            continue
        for r in rows:
            t = r.get("text") or ""
            if re.search(r"\?[^.?!]{0,12}(?:가능해요|이에요|예요)[.!]?$", t) or re.search(r"(?:이요|요)\?\s*.*(?:이에요|예요|세요|대요)", t):
                if not t.rstrip().endswith("?"):
                    hits.append({"id": r.get("id"), "situation": sit, "text": t})
    return hits


# ---------------------------------------------------------------------------
# 2) Track C 멀티턴 일관성 (호칭/존댓말 혼재 · 인접 중복 · 응대 방향 · 턴 시작어 반복)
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
    opener_repeat = []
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
        # v1.5.5: 한 대화 안에서 같은 턴 시작 어절이 3회 이상 반복
        firsts = [t.get("text", "").split()[0] for t in turns if t.get("text", "").split()]
        for word, n in collections.Counter(firsts).items():
            if n >= 3:
                opener_repeat.append({"id": conv.get("id"), "opener": word, "count": n})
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
        "repeated_turn_opener_3plus": opener_repeat,
    }


# ---------------------------------------------------------------------------
# 3) Track F 거친 입력 방어 품질 점검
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
# 4) avoid_examples 0.9+ 유사 / DPO rejected 지표 · hard-negative 품질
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
    first_chars = collections.Counter(a[:1] for a in items)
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
        "first_char_top5": first_chars.most_common(5),
        "first_char_top1_share": round(first_chars.most_common(1)[0][1] / max(1, len(items)), 4),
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


def scan_dpo_sheet_quality(pairs: list[dict[str, Any]], sheets_by_id: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """v1.5.5: 시트 위반 hard-negative의 길이 초과·위반 미검출을 유형별로 집계."""
    import export_dpo as _DPO  # noqa: E402

    out: dict[str, Any] = {}
    for rtype in ("wrong_addressing", "taboo_word", "modern_slang", "ending_mismatch"):
        xs = [p for p in pairs if p.get("rejection_type") == rtype]
        over = chosen_over = not_detected = 0
        for p in xs:
            sheet = sheets_by_id.get(p.get("sheet_id"))
            if not sheet:
                continue
            mx = sheet.get("max_sentence_chars") or 0
            if len((p.get("rejected") or "").strip()) > mx:
                over += 1
            if len((p.get("chosen") or "").strip()) > mx:
                chosen_over += 1
            if not _DPO._matches_violation(rtype, _SL.analyze_text(sheet, p.get("rejected") or "")):
                not_detected += 1
        out[rtype] = {"count": len(xs), "rejected_over_max": over, "chosen_over_max": chosen_over,
                      "violation_not_detected": not_detected}
    return out



# ---------------------------------------------------------------------------
# 5) v1.5.6: 직업 페르소나 템플릿 누수 스캐너 (상황과 무관한 승차 유도·영업 멘트)
# ---------------------------------------------------------------------------
_RIDE_TEMPLATE = re.compile(r"(?:모셔다|모셔)\s*(?:다\s*)?드리|(?:태워|태워다)\s*(?:드리|드릴)|목적지\s*말씀|목적지(?:가|까지)?\s*어디|어디로\s*가시죠")
_RIDE_CONTEXT = re.compile(r"택시|승차|승객|운전|목적지|데려다|태워|차로|차를|기사|정류장|공항|막차|운행")
_SHOP_SALES = re.compile(r"많이 사 가|싱싱한 거|사러 오셨|장 보러 오셨|골라 보세요|덤으로 드릴|많이 사 가세요")
_SHOP_CONTEXT = re.compile(r"시장|가게|손님|장 보|흥정|값|채소|과일|생선|반찬|정육|옷가게|상인|매장|단골|쇼핑|점원")
_CLERK_SERVICE = re.compile(r"주문하시겠어요|계산 도와드릴|영수증 드릴|봉투 필요|포인트 적립해 드릴|매장에 재고|포장해 드릴|담아 드릴게요")


def _rec_text(rec: dict[str, Any]) -> str:
    if isinstance(rec.get("text"), str):
        return rec["text"]
    return ""


def job_template_evidence(rec: dict[str, Any]) -> str | None:
    """직업 페르소나 템플릿이 상황과 무관하게 새어 나간 레코드인지 판정한다."""
    style = rec.get("style")
    text = _rec_text(rec)
    if not text:
        return None
    sit = str(rec.get("situation") or "")
    if style == "taxi_driver" and _RIDE_TEMPLATE.search(text):
        if not _RIDE_CONTEXT.search(sit):
            return "taxi_ride_template"
    if style == "market_merchant" and _SHOP_SALES.search(text):
        if not (_SHOP_CONTEXT.search(sit) or re.search(r"시장|가게|과일|채소|생선|반찬", text)):
            return "market_sales_template"
    if style == "parttime_clerk" and _CLERK_SERVICE.search(text):
        if not (_SHOP_CONTEXT.search(sit) or re.search(r"매장|결제|편의점|카페|직원|알바", text)):
            return "clerk_service_template"
    return None


def scan_job_template_leaks(records: list[dict[str, Any]]) -> dict[str, Any]:
    """v1.5.6: 직업 페르소나 템플릿 누수 전수 스캔 (리라이트·생성형 text 대상)."""
    hits: list[dict[str, Any]] = []
    for rec in records:
        ev = job_template_evidence(rec)
        if ev:
            hits.append({"id": rec.get("id"), "style": rec.get("style"), "evidence": ev,
                         "situation": rec.get("situation"), "text": _rec_text(rec)})
    by_style: dict[str, int] = collections.Counter(h["style"] for h in hits)
    return {"count": len(hits), "by_style": dict(by_style), "items": hits}


# ---------------------------------------------------------------------------
# 6) v1.5.7: taboo_word 의미군 호환 슬롯 감사 (호환 치환 · 문맥 fallback · 2차 비명사 0 · 구 종결 0)
# ---------------------------------------------------------------------------
_LEGACY_FIXED_ENDINGS = ("그렇게 하오.", "그렇게 하거라.")


def scan_taboo_slot_quality(pairs: list[dict[str, Any]], sheets_by_id: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """v1.5.7: taboo_word hard-negative를 호환 슬롯 치환 · 과인 대명사 · 문맥 fallback으로 분류하고
    비호환 슬롯 치환(의미군 충돌)·비명사 치환·구 고정 종결 잔존을 0으로 확인한다."""
    import export_dpo as _DPO  # noqa: E402

    out: dict[str, Any] = {
        "count": 0,
        "compatible_slot_substitution": 0,
        "incompatible_slot_substitution": 0,
        "gwoin_pronoun": 0,
        "context_fallback": 0,
        "legacy_fixed_ending": 0,
        "slot_classes": {},
        "incompatible_examples": [],
    }
    for p in pairs:
        if p.get("rejection_type") != "taboo_word":
            continue
        out["count"] += 1
        ch, rej = str(p.get("chosen", "")), str(p.get("rejected", ""))
        if rej.rstrip().endswith(_LEGACY_FIXED_ENDINGS):
            out["legacy_fixed_ending"] += 1
        c, r = ch.split(), rej.split()
        if len(c) == len(r):
            diff = [(a, b) for a, b in zip(c, r) if a != b]
            if len(diff) == 1:
                a, b = diff[0]
                if "과인" in b:
                    out["gwoin_pronoun"] += 1
                    continue
                noun, _particle, _tail = _DPO._split_particle(a)
                matched_word = ""
                for w in _DPO._TABOO_SEMANTIC_GROUP:
                    if w in b:
                        matched_word = w
                        break
                cls = _DPO._SLOT_LEXICON.get(noun)
                score = _DPO._slot_compat_score(matched_word, noun) if matched_word else 0
                if score > 0:
                    out["compatible_slot_substitution"] += 1
                    out["slot_classes"][cls] = out["slot_classes"].get(cls, 0) + 1
                else:
                    out["incompatible_slot_substitution"] += 1
                    if len(out["incompatible_examples"]) < 10:
                        out["incompatible_examples"].append({"sheet_id": p.get("sheet_id"), "rejected": rej[:120]})
                continue
        out["context_fallback"] += 1
    return out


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
    resp = scan_responder_role_generative(records, include_items=False)
    summary: dict[str, Any] = {
        "version": "v1.5.7",
        "records": len(records),
        "generative_responder_role": resp,
        "job_template_leaks": scan_job_template_leaks(records),
        "track_c": scan_track_c(records),
        "track_f": scan_track_f(records, sheets),
        "avoid": scan_avoid_similarity(records),
        "dpo": scan_dpo_metrics(dpo_path),
    }
    if dpo_path.exists():
        _pairs = [json.loads(line) for line in dpo_path.read_text(encoding="utf-8").splitlines() if line.strip()]
        summary["taboo_slot_quality"] = scan_taboo_slot_quality(_pairs, sheets)
    if dpo_path.exists():
        pairs = [json.loads(line) for line in dpo_path.read_text(encoding="utf-8").splitlines() if line.strip()]
        summary["dpo_sheet_quality"] = scan_dpo_sheet_quality(pairs, sheets)
    return summary


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="ko-maltu-db v1.5.7 Cycle 6 전수 감사 스캐너")
    ap.add_argument("--data-dir", type=Path, default=DATA_DIR)
    ap.add_argument("--dpo", type=Path, default=DIST_DIR / "dpo_train_balanced.jsonl")
    ap.add_argument("--json", type=Path, default=None)
    args = ap.parse_args(argv)
    summary = build_summary(args.data_dir, args.dpo)
    text = json.dumps(summary, ensure_ascii=False, indent=1)
    if args.json:
        args.json.write_text(text + "\n", encoding="utf-8")
        print(f"wrote {args.json}")
    q = summary.get("dpo_sheet_quality", {})
    print(
        f"records={summary['records']} job_template_leaks={summary['job_template_leaks']['count']} "
        f"generative_responder_role={summary['generative_responder_role']['count']} "
        f"(groups={summary['generative_responder_role']['groups']}) "
        f"trackC(adjacent_dup={len(summary['track_c']['adjacent_near_duplicate'])}, "
        f"polite_mix={len(summary['track_c']['politeness_mix_style_shift_false'])}, "
        f"speaker_err={len(summary['track_c']['speaker_sequence_errors'])}, "
        f"cust_reply={len(summary['track_c']['customer_turn_responder_phrase'])}, "
        f"opener3+={len(summary['track_c']['repeated_turn_opener_3plus'])}) "
        f"trackF(style_bad={len(summary['track_f']['style_mismatch'])}, "
        f"meta_leak={len(summary['track_f']['out_of_world_ai_meta_leak'])}, "
        f"sheet_bad={len(summary['track_f']['sheet_rule_violation'])}) "
        f"avoid(0.9+={summary['avoid']['pairs_ge_threshold']}, uniq={summary['avoid']['avoid_unique']}/20,476, "
        f"top1={summary['avoid']['first_word_top1_share']}) "
        f"dpo(pairs={summary['dpo'].get('pairs')}, top1w={summary['dpo'].get('first_word_top1_share')}, "
        f"top1c={summary['dpo'].get('first_char_top1_share')}, em_over={q.get('ending_mismatch', {}).get('rejected_over_max')}) "
        f"taboo_slot(compat={summary.get('taboo_slot_quality', {}).get('compatible_slot_substitution')}, "
        f"incompat={summary.get('taboo_slot_quality', {}).get('incompatible_slot_substitution')}, "
        f"fallback={summary.get('taboo_slot_quality', {}).get('context_fallback')}, "
        f"legacy={summary.get('taboo_slot_quality', {}).get('legacy_fixed_ending')})"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
