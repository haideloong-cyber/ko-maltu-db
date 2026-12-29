#!/usr/bin/env python3
"""v1.0.1 테스트.

- CITATION.cff (CFF 1.2.0) 메타데이터 검증
- examples/game_prompts_sample.json 추적 샘플 검증(재생성 일치·문서 참조)
- dataset_card/README.md Hugging Face YAML frontmatter `configs` 13종 검증
- 인간 검수용 골든 후보 108건 시트·60건 평가 레퍼런스 검증
- scripts/apply_human_golden.py 승인 가드·dry-run·반영·SHA256SUMS 갱신 검증
- 문서·provenance 유지(human 0건) 검증

    python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import csv
import datetime as dt
import hashlib
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "eval"))

import apply_human_golden as AHG  # noqa: E402
import build_human_golden_candidates as BGC  # noqa: E402
import export_game_prompts as GP  # noqa: E402

try:  # PyYAML은 CI에 없을 수 있으므로 fallback 파서를 둔다.
    import yaml  # type: ignore
except ImportError:  # pragma: no cover
    yaml = None

DATA = ROOT / "data"
EVAL = ROOT / "eval"
CARD = ROOT / "dataset_card" / "README.md"

# 2026-12-23 Hugging Face 저장소 루트(https://huggingface.co/datasets/haideloong-cyber/ko-maltu-db/tree/main)
# 에 실제로 올라가 있는 JSONL 13개와 1:1로 맞춘다.
# v1.2.0: Hugging Face 저장소 루트에 실제로 올라가 있는 JSONL 16개 (v1.1.0 신규 3트랙 포함)
LIVE_HF_JSONL = [
    "ko_maltu_db.jsonl",
    "native_ko_v1.jsonl",
    "conversations_v1.jsonl",
    "long_horizon_v11.jsonl",
    "emotion_matrix_v11.jsonl",
    "noise_oof_defense_v11.jsonl",
    "virtual_sheets_train.jsonl",
    "virtual_sheets_eval_unseen.jsonl",
    "sft_openai.jsonl",
    "sft_sharegpt.jsonl",
    "sft_sheet_train_openai.jsonl",
    "sft_sheet_eval_unseen_openai.jsonl",
    "dpo_stage1_translationese.jsonl",
    "dpo_stage2_sheet_compliance.jsonl",
    "dpo_eval_unseen_balanced.jsonl",
    "unseen_60_rubric.jsonl",
]
EXPECTED_CONFIGS = {
    "default": ("ko_maltu_db.jsonl", "train"),
    "generative": ("native_ko_v1.jsonl", "train"),
    "multiturn": ("conversations_v1.jsonl", "train"),
    "long_horizon_v11": ("long_horizon_v11.jsonl", "train"),
    "emotion_matrix_v11": ("emotion_matrix_v11.jsonl", "train"),
    "noise_oof_defense_v11": ("noise_oof_defense_v11.jsonl", "train"),
    "character_sheets_train": ("virtual_sheets_train.jsonl", "train"),
    "character_sheets_eval_unseen": ("virtual_sheets_eval_unseen.jsonl", "eval_unseen"),
    "sft_openai": ("sft_openai.jsonl", "train"),
    "sft_sharegpt": ("sft_sharegpt.jsonl", "train"),
    "sft_sheet_train_openai": ("sft_sheet_train_openai.jsonl", "train"),
    "sft_sheet_eval_unseen_openai": ("sft_sheet_eval_unseen_openai.jsonl", "eval_unseen"),
    "dpo_stage1_translationese": ("dpo_stage1_translationese.jsonl", "train"),
    "dpo_stage2_sheet_compliance": ("dpo_stage2_sheet_compliance.jsonl", "train"),
    "dpo_eval_unseen_balanced": ("dpo_eval_unseen_balanced.jsonl", "eval_unseen"),
    "unseen_60_rubric": ("unseen_60_rubric.jsonl", "eval"),
}


def _frontmatter(text: str) -> str:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise AssertionError("YAML frontmatter does not start with ---")
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            return "\n".join(lines[1:idx])
    raise AssertionError("YAML frontmatter closing --- not found")


def _parse_hf_configs(text: str) -> list[dict]:
    fm = _frontmatter(text)
    if yaml is not None:
        data = yaml.safe_load(fm)
        return list(data.get("configs", []))
    # fallback: dataset_card의 configs 구조만 최소 파싱
    configs: list[dict] = []
    in_configs = False
    current: dict | None = None
    for raw in fm.splitlines():
        stripped = raw.strip()
        if stripped == "configs:":
            in_configs = True
            continue
        if in_configs and raw and not raw.startswith(" "):
            break
        if not in_configs:
            continue
        if stripped.startswith("- config_name:"):
            current = {"config_name": stripped.split(":", 1)[1].strip(), "data_files": []}
            configs.append(current)
        elif stripped.startswith("- split:") and current is not None:
            current["data_files"].append({"split": stripped.split(":", 1)[1].strip()})
        elif stripped.startswith("path:") and current is not None and current["data_files"]:
            current["data_files"][-1]["path"] = stripped.split(":", 1)[1].strip()
    return configs


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def _write_jsonl(path: Path, records: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for rec in records:
            f.write(json.dumps(rec, ensure_ascii=False, separators=(",", ":")) + "\n")


def _rw_record(rid: str, text: str, base_text: str = "원문", provenance: str = "synthetic_edited") -> dict:
    return {
        "id": rid,
        "group_id": rid.split("_")[0],
        "domain": "daily",
        "category": "테스트",
        "situation": "테스트 상황",
        "channel": "chat",
        "relationship": "친구",
        "emotion": "편안함",
        "style": "casual_friend",
        "base_text": base_text,
        "text": text,
        "avoid_examples": ["나쁜 표현"],
        "source": "original_seed",
        "verified": True,
        "provenance": provenance,
    }


def _gen_record(rid: str, text: str, provenance: str = "synthetic_edited") -> dict:
    return {
        "id": rid,
        "record_type": "generative",
        "domain": "daily",
        "category": "테스트",
        "situation": "테스트 상황",
        "intent": "테스트",
        "channel": "chat",
        "relationship": "친구",
        "emotion": "편안함",
        "tension": "low",
        "style": "casual_friend",
        "text": text,
        "features": ["주어 생략"],
        "avoid_examples": ["나쁜 표현"],
        "source": "original_seed",
        "verified": True,
        "provenance": provenance,
    }


def _mt_record(rid: str, provenance: str = "synthetic_edited") -> dict:
    return {
        "id": rid,
        "record_type": "multiturn",
        "domain": "daily",
        "category": "테스트",
        "situation": "테스트 상황",
        "channel": "chat",
        "participants": ["A", "B"],
        "style_shift": False,
        "turns": [
            {"turn": 1, "speaker": "A", "style": "casual_friend", "emotion": "편안함", "tension": "low", "text": "안녕"},
            {"turn": 2, "speaker": "B", "style": "casual_friend", "emotion": "편안함", "tension": "low", "text": "어, 왔어"},
        ],
        "avoid_examples": ["나쁜 표현"],
        "source": "original_seed",
        "verified": True,
        "provenance": provenance,
    }


class CitationCffTests(unittest.TestCase):
    def test_citation_cff_exists_and_has_required_metadata(self):
        path = ROOT / "CITATION.cff"
        self.assertTrue(path.exists())
        text = path.read_text(encoding="utf-8")
        self.assertIn("https://huggingface.co/datasets/haideloong-cyber/ko-maltu-db", text)
        self.assertIn("https://github.com/haideloong-cyber/ko-maltu-db", text)
        if yaml is None:
            for needle in (
                "cff-version: 1.2.0",
                "family-names: Kim",
                "given-names: Jaehyeon",
                "alias: haideloong-cyber",
                "license: CC-BY-4.0",
                "version: 1.5.5",
                "date-released: 2026-12-29",
            ):
                self.assertIn(needle, text)
            return
        data = yaml.safe_load(text)
        self.assertEqual(str(data["cff-version"]), "1.2.0")
        self.assertEqual(data["type"], "dataset")
        self.assertIn("ko-maltu-db", data["title"])
        self.assertEqual(data["license"], "CC-BY-4.0")
        self.assertEqual(str(data["version"]), "1.5.5")
        released = data["date-released"]
        if isinstance(released, (dt.date, dt.datetime)):
            self.assertEqual(released.isoformat()[:10], "2026-12-29")
        else:
            self.assertEqual(str(released), "2026-12-29")
        self.assertEqual(data["url"], "https://github.com/haideloong-cyber/ko-maltu-db")
        author = data["authors"][0]
        self.assertEqual(author["family-names"], "Kim")
        self.assertEqual(author["given-names"], "Jaehyeon")
        self.assertEqual(author["alias"], "haideloong-cyber")
        values = [str(i.get("value", "")) for i in data.get("identifiers", [])]
        self.assertIn("https://huggingface.co/datasets/haideloong-cyber/ko-maltu-db", values)


class ExamplesSampleTests(unittest.TestCase):
    def test_examples_sample_exists_and_matches_regeneration(self):
        sample = ROOT / "examples" / "game_prompts_sample.json"
        self.assertTrue(sample.exists(), "examples/game_prompts_sample.json must be tracked")
        self.assertLess(sample.stat().st_size, 200_000)
        data = json.loads(sample.read_text(encoding="utf-8"))
        self.assertEqual(data["schema"], "ko-maltu-db-game-prompts")
        self.assertEqual(data["data_version"], "v1.5.5")
        self.assertEqual(data["prompt_count"], 12)
        self.assertEqual(len(data["prompts"]), 12)
        self.assertEqual([p["sheet_id"] for p in data["prompts"]], GP.SAMPLE_SHEET_IDS.split(","))
        for p in data["prompts"]:
            self.assertEqual(len(p["few_shot_examples"]), 4)
            self.assertTrue(p["system_prompt"])

        regenerated = GP.generate_presets(
            split="all",
            sheet_ids=GP.SAMPLE_SHEET_IDS.split(","),
            examples_count=4,
            seed=42,
        )
        self.assertEqual(data, regenerated)

    def test_cli_default_out_is_backwards_compatible_and_sample_path_is_documented(self):
        self.assertEqual(GP.DEFAULT_OUT, ROOT / "dist" / "game_prompts.json")
        self.assertEqual(GP.SAMPLE_OUT, ROOT / "examples" / "game_prompts_sample.json")
        self.assertEqual(GP.DATA_VERSION, "v1.5.5")
        for rel in ("README.md", "CONTRIBUTING.md", "scripts/export_game_prompts.py"):
            text = (ROOT / rel).read_text(encoding="utf-8")
            self.assertIn("examples/game_prompts_sample.json", text, rel)
        readme = (ROOT / "README.md").read_text(encoding="utf-8") + "\n" + (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertNotIn("--out dist/game_prompts_sample.json", readme)
        contrib = (ROOT / "CONTRIBUTING.md").read_text(encoding="utf-8")
        self.assertNotIn("`dist/game_prompts_sample.json`", contrib)

    def test_cli_still_accepts_explicit_out_flag(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "p.json"
            with redirect_stdout(io.StringIO()):
                rc = GP.main(["--sheet-ids", "cs001,cs002", "--examples", "4", "--out", str(out)])
            self.assertEqual(rc, 0)
            data = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(data["prompt_count"], 2)


class HfCardConfigTests(unittest.TestCase):
    def test_yaml_configs_match_live_files(self):
        text = CARD.read_text(encoding="utf-8")
        configs = _parse_hf_configs(text)
        self.assertEqual(len(configs), 16)
        names = [c["config_name"] for c in configs]
        self.assertEqual(names[0], "default")
        self.assertEqual(len(set(names)), 16)
        self.assertEqual(set(names), set(EXPECTED_CONFIGS))
        paths_seen: list[str] = []
        for c in configs:
            name = c["config_name"]
            files = c["data_files"]
            self.assertEqual(len(files), 1, name)
            self.assertEqual(files[0]["path"], EXPECTED_CONFIGS[name][0], name)
            self.assertEqual(files[0]["split"], EXPECTED_CONFIGS[name][1], name)
            paths_seen.append(files[0]["path"])
        self.assertEqual(sorted(paths_seen), sorted(LIVE_HF_JSONL))
        default = configs[0]
        self.assertEqual(default["data_files"], [{"split": "train", "path": "ko_maltu_db.jsonl"}])

    def test_card_documents_usage_configs_and_human_review(self):
        text = CARD.read_text(encoding="utf-8")
        for needle in (
            "v1.0.1",
            "configs",
            "ko_maltu_db.jsonl",
            "native_ko_v1.jsonl",
            "conversations_v1.jsonl",
            "unseen_60_rubric.jsonl",
            "sft_openai.jsonl",
            "dpo_eval_unseen_balanced.jsonl",
            "load_dataset(\"haideloong-cyber/ko-maltu-db\")",
            "human_golden_candidates_styles_108.csv",
            "HUMAN_GOLDEN_GUIDE.md",
            "CITATION.cff",
        ):
            self.assertIn(needle, text, needle)
        # 기존 v1.0.0 문서 검증 needle 유지
        for needle in ("v1.0.0", "provenance", "synthetic_edited", "0.92"):
            self.assertIn(needle, text, needle)

    def test_dist_readme_matches_card_when_present(self):
        dist_readme = ROOT / "dist" / "README.md"
        if not dist_readme.exists():
            self.skipTest("dist/ not generated in this environment")
        self.assertEqual(dist_readme.read_text(encoding="utf-8"), CARD.read_text(encoding="utf-8"))


class HumanGoldenSheetTests(unittest.TestCase):
    def test_candidate_csv_has_108_rows_3_per_style_and_diverse_fields(self):
        rows = _read_csv(EVAL / "human_golden_candidates_styles_108.csv")
        self.assertEqual(len(rows), 108)
        self.assertEqual(len({r["record_id"] for r in rows}), 108)
        self.assertEqual(len({r["style"] for r in rows}), 36)
        required_cols = {
            "record_id", "track", "source_file", "style", "domain", "channel",
            "situation", "base_text", "current_text", "avoid_examples",
            "current_provenance", "approved", "edited_text", "reviewer", "review_notes",
        }
        self.assertTrue(required_cols.issubset(rows[0].keys()))
        by_style: dict[str, list[dict[str, str]]] = {}
        for row in rows:
            by_style.setdefault(row["style"], []).append(row)
            self.assertEqual(row["track"] in ("rewrite", "generative"), True)
            self.assertTrue(row["current_text"])
            self.assertTrue(row["avoid_examples"])
            self.assertEqual(row["current_provenance"], "human")
            self.assertEqual(row["approved"], "TRUE")
            self.assertEqual(row["reviewer"], "human_kimjaehyeon")
        self.assertEqual(sum(1 for r in rows if r["edited_text"]), 14)
        self.assertEqual(sum(1 for r in rows if r["review_notes"]), 22)  # v1.5.2: 역할 반전 교정 8건 중 신규 7 + 기존 14
        for style, style_rows in by_style.items():
            self.assertEqual(len(style_rows), 3, style)
            self.assertEqual(sum(1 for r in style_rows if r["track"] == "rewrite"), 1, style)
            self.assertEqual(sum(1 for r in style_rows if r["track"] == "generative"), 2, style)
            self.assertGreaterEqual(len({r["channel"] for r in style_rows}), 2, style)
        # 채널 다양성: 전체 3채널이 모두 포함
        self.assertEqual({r["channel"] for r in rows}, {"spoken", "chat", "email"})
        self.assertTrue(any(r["persona"] for r in rows))
        self.assertTrue(any(r["region"] and r["region"] != "standard" for r in rows))

    def test_candidate_record_ids_exist_in_data_and_are_not_human(self):
        index = AHG.index_records(DATA)
        rows = _read_csv(EVAL / "human_golden_candidates_styles_108.csv")
        for row in rows:
            self.assertIn(row["record_id"], index)
            rec = index[row["record_id"]][2]
            # v1.5.2에서 108건 전부 사람 검수 완료 → human + reviewed_by_native
            self.assertEqual(rec.get("provenance"), "human")
            self.assertIs(rec.get("reviewed_by_native"), True)
            self.assertEqual(rec.get("style"), row["style"])
            self.assertEqual(rec.get("text"), row["current_text"])

    def test_markdown_preview_and_generated_artifacts_are_up_to_date(self):
        md = (EVAL / "human_golden_candidates_styles_108.md").read_text(encoding="utf-8")
        self.assertIn("36개 말투 × 3건 = 108건", md)
        self.assertEqual(md.count("### "), 108)
        for style in {r["style"] for r in _read_csv(EVAL / "human_golden_candidates_styles_108.csv")}:
            self.assertIn(f"## `{style}` (3건)", md)
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            rc = BGC.main(["--check"])
        self.assertEqual(rc, 0)

    def test_unseen_60_reference_matches_rubric(self):
        rubric = [
            json.loads(line)
            for line in (EVAL / "unseen_60_rubric.jsonl").read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        self.assertEqual(len(rubric), 60)
        rows = _read_csv(EVAL / "unseen_60_reference.csv")
        self.assertEqual(len(rows), 60)
        self.assertEqual([r["eval_id"] for r in rows], [r["eval_id"] for r in rubric])
        self.assertEqual([r["sheet_id"] for r in rows], [r["sheet_id"] for r in rubric])
        md = (EVAL / "unseen_60_reference.md").read_text(encoding="utf-8")
        for rec in rubric:
            self.assertIn(rec["eval_id"], md)

    def test_no_record_has_been_auto_stamped_human(self):
        human_ids = set()
        total = 0
        for path in sorted(DATA.rglob("*.jsonl")):
            if "human_regression" in path.parts:  # v1.5.2: 골든 회귀 스냅샷(108)은 본 데이터 카운트 제외
                continue
            for line in path.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                rec = json.loads(line)
                total += 1
                if rec.get("provenance") == "human":
                    human_ids.add(rec.get("id"))
        self.assertEqual(total, 10966)
        self.assertEqual(len(human_ids), 108)
        # 자동 스탬프가 아니라 CSV에서 108/108 승인된 그 108건만 human이다
        rows = _read_csv(EVAL / "human_golden_candidates_styles_108.csv")
        self.assertEqual(human_ids, {r["record_id"] for r in rows})
        self.assertTrue(all(r["approved"] == "TRUE" for r in rows))

    def test_guide_and_readme_link_human_golden_workflow(self):
        guide = (EVAL / "HUMAN_GOLDEN_GUIDE.md").read_text(encoding="utf-8")
        for needle in (
            "apply_human_golden.py",
            "--dry-run",
            "approved",
            "edited_text",
            "reviewed_by_native",
            "provenance: \"human\"",
            "SHA256SUMS",
            "HUMAN_GOLDEN_GUIDE.md",
        ):
            self.assertIn(needle, guide)
        readme = (ROOT / "README.md").read_text(encoding="utf-8") + "\n" + (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        for needle in (
            "v1.0.1",
            "CITATION.cff",
            "examples/game_prompts_sample.json",
            "eval/human_golden_candidates_styles_108.csv",
            "eval/unseen_60_reference.csv",
            "scripts/apply_human_golden.py",
            "eval/HUMAN_GOLDEN_GUIDE.md",
            "configs` 13종",
        ):
            self.assertIn(needle, readme, needle)
        self.assertIn("HUMAN_GOLDEN_GUIDE.md", readme)


class ReleaseDiffV101Tests(unittest.TestCase):
    def test_release_diff_artifact_v100_to_v101(self):
        md_path = EVAL / "archive" / "release_diff_v1.0.1.md"
        json_path = EVAL / "archive" / "release_diff_v1.0.1.json"
        self.assertTrue(md_path.exists())
        self.assertTrue(json_path.exists())
        d = json.loads(json_path.read_text(encoding="utf-8"))
        self.assertEqual(d["from_label"], "v1.0.0")
        self.assertEqual(d["to_label"], "v1.0.1")
        self.assertEqual(d["total"], {"prev": 10640, "cur": 10640, "delta": 0})
        self.assertEqual(d["files"]["added"], [])
        self.assertEqual(d["files"]["removed"], [])
        self.assertEqual(d["files"]["changed"], [])
        self.assertEqual(d["files"]["unchanged"].__len__(), 38)
        md = md_path.read_text(encoding="utf-8")
        self.assertIn("v1.0.0 → v1.0.1", md)
        self.assertIn("SHA256SUMS 기준 변경된 파일이 없습니다.", md)


class ApplyHumanGoldenTests(unittest.TestCase):
    def _make_fixture(self, tmp: Path) -> tuple[Path, Path, dict[str, Path]]:
        data = tmp / "data"
        files = {
            "rw": data / "seed" / "a.jsonl",
            "gen": data / "generative" / "b.jsonl",
            "mt": data / "multiturn" / "c.jsonl",
        }
        _write_jsonl(files["rw"], [_rw_record("r1_casual_friend", "기존 대사 1"), _rw_record("r2_casual_friend", "기존 대사 2")])
        _write_jsonl(files["gen"], [_gen_record("g1_casual_friend", "기존 생성 대사")])
        _write_jsonl(files["mt"], [_mt_record("m1")])
        sha = data / "SHA256SUMS"
        sha.parent.mkdir(parents=True, exist_ok=True)
        lines = []
        for p in files.values():
            lines.append(f"{_sha256(p)}  {p.as_posix()}")
        sha.write_text("\n".join(sorted(lines)) + "\n", encoding="utf-8")
        return data, sha, files

    def _write_csv(self, path: Path, rows: list[dict[str, str]]) -> Path:
        cols = ["record_id", "approved", "edited_text", "reviewer", "review_notes"]
        with path.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
            writer.writeheader()
            for row in rows:
                writer.writerow({c: row.get(c, "") for c in cols})
        return path

    def _run(self, args: list[str]) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            rc = AHG.main(args)
        return rc, out.getvalue(), err.getvalue()

    def test_dry_run_does_not_modify_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            data, sha, files = self._make_fixture(t)
            before = {k: v.read_bytes() for k, v in files.items()}
            sha_before = sha.read_bytes()
            csv_path = self._write_csv(
                t / "review.csv",
                [{"record_id": "r1_casual_friend", "approved": "TRUE", "edited_text": "사람이 고친 대사 1"}],
            )
            rc, out, _ = self._run(
                ["--input", str(csv_path), "--data-dir", str(data), "--sha256", str(sha), "--dry-run"]
            )
            self.assertEqual(rc, 0)
            self.assertIn("mark+edit", out)
            self.assertIn("no files written", out)
            for k, v in files.items():
                self.assertEqual(v.read_bytes(), before[k], k)
            self.assertEqual(sha.read_bytes(), sha_before)

    def test_unapproved_rows_only_refuses_with_exit_2_and_no_writes(self):
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            data, sha, files = self._make_fixture(t)
            before = {k: v.read_bytes() for k, v in files.items()}
            csv_path = self._write_csv(
                t / "review.csv",
                [
                    {"record_id": "r1_casual_friend", "approved": "", "edited_text": "무시될 수정"},
                    {"record_id": "r2_casual_friend", "approved": "false", "edited_text": "무시될 수정 2"},
                    {"record_id": "g1_casual_friend", "approved": "0"},
                ],
            )
            rc, _, err = self._run(["--input", str(csv_path), "--data-dir", str(data), "--sha256", str(sha)])
            self.assertEqual(rc, 2)
            self.assertIn("REFUSED", err)
            for k, v in files.items():
                self.assertEqual(v.read_bytes(), before[k], k)

    def test_apply_marks_approved_row_updates_text_and_sha256_and_is_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            data, sha, files = self._make_fixture(t)
            gen_before = files["gen"].read_bytes()
            mt_before = files["mt"].read_bytes()
            old_rw_sha = _sha256(files["rw"])
            csv_path = self._write_csv(
                t / "review.csv",
                [
                    {"record_id": "r1_casual_friend", "approved": "TRUE", "edited_text": "사람이 고친 대사 1", "reviewer": "김재현"},
                    {"record_id": "r2_casual_friend", "approved": "", "edited_text": "적용되면 안 됨"},
                    {"record_id": "g1_casual_friend", "approved": "no"},
                ],
            )
            rc, out, err = self._run(["--input", str(csv_path), "--data-dir", str(data), "--sha256", str(sha)])
            self.assertEqual(rc, 0, err)
            self.assertIn("mark+edit", out)
            self.assertIn("Updated SHA256SUMS", out)

            lines = files["rw"].read_text(encoding="utf-8").splitlines()
            r1 = json.loads(lines[0])
            r2 = json.loads(lines[1])
            self.assertEqual(r1["text"], "사람이 고친 대사 1")
            self.assertEqual(r1["provenance"], "human")
            self.assertIs(r1["reviewed_by_native"], True)
            self.assertEqual(r2["text"], "기존 대사 2")
            self.assertEqual(r2["provenance"], "synthetic_edited")
            self.assertNotIn("reviewed_by_native", r2)
            # 변경되지 않은 줄·다른 파일은 원문 그대로
            self.assertEqual(lines[1], json.dumps(r2, ensure_ascii=False, separators=(",", ":")))
            self.assertEqual(files["gen"].read_bytes(), gen_before)
            self.assertEqual(files["mt"].read_bytes(), mt_before)
            # SHA256SUMS 갱신 확인
            sha_text = sha.read_text(encoding="utf-8")
            self.assertIn(f"{_sha256(files['rw'])}  {files['rw'].as_posix()}", sha_text)
            self.assertNotIn(old_rw_sha, sha_text)

            # 멱등: 두 번째 실행은 already human, 파일 내용 동일
            after_first = files["rw"].read_bytes()
            rc2, out2, _ = self._run(["--input", str(csv_path), "--data-dir", str(data), "--sha256", str(sha)])
            self.assertEqual(rc2, 0)
            self.assertIn("already human", out2)
            self.assertEqual(files["rw"].read_bytes(), after_first)

    def test_approved_without_edited_text_keeps_text_and_marks_human(self):
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            data, sha, files = self._make_fixture(t)
            csv_path = self._write_csv(
                t / "review.csv",
                [{"record_id": "g1_casual_friend", "approved": "승인", "edited_text": ""}],
            )
            rc, out, err = self._run(["--input", str(csv_path), "--data-dir", str(data), "--sha256", str(sha)])
            self.assertEqual(rc, 0, err)
            rec = json.loads(files["gen"].read_text(encoding="utf-8").splitlines()[0])
            self.assertEqual(rec["text"], "기존 생성 대사")
            self.assertEqual(rec["provenance"], "human")
            self.assertIs(rec["reviewed_by_native"], True)

    def test_jsonl_input_and_boolean_approval(self):
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            data, sha, files = self._make_fixture(t)
            jsonl = t / "review.jsonl"
            jsonl.write_text(
                "\n".join(
                    [
                        json.dumps({"record_id": "r1_casual_friend", "approved": True, "edited_text": "JSONL 수정 대사"}, ensure_ascii=False),
                        json.dumps({"record_id": "r2_casual_friend", "approved": False}, ensure_ascii=False),
                    ]
                )
                + "\n",
                encoding="utf-8",
            )
            rc, _, err = self._run(["--input", str(jsonl), "--data-dir", str(data), "--sha256", str(sha)])
            self.assertEqual(rc, 0, err)
            recs = [json.loads(l) for l in files["rw"].read_text(encoding="utf-8").splitlines()]
            self.assertEqual(recs[0]["text"], "JSONL 수정 대사")
            self.assertEqual(recs[0]["provenance"], "human")
            self.assertEqual(recs[1]["provenance"], "synthetic_edited")

    def test_errors_abort_without_writing(self):
        cases = [
            # (rows, expected_error_substring)
            ([{"record_id": "nope_casual_friend", "approved": "TRUE"}], "not found"),
            ([{"record_id": "m1", "approved": "TRUE"}], "no top-level 'text'"),
            ([{"record_id": "r1_casual_friend", "approved": "TRUE", "edited_text": "원문"}], "equals base_text"),
            ([{"record_id": "r1_casual_friend", "approved": "TRUE", "edited_text": "가"}], "too short"),
            (
                [
                    {"record_id": "r1_casual_friend", "approved": "TRUE"},
                    {"record_id": "r1_casual_friend", "approved": "1"},
                ],
                "duplicate approved record_id",
            ),
        ]
        for rows, needle in cases:
            with tempfile.TemporaryDirectory() as tmp:
                t = Path(tmp)
                data, sha, files = self._make_fixture(t)
                before = {k: v.read_bytes() for k, v in files.items()}
                csv_path = self._write_csv(t / "review.csv", rows)
                rc, _, err = self._run(["--input", str(csv_path), "--data-dir", str(data), "--sha256", str(sha)])
                self.assertEqual(rc, 1, needle)
                self.assertIn(needle, err)
                for k, v in files.items():
                    self.assertEqual(v.read_bytes(), before[k], (needle, k))


if __name__ == "__main__":
    unittest.main(verbosity=2)
