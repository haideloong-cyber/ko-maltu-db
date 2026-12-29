"""DX 문서·예제 회귀 테스트 — Colab 노트북 · 영문 README · examples · eval/archive 정리.

- `examples/quickstart_colab.ipynb` 유효 ipynb JSON·필수 단계 포함
- `examples/python_style_prompt.py --dry-run` 실행 (API 키 없이 OpenAI 호환 페이로드)
- `README.md` / `README.en.md` / `examples/README.md` 상대 링크 해석 + 언어 전환 링크 · Colab 배지
- `eval/archive/` 아카이브(31개 파일)와 `eval/` 루트의 현행 기준선 파일 유지
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = ROOT / "examples"
EVAL = ROOT / "eval"
ARCHIVE = EVAL / "archive"
COLAB_URL = "https://colab.research.google.com/github/haideloong-cyber/ko-maltu-db/blob/main/examples/quickstart_colab.ipynb"

ARCHIVED_FILE_COUNT = 65  # QUALITY_AUDIT v1.3.2~v1.5.9 (16, REWRITE_DRIFT 포함) + release_diff v1.0.0~v1.5.9 md/json (46) + archive README 제외
ARCHIVED_AUDITS = [
    "QUALITY_AUDIT_v1.3.2.md",
    "QUALITY_AUDIT_v1.4.0.md",
    "QUALITY_AUDIT_v1.4.1.md",
    "QUALITY_AUDIT_v1.4.2.md",
    "QUALITY_AUDIT_v1.4.3.md",
    "QUALITY_AUDIT_v1.4.4.md",
    "QUALITY_AUDIT_v1.5.0.md",
    "QUALITY_AUDIT_v1.5.1.md",
    "QUALITY_AUDIT_v1.5.2.md",
    "QUALITY_AUDIT_v1.5.3.md",
    "QUALITY_AUDIT_v1.5.4.md",
    "QUALITY_AUDIT_v1.5.5.md",
    "QUALITY_AUDIT_v1.5.6.md",
    "QUALITY_AUDIT_v1.5.7.md",
    "QUALITY_AUDIT_v1.5.8.md",
    "QUALITY_AUDIT_v1.5.9.md",
    "REWRITE_DRIFT_AUDIT_v1.5.3.md",
]
ARCHIVED_DIFF_VERSIONS = [
    "1.0.0", "1.0.1", "1.1.0", "1.1.1", "1.2.0", "1.2.1",
    "1.3.0", "1.3.1", "1.3.2", "1.4.0", "1.4.1", "1.4.2", "1.4.3", "1.4.4", "1.5.0", "1.5.1", "1.5.2", "1.5.3", "1.5.4", "1.5.5", "1.5.6", "1.5.7", "1.5.8", "1.5.9",
]
ACTIVE_EVAL_FILES = [
    "BENCHMARK.md",
    "RUBRIC.md",
    "LEAKAGE_REPORT.md",
    "leakage_report_v1.json",
    "HUMAN_GOLDEN_GUIDE.md",
    "HUMAN_REGRESSION_GUIDE.md",
    "PREDICTIONS_FORMAT.md",
    "QUALITY_AUDIT_v1.6.0.md",
    "audit_v1_6_0_summary.json",
    "release_diff_v1.6.0.md",
    "release_diff_v1.6.0.json",
    "human_golden_quick30.csv",
    "human_golden_quick30.md",
    "human_golden_candidates_styles_108.csv",
    "human_golden_candidates_styles_108.md",
    "unseen_60_rubric.jsonl",
    "unseen_60_reference.csv",
    "unseen_60_reference.md",
    "run_baseline.py",
]


def _relative_links(md_path: Path) -> list[str]:
    text = md_path.read_text(encoding="utf-8")
    targets = []
    for target in re.findall(r"\]\(([^)]+)\)", text):
        target = target.strip()
        if target.startswith(("http://", "https://", "mailto:", "#")):
            continue
        target = target.split("#", 1)[0]
        if target:
            targets.append(target)
    return targets


class ColabNotebookTests(unittest.TestCase):
    def test_notebook_is_valid_ipynb_json(self):
        nb_path = EXAMPLES / "quickstart_colab.ipynb"
        self.assertTrue(nb_path.exists())
        nb = json.loads(nb_path.read_text(encoding="utf-8"))
        self.assertEqual(nb["nbformat"], 4)
        self.assertGreaterEqual(nb["nbformat_minor"], 4)
        self.assertIn("kernelspec", nb["metadata"])
        self.assertIn("language_info", nb["metadata"])
        cells = nb["cells"]
        self.assertGreaterEqual(len(cells), 8)
        for cell in cells:
            self.assertIn(cell["cell_type"], ("markdown", "code"))
            self.assertIsInstance(cell["source"], list)
            if cell["cell_type"] == "code":
                self.assertIn("outputs", cell)
                self.assertIn("execution_count", cell)

    def test_notebook_covers_required_steps(self):
        nb = json.loads((EXAMPLES / "quickstart_colab.ipynb").read_text(encoding="utf-8"))
        body = "\n".join("".join(c["source"]) for c in nb["cells"])
        for needle in (
            "snapshot_download",
            "haideloong-cyber/ko-maltu-db",
            "dpo_train_balanced.part",
            "f4a5effbf3ccfdec704caec9ae7144962d84d7afb2af062ee5364f8b3fe2e291",
            "ko_maltu_db.jsonl",
            "sft_openai.jsonl",
            "eval_sheet.py",
            "Qwen/Qwen2.5-7B-Instruct",
            "LoraConfig",
            "synthetic_edited",
        ):
            self.assertIn(needle, body, needle)


class ReadmeAndLinksTests(unittest.TestCase):
    def test_readme_has_colab_badge_and_language_switch(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn(COLAB_URL, readme)
        self.assertIn("](README.en.md)", readme)
        self.assertIn("https://colab.research.google.com/assets/colab-badge.svg", readme)
        # eval/BENCHMARK.md는 TBD 템플릿으로 고정(기존 기간 가드 테스트가 바이트 동일성을 검증) — 수정하지 않는다.
        bench = (EVAL / "BENCHMARK.md").read_text(encoding="utf-8")
        for needle in ("eval_predictions.py", "PREDICTIONS_FORMAT.md", "TBD", "아직 미실행"):
            self.assertIn(needle, bench, needle)

    def test_english_readme_content(self):
        en = (ROOT / "README.en.md").read_text(encoding="utf-8")
        self.assertIn("](README.md)", en)
        self.assertIn(COLAB_URL, en)
        for needle in (
            "What is `ko-maltu-db`",
            "10,866",
            "39",
            "36",
            "100",
            "v1.5.3",
            "synthetic_edited",
            "human golden review completed: 108 human-reviewed golden records across all 36 styles!",
            "dpo_train_balanced.part",
            "f4a5effbf3ccfdec704caec9ae7144962d84d7afb2af062ee5364f8b3fe2e291",
            "load_dataset",
            "CC-BY-4.0",
            "MIT",
            "@dataset{ko_maltu_db_2026",
        ):
            self.assertIn(needle, en, needle)

    def test_relative_links_resolve(self):
        for md in (ROOT / "README.md", ROOT / "README.en.md", EXAMPLES / "README.md", EVAL / "archive" / "README.md"):
            self.assertTrue(md.exists(), md)
            for target in _relative_links(md):
                path = (md.parent / target).resolve()
                self.assertTrue(path.exists(), f"{md.name}: broken link {target}")
                self.assertTrue(str(path).startswith(str(ROOT.resolve())), f"{md.name}: link escapes repo {target}")

    def test_no_duplicate_sections_or_rows_in_readme(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertEqual(readme.count("### Hugging Face `dpo_train_balanced` 분할 파일"), 1)
        self.assertEqual(readme.count("| DPO 대용량 분할 (HF 업로더 한도) |"), 1)


class StylePromptExampleTests(unittest.TestCase):
    def _run(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(EXAMPLES / "python_style_prompt.py"), *args],
            capture_output=True,
            text=True,
            cwd=str(ROOT),
        )

    def test_dry_run_sample_style_returns_openai_payload(self):
        res = self._run("--style", "polite_neutral", "--dry-run")
        self.assertEqual(res.returncode, 0, res.stderr)
        payload = json.loads(res.stdout)
        self.assertIn("model", payload)
        self.assertEqual([m["role"] for m in payload["messages"]], ["system", "user"])
        self.assertIn("polite_neutral", payload["messages"][0]["content"])
        self.assertIn("dry-run", res.stderr)
        self.assertNotIn("sk-", res.stdout)

    def test_dry_run_styles_outside_sample_fall_back_to_ko_maltu(self):
        sample = json.loads((EXAMPLES / "game_prompts_sample.json").read_text(encoding="utf-8"))
        sample_styles = {p["style"] for p in sample["prompts"]}
        for style in ("polite_warm", "boss_oldschool", "dialect_gyeongsang"):
            self.assertNotIn(style, sample_styles, "샘플에 없는 말투여야 fallback 경로를 검증한다")
            res = self._run("--style", style, "--user", "테스트 발화", "--dry-run")
            self.assertEqual(res.returncode, 0, res.stderr)
            payload = json.loads(res.stdout)
            self.assertEqual(payload["messages"][1]["content"], "테스트 발화")
            self.assertIn(style, payload["messages"][0]["content"])
            self.assertIn("ko_maltu.get_prompt_bundle", res.stderr)

    def test_unknown_style_and_send_without_key_fail_cleanly(self):
        res = self._run("--style", "no_such_style_xyz", "--dry-run")
        self.assertEqual(res.returncode, 2)
        res = self._run("--style", "polite_neutral", "--send")
        self.assertEqual(res.returncode, 2)
        self.assertIn("OPENAI_API_KEY", res.stderr)

    def test_examples_readme_lists_all_examples(self):
        readme = (EXAMPLES / "README.md").read_text(encoding="utf-8")
        for needle in ("quickstart_colab.ipynb", "python_style_prompt.py", "game_prompts_sample.json", "human_regression_template.jsonl"):
            self.assertIn(needle, readme, needle)


class EvalArchiveTests(unittest.TestCase):
    def test_archive_contains_old_audits_and_diffs(self):
        self.assertTrue(ARCHIVE.is_dir())
        self.assertTrue((ARCHIVE / "README.md").exists())
        archived = [p for p in ARCHIVE.iterdir() if p.is_file() and p.name != "README.md"]
        self.assertEqual(len(archived), ARCHIVED_FILE_COUNT)
        for name in ARCHIVED_AUDITS:
            self.assertTrue((ARCHIVE / name).exists(), name)
            self.assertFalse((EVAL / name).exists(), f"{name} should live only in eval/archive")
        for version in ARCHIVED_DIFF_VERSIONS:
            for ext in ("md", "json"):
                name = f"release_diff_v{version}.{ext}"
                self.assertTrue((ARCHIVE / name).exists(), name)
                self.assertFalse((EVAL / name).exists(), f"{name} should live only in eval/archive")

    def test_active_eval_root_files_kept(self):
        for name in ACTIVE_EVAL_FILES:
            self.assertTrue((EVAL / name).exists(), name)

    def test_docs_reference_archive_paths_only(self):
        old = re.compile(
            r"eval/(?!archive/)(QUALITY_AUDIT_v1\.(?:3\.2|4\.[0-4])\.md|"
            r"release_diff_v(?:1\.0\.[01]|1\.1\.[01]|1\.2\.[01]|1\.3\.[012]|1\.4\.[01234])\.(?:md|json))"
        )
        for path in (
            ROOT / "README.md",
            ROOT / "README.en.md",
            ROOT / "CHANGELOG.md",
            ROOT / "CONTRIBUTING.md",
            ROOT / "CITATION.cff",
            ROOT / "dataset_card" / "README.md",
            ROOT / "docs" / "TOOLS.md",
            ROOT / "docs" / "DATA_REFERENCE.md",
        ):
            text = path.read_text(encoding="utf-8")
            self.assertIsNone(old.search(text), f"{path.relative_to(ROOT)} still points to pre-archive eval path")


if __name__ == "__main__":
    unittest.main()
