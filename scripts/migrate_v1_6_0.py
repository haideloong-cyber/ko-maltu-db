#!/usr/bin/env python3
"""ko-maltu-db v1.6.0 마이그레이션: Cycle 9 — avoid_examples 첫 어절·첫 글자 잔여 쏠림 분산.

레코드 수(10,866건)·데이터 JSONL 39개·캐릭터 시트 100종·provenance(human 108 / synthetic_edited 10,758)는
그대로 둔 채 `avoid_examples`만 레코드 단위로 다듬는다(text·human 108건 무수정).

- OPENING_RULES_160: 무거운 첫 어절(`약속`·`감정은`·`우리`·`쉬는`·`병원`·`중고거래`·`부모님`·`회의`·`회식`·
  `회사`·`회원`·`주문한`·`주차`·`주문`·`지난`·`지하철`·`어제`·`같은`·`요청하신`·`야근`·`네,` …)과
  첫 글자 쏠림(`지`·`회`·`주`·`부`·`중`)을 자연스러운 동의·변주 표현으로 해시 결정적 치환한다.
  → 첫 어절 top-1 ≤0.70% · 첫 글자 top-1 ≤1.40% · 고유 첫 글자 420+ 목표.
- 14자 끝말 상한(≤36 · 파일 내 ≤10)은 v1.5.9의 변주표(`migrate_v1_5_9.all_tail_variants`)를 승계해
  가드로만 쓴다(선두 변주는 끝말을 바꾸지 않는다).
- `avoid_examples` 20,476/20,476 고유 유지 · 0.9+ 근접쌍 3쌍(g4003·g4005·g4597) 유지.

사용:
    python3 scripts/migrate_v1_6_0.py --check
    python3 scripts/migrate_v1_6_0.py
"""

from __future__ import annotations

import argparse
import collections
import difflib
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import validate as _V  # noqa: E402
import migrate_v1_5_9 as _M159  # noqa: E402

DATA_DIR = ROOT / "data"
REFUSAL_FILE = "in_character_refusal_v9.jsonl"
# v1.3.0 `AVOID_OVERRIDE`가 고정한 5개 항목은 어떤 변주도 건드리지 않는다(구 마이그레이션 --check 멱등 유지)
PROTECTED_AVOID_160: frozenset[tuple[str, int]] = frozenset({
    ("s0035_witty_deadpan", 1), ("m0993", 0), ("m0993", 1),
    ("g4003_dialect_jeolla", 1), ("p0132_market_merchant", 1),
})

TAIL_KEEP_TARGET = 36   # 40 상한에 4회 여유를 두고 맞춘다
TAIL_CAP = 40           # 전역 14자 끝말 최대 반복
TAIL_CAP_PER_FILE = 10  # 파일 내 14자 끝말 최대 반복

# v1.6.0: 무거운 첫 어절(약속·감정은·우리·쉬는·병원·중고거래·부모님·요청하신·회의·회식·회사·회원·주문한·주차·주문·지난·지하철·지연된·지나가는·어제·같은·네,·야근·주유소·부재중)과
# 첫 글자 쏠림(지·회·주·부·중·어)을 자연스러운 동의·변주 표현으로 해시 결정적 치환한다.
# (원형을 변주 목록에 넣으면 그 비율만큼 원형이 유지된다. 긴 접두 우선.)
OPENING_RULES_160: tuple[tuple[str, tuple[str, ...]], ...] = (
    # --- 약속 163 ---
    ("약속 시간", ("만나는 시간", "모이는 시간", "만나기로 한 시간", "잡아 둔 시간")),
    ("약속 장소", ("만날 장소", "모일 장소", "만나기로 한 장소")),
    ("약속 날짜", ("만나는 날짜", "모이는 날짜", "만나기로 한 날짜")),
    ("약속 취소", ("만남 취소", "만나기로 한 날 취소", "취소")),
    ("약속 지각", ("만남 지각", "늦은 도착")),
    ("약속 시각", ("만나는 시각", "모이는 시각")),
    ("약속 당일", ("만나는 당일", "모이는 당일", "만나기로 한 날")),
    ("약속 누락", ("일정 누락", "만남 누락")),
    ("약속 출발", ("출발 재촉", "만남 출발")),
    ("약속 ", ("만남 ", "잡아 둔 약속 ", "모이는 약속 ")),
    # --- 감정은 161 ---
    ("감정은 ", ("느낌은 ", "기분은 ", "마음은 ", "표정은 ", "속마음은 ", "분위기는 ")),
    # --- 우리 159 ---
    ("우리 모임", ("저희 모임", "친목 모임", "정기 모임", "소모임")),
    ("우리 친구", ("제 친구", "친한 친구", "소꿉친구")),
    ("우리 동호회", ("소속 동호회", "취미 동호회", "등산 동호회")),
    ("우리 동창", ("고등학교 동창", "대학 동창", "제 동창")),
    ("우리 동네", ("사는 동네", "살고 있는 동네", "제 동네")),
    ("우리 ", ("저희 ", "제 ", "친한 ")),
    # --- 쉬는 155 ---
    ("쉬는 날", ("휴일", "노는 날", "한가한 날", "쉬는 날")),
    # --- 병원 147 ---
    ("병원 ", ("의원 ", "진료소 ", "병원 ")),
    # --- 중고거래 143 ---
    ("중고거래에서 ", ("당근마켓에서 ", "벼룩시장에서 ", "사고팔기에서 ")),
    ("중고거래 ", ("당근마켓 ", "벼룩시장 ", "사고팔기 ", "중고거래 ")),
    # --- 부모님 131 ---
    ("부모님께 ", ("모친께 ", "엄마께 ", "댁 어른께 ")),
    ("부모님이 ", ("모친이 ", "엄마가 ", "댁 어른이 ")),
    ("부모님 ", ("모친 ", "엄마 ", "댁 어른 ", "부모 ")),
    # --- 회의 100 · 회식 55 · 회사 34 · 회원 21 ---
    ("회의 ", ("미팅 ", "업무 미팅 ", "회의 ")),
    ("회식 ", ("뒤풀이 ", "술자리 ", "회식 ")),
    ("회사 ", ("직장 ", "사무실 ", "회사 ")),
    ("회원 ", ("정회원 ", "멤버 ", "회원 ")),
    # --- 주문한 114 · 주차 58 · 주문 34 ---
    ("주문한 ", ("시킨 ", "구매한 ", "결제한 ", "주문한 ")),
    ("주차 위반 ", ("불법 주차 ", "불법 주정차 ", "주정차 위반 ")),
    ("주차 자리 ", ("차 자리 ", "댁 주차 자리 ")),
    ("주차장에서 ", ("공영 주차장에서 ", "야외 주차장에서 ")),
    ("주차장 ", ("공영 주차장 ", "야외 주차장 ")),
    ("주차 순찰 ", ("순찰 단속 ", "주차 단속 ")),
    ("주차 ", ("불법 주차 ", "주차 ")),
    ("주문 ", ("구매 ", "결제 ", "주문 ")),
    # --- 지난 119 · 지하철 43/39 · 지연된 17 · 지나가는 10 ---
    ("지난 주말", ("저번 주말", "요전 주말", "얼마 전 주말")),
    ("지난 연락은", ("보낸 연락은", "먼저 보낸 연락은", "그간 보낸 연락은")),
    ("지난번 ", ("저번 ", "요전 ", "엊그제 ")),
    ("지난주 ", ("저번 주 ", "요전 주 ")),
    ("지난 ", ("저번 ", "요전 ", "지나간 ")),
    ("지연된 배송", ("늦어진 배송", "미뤄진 배송")),
    ("지나가는 사람에게 ", ("길 가는 사람에게 ", "행인에게 ")),
    # --- 어제 65 ---
    ("어제 ", ("전날 ", "간밤에 ", "어저께 ")),
    # --- 같은 113 ---
    ("같은 ", ("똑같은 ", "동일한 ", "같은 ")),
    # --- 요청하신 130 ---
    ("요청하신 ", ("부탁하신 ", "보내신 ", "문의하신 ")),
    # --- 발표 117 · 단짝 104 ---
    ("발표 ", ("브리핑 ", "프레젠테이션 ", "발표 ")),
    ("단짝 친구", ("소꿉친구", "죽마고우", "단짝 친구")),
    # --- 내일 142 · 택배 141 · 음식 107 · 야근 106 · 주유소 37 · 네, 141 ---
    ("내일 ", ("익일 ", "내일 ")),
    ("택배 ", ("소포 ", "택배 ")),
    ("음식 ", ("먹거리 ", "요리 ", "음식 ")),
    ("야근 ", ("철야 ", "야근 ")),
    ("주유소 ", ("셀프 주유소 ", "주유소 ")),
    ("네, ", ("넵, ", "옙, ", "응, ", "네, ")),
)

# v1.5.8 TAIL_VARIANTS에 없던 14자 끝말(41종)에 대한 자연스러운 끝맺음 변주.
EXTRA_TAIL_VARIANTS_160: dict[str, tuple[str, ...]] = {
    "서마다 다를 수 있습니다.": ("서마다 다를 수 있어요.", "서마다 차이가 있습니다.", "서마다 다르답니다.", "서마다 다를 거예요.", "서마다 조금씩 다릅니다."),
    "절한 안내를 부탁드립니다.": ("절한 안내 부탁드립니다.", "절한 안내를 요청드립니다.", "절한 설명을 부탁드립니다.", "절하게 안내해 주시기 바랍니다.", "절한 안내를 기다리겠습니다.", "절히 안내해 주세요."),
    "후 다시 말씀드리겠습니다.": ("후 다시 말씀드릴게요.", "후 다시 안내드리겠습니다.", "후 다시 알려드리겠습니다.", "후 정리해서 말씀드리겠습니다.", "후에 다시 말씀드리겠습니다."),
    "무에 참고하시기 바랍니다.": ("무에 참고해 주시기 바랍니다.", "무에 참고하시길 바랍니다.", "무에 참고해 주세요.", "무에 도움이 되시길 바랍니다.", "무에 참고 부탁드립니다."),
    "하여 확인을 부탁드립니다.": ("하여 확인 부탁드립니다.", "하여 확인해 주시기 바랍니다.", "하여 확인해 주세요.", "하여 확인을 요청드립니다.", "하여 확인 부탁드려요."),
    "세한 답변을 부탁드립니다.": ("세한 답변 부탁드립니다.", "세한 답변을 요청드립니다.", "세한 설명을 부탁드립니다.", "세히 알려 주시기 바랍니다.", "세한 답변을 기다리겠습니다."),
    " 고마운 마음을 전합니다.": (" 감사한 마음을 전합니다.", " 고마운 마음을 표합니다.", " 진심으로 감사드립니다.", " 감사의 마음을 전합니다.", " 고마움을 전합니다."),
    "하여 전달드리고자 합니다.": ("하여 전달드리겠습니다.", "하여 전달하고자 합니다.", "하여 알려드리고자 합니다.", "하여 전해드리고자 합니다.", "하여 전달드립니다.", "하여 보고드리고자 합니다."),
    " 나오면 알려드리겠습니다.": (" 나오면 알려드릴게요.", " 나오면 안내드리겠습니다.", " 나오면 다시 말씀드리겠습니다.", " 나오면 연락드리겠습니다.", " 나오는 대로 알려드리겠습니다."),
    "다. 자료를 공유드립니다.": ("다. 자료를 공유합니다.", "다. 자료를 전달드립니다.", "다. 자료를 보내드립니다.", "다. 자료를 함께 공유드립니다.", "다. 자료를 올려 드립니다."),
    "는 것이 가장 정확합니다.": ("는 것이 가장 확실합니다.", "는 것이 정확합니다.", "는 게 가장 정확합니다.", "는 것이 가장 빠릅니다.", "는 것이 가장 좋습니다."),
    " 별도 확인이 필요합니다.": (" 별도 확인이 필요해 보입니다.", " 별도 확인이 필요해요.", " 따로 확인이 필요합니다.", " 별도 확인이 요구됩니다.", " 추가 확인이 필요합니다."),
    " 접수되어 확인 중입니다.": (" 접수되어 확인하고 있습니다.", " 접수돼 확인 중입니다.", " 접수되어 검토 중입니다.", " 접수되어 확인 중에 있습니다.", " 접수되어 살펴보고 있습니다."),
    "지를 먼저 확인해 주세요.": ("지를 먼저 확인해 주시기 바랍니다.", "지를 먼저 확인 부탁드립니다.", "지를 우선 확인해 주세요.", "지를 먼저 봐 주세요.", "지를 먼저 확인해 보세요."),
    "정리하는 것이 가능합니다.": ("정리할 수 있습니다.", "정리해 드릴 수 있습니다.", "정리하는 게 가능합니다.", "정리해 볼 수 있습니다.", "정리할 수 있어요."),
    "너른 양해를 부탁드립니다.": ("너른 양해 부탁드립니다.", "많은 양해를 부탁드립니다.", "깊은 양해를 부탁드립니다.", "양해를 부탁드립니다.", "너그러운 양해를 부탁드립니다.", "넓은 양해를 부탁드립니다."),
    "를 알려 주시기 바랍니다.": ("를 알려 주세요.", "를 알려 주십시오.", "를 안내해 주시기 바랍니다.", "를 알려 주시길 바랍니다.", "를 알려 주시면 감사하겠습니다.", "를 말씀해 주시기 바랍니다."),
    "로 하고 있는 상태입니다.": ("로 보고 있는 상태입니다.", "로 확인하고 있는 상태입니다.", "로 파악하고 있습니다.", "로 하고 있습니다.", "로 판단하고 있는 상태입니다."),
    "는 대로 회신드리겠습니다.": ("는 대로 회신드릴게요.", "는 대로 답변드리겠습니다.", "는 대로 알려드리겠습니다.", "는 대로 연락드리겠습니다.", "는 대로 다시 말씀드리겠습니다."),
    "까 대충 넘어가도 될 듯?": ("까 그냥 넘어가도 될 듯?", "까 대충 넘어가도 될 것 같아.", "까 넘어가도 될 듯?", "까 대충 정리해도 될 듯?", "까 적당히 넘어가도 될 듯?"),
    " 가지 확인이 필요합니다.": (" 가지 확인이 필요해 보입니다.", " 가지 확인이 필요해요.", " 가지 확인이 요구됩니다.", " 가지를 확인해야 합니다.", " 가지 확인이 필요할 듯합니다."),
    "해 확인하실 수 있습니다.": ("해 확인하실 수 있어요.", "에서 확인하실 수 있습니다.", "해 확인해 보실 수 있습니다.", "해 확인하실 수 있답니다.", "해 확인하실 수 있을 거예요."),
    "신 주시면 감사하겠습니다.": ("신 주시면 고맙겠습니다.", "신 주시면 감사드리겠습니다.", "신다면 감사하겠습니다.", "신 주시면 정말 감사하겠습니다.", "신 주시면 좋겠습니다."),
    "답변하는 것이 가능합니다.": ("답변드리는 것이 가능합니다.", "답변할 수 있습니다.", "답변해 드릴 수 있습니다.", "답변하는 게 가능합니다.", "답변할 수 있어요."),
    "수 있는 정보가 없습니다.": ("수 있는 정보가 없어요.", "수 있는 자료가 없습니다.", "수 있는 정보가 부족합니다.", "수 있는 정보가 없답니다.", "수 있는 내용이 없습니다."),
    "냥 안내문 읽어 드릴게요.": ("냥 안내문 읽어 드릴께요.", "냥 안내문만 읽어 드릴게요.", "냥 안내문을 읽어 드릴게요.", "냥 안내문 드릴게요.", "냥 안내문을 불러 드릴게요."),
    "당 부서에 확인해 보세요.": ("당 부서에 문의해 보세요.", "당 부서에 확인해 주세요.", "당 부서에 물어보세요.", "당 부서에서 확인할 수 있습니다.", "당 부서에 확인 부탁드립니다."),
    "의하시는 것이 가능합니다.": ("의하실 수 있습니다.", "의하시는 게 가능합니다.", "의해 주실 수 있습니다.", "의하실 수 있어요.", "의하시면 됩니다."),
    "담당자에게 요청해 주세요.": ("담당자에게 문의해 주세요.", "담당자에게 말씀해 주세요.", "담당자에게 알려 주세요.", "담당자에게 연락해 주세요.", "담당자에게 전달해 주세요."),
    "정리해서 답변드리겠습니다.": ("정리해 답변드리겠습니다.", "정리해서 안내드리겠습니다.", "정리해서 말씀드리겠습니다.", "정리하여 답변드리겠습니다.", "정리해서 알려드리겠습니다."),
    " 규정부터 확인해 주세요.": (" 규정부터 확인해 보세요.", " 규정부터 살펴봐 주세요.", " 규정을 먼저 확인해 주세요.", " 규정부터 확인 부탁드립니다.", " 규정부터 확인해 주시기 바랍니다."),
    "가 되면 연락드리겠습니다.": ("가 되면 연락드릴게요.", "가 되면 연락드립니다.", "가 되면 알려드리겠습니다.", "가 되면 다시 연락드리겠습니다.", "가 되는 대로 연락드리겠습니다."),
    " 안내만 드릴 수 있어요.": (" 안내만 드릴 수 있습니다.", " 안내 정도만 드릴 수 있어요.", " 안내만 가능해요.", " 안내만 해 드릴 수 있어요.", " 안내만 드려요."),
    "간 확인은 할 수 없어요.": ("간 확인은 할 수 없습니다.", "간 확인은 어려워요.", "간 확인은 할 수 없답니다.", "간 확인은 못 해요.", "간 확인은 불가능해요."),
    "확인 후 답변드리겠습니다.": ("확인 후 답변드릴게요.", "확인하고 답변드리겠습니다.", "확인 후 안내드리겠습니다.", "확인한 뒤 답변드리겠습니다.", "확인 후 말씀드리겠습니다."),
    "은 나중에 다시 얘기하자~": ("은 나중에 다시 이야기하자~", "은 다음에 다시 얘기하자~", "은 나중에 얘기하자~", "은 나중에 다시 얘기해~", "은 다음에 이야기하자~"),
    " 참고해 주시기 바랍니다.": (" 참고하시기 바랍니다.", " 참고해 주세요.", " 참고 부탁드립니다.", " 참고해 주십시오.", " 참고해 보시기 바랍니다."),
    " 접수해 주시기 바랍니다.": (" 접수해 주세요.", " 접수 부탁드립니다.", " 접수해 주십시오.", " 접수해 주시길 바랍니다.", " 접수해 보시기 바랍니다."),
    "음을 알려드리는 바입니다.": ("음을 알려드립니다.", "음을 전달드리는 바입니다.", "음을 보고드리는 바입니다.", "음을 확인해 드리는 바입니다.", "음을 공유드리는 바입니다."),
    "니다. 양해 부탁드립니다.": ("니다. 양해를 부탁드립니다.", "니다. 너른 양해 부탁드립니다.", "니다. 양해 부탁드려요.", "니다. 넓은 양해를 부탁드립니다.", "니다. 양해해 주시기 바랍니다."),
    "별도의 절차가 필요합니다.": ("별도의 절차가 필요해요.", "별도의 과정이 필요합니다.", "명확한 절차가 필요합니다.", "별도 절차가 필요합니다.", "별도의 절차가 요구됩니다."),
    "변이 제한될 수 있습니다.": ("변이 제한될 수 있어요.", "변이 어려울 수 있습니다.", "변이 제한됩니다.", "변이 제한될 수 있답니다.", "변이 제한될 우려가 있습니다."),
}


def all_tail_variants() -> dict[str, tuple[str, ...]]:
    merged: dict[str, tuple[str, ...]] = dict(_M159.all_tail_variants())
    for t, vs in EXTRA_TAIL_VARIANTS_160.items():
        if t in merged:
            merged[t] = tuple(dict.fromkeys(merged[t] + vs))
        else:
            merged[t] = vs
    return merged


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


def _tail_ok(cand: str, fn: str, tail_global: collections.Counter, tail_file: dict[str, collections.Counter], cap: int) -> bool:
    if len(cand) < 14:
        return True
    t = cand[-14:]
    return tail_global[t] < cap and tail_file[fn][t] < TAIL_CAP_PER_FILE


def _bump_tail(cand: str, fn: str, tail_global: collections.Counter, tail_file: dict[str, collections.Counter], delta: int) -> None:
    if len(cand) >= 14:
        tail_global[cand[-14:]] += delta
        tail_file[fn][cand[-14:]] += delta


def migrate_data(data_dir: Path = DATA_DIR, apply: bool = False) -> dict[str, Any]:
    report: dict[str, int] = {
        "opening_rebalanced": 0,
        "opening_skipped": 0,
        "tail_rebalanced": 0,
        "tail_skipped": 0,
        "records_changed": 0,
        "data_files_changed": 0,
    }
    tail_variants = all_tail_variants()
    used_avoids: set[str] = set()
    files: list[tuple[Path, list[dict[str, Any]]]] = []
    for path in _iter_data_files(data_dir):
        recs = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
        files.append((path, recs))
        for rec in recs:
            for a in rec.get("avoid_examples") or []:
                if isinstance(a, str):
                    used_avoids.add(a)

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

    changed_records: set[tuple[str, str]] = set()

    _before = 0
    for _round in range(8):

        # --- 1) 선두 구 변주: 무거운 첫 어절/첫 글자 분산 ---
        for path, recs in files:
            fn = path.name
            if fn == REFUSAL_FILE:
                continue  # AI 회귀/탈캐릭터 대조 표지 보존 파일은 건드리지 않는다(v1.3.0 규칙 11a)
            for rec in recs:
                examples = rec.get("avoid_examples")
                if not isinstance(examples, list) or not examples:
                    continue
                golds = _gold_texts(rec)
                rid = str(rec.get("id"))
                for i, ex in enumerate(examples):
                    if not isinstance(ex, str) or not ex.strip():
                        continue
                    if (rid, i) in PROTECTED_AVOID_160:
                        continue
                    for pref, variants in OPENING_RULES_160:
                        if not ex.startswith(pref) or len(ex) <= len(pref):
                            continue
                        rest = ex[len(pref):]
                        vstart = _hash_int("v160:" + ex) % len(variants)
                        chosen = None
                        for off in range(len(variants)):
                            v = variants[(vstart + off) % len(variants)]
                            cand = v + rest
                            if cand == ex:
                                chosen = ex
                                break  # 원형 유지 변주(해시 선택)
                            if cand in used_avoids:
                                continue
                            if golds and max(difflib.SequenceMatcher(None, cand, g).ratio() for g in golds) >= 0.9:
                                continue  # 0.9+ 근접쌍이 새로 생기지 않게 한다
                            if sk_file[fn][_V.normalize_avoid_skeleton(cand, rec)] >= 5:
                                continue
                            if not _tail_ok(cand, fn, tail_global, tail_file, TAIL_CAP):
                                continue
                            chosen = cand
                            break
                        if chosen is None:
                            report["opening_skipped"] += 1
                        elif chosen != ex:
                            used_avoids.discard(ex)
                            used_avoids.add(chosen)
                            _bump_tail(ex, fn, tail_global, tail_file, -1)
                            _bump_tail(chosen, fn, tail_global, tail_file, +1)
                            sk_file[fn][_V.normalize_avoid_skeleton(ex, rec)] -= 1
                            sk_file[fn][_V.normalize_avoid_skeleton(chosen, rec)] += 1
                            examples[i] = chosen
                            ex = chosen
                            changed_records.add((fn, rid))
                            report["opening_rebalanced"] += 1
                        break

        # --- 2) 14자 끝말 재분산: 36 초과 끝말을 변주로 나눠 36 이하로 낮춘다(수렴할 때까지 반복) ---
        for _pass in range(12):
            over = {t: c for t, c in tail_global.items() if c > TAIL_KEEP_TARGET and t in tail_variants}
            if not over:
                break
            candidates_by_tail: dict[str, list[tuple[int, str, str, int, Any]]] = collections.defaultdict(list)
            for path, recs in files:
                fn = path.name
                if fn == REFUSAL_FILE:
                    continue
                for rec in recs:
                    examples = rec.get("avoid_examples")
                    if not isinstance(examples, list):
                        continue
                    for i, ex in enumerate(examples):
                        if not isinstance(ex, str) or len(ex) < 14:
                            continue
                        if (str(rec.get("id")), i) in PROTECTED_AVOID_160:
                            continue
                        t = ex[-14:]
                        if t in over:
                            candidates_by_tail[t].append((_hash_int("v160t:" + ex), fn, str(rec.get("id")), i, rec))
            changed_this_pass = 0
            for t, cnt in over.items():
                need = cnt - TAIL_KEEP_TARGET
                cands = sorted(candidates_by_tail.get(t, []), key=lambda x: (x[0], x[2], x[3]))
                variants = tail_variants[t]
                for _h, fn, _rid, i, rec in cands[:max(0, need)]:
                    ex = rec["avoid_examples"][i]
                    if not isinstance(ex, str) or ex[-14:] != t:
                        continue  # 같은 패스에서 이미 바뀐 예시
                    base = ex[:-14]
                    golds = _gold_texts(rec)
                    chosen = None
                    vstart = _hash_int("v160v:" + ex) % len(variants)
                    for off in range(len(variants)):
                        v = variants[(vstart + off) % len(variants)]
                        cand = base + v
                        if cand == ex:
                            continue
                        if cand in used_avoids:
                            continue
                        if golds and max(difflib.SequenceMatcher(None, cand, g).ratio() for g in golds) >= 0.9:
                            continue
                        if sk_file[fn][_V.normalize_avoid_skeleton(cand, rec)] >= 5:
                            continue
                        if len(cand) >= 14 and tail_file[fn][cand[-14:]] >= TAIL_CAP_PER_FILE:
                            continue
                        if len(cand) >= 14 and tail_global[cand[-14:]] >= TAIL_CAP:
                            continue
                        chosen = cand
                        break
                    if chosen is None:
                        report["tail_skipped"] += 1
                        continue
                    used_avoids.discard(ex)
                    used_avoids.add(chosen)
                    _bump_tail(ex, fn, tail_global, tail_file, -1)
                    _bump_tail(chosen, fn, tail_global, tail_file, +1)
                    sk_file[fn][_V.normalize_avoid_skeleton(ex, rec)] -= 1
                    sk_file[fn][_V.normalize_avoid_skeleton(chosen, rec)] += 1
                    rec["avoid_examples"][i] = chosen
                    changed_records.add((fn, str(rec.get("id"))))
                    report["tail_rebalanced"] += 1
                    changed_this_pass += 1
            if changed_this_pass == 0:
                break

        if report["opening_rebalanced"] + report["tail_rebalanced"] == _before:
            break
        _before = report["opening_rebalanced"] + report["tail_rebalanced"]
    report["records_changed"] = len(changed_records)
    for path, recs in files:
        if path.name == REFUSAL_FILE:
            continue
        original = path.read_text(encoding="utf-8")
        new_text = "\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in recs) + "\n"
        if new_text != original:
            report["data_files_changed"] += 1
            if apply:
                path.write_text(new_text, encoding="utf-8")
    return report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="ko-maltu-db v1.6.0 Cycle 9 avoid 선두 변주 · 14자 끝말 재분산")
    ap.add_argument("--check", action="store_true", help="파일을 쓰지 않고 현황만 출력")
    ap.add_argument("--data-dir", default=str(DATA_DIR))
    args = ap.parse_args(argv)
    report = migrate_data(Path(args.data_dir), apply=not args.check)
    print(
        f"opening_rebalanced={report['opening_rebalanced']} opening_skipped={report['opening_skipped']} "
        f"tail_rebalanced={report['tail_rebalanced']} tail_skipped={report['tail_skipped']} "
        f"records_changed={report['records_changed']} data_files_changed={report['data_files_changed']}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
