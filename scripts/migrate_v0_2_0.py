#!/usr/bin/env python3
"""ko-maltu-db v0.2.0 마이그레이션: domain 추가 + category 정규화 + base_text==text 수정.

v0.1.0 데이터(1,020건)에 다음을 적용한다. 여러 번 실행해도 결과가 같다(idempotent).

1. `domain` 필드 추가(16개 상위 도메인 enum) 및 같은 `group_id`의 모든 레코드에 동일한 값 부여
2. 혼재하던 `category`를 `DOMAIN_CATEGORY` 표에 따라 정규화(슬래시·중점 구분자 혼용 제거)
3. `base_text == text`였던 6건의 `text`를 말투에 맞게 다듬어 병렬 변환 예시가 되도록 수정

실행:
    python3 scripts/migrate_v0_2_0.py          # data/ 아래 *.jsonl 덮어쓰기
    python3 scripts/migrate_v0_2_0.py --check  # 변경 없이 적용 결과만 확인
"""

from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"

# group_id -> (domain, category)
GROUP_DOMAIN_CATEGORY: dict[str, tuple[str, str]] = {
    # ── 인사·안부 (greeting) ──
    "p0001": ("greeting", "안부 묻기"),
    "p0013": ("greeting", "배웅·당부"),
    "s0016": ("greeting", "안부 묻기"),
    "s0017": ("greeting", "안부 묻기"),
    "s0051": ("greeting", "첫인사·소개팅"),
    "s0052": ("greeting", "첫인사·모임"),
    # ── 일정·약속 (schedule) ──
    "p0015": ("schedule", "지각 변명"),
    "s0001": ("schedule", "약속 시간 변경"),
    "s0006": ("schedule", "약속 취소"),
    "s0007": ("schedule", "약속 날짜 조율"),
    "s0058": ("schedule", "여행 일정 조율"),
    # ── 부탁·요청 (request) ──
    "p0010": ("request", "재촉"),
    "p0024": ("request", "물건 빌리기"),
    "s0008": ("request", "이사 도움 요청"),
    "s0009": ("request", "자료 재공유 요청"),
    "s0033": ("request", "부탁 후 리마인드"),
    "s0035": ("request", "긴급 도움 요청"),
    "s0039": ("request", "이웃 층간소음 양해"),
    "s0040": ("request", "이웃 주차 양해"),
    "s0047": ("request", "돈 빌리기"),
    "s0049": ("request", "선물 추천 요청"),
    "s0050": ("request", "사진 촬영 부탁"),
    # ── 거절·양보 (refusal) ──
    "p0009": ("refusal", "부탁 거절"),
    "p0020": ("refusal", "자리 양보"),
    "s0002": ("refusal", "부탁 거절"),
    "s0010": ("refusal", "음식 양보"),
    # ── 사과·화해 (apology) ──
    "p0006": ("apology", "약속 실수 사과"),
    "p0014": ("apology", "실수 넘기기·화해"),
    "p0017": ("apology", "전화 착오 사과"),
    "s0011": ("apology", "노쇼 사과"),
    "s0012": ("apology", "업무 실수 사과"),
    "s0034": ("apology", "오해 해명"),
    # ── 감사·칭찬·축하 (gratitude) ──
    "p0005": ("gratitude", "도움 감사"),
    "p0008": ("gratitude", "음식 칭찬"),
    "p0018": ("gratitude", "사진 칭찬"),
    "s0004": ("gratitude", "도움 감사"),
    "s0013": ("gratitude", "발표 칭찬"),
    "s0014": ("gratitude", "선물 감사"),
    "s0018": ("gratitude", "합격 축하"),
    "s0019": ("gratitude", "시험·발표 응원"),
    # ── 위로·공감 (comfort) ──
    "p0007": ("comfort", "힘든 사람 격려"),
    "p0022": ("comfort", "피곤 하소연"),
    "s0003": ("comfort", "낙담 위로"),
    "s0015": ("comfort", "속상함 위로"),
    "s0054": ("comfort", "발표 긴장"),
    # ── 일상·잡담 (daily) ──
    "p0003": ("daily", "길 안내"),
    "p0004": ("daily", "날씨 잡담"),
    "p0011": ("daily", "놀람 리액션"),
    "p0016": ("daily", "메뉴 추천"),
    "p0019": ("daily", "우산 당부"),
    "p0021": ("daily", "이웃 택배 알림"),
    "p0023": ("daily", "기쁨·설렘"),
    "s0020": ("daily", "주말 수다"),
    "s0021": ("daily", "점심 메뉴 의논"),
    "s0053": ("daily", "운동 다짐"),
    # ── 문의·확인 (inquiry) ──
    "s0005": ("inquiry", "가게 영업 확인"),
    "s0026": ("inquiry", "식당 예약 문의"),
    "s0027": ("inquiry", "배송 문의"),
    # ── 불만·환불 (complaint) ──
    "s0022": ("complaint", "환불 요청"),
    "s0023": ("complaint", "불량 교환·환불"),
    # ── 서비스 이용 (service) ──
    "s0036": ("service", "택배 오배송 문의"),
    "s0037": ("service", "병원 예약·증상"),
    "s0038": ("service", "카페 주문 변경"),
    "s0059": ("service", "수리 접수"),
    "s0060": ("service", "구독 해지 문의"),
    # ── 의견·피드백 (opinion) ──
    "s0024": ("opinion", "의견 제시"),
    "s0025": ("opinion", "구매 조언"),
    "s0029": ("opinion", "피드백"),
    # ── 직장·업무 (work) ──
    "s0028": ("work", "업무 보고"),
    "s0044": ("work", "연차 신청"),
    "s0045": ("work", "업무 인수인계"),
    "s0046": ("work", "마감 연장 요청"),
    # ── 가족·연인 (family_romance) ──
    "s0030": ("family_romance", "배우자 부탁"),
    "s0031": ("family_romance", "늦은 귀가 알림"),
    "s0055": ("family_romance", "서운함 표현"),
    "s0056": ("family_romance", "부모님 안부·용돈"),
    # ── 모임·초대·공지 (social) ──
    "s0032": ("social", "회식 일정 조율"),
    "s0043": ("social", "회식 장소·메뉴"),
    "s0048": ("social", "더치페이 정산"),
    "s0057": ("social", "집들이 초대"),
    "s0061": ("social", "단톡방 공지"),
    # ── 거래·결제 (commerce) ──
    "p0002": ("commerce", "시장 흥정"),
    "p0012": ("commerce", "계산·결제 확인"),
    "s0041": ("commerce", "가격 제안"),
    "s0042": ("commerce", "직거래 약속"),
}

# v0.1.0에서 text가 base_text와 똑같아 병렬 변환 예시가 되지 못했던 6건의 수정문
TEXT_FIXES: dict[str, str] = {
    "p0013_market_merchant": "어이구, 조심해서 들어가세요. 도착하면 꼭 연락 좀 주세요.",
    "s0009_chat_short": "지난주 회의 자료 다시 보내줄 수 있어? 안 보여.",
    "s0048_casual_friend": "오늘 밥값 1인당 2만 5천 원이야. 내 계좌로 2만 5천 원씩 보내 주면 돼.",
    "s0049_casual_friend": "부모님 선물로 뭐가 좋을까? 생각나는 거 있으면 추천 좀 해 줘.",
    "s0052_senior_blunt": "이번에 새로 나왔습니다. 반갑습니다, 잘 부탁해요.",
    "s0057_casual_blunt": "이번 주말에 집들이 해. 꼭 와라.",
}

# 레코드 출력 시 필드 순서(v0.2.0 스키마 문서 순서)
CANONICAL_ORDER = [
    "id",
    "group_id",
    "domain",
    "category",
    "situation",
    "channel",
    "relationship",
    "emotion",
    "style",
    "base_text",
    "text",
    "persona",
    "region",
    "avoid_examples",
    "reviewed_by_native",
    "source",
    "verified",
]


def migrate_record(rec: dict) -> dict:
    gid = rec["group_id"]
    if gid not in GROUP_DOMAIN_CATEGORY:
        raise KeyError(f"unknown group_id in mapping table: {gid}")
    domain, category = GROUP_DOMAIN_CATEGORY[gid]
    rec["domain"] = domain
    rec["category"] = category
    if rec["id"] in TEXT_FIXES:
        rec["text"] = TEXT_FIXES[rec["id"]]
    ordered = {k: rec[k] for k in CANONICAL_ORDER if k in rec}
    extras = {k: v for k, v in rec.items() if k not in ordered}
    ordered.update(extras)
    return ordered


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true", help="파일을 쓰지 않고 결과만 확인")
    args = ap.parse_args()

    files = sorted(DATA_DIR.rglob("*.jsonl"))
    changed = 0
    total = 0
    for path in files:
        out_lines: list[str] = []
        file_changed = False
        with path.open(encoding="utf-8") as f:
            for raw in f:
                line = raw.strip()
                if not line:
                    continue
                total += 1
                before = json.loads(line)
                after = migrate_record(copy.deepcopy(before))
                if after != before:
                    file_changed = True
                    changed += 1
                out_lines.append(json.dumps(after, ensure_ascii=False, separators=(",", ":")))
        if file_changed and not args.check:
            path.write_text("\n".join(out_lines) + "\n", encoding="utf-8")
        status = "would update" if (file_changed and args.check) else ("updated" if file_changed else "unchanged")
        print(f"  {status:12s} {path.relative_to(ROOT)} ({len(out_lines)} records)")

    print(f"{'Check only: ' if args.check else ''}{changed} / {total} records migrated across {len(files)} file(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
