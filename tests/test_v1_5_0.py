# -*- coding: utf-8 -*-
"""v1.5.2 테스트 — 최초 36개 전 스타일 108건 사람 검수 골든셋 반영 (human: 108 / synthetic_edited: 10,758).

검증 항목
1. 데이터: 10,866건·39파일·시트 100종 유지 · provenance human 108(rewrite 36 + generative 72) /
   synthetic_edited 10,758 / synthetic_raw 0 · 108건 전부 reviewed_by_native: true · 나머지는 필드 없음
2. 108건 = 36개 style × 3건(rewrite 1 + generative 2) · 원문 통과 94 + 직접 수정 14(정확한 최종 텍스트)
3. `scripts/migrate_v1_5_0.py`: 표 크기(14/94/108) · 현재 데이터 멱등(전부 0) · v1.4.4 스냅샷에 적용 시
   14건 수정 + 108건 승격 · 이전 마이그레이션(v1.2.0~v1.4.4) 멱등 유지
4. 검수 시트: `human_golden_candidates_styles_108.csv/.md` 108/108 approved=TRUE·edited 14·reviewer·
   review_notes·current_provenance=human·current_text=data text · `human_golden_quick30.csv/.md` 30/30
   approved=TRUE(수정 8) · 두 빌더 `--check` OK
5. 검증·산출물: validate 하드 오류 0(경고: email 61/311 · 18 한쪽만 · 232 both) · placeholders 0 ·
   eval_style 100.0% · leakage v1.5.2(7쌍·0.9630·91.97/79.64/19.49/9.89·0.95 2·0.90 18) ·
   release_diff v1.5.2(25개 변경·16개 동일·human 0→108) · dist DPO 분할 합산 SHA256 `ed1bc010…` ·
   SHA256SUMS 41개 · 아카이브 이동(v1.4.4) · 워크플로/BENCHMARK 무변경
6. 문서·버전 1.5.2 통일: README·README.en(completed: 108 human-reviewed golden records across all 36
   styles!)·CHANGELOG·CITATION.cff(2026-12-29)·dataset_card·docs·examples · `human: 108 / synthetic_edited: 10,758`
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
EVAL = ROOT / "eval"
DIST = ROOT / "dist"
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))

import apply_human_golden as AHG  # noqa: E402
import build_human_golden_candidates as BGC  # noqa: E402
import build_human_golden_quick30 as BQ  # noqa: E402
import eval_style as ES  # noqa: E402
import migrate_v1_2_0 as M120  # noqa: E402
import migrate_v1_3_1 as M131  # noqa: E402
import migrate_v1_4_0 as M140  # noqa: E402
import migrate_v1_4_1 as M141  # noqa: E402
import migrate_v1_4_2 as M142  # noqa: E402
import migrate_v1_4_3 as M143  # noqa: E402
import migrate_v1_4_4 as M144  # noqa: E402
import migrate_v1_5_0 as M  # noqa: E402
import validate as V  # noqa: E402

AUDIT_MD = EVAL / "archive" / "QUALITY_AUDIT_v1.5.0.md"  # v1.5.2에서 archive/로 이동
CAND_CSV = EVAL / "human_golden_candidates_styles_108.csv"
CAND_MD = EVAL / "human_golden_candidates_styles_108.md"
QUICK_CSV = EVAL / "human_golden_quick30.csv"
QUICK_MD = EVAL / "human_golden_quick30.md"
DPO_SHA256 = "560a99e5a07e57c77488665e0d5cb666f3e912202aed4d5b0be703bd60d4e5c3"  # v1.5.2 재빌드

EDITED_EXPECTED = {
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
    "p0100_boss_oldschool": "음식이 다 식어서 왔어? 이건 좀 아니지. 가게에 연락해라.",  # v1.5.2 역할 반전 교정
    "g0301_parttime_clerk": "죄송한데 약속을 삼십 분만 늦춰도 될까요?",
    "g3943_elder_grandma": "방금 송금했는데 입금됐는지 좀 확인해 주겠니?",  # v1.5.5 응대자 화법 교정(human·시트·골든 동기화)
}

QUICK30_ORDER = [
    "s0091_polite_warm", "g0455_polite_warm", "g0599_polite_warm",
    "s0138_polite_neutral", "g0178_polite_neutral", "g0685_polite_neutral",
    "s0161_formal_soft", "g0388_formal_soft", "g4216_formal_soft",
    "s0136_casual_friend", "g4493_casual_friend", "g0598_casual_friend",
    "s0109_casual_playful", "g4378_casual_playful", "g0282_casual_playful",
    "s0093_casual_blunt", "g4380_casual_blunt", "g3931_casual_blunt",
    "s0127_senior_blunt", "g1384_senior_blunt", "g4511_senior_blunt",
    "s0083_customer_support", "g4169_customer_support", "g4193_customer_support",
    "s0138_empathy_care", "g2822_empathy_care", "g0078_empathy_care",
    "s0035_chat_short", "g1034_chat_short", "g2277_chat_short",
]


def _load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return [dict(r) for r in csv.DictReader(f)]


_ALL_PAIRS: list[tuple[str, Path, dict]] | None = None
_INDEX: dict[str, tuple[Path, dict]] | None = None


def _all_pairs() -> list[tuple[str, Path, dict]]:
    global _ALL_PAIRS
    if _ALL_PAIRS is None:
        pairs: list[tuple[str, Path, dict]] = []
        for path in sorted(DATA.rglob("*.jsonl")):
            if "sheets" in path.parts or "human_regression" in path.parts:
                continue
            track = V.track_for_path(path, DATA)
            for rec in _load_jsonl(path):
                pairs.append((track, path, rec))
        _ALL_PAIRS = pairs
    return _ALL_PAIRS


def _index() -> dict[str, tuple[Path, dict]]:
    global _INDEX
    if _INDEX is None:
        _INDEX = {rec["id"]: (p, rec) for _t, p, rec in _all_pairs()}
    return _INDEX


def _git_show(spec: str) -> str | None:
    try:
        r = subprocess.run(["git", "show", spec], cwd=ROOT, capture_output=True, text=True, check=False)
    except Exception:
        return None
    return r.stdout if r.returncode == 0 else None


class HumanGoldenDataV150Tests(unittest.TestCase):
    def test_scale_and_provenance_distribution(self):
        pairs = _all_pairs()
        self.assertEqual(len(pairs), 10866)
        prov = Counter(rec.get("provenance") for _t, _p, rec in pairs)
        self.assertEqual(prov, Counter({"human": 108, "synthetic_edited": 10758}))
        self.assertEqual(prov.get("synthetic_raw", 0), 0)
        self.assertEqual(len(list(DATA.rglob("*.jsonl"))), 42)  # v1.5.2: 39 data + 2 sheets + 1 golden_108 회귀 스냅샷
        sheets = list((DATA / "sheets").glob("*.jsonl"))
        sheet_recs = [rec for p in sheets for rec in _load_jsonl(p)]
        self.assertEqual(len(sheet_recs), 100)
        self.assertTrue(all(rec.get("provenance") == "synthetic_edited" for rec in sheet_recs))
        self.assertEqual(sorted(p.name for p in (DATA / "human_regression").glob("*.jsonl")), ["golden_108_v1.5.1.jsonl"])  # v1.5.2: 검수 108건 골든 회귀 스냅샷 편입 (human_regression 쌍은 0건)

    def test_human_by_track_and_reviewed_by_native(self):
        human_tracks = Counter(_t for _t, _p, rec in _all_pairs() if rec.get("provenance") == "human")
        self.assertEqual(human_tracks, Counter({"rewrite": 36, "generative": 72}))
        reviewed = [rec for _t, _p, rec in _all_pairs() if rec.get("reviewed_by_native") is True]
        self.assertEqual(len(reviewed), 108)
        for rec in reviewed:
            self.assertEqual(rec.get("provenance"), "human", rec["id"])
        others = [rec for rec in reviewed]
        human_ids = {rec["id"] for rec in others}
        for _t, _p, rec in _all_pairs():
            if rec["id"] not in human_ids:
                self.assertNotIn("reviewed_by_native", rec, rec["id"])

    def test_108_records_are_36_styles_times_3(self):
        idx = _index()
        rows = _read_csv(CAND_CSV)
        self.assertEqual(len(rows), 108)
        self.assertEqual(len({r["record_id"] for r in rows}), 108)
        self.assertEqual(len({r["style"] for r in rows}), 36)
        by_style: dict[str, list[dict[str, str]]] = {}
        for r in rows:
            by_style.setdefault(r["style"], []).append(r)
        self.assertEqual(Counter(len(v) for v in by_style.values()), Counter({3: 36}))
        for style, sr in by_style.items():
            self.assertEqual(sum(1 for r in sr if r["track"] == "rewrite"), 1, style)
            self.assertEqual(sum(1 for r in sr if r["track"] == "generative"), 2, style)
        human_recs = [rec for _t, _p, rec in _all_pairs() if rec.get("provenance") == "human"]
        self.assertEqual({rec["id"] for rec in human_recs}, {r["record_id"] for r in rows})
        self.assertEqual({rec["style"] for rec in human_recs}, set(by_style))
        self.assertEqual(Counter(rec["style"] for rec in human_recs).most_common(1)[0][1], 3)
        # 채널 구성: spoken 42 · chat 40 · email 26
        self.assertEqual(Counter(rec["channel"] for rec in human_recs), Counter({"spoken": 42, "chat": 40, "email": 26}))
        # 25개 파일 (seed 6 · personas 5 · generative 14)
        files = {idx[rec["id"]][0] for rec in human_recs}
        self.assertEqual(len(files), 25)

    def test_edited_14_texts_exact_and_approved_untouched(self):
        idx = _index()
        edited_ids = {rid for rid in M.ALL_REVIEWED if rid in M.EDITED_TEXT}
        self.assertEqual(edited_ids, set(EDITED_EXPECTED))
        self.assertEqual(M.ALL_REVIEWED, set(EDITED_EXPECTED) | set(M.APPROVED_ONLY))
        for rid, expected in EDITED_EXPECTED.items():
            rec = idx[rid][1]
            self.assertEqual(rec["text"], expected, rid)
            self.assertEqual(rec["provenance"], "human", rid)
            self.assertIs(rec["reviewed_by_native"], True, rid)
        # 수정되지 않은 94건은 v1.4.4 원문 그대로 승격만 했다 (v1.5.2 역할 반전 교정 7건은 예외)
        v151_approved_fixed = {
            "g3113_historical_gentle", "g2184_boss_oldschool", "p0068_dialect_jeju", "p0068_elder_grandpa",
            "p0100_historical_scholar", "p0105_historical_king", "p0120_taxi_driver",
        }
        v152_approved_fixed = {"s0083_customer_support"}  # v1.5.2 잔여 역할 반전 교정
        for rid in M.APPROVED_ONLY:
            old_file = _git_show(f"v1.4.4:{idx[rid][0].relative_to(ROOT).as_posix()}")
            if old_file is None:
                self.skipTest("git v1.4.4 ref unavailable")
            old_text = next(json.loads(ln)["text"] for ln in old_file.splitlines() if json.loads(ln)["id"] == rid)
            if rid in v151_approved_fixed or rid in v152_approved_fixed:
                self.assertNotEqual(idx[rid][1]["text"], old_text, rid)  # v1.5.1·v1.5.2 역할 반전 교정
                continue
            self.assertEqual(idx[rid][1]["text"], old_text, rid)
            self.assertEqual(idx[rid][1]["provenance"], "human", rid)
            self.assertIs(idx[rid][1]["reviewed_by_native"], True, rid)

    def test_validate_has_no_hard_errors_and_expected_warnings(self):
        errors, pairs, files = V.validate_dataset(DATA)
        self.assertEqual(errors, [])
        self.assertEqual(files, 39)
        warnings = V.collect_validator_warnings(pairs)
        text = "\n".join(warnings)
        self.assertIn("61/311 email record(s) lack both", text)
        self.assertIn("18 have only one of the two", text)
        self.assertIn("232 have both", text)
        self.assertIn("0 formal-style", text)


class MigrateV150Tests(unittest.TestCase):
    def test_tables_sizes(self):
        self.assertEqual(len(M.EDITED_TEXT), 14)
        self.assertEqual(len(M.REVIEW_NOTES), 14)
        self.assertEqual(len(M.APPROVED_ONLY), 94)
        self.assertEqual(len(M.ALL_REVIEWED), 108)
        self.assertEqual(M.REVIEWER, "human_kimjaehyeon")
        self.assertEqual(set(M.EDITED_TEXT), set(EDITED_EXPECTED))

    def test_migration_is_idempotent_on_current_data(self):
        report = M.migrate(DATA, EVAL, apply=False)
        for key in ("text_edited", "promoted", "records_changed", "data_files_changed", "sheet_rows_changed", "files_changed"):
            self.assertEqual(report[key], 0, key)
        self.assertEqual(report["matched_ids"], 108)
        self.assertEqual(report["missing_ids"], [])
        self.assertEqual(report["approved_rows"], 108)
        self.assertEqual(report["edited_rows"], 14)
        self.assertEqual(report["quick30_approved"], 30)
        self.assertEqual(report["quick30_edited"], 8)

    def test_migration_applies_on_pre_v150_snapshot(self):
        # v1.4.4 시점의 data/ 전체를 임시 폴더에 복원해 마이그레이션을 적용한다.
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            proc = subprocess.run(["git", "archive", "v1.4.4", "data"], cwd=ROOT, capture_output=True)
            if proc.returncode != 0 or not proc.stdout:
                self.skipTest("git v1.4.4 ref unavailable")
            tar = subprocess.run(["tar", "-x", "-C", str(tmp)], input=proc.stdout, capture_output=True)
            self.assertEqual(tar.returncode, 0, tar.stderr)
            data_dir = tmp / "data"
            report = M.migrate_data(data_dir, apply=True)
            self.assertEqual(report["text_edited"], 14)
            self.assertEqual(report["promoted"], 108)
            self.assertEqual(report["records_changed"], 108)
            self.assertEqual(report["matched_ids"], 108)
            self.assertEqual(report["missing_ids"], [])
            # 적용 후 상태 확인
            idx = {}
            for path in sorted(data_dir.rglob("*.jsonl")):
                if "sheets" in path.parts or "human_regression" in path.parts:
                    continue
                for rec in _load_jsonl(path):
                    idx[rec["id"]] = rec
            self.assertEqual(Counter(r.get("provenance") for r in idx.values()), Counter({"human": 108, "synthetic_edited": 10758}))
            for rid, expected in EDITED_EXPECTED.items():
                self.assertEqual(idx[rid]["text"], expected, rid)
                self.assertIs(idx[rid]["reviewed_by_native"], True, rid)
            # 멱등 확인
            again = M.migrate_data(data_dir, apply=False)
            self.assertEqual(again["text_edited"], 0)
            self.assertEqual(again["promoted"], 0)
            self.assertEqual(again["records_changed"], 0)

    def test_review_rows_fill_and_idempotent(self):
        rows = _read_csv(CAND_CSV)
        blank = [dict(r) for r in rows]
        for r in blank:
            for col in ("approved", "edited_text", "reviewer", "review_notes"):
                r[col] = ""
            r["current_provenance"] = "synthetic_edited"
            r["current_reviewed_by_native"] = ""
            r["current_text"] = "이전 대사"
        changed = M.apply_review_to_rows(blank)
        self.assertEqual(changed, 108)
        self.assertEqual(sum(1 for r in blank if r["approved"] == "TRUE"), 108)
        self.assertEqual(sum(1 for r in blank if r["edited_text"]), 14)
        self.assertEqual({r["reviewer"] for r in blank}, {"human_kimjaehyeon"})
        self.assertEqual({r["current_provenance"] for r in blank}, {"human"})
        self.assertEqual({r["current_reviewed_by_native"] for r in blank}, {"true"})
        for r in blank:
            if r["record_id"] in EDITED_EXPECTED:
                self.assertEqual(r["edited_text"], EDITED_EXPECTED[r["record_id"]])
                self.assertEqual(r["current_text"], EDITED_EXPECTED[r["record_id"]])
        self.assertEqual(M.apply_review_to_rows(blank), 0)

    def test_previous_migrations_still_idempotent(self):
        r120 = M120.migrate(DATA, apply=False)
        self.assertEqual(r120["track_e_changed"], [])
        self.assertEqual(r120["avoid"]["replaced_total"], 0)
        for mod in (M131, M140, M141, M142, M143, M144):
            report = mod.migrate(DATA, apply=False)
            self.assertEqual(report["records_changed"], 0, mod.__name__)


class GoldenSheetsV150Tests(unittest.TestCase):
    def test_108_sheet_csv_reflects_review(self):
        idx = _index()
        rows = _read_csv(CAND_CSV)
        self.assertEqual(len(rows), 108)
        self.assertEqual(Counter(r["approved"] for r in rows), Counter({"TRUE": 108}))
        self.assertEqual(sum(1 for r in rows if r["edited_text"]), 14)
        self.assertEqual(sum(1 for r in rows if r["review_notes"]), 22)  # v1.5.2: 역할 반전 교정 노트 7 추가
        self.assertEqual(Counter(r["reviewer"] for r in rows), Counter({"human_kimjaehyeon": 108}))
        self.assertEqual(Counter(r["current_provenance"] for r in rows), Counter({"human": 108}))
        self.assertEqual(Counter(r["current_reviewed_by_native"] for r in rows), Counter({"true": 108}))
        for r in rows:
            rec = idx[r["record_id"]][1]
            self.assertEqual(r["current_text"], rec["text"], r["record_id"])
            if r["record_id"] in EDITED_EXPECTED:
                self.assertEqual(r["edited_text"], rec["text"], r["record_id"])
            else:
                self.assertEqual(r["edited_text"], "", r["record_id"])

    def test_108_sheet_md_and_builder(self):
        md = CAND_MD.read_text(encoding="utf-8")
        self.assertIn("36개 말투 × 3건 = 108건", md)
        self.assertIn("승인 108/108", md)
        self.assertIn("직접 수정 14", md)
        self.assertIn("`current_provenance: human` 108/108", md)
        self.assertEqual(md.count("### "), 108)
        self.assertEqual(md.count("- 검수: **승인 (직접 수정)**"), 14)
        self.assertEqual(md.count("- 검수: **승인 (원문 통과)**"), 94)
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            rc = BGC.main(["--check"])
        self.assertEqual(rc, 0)

    def test_quick30_csv_and_md_reflect_review(self):
        rows = _read_csv(QUICK_CSV)
        self.assertEqual([r["record_id"] for r in rows], QUICK30_ORDER)
        self.assertEqual(len(rows), 30)
        self.assertEqual(Counter(r["approved"] for r in rows), Counter({"TRUE": 30}))
        self.assertEqual(sum(1 for r in rows if r["edited_text"]), 8)
        self.assertEqual(Counter(r["reviewer"] for r in rows), Counter({"human_kimjaehyeon": 30}))
        self.assertEqual(Counter(r["current_provenance"] for r in rows), Counter({"human": 30}))
        md = QUICK_MD.read_text(encoding="utf-8")
        self.assertIn("핵심 말투 10종 × 3건 = 30건", md)
        self.assertIn("승인 30/30", md)
        self.assertEqual(md.count("### "), 30)
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            rc = BQ.main(["--check"])
        self.assertEqual(rc, 0)
        # 두 시트 모두 apply_human_golden.py 관점에서는 이미 반영 완료(already human)다
        with redirect_stdout(io.StringIO()):
            rc2 = AHG.main(["--input", str(CAND_CSV), "--dry-run", "--no-update-sha256"])
        self.assertEqual(rc2, 0)


class ValidationAndArtifactsV150Tests(unittest.TestCase):
    def test_eval_style_gold_fit_100(self):
        records = {}
        for _t, _p, rec in _all_pairs():
            if rec.get("style") in ES.STYLE_PATTERNS and isinstance(rec.get("text"), str):
                records[rec["id"]] = rec
        rewrite_ids = [rec["id"] for _t, _p, rec in _all_pairs() if rec.get("base_text") is not None]
        self.assertEqual(len(rewrite_ids), 5000)
        for rec in records.values():
            if rec.get("base_text") is not None:
                self.assertTrue(ES.style_matches(rec["style"], rec["text"]), rec["id"])
        # 사람이 수정한 3건의 골드 문장도 패턴에 맞는다
        idx = _index()
        for rid in ("p0100_boss_oldschool", "s0109_casual_playful", "s0138_empathy_care"):
            self.assertTrue(ES.style_matches(idx[rid][1]["style"], idx[rid][1]["text"]), rid)

    def test_eval_placeholders_scan_all_zero_errors(self):
        res = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "eval_placeholders.py"), "--scan-all"],
            cwd=ROOT, capture_output=True, text=True,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("오류 텍스트 수: **0건**", res.stdout)
        self.assertIn("10,966건", res.stdout)

    def test_leakage_report_v150(self):
        r = json.loads((EVAL / "leakage_report_v1.json").read_text(encoding="utf-8"))
        self.assertEqual(r["threshold"], 0.92)
        self.assertEqual(r["sheets"]["flagged_count"], 0)
        self.assertEqual(r["sft"]["flagged_count"], 7)
        self.assertEqual(r["sft"]["classification_summary"]["parallel_style_variation"]["count"], 7)
        self.assertEqual(r["sft"]["classification_summary"]["punctuation_only_repetition"]["count"], 0)
        self.assertEqual(r["sft"]["classification_summary"]["near_duplicate_template_repetition"]["count"], 0)
        self.assertAlmostEqual(r["sft"]["max_similarity"], 0.9630, places=4)
        ng = r["sft"]["ngram_overlap"]
        self.assertEqual(ng["char_3"]["containment_pct"], 92.22)
        self.assertEqual(ng["char_4"]["containment_pct"], 80.45)
        self.assertEqual(ng["word_3"]["containment_pct"], 22.26)
        self.assertEqual(ng["word_4"]["containment_pct"], 11.99)
        md = (EVAL / "LEAKAGE_REPORT.md").read_text(encoding="utf-8")
        self.assertIn("# ko-maltu-db v1.5.5 Train vs Eval Unseen 누수 감사 리포트", md)
        self.assertIn("| `sft` | 8,882 | 1,858 | 0 | 92.22% | 80.45% | 22.26% | 11.99% | 0.9630 | 7 |", md)

    def test_release_diff_artifact_v144_to_v150(self):
        md_path = EVAL / "archive" / "release_diff_v1.5.0.md"  # v1.5.2에서 archive/로 이동
        json_path = EVAL / "archive" / "release_diff_v1.5.0.json"  # v1.5.2에서 archive/로 이동
        self.assertTrue(md_path.exists())
        self.assertTrue(json_path.exists())
        d = json.loads(json_path.read_text(encoding="utf-8"))
        self.assertEqual(d["from_label"], "v1.4.4")
        self.assertEqual(d["to_label"], "v1.5.0")
        self.assertEqual(d["total"], {"prev": 10866, "cur": 10866, "delta": 0})
        self.assertEqual(d["files"]["added"], [])
        self.assertEqual(d["files"]["removed"], [])
        self.assertEqual(len(d["files"]["changed"]), 25)
        self.assertEqual(len(d["files"]["unchanged"]), 16)
        prov = {row["key"]: row for row in d["distributions"]["provenance"]["rows"]}
        self.assertEqual(prov["human"], {"key": "human", "prev": 0, "cur": 108, "delta": 108})
        self.assertEqual(prov["synthetic_edited"], {"key": "synthetic_edited", "prev": 10866, "cur": 10758, "delta": -108})
        md = md_path.read_text(encoding="utf-8")
        self.assertIn("v1.4.4 → v1.5.0", md)
        self.assertIn("변경 **25**", md)

    def test_audit_report_v150(self):
        text = AUDIT_MD.read_text(encoding="utf-8")
        for needle in (
            "v1.4.4 → v1.5.0",
            "108/108",
            "human: 108 / synthetic_edited: 10,758",
            "94",
            "14",
            "ed1bc010",
            "MATCH: True",
            "79.64",
            "19.49",
            "9.89",
            "reviewed_by_native",
        ):
            self.assertIn(needle, text, needle)

    def test_archive_moved_v144_artifacts(self):
        for name in ("QUALITY_AUDIT_v1.4.4.md", "release_diff_v1.4.4.md", "release_diff_v1.4.4.json"):
            self.assertTrue((EVAL / "archive" / name).exists(), name)
            self.assertFalse((EVAL / name).exists(), name)
        self.assertTrue((EVAL / "QUALITY_AUDIT_v1.5.5.md").exists())
        arc = (EVAL / "archive" / "README.md").read_text(encoding="utf-8")
        self.assertIn("QUALITY_AUDIT_v1.5.3.md", arc)
        self.assertIn("release_diff_v1.5.3.md", arc)
        self.assertIn("QUALITY_AUDIT_v1.4.4.md", arc)
        self.assertIn("release_diff_v1.4.4.md", arc)

    def test_sha256sums_match_data(self):
        lines = (DATA / "SHA256SUMS").read_text(encoding="utf-8").strip().splitlines()
        self.assertEqual(len(lines), 41)
        for line in lines:
            digest, rel = line.split(maxsplit=1)
            self.assertEqual(hashlib.sha256((ROOT / rel).read_bytes()).hexdigest(), digest, rel)

    def test_real_dpo_split_matches_when_dist_present(self):
        import split_jsonl as SP

        src = DIST / "dpo_train_balanced.jsonl"
        parts = SP.part_paths(src)
        if not src.exists() or not parts:
            self.skipTest("dist/dpo_train_balanced*.jsonl not built in this checkout")
        info = SP.verify_parts(src, parts)
        self.assertTrue(info["match"])
        self.assertEqual(len(parts), 3)
        counts = [sum(1 for ln in p.read_bytes().splitlines() if ln.strip()) for p in parts]
        self.assertEqual(counts, [8087, 7970, 7637])  # v1.5.2
        self.assertEqual(info["source_sha256"], DPO_SHA256)
        self.assertEqual(info["merged_sha256"], DPO_SHA256)
        sizes = [p.stat().st_size for p in parts]
        self.assertEqual(sizes, [12582636, 12582877, 11607233])  # v1.5.2
        self.assertEqual(src.stat().st_size, 36772746)  # v1.5.2

    def test_workflow_and_benchmark_untouched(self):
        old_wf = _git_show("v1.4.4:.github/workflows/validate.yml")
        old_bench = _git_show("v1.4.4:eval/BENCHMARK.md")
        if old_wf is None or old_bench is None:
            self.skipTest("git v1.4.4 ref unavailable")
        self.assertEqual(old_wf, (ROOT / ".github" / "workflows" / "validate.yml").read_text(encoding="utf-8"))
        self.assertEqual(old_bench, (EVAL / "BENCHMARK.md").read_text(encoding="utf-8"))
        self.assertIn("TBD", (EVAL / "BENCHMARK.md").read_text(encoding="utf-8"))


class ReleaseV150Tests(unittest.TestCase):
    def test_version_bumped_to_1_5_0_everywhere(self):
        citation = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
        self.assertIn("version: 1.5.5", citation)
        self.assertIn("date-released: 2026-12-29", citation)
        self.assertIn("v1.5.0 is the first human-reviewed golden-set release", citation)
        self.assertEqual(citation.count("v1.5.0 is the first human-reviewed golden-set release"), 1)
        self.assertIn("human: 108 / synthetic_edited:\n  10,758", citation)
        self.assertIn('version = "1.5.5"', (ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        import ko_maltu

        self.assertEqual(ko_maltu.__version__, "1.5.5")
        import export_game_prompts as GP

        self.assertEqual(GP.DATA_VERSION, "v1.5.5")
        sample = json.loads((ROOT / "examples" / "game_prompts_sample.json").read_text(encoding="utf-8"))
        self.assertEqual(sample["data_version"], "v1.5.5")
        self.assertEqual(sample["prompt_count"], 12)
        regenerated = GP.generate_presets(
            split="all", sheet_ids=GP.SAMPLE_SHEET_IDS.split(","), examples_count=4, seed=42
        )
        self.assertEqual(sample, regenerated)

    def test_readme_and_english_readme(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for needle in (
            "v1.5.3",
            "version-v1.5.5-blue",
            "## 현재 규모 (v1.5.5)",
            "36개 전 스타일 108건 사람 검수 골든셋",
            "human: 108 / synthetic_edited: 10,758",
            "QUALITY_AUDIT_v1.5.5.md",
            "release_diff_v1.5.5.md",
            DPO_SHA256,
            "dpo_train_balanced.part1.jsonl",
            "cat dpo_train_balanced.part*.jsonl > dpo_train_balanced.jsonl",
        ):
            self.assertIn(needle, readme, needle)
        en = (ROOT / "README.en.md").read_text(encoding="utf-8")
        for needle in (
            "v1.5.3",
            "version-v1.5.5-blue",
            "## Current stats (v1.5.5)",
            "human golden review completed: 108 human-reviewed golden records across all 36 styles!",
            "human: 108 / synthetic_edited: 10,758",
            DPO_SHA256,
            "10,758",
        ):
            self.assertIn(needle, en, needle)
        self.assertNotIn("human golden review is in progress", en)
        self.assertNotIn("human golden review is currently in progress", en)

    def test_changelog_head_and_v150_section(self):
        changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        headings = [ln for ln in changelog.splitlines() if ln.startswith("## ")]
        self.assertTrue(headings[0].startswith("## v1.5.5"), headings[0])
        self.assertEqual(changelog.count("## v1.5.5 "), 1)
        self.assertEqual(changelog.count("## v1.4.4 "), 1)
        self.assertIn("최신 데이터 버전: **v1.5.5**", changelog)
        self.assertIn("human: 108 / synthetic_edited: 10,758", changelog)
        for needle in (
            "migrate_v1_5_0.py",
            "test_v1_5_0.py",
            "g0598_casual_friend",
            "g3943_elder_grandma",
            "ed1bc010",
            "human_kimjaehyeon",
        ):
            self.assertIn(needle, changelog, needle)

    def test_dataset_card_and_docs_v150(self):
        card = (ROOT / "dataset_card" / "README.md").read_text(encoding="utf-8")
        for needle in (
            "(v1.5.5,",
            "버전 `v1.5.5`",
            "version = {v1.5.5}",
            "## v1.5.0 최초 36개 전 스타일 108건 사람 검수 골든셋",
            "human: 108 / synthetic_edited: 10,758",
            DPO_SHA256,
            "## v1.4.4 방언 `region` 누락 보강",
        ):
            self.assertIn(needle, card, needle)
        self.assertEqual(card.count("## v1.5.5 "), 1)
        self.assertEqual(card.count("v1.5.0은 **최초 36개"), 1)
        ref = (ROOT / "docs" / "DATA_REFERENCE.md").read_text(encoding="utf-8")
        for needle in ("(v1.5.5)", "| `human` | **108** | 36 | 72 |", "human: 108 / synthetic_edited: 10,758", "QUALITY_AUDIT_v1.5.5.md"):
            self.assertIn(needle, ref, needle)
        tools = (ROOT / "docs" / "TOOLS.md").read_text(encoding="utf-8")
        for needle in ("(v1.5.5)", "migrate_v1_5_0.py", "test_v1_5_2.py", DPO_SHA256, "80.45%", "22.26%", "11.99%"):
            self.assertIn(needle, tools, needle)
        ex = (ROOT / "examples" / "README.md").read_text(encoding="utf-8")
        self.assertIn("data_version: v1.5.5", ex)
        guide = (EVAL / "HUMAN_GOLDEN_GUIDE.md").read_text(encoding="utf-8")
        self.assertIn("v1.5.0 검수 완료", guide)
        self.assertIn("migrate_v1_5_0.py", guide)
        nb = (ROOT / "examples" / "quickstart_colab.ipynb").read_text(encoding="utf-8")
        self.assertIn(DPO_SHA256, nb)
        self.assertNotIn("6b9863cabac5e6362d6026d3d597c7f50e72f674d02a64d7976ccd22aa04d370", nb)
        self.assertIn("v1.5.3", nb)


if __name__ == "__main__":
    unittest.main(verbosity=2)
