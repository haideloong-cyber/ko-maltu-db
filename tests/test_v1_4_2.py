# -*- coding: utf-8 -*-
"""v1.4.2 테스트 — 어색한 웃음 꼬리 · 잔여 채널 불일치 · 비격식 이메일 · 누수 준중복 정비.

검증 항목
1. 쉼표 웃음 꼬리(`, 하하.`·`, 히히.`·`, 호호.`·`, 후후.`·`, 허허.`) 113→0건(단일 87 + 멀티턴 26턴)
2. 잔여 `situation`↔`channel` 불일치 38→0건(spoken→chat 14 · chat→spoken 24) · `spoken` 5,592 / `chat` 4,963 / `email` 311
3. 비격식 `email` 4건 정비: `both` 233 · `none` 61 · 한쪽만 17 · 격식 6말투 228/228 `both`
4. 누수 감사 임계치 0.92 이상 30→7쌍(전부 의도된 `parallel_style_variation`) · 최고 0.9630 · `LEAKAGE_REPORT.md` v1.4.2 표기
5. `scripts/migrate_v1_4_2.py` 멱등성·편집 표 크기 · `eval/archive/QUALITY_AUDIT_v1.4.2.md` · `release_diff_v1.4.2.*` · 버전 1.4.2 정합성
   · 10,866건 · `synthetic_edited` 100% · `human` 0건 · `.github/workflows/validate.yml`·`eval/BENCHMARK.md`(TBD) 무변경
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import subprocess
import sys
import unittest
from collections import Counter
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
EVAL = ROOT / "eval"
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))

import audit_leakage as AL  # noqa: E402
import migrate_v1_4_1 as M141  # noqa: E402
import migrate_v1_4_2 as M142  # noqa: E402
import validate as V  # noqa: E402

AUDIT_MD = EVAL / "archive" / "QUALITY_AUDIT_v1.4.2.md"
QUICK_CSV = EVAL / "human_golden_quick30.csv"
CAND_CSV = EVAL / "human_golden_candidates_styles_108.csv"

LAUGH_RE = re.compile(r"(?:,\s*(?:하하|후후|허허|호호|히히|헤헤|흐흐|쿡쿡|큭큭)\s*[.!?]|(?:하하|후후|허허|호호|히히|헤헤|흐흐|쿡쿡|큭큭)[.!?](?=\s))")
JAMO_RE = re.compile(r"[ㅋㅎㅠㅜ]+|ㅇㅋ|ㄹㅇ|ㄱㄱ")
SIT_CHAT_RE = re.compile(r"단톡|단체 ?(카톡|채팅|방)|카톡|채팅|문자|메시지로|메신저")
SIT_CHAT_EXCL_RE = re.compile(r"직접|만나|전화|통화|말로|구두|방문자")
CALL_RE = re.compile(r"전화(로|를|해|하|중|걸|받)|통화(로|중|해|하)|전화드려|전화한|전화했")
CALL_EXCL_RE = re.compile(r"문자|카톡|메신저|메일|이메일")
ELEV_RE = re.compile(r"엘리베이터")
REST_RE = re.compile(r"식당에서 (주문|결제|어떤 메뉴|메뉴를 추천)")


def _load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


_ALL_PAIRS: list[tuple[str, Path, dict]] | None = None
_INDEX: dict[str, dict] | None = None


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


def _index() -> dict[str, dict]:
    global _INDEX
    if _INDEX is None:
        _INDEX = {rec["id"]: rec for _t, _p, rec in _all_pairs() if isinstance(rec.get("id"), str)}
    return _INDEX


def _texts(rec: dict) -> list[str]:
    out: list[str] = []
    for field in ("text", "response"):
        if isinstance(rec.get(field), str):
            out.append(rec[field])
    for turn in rec.get("turns") or []:
        if isinstance(turn, dict) and isinstance(turn.get("text"), str):
            out.append(turn["text"])
    return out


def _email_status(rec: dict) -> str:
    st = V.email_channel_status(rec)
    assert st is not None
    g, c = st["has_greeting"], st["has_closing"]
    return "both" if g and c else "greeting_only" if g else "closing_only" if c else "none"


def _is_formal_email(rec: dict) -> bool:
    formal = set(V.EMAIL_FORMAL_STYLES)
    if rec.get("turns"):
        return all(t.get("style") in formal for t in rec["turns"])
    return rec.get("style") in formal


def _git_show(ref_path: str) -> str | None:
    try:
        proc = subprocess.run(
            ["git", "show", ref_path], cwd=str(ROOT), capture_output=True, text=True, timeout=30
        )
    except Exception:  # pragma: no cover
        return None
    if proc.returncode != 0:
        return None
    return proc.stdout


class MigrationTableV142Tests(unittest.TestCase):
    def test_migration_is_idempotent_on_current_data(self):
        report = M142.migrate(DATA, apply=False)
        for key in ("channel_chat", "channel_spoken", "text", "turn", "files_changed", "records_changed"):
            self.assertEqual(report[key], 0, key)

    def test_v141_migration_still_idempotent(self):
        report = M141.migrate(DATA, apply=False)
        self.assertEqual(report["records_changed"], 0)

    def test_edit_table_sizes(self):
        self.assertEqual(len(M142.CHANNEL_TO_CHAT_IDS), 14)
        self.assertEqual(len(M142.CHANNEL_TO_SPOKEN_IDS), 24)
        self.assertEqual(len(M142.LAUGH_TEXT_EDITS), 87)
        self.assertEqual(len(M142.LAUGH_TURN_EDITS), 26)
        self.assertEqual(len(M142.SPOKEN_JAMO_EDITS), 4)
        self.assertEqual(len(M142.EMAIL_TEXT_EDITS), 4)
        self.assertEqual(len(M142.LEAKAGE_TEXT_EDITS), 23)
        self.assertEqual(len(M142.LAUGH_TEXT_EDITS) + len(M142.LAUGH_TURN_EDITS), 113)


class LaughTailTests(unittest.TestCase):
    def test_zero_comma_laughter_tails(self):
        hits = []
        for _t, _p, rec in _all_pairs():
            for text in _texts(rec):
                if LAUGH_RE.search(text):
                    hits.append((rec["id"], text))
        self.assertEqual(hits, [], hits[:5])

    def test_representative_laugh_edits(self):
        idx = _index()
        self.assertEqual(
            idx["s0069_casual_playful"]["text"],
            "사장님, 이 텀블러 좀 깨끗하게 씻겨 주세요! 커피 향이 과하게 배어서 다른 음료 맛이 안 나요.",
        )  # v1.4.3 물결표 정리
        self.assertEqual(idx["g1290_casual_playful"]["text"], "오후에 세차 예약돼요? 차가 지금 진흙 목욕 중이라 좀 씻겨야 해요.")
        self.assertEqual(idx["m0402"]["turns"][1]["text"], "진짜 반가워요! 이 시간에 어디 가세요?")
        self.assertEqual(idx["m0407"]["turns"][1]["text"], "네, 안녕하세요. 오늘도 삼십 분은 기다려야 해요.")
        self.assertEqual(idx["m0519"]["turns"][0]["text"], "라면 하나 더 사 줘, 딱 하나만!")
        self.assertTrue(idx["p0026_office_meme"]["text"].endswith("퇴근길에 커피 한 잔 해요."))
        self.assertNotIn("하하", idx["m0976"]["turns"][2]["text"])
        self.assertEqual(idx["m0030"]["turns"][0]["text"], "우리 고양이 오늘 사람처럼 자는 거 봐. 완전 사람 자세야.")


class ChannelMismatchV142Tests(unittest.TestCase):
    def test_spoken_and_chat_situation_mismatches_zero(self):
        spoken_bad, chat_bad = [], []
        for _t, _p, rec in _all_pairs():
            sit = rec.get("situation", "") or ""
            ch = rec.get("channel")
            if ch == "spoken" and SIT_CHAT_RE.search(sit) and not SIT_CHAT_EXCL_RE.search(sit):
                spoken_bad.append(rec["id"])
            if ch == "chat" and ((CALL_RE.search(sit) and not CALL_EXCL_RE.search(sit)) or ELEV_RE.search(sit) or REST_RE.search(sit)):
                chat_bad.append(rec["id"])
        self.assertEqual(spoken_bad, [], spoken_bad[:5])
        self.assertEqual(chat_bad, [], chat_bad[:5])

    def test_channel_changes_and_distribution(self):
        idx = _index()
        for rid in M142.CHANNEL_TO_CHAT_IDS:
            self.assertEqual(idx[rid]["channel"], "chat", rid)
        for rid in M142.CHANNEL_TO_SPOKEN_IDS:
            self.assertEqual(idx[rid]["channel"], "spoken", rid)
        self.assertEqual(idx["g0265_parttime_clerk"]["channel"], "chat")
        self.assertEqual(idx["g1273_parttime_clerk"]["channel"], "chat")
        self.assertEqual(idx["g0202_casual_friend"]["channel"], "spoken")
        self.assertEqual(idx["m0301"]["channel"], "spoken")
        counts = Counter(rec.get("channel") for _t, _p, rec in _all_pairs())
        self.assertEqual(counts, Counter({"spoken": 5592, "chat": 4963, "email": 311}))

    def test_spoken_jamo_still_zero_and_rewrites(self):
        hits = []
        for _t, _p, rec in _all_pairs():
            if rec.get("channel") != "spoken":
                continue
            for text in _texts(rec):
                if JAMO_RE.search(text):
                    hits.append((rec["id"], text))
        self.assertEqual(hits, [], hits[:5])
        idx = _index()
        self.assertEqual(idx["g0202_casual_friend"]["text"], "어 형님, 안녕하세요! 아침부터 바쁘시네요.")
        self.assertEqual(idx["g0642_casual_playful"]["text"], "앗, 번호 잘못 눌렀어요! 죄송해요.")
        self.assertNotIn("ㅎㅎ", idx["g1522_office_meme"]["text"])
        self.assertNotIn("ㅠㅠ", idx["g0586_office_meme"]["text"])

    def test_ambiguous_both_channel_cases_kept(self):
        idx = _index()
        self.assertEqual(idx["g1017_historical_king"]["channel"], "spoken")
        self.assertEqual(idx["s0005_witty_deadpan"]["channel"], "spoken")
        self.assertEqual(idx["m0301"]["channel"], "spoken")


class EmailV142Tests(unittest.TestCase):
    def test_email_counts_and_formal_invariant(self):
        emails = [rec for _t, _p, rec in _all_pairs() if rec.get("channel") == "email"]
        self.assertEqual(len(emails), 311)
        counts = Counter(_email_status(rec) for rec in emails)
        self.assertEqual(counts, Counter({"both": 232, "none": 61, "closing_only": 9, "greeting_only": 9}))
        formal = [rec for rec in emails if _is_formal_email(rec)]
        self.assertEqual(len(formal), 228)
        self.assertEqual([rec["id"] for rec in formal if _email_status(rec) != "both"], [])

    def test_four_informal_emails_rewritten(self):
        idx = _index()
        # v1.4.2 초안을 v1.5.2 사람 검수가 다듬은 최종 문장
        self.assertEqual(
            idx["g0282_casual_playful"]["text"],
            "안녕하세요, 담당자님! 이번에 함께 일하게 됐어요. 앞으로 편히 말걸어 주세요 ! 잘 부탁드려요!",
        )
        self.assertEqual(
            idx["g0598_casual_friend"]["text"],
            "안녕하세요, 담당자님. 좋은 제안 주셔서 고마워요. 다만 이번 건은 저희 쪽 사정으로 어려울 것 같아요. 양해 부탁 드려요.",
        )
        self.assertNotIn("알려 줘라", idx["s0127_senior_blunt"]["text"])
        self.assertNotIn("알려 줘라", idx["s0138_senior_blunt"]["text"])
        self.assertIn("알려 다오", idx["s0127_senior_blunt"]["text"])
        self.assertEqual(_email_status(idx["g0598_casual_friend"]), "greeting_only")  # v1.5.2 사람 수정: 양해 부탁 드려요.
        self.assertEqual(_email_status(idx["s0127_senior_blunt"]), "greeting_only")
        self.assertEqual(_email_status(idx["s0138_senior_blunt"]), "greeting_only")

    def test_validator_warnings_summary(self):
        buf_out, buf_err = io.StringIO(), io.StringIO()
        with redirect_stdout(buf_out), redirect_stderr(buf_err):
            rc = V.main([])
        self.assertEqual(rc, 0)
        err = buf_err.getvalue()
        self.assertIn("email channel greeting/closing warning: 61/311 email record(s) lack both", err)
        self.assertIn("(0 formal-style)", err)
        self.assertIn("232 have both", err)
        self.assertIn("18 have only one of the two", err)
        self.assertNotIn("messenger jamo", err)
        self.assertIn("OK: 10866 records across 39 file(s)", buf_out.getvalue())


class LeakageV142Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = AL.build_report(DATA, threshold=AL.DEFAULT_THRESHOLD)

    def test_flagged_pairs_reduced_to_seven_parallel(self):
        r = self.report
        self.assertEqual(r["threshold"], 0.92)
        self.assertTrue(r["threshold_exceeded"])
        self.assertEqual(r["sheets"]["flagged_count"], 0)
        self.assertEqual(r["sft"]["flagged_count"], 7)
        self.assertEqual(r["sft"]["classification_summary"]["parallel_style_variation"]["count"], 7)
        self.assertEqual(r["sft"]["classification_summary"]["punctuation_only_repetition"]["count"], 0)
        self.assertEqual(r["sft"]["classification_summary"]["near_duplicate_template_repetition"]["count"], 0)
        self.assertEqual(r["sft"]["exact_overlap"]["count"], 0)
        for p in r["sft"]["flagged_pairs"]:
            self.assertEqual(p["category"], "parallel_style_variation", p["eval_id"])
            self.assertLess(p["similarity"], 0.97)
        self.assertAlmostEqual(r["sft"]["max_similarity"], 0.9630, places=4)
        self.assertEqual(r["sft"]["flagged_pairs"][0]["eval_id"], "s0136_casual_blunt@cs086")
        self.assertEqual(r["sft"]["flagged_pairs"][0]["train_id"], "s0136_senior_blunt@cs047")

    def test_thresholds_and_ngram_numbers(self):
        r = self.report
        self.assertEqual(AL.build_report(DATA, threshold=0.95)["sft"]["flagged_count"], 2)
        self.assertEqual(AL.build_report(DATA, threshold=0.90)["sft"]["flagged_count"], 18)  # v1.4.3: 19→18
        ng = r["sft"]["ngram_overlap"]
        self.assertEqual(ng["char_3"]["containment_pct"], 92.15)
        self.assertEqual(ng["char_4"]["containment_pct"], 80.27)  # v1.5.2
        self.assertEqual(ng["word_3"]["containment_pct"], 21.92)  # v1.5.2
        self.assertEqual(ng["word_4"]["containment_pct"], 11.84)  # v1.5.2

    def test_report_files_updated_to_v142(self):
        r = json.loads((EVAL / "leakage_report_v1.json").read_text(encoding="utf-8"))
        self.assertEqual(r["sft"]["flagged_count"], 7)
        self.assertEqual(len(r["sft"]["flagged_pairs"]), 7)
        self.assertAlmostEqual(r["sft"]["max_similarity"], 0.9630, places=4)
        md = (EVAL / "LEAKAGE_REPORT.md").read_text(encoding="utf-8")
        self.assertIn("# ko-maltu-db v1.5.3 Train vs Eval Unseen 누수 감사 리포트", md)
        self.assertNotIn("v1.0.0 Train vs Eval", md)
        self.assertNotIn("v1.0.0에서는", md)
        for needle in ("7쌍", "0.9630", "parallel_style_variation", "재작성", "0.92"):
            self.assertIn(needle, md, needle)

    def test_rewritten_pairs_representative(self):
        idx = _index()
        self.assertEqual(
            idx["g1851_witty_deadpan"]["text"],
            "육아휴직 중인 동료가 길에서 포착됐습니다. 복귀 시점을 여쭤보시겠습니까?",
        )
        self.assertEqual(idx["g1534_casual_friend"]["text"], "이번 주말에 처가 한번 다녀오자. 오랜만에 인사도 드리고.")
        self.assertEqual(idx["s0117_casual_friend"]["text"], "부재중에 우리 집 택배 받아줘서 진짜 고마워. 다음에 맛있는 거 사 줄게.")
        self.assertEqual(idx["g1642_casual_friend"]["text"], "토요일에 생일 파티 하는데 꼭 오기! 내가 제대로 준비해 둘게.")
        self.assertEqual(idx["g1892_elder_grandpa"]["text"], "어, 오랜만이다. 이쪽으로 자리 옮겼나? 반갑구먼.")


class AuditAndArtifactV142Tests(unittest.TestCase):
    def test_audit_report_v142_numbers(self):
        text = AUDIT_MD.read_text(encoding="utf-8")
        for needle in (
            "v1.4.1 → v1.4.2",
            "**113건**",
            "**14건**",
            "**24건**",
            "38 → 0",
            "5,592 / 4,963 / 311",
            "233 / 61 / 17",
            "**30쌍**",
            "**7쌍**",
            "0.9630",
            "92.07",
            "24개 파일 · 178레코드",
        ):
            self.assertIn(needle, text, needle)

    def test_release_diff_artifact(self):
        md_path = EVAL / "archive" / "release_diff_v1.4.2.md"
        json_path = EVAL / "archive" / "release_diff_v1.4.2.json"
        self.assertTrue(md_path.exists())
        self.assertTrue(json_path.exists())
        d = json.loads(json_path.read_text(encoding="utf-8"))
        self.assertEqual(d["from_label"], "v1.4.1")
        self.assertEqual(d["to_label"], "v1.4.2")
        self.assertEqual(d["total"], {"prev": 10866, "cur": 10866, "delta": 0})
        self.assertEqual(d["files"]["added"], [])
        self.assertEqual(d["files"]["removed"], [])
        self.assertEqual(len(d["files"]["changed"]), 24)
        self.assertEqual(len(d["files"]["unchanged"]), 17)
        self.assertIn("v1.4.1 → v1.4.2", md_path.read_text(encoding="utf-8"))

    def test_human_review_sheets_unapproved_and_match_data(self):
        for path, expected in ((QUICK_CSV, 30), (CAND_CSV, 108)):
            with path.open(encoding="utf-8-sig", newline="") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), expected, path.name)
            for r in rows:
                # v1.5.2: 108/108·30/30 검수 완료 — 원문 통과·직접 수정 모두 approved=TRUE, human
                self.assertEqual(r["approved"], "TRUE", r["record_id"])
                self.assertEqual(r["reviewer"], "human_kimjaehyeon", r["record_id"])
                self.assertEqual(r["current_provenance"], "human", r["record_id"])
        idx = _index()
        with CAND_CSV.open(encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                rec = idx[r["record_id"]]
                self.assertEqual(rec.get("text"), r["current_text"], r["record_id"])
                self.assertEqual(rec.get("channel"), r["channel"], r["record_id"])

    def test_sha256sums_match_data(self):
        lines = (DATA / "SHA256SUMS").read_text(encoding="utf-8").strip().splitlines()
        self.assertEqual(len(lines), 41)
        for line in lines:
            digest, rel = line.split(maxsplit=1)
            self.assertEqual(hashlib.sha256((ROOT / rel).read_bytes()).hexdigest(), digest, rel)

    def test_data_scale_provenance_and_human_zero(self):
        pairs = _all_pairs()
        self.assertEqual(len(pairs), 10866)
        prov = Counter(rec.get("provenance") for _t, _p, rec in pairs)
        self.assertEqual(prov, Counter({"human": 108, "synthetic_edited": 10758}))
        self.assertEqual(sorted(p.name for p in (DATA / "human_regression").glob("*.jsonl")), ["golden_108_v1.5.1.jsonl"])  # v1.5.2: 검수 108건 골든 회귀 스냅샷 편입 (human_regression 쌍은 0건)
        self.assertEqual(len(list(DATA.rglob("*.jsonl"))), 42)  # v1.5.2: +1 골든 회귀 스냅샷 파일

    def test_workflow_and_benchmark_untouched(self):
        old_wf = _git_show("e6158a8:.github/workflows/validate.yml")
        old_bench = _git_show("e6158a8:eval/BENCHMARK.md")
        if old_wf is None or old_bench is None:
            self.skipTest("git e6158a8 ref unavailable")
        self.assertEqual(old_wf, (ROOT / ".github" / "workflows" / "validate.yml").read_text(encoding="utf-8"))
        self.assertEqual(old_bench, (EVAL / "BENCHMARK.md").read_text(encoding="utf-8"))
        self.assertIn("TBD", (EVAL / "BENCHMARK.md").read_text(encoding="utf-8"))


class ReleaseV142Tests(unittest.TestCase):
    def test_version_bumped_to_1_4_2_everywhere(self):
        citation = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
        self.assertIn("version: 1.5.3", citation)
        self.assertIn("date-released: 2026-12-29", citation)
        self.assertIn("v1.4.2 is a naturalness and leakage-cleanup release", citation)
        self.assertIn('version = "1.5.3"', (ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        import ko_maltu

        self.assertEqual(ko_maltu.__version__, "1.5.3")
        import export_game_prompts as GP

        self.assertEqual(GP.DATA_VERSION, "v1.5.3")
        sample = json.loads((ROOT / "examples" / "game_prompts_sample.json").read_text(encoding="utf-8"))
        self.assertEqual(sample["data_version"], "v1.5.3")
        self.assertEqual(sample["prompt_count"], 12)
        regenerated = GP.generate_presets(
            split="all", sheet_ids=GP.SAMPLE_SHEET_IDS.split(","), examples_count=4, seed=42
        )
        self.assertEqual(sample, regenerated)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("version-v1.5.3-blue", readme)
        self.assertIn("## 현재 규모 (v1.5.3)", readme)
        self.assertIn("QUALITY_AUDIT_v1.5.3.md", readme)
        self.assertIn("release_diff_v1.5.3.md", readme)
        self.assertIn("eval/archive/QUALITY_AUDIT_v1.4.1.md", readme)

    def test_docs_and_changelog_mention_v142(self):
        changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        headings = [ln for ln in changelog.splitlines() if ln.startswith("## ")]
        self.assertTrue(headings[0].startswith("## v1.5.3"), headings[0])
        self.assertIn("최신 데이터 버전: **v1.5.3**", changelog)
        for needle in (
            "113건",
            "38건",
            "7쌍",
            "0.9630",
            "migrate_v1_4_2.py",
            "test_v1_4_2.py",
            "24개 파일",
            "178레코드",
        ):
            self.assertIn(needle, changelog, needle)
        for doc in ("README.md", "docs/DATA_REFERENCE.md", "docs/TOOLS.md"):
            text = (ROOT / doc).read_text(encoding="utf-8")
            self.assertIn("v1.5.3", text, doc)
        card = (ROOT / "dataset_card" / "README.md").read_text(encoding="utf-8")
        self.assertIn("(v1.5.3,", card)
        self.assertIn("버전 `v1.5.3`", card)
        self.assertIn("version = {v1.5.3}", card)
        self.assertIn("v1.4.2 어색한 웃음 꼬리", card)


if __name__ == "__main__":
    unittest.main(verbosity=2)
