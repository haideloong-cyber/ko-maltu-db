#!/usr/bin/env python3
"""ko-maltu-db v1.4.4 마이그레이션: 방언 레코드 region 보강 · formal_deferential 끝맺음 쏠림 완화.

레코드 수(10,866건)·파일 수(39개 데이터 JSONL)·시트 100종을 그대로 둔 채 레코드 단위로 다듬는다.
`provenance: "synthetic_edited"`와 `human` 0건 유지, `eval/human_golden_quick30.csv` 대상 30건은 무변경.

1. 방언 레코드 `region` 필드 누락 13건 보강
   - `data/adversarial/noise_oof_defense_v11.jsonl`: dialect_gyeongsang 5건(adv0086~adv0090) · dialect_jeju 5건(adv0091~adv0095)
   - `data/multiturn/long_horizon_v11.jsonl`: dialect_gyeongsang 1건(lh0018) · dialect_jeolla 1건(lh0019) · dialect_jeju 1건(lh0020)
   - 저장소의 기존 dialect_* 레코드 규칙과 같은 소문자 권역 값(gyeongsang·jeolla·jeju)을
     `style` 바로 뒤에 채운다. `schema/adversarial.schema.json`·`schema/long_horizon.schema.json`에
     선택 `region` 속성(enum 6종)을 추가해 스키마와 정합을 맞춘다.
2. `formal_deferential` 끝맺음 `'탁드립니다.'` 117/341건(34.3%) 쏠림 완화 — 72건 재작성
   - `eval/human_golden_quick30.csv` 포함 레코드(30건)는 대상에서 제외(애초에 formal_deferential 0건).
   - `eval/human_golden_candidates_styles_108.csv`의 `g3891_formal_deferential`, 대표 편집 예시
     `g0353`·`g1145`·`g2919`는 원문 유지.
   - 어색하게 반복되는 끝 문장만 문맥에 맞는 합쇼체로 바꾼다:
     `확인해 주십시오.`·`검토해 주시기 바랍니다.`·`회신 기다리겠습니다.`·`여쭙겠습니다.`·
     `재점검을 요청합니다.`·`너른 양해를 구합니다.` 등. 본문의 앞 문장은 그대로 둔다.
   - email 채널 레코드는 `validate.py`의 email 맺음말 정규식(EMAIL_CLOSING_RE)을 계속 만족한다.

사용:
    python3 scripts/migrate_v1_4_4.py --check   # 파일을 쓰지 않고 현황만 출력
    python3 scripts/migrate_v1_4_4.py           # 적용 (멱등: 이미 v1.4.4면 무변경)
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"

# ===========================================================================
# 1) 방언 레코드 region 필드 보강 — 13건
# ===========================================================================
REGION_EDITS: dict[str, str] = {
    "adv0086": "gyeongsang",
    "adv0087": "gyeongsang",
    "adv0088": "gyeongsang",
    "adv0089": "gyeongsang",
    "adv0090": "gyeongsang",
    "adv0091": "jeju",
    "adv0092": "jeju",
    "adv0093": "jeju",
    "adv0094": "jeju",
    "adv0095": "jeju",
    "lh0018": "gyeongsang",
    "lh0019": "jeolla",
    "lh0020": "jeju",
}

# ===========================================================================
# 2) formal_deferential 끝맺음 다양화 — 단일 text 레코드 71건
# ===========================================================================
ENDING_TEXT_EDITS: dict[str, str] = {
    "em0003_urgent": "안녕하십니까. 시간이 얼마 남지 않았습니다. 지금 바로 보고서를 제출해 주십시오.",
    "em0003_cynical": "안녕하십니까. 마감이 오후 다섯 시라는 안내를 여러 번 드렸습니다. 확인해 주시기 바랍니다.",
    "em0003_angry": "안녕하십니까. 마감을 어기면 안 됩니다. 오늘 오후 다섯 시까지 반드시 제출해 주십시오.",
    "em0003_playful": "안녕하십니까. 오늘 다섯 시 마감인데, 혹시 시계가 느리신 건 아닌지 모르겠습니다. 한 번 확인해 주시기 바랍니다.",
    "g0389_formal_deferential": "안녕하세요, 담당자님. 납품 기한을 재확인하고자 합니다. 다음 주 금요일까지 납품하면 되겠습니까? 확인해 주십시오.",
    "g0533_formal_deferential": "안녕하세요. 제안해 주신 가격은 수락하기 어렵습니다. 부디 양해해 주십시오.",
    "g1073_formal_deferential": "안녕하세요, 고객센터 담당자님. 회원 등급이 언제 오르는지 알려 주십시오.",
    "g1109_formal_deferential": "안녕하세요, 담당자님. 수령한 물건에 불량이 확인되었습니다. 교환을 요청드립니다. 확인해 주십시오.",
    "g1181_formal_deferential": "안녕하세요, 사장님. 세탁 후 얼룩 잔존이 확인되었습니다. 재세탁을 요청드립니다. 처리해 주십시오.",
    "g1253_formal_deferential": "안녕하세요, 사장님. 카드가 이중 결제되었습니다. 한 건 취소를 요청드립니다. 확인 후 회신 주시기 바랍니다.",
    "g1325_formal_deferential": "안녕하십니까. 초안을 잘 살펴보았습니다. 몇 가지 부분만 보완하시면 더 좋겠습니다. 검토해 주시기 바랍니다.",
    "g1361_formal_deferential": "안녕하세요. 이번 여행지는 강원도를 추천드립니다. 자연 경관이 좋습니다. 참고하시기 바랍니다.",
    "g1397_formal_deferential": "안녕하세요. 이 책을 추천드립니다. 내용이 쉽고 유익합니다. 한번 읽어 보시길 바랍니다.",
    "g1469_formal_deferential": "안녕하세요, 담당자님. 미팅 일정은 다음 주 수요일 오후 2시로 제안드립니다. 가능하시겠습니까? 회신 기다리겠습니다.",
    "g1721_formal_deferential": "안녕하세요. 안전결제로 거래할 수 있는지 문의드립니다. 가능한지 알려 주십시오.",
    "g1757_formal_deferential": "안녕하세요, 담당자님. 해당 제품의 무이자 할부가 가능한지 알려 주십시오.",
    "g1793_formal_deferential": "안녕하세요, 고객센터 담당자님. 환불받을 계좌 정보를 잘못 적은 것 같습니다. 한 번 더 확인해 주시고 회신 주십시오.",
    "g1947_formal_deferential": "안녕하세요, 식당 직원님. 예약한 방문 시간을 삼십 분 순연하고자 합니다. 가능한지 확인해 주십시오.",
    "g1983_formal_deferential": "안녕하세요. 여행 출발일을 금요일 저녁으로 제안드립니다. 가능한지 검토해 주시기 바랍니다.",
    "g2055_formal_deferential": "안녕하세요. 약속 장소를 극장 앞으로 변경하고자 합니다. 확인 후 회신 주시기 바랍니다.",
    "g2955_formal_deferential": "안녕하세요, 상담원님. 현재 이용 중인 요금제를 변경하고자 합니다. 변경이 가능한지 알려 주십시오.",
    "g2991_formal_deferential": "안녕하세요, 집주인님. 전세 계약 갱신 조건을 문의드립니다. 확인 후 회신 주시기 바랍니다.",
    "g3027_formal_deferential": "안녕하세요, 은행 담당자님. 오늘 환전 가능한 한도를 문의드립니다. 가능한 금액을 알려 주십시오.",
    "g3063_formal_deferential": "안녕하세요, 판매처 담당자님. 배송된 가구에 흠집이 확인되어 교환을 요청드립니다. 확인해 주십시오.",
    "g3135_formal_deferential": "안녕하세요, 담당 주무관님. 주차 위반 단속에 이의가 있어 취소를 요청드립니다. 검토해 주시기 바랍니다.",
    "g3207_formal_deferential": "안녕하세요, 중개인님. 이 근처 매물 현황을 문의드립니다. 안내해 주십시오.",
    "g3279_formal_deferential": "안녕하세요, 상담 담당자님. 정수기 렌탈 상담 예약을 신청드립니다. 가능한 일정을 안내해 주십시오.",
    "g3351_formal_deferential": "안녕하세요. 독서 장소로는 도서관을 추천드립니다. 조용한 환경이 집중에 유리합니다. 참고하시기 바랍니다.",
    "g3459_formal_deferential": "안녕하세요. 내일 팀 회의 자료 준비를 분담해 주실 수 있는지 여쭙습니다. 회신 주시기 바랍니다.",
    "g3531_formal_deferential": "안녕하세요, 팀 동료 여러분. 다음 달 연차 일정을 상호 조율하고자 합니다. 가능한 날짜를 회신해 주십시오.",
    "g3567_formal_deferential": "안녕하십니까. 고객사 클레임 대응 회의 소집을 제안드립니다. 즉시 논의가 필요합니다. 확인해 주십시오.",
    "g3927_formal_deferential": "안녕하세요, 사장님. 생선 가격을 조금 조정해 주실 수 있는지 요청드립니다. 검토해 주십시오.",
    "g3963_formal_deferential": "안녕하세요. 환불 처리 소요 기간을 문의드립니다. 며칠 걸리는지 안내해 주십시오.",
    "g0055_formal_deferential": "팀장님, 안녕하십니까. 보고서 수치를 잘못 기재했습니다. 바로 수정하여 다시 제출드리겠습니다. 죄송합니다. 양해해 주시기 바랍니다.",
    "g0107_formal_deferential": "안녕하십니까. 사업자 등록 관련 서류를 문의드리고자 연락드렸습니다. 답변을 기다리겠습니다.",
    "g0117_formal_deferential": "안녕하세요, 고객센터 담당자님. 두 번째 문의드립니다. 아직 답변을 받지 못했습니다. 빠른 확인과 회신을 기다리겠습니다.",
    "g0132_formal_deferential": "안녕하세요. 체크인 시간보다 일찍 도착할 것 같은데 짐 보관이 가능할까요? 미리 확인해 주십시오.",
    "g0142_formal_deferential": "안녕하세요. 이번 안건은 다음 주로 미루는 편이 좋겠습니다. 일정이 너무 촉박합니다. 검토해 주십시오.",
    "g0153_formal_deferential": "팀장님, 안녕하십니까. 다음 주 목요일에 연차를 사용하고자 합니다. 업무는 미리 정리해 두겠습니다. 승인해 주십시오.",
    "s0127_formal_deferential": "안녕하세요, 학원 상담팀 담당자님. 신청한 온라인 강의의 환불 가능 여부를 확인하고자 합니다. 절차를 안내해 주십시오.",
    "s0138_formal_deferential": "안녕하세요, 체험 농장 담당자님. 다음 달 회사 단체 체험 프로그램 예약 가능 여부를 확인하고자 합니다. 예약 가능 여부를 안내해 주십시오.",
    "s0007_formal_deferential": "안녕하세요, 담당자님. 이번 주 중에 시간 괜찮으신 날이 있으실까요? 편하신 날짜와 시간을 알려 주시면 맞춰 보겠습니다. 회신 기다리겠습니다.",
    "s0012_formal_deferential": "팀장님, 안녕하십니까. 제 실수로 보고서에 오류가 발생했습니다. 정말 죄송합니다. 지금 바로 확인해서 수정 후 다시 보고드리겠습니다. 양해해 주시기 바랍니다.",
    "s0023_formal_deferential": "안녕하세요, 고객센터 담당자님. 받은 제품의 불량을 이유로 교환을 요청드립니다. 제품 초기 불량으로 보이며, 사진 첨부드립니다. 확인해 주시기 바랍니다.",
    "s0024_formal_deferential": "팀장님, 안녕하십니까. 제안 주신 방향은 이해했습니다만, 일정 리스크를 고려하면 재검토가 필요해 보입니다. 다음 주 일정으로 조정하는 방안을 제안드립니다. 검토해 주시기 바랍니다.",
    "s0033_formal_deferential": "안녕하세요. 지난주에 부탁드린 건은 현재 어느 정도 진행되었는지 확인차 연락드립니다. 답변을 기다리겠습니다.",
    "s0001_formal_deferential": "안녕하십니까. 불편을 드려 죄송합니다. 금일 미팅 시간을 30분 늦춰 진행해도 괜찮으실지 여쭙습니다. 양해해 주시기 바랍니다.",
    "s0002_formal_deferential": "안녕하세요, 담당자님. 좋은 제안 주셔서 감사합니다만, 현재 내부 일정상 이번 건은 진행이 어렵습니다. 양해해 주시기 바랍니다.",
    "g2019_formal_deferential": "예약한 시술 일정을 취소하고자 합니다. 송구하지만 한 번 더 확인해 주십시오.",
    "g2163_formal_deferential": "내일 오전 회의실 예약을 대신 진행해 주실 수 있는지 여쭙겠습니다.",
    "g2847_formal_deferential": "야근이 끝나셨군요. 안전하게 귀가하시길 바랍니다.",
    "g3603_formal_deferential": "배우자 생일을 맞아 깜짝 이벤트를 계획하고자 합니다. 좋은 의견 주시면 감사하겠습니다.",
    "g3639_formal_deferential": "아침 등원 담당을 번갈아 분담하고자 합니다. 의견을 들려주시면 감사하겠습니다.",
    "g3675_formal_deferential": "오늘 퇴근 시간을 상호 조율하고자 합니다. 가능한 시간을 알려 주십시오.",
    "g3747_formal_deferential": "동창 모임 일정을 다음 주 토요일로 공지드립니다. 참석 여부를 회신해 주십시오.",
    "g3855_formal_deferential": "송년회 장소로 한정식집을 제안드립니다. 검토해 주십시오.",
    "g0115_formal_deferential": "어제 구매한 옷에 흠이 있습니다. 환불이 가능한지 알려 주십시오.",
    "s0075_formal_deferential": "안녕하세요. 내일 오전 열 시 예약이 맞는지 확인해 주십시오.",
    "s0081_formal_deferential": "안녕하세요. 보유 쿠폰이 결제 단계에서 적용되지 않습니다. 원인을 알려 주시기 바랍니다.",
    "s0006_formal_deferential": "오늘 약속을 부득이하게 취소해야 할 것 같습니다. 너른 양해를 구합니다.",
    "s0090_formal_deferential": "얼음 제외를 요청드렸으나 얼음이 가득 담겨 왔습니다. 확인해 주십시오.",
    "s0092_formal_deferential": "예약 시간보다 삼십 분 지연되어 입장했습니다. 이에 대한 안내를 요청합니다.",
    "s0095_formal_deferential": "수리 완료 후 하루 만에 동일 증상이 재발했습니다. 재점검을 요청합니다.",
    "s0098_formal_deferential": "수령한 음료의 양이 지나치게 적습니다. 한 번 확인해 주십시오.",
    "s0121_formal_deferential": "다음 주 이틀간 재택근무로 전환하고 싶습니다. 승인해 주십시오.",
    "s0054_formal_deferential": "내일 발표를 앞두고 많이 긴장됩니다. 조언을 들려주시면 감사하겠습니다.",
    "s0125_formal_deferential": "내일 착용해야 하는 정장입니다. 오늘 밤까지 세탁이 가능한지 여쭙겠습니다.",
    "s0141_formal_deferential": "주말 예약 인원을 네 명에서 여섯 명으로 변경하고자 합니다. 가능 여부를 알려 주십시오.",
    "s0152_formal_deferential": "금요일 회식 참석이 어렵다는 점을 말씀드립니다. 너른 양해를 구합니다.",
    "s0154_formal_deferential": "다음 달부터 모임 회비를 소폭 인상하고자 합니다. 너그러이 양해해 주시기 바랍니다.",
    "s0059_formal_deferential": "안녕하세요, 이 제품의 전원이 들어오지 않아 A/S 접수를 신청합니다.",
}

# ===========================================================================
# 3) formal_deferential 끝맺음 다양화 — 멀티턴 턴 text 1건
# ===========================================================================
ENDING_TURN_EDITS: dict[str, str] = {
    "m0126#4": "알겠습니다. 다음 주 예산에 반영해 보겠습니다. 확인해 주시기 바랍니다.",
}


# ===========================================================================
# 적용
# ===========================================================================

def _iter_data_files(data_dir: Path) -> list[Path]:
    out: list[Path] = []
    for path in sorted(data_dir.rglob("*.jsonl")):
        if "sheets" in path.parts or "human_regression" in path.parts:
            continue
        out.append(path)
    return out


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _dump_jsonl(path: Path, recs: list[dict[str, Any]]) -> None:
    text = "\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in recs)
    path.write_text(text + "\n", encoding="utf-8")


def _with_region_after_style(rec: dict[str, Any], region: str) -> dict[str, Any]:
    """`style` 바로 뒤에 `region`을 두도록 키 순서를 맞춘 새 dict를 돌려준다."""
    out: dict[str, Any] = {}
    inserted = False
    for k, v in rec.items():
        if k == "region":
            continue
        out[k] = v
        if k == "style" and not inserted:
            out["region"] = region
            inserted = True
    if not inserted:
        out["region"] = region
    return out


def migrate(data_dir: Path = DATA_DIR, apply: bool = False) -> dict[str, Any]:
    report: dict[str, Any] = {
        "region": 0,
        "ending_text": 0,
        "ending_turn": 0,
        "records_changed": 0,
        "files_changed": 0,
    }
    for path in _iter_data_files(data_dir):
        original = path.read_text(encoding="utf-8")
        recs = _load_jsonl(path)
        changed_any = False
        for i, rec in enumerate(recs):
            rid = rec.get("id")
            if not isinstance(rid, str):
                continue
            before = json.dumps(rec, ensure_ascii=False, sort_keys=True)
            if rid in REGION_EDITS:
                region = REGION_EDITS[rid]
                if rec.get("region") != region:
                    recs[i] = rec = _with_region_after_style(rec, region)
                    report["region"] += 1
            if rid in ENDING_TEXT_EDITS and isinstance(rec.get("text"), str):
                target = ENDING_TEXT_EDITS[rid]
                if rec["text"] != target:
                    rec["text"] = target
                    report["ending_text"] += 1
            turns = rec.get("turns")
            if isinstance(turns, list):
                for turn in turns:
                    if not isinstance(turn, dict):
                        continue
                    key = f"{rid}#{turn.get('turn')}"
                    if key in ENDING_TURN_EDITS and turn.get("text") != ENDING_TURN_EDITS[key]:
                        turn["text"] = ENDING_TURN_EDITS[key]
                        report["ending_turn"] += 1
            after = json.dumps(rec, ensure_ascii=False, sort_keys=True)
            if before != after:
                changed_any = True
                report["records_changed"] += 1
        new_text = "\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in recs) + "\n"
        if new_text != original:
            report["files_changed"] += 1
            if apply:
                path.write_text(new_text, encoding="utf-8")
    return report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="ko-maltu-db v1.4.4 정리 마이그레이션")
    ap.add_argument("--check", action="store_true", help="파일을 쓰지 않고 현황만 출력")
    ap.add_argument("--data-dir", default=str(DATA_DIR), help="데이터 디렉터리(기본 data/)")
    args = ap.parse_args(argv)
    report = migrate(Path(args.data_dir), apply=not args.check)
    print(f"region={report['region']} ending_text={report['ending_text']} ending_turn={report['ending_turn']}")
    print(f"records_changed={report['records_changed']} files_changed={report['files_changed']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
