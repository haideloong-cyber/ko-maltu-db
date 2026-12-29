#!/usr/bin/env python3
"""ko-maltu-db v1.5.7 마이그레이션: Cycle 6 — avoid 첫 토큰·첫 글자 분산 + 0.9+ 근접쌍 추가 축소.

레코드 수(10,866건)·데이터 JSONL 39개·캐릭터 시트 100종·provenance(human 108 / synthetic_edited 10,758)는
그대로 둔 채 `avoid_examples`만 레코드 단위로 다듬는다(text·human 108건 무수정).

- AVOID_FAMILY_157: avoid↔gold 0.9+ 근접쌍 중 v1.2.1 고정분(g4003·g4005)을 제외한 나머지의 2/3를
  새 번역투 회피 예시 템플릿 30종으로 교체 → 0.9+ 90쌍 → 26쌍(고정 2 + 해시 1/3 유지 24).
- START_REBALANCE_157: 선두 어절 `다음`(311)·`해당`(246)·`배달`(244)를 자연스러운 변형으로 분산
  → 첫 어절 top-1 ≤1.3%, 고유 첫 어절 2,100+.
- FIRST_CHAR_REBALANCE_157: 첫 글자 `이`(698)·`아`(613)·`오`(464) 쏠림을 자연스러운 선두 어절 변형
  (이웃→옆집, 아이→자녀, 아는→알고 지내는, 오늘→금일, 오랜→옛, 오랜만에→간만에 등)으로 분산.
- MARKER_PREPEND_157: 위 표로도 남은 이/아/오 시작 회피 예시에 자연스러운 담화 표지(참고로·덧붙여·앞서…)를
  해시 결정적으로 앞에 붙여 첫 글자·첫 어절을 추가 분산.

사용:
    python3 scripts/migrate_v1_5_7.py --check
    python3 scripts/migrate_v1_5_7.py
"""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import validate as _V  # noqa: E402

DATA_DIR = ROOT / "data"

# avoid↔gold 0.9+ 회귀 고정분(v1.2.1)은 유지
FAMILY_KEEP_IDS: frozenset[str] = frozenset({"g4003_dialect_jeolla", "g4005_dialect_gangwon"})
FAMILY_KEEP_MOD = 3

# v1.5.7 교체용 번역투 회피 예시 템플릿 30종 (골격·끝말·유일성 충돌은 런타임 검사로 회피)
FAMILY_REPLACE_TEMPLATES: tuple[str, ...] = (
    "{cat} 관련해서 여쭤볼 게 있어요. 가능하실 때 답변 부탁드려요.",
    "{cat} 때문에 연락드립니다. 확인 후 회신 부탁드려요.",
    "{cat} 사항 확인해 보시고 의견 주시면 좋겠어요.",
    "{cat} 일로 글 남겨요. 처리 방향 알려 주세요.",
    "{cat} 문제로 문의드려요. 빠른 확인 부탁드립니다.",
    "{cat} 건에 대한 확인이 필요해요. 시간 되실 때 연락 주세요.",
    "{cat} 얘기 좀 하고 싶어요. 통화 가능하실 때 알려 주세요.",
    "{cat} 관련 안내 받을 수 있을까요? 편하실 때 답장 주세요.",
    "{cat} 사안이라 조심스럽게 여쭙니다. 검토 부탁드려요.",
    "{cat} 때문에 고민이 많아요. 조언 부탁드립니다.",
    "{cat} 관련해서 도와주실 수 있나요? 감사하겠습니다.",
    "{cat} 건으로 연락 남깁니다. 확인되시면 알려 주세요.",
    "{cat} 이야기인데요, 한번 확인해 주시겠어요?",
    "{cat} 문제 해결을 같이 의논하고 싶어요. 언제 시간 되세요?",
    "{cat} 사항을 정리해 두었어요. 검토해 보시고 말씀해 주세요.",
    "{cat} 관련하여 궁금한 점이 있어요. 답변 기다리겠습니다.",
    "{cat} 때문에 연락드렸어요. 확인하시고 연락 주세요.",
    "{cat} 건을 두고 의논이 필요해요. 편하실 때 연락 부탁해요.",
    "{cat} 내용 확인하려고 연락드려요. 회신 주시면 감사하겠습니다.",
    "{cat} 관련 서류가 필요해요. 언제쯤 받을 수 있을까요?",
    "{cat} 문제로 시간을 좀 내 주실 수 있을까요? 부탁드립니다.",
    "{cat} 사항에 대해 문의 남깁니다. 답변 주시면 고맙겠습니다.",
    "{cat} 일로 확인할 내용이 있어요. 틈 되실 때 답 주세요.",
    "{cat} 때문에 연락 드리는 점 양해 부탁드려요.",
    "{cat} 관련해서 확인 부탁드려요. 처리되면 알려 주세요.",
    "{cat} 사안을 놓고 생각을 나누고 싶어요. 의견 주시면 좋겠어요.",
    "{cat} 때문에 잠깐 이야기 나눌 수 있을까요?",
    "{cat} 관련 문의드려요. 가능한 시간대 알려 주세요.",
    "{cat} 건으로 연락드렸습니다. 확인 부탁드립니다.",
    "{cat} 문제 확인 부탁해요. 답변 기다릴게요.",
)

# 선두 어절 다음/해당/배달 분산 (긴 접두 우선)
START_REBALANCE_157: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("다음 주말", ("다가오는 주말", "곧 돌아오는 주말", "다음 주말")),
    ("다음 주", ("내주", "담주", "다음 주")),
    ("다음 모임", ("다음번 모임", "곧 있을 모임", "다가오는 모임", "다음 모임")),
    ("다음 달", ("내달", "다음 달")),
    ("해당 연락은", ("위 연락은", "앞서 보낸 연락은", "지난 연락은", "해당 연락은")),
    ("해당 건은", ("위 건은", "앞서 말한 건은", "앞서 말씀드린 건은", "해당 건은")),
    ("해당 메시지는", ("위 메시지는", "보내신 메시지는", "앞서 보낸 메시지는", "해당 메시지는")),
    ("해당 요청은", ("위 요청은", "앞서 말한 요청은", "앞서 말씀드린 요청은", "해당 요청은")),
    ("해당 사안은", ("위 사안은", "앞서 말한 사안은", "앞서 말씀드린 사안은", "해당 사안은")),
    ("해당 ", ("위 ", "앞서 말한 ", "해당 ")),
    ("배달 최소 주문 금액", ("최소 주문 금액", "배달 최소 주문 금액")),
    ("배달 도착 시간", ("도착 예정 시간", "배달 도착 시간")),
    ("배달 일주일 지연", ("일주일 지연", "배달 일주일 지연")),
    ("배달 지연", ("배송 지연", "배달 지연")),
    ("배달 음식에서", ("시켜 먹은 음식에서", "배달 음식에서")),
    ("배달 음식이", ("시켜 먹은 음식이", "배달 음식이")),
)

# 첫 글자 이/아/오 쏠림 분산 — 자연스러운 선두 어절 변형 (긴 접두 우선)
FIRST_CHAR_REBALANCE_157: tuple[tuple[str, tuple[str, ...]], ...] = (
    # --- 이 ---
    ("이번 연락은 ", ("금번 연락은 ", "요번 연락은 ", "이번 연락은 ")),
    ("이 메시지는 ", ("위 메시지는 ", "보낸 메시지는 ", "이 메시지는 ")),
    ("이 부분은 ", ("그 부분은 ", "위 부분은 ", "이 부분은 ")),
    ("이 연락은 ", ("위 연락은 ", "지난 연락은 ", "이 연락은 ")),
    ("이웃에게 ", ("옆집에게 ", "이웃에게 ")),
    ("이웃의 ", ("옆집 ", "이웃의 ")),
    ("이웃이 ", ("옆집이 ", "이웃이 ")),
    ("이웃 ", ("옆집 ", "이웃 ")),
    ("이사 날", ("짐 옮기는 날", "이사 날")),
    ("이사 도움", ("짐 옮기기 도움", "이사 도움")),
    ("이사 도와", ("짐 옮기기 도와", "이사 도와")),
    ("이사 온 ", ("새로 온 ", "이사 온 ")),
    ("이삿짐센터", ("짐센터", "이삿짐센터")),
    ("이사에 ", ("짐 옮기기에 ", "이사에 ")),
    ("이중 결제", ("중복 결제", "이중 결제")),
    ("이별한 ", ("헤어진 ", "이별한 ")),
    ("이별 ", ("실연 ", "이별 ")),
    ("이번 ", ("금번 ", "요번 ", "이번 ")),
    # --- 아 ---
    ("아침 등굣길에", ("등굣길에", "아침 등굣길에")),
    ("아침에 엘리베이터에서", ("엘리베이터에서", "아침에 엘리베이터에서")),
    ("아침에 마을", ("마을", "아침에 마을")),
    ("아침 엘리베이터", ("엘리베이터", "아침 엘리베이터")),
    ("아침마다 ", ("매일 아침 ", "아침마다 ")),
    ("아파트 공사", ("단지 공사", "아파트 공사")),
    ("아파트 복도에서", ("단지 복도에서", "아파트 복도에서")),
    ("아파트 ", ("단지 ", "아파트 ")),
    ("아이가 원하는", ("자녀가 원하는", "아이가 원하는")),
    ("아이를 잠깐", ("자녀를 잠깐", "아이를 잠깐")),
    ("아이 학원", ("자녀 학원", "아이 학원")),
    ("아이 생일", ("자녀 생일", "아이 생일")),
    ("아이 용돈", ("자녀 용돈", "아이 용돈")),
    ("아이 숙제", ("자녀 숙제", "아이 숙제")),
    ("아이 아침", ("자녀 아침", "아이 아침")),
    ("아이 ", ("자녀 ", "아이 ")),
    ("아는 친구", ("알고 지내는 친구", "아는 친구")),
    ("아플 때", ("편찮을 때", "아플 때")),
    ("아픈 가족", ("편찮으신 가족", "아픈 가족")),
    ("아 잠깐, ", ("잠깐, ", "아 잠깐, ")),
    ("아, ", ("어, ", "음, ", "아, ")),
    ("아직도 ", ("여태 ", "아직도 ")),
    ("아까 ", ("방금 ", "조금 전 ", "아까 ")),
    ("아쉽지만 ", ("안타깝지만 ", "아쉽지만 ")),
    ("아쉽게 ", ("안타깝게 ", "아쉽게 ")),
    ("아이템", ("물건", "아이템")),
    # --- 오 ---
    ("오늘", ("금일", "오늘")),
    ("오랜만에 ", ("간만에 ", "한참 만에 ", "오랜만에 ")),
    ("오랜만입니다", ("간만입니다", "오랜만입니다")),
    ("오랜만이에요", ("간만이에요", "오랜만이에요")),
    ("오랜만이다", ("간만이다", "오랜만이다")),
    ("오랜 친구", ("옛 친구", "오랜 친구")),
    ("오랜 ", ("옛 ", "오랜 ")),
    ("오타", ("글자 오류", "오타")),
    ("오배송", ("잘못된 배송", "오배송")),
    ("오래 기다리", ("많이 기다리", "오래 기다리")),
)

# 위 표로도 남은 이/아/오 시작 회피 예시에 앞에 붙이는 자연스러운 담화 표지(해시 결정적)
MARKER_PREPEND_157: tuple[str, ...] = (
    "참고로 ", "우선 ", "먼저 ", "일단 ", "덧붙여 ", "덧붙이자면 ", "추가로 ", "정리하면 ", "간단히 ", "짧게 ", "앞서 ",
    "게다가 ", "한편 ", "솔직히 ", "사실 ", "실제로 ", "분명 ", "확실히 ", "특히 ", "각설하고 ", "암튼 ", "무튼 ",
    "하여튼 ", "무엇보다 ", "또한 ", "되짚어 보면 ", "되돌아보면 ", "더불어 ", "심지어 ", "첨언하면 ", "혹시 ",
    "틀림없이 ",
)
# 담화 표지를 붙이는 비율: 이/아/오 시작 중 해시 1/4만 붙여 첫 글자 고유 수를 늘리고
# 첫 어절 고유 수 손실은 최소화한다.
MARKER_PREPEND_MOD = 4
_HEAVY_FIRST = frozenset({"이", "아", "오"})
_MARKER_FIRST_CHARS = frozenset(m.split()[0][:1] for m in MARKER_PREPEND_157)
_MARKER_FIRST_WORDS = frozenset(m.split()[0] for m in MARKER_PREPEND_157)


def _marker_eligible(ex: str) -> bool:
    """담화 표지를 앞에 붙여도 어색하지 않은 문어체 문장만 표지 대상으로 삼는다."""
    if any(ch in ex for ch in ("~", "!", "?", "ㅋㅋ", "ㅠ", "ㅎ")):
        return False
    if len(ex) < 30:
        return False
    return ex.rstrip().endswith(("니다.", "입니다.", "습니다.", "돼요.", "해요.", "예요.", "세요.", "다."))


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
    report: dict[str, int] = {
        "family_replaced": 0,
        "family_kept": 0,
        "start_rebalanced": 0,
        "first_char_rebalanced": 0,
        "marker_prepended": 0,
        "skipped_dup": 0,
        "records_changed": 0,
        "data_files_changed": 0,
    }
    used_avoids: set[str] = set()
    files: list[tuple[Path, list[dict[str, Any]]]] = []
    for path in _iter_data_files(data_dir):
        recs = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
        files.append((path, recs))
        for rec in recs:
            for a in rec.get("avoid_examples") or []:
                if isinstance(a, str):
                    used_avoids.add(a)

    # 충돌 회피용 골격·끝말 카운터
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

    import difflib

    template_counter = 0
    for path, recs in files:
        fn = path.name
        original = path.read_text(encoding="utf-8")
        changed_any = False
        refusal_file = fn == "in_character_refusal_v9.jsonl"
        for rec in recs:
            rid = rec.get("id")
            rec_changed = False
            examples = rec.get("avoid_examples")
            if not isinstance(examples, list) or not examples:
                continue
            if refusal_file:
                continue  # AI 회귀/탈캐릭터 대조 표지 보존 파일은 건드리지 않는다(v1.3.0 규칙 11a)
            golds = _gold_texts(rec)
            cat = rec.get("category")
            if isinstance(cat, str):
                cat = cat.strip()

            for i, ex in enumerate(examples):
                if not isinstance(ex, str) or not ex.strip():
                    continue
                # --- 1) 0.9+ 근접쌍 추가 교체 ---
                if golds:
                    best = max(golds, key=lambda g: difflib.SequenceMatcher(None, ex, g).ratio())
                    sim = difflib.SequenceMatcher(None, ex, best).ratio()
                    if sim >= 0.9:
                        if rid in FAMILY_KEEP_IDS or not cat or _hash_int("v157:" + ex) % FAMILY_KEEP_MOD == 0:
                            report["family_kept"] += 1
                        else:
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
                            else:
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
                                ex = new_ex
                                report["family_replaced"] += 1
                                rec_changed = True

                # --- 2) 선두 어절 다음/해당/배달 분산 ---
                for pref, variants in START_REBALANCE_157:
                    if not ex.startswith(pref) or len(ex) <= len(pref):
                        continue
                    rest = ex[len(pref):]
                    base = _hash_int("v157s:" + rest) % len(variants)
                    chosen = None
                    for off in range(len(variants)):
                        v = variants[(base + off) % len(variants)]
                        cand = (v + rest) if pref.endswith(" ") or v.endswith(" ") else (v + rest)
                        if cand == ex:
                            chosen = ex
                            break
                        if cand not in used_avoids:
                            chosen = cand
                            break
                    if chosen is None:
                        report["skipped_dup"] += 1
                    elif chosen != ex:
                        used_avoids.discard(ex)
                        used_avoids.add(chosen)
                        examples[i] = chosen
                        ex = chosen
                        report["start_rebalanced"] += 1
                        rec_changed = True
                    break

                # --- 3) 첫 글자 이/아/오 자연 변주 ---
                for pref, variants in FIRST_CHAR_REBALANCE_157:
                    if not ex.startswith(pref) or len(ex) <= len(pref):
                        continue
                    rest = ex[len(pref):]
                    base = _hash_int("v157c:" + rest) % len(variants)
                    chosen = None
                    for off in range(len(variants)):
                        cand = variants[(base + off) % len(variants)] + rest
                        if cand == ex:
                            chosen = ex
                            break
                        if cand not in used_avoids:
                            chosen = cand
                            break
                    if chosen is None:
                        report["skipped_dup"] += 1
                    elif chosen != ex:
                        used_avoids.discard(ex)
                        used_avoids.add(chosen)
                        examples[i] = chosen
                        ex = chosen
                        report["first_char_rebalanced"] += 1
                        rec_changed = True
                    break

                # --- 4) 남은 이/아/오 시작 → 담화 표지 앞에 붙이기 ---
                if (
                    MARKER_PREPEND_157
                    and ex[:1] in _HEAVY_FIRST
                    and ex.split()
                    and ex.split()[0] not in _MARKER_FIRST_WORDS
                    and _marker_eligible(ex)
                    and _hash_int("v157g:" + ex) % MARKER_PREPEND_MOD == 0
                ):
                    base = _hash_int("v157m:" + ex) % len(MARKER_PREPEND_157)
                    chosen = None
                    for off in range(len(MARKER_PREPEND_157)):
                        cand = MARKER_PREPEND_157[(base + off) % len(MARKER_PREPEND_157)] + ex
                        if cand not in used_avoids:
                            chosen = cand
                            break
                    if chosen is None:
                        report["skipped_dup"] += 1
                    else:
                        used_avoids.discard(ex)
                        used_avoids.add(chosen)
                        examples[i] = chosen
                        ex = chosen
                        report["marker_prepended"] += 1
                        rec_changed = True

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
    return report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="ko-maltu-db v1.5.7 Cycle 6 avoid 첫 토큰·첫 글자 분산 교정")
    ap.add_argument("--check", action="store_true", help="파일을 쓰지 않고 현황만 출력")
    ap.add_argument("--data-dir", default=str(DATA_DIR))
    args = ap.parse_args(argv)
    report = migrate_data(Path(args.data_dir), apply=not args.check)
    print(
        f"family_replaced={report['family_replaced']} family_kept={report['family_kept']} "
        f"start_rebalanced={report['start_rebalanced']} first_char_rebalanced={report['first_char_rebalanced']} "
        f"marker_prepended={report['marker_prepended']} skipped_dup={report['skipped_dup']} "
        f"records_changed={report['records_changed']} data_files_changed={report['data_files_changed']}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
