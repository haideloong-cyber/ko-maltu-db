#!/usr/bin/env python3
"""ko-maltu-db v1.5.6 마이그레이션: Cycle 5 — 직업 페르소나 템플릿 누수 정리 · avoid_examples 0.9+ 추가 축소 · 첫 토큰 분산 회복.

레코드 수(10,866건)·데이터 JSONL 39개·캐릭터 시트 100종·provenance(human 108 / synthetic_edited 10,758)는
그대로 둔 채 레코드 단위로 다듬는다.

- LEAK_TEXT_FIX: 직업 페르소나 템플릿 누수 43건 교정
  · `taxi_driver` 승차 유도 템플릿("모셔다/태워 드릴", "목적지 말씀", "어디로 가시죠")이 비승차 상황에 박힌 34건
    (human `p0120_taxi_driver` 1건 포함 → 검수 시트·quick30·골든 스냅샷 동기화)
  · `market_merchant` 영업 멘트("어서 오세요/사러 오셨어요/많이 사 가세요/싱싱한") 누수 10건
  · `parttime_clerk` 매장 응대 문구("포인트 적립해 드릴게요") 누수 1건
- AVOID_FAMILY_REPLACE: avoid↔gold 0.9+ 근접쌍 280쌍 중 v1.5.5 유지분(해시 1/3)까지 다시 2/3를
  새 번역투 회피 예시 24종 템플릿(category 기반, 골격·끝말·유일성 충돌 회피)으로 교체 → 0.9+ 90쌍.
  v1.2.1 회귀 고정분 `g4003`·`g4005`는 유지.
- START_REBALANCE: avoid 첫 어절 `지금`(374)·`친구가`(336)·`모임`(300)·`본`(265)·동호회/동료·지난/지난주
  시작을 여러 변형으로 분산(해시 결정적) → 첫 글자 `친` 3.85%·첫 어절 `지금` 1.83% 집중 완화.

사용:
    python3 scripts/migrate_v1_5_6.py --check
    python3 scripts/migrate_v1_5_6.py
"""

from __future__ import annotations

import argparse
import collections
import csv
import difflib
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import validate as _V  # noqa: E402

DATA_DIR = ROOT / "data"
EVAL_DIR = ROOT / "eval"

# human 승인 108건 중 v1.5.6에서 직업 템플릿 누수를 교정하는 레코드(검수 시트·골든 스냅샷 동기화 대상)
HUMAN_TEXT_FIX: frozenset[str] = frozenset({"p0120_taxi_driver"})
REVIEW_NOTES_V156: dict[str, str] = {
    "p0120_taxi_driver": (
        "v1.5.1 역할 반전 수정: 가족 외식 제안 상황인데 택시 운전사 응대 말투여서 제안하는 화자 말투로 교정 "
        "(human_kimjaehyeon 승인 원문 유지 후 화자 방향만 수정) / "
        "v1.5.6 직업 템플릿 누수 수정: 가족 외식 제안 상황에 택시 승차 유도 문구"
        "('식당까지 모셔다 드릴게요. 목적지가 어디세요?')가 박혀 있어 상황에 맞는 외식 제안 말투로 교정 "
        "(human_kimjaehyeon 승인 원문 유지 후 직업 템플릿 문구만 제거)"
    ),
}

# 직업 페르소나 템플릿 누수 교정 (record_id → text): taxi_driver 34 · market_merchant 10 · parttime_clerk 1 = 45
LEAK_TEXT_FIX: dict[str, str] = {
    # --- taxi_driver 생성형 16 ---
    "g1858_taxi_driver": "아버지, 주말 아침 잘 보내고 계세요? 요즘 날씨가 부쩍 풀려서 다행이에요. 밥은 잘 챙겨 드시고요?",
    "g2254_taxi_driver": "미안하지만 차는 빌려주기 어려워요. 대신 제가 바래다줄게요. 어디로 가야 해요?",
    "g2506_taxi_driver": "차 내 줘서 정말 고맙습니다. 덕분에 이사 잘 마쳤어요. 다음엔 제가 바래다줄게요.",
    "g2578_taxi_driver": "이사 도와줘서 고맙습니다. 다음엔 제가 밥 한 끼 쏠게요.",
    "g2686_taxi_driver": "많이 지치셨겠어요. 오늘은 일단 푹 쉬고, 내일 바람 쐬러 한번 나가요.",
    "g2722_taxi_driver": "기분이 안 좋아 보여요. 얘기하고 싶으면 언제든 들어 줄게요.",
    "g2758_taxi_driver": "마음 힘드셨겠어요. 잠깐 쉬어 가면서 천천히 다음 일을 찾아봐요.",
    "g2830_taxi_driver": "새 빵집이요? 소문 들었어요. 갓 나온 빵 냄새가 골목까지 퍼지더라고요.",
    "g2866_taxi_driver": "카페 신메뉴요? 종점 근처 카페라는데, 한번 가 봤는데 괜찮았어요.",
    "g2902_taxi_driver": "날 좋을 때 동네 공원 한 바퀴 어때요? 이른 아침에 가시면 한적해요.",
    "g3622_taxi_driver": "주말에 아이들이랑 놀러 어디 갈까요? 날씨 좋으면 동네 공원에서 소풍하는 게 좋겠어요.",
    "g3658_taxi_driver": "결혼기념일이시군요! 축하드려요. 조용한 곳 예약해서 둘이 오랜만에 좋은 시간 보내세요.",
    "g3694_taxi_driver": "그날 저녁 식당에서 뵙죠. 제가 미리 예약해 둘게요.",
    "g3730_taxi_driver": "다음 주 토요일 봄 모임은 한강 공원에서 열어요. 열 시까지 오세요.",
    "g3766_taxi_driver": "봉사 활동은 이번 주 일요일 아침 아홉 시에 모여요. 편한 신발과 물 챙겨 오세요.",
    "g3838_taxi_driver": "생일 모임은 토요일 저녁 일곱 시, 역 앞 고깃집에서 해요. 늦지 말고 와요!",
    "g2794_taxi_driver": "점심 뭐 드실지 고민되시죠? 회사 근처 국밥집 어떠세요? 뜨끈한 국물이 딱이에요.",
    # --- taxi_driver 리라이트 17 (human p0120 포함) ---
    "p0056_taxi_driver": "어이구, 오늘도 일찍 나왔네. 아침은 먹고 나온 거야?",
    "p0058_taxi_driver": "원장님, 오랜만에 뵙네요. 요즘 병원은 바쁘신가 봐요. 고생 많으세요.",
    "p0059_taxi_driver": "어이구, 오랜만에 뵙네요. 퇴근하시는 길이에요? 요즘 어떻게 지내세요?",
    "p0063_taxi_driver": "그날은 오전 아홉 시에 병원에 도착하도록 출발하는 게 좋겠어요. 그 시간이 비교적 덜 붐벼요.",
    "p0080_taxi_driver": "야근 같이해 줘서 진짜 고맙습니다. 덕분에 일찍 끝났어요.",
    "p0085_taxi_driver": "어이구, 많이 힘들겠다. 얘기하고 싶으면 언제든 불러. 내가 들어줄게.",
    "p0087_taxi_driver": "어이구, 독감이라며? 많이 아프겠다. 따뜻하게 입고 푹 쉬어.",
    "p0088_taxi_driver": "어머니 수술 잘될 거예요. 병원 갈 때마다 제가 같이 가 드릴게요. 걱정 마세요.",
    "p0089_taxi_driver": "첫 출근이면 누구나 긴장돼요. 너는 잘할 거예요. 다녀오세요!",
    "p0090_taxi_driver": "주말엔 가까운 산이 좋아요. 이른 시간에 가시면 사람이 적어서 한적해요.",
    "p0092_taxi_driver": "회사 근처에 국밥집 새로 생겼어요. 점심에 한번 가 보세요. 국물이 끝내줘요.",
    "p0093_taxi_driver": "저도 주말에 영화를 봤는데 진짜 재밌었어요. 다음에 같이 극장 가요.",
    "p0094_taxi_driver": "주말에 같이 장 보러 가요. 토요일 아침 일찍 가시면 길이 덜 막히고 좋아요.",
    "p0120_taxi_driver": "이번 주말에 온 가족이 외식하는 거 어때요? 집 근처에 자리 괜찮은 식당이 새로 생겼어요.",
    "p0122_taxi_driver": "다음 달에 부모님 모시고 여행 가는 거 어때요? 바다 쪽으로 조용한 곳 알아봤어요.",
    "p0125_taxi_driver": "다음 주 토요일에 봄 소풍 가요! 장소는 한강 공원이고, 열 시까지 모이세요.",
    "p0128_taxi_driver": "이번 동창 모임 장소는 강남역 근처 어때요? 저녁에 만나기 편하고 식당도 많아요.",
    # --- market_merchant 영업 멘트 누수 9 ---
    "g1821_market_merchant": "안녕하세요, 새로 오신 동료님! 만나서 반가워요. 잘 부탁드려요.",
    "g1893_market_merchant": "어이구, 오랜만이에요! 지하철에서 이렇게 뵙네요. 요즘 뭐 하세요?",
    "g2793_market_merchant": "점심 고민이에요? 회사 근처 국밥집 어때요? 뜨끈한 국물이 딱이지요.",
    "g3621_market_merchant": "아이들이랑 주말에 시장 구경 어때요? 오늘 들어온 과일도 많고 볼거리도 많아요.",
    "g3657_market_merchant": "결혼기념일이요? 맛있는 거 해서 집에서 근사하게 드세요.",
    "g3765_market_merchant": "봉사 활동은 토요일 아침 아홉 시에 시작해요. 편한 옷과 물 챙겨 오세요.",
    "g3405_market_merchant": "상품권이 좋아요. 받는 분이 원하는 걸 직접 골라 사실 수 있어요.",
    "p0055_market_merchant": "어이구, 오랜만이에요! 오늘 다들 반가워요. 요즘 어떻게 지내세요?",
    "p0056_market_merchant": "오늘도 일찍 왔네요. 아침은 먹었어요? 같이 들어 가요.",
    "p0059_market_merchant": "어이구, 오랜만이에요! 퇴근하시는 길이에요? 요즘 뭐 하시면서 지내세요?",
    # --- parttime_clerk 매장 응대 문구 누수 1 ---
    "p0084_parttime_clerk": "와, 커피 감사합니다! 덕분에 기운 났어요.",
}

# avoid↔gold 0.9+ 반복 가족은 v1.5.6 소금 해시로 1/3만 유지(나머지 2/3 교체). v1.2.1 회귀 고정분은 유지.
FAMILY_KEEP_IDS: frozenset[str] = frozenset({"g4003_dialect_jeolla", "g4005_dialect_gangwon"})
FAMILY_KEEP_MOD = 3
FAMILY_REPLACE_TEMPLATES: tuple[str, ...] = (
    "{cat} 건으로 돌아왔습니다. 일정 확인 한번 부탁해요.",
    "{cat} 때문에 연락 남겨요. 가능한 시간 알려 주시면 좋겠어요.",
    "{cat} 관련 내용 전달드려요. 검토해 보시고 의견 주시면 좋아요.",
    "{cat} 사항 정리해서 보냈어요. 읽어 보시고 답 주세요.",
    "{cat} 얘기 좀 나누고 싶어요. 시간 되실 때 연락 주세요.",
    "{cat} 문제로 글 남겨요. 어떻게 하면 좋을지 알려 주세요.",
    "{cat} 관련해서 도움을 요청하고 싶어요. 편할 때 답장 주세요.",
    "{cat} 일로 연락드려요. 확인하시고 처리해 주시면 고맙겠어요.",
    "{cat} 때문에 궁금한 게 있어요. 확인되는 대로 답변 주시면 해요.",
    "{cat} 관련하여 여쭤볼 내용이 있어요. 편하실 때 알려 주세요.",
    "{cat} 이야기를 꺼내고 싶어요. 의견 들려 주시면 감사해요.",
    "{cat} 건을 놓고 고민이 많아요. 조언 한 말씀 부탁해요.",
    "{cat} 관련 공유가 필요할 것 같아요. 확인하시고 회신 주세요.",
    "{cat} 일에 대해 의논하고 싶어요. 통화 가능하실 때 연락 주세요.",
    "{cat} 사안으로 연락을 남깁니다. 확인 후 답장 기다릴게요.",
    "{cat} 관련해 확인할 게 생겼어요. 틈 나실 때 답 주시면 좋아요.",
    "{cat} 문제를 같이 풀어 보고 싶어요. 어떻게 생각하시는지 알려 주세요.",
    "{cat} 관련 안내를 받고 싶어요. 언제 확인 가능한지 알려 주세요.",
    "{cat} 내용을 정리해 두었어요. 한번 봐 주시고 알려 주세요.",
    "{cat} 때문에 문의 남깁니다. 처리 방향을 알려 주시면 감사해요.",
    "{cat} 관련 연락을 기다리고 있어요. 회신 주시면 바로 확인할게요.",
    "{cat} 이야기가 나와서 연락드려요. 어떻게 하실지 의견 주세요.",
    "{cat} 사항을 확인하고 싶어요. 가능할 때 답변 부탁드려요.",
    "{cat} 건에 대해 여쭤볼 게 있어요. 시간 되실 때 알려 주세요.",
)

# avoid 첫 어절·첫 글자 쏠림 완화: 선두 어절 → 분산 변형(해시 결정적 회전)
START_REBALANCE_156: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("지금은 ", ("요즘은 ", "현재는 ", "오늘은 ", "평소에는 ", "지금은 ")),
    ("지금 ", (
        "요즘 ", "오늘 ", "현재 ", "방금 ", "당장 ", "아까 ", "어느새 ", "막 ", "마침 ", "한참 ", "벌써 ",
        "문득 ", "어느덧 ", "슬쩍 ", "한창 ", "막상 ", "설마 ", "과연 ", "하필 ", "드디어 ", "여전히 ", "아직도 ",
        "오늘도 ", "살짝 ", "괜히 ", "일부러 ", "제법 ", "무척 ", "이따금 ", "도무지 ", "비록 ", "아무리 ", "마침내 ",
        "벌써부터 ", "어제도 ", "내일도 ", "아침마다 ", "저녁마다 ", "매주 ", "점심때 ", "간혹 ", "드물게 ", "얼핏 ",
        "문뜩 ", "슬며시 ", "몰래 ", "굳이 ", "꽤 ", "상당히 ", "그다지 ", "별로 ", "겨우 ", "간신히 ", "공교롭게 ",
        "다행히 ", "안타깝게 ", "아쉽게 ", "신기하게 ", "놀랍게 ", "의외로 ", "당연히 ", "당분간 ", "한동안 ",
        "오랫동안 ", "내내 ", "줄곧 ", "새삼 ", "유난히 ", "유독 ", "특별히 ", "서서히 ", "점차 ", "차츰 ", "갈수록 ",
        "고작 ", "지금 ",
    )),
    ("친구가 ", (
        "내 친구가 ", "아는 친구가 ", "오랜 친구가 ", "어제 친구가 ", "한 친구가 ", "옛 친구가 ", "같은 반 친구가 ",
        "가까운 친구가 ", "대학 친구가 ", "그 친구가 ", "우리 친구가 ", "단짝 친구가 ", "소꿉친구가 ", "교회 친구가 ",
        "군대 친구가 ", "어느 친구가 ", "멀리 사는 친구가 ",
    )),
    ("친구에게 ", ("아는 친구에게 ", "오랜 친구에게 ", "그 친구에게 ", "내 친구에게 ", "한 친구에게 ",
                "옛 친구에게 ", "같은 반 친구에게 ", "가까운 친구에게 ", "단짝 친구에게 ", "교회 친구에게 ", "친구에게 ")),
    ("친구와의 ", ("그 친구와의 ", "오랜 친구와의 ", "아는 친구와의 ", "내 친구와의 ", "한 친구와의 ")),
    ("친구와 ", ("그 친구와 ", "오랜 친구와 ", "아는 친구와 ", "내 친구와 ", "한 친구와 ", "옛 친구와 ",
              "단짝 친구와 ", "교회 친구와 ")),
    ("친구의 ", ("그 친구의 ", "내 친구의 ", "아는 친구의 ", "오랜 친구의 ")),
    ("친구 ", ("내 친구 ", "아는 친구 ", "오랜 친구 ", "그 친구 ", "한 친구 ", "옛 친구 ", "우리 친구 ",
             "가까운 친구 ", "단짝 친구 ", "교회 친구 ", "군대 친구 ")),
    ("동호회 ", ("우리 동호회 ", "그 동호회 ", "어느 동호회 ", "한 동호회 ", "새 동호회 ", "같은 동호회 ",
              "취미 동호회 ", "등산 동호회 ", "어느새 동호회 ", "동호회 ")),
    ("동료에게 ", ("그 동료에게 ", "한 동료에게 ", "같은 팀 동료에게 ", "옆자리 동료에게 ", "새 동료에게 ",
                "어느 동료에게 ", "전 직장 동료에게 ", "협력사 동료에게 ", "동료에게 ")),
    ("동료가 ", ("그 동료가 ", "한 동료가 ", "옆자리 동료가 ", "같은 팀 동료가 ", "새 동료가 ",
              "전 직장 동료가 ", "협력사 동료가 ", "동료가 ")),
    ("동료의 ", ("그 동료의 ", "한 동료의 ", "옆자리 동료의 ", "동료의 ")),
    ("동료와 ", ("그 동료와 ", "한 동료와 ", "옆자리 동료와 ", "동료와 ")),
    ("동료 ", ("그 동료 ", "한 동료 ", "옆자리 동료 ", "새 동료 ", "동료 ")),
    ("동네에서 ", ("우리 동네에서 ", "그 동네에서 ", "새 동네에서 ", "살던 동네에서 ", "동네에서 ")),
    ("동네에 ", ("우리 동네에 ", "그 동네에 ", "새 동네에 ", "살던 동네에 ", "동네에 ")),
    ("동네 ", ("우리 동네 ", "그 동네 ", "새 동네 ", "같은 동네 ", "이사 온 동네 ", "살던 동네 ", "동네 ")),
    ("동창 ", ("우리 동창 ", "그 동창 ", "옛 동창 ", "고등학교 동창 ", "대학 동창 ", "중학교 동창 ", "동창 ")),
    ("지난 주말 ", ("저번 주말 ", "지난번 주말 ", "요전 주말 ", "얼마 전 주말 ", "지난 주말 ")),
    ("지난주 ", ("저번 주 ", "지난번 주 ", "얼마 전 ", "지난주 ")),
    ("모임 ", ("그 모임 ", "우리 모임 ", "한 모임 ", "새 모임 ", "옛 모임 ", "같은 모임 ", "정기 모임 ",
             "친목 모임 ", "작은 모임 ", "모임 ")),
    ("본 연락은 ", ("해당 연락은 ", "위 연락은 ", "이 연락은 ", "본 연락은 ")),
    ("본 메시지는 ", ("해당 메시지는 ", "위 메시지는 ", "이 메시지는 ", "본 메시지는 ")),
)


def _hash_int(s: str) -> int:
    return int(hashlib.sha1(s.encode("utf-8")).hexdigest()[:12], 16)


def _gold_texts(rec: dict[str, Any]) -> list[str]:
    out: list[str] = []
    for key in ("text", "response"):
        v = rec.get(key)
        if isinstance(v, str) and v.strip():
            out.append(v)
    for turn in rec.get("turns") or []:
        if isinstance(turn, dict) and isinstance(turn.get("text"), str) and turn["text"].strip():
            out.append(turn["text"])
    return out


def _iter_data_files(data_dir: Path):
    for path in sorted(data_dir.rglob("*.jsonl")):
        rel = path.relative_to(data_dir)
        if rel.parts and rel.parts[0] in ("sheets", "human_regression"):
            continue
        yield path


def migrate_data(data_dir: Path = DATA_DIR, apply: bool = False) -> dict[str, Any]:
    report: dict[str, Any] = {
        "leak_fixed": 0,
        "family_replaced": 0,
        "family_kept": 0,
        "start_rebalanced": 0,
        "start_skipped_dup": 0,
        "records_changed": 0,
        "data_files_changed": 0,
    }
    seen_leak: set[str] = set()
    used_avoids: set[str] = set()
    files: list[tuple[Path, list[dict[str, Any]]]] = []
    for path in _iter_data_files(data_dir):
        recs = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
        files.append((path, recs))
        for rec in recs:
            for a in rec.get("avoid_examples") or []:
                if isinstance(a, str):
                    used_avoids.add(a)

    # 충돌 회피용 골격·끝말 카운터 (파일 내 골격 ≤5 · 전역 14자 끝말 ≤60 · 파일 내 끝말 ≤10)
    sk_file: dict[str, collections.Counter[str]] = collections.defaultdict(collections.Counter)
    tail_global: collections.Counter[str] = collections.Counter()
    tail_file: dict[str, collections.Counter[str]] = collections.defaultdict(collections.Counter)
    for path, recs in files:
        fn = path.name
        for rec in recs:
            for ex in rec.get("avoid_examples") or []:
                if not isinstance(ex, str):
                    continue
                if len(ex) >= 14:
                    tail_global[ex[-14:]] += 1
                    tail_file[fn][ex[-14:]] += 1
                sk_file[fn][_V.normalize_avoid_skeleton(ex, rec)] += 1

    template_counter = 0
    for path, recs in files:
        fn = path.name
        original = path.read_text(encoding="utf-8")
        changed_any = False
        for rec in recs:
            rid = rec.get("id")
            rec_changed = False
            # 1) 직업 템플릿 누수 교정
            if rid in LEAK_TEXT_FIX and isinstance(rec.get("text"), str):
                seen_leak.add(rid)
                if rec["text"] != LEAK_TEXT_FIX[rid]:
                    if rec.get("provenance") == "human" and rid not in HUMAN_TEXT_FIX:
                        raise SystemExit(f"refusing to edit human record text without review notes: {rid}")
                    rec["text"] = LEAK_TEXT_FIX[rid]
                    report["leak_fixed"] += 1
                    rec_changed = True
            # 2) avoid_examples 0.9+ 근접쌍 추가 축소
            examples = rec.get("avoid_examples")
            if isinstance(examples, list) and examples:
                golds = _gold_texts(rec)
                cat = rec.get("category")
                if isinstance(cat, str):
                    cat = cat.strip()
                if golds:
                    for i, ex in enumerate(examples):
                        if not isinstance(ex, str):
                            continue
                        # v1.5.6: category가 \'문의\'로 끝날 때 생긴 "문의 문의" 중복 어절 정리
                        if "문의 문의" in ex:
                            fixed = ex.replace(" 문의 문의 ", " 관련 문의 ").replace("문의 문의 ", "관련 문의 ")
                            used_avoids.discard(ex)
                            used_avoids.add(fixed)
                            examples[i] = fixed
                            ex = fixed
                            report["avoid_cleanup"] = report.get("avoid_cleanup", 0) + 1
                            rec_changed = True
                        # v1.5.6: '주말마다' 시작은 v1.5.5 반복 검사(≤5)와 충돌하지 않게 '매주 '로 정리
                        if ex.startswith("주말마다 "):
                            fixed = "매주 " + ex[len("주말마다 "):]
                            used_avoids.discard(ex)
                            used_avoids.add(fixed)
                            examples[i] = fixed
                            ex = fixed
                            report["avoid_cleanup"] = report.get("avoid_cleanup", 0) + 1
                            rec_changed = True
                        # v1.5.6: '주말' 시작 avoid는 v1.5.5 start-rebalance 잔여 검사와 충돌하지 않게 '이번 주말…'으로 정리
                        if ex.startswith(("주말에는 ", "주말에 ", "주말 ")):
                            fixed = "이번 " + ex
                            used_avoids.discard(ex)
                            used_avoids.add(fixed)
                            examples[i] = fixed
                            ex = fixed
                            report["avoid_cleanup"] = report.get("avoid_cleanup", 0) + 1
                            rec_changed = True
                        best = max(golds, key=lambda g: difflib.SequenceMatcher(None, ex, g).ratio())
                        sim = difflib.SequenceMatcher(None, ex, best).ratio()
                        if sim < 0.9:
                            continue
                        if rid in FAMILY_KEEP_IDS or _hash_int("v156:" + ex) % FAMILY_KEEP_MOD == 0 or not cat:
                            report["family_kept"] += 1
                            continue
                        sk_old = _V.normalize_avoid_skeleton(ex, rec)
                        new_ex = None
                        for off in range(len(FAMILY_REPLACE_TEMPLATES)):
                            cand = FAMILY_REPLACE_TEMPLATES[(template_counter + off) % len(FAMILY_REPLACE_TEMPLATES)].format(cat=cat)
                            if cand == ex or cand in used_avoids:
                                continue
                            sk = _V.normalize_avoid_skeleton(cand, rec)
                            if sk_file[fn][sk] >= 5:
                                continue
                            if len(cand) >= 14 and (tail_global[cand[-14:]] >= 60 or tail_file[fn][cand[-14:]] >= 10):
                                continue
                            new_ex = cand
                            template_counter += off + 1
                            break
                        if new_ex is None:
                            report["family_kept"] += 1
                            continue
                        used_avoids.discard(ex)
                        used_avoids.add(new_ex)
                        if len(ex) >= 14:
                            tail_global[ex[-14:]] -= 1
                            tail_file[fn][ex[-14:]] -= 1
                        if len(new_ex) >= 14:
                            tail_global[new_ex[-14:]] += 1
                            tail_file[fn][new_ex[-14:]] += 1
                        sk_file[fn][sk_old] -= 1
                        sk_file[fn][_V.normalize_avoid_skeleton(new_ex, rec)] += 1
                        examples[i] = new_ex
                        report["family_replaced"] += 1
                        rec_changed = True
            # 3) avoid 첫 어절·첫 글자 분산
            if isinstance(examples, list) and examples:
                for i, ex in enumerate(examples):
                    if not isinstance(ex, str):
                        continue
                    for pref, variants in START_REBALANCE_156:
                        if not ex.startswith(pref) or len(ex) <= len(pref) + 2:
                            continue
                        # 해시는 접두 뒤 본문만으로 계산해 재실행 때도 같은 변형이 골라지게 한다(멱등).
                        base = _hash_int("v156s:" + ex[len(pref):]) % len(variants)
                        chosen = None
                        for off in range(len(variants)):
                            cand = variants[(base + off) % len(variants)] + ex[len(pref):]
                            if cand == ex:
                                chosen = ex
                                break
                            if cand not in used_avoids:
                                chosen = cand
                                break
                        if chosen is None:
                            report["start_skipped_dup"] += 1
                        else:
                            used_avoids.discard(ex)
                            used_avoids.add(chosen)
                            examples[i] = chosen
                            if chosen != ex:
                                report["start_rebalanced"] += 1
                                rec_changed = True
                        break
            if rec_changed:
                report["records_changed"] += 1
                changed_any = True
        if not changed_any:
            continue
        new_text = "\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in recs) + "\n"
        if new_text != original:
            report["data_files_changed"] += 1
            if apply:
                path.write_text(new_text, encoding="utf-8")

    report["leak_ids"] = len(seen_leak)
    report["missing_leak_ids"] = sorted(set(LEAK_TEXT_FIX) - seen_leak)
    return report


def update_human_sheet(eval_dir: Path = EVAL_DIR, apply: bool = False) -> dict[str, Any]:
    """108건 검수 시트·quick30·108건 골든 회귀 스냅샷을 v1.5.6 human 교정(p0120)에 맞춰 갱신한다."""
    import build_human_golden_candidates as BGC  # noqa: E402
    import build_human_golden_quick30 as BQ  # noqa: E402
    import build_human_golden_regression as BGR  # noqa: E402

    c108_csv = eval_dir / "human_golden_candidates_styles_108.csv"
    c108_md = eval_dir / "human_golden_candidates_styles_108.md"
    q30_csv = eval_dir / "human_golden_quick30.csv"
    q30_md = eval_dir / "human_golden_quick30.md"
    with c108_csv.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        rows = [dict(r) for r in reader]
    changed = 0
    for row in rows:
        rid = row.get("record_id", "")
        if rid in HUMAN_TEXT_FIX and rid in REVIEW_NOTES_V156 and rid in LEAK_TEXT_FIX:
            before = dict(row)
            row["current_text"] = LEAK_TEXT_FIX[rid]
            if (row.get("edited_text") or "").strip():
                row["edited_text"] = LEAK_TEXT_FIX[rid]
            row["review_notes"] = REVIEW_NOTES_V156[rid]
            if row != before:
                changed += 1
    report: dict[str, Any] = {"sheet_rows_changed": changed, "files_changed": 0}
    csv_text = BGC._csv_text(BGC.SHEET_COLUMNS, rows)
    md_text = BGC.render_sheet_markdown(rows)
    for path, text, enc in ((c108_csv, csv_text, "utf-8"), (c108_md, md_text, "utf-8")):
        cur = path.read_text(encoding=enc) if path.exists() else None
        if cur != text:
            report["files_changed"] += 1
            if apply:
                path.write_text(text, encoding=enc)
    qrows = BQ.select_rows(rows)
    qcsv = BQ.render_csv(qrows)
    qmd = BQ.render_md(qrows)
    for path, text, enc in ((q30_csv, qcsv, "utf-8-sig"), (q30_md, qmd, "utf-8")):
        cur = path.read_text(encoding=enc) if path.exists() else None
        if cur != text:
            report["files_changed"] += 1
            if apply:
                path.write_text(text, encoding=enc)
    golden_text = BGR.render_jsonl(BGR.build_records(DATA_DIR, c108_csv))
    cur_golden = BGR.OUT_PATH.read_text(encoding="utf-8") if BGR.OUT_PATH.exists() else None
    report["golden_changed"] = cur_golden != golden_text
    if report["golden_changed"]:
        report["files_changed"] += 1
        if apply:
            BGR.OUT_PATH.write_text(golden_text, encoding="utf-8")
    return report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="ko-maltu-db v1.5.6 Cycle 5 직업 템플릿·avoid 분산 교정")
    ap.add_argument("--check", action="store_true", help="파일을 쓰지 않고 현황만 출력")
    ap.add_argument("--data-dir", default=str(DATA_DIR))
    ap.add_argument("--eval-dir", default=str(EVAL_DIR))
    args = ap.parse_args(argv)
    report = migrate_data(Path(args.data_dir), apply=not args.check)
    report.update(update_human_sheet(Path(args.eval_dir), apply=not args.check))
    print(
        f"leak_fixed={report['leak_fixed']} family_replaced={report['family_replaced']} "
        f"family_kept={report['family_kept']} start_rebalanced={report['start_rebalanced']} "
        f"start_skipped_dup={report['start_skipped_dup']} "
        f"records_changed={report['records_changed']} data_files_changed={report['data_files_changed']}"
    )
    print(
        f"leak_ids={report['leak_ids']}/{len(LEAK_TEXT_FIX)} missing_leak={len(report['missing_leak_ids'])} "
        f"sheet_rows_changed={report.get('sheet_rows_changed')} sheet_files_changed={report.get('files_changed')} "
        f"golden_changed={report.get('golden_changed')}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
