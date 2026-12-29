#!/usr/bin/env python3
"""ko-maltu-db v1.5.0 마이그레이션: 36개 전 스타일 108건 사람 검수 골든셋 반영.

김재현님(`human_kimjaehyeon`)이 `eval/human_golden_candidates_styles_108.csv`의 108건
(36개 style × 3건 = rewrite 1 + generative 2)을 직접 눈으로 검수해 확정한 결과를 반영한다.

- 원문 통과(`approved`) 94건: `text`는 그대로 두고 승격만 한다.
- 직접 수정(`edited`) 14건: `text`를 사람이 고친 `edited_text`로 교체한다.
- 108건 전부 `provenance: "human"`, `reviewed_by_native: true`로 승격한다.
  나머지 10,758건(시트 100종 포함)은 `provenance: "synthetic_edited"`를 유지한다.
- 레코드 수(10,866건)·데이터 JSONL 39개·캐릭터 시트 100종·행 추가/삭제는 없다.
- `eval/human_golden_candidates_styles_108.csv`·`.md`와 `eval/human_golden_quick30.csv`·`.md`에도
  108/108 `approved=TRUE`, `edited_text`(14건), `reviewer=human_kimjaehyeon`, `review_notes`,
  `current_provenance=human`, `current_reviewed_by_native=true`, 수정 반영 `current_text`를 기록한다.

사용:
    python3 scripts/migrate_v1_5_0.py --check   # 파일을 쓰지 않고 현황만 출력
    python3 scripts/migrate_v1_5_0.py           # 적용 (멱등: 이미 v1.5.0이면 무변경)
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
EVAL_DIR = ROOT / "eval"
SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import build_human_golden_candidates as BGC  # noqa: E402
import build_human_golden_quick30 as BQ  # noqa: E402

REVIEWER = "human_kimjaehyeon"

# ===========================================================================
# 사람이 직접 고친 14건 — edited_text (검수자: human_kimjaehyeon)
# ===========================================================================
EDITED_TEXT: dict[str, str] = {
    "s0091_polite_warm": "안녕하세요, 환불은 받았는데 금액이 조금 덜 들어와서요, 확인 부탁드려요.",
    "g0455_polite_warm": "시간 되실 때 제 발표 자료 한번 봐 주실 수 있을까요?",
    "g0685_polite_neutral": "아까 농담이 불편하셨다면 죄송해요.",
    "g0598_casual_friend": "안녕하세요, 담당자님. 좋은 제안 주셔서 고마워요. 다만 이번 건은 저희 쪽 사정으로 어려울 것 같아요. 양해 부탁 드려요.",
    "s0109_casual_playful": "저녁 배송 시간대 지정되나요?",
    "g0282_casual_playful": "안녕하세요, 담당자님! 이번에 함께 일하게 됐어요. 앞으로 편히 말걸어 주세요 ! 잘 부탁드려요!",
    "g4511_senior_blunt": "무슨 헛소리야. 할 일이나 해라.",
    "s0138_empathy_care": "회사 동료들과 함께 가고 싶은데, 다음 달 단체 체험 예약이 가능할까요?",
    "g2379_formal_deferential": "회신이 늦어진 점 깊이 사과드립니다. 검토 후 빠르게 회신드리겠습니다.",
    "g0862_dry_logical": "야근이 많아 피로가 누적된 상태 같아요. 충분히 쉬셔야 할 것 같아요.",
    "g2929_dry_logical": "안녕하세요. 주차장 요금 체계가 어떻게 되죠? 시간당 요금 및 일일 최대 요금 알려주세요.",
    "p0100_boss_oldschool": "음식이 다 식어서 왔어? 이건 좀 아니지. 가게에 연락해라.",
    "g0301_parttime_clerk": "죄송한데 약속을 삼십 분만 늦춰도 될까요?",
    "g3943_elder_grandma": "방금 송금했는데 입금됐는지 좀 확인해 주겠니?",
}

REVIEW_NOTES: dict[str, str] = {
    "s0091_polite_warm": "들어와서요. → 들어와서요,",
    "g0455_polite_warm": "도움이 필요해요. 삭제",
    "g0685_polite_neutral": "장난이 과했어요. 삭제",
    "g0598_casual_friend": "너그럽게 이해해 주세요. → 양해 부탁 드려요.",
    "s0109_casual_playful": "택배가 저녁 메뉴로 가고 싶어 해요 ㅋㅋ 삭제",
    "g0282_casual_playful": "앞으로 편하게 소통해요. → 앞으로 편히 말걸어 주세요 !",
    "g4511_senior_blunt": "헛소리냐 → 헛소리야",
    "s0138_empathy_care": "가고 싶은 마음이에요. → 가고 싶은데,",
    "g2379_formal_deferential": "답신 → 회신",
    "g0862_dry_logical": "자연스러운 구어체 수정 (오타 쉬셔얄→쉬셔야 할 교정)",
    "g2929_dry_logical": "자연스러운 문의형 수정",
    "p0100_boss_oldschool": "v1.5.1 역할 반전 수정: 배달 음식이 식어 항의하는 상황인데 상대에게 조언하는 말투로 뒤집혀 있어 고객 항의 화자 말투로 교정 (human_kimjaehyeon 승인 원문 유지 후 화자 방향만 수정)",  # v1.5.1 역할 반전 수정 사유
    "g0301_parttime_clerk": "아직 퇴근 전이에요. 삭제",
    "g3943_elder_grandma": "v1.5.5 응대자 화법 수정: 계좌이체 입금 확인을 부탁하는 상황인데 화자가 조언자·응대자 말투('~기다려 보렵')로 뒤집혀 있어 화자가 입금 확인을 부탁하는 말투로 교정 (human_kimjaehyeon 승인 원문 유지 후 화자 방향만 수정)",
}

# ===========================================================================
# 원문 그대로 통과한 94건
# ===========================================================================
APPROVED_ONLY: tuple[str, ...] = (
    "g0599_polite_warm",
    "s0138_polite_neutral",
    "g0178_polite_neutral",
    "s0161_formal_soft",
    "g0388_formal_soft",
    "g4216_formal_soft",
    "s0136_casual_friend",
    "g4493_casual_friend",
    "g4378_casual_playful",
    "s0093_casual_blunt",
    "g4380_casual_blunt",
    "g3931_casual_blunt",
    "s0127_senior_blunt",
    "g1384_senior_blunt",
    "s0083_customer_support",
    "g4169_customer_support",
    "g4193_customer_support",
    "g2822_empathy_care",
    "g0078_empathy_care",
    "s0035_chat_short",
    "g1034_chat_short",
    "g2277_chat_short",
    "g3891_formal_deferential",
    "s0158_formal_deferential",
    "s0144_dry_logical",
    "g0545_boss_oldschool",
    "g2184_boss_oldschool",
    "g0283_senior_warm",
    "g1615_senior_warm",
    "s0014_senior_warm",
    "g0288_casual_shy",
    "g1008_casual_shy",
    "s0064_casual_shy",
    "g0160_parttime_clerk",
    "p0033_parttime_clerk",
    "g0600_elder_grandma",
    "p0085_elder_grandma",
    "g0938_energetic_extrovert",
    "g4252_energetic_extrovert",
    "s0138_energetic_extrovert",
    "g1594_office_meme",
    "g2052_office_meme",
    "p0070_office_meme",
    "g0284_teen_casual",
    "g2437_teen_casual",
    "p0005_teen_casual",
    "g0063_chuuni_dramatic",
    "g0594_chuuni_dramatic",
    "p0018_chuuni_dramatic",
    "g0148_developer_slang",
    "g1268_developer_slang",
    "p0133_developer_slang",
    "g3376_dialect_chungcheong",
    "g4040_dialect_chungcheong",
    "p0120_dialect_chungcheong",
    "g0595_dialect_gangwon",
    "g4185_dialect_gangwon",
    "p0015_dialect_gangwon",
    "g4050_dialect_gyeongsang",
    "g4098_dialect_gyeongsang",
    "p0117_dialect_gyeongsang",
    "g3162_dialect_jeju",
    "g4036_dialect_jeju",
    "p0068_dialect_jeju",
    "g4021_dialect_jeolla",
    "g4075_dialect_jeolla",
    "p0021_dialect_jeolla",
    "g0070_elder_grandpa",
    "g3764_elder_grandpa",
    "p0068_elder_grandpa",
    "g0285_historical_gentle",
    "g3113_historical_gentle",
    "s0143_historical_gentle",
    "g0049_historical_king",
    "g1701_historical_king",
    "p0105_historical_king",
    "g0593_historical_scholar",
    "g2156_historical_scholar",
    "p0100_historical_scholar",
    "g0215_market_merchant",
    "g0287_market_merchant",
    "p0048_market_merchant",
    "g0588_robot_concise",
    "g2466_robot_concise",
    "s0138_robot_concise",
    "g0068_sports_caster",
    "g3382_sports_caster",
    "p0021_sports_caster",
    "g0135_taxi_driver",
    "g3802_taxi_driver",
    "p0120_taxi_driver",
    "g1033_witty_deadpan",
    "g4525_witty_deadpan",
    "s0127_witty_deadpan",
)

ALL_REVIEWED: frozenset[str] = frozenset(EDITED_TEXT) | frozenset(APPROVED_ONLY)

# v1.5.1: 사람 승인 108건 중 역할 반전 수정으로 text·review_notes가 바뀐 승인(원문 통과) 레코드
V151_REVIEW_NOTES: dict[str, str] = {
    "g3113_historical_gentle": "v1.5.1 역할 반전 수정: 이물질 항의 상황인데 사장님(식당) 사과 말투로 뒤집혀 있어 고객 항의·환불 요청 말투로 교정 (human_kimjaehyeon 승인 원문 유지 후 화자 방향만 수정)",
    "g2184_boss_oldschool": "v1.5.1 역할 반전 수정: 택배 부탁 상황인데 '내가 맡아 볼 테니'로 화자가 뒤집혀 있어 부탁하는 쪽 말투로 교정 (human_kimjaehyeon 승인 원문 유지 후 화자 방향만 수정)",
    "p0068_elder_grandpa": "v1.5.1 역할 반전 수정: 급한 서류 결재 부탁 상황인데 '결재는 내가 했으니 도장 가져가보게' 부장님 응대 말투로 뒤집혀 있어 부탁하는 화자 말투로 교정 (human_kimjaehyeon 승인 원문 유지 후 화자 방향만 수정)",
    "p0068_dialect_jeju": "v1.5.1 역할 반전 수정: 급한 서류 결재 부탁 상황인데 결재를 대신 말씀드리겠다는 응대 말투로 뒤집혀 있어 부탁하는 화자 말투로 교정 (human_kimjaehyeon 승인 원문 유지 후 화자 방향만 수정)",
    "p0100_historical_scholar": "v1.5.1 역할 반전 수정: 배달 음식이 식어 항의하는 상황인데 상대를 안타까워하는 말투로 뒤집혀 있어 고객 항의 화자 말투로 교정 (human_kimjaehyeon 승인 원문 유지 후 화자 방향만 수정)",
    "p0105_historical_king": "v1.5.1 역할 반전 수정: 미용실 펌 예약 문의 상황인데 예약을 명하는 말투로 뒤집혀 있어 예약을 묻는 화자 말투로 교정 (human_kimjaehyeon 승인 원문 유지 후 화자 방향만 수정)",
    "p0120_taxi_driver": "v1.5.1 역할 반전 수정: 가족 외식 제안 상황인데 택시 운전사 응대 말투여서 제안하는 화자 말투로 교정 (human_kimjaehyeon 승인 원문 유지 후 화자 방향만 수정) / v1.5.6 직업 템플릿 누수 수정: 가족 외식 제안 상황에 택시 승차 유도 문구('식당까지 모셔다 드릴게요. 목적지가 어디세요?')가 박혀 있어 상황에 맞는 외식 제안 말투로 교정 (human_kimjaehyeon 승인 원문 유지 후 직업 템플릿 문구만 제거)",
}


# v1.5.2: 사람 승인 108건 중 역할 반전 잔여 수정으로 text·review_notes가 바뀐 승인(원문 통과) 레코드
V152_REVIEW_NOTES: dict[str, str] = {
    "s0083_customer_support": "v1.5.2 역할 반전 수정: 무이자 할부를 묻는 고객 상황인데 직원 응대 말투('네, 이 제품은… 확인해 드릴게요')로 뒤집혀 있어 고객이 묻는 말투로 교정 (human_kimjaehyeon 승인 원문 유지 후 화자 방향만 수정)",
}


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _iter_data_files(data_dir: Path) -> list[Path]:
    out: list[Path] = []
    for path in sorted(data_dir.rglob("*.jsonl")):
        if "sheets" in path.parts or "human_regression" in path.parts:
            continue
        out.append(path)
    return out


def migrate_data(data_dir: Path = DATA_DIR, apply: bool = False) -> dict[str, Any]:
    """108건의 `text`(14건)와 `provenance`/`reviewed_by_native`(108건)를 반영한다."""
    report: dict[str, Any] = {
        "text_edited": 0,
        "promoted": 0,
        "records_changed": 0,
        "data_files_changed": 0,
        "matched_ids": 0,
    }
    seen: set[str] = set()
    for path in _iter_data_files(data_dir):
        original = path.read_text(encoding="utf-8")
        recs = [json.loads(line) for line in original.splitlines() if line.strip()]
        changed_any = False
        for i, rec in enumerate(recs):
            rid = rec.get("id")
            if not isinstance(rid, str) or rid not in ALL_REVIEWED:
                continue
            seen.add(rid)
            before = json.dumps(rec, ensure_ascii=False, sort_keys=True)
            target = EDITED_TEXT.get(rid)
            if target is not None and rec.get("text") != target:
                rec["text"] = target
                report["text_edited"] += 1
            meta_changed = False
            if rec.get("provenance") != "human":
                rec["provenance"] = "human"
                meta_changed = True
            if rec.get("reviewed_by_native") is not True:
                rec["reviewed_by_native"] = True
                meta_changed = True
            if meta_changed:
                report["promoted"] += 1
            after = json.dumps(rec, ensure_ascii=False, sort_keys=True)
            if before != after:
                recs[i] = rec
                changed_any = True
                report["records_changed"] += 1
        new_text = "\n".join(
            json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in recs
        ) + "\n"
        if new_text != original:
            report["data_files_changed"] += 1
            if apply:
                path.write_text(new_text, encoding="utf-8")
    report["matched_ids"] = len(seen)
    report["missing_ids"] = sorted(ALL_REVIEWED - seen)
    return report


def _read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = list(reader.fieldnames or [])
        rows = [dict(r) for r in reader]
    return fieldnames, rows


def _is_approved(value: Any) -> bool:
    return str(value or "").strip().lower() in {"true", "1", "yes", "y", "t", "승인", "approved", "ok"}


def apply_review_to_rows(rows: list[dict[str, str]]) -> int:
    """108건 시트 행에 검수 결과를 기록하고 바뀐 행 수를 돌려준다."""
    changed = 0
    for row in rows:
        rid = row.get("record_id", "")
        if rid not in ALL_REVIEWED:
            continue
        before = dict(row)
        if rid in EDITED_TEXT:
            row["edited_text"] = EDITED_TEXT[rid]
            row["current_text"] = EDITED_TEXT[rid]
            row["review_notes"] = REVIEW_NOTES[rid]
        else:
            row["edited_text"] = ""
            row["review_notes"] = V151_REVIEW_NOTES.get(rid) or V152_REVIEW_NOTES.get(rid, "")  # v1.5.1·v1.5.2 수정 사유 보존
        row["approved"] = "TRUE"
        row["reviewer"] = REVIEWER
        row["current_provenance"] = "human"
        row["current_reviewed_by_native"] = "true"
        if row != before:
            changed += 1
    return changed


def _sync_file(path: Path, text: str, apply: bool, encoding: str = "utf-8") -> bool:
    """파일 내용이 다르면 (apply일 때) 쓰고 True를 돌려준다."""
    current = path.read_text(encoding=encoding) if path.exists() else None
    if current == text:
        return False
    if apply:
        path.write_text(text, encoding=encoding)
    return True


def migrate_sheets(eval_dir: Path = EVAL_DIR, apply: bool = False) -> dict[str, Any]:
    """108건·quick30 CSV/MD에 검수 결과(approved·edited_text·reviewer·notes·provenance)를 반영."""
    c108_csv = eval_dir / "human_golden_candidates_styles_108.csv"
    c108_md = eval_dir / "human_golden_candidates_styles_108.md"
    q30_csv = eval_dir / "human_golden_quick30.csv"
    q30_md = eval_dir / "human_golden_quick30.md"

    fieldnames, rows = _read_csv(c108_csv)
    if fieldnames != BGC.SHEET_COLUMNS:
        raise SystemExit(f"unexpected 108-sheet columns: {fieldnames}")
    if len(rows) != 108 or {r["record_id"] for r in rows} != ALL_REVIEWED:
        raise SystemExit("108-sheet rows do not match the 108 reviewed record ids")

    report: dict[str, Any] = {
        "sheet_rows_changed": apply_review_to_rows(rows),
        "sheet_rows_total": len(rows),
        "approved_rows": sum(1 for r in rows if _is_approved(r.get("approved"))),
        "edited_rows": sum(1 for r in rows if r.get("edited_text")),
        "files_changed": 0,
    }

    csv108_text = BGC._csv_text(BGC.SHEET_COLUMNS, rows)
    md108_text = BGC.render_sheet_markdown(rows)
    if _sync_file(c108_csv, csv108_text, apply, encoding="utf-8"):
        report["files_changed"] += 1
    if _sync_file(c108_md, md108_text, apply, encoding="utf-8"):
        report["files_changed"] += 1

    qrows = BQ.select_rows(rows)
    qcsv_text = BQ.render_csv(qrows)
    qmd_text = BQ.render_md(qrows)
    # quick30 CSV는 원본 108 시트와 같이 UTF-8 BOM(utf-8-sig)으로 저장한다.
    if _sync_file(q30_csv, qcsv_text, apply, encoding="utf-8-sig"):
        report["files_changed"] += 1
    if _sync_file(q30_md, qmd_text, apply, encoding="utf-8"):
        report["files_changed"] += 1

    report["quick30_rows"] = len(qrows)
    report["quick30_approved"] = sum(1 for r in qrows if _is_approved(r.get("approved")))
    report["quick30_edited"] = sum(1 for r in qrows if r.get("edited_text"))
    return report


def migrate(
    data_dir: Path = DATA_DIR, eval_dir: Path = EVAL_DIR, apply: bool = False
) -> dict[str, Any]:
    report = migrate_data(data_dir, apply=apply)
    report.update(migrate_sheets(eval_dir, apply=apply))
    return report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="ko-maltu-db v1.5.0 108건 사람 검수 골든셋 반영")
    ap.add_argument("--check", action="store_true", help="파일을 쓰지 않고 현황만 출력")
    ap.add_argument("--data-dir", default=str(DATA_DIR), help="데이터 디렉터리(기본 data/)")
    ap.add_argument("--eval-dir", default=str(EVAL_DIR), help="eval 디렉터리(기본 eval/)")
    args = ap.parse_args(argv)
    report = migrate(Path(args.data_dir), Path(args.eval_dir), apply=not args.check)
    print(
        f"text_edited={report['text_edited']} promoted={report['promoted']} "
        f"records_changed={report['records_changed']} data_files_changed={report['data_files_changed']}"
    )
    print(
        f"matched_ids={report['matched_ids']} missing_ids={len(report['missing_ids'])} "
        f"sheet_rows_changed={report['sheet_rows_changed']} sheet_files_changed={report['files_changed']}"
    )
    print(
        f"reviewed={report['approved_rows']}/108 edited={report['edited_rows']} "
        f"quick30={report['quick30_approved']}/{report['quick30_rows']} (edited {report['quick30_edited']})"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
