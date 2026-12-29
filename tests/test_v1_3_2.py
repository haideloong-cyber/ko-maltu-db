# -*- coding: utf-8 -*-
"""v1.3.2 테스트 — 문서·감사·검수 시트 정비 (데이터 무변경).

검증 항목
1. README 다이어트 + `CHANGELOG.md` 분리 (구버전 패치노트 원문 보존, README 구버전 수치 정리)
2. `docs/DATA_REFERENCE.md` · `docs/TOOLS.md` 분리 문서 · README 로컬 링크 존재
3. `eval/archive/QUALITY_AUDIT_v1.3.2.md` — email 인사·맺음말 누락(204/313) · `style_shift` 998/1,040(96.0%) ·
   텍스트 단위 `polite_warm` 1,075 vs `casual_blunt` 307 실측과 일치
4. `eval/human_golden_quick30.csv`·`.md` — 핵심 10말투 × 3건 = 30건, approved 빈칸, provenance 보존,
   `scripts/build_human_golden_quick30.py --check` 일치
5. 버전 1.3.2 정합성 (`CITATION.cff`·`pyproject.toml`·`ko_maltu`·`export_game_prompts`·README 배지·dataset card)
6. `eval/archive/release_diff_v1.3.2.md/.json` (변경 0) · 데이터/워크플로/BENCHMARK 불변 · provenance 정직(human 0)
"""
from __future__ import annotations

import csv
import io
import json
import re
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
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))

import apply_human_golden as AHG  # noqa: E402
import build_human_golden_quick30 as BQ  # noqa: E402
import validate as V  # noqa: E402

QUICK_CSV = EVAL / "human_golden_quick30.csv"
QUICK_MD = EVAL / "human_golden_quick30.md"
AUDIT_MD = EVAL / "archive" / "QUALITY_AUDIT_v1.3.2.md"
CHANGELOG = ROOT / "CHANGELOG.md"
README = ROOT / "README.md"


def _load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


_ALL_PAIRS: list[tuple[str, Path, dict]] | None = None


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


class ReadmeAndChangelogTests(unittest.TestCase):
    def test_readme_is_dieted_and_points_to_new_docs(self):
        readme = README.read_text(encoding="utf-8")
        self.assertLess(len(readme.encode("utf-8")), 40_000, "README.md should stay a compact overview")
        self.assertLess(len(readme.splitlines()), 300)
        for needle in (
            "version-v1.5.2-blue",
            "10,866건",
            "39개",
            "CHANGELOG.md",
            "docs/DATA_REFERENCE.md",
            "docs/TOOLS.md",
            "eval/archive/QUALITY_AUDIT_v1.3.2.md",
            "eval/human_golden_quick30.csv",
            "examples/game_prompts_sample.json",
            "CITATION.cff",
            "**`style_shift: true` 1,011/1,040 (97.2%)**",
            "## 퀵스타트",
            "## 라이선스 & 인용",
        ):
            self.assertIn(needle, readme, needle)
        # 구버전 수치·구버전 배지는 README 첫 화면에서 정리
        for stale in ("10,640건", "36개 데이터 파일", "version-v1.3.1-blue"):
            self.assertNotIn(stale, readme, stale)
        self.assertNotIn("version-v1.3.0-blue", readme)

    def test_readme_local_links_resolve(self):
        readme = README.read_text(encoding="utf-8")
        for target in re.findall(r"\]\(([^)#]+)\)", readme):
            if target.startswith(("http://", "https://", "mailto:")):
                continue
            path = (ROOT / target).resolve()
            self.assertTrue(path.exists(), f"README link target missing: {target}")
            self.assertTrue(str(path).startswith(str(ROOT.resolve())))

    def test_changelog_contains_v132_and_preserved_patch_notes(self):
        text = CHANGELOG.read_text(encoding="utf-8")
        headings = [ln for ln in text.splitlines() if ln.startswith("## ")]
        self.assertTrue(headings[0].startswith("## v1.5.2"), headings[0])
        self.assertTrue(any(h.startswith("## v1.3.2") for h in headings))
        for needle in (
            "## v1.3.1",
            "## v1.3.0",
            "## v1.2.1",
            "## v1.2.0",
            "## v1.1.1",
            "## v1.1.0",
            "## v1.0.1",
            "## v1.0.0",
            "## v0.9.0",
            "## v0.8.0",
            "## v0.7.0",
            "## v0.6.0",
            "## v0.5.0",
            "## v0.4.0",
            "## v0.3.0",
            "## v0.2.0",
            # 구 README 패치노트 원문 보존 확인용 대표 문구
            "3,548",
            "47개 레코드",
            "3,375",
            "5,662",
            "120/120",
            "20,187",
            "271개 발화",
            "밤사이",
            "g4201_polite_neutral",
            "lh0003",
            "로드맵",
        ):
            self.assertIn(needle, text, needle)

    def test_split_docs_exist(self):
        ref = (ROOT / "docs" / "DATA_REFERENCE.md").read_text(encoding="utf-8")
        tools = (ROOT / "docs" / "TOOLS.md").read_text(encoding="utf-8")
        self.assertIn("v1.5.2", ref)
        self.assertIn("OK: 10866 records across 39 file(s)", ref)
        self.assertIn("10,866건", ref)
        self.assertIn("v1.5.2", tools)
        self.assertIn("human_golden_quick30.csv", tools)
        self.assertIn("10,966건", tools)
        self.assertNotIn("10,740건", tools)


class QualityAuditTests(unittest.TestCase):
    def test_email_and_style_audit_numbers_match_data(self):
        # v1.3.2 감사 리포트는 v1.3.2 시점의 기준선(313 · 204 · 998)을 역사적 문서로 그대로 보존한다.
        audit = AUDIT_MD.read_text(encoding="utf-8")
        for needle in (
            "313건",
            "204건 (65.2%)",
            "29건 (9.3%)",
            "65건 (20.8%)",
            "15건 (4.8%)",
            "998/1,040 (96.0%)",
            "1,075",
            "307",
            "13건",
            "v1.4.0 권장 조치",
        ):
            self.assertIn(needle, audit, needle)
        # v1.4.0에서 데이터를 갱신한 뒤의 현재 수치 (상세 검증은 tests/test_v1_4_0.py)
        emails = [rec for _t, _p, rec in _all_pairs() if rec.get("channel") == "email"]
        self.assertEqual(len(emails), 311)
        counts = Counter()
        for rec in emails:
            st = V.email_channel_status(rec)
            self.assertIsNotNone(st)
            g, c = st["has_greeting"], st["has_closing"]
            counts["both" if g and c else "greeting_only" if g else "closing_only" if c else "none"] += 1
        self.assertEqual(counts, Counter({"both": 232, "none": 61, "closing_only": 9, "greeting_only": 9}))  # v1.4.2
        # style_shift
        mt = [rec for track, _p, rec in _all_pairs() if track == "multiturn"]
        shift_true = sum(1 for rec in mt if rec.get("style_shift") is True)
        self.assertEqual(len(mt), 1040)
        self.assertEqual(shift_true, 1011)
        # 텍스트 단위 style 슬롯
        slots: Counter[str] = Counter()
        for track, _p, rec in _all_pairs():
            if track in ("multiturn", "long_horizon"):
                for turn in rec["turns"]:
                    slots[turn["style"]] += 1
            else:
                slots[rec["style"]] += 1
        self.assertEqual(sum(slots.values()), 13352)
        self.assertEqual(slots["polite_warm"], 1075)
        self.assertEqual(slots["casual_blunt"], 307)

    def test_audit_flags_style_shift_false_with_multiple_styles(self):
        audit = AUDIT_MD.read_text(encoding="utf-8")
        mt = [rec for track, _p, rec in _all_pairs() if track == "multiturn"]
        mixed_false = [
            rec for rec in mt
            if rec.get("style_shift") is False and len({t["style"] for t in rec["turns"]}) > 1
        ]
        # v1.3.2 감사가 지적한 13건은 감사 문서에 근거로 남기고, v1.4.0에서 모두 true로 정합화해 현재 0건
        self.assertEqual(len(mixed_false), 0)
        for rid in ("m0004", "m0008", "m0010", "m0015", "m0019", "m0024", "m0029", "m0031", "m0036", "m0044", "m0054", "m0057", "m0059"):
            self.assertIn(rid, audit)
            rec = next(r for r in mt if r["id"] == rid)
            self.assertIs(rec.get("style_shift"), True)


class HumanGoldenQuick30Tests(unittest.TestCase):
    def test_quick30_csv_shape_and_blank_approval(self):
        with QUICK_CSV.open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 30)
        self.assertEqual(len({r["record_id"] for r in rows}), 30)
        with (EVAL / "human_golden_candidates_styles_108.csv").open(encoding="utf-8-sig", newline="") as f:
            source_rows = list(csv.DictReader(f))
        self.assertEqual(list(rows[0].keys()), list(source_rows[0].keys()))
        self.assertEqual([s for s, _ in BQ.QUICK_STYLES], BQ.EXPECTED_STYLES)
        self.assertEqual(len(BQ.EXPECTED_STYLES), 10)
        by_style: dict[str, list[dict[str, str]]] = {}
        for row in rows:
            by_style.setdefault(row["style"], []).append(row)
            # v1.5.2: quick30 30/30 검수 완료
            self.assertEqual(row["approved"], "TRUE")
            self.assertEqual(row["reviewer"], "human_kimjaehyeon")
            self.assertEqual(row["current_provenance"], "human")
            self.assertEqual(row["current_reviewed_by_native"], "true")
        self.assertEqual(sum(1 for r in rows if r["edited_text"]), 8)
        self.assertEqual(set(by_style), set(BQ.EXPECTED_STYLES))
        for style, style_rows in by_style.items():
            self.assertEqual(len(style_rows), 3, style)
            self.assertEqual(sum(1 for r in style_rows if r["track"] == "rewrite"), 1, style)
            self.assertEqual(sum(1 for r in style_rows if r["track"] == "generative"), 2, style)
        # 추출된 record_id는 모두 실제 데이터에 있고 style·provenance가 일치
        index = AHG.index_records(DATA)
        for row in rows:
            self.assertIn(row["record_id"], index)
            rec = index[row["record_id"]][2]
            self.assertEqual(rec.get("style"), row["style"])
            self.assertEqual(rec.get("provenance"), "human")
            self.assertIs(rec.get("reviewed_by_native"), True)
            self.assertEqual(rec.get("text"), row["current_text"])

    def test_quick30_md_and_builder_check(self):
        md = QUICK_MD.read_text(encoding="utf-8")
        self.assertIn("핵심 말투 10종 × 3건 = 30건", md)
        self.assertEqual(md.count("### "), 30)
        for style in BQ.EXPECTED_STYLES:
            self.assertIn(f"## `{style}` (3건)", md)
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            rc = BQ.main(["--check"])
        self.assertEqual(rc, 0)

    def test_apply_human_golden_refuses_unapproved_quick30(self):
        # v1.5.2에서 실제 quick30 시트는 30/30 승인 완료 — 승인 0건 가드는 승인 열을 비운 임시 사본으로 확인한다.
        with QUICK_CSV.open(encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            cols = list(reader.fieldnames or [])
            rows = [dict(r) for r in reader]
        for r in rows:
            r["approved"] = ""
        with tempfile.TemporaryDirectory() as tmp:
            tmp_csv = Path(tmp) / "quick30_unapproved.csv"
            with tmp_csv.open("w", encoding="utf-8-sig", newline="") as f:
                w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
                w.writeheader()
                w.writerows(rows)
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                rc = AHG.main(["--input", str(tmp_csv), "--dry-run"])
        self.assertEqual(rc, 2)  # 승인 0건 → 무수정 exit 2


class ReleaseV132Tests(unittest.TestCase):
    def test_version_bumped_to_1_3_2_everywhere(self):
        citation = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
        self.assertIn("version: 1.5.2", citation)
        self.assertIn("date-released: 2026-12-29", citation)
        self.assertIn("v1.3.2 is a documentation, quality-audit and human-review-sheet maintenance", citation)
        self.assertIn("v1.3.1 is a native-Korean phrasing, register and dialect-naturalness polish", citation)
        self.assertIn('version = "1.5.2"', (ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        import ko_maltu

        self.assertEqual(ko_maltu.__version__, "1.5.2")
        import export_game_prompts as GP

        self.assertEqual(GP.DATA_VERSION, "v1.5.2")
        sample = json.loads((ROOT / "examples" / "game_prompts_sample.json").read_text(encoding="utf-8"))
        self.assertEqual(sample["data_version"], "v1.5.2")
        self.assertEqual(sample["prompt_count"], 12)

    def test_dataset_card_updated_and_stale_figures_fixed(self):
        card = (ROOT / "dataset_card" / "README.md").read_text(encoding="utf-8")
        heading_lines = [ln for ln in card.splitlines() if ln.startswith("**한국어 사람 말투 데이터셋 (")]
        self.assertEqual(len(heading_lines), 1)
        self.assertIn("(v1.5.2,", heading_lines[0])
        self.assertIn("버전 `v1.5.2`", card)
        self.assertIn("version = {v1.5.2}", card)
        self.assertNotIn("버전 `v1.3.1`", card)
        self.assertNotIn("version = {v1.3.1}", card)
        for needle in (
            "v1.3.2",
            "QUALITY_AUDIT_v1.3.2",
            "human_golden_quick30",
            "CHANGELOG.md",
            "configs` 16종",
            "10,866건",
            "| `service` | 서비스 이용 | 456 |",
            "| `seed/` (일상) | 165 | 18 | 2,588 / 2,970 = 87.1% |",
            "트랙 B 생성형 4,600건",
            "트랙 C 멀티턴 1,040대화",
        ):
            self.assertIn(needle, card, needle)
        for stale in ("3트랙 10,640건 카운트", "트랙 B 생성형 4,000건", "트랙 C 멀티턴 1,000대화", "1,828 / 2,214 = 82.6%"):
            self.assertNotIn(stale, card, stale)
        self.assertEqual(card.count("  - config_name: "), 16)

    def test_release_diff_artifact_v131_to_v132(self):
        md_path = EVAL / "archive" / "release_diff_v1.3.2.md"
        json_path = EVAL / "archive" / "release_diff_v1.3.2.json"
        self.assertTrue(md_path.exists())
        self.assertTrue(json_path.exists())
        d = json.loads(json_path.read_text(encoding="utf-8"))
        self.assertEqual(d["from_label"], "v1.3.1")
        self.assertEqual(d["to_label"], "v1.3.2")
        self.assertEqual(d["total"], {"prev": 10866, "cur": 10866, "delta": 0})
        self.assertEqual(d["files"]["added"], [])
        self.assertEqual(d["files"]["removed"], [])
        self.assertEqual(d["files"]["changed"], [])
        self.assertEqual(len(d["files"]["unchanged"]), 41)
        md = md_path.read_text(encoding="utf-8")
        self.assertIn("v1.3.1 → v1.3.2", md)
        self.assertIn("SHA256SUMS 기준 변경된 파일이 없습니다.", md)

    def test_data_workflow_and_benchmark_unchanged(self):
        errors, pairs, files = V.validate_dataset(DATA)
        self.assertEqual(errors, [])
        self.assertEqual(files, 39)
        tracks = ("rewrite", "generative", "multiturn", "long_horizon", "emotion_matrix", "adversarial")
        self.assertEqual(sum(len(pairs[k]) for k in tracks), 10866)
        prov = Counter(rec.get("provenance") for _t, _p, rec in _all_pairs())
        self.assertEqual(prov, Counter({"human": 108, "synthetic_edited": 10758}))
        self.assertEqual(sorted(p.name for p in (DATA / "human_regression").glob("*.jsonl")), ["golden_108_v1.5.1.jsonl"])  # v1.5.2: 검수 108건 골든 회귀 스냅샷 편입 (human_regression 쌍은 0건)
        # v1.4.0에서 데이터는 갱신됐지만 워크플로와 BENCHMARK는 그대로 둔다.
        old_wf = _git_show("v1.3.1:.github/workflows/validate.yml")
        old_bench = _git_show("v1.3.1:eval/BENCHMARK.md")
        if old_wf is None or old_bench is None:
            self.skipTest("git v1.3.1 ref unavailable")
        self.assertEqual(old_wf, (ROOT / ".github" / "workflows" / "validate.yml").read_text(encoding="utf-8"))
        self.assertEqual(old_bench, (EVAL / "BENCHMARK.md").read_text(encoding="utf-8"))
        self.assertIn("TBD", (EVAL / "BENCHMARK.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
