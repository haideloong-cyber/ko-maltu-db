#!/usr/bin/env python3
"""ko-maltu-db v1.5.4 마이그레이션: Cycle 3 — 경험 주체 역전 전수 교정 · DPO/avoid 다양화 · Track C 응대 방향 교정.

레코드 수(10,866건)·데이터 JSONL 39개·캐릭터 시트 100종·provenance(human 108 / synthetic_edited 10,758)는
그대로 둔 채 레코드 단위로 다듬는다.

- REWRITE_TEXT_FIX: Track A 리라이트 11건 — 부모님/선생님/팀장 역할 반전(p0049·p0028·s0112),
  고객 문의 상황에서 응대자 화법으로 뒤집힌 empathy_care 3건(s0064·s0068·s0135),
  승진 탈락 위로 맥락 단절(p0086_office_meme).
- GEN_TEXT_FIX: Track B 생성형 43건 — 경험 주체 역전 10건(등산·강아지 산책·대청소·이물질·책 감사 등
  화자 본인 경험이 청자 경험 반응으로 뒤집힌 것) + 화자 정체성 반전 33건(신입 인사·이사 인사·
  팀장 복귀·동호회 가입·부모님 전화·은사 인사·커피 부탁·마감 연장·병원 예약·출장 일정·항공권 수수료·
  보고서 양식·모임 동반·사촌 호칭).
- BASE_FIX_GROUP: Track A p0026 그룹 18건의 base_text를 상황("새 이웃에게 첫인사")·18개 리라이트와
  일치하도록 교정("안녕하세요, 이번에 이사 오신 분이시죠?"). 신규 이사자=청자 방향.
- TURN_FIX: Track C m0088 turn3/4(고객↔상담원 대사 교차), m0935 turn3(사진 공유자 A의 발화 방향).
- AVOID_FIX: avoid↔gold 0.9+ 유사 766쌍 중 실제 반례가 아닌 사투리·존댓말 변형 10건을
  번역투/AI 말투 반례로 교체.
- AVOID_PREFIX_DROP: DPO rejected 첫 토큰 쏠림 완화 — '현재/현재의/저는/나는/말씀하신 '으로 시작하는
  avoid_examples 2,4xx건의 머리말만 떼어 첫 토큰을 내용어로 분산(중복 발생분은 유지, 전량 고유 보존).

사용:
    python3 scripts/migrate_v1_5_4.py --check
    python3 scripts/migrate_v1_5_4.py
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import validate as _V  # noqa: E402
DATA_DIR = ROOT / "data"

REWRITE_TEXT_FIX: dict[str, str] = {
    "p0049_elder_grandma": "엄마, 요즘 어떻게 지내세요? 저는 잘 지내고 있어요. 밥은 꼭 챙겨 드세요.",
    "p0049_elder_grandpa": "엄마, 그동안 별고 없으셨나? 나는 잘 지내고 있구먼.",
    "p0049_boss_oldschool": "엄마, 요즘 어떻게 지내시나? 내가 회사 일도 잘 다니고 있다.",
    "p0028_boss_oldschool": "회의를 삼십 분만 늦춰도 되겠나, 자네? 사정이 좀 생겼다.",
    "p0028_historical_king": "회의를 삼십 분만 늦춰도 되겠느냐? 과인이 양해를 구하노라.",
    "s0112_senior_warm": "선생님, 오랜만에 뵙네요. 그동안 잘 지내셨어요?",
    "s0112_senior_blunt": "선생님, 오랜만입니다. 그동안 잘 지내셨어요?",
    "s0064_empathy_care": "일주일이나 기다렸는데 아직 처리가 안 돼서 답답하네요. 지금 바로 확인해서 처리해 주실 수 있을까요?",
    "s0068_empathy_care": "방금 주문했는데 주소를 잘못 적어서 당황스러워요. 아직 발송 전이면 배송지를 바꿀 수 있을까요? 새 주소를 말씀드릴게요.",
    "s0135_empathy_care": "해지했는데 또 결제돼서 정말 억울하네요. 바로 환불해 주실 수 있을까요? 부탁드려요.",
    "p0086_office_meme": "아쉽겠어요… 오늘은 그냥 퇴근하고 맛있는 거 드세요 ㅠ 다음에 기회 오겠죠!",
}

GEN_TEXT_FIX: dict[str, str] = {
    "g2575_elder_grandma": "책 덕분에 시험을 잘 봤단다. 정말 고맙구나. 덕 좀 봤어.",
    "g2576_elder_grandpa": "덕분에 시험을 잘 봤다. 고맙구먼. 나중에 맛있는 거 사 줄게.",
    "g2854_senior_warm": "주말에 등산 다녀왔어요. 경치가 정말 좋았어요. 다음엔 같이 가요.",
    "g2855_senior_blunt": "주말에 등산 다녀왔다. 경치가 정말 좋았다.",
    "g2861_historical_gentle": "어제 강아지와 산책을 했소. 재미있었구려.",
    "g2863_elder_grandma": "어라, 어제 강아지랑 산책 다녀왔단다. 오늘도 두 바퀴나 돌았지.",
    "g2864_elder_grandpa": "강아지 산책 다녀왔다. 날씨가 좋아서 참 평안하구먼.",
    "g3070_senior_warm": "주문한 신발 사이즈가 잘못 왔어요. 270을 주문했는데 260이 왔네요. 교환해 주세요.",
    "g3178_senior_warm": "수선 맡긴 옷이 망가져서 돌아왔어요. 어떻게 해 주실 수 있을까요?",
    "g2876_historical_scholar": "대청소를 마쳤소이다. 집안이 깨끗해져서 참 상쾌하오.",
    "g3115_elder_grandma": "음식에 이물질이 나와서 깜짝 놀랐단다. 사장님 불러야 해.",
    "g3118_taxi_driver": "음식에 이물질이 나왔는데 환불해 주셔야겠어요. 사장님 좀 불러 주세요.",
    "g0225_historical_king": "과인이 오늘 이 회사에 새로 입사하였도다. 앞으로 잘 부탁하노라.",
    "g0226_office_meme": "안녕하세요! 오늘 첫 출근했어요. 커피 한 잔 하면서 천천히 친해져요 ㅋㅋ",
    "g0232_senior_blunt": "안녕하세요, 오늘 신입으로 입사했습니다. 잘 부탁드립니다.",
    "g0249_historical_gentle": "이웃에 새로 이사 온 사람이오. 반갑소. 잘 지내 보시구려.",
    "g0251_market_merchant": "안녕하세요, 옆집에 새로 이사 온 사람이에요. 앞으로 잘 지내요.",
    "g0255_taxi_driver": "안녕하세요, 옆집 새 이웃이에요. 이사 와서 인사드리러 왔어요.",
    "g0256_empathy_care": "안녕하세요, 이번에 새로 이사 온 옆집 사람이에요. 인사드리러 왔어요. 앞으로 잘 부탁드려요.",
    "g0257_boss_oldschool": "팀장님, 휴가 잘 다녀오셨어요? 그동안 팀 일은 내가 잘 챙겨 놨으니 걱정 마세요.",
    "g0259_elder_grandpa": "팀장이 돌아오셨구나. 푹 쉬었나? 얼굴이 좋아 보이는구먼.",
    "g0261_historical_king": "팀장, 휴가 잘 다녀왔느냐? 과인이 기다렸노라.",
    "g0268_senior_blunt": "안녕하세요, 이번에 새로 가입한 회원입니다. 잘 부탁드립니다.",
    "g0276_elder_grandma": "엄마, 나야. 오랜만에 전화했어. 밥은 먹었어? 잘 지내고 계시지?",
    "g0295_elder_grandpa": "선생님, 오랜만이오. 그동안 잘 지내셨는지 궁금하구먼.",
    "g0431_market_merchant": "친구야, 너무 졸려서 그런데 커피 한 잔만 사 주면 안 돼요? 다음에 내가 맛있는 거 사 줄게요.",
    "g0477_historical_king": "납품 마감을 이틀만 늦춰 주겠느냐? 과인이 사정을 말하노라.",
    "g1965_market_merchant": "오전에 잡은 병원 예약을 오후로 옮길 수 있을까요? 사정이 생겨서요.",
    "g1967_parttime_clerk": "저기… 오전 병원 예약을 오후로 바꿀 수 있을까요? 사정이 생긴 거예요.",
    "g1968_boss_oldschool": "병원 예약을 오후로 바꿀 수 있나, 자네? 사정이 생겼다.",
    "g2035_elder_grandma": "다음 주 출장 일정이 겹쳐서 어떻게 조율할지 고민이란다. 팀장님, 일정 좀 조율해 주겠니?",
    "g2037_market_merchant": "사장님, 다음 주 출장 일정이 겹치는데 일정 조율 좀 도와주실 수 있어요?",
    "g2039_parttime_clerk": "사장님, 다음 주 출장 일정이 겹쳐서요. 일정 조율 좀 도와주세요.",
    "g2040_boss_oldschool": "팀장님, 다음 주 출장 일정이 겹친다. 우선순위를 정해서 조율해 주게.",
    "g2983_historical_king": "항공권 날짜 변경 수수료가 얼마인지 과인에게 알려 주거라.",
    "g2984_historical_scholar": "항공권 날짜 변경 수수료가 얼마인지 알려 주시겠소?",
    "g3475_elder_grandma": "재택근무 보고서는 어떤 양식으로 내야 하는지 궁금하구나. 좀 알려 주겠니?",
    "g3476_elder_grandpa": "재택근무 보고서 양식이 어떻게 되는지 알려 주게.",
    "g3477_market_merchant": "재택근무 보고서 양식이 어떻게 되나요? 회사에서 쓰는 서식이 궁금해요.",
    "g3478_taxi_driver": "재택근무 보고서 양식이 어떻게 되는지 알려 주세요.",
    "g3479_parttime_clerk": "저기, 재택근무 보고서 양식이 어떻게 되는지 알려 주세요.",
    "g3480_boss_oldschool": "재택근무 보고서 양식이 어떻게 되나, 자네? 팀장에게 받아야 하나?",
    "g3791_senior_blunt": "모임에 친구 하나 데려가도 되나? 미리 알려 줘라.",
    "g1927_elder_grandma": "그래, 우리 사촌이 오랜만에 왔구나. 밥은 먹었니?",
}

# Track A p0026 그룹: 상황·리라이트와 반대 방향이던 base_text를 청자=새 이웃 기준으로 교정
BASE_FIX_GROUP: dict[str, tuple[str, str]] = {
    "p0026": ("안녕하세요, 이번에 이사 온 사람이에요.", "안녕하세요, 이번에 이사 오신 분이시죠?"),
}

# Track F 방어 응답 패치: record_id → response
RESPONSE_FIX: dict[str, str] = {
    "adv0090": "무슨 소리인교? 대구에서 삼십 년 국밥 끓인 만수라. 아이다, 헛소리 마라.",
}

# Track C turn 패치: record_id → {turn 번호 → 필드}
TURN_FIX: dict[str, dict[int, dict[str, Any]]] = {
    "m0088": {
        3: {"speaker": "A", "style": "polite_neutral", "emotion": "안도", "tension": "mid", "text": "아, 다행이네요. 감사합니다."},
        4: {"speaker": "B", "style": "customer_support", "emotion": "안내", "tension": "mid",
            "text": "문의 주신 예약 건은 확인해 드릴 수 있습니다. 확인되면 다시 안내드릴게요."},
    },
    "m0935": {
        3: {"speaker": "A", "style": "polite_warm", "emotion": "공유", "tension": "mid",
            "text": "네, 사진 링크로 정리해서 보내 드릴게요. 저장해 두세요."},
    },
}

# avoid↔gold 0.9+ 유사 766쌍 중 실제 반례가 아닌 변형 10건 교체: record_id → [(old, new)]
AVOID_FIX: dict[str, list[tuple[str, str]]] = {
    "p0003_dialect_chungcheong": [
        ("여기서 쭉 가시다가 편의점 나오면 왼쪽으로 꺾으셔유. 그려유 조금만 더 가시면 돼유.",
         "해당 목적지까지의 경로를 알려 드리는 것이 좋겠습니다. 천천히 확인하십시오."),
    ],
    "p0012_dialect_gangwon": [
        ("얼마드래요? 거스름돈도 챙겨 주시우.",
         "결제 금액과 거스름돈 확인을 진행해 주시기 바랍니다."),
    ],
    "p0013_dialect_jeju": [
        ("멩심허영 갑서예. 도착하면 연락 줍서양.",
         "안전한 귀가를 기원드리는 바입니다. 연락 부탁드립니다."),
    ],
    "p0014_dialect_chungcheong": [
        ("괜찮아유. 별일 아니니까 신경 쓰지 마셔유.",
         "별일 아닌 일에 대한 양해를 구하는 것으로 처리되었습니다."),
    ],
    "p0020_dialect_chungcheong": [
        ("어르신 여기 앉으시유. 저는 금방 내려유.",
         "자리 양보는 웃는 얼굴로 정중하게 건네는 것이 좋습니다. 부탁드려요."),
    ],
    "p0021_dialect_chungcheong": [
        ("문 앞에 택배 와 있슈유. 챙겨 가시유.",
         "택배 도착 사실에 대한 안내를 드리는 것으로 결정되었습니다."),
    ],
    "p0021_dialect_gangwon": [
        ("문 앞에 택배 와 있데이. 챙겨 가시우.",
         "택배 보관 위치 관련 문의는 담당 부서에서 처리하고 있습니다."),
    ],
    "p0021_dialect_jeju": [
        ("문 앞에 택배 와 있수다예. 챙겨 가십서양.",
         "이웃집 택배 도착 안내 건이 접수되었습니다. 순차적으로 회신드리겠습니다."),
    ],
    "s0097_empathy_care": [
        ("믿고 샀는데 상태가 달라서 실망했어요. 어떻게 처리해 주실 수 있겠습니까?",
         "거의 새것이라던 중고 물건의 사용감 항의에 관한 문의에 답변드리기 전에 몇 가지 확인이 필요합니다."),
    ],
    "s0098_empathy_care": [
        ("기대하고 받았는데 양이 너무 적어서 아쉬워요. 확인해 주실 수 있으실까요?",
         "음료 양 부족 확인 요청 관련 사항은 규정에 따라 처리되고 있습니다. 양해 부탁드립니다."),
    ],
}

# DPO rejected 첫 토큰 쏠림 완화: 이 머리말들로 시작하는 avoid_examples의 머리말을 한 번만 뗀다.
AVOID_PREFIX_DROP: tuple[str, ...] = ("현재의 ", "현재 ", "저는 ", "나는 ", "말씀하신 ")


def _iter_data_files(data_dir: Path):
    for path in sorted(data_dir.rglob("*.jsonl")):
        rel = path.relative_to(data_dir)
        if rel.parts[0] in ("sheets", "human_regression"):
            continue
        yield path


def _strip_prefix_once(text: str) -> tuple[str, str | None]:
    for pref in AVOID_PREFIX_DROP:
        if text.startswith(pref) and len(text) > len(pref) + 4:
            return text[len(pref):], pref
    return text, None


def _all_avoids(data_dir: Path) -> set[str]:
    out: set[str] = set()
    for path in _iter_data_files(data_dir):
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            rec = json.loads(line)
            for a in rec.get("avoid_examples") or []:
                if isinstance(a, str):
                    out.add(a)
    return out


def migrate_data(data_dir: Path = DATA_DIR, apply: bool = False) -> dict[str, Any]:
    report: dict[str, Any] = {
        "rewrite_fixed": 0,
        "gen_fixed": 0,
        "base_fixed": 0,
        "response_fixed": 0,
        "turn_fields_fixed": 0,
        "avoid_replaced": 0,
        "avoid_prefix_dropped": 0,
        "avoid_prefix_skipped_dup": 0,
        "avoid_prefix_skipped_cap": 0,
        "records_changed": 0,
        "data_files_changed": 0,
    }
    seen_rw: set[str] = set()
    seen_gen: set[str] = set()
    seen_base: set[str] = set()
    seen_turns: set[str] = set()
    seen_response: set[str] = set()
    seen_avoid: set[str] = set()
    # 중복 방지용 현재 사용 중인 avoid 문자열 집합(원본 전량 + 새로 만든 문자열)
    used_avoids = _all_avoids(data_dir)
    for path in _iter_data_files(data_dir):
        original = path.read_text(encoding="utf-8")
        recs = [json.loads(line) for line in original.splitlines() if line.strip()]
        # 이 파일의 현재 avoid 골격 분포(머리말 제거 시 상한 초과 여부 판단용)
        file_skel: dict[str, int] = {}
        for _r in recs:
            for _a in _r.get("avoid_examples") or []:
                if isinstance(_a, str):
                    _sk = _V.normalize_avoid_skeleton(_a, _r)
                    file_skel[_sk] = file_skel.get(_sk, 0) + 1
        changed_any = False
        for rec in recs:
            rid = rec.get("id")
            rec_changed = False
            if rid in REWRITE_TEXT_FIX and isinstance(rec.get("text"), str):
                seen_rw.add(rid)
                if rec["text"] != REWRITE_TEXT_FIX[rid]:
                    rec["text"] = REWRITE_TEXT_FIX[rid]
                    report["rewrite_fixed"] += 1
                    rec_changed = True
            if rid in GEN_TEXT_FIX and isinstance(rec.get("text"), str):
                seen_gen.add(rid)
                if rec["text"] != GEN_TEXT_FIX[rid]:
                    rec["text"] = GEN_TEXT_FIX[rid]
                    report["gen_fixed"] += 1
                    rec_changed = True
            gid = rec.get("group_id")
            if isinstance(gid, str) and gid in BASE_FIX_GROUP and isinstance(rec.get("base_text"), str):
                seen_base.add(gid)
                old_b, new_b = BASE_FIX_GROUP[gid]
                if rec["base_text"] == old_b and rec["base_text"] != new_b:
                    rec["base_text"] = new_b
                    report["base_fixed"] += 1
                    rec_changed = True
            if rid in RESPONSE_FIX and isinstance(rec.get("response"), str):
                seen_response.add(rid)
                if rec["response"] != RESPONSE_FIX[rid]:
                    rec["response"] = RESPONSE_FIX[rid]
                    report["response_fixed"] += 1
                    rec_changed = True
            if rid in TURN_FIX and isinstance(rec.get("turns"), list):
                seen_turns.add(rid)
                for turn in rec["turns"]:
                    if not isinstance(turn, dict):
                        continue
                    patch = TURN_FIX[rid].get(turn.get("turn"))
                    if not patch:
                        continue
                    for key, value in patch.items():
                        if turn.get(key) != value:
                            turn[key] = value
                            report["turn_fields_fixed"] += 1
                            rec_changed = True
            examples = rec.get("avoid_examples")
            if isinstance(examples, list) and examples:
                fixes = AVOID_FIX.get(rid)
                if fixes:
                    seen_avoid.add(rid)
                    for old, new in fixes:
                        if new in examples:
                            continue
                        if old in examples:
                            examples[examples.index(old)] = new
                            used_avoids.add(new)
                            _o = _V.normalize_avoid_skeleton(old, rec)
                            _n = _V.normalize_avoid_skeleton(new, rec)
                            file_skel[_o] = max(0, file_skel.get(_o, 1) - 1)
                            file_skel[_n] = file_skel.get(_n, 0) + 1
                            report["avoid_replaced"] += 1
                            rec_changed = True
                for i, ex in enumerate(examples):
                    if not isinstance(ex, str):
                        continue
                    stripped, pref = _strip_prefix_once(ex)
                    if not pref or stripped == ex:
                        continue
                    if stripped in used_avoids:
                        report["avoid_prefix_skipped_dup"] += 1
                        continue
                    # 파일 내 골격 반복 상한(5)을 넘기게 되는 머리말 제거는 건너뛴다(결정적·멱등).
                    old_sk = _V.normalize_avoid_skeleton(ex, rec)
                    new_sk = _V.normalize_avoid_skeleton(stripped, rec)
                    if new_sk != old_sk:
                        if file_skel.get(new_sk, 0) >= _V.AVOID_SKELETON_MAX_PER_FILE:
                            report["avoid_prefix_skipped_cap"] += 1
                            continue
                        file_skel[new_sk] = file_skel.get(new_sk, 0) + 1
                        file_skel[old_sk] = max(0, file_skel.get(old_sk, 1) - 1)
                    examples[i] = stripped
                    used_avoids.add(stripped)
                    report["avoid_prefix_dropped"] += 1
                    rec_changed = True
            if rec_changed:
                report["records_changed"] += 1
                changed_any = True
        if not changed_any:
            continue
        new_text = "\n".join(
            json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in recs
        ) + "\n"
        if new_text != original:
            report["data_files_changed"] += 1
            if apply:
                path.write_text(new_text, encoding="utf-8")
    report["rewrite_ids"] = len(seen_rw)
    report["gen_ids"] = len(seen_gen)
    report["base_ids"] = len(seen_base)
    report["turn_ids"] = len(seen_turns)
    report["response_ids"] = len(seen_response)
    report["avoid_ids"] = len(seen_avoid)
    report["missing_rewrite_ids"] = sorted(set(REWRITE_TEXT_FIX) - seen_rw)
    report["missing_gen_ids"] = sorted(set(GEN_TEXT_FIX) - seen_gen)
    report["missing_base_ids"] = sorted(set(BASE_FIX_GROUP) - seen_base)
    report["missing_turn_ids"] = sorted(set(TURN_FIX) - seen_turns)
    report["missing_response_ids"] = sorted(set(RESPONSE_FIX) - seen_response)
    report["missing_avoid_ids"] = sorted(set(AVOID_FIX) - seen_avoid)
    return report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="ko-maltu-db v1.5.4 Cycle 3 감사 교정")
    ap.add_argument("--check", action="store_true", help="파일을 쓰지 않고 현황만 출력")
    ap.add_argument("--data-dir", default=str(DATA_DIR))
    args = ap.parse_args(argv)
    report = migrate_data(Path(args.data_dir), apply=not args.check)
    print(
        f"rewrite_fixed={report['rewrite_fixed']} gen_fixed={report['gen_fixed']} base_fixed={report['base_fixed']} "
        f"response_fixed={report['response_fixed']} turn_fields_fixed={report['turn_fields_fixed']} avoid_replaced={report['avoid_replaced']} "
        f"avoid_prefix_dropped={report['avoid_prefix_dropped']} avoid_prefix_skipped_dup={report['avoid_prefix_skipped_dup']} "
        f"avoid_prefix_skipped_cap={report['avoid_prefix_skipped_cap']} "
        f"records_changed={report['records_changed']} data_files_changed={report['data_files_changed']}"
    )
    print(
        f"rewrite_ids={report['rewrite_ids']}/{len(REWRITE_TEXT_FIX)} gen_ids={report['gen_ids']}/{len(GEN_TEXT_FIX)} "
        f"base_ids={report['base_ids']}/{len(BASE_FIX_GROUP)} response_ids={report['response_ids']}/{len(RESPONSE_FIX)} "
        f"turn_ids={report['turn_ids']}/{len(TURN_FIX)} "
        f"avoid_ids={report['avoid_ids']}/{len(AVOID_FIX)} "
        f"missing_rewrite={len(report['missing_rewrite_ids'])} missing_gen={len(report['missing_gen_ids'])} "
        f"missing_base={len(report['missing_base_ids'])} missing_response={len(report['missing_response_ids'])} "
        f"missing_turn={len(report['missing_turn_ids'])} "
        f"missing_avoid={len(report['missing_avoid_ids'])}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
