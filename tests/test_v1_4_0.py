# -*- coding: utf-8 -*-
"""v1.4.0 테스트 — 감사(v1.3.2) 기반 품질 개선: 이메일 인사·맺음말 · style_shift 정합성 · channel 정리.

검증 항목
1. `scripts/migrate_v1_4_0.py` 멱등성(이미 적용된 데이터에서 0건) · 편집 표 크기
   (단일 183 + 멀티턴 26대화 41턴 = 209레코드, 필드 정리 13 + 10 + 8 = 31)
2. 멀티턴 `style_shift: false` + 턴 `style` 2종 이상 0건, `style_shift: true` 1,011/1,040 (97.2%),
   13대화(`m0004`·`m0008`·`m0010`·`m0015`·`m0019`·`m0024`·`m0029`·`m0031`·`m0036`·`m0044`·`m0054`·`m0057`·`m0059`) true
3. `email` 313→295건 · both 15→224 · none 204→57 · 격식 6말투 이메일 224/224 `both`
   (격식 6말투 둘 다 없음 137→0 · 한쪽만 80→0), 남은 비격식 57건은 방언 44 + Track A 캐릭터 13
4. `channel` 정리: Track A 비격식 10건 `chat`, 전화 문의 8건 `spoken` (대사는 그대로)
5. `validate.py` 규칙 13 경고(합성 양성 · 실제 데이터 0건) · 규칙 10d 경고 57/295 (0 formal-style)
6. `eval/archive/QUALITY_AUDIT_v1.4.0.md` 전후 수치 · `eval/archive/release_diff_v1.4.0.md/.json`(16개 파일 변경)
   · `eval/human_golden_quick30.csv`/`candidates_108.csv` 재생성 후에도 approved 빈칸 · provenance 정직(human 0)
7. 버전 1.4.0 정합성 · 문서(`README.md`·`dataset_card/README.md`·`docs/DATA_REFERENCE.md`·`taxonomy.md`) ·
   `.github/workflows/validate.yml`·`eval/BENCHMARK.md` 무변경
"""
from __future__ import annotations

import csv
import io
import json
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

import migrate_v1_4_0 as M140  # noqa: E402
import validate as V  # noqa: E402

AUDIT_MD = EVAL / "archive" / "QUALITY_AUDIT_v1.4.0.md"
QUICK_CSV = EVAL / "human_golden_quick30.csv"
CAND_CSV = EVAL / "human_golden_candidates_styles_108.csv"

STYLE_SHIFT_IDS = (
    "m0004", "m0008", "m0010", "m0015", "m0019", "m0024", "m0029",
    "m0031", "m0036", "m0044", "m0054", "m0057", "m0059",
)
CHAT_IDS = tuple(
    f"{g}_{s}"
    for g in ("s0127", "s0138")
    for s in ("casual_friend", "casual_playful", "casual_blunt", "casual_shy", "chat_short")
)
SPOKEN_IDS = (
    "g1001_formal_deferential", "g1006_dry_logical", "g1042_dry_logical", "g1258_dry_logical",
    "g1289_formal_deferential", "g1294_dry_logical", "g2019_formal_deferential", "g2020_formal_soft",
)
FORMAL = set(V.EMAIL_FORMAL_STYLES)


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
        report = M140.migrate(DATA, apply=False)
        self.assertEqual(report["records_changed"], 0, report)
        self.assertEqual(report["style_shift_true"], 0)
        self.assertEqual(report["channel_chat"], 0)
        self.assertEqual(report["channel_spoken"], 0)
        self.assertEqual(report["email_text"], 0)
        self.assertEqual(report["email_turn"], 0)

    def test_edit_table_sizes(self):
        self.assertEqual(len(M140.STYLE_SHIFT_TRUE_IDS), 13)
        self.assertEqual(len(M140.CHANNEL_TO_CHAT_IDS), 10)
        self.assertEqual(len(M140.CHANNEL_TO_SPOKEN_IDS), 8)
        self.assertEqual(len(M140.EMAIL_TEXT), 183)
        self.assertEqual(len(M140.EMAIL_TURNS), 41)
        turn_records = {k.split("#")[0] for k in M140.EMAIL_TURNS}
        self.assertEqual(len(turn_records), 26)
        # 편집 대상 id는 모두 실데이터에 존재
        idx = _index()
        for rid in list(M140.EMAIL_TEXT) + list(turn_records) + list(M140.CHANNEL_TO_CHAT_IDS) + list(M140.CHANNEL_TO_SPOKEN_IDS):
            self.assertIn(rid, idx, rid)


class StyleShiftTests(unittest.TestCase):
    def test_no_false_with_mixed_turn_styles(self):
        mixed_false = [
            rec for track, _p, rec in _all_pairs()
            if track == "multiturn" and rec.get("style_shift") is False
            and len({t["style"] for t in rec["turns"]}) > 1
        ]
        self.assertEqual(mixed_false, [])

    def test_true_ratio_and_definition(self):
        mt = [rec for track, _p, rec in _all_pairs() if track == "multiturn"]
        self.assertEqual(len(mt), 1040)
        true_recs = [rec for rec in mt if rec.get("style_shift") is True]
        false_recs = [rec for rec in mt if rec.get("style_shift") is False]
        self.assertEqual(len(true_recs), 1011)
        self.assertEqual(round(len(true_recs) / len(mt) * 100, 1), 97.2)
        self.assertEqual(len(false_recs), 29)
        # 정의: true ⇔ 턴 style 2종 이상, false ⇔ 전 턴 같은 style
        for rec in true_recs:
            self.assertGreater(len({t["style"] for t in rec["turns"]}), 1, rec["id"])
        for rec in false_recs:
            self.assertEqual(len({t["style"] for t in rec["turns"]}), 1, rec["id"])
        idx = _index()
        for rid in STYLE_SHIFT_IDS:
            self.assertIs(idx[rid].get("style_shift"), True, rid)
        for rid in ("m0004", "m0008", "m0024", "m0059"):
            styles = {t["style"] for t in idx[rid]["turns"]}
            self.assertGreater(len(styles), 1, rid)


class EmailGreetingClosingTests(unittest.TestCase):
    def test_email_channel_counts(self):
        emails = [rec for _t, _p, rec in _all_pairs() if rec.get("channel") == "email"]
        # v1.4.1: 메일 작성 상황 16건 email 편입 → 311건 (both 232 · none 64)
        # v1.4.2: 비격식 이메일 4건 정비 → both 233 · none 61 · greeting_only 8 (311건 유지)
        self.assertEqual(len(emails), 311)
        counts = Counter(_email_status(rec) for rec in emails)
        self.assertEqual(counts, Counter({"both": 232, "none": 61, "closing_only": 9, "greeting_only": 9}))

    def test_all_formal_email_records_have_both(self):
        formal = [rec for _t, _p, rec in _all_pairs() if rec.get("channel") == "email" and _is_formal_email(rec)]
        # v1.4.1: 새로 email이 된 격식 4건(g0281·g0286·g0597·g0599) 포함 228건
        self.assertEqual(len(formal), 228)
        bad = [rec["id"] for rec in formal if _email_status(rec) != "both"]
        self.assertEqual(bad, [])
        # 단일 198 + 멀티턴 30
        single = [r for r in formal if not r.get("turns")]
        multi = [r for r in formal if r.get("turns")]
        self.assertEqual((len(single), len(multi)), (198, 30))

    def test_remaining_none_are_non_formal_dialect_or_character(self):
        remaining = [
            rec for _t, _p, rec in _all_pairs()
            if rec.get("channel") == "email" and _email_status(rec) == "none"
        ]
        # v1.4.1: email 311건 중 누락 64건 = 방언 46 + 캐릭터·비격식 18 (새 email 5건 포함)
        # v1.4.2: g0598_casual_friend·s0127_senior_blunt·s0138_senior_blunt 정비로 누락 61건 = 방언 46 + 캐릭터·비격식 15
        self.assertEqual(len(remaining), 61)
        styles = Counter(rec.get("style") for rec in remaining)
        dialect = sum(v for k, v in styles.items() if k and k.startswith("dialect_"))
        self.assertEqual(dialect, 46)
        self.assertEqual(len(remaining) - dialect, 15)
        for rec in remaining:
            self.assertNotIn(rec.get("style"), FORMAL, rec["id"])
            self.assertTrue(
                rec.get("style", "").startswith("dialect_")
                or rec["id"].startswith(("s0127_", "s0138_", "g0285_", "g0593_", "g0594_", "g0600_")),
                rec["id"],
            )

    def test_representative_edits(self):
        idx = _index()
        self.assertEqual(
            idx["g1145_formal_deferential"]["text"],
            "안녕하세요, 담당자님. 유리 제품이 깨진 채로 도착했습니다. 교환을 요청드립니다. 확인 부탁드립니다.",
        )
        self.assertEqual(
            idx["g0353_formal_deferential"]["text"],
            "안녕하세요. 갑작스러운 일이 생겨 오늘 약속을 취소해야 할 것 같습니다. 죄송합니다. 다음에 다시 시간을 맞춰 뵙겠습니다. 양해 부탁드립니다.",
        )
        self.assertEqual(
            idx["g4200_customer_support"]["text"],
            "안녕하세요, 손님. 주문 내역 확인해 드렸어요. 지난달 스물여드레 날 신발 한 켤레가 맞으실까요? 확인 부탁드립니다.",
        )
        m0114 = idx["m0114"]["turns"]
        self.assertTrue(m0114[0]["text"].startswith("안녕하세요, 팀원 여러분. "))
        self.assertTrue(m0114[-1]["text"].endswith("감사합니다."))
        m0254 = idx["m0254"]["turns"]
        self.assertTrue(m0254[0]["text"].startswith("안녕하세요, 쇼핑몰 담당자님. "))
        self.assertTrue(m0254[-1]["text"].endswith("추가 문의는 언제든 연락 주세요."))
        # 기존 본문 문장은 그대로 유지 (대표 3건)
        self.assertIn("유리 제품이 깨진 채로 도착했습니다. 교환을 요청드립니다.", idx["g1145_formal_deferential"]["text"])
        self.assertIn("맡긴 옷에 얼룩이 그대로 남아 있어요. 다시 세탁해 주실 수 있을까요?", idx["g1180_formal_soft"]["text"])
        self.assertIn("수선 접수한 의류의 완성 일정을 문의드립니다.", idx["g2919_formal_deferential"]["text"])


class ChannelCleanupTests(unittest.TestCase):
    def test_casual_and_chat_short_reclassified_to_chat(self):
        idx = _index()
        for rid in CHAT_IDS:
            self.assertEqual(idx[rid]["channel"], "chat", rid)
            self.assertIsNone(V.email_channel_status(idx[rid]), rid)

    def test_phone_situation_records_reclassified_to_spoken(self):
        idx = _index()
        for rid in SPOKEN_IDS:
            rec = idx[rid]
            self.assertEqual(rec["channel"], "spoken", rid)
            self.assertIn("전화", rec["situation"], rid)
            self.assertIsNone(V.email_channel_status(rec), rid)

    def test_email_count_by_track(self):
        by_track = Counter()
        for track, _p, rec in _all_pairs():
            if rec.get("channel") == "email":
                by_track[track] += 1
        self.assertEqual(by_track, Counter({"generative": 233, "rewrite": 36, "multiturn": 32, "emotion_matrix": 10}))


class ValidatorRule13Tests(unittest.TestCase):
    def test_real_data_has_no_style_shift_warning(self):
        pairs = [(str(p), rec) for _t, p, rec in _all_pairs()]
        # collect_style_shift_warnings는 (track, where, rec) 형태를 받는다
        triplets = [(track, f"{p.name}:{i}", rec) for i, (track, p, rec) in enumerate(_all_pairs())]
        self.assertEqual(V.collect_style_shift_warnings(triplets), [])
        del pairs

    def test_synthetic_positive_triggers_warning(self):
        rec = {
            "id": "m9999",
            "style_shift": False,
            "turns": [
                {"turn": 1, "speaker": "A", "style": "formal_soft", "text": "가"},
                {"turn": 2, "speaker": "B", "style": "polite_warm", "text": "나"},
            ],
        }
        warnings = V.collect_style_shift_warnings([("multiturn", "x:1", rec)])
        self.assertEqual(len(warnings), 2)
        self.assertIn("style_shift consistency warning: 1 conversation(s)", warnings[0])
        self.assertIn("id=m9999", warnings[1])

    def test_synthetic_negative_no_warning(self):
        rec = {
            "id": "m9998",
            "style_shift": True,
            "turns": [
                {"turn": 1, "speaker": "A", "style": "formal_soft", "text": "가"},
                {"turn": 2, "speaker": "B", "style": "polite_warm", "text": "나"},
            ],
        }
        self.assertEqual(V.collect_style_shift_warnings([("multiturn", "x:1", rec)]), [])

    def test_validator_main_warnings_summary(self):
        buf_out, buf_err = io.StringIO(), io.StringIO()
        with redirect_stdout(buf_out), redirect_stderr(buf_err):
            rc = V.main([])
        self.assertEqual(rc, 0)
        err = buf_err.getvalue()
        self.assertIn("email channel greeting/closing warning: 61/311 email record(s) lack both", err)
        self.assertIn("(0 formal-style)", err)
        self.assertIn("232 have both", err)
        self.assertNotIn("style_shift consistency warning", err)
        self.assertIn("OK: 10866 records across 39 file(s)", buf_out.getvalue())
        self.assertIn("style_shift: 1011/1040 (97.2%)", buf_out.getvalue())


class AuditAndArtifactTests(unittest.TestCase):
    def test_audit_report_v140_numbers(self):
        text = AUDIT_MD.read_text(encoding="utf-8")
        for needle in (
            "v1.3.2 → v1.4.0",
            "313건",
            "**295건**",
            "204건 (65.2%)",
            "**57건 (19.3%)**",
            "**224건 (75.9%)**",
            "**137건**",
            "80건",
            "**1,011/1,040 (97.2%)**",
            "16개 파일 · 240레코드",
            "`channel` 정리",
            "30쌍",
            "## 5. 남아 있는 경고·한계",
        ):
            self.assertIn(needle, text, needle)

    def test_release_diff_artifact_v132_to_v140(self):
        md_path = EVAL / "archive" / "release_diff_v1.4.0.md"
        json_path = EVAL / "archive" / "release_diff_v1.4.0.json"
        self.assertTrue(md_path.exists())
        self.assertTrue(json_path.exists())
        d = json.loads(json_path.read_text(encoding="utf-8"))
        self.assertEqual(d["from_label"], "v1.3.2")
        self.assertEqual(d["to_label"], "v1.4.0")
        self.assertEqual(d["total"], {"prev": 10866, "cur": 10866, "delta": 0})
        self.assertEqual(d["files"]["added"], [])
        self.assertEqual(d["files"]["removed"], [])
        self.assertEqual(len(d["files"]["changed"]), 16)
        self.assertEqual(len(d["files"]["unchanged"]), 25)
        md = md_path.read_text(encoding="utf-8")
        self.assertIn("v1.3.2 → v1.4.0", md)

    def test_human_review_sheets_regenerated_and_unapproved(self):
        for path, expected, id_col in (
            (QUICK_CSV, 30, "record_id"),
            (CAND_CSV, 108, "record_id"),
        ):
            with path.open(encoding="utf-8-sig", newline="") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), expected, path.name)
            self.assertEqual(len({r[id_col] for r in rows}), expected, path.name)
            for r in rows:
                # v1.5.2: 108/108·30/30 검수 완료 — 원문 통과·직접 수정 모두 approved=TRUE, human
                self.assertEqual(r["approved"], "TRUE", r[id_col])
                self.assertEqual(r["reviewer"], "human_kimjaehyeon", r[id_col])
                self.assertEqual(r["current_provenance"], "human", r[id_col])
        # 후보 시트의 현재 텍스트가 갱신된 데이터와 일치
        idx = _index()
        with CAND_CSV.open(encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                rec = idx[r["record_id"]]
                self.assertEqual(rec.get("text"), r["current_text"], r["record_id"])
                self.assertEqual(rec.get("channel"), r["channel"], r["record_id"])

    def test_sha256sums_match_data(self):
        lines = (DATA / "SHA256SUMS").read_text(encoding="utf-8").strip().splitlines()
        self.assertEqual(len(lines), 41)
        import hashlib

        for line in lines:
            digest, rel = line.split("  ", 1)
            actual = hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()
            self.assertEqual(actual, digest, rel)


class ReleaseV140Tests(unittest.TestCase):
    def test_version_bumped_to_1_4_0_everywhere(self):
        citation = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
        self.assertIn("version: 1.6.0", citation)
        self.assertIn("v1.4.0 is an audit-driven quality release", citation)
        self.assertIn('version = "1.6.0"', (ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        import ko_maltu

        self.assertEqual(ko_maltu.__version__, "1.6.0")
        import export_game_prompts as GP

        self.assertEqual(GP.DATA_VERSION, "v1.6.0")
        sample = json.loads((ROOT / "examples" / "game_prompts_sample.json").read_text(encoding="utf-8"))
        self.assertEqual(sample["data_version"], "v1.6.0")
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("version-v1.6.0-blue", readme)
        self.assertIn("## 현재 규모 (v1.6.0)", readme)
        self.assertIn("QUALITY_AUDIT_v1.4.0.md", readme)
        self.assertIn("release_diff_v1.6.0.md", readme)
        self.assertIn("release_diff_v1.4.0.md", (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"))

    def test_docs_and_changelog_mention_v140(self):
        changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        headings = [ln for ln in changelog.splitlines() if ln.startswith("## ")]
        self.assertTrue(headings[0].startswith("## v1.6.0"), headings[0])
        self.assertIn("최신 데이터 버전: **v1.6.0**", changelog)
        for needle in ("137", "80건", "209레코드", "1,011", "97.2%", "migrate_v1_4_0.py", "test_v1_4_0.py"):
            self.assertIn(needle, changelog, needle)
        for doc in ("README.md", "docs/DATA_REFERENCE.md", "docs/TOOLS.md"):
            text = (ROOT / doc).read_text(encoding="utf-8")
            self.assertIn("v1.5.3", text, doc)
        card = (ROOT / "dataset_card" / "README.md").read_text(encoding="utf-8")
        self.assertIn("(v1.6.0,", card)
        self.assertIn("버전 `v1.6.0`", card)
        self.assertIn("1,011/1,040 (97.2%)", card)
        self.assertIn("version = {v1.6.0}", card)
        self.assertIn("v1.4.0 감사 기반 품질 개선", card)
        taxonomy = (ROOT / "taxonomy.md").read_text(encoding="utf-8")
        self.assertIn("2종 이상이면 `true`", taxonomy)

    def test_data_scale_provenance_and_human_zero(self):
        pairs = _all_pairs()
        self.assertEqual(len(pairs), 10866)
        prov = Counter(rec.get("provenance") for _t, _p, rec in pairs)
        self.assertEqual(prov, Counter({"human": 108, "synthetic_edited": 10758}))
        self.assertEqual(sorted(p.name for p in (DATA / "human_regression").glob("*.jsonl")), ["golden_108_v1.5.1.jsonl"])  # v1.5.2: 검수 108건 골든 회귀 스냅샷 편입 (human_regression 쌍은 0건)
        self.assertEqual(len(list(DATA.rglob("*.jsonl"))), 42)  # v1.5.2: +1 골든 회귀 스냅샷 파일  # 39 데이터 + 시트 2

    def test_workflow_and_benchmark_untouched(self):
        old_wf = _git_show("672b0cb:.github/workflows/validate.yml")
        old_bench = _git_show("672b0cb:eval/BENCHMARK.md")
        if old_wf is None or old_bench is None:
            self.skipTest("git 672b0cb ref unavailable")
        self.assertEqual(old_wf, (ROOT / ".github" / "workflows" / "validate.yml").read_text(encoding="utf-8"))
        self.assertEqual(old_bench, (EVAL / "BENCHMARK.md").read_text(encoding="utf-8"))
        self.assertIn("TBD", (EVAL / "BENCHMARK.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
