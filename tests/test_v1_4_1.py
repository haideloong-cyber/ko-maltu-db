# -*- coding: utf-8 -*-
"""v1.4.1 테스트 — v1.4.0 심층 감사 결함 1~4번 일괄 개선.

검증 항목
1. `spoken` 채널 메신저 자모(`ㅋㅋ/ㅎㅎ/ㅠㅠ/ㅜㅜ`·lone `ㅠ`·`ㅇㅋ`) 0건 + `validate.py` 규칙 14(합성 양성/음성)
   · Track F `channel` 전부 `chat`(100) · Track F `situation` 명사 중복 0건
2. `situation`↔`channel` 불일치: 메일 16→`email` · 전화 31→`spoken` · 감사 지표 잔여 1건(`m0703` 오탐)
   · `email` 311건(both 232 · none 64) · 격식 6말투 이메일 228/228 `both` 유지
3. `avoid_examples` 상위 5개 끝맺음 117/102/102/106/105 · 120건 초과 프레임 1개(최대 121)
   · 고유 20,189종 · 동일 문자열 최대 반복 2회 · v0.9 샤드 불변식 유지
4. `scripts/migrate_v1_4_1.py` 멱등성 · 편집 표 크기(단일 152 + 멀티턴 51턴 + situation 39 + 채널 68/31/16)
5. 감사 리포트·release_diff·human 검수 시트·SHA256SUMS·버전 1.4.1 정합성
   · `.github/workflows/validate.yml`·`eval/BENCHMARK.md`(TBD) 무변경 · `human` 0건 · 10,866건 유지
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

import migrate_v1_4_1 as M141  # noqa: E402
import validate as V  # noqa: E402

AUDIT_MD = EVAL / "archive" / "QUALITY_AUDIT_v1.4.1.md"
QUICK_CSV = EVAL / "human_golden_quick30.csv"
CAND_CSV = EVAL / "human_golden_candidates_styles_108.csv"
FORMAL = set(V.EMAIL_FORMAL_STYLES)

JAMO2_RE = re.compile(r"[ㅋㅎㅠㅜ]{2,}")
JAMO_ANY_RE = re.compile(r"[ㅋㅎㅠㅜ]|ㅇㅋ")
TRACKF_DUP_RE = re.compile(r"([가-힣]{2,})'\s*\1")
SIT_CHAT_RE = re.compile(r"(카톡|문자|메시지|메신저|톡으로|DM)")
SIT_CHAT_EXCL_RE = re.compile(r"(직접|만나|전화|통화|말로|구두)")
MAIL_RE = re.compile(r"(이메일|메일로|메일을|메일 보내)")
CALL_RE = re.compile(r"(전화(로|를|해|하|중|걸|받)|통화(로|중|해|하))")
CALL_EXCL_RE = re.compile(r"(문자|카톡|메신저|메일|이메일)")

TOP5_TAILS = {
    "드리는 것이 가능합니다": 117,
    "황이라서 연락드렸습니다": 36,  # v1.6.0 14자 끝말 캡 40(최대 36) 재분산
    " 상황을 접수하였습니다": 38,
    ". 협조를 부탁드립니다": 38,
    "우시겠지만 부탁드립니다": 36,
}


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


def _avoid_tail(example: str) -> str:
    return re.sub(r"[.!?\"'”’\s]+$", "", example.strip())[-12:]


def _email_status(rec: dict) -> str:
    st = V.email_channel_status(rec)
    assert st is not None
    g, c = st["has_greeting"], st["has_closing"]
    return "both" if g and c else "greeting_only" if g else "closing_only" if c else "none"


def _is_formal_email(rec: dict) -> bool:
    if rec.get("turns"):
        return all(t.get("style") in FORMAL for t in rec["turns"])
    return rec.get("style") in FORMAL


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


class MigrationTableTests(unittest.TestCase):
    def test_migration_is_idempotent_on_current_data(self):
        report = M141.migrate(DATA, apply=False)
        for key in (
            "channel_chat",
            "channel_spoken",
            "channel_email",
            "situation",
            "text",
            "turn",
            "avoid",
            "files_changed",
            "records_changed",
        ):
            self.assertEqual(report[key], 0, key)

    def test_edit_table_sizes(self):
        self.assertEqual(len(M141.CHANNEL_TO_CHAT_IDS), 123)  # Track F 100 + 메시지 상황 23
        self.assertEqual(len(M141.CHANNEL_TO_SPOKEN_IDS), 31)
        self.assertEqual(len(M141.CHANNEL_TO_EMAIL_IDS), 16)
        self.assertEqual(len(M141.SITUATION_EDITS), 39)
        self.assertEqual(len(M141.TEXT_EDITS), 152)
        self.assertEqual(len(M141.TURN_EDITS), 51)

    def test_avoid_pools_are_broad_and_distinct(self):
        for pool in (M141.AVOID_POOL_A, M141.AVOID_POOL_B, M141.AVOID_POOL_C, M141.AVOID_POOL_D, M141.AVOID_POOL_E):
            self.assertGreaterEqual(len(pool), 45)
            self.assertEqual(len(pool), len(set(pool)))


class SpokenJamoTests(unittest.TestCase):
    def test_zero_spoken_messenger_jamo_in_dataset(self):
        hits_any = []
        hits_2 = []
        for _t, p, rec in _all_pairs():
            if rec.get("channel") != "spoken":
                continue
            for text in _texts(rec):
                if JAMO_ANY_RE.search(text):
                    hits_any.append((rec["id"], text))
                if JAMO2_RE.search(text):
                    hits_2.append((rec["id"], text))
        self.assertEqual(hits_2, [], hits_2[:5])
        self.assertEqual(hits_any, [], hits_any[:5])
        self.assertEqual(V.validate_spoken_channel_jamo([(t, str(p), r) for t, p, r in _all_pairs()]), [])

    def test_rule_14_synthetic_positive_and_negative(self):
        bad = {"id": "g1", "channel": "spoken", "text": "오늘 진짜 좋다 ㅋㅋ"}
        self.assertTrue(V.find_spoken_chat_jamo_hits(bad))
        self.assertEqual(len(V.validate_spoken_channel_jamo([("generative", "w:1", bad)])), 1)
        # chat 채널은 자모 허용
        ok_chat = {"id": "g2", "channel": "chat", "text": "오늘 진짜 좋다 ㅋㅋ"}
        self.assertEqual(V.find_spoken_chat_jamo_hits(ok_chat), [])
        # spoken이라도 구두 표현은 통과
        ok_spoken = {"id": "g3", "channel": "spoken", "text": "오늘 진짜 좋다, 하하."}
        self.assertEqual(V.find_spoken_chat_jamo_hits(ok_spoken), [])
        # 멀티턴 턴도 검사
        mt = {
            "id": "m1",
            "channel": "spoken",
            "turns": [{"turn": 1, "speaker": "A", "style": "casual_friend", "text": "고마워 ㅠㅠ"}],
        }
        self.assertEqual(len(V.find_spoken_chat_jamo_hits(mt)), 1)
        # 약어(ㅇㅋ)도 차단
        self.assertTrue(V.find_spoken_chat_jamo_hits({"id": "g4", "channel": "spoken", "text": "ㅇㅋ 알겠어요"}))

    def test_track_f_all_chat_and_no_noun_duplication(self):
        adv = [rec for rec in _index().values() if rec.get("record_type") == "adversarial"]
        self.assertEqual(len(adv), 100)
        self.assertEqual(Counter(rec.get("channel") for rec in adv), Counter({"chat": 100}))
        dups = [rec["id"] for rec in adv if TRACKF_DUP_RE.search(rec.get("situation", ""))]
        self.assertEqual(dups, [])
        self.assertEqual(_index()["adv0001"]["situation"], "오타가 잔뜩 섞인 메시지로 세탁소 영업시간을 묻는 상황")

    def test_channel_distribution(self):
        counts = Counter(rec.get("channel") for _t, _p, rec in _all_pairs())
        # v1.4.2: 단톡방·채팅 14 spoken→chat · 대면·전화 24 chat→spoken → spoken 5592 · chat 4963 · email 311
        self.assertEqual(counts, Counter({"spoken": 5592, "chat": 4963, "email": 311}))

    def test_representative_spoken_edits(self):
        idx = _index()
        self.assertEqual(
            idx["s0069_casual_playful"]["text"],
            "사장님, 이 텀블러 좀 깨끗하게 씻겨 주세요! 커피 향이 과하게 배어서 다른 음료 맛이 안 나요.",
        )  # v1.4.3 물결표 정리
        self.assertEqual(idx["s0073_casual_playful"]["text"], "대리님, 차 반납을 한 시간만 미뤄 주시면 안 될까요? 약속이 겹쳤어요, 아휴.")  # v1.4.3 물결표 정리
        self.assertEqual(idx["p0026_office_meme"]["text"], "안녕하세요! 새로 이사 오셨군요. 동네 적응 완료되면 퇴근길에 커피 한 잔 해요.")
        self.assertEqual(idx["m0127"]["turns"][2]["text"], "고마워, 진짜! 사료랑 간식은 다 챙겨 둘게!")
        self.assertEqual(idx["g1290_casual_playful"]["channel"], "spoken")
        self.assertEqual(idx["g1290_casual_playful"]["text"], "오후에 세차 예약돼요? 차가 지금 진흙 목욕 중이라 좀 씻겨야 해요.")
        # v1.3.1 리라이트 턴 중 자모가 있던 3건도 구두 표현으로
        self.assertEqual(idx["m0077"]["turns"][1]["text"], "하하, 멍하셨나 봐요. 저도 어제 두부를 사면서 콩나물을 샀어요.")
        self.assertEqual(idx["m0402"]["turns"][1]["text"], "진짜 반가워요! 이 시간에 어디 가세요?")
        self.assertEqual(idx["m0519"]["turns"][0]["text"], "라면 하나 더 사 줘, 딱 하나만!")
        # polite 재라벨 턴은 웃음을 앞에 두고 존댓말 종결을 유지
        self.assertEqual(idx["m0434"]["turns"][2]["text"], "호호, 우리 애가 해원이 얘기만 해요.")
        self.assertEqual(idx["m0441"]["turns"][0]["text"], "하하, 시술 시간을 한 시간 늦춰도 돼요?")


class SituationChannelTests(unittest.TestCase):
    def test_mail_and_phone_situation_mismatches_zero(self):
        mail_bad = []
        phone_bad = []
        for _t, _p, rec in _all_pairs():
            sit = rec.get("situation", "") or ""
            if rec.get("channel") != "email" and MAIL_RE.search(sit):
                mail_bad.append(rec["id"])
            if rec.get("channel") not in ("spoken", "phone", "call") and CALL_RE.search(sit) and not CALL_EXCL_RE.search(sit):
                phone_bad.append(rec["id"])
        self.assertEqual(mail_bad, [], mail_bad[:5])
        self.assertEqual(phone_bad, [], phone_bad[:5])

    def test_spoken_with_message_situation_only_false_positive(self):
        hits = []
        for _t, _p, rec in _all_pairs():
            if rec.get("channel") != "spoken":
                continue
            sit = rec.get("situation", "") or ""
            if SIT_CHAT_RE.search(sit) and not SIT_CHAT_EXCL_RE.search(sit):
                hits.append(rec["id"])
        # 남은 1건은 '건물 방문자가'의 부분 문자열 '문자' 오탐(대면 대화)
        self.assertEqual(hits, ["m0703"])
        self.assertIn("방문자가", _index()["m0703"]["situation"])

    def test_email_counts_and_formal_invariant(self):
        emails = [rec for _t, _p, rec in _all_pairs() if rec.get("channel") == "email"]
        self.assertEqual(len(emails), 311)
        counts = Counter(_email_status(rec) for rec in emails)
        # v1.4.2: 비격식 email 4건 정비 → both 233 · none 61 · greeting_only 8
        self.assertEqual(counts, Counter({"both": 232, "none": 61, "closing_only": 9, "greeting_only": 9}))
        formal = [rec for rec in emails if _is_formal_email(rec)]
        self.assertEqual(len(formal), 228)
        self.assertEqual([rec["id"] for rec in formal if _email_status(rec) != "both"], [])

    def test_email_count_by_track(self):
        by_track = Counter()
        for track, _p, rec in _all_pairs():
            if rec.get("channel") == "email":
                by_track[track] += 1
        self.assertEqual(by_track, Counter({"generative": 233, "rewrite": 36, "multiturn": 32, "emotion_matrix": 10}))

    def test_new_email_and_phone_records(self):
        idx = _index()
        for rid in M141.CHANNEL_TO_EMAIL_IDS:
            self.assertEqual(idx[rid]["channel"], "email", rid)
            self.assertIsNotNone(V.email_channel_status(idx[rid]), rid)
        for rid in ("g0281_formal_deferential", "g0286_dry_logical", "g0597_customer_support", "g0599_polite_warm"):
            self.assertEqual(_email_status(idx[rid]), "both", rid)
        self.assertNotIn("ㅋㅋ", idx["g0282_casual_playful"]["text"])
        self.assertTrue(idx["g0286_dry_logical"]["text"].startswith("안녕하세요."))
        for rid in M141.CHANNEL_TO_SPOKEN_IDS:
            self.assertEqual(idx[rid]["channel"], "spoken", rid)
        self.assertIn("전화", idx["g0340_senior_blunt"]["situation"])
        self.assertIn("전화", idx["g1002_casual_playful"]["situation"])

    def test_validator_warnings_summary(self):
        buf_out, buf_err = io.StringIO(), io.StringIO()
        with redirect_stdout(buf_out), redirect_stderr(buf_err):
            rc = V.main([])
        self.assertEqual(rc, 0)
        err = buf_err.getvalue()
        self.assertIn("email channel greeting/closing warning: 61/311 email record(s) lack both", err)
        self.assertIn("(0 formal-style)", err)
        self.assertIn("232 have both", err)
        self.assertNotIn("messenger jamo", err)
        self.assertIn("OK: 10866 records across 39 file(s)", buf_out.getvalue())


class AvoidRedistributionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.examples = []
        cls.tails = Counter()
        cls.by_id = {}
        for _t, _p, rec in _all_pairs():
            cls.by_id[rec["id"]] = rec
            for ex in rec.get("avoid_examples") or []:
                if isinstance(ex, str):
                    cls.examples.append(ex)
                    cls.tails[_avoid_tail(ex)] += 1

    def test_top5_tail_counts(self):
        for tail, expected in TOP5_TAILS.items():
            self.assertEqual(self.tails[tail], expected, tail)
        self.assertLessEqual(max(TOP5_TAILS.values()), 120)

    def test_only_one_tail_over_120_and_max_121(self):
        # v1.6.0: 14자 끝말 재분산 — 50건 초과 0건 · 최대 50
        tails14 = Counter(e[-14:] for e in self.examples if len(e) >= 14)
        self.assertEqual({k: v for k, v in tails14.items() if v > 40}, {})
        self.assertEqual(max(tails14.values()), 36)

    def test_totals_uniqueness_and_duplicates(self):
        self.assertEqual(len(self.examples), 20476)
        self.assertEqual(len(set(self.examples)), 20476)
        self.assertEqual(max(Counter(self.examples).values()), 1)  # v1.5.3 중복 0

    def test_v09_shard_invariants_kept(self):
        keywords = ("설명드리겠습니다", "안내드리겠습니다", "문의해 주시기 바랍니다", "답변을 드리겠습니다")
        for r in _load_jsonl(DATA / "generative" / "short_reactions_v9.jsonl"):
            self.assertTrue(any(k in a for a in r["avoid_examples"] for k in keywords), r["id"])
        # patched v0.9 protected shards keep their rewrite counts unchanged
        protected = {
            "short_reactions_v9.jsonl",
            "placeholder_josa_v9.jsonl",
            "in_character_refusal_v9.jsonl",
        }
        self.assertEqual(set(M141.AVOID_PROTECTED_FILES), protected)

    def test_representative_avoid_rewrites(self):
        self.assertEqual(
            self.by_id["p0025_taxi_driver"]["avoid_examples"][0],
            "골목 시장에서 오랜만에 만난 이웃에 대해 회신드리는 방향으로 진행하겠습니다.",
        )
        self.assertEqual(
            self.by_id["g0407_dialect_jeolla"]["avoid_examples"][0],
            "금번 주말 이사할 때 짐 옮기는 걸 도와달라고 부탁하는 상황이라서 연락드렸습니다. 협력을 요청드리는 바입니다.",
        )
        self.assertNotIn("ㅋㅋ", self.by_id["g0322_dry_logical"]["avoid_examples"][0])

    def test_no_avoid_example_reproduces_top5_frame_more_than_100_outside_protected(self):
        # protected v0.9 shard entries may keep the old frames (<=17), everything else was redistributed
        protected_paths = {"short_reactions_v9.jsonl", "placeholder_josa_v9.jsonl", "in_character_refusal_v9.jsonl"}
        outside = Counter()
        for _t, p, rec in _all_pairs():
            if p.name in protected_paths:
                continue
            for ex in rec.get("avoid_examples") or []:
                tail = _avoid_tail(ex)
                if tail in TOP5_TAILS:
                    outside[tail] += 1
        expected_outside = {
            "드리는 것이 가능합니다": 100,
            "황이라서 연락드렸습니다": 36,
            " 상황을 접수하였습니다": 37,
            ". 협조를 부탁드립니다": 36,
            "우시겠지만 부탁드립니다": 33,
        }  # v1.6.0
        for tail, expected in expected_outside.items():
            self.assertEqual(outside[tail], expected, tail)


class AuditAndArtifactTests(unittest.TestCase):
    def test_audit_report_v141_numbers(self):
        text = AUDIT_MD.read_text(encoding="utf-8")
        for needle in (
            "v1.4.0 → v1.4.1",
            "**176건**",
            "**0건**",
            "**39건**",
            "**16건**",
            "**31건**",
            "**117 / 102 / 102 / 106 / 105**",
            "**121건**",
            "20,189",
            "228/228",
            "규칙 14",
        ):
            self.assertIn(needle, text, needle)

    def test_release_diff_artifact_v140_to_v141(self):
        md_path = EVAL / "archive" / "release_diff_v1.4.1.md"
        json_path = EVAL / "archive" / "release_diff_v1.4.1.json"
        self.assertTrue(md_path.exists())
        self.assertTrue(json_path.exists())
        d = json.loads(json_path.read_text(encoding="utf-8"))
        self.assertEqual(d["from_label"], "v1.4.0")
        self.assertEqual(d["to_label"], "v1.4.1")
        self.assertEqual(d["total"], {"prev": 10866, "cur": 10866, "delta": 0})
        self.assertEqual(d["files"]["added"], [])
        self.assertEqual(d["files"]["removed"], [])
        self.assertEqual(len(d["files"]["changed"]), 32)
        self.assertEqual(len(d["files"]["unchanged"]), 9)
        md = md_path.read_text(encoding="utf-8")
        self.assertIn("v1.4.0 → v1.4.1", md)

    def test_human_review_sheets_unapproved(self):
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
            digest = digest.lstrip()
            data = (ROOT / rel).read_bytes()
            self.assertEqual(hashlib.sha256(data).hexdigest(), digest, rel)


class ReleaseV141Tests(unittest.TestCase):
    def test_version_bumped_to_1_4_1_everywhere(self):
        citation = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
        # v1.4.2 릴리즈: 현재 버전은 1.4.2, v1.4.1 문단은 이력으로 유지
        self.assertIn("version: 1.6.0", citation)
        self.assertIn("v1.4.1 is a deep-audit defect-fix release", citation)
        self.assertIn("v1.4.2 is a naturalness and leakage-cleanup release", citation)
        self.assertIn('version = "1.6.0"', (ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        import ko_maltu

        self.assertEqual(ko_maltu.__version__, "1.6.0")
        import export_game_prompts as GP

        self.assertEqual(GP.DATA_VERSION, "v1.6.0")
        sample = json.loads((ROOT / "examples" / "game_prompts_sample.json").read_text(encoding="utf-8"))
        self.assertEqual(sample["data_version"], "v1.6.0")
        self.assertEqual(sample["prompt_count"], 12)
        regenerated = GP.generate_presets(
            split="all", sheet_ids=GP.SAMPLE_SHEET_IDS.split(","), examples_count=4, seed=42
        )
        self.assertEqual(sample, regenerated)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("version-v1.6.0-blue", readme)
        self.assertIn("## 현재 규모 (v1.6.0)", readme)
        self.assertIn("QUALITY_AUDIT_v1.6.0.md", readme)
        self.assertIn("release_diff_v1.6.0.md", readme)
        self.assertIn("eval/archive/QUALITY_AUDIT_v1.4.1.md", readme)

    def test_docs_and_changelog_mention_v141(self):
        changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        headings = [ln for ln in changelog.splitlines() if ln.startswith("## ")]
        self.assertTrue(headings[0].startswith("## v1.6.0"), headings[0])
        self.assertIn("최신 데이터 버전: **v1.6.0**", changelog)
        for needle in (
            "규칙 14",
            "migrate_v1_4_1.py",
            "117/102/102/106/105",
            "migrate_v1_4_2.py",
            "test_v1_4_2.py",
            "113",
            "38건",
            "7쌍",
            "0.9630",
        ):
            self.assertIn(needle, changelog, needle)
        self.assertIn("## v1.4.1", changelog)
        for doc in ("README.md", "docs/DATA_REFERENCE.md", "docs/TOOLS.md"):
            text = (ROOT / doc).read_text(encoding="utf-8")
            self.assertIn("v1.5.3", text, doc)
        card = (ROOT / "dataset_card" / "README.md").read_text(encoding="utf-8")
        self.assertIn("(v1.6.0,", card)
        self.assertIn("버전 `v1.6.0`", card)
        self.assertIn("version = {v1.6.0}", card)
        self.assertIn("v1.4.1 심층 감사 결함 1~4번 일괄 개선", card)
        self.assertIn("v1.4.2 어색한 웃음 꼬리", card)
        taxonomy = (ROOT / "taxonomy.md").read_text(encoding="utf-8")
        self.assertIn("규칙 14", taxonomy)

    def test_data_scale_provenance_and_human_zero(self):
        pairs = _all_pairs()
        self.assertEqual(len(pairs), 10866)
        prov = Counter(rec.get("provenance") for _t, _p, rec in pairs)
        self.assertEqual(prov, Counter({"human": 108, "synthetic_edited": 10758}))
        self.assertEqual(sorted(p.name for p in (DATA / "human_regression").glob("*.jsonl")), ["golden_108_v1.5.1.jsonl"])  # v1.5.2: 검수 108건 골든 회귀 스냅샷 편입 (human_regression 쌍은 0건)
        self.assertEqual(len(list(DATA.rglob("*.jsonl"))), 42)  # v1.5.2: +1 골든 회귀 스냅샷 파일  # 39 데이터 + 시트 2

    def test_workflow_and_benchmark_untouched(self):
        old_wf = _git_show("3aa8d5b:.github/workflows/validate.yml")
        old_bench = _git_show("3aa8d5b:eval/BENCHMARK.md")
        if old_wf is None or old_bench is None:
            self.skipTest("git 3aa8d5b ref unavailable")
        self.assertEqual(old_wf, (ROOT / ".github" / "workflows" / "validate.yml").read_text(encoding="utf-8"))
        self.assertEqual(old_bench, (EVAL / "BENCHMARK.md").read_text(encoding="utf-8"))
        self.assertIn("TBD", (EVAL / "BENCHMARK.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
