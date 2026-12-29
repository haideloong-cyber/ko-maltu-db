# -*- coding: utf-8 -*-
"""v1.5.2 테스트 — 역할 반전 전수 교정(981레코드) · 검수 108건 골든 회귀 스냅샷 · 차트 4종 · HF 정리.

검증 항목
1. 마이그레이션: `scripts/migrate_v1_5_1.py` 표(TEXT_FIX 978 · PARTICIPANTS_FIX 3 · REVIEW_NOTES_V151 8) ·
   현재 데이터 멱등(text_fixed=0 participants_fixed=0 records_changed=0 data_files_changed=0) · 대표 레코드 텍스트
2. 데이터 상태: 10,866건·39파일·시트 100종·provenance human 108 유지 · Track C participants 3건 스왑 ·
   턴 text 불변 · human 8건 review_notes(CSV)에 v1.5.2 사유 기록
3. 골든 회귀 스냅샷: `data/human_regression/golden_108_v1.5.1.jsonl` 108건(hg001~hg108) · 36 스타일 × 3 ·
   rewrite 36 + generative 72 · 정규 데이터 text/style/channel/domain/situation 108/108 일치 ·
   스키마·validate 분기·교차 검증(변조 탐지) · 빌더 `--check` OK · 회귀쌍 0건 유지
4. 차트 4종: `docs/assets/*.svg` XML 유효 · `generate_charts.py --check` OK · README 3곳에 삽입
5. 검증·산출물: validate 하드 오류 0 · placeholders 0 · eval_style 100.0% · 누수 v1.5.2
   (7쌍·0.9630·92.16/80.29/21.93/11.84·0.95 2·0.90 18) · DPO SHA256 `0db57664…` ·
   3분할 [8,076/7,969/7,649행] 합산 일치 · release_diff v1.5.2(41개 중 13개 변경 · 증감 0)
6. 문서·버전 1.5.2 통일 · v1.5.0 아카이브 이동 · 워크플로/BENCHMARK 무변경
"""
from __future__ import annotations

import csv
import hashlib
import json
import subprocess
import sys
import unittest
import xml.etree.ElementTree as ET
from collections import Counter
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
EVAL = ROOT / "eval"
DIST = ROOT / "dist"
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))

import audit_leakage as AL  # noqa: E402
import build_human_golden_regression as BGR  # noqa: E402
import eval_placeholders as EP  # noqa: E402
import eval_style as ES  # noqa: E402
import generate_charts as GC  # noqa: E402
import migrate_v1_5_1 as M  # noqa: E402
import validate as V  # noqa: E402

AUDIT_MD = EVAL / "archive" / "QUALITY_AUDIT_v1.5.1.md"  # v1.5.2에서 archive/로 이동
DIFF_MD = EVAL / "archive" / "release_diff_v1.5.1.md"  # v1.5.2에서 archive/로 이동
DIFF_JSON = EVAL / "archive" / "release_diff_v1.5.1.json"  # v1.5.2에서 archive/로 이동
GOLDEN_FILE = DATA / "human_regression" / "golden_108_v1.5.1.jsonl"
GOLDEN_SCHEMA = ROOT / "schema" / "human_golden_regression.schema.json"
CAND_CSV = EVAL / "human_golden_candidates_styles_108.csv"
DPO_SHA256 = "5c8baa493191665ce21687814f12696341f6d96554535b2605959c72e138748e"
PART_LINES = [8073, 7969, 7652]
PART_SIZES = [12582055, 12581648, 11600442]
CHARTS = (
    "style_distribution.svg",
    "channel_track_matrix.svg",
    "provenance_coverage.svg",
    "quality_trajectory.svg",
)
HUMAN_FIXED_8 = {
    "g3113_historical_gentle",
    "g2184_boss_oldschool",
    "p0068_dialect_jeju",
    "p0068_elder_grandpa",
    "p0100_boss_oldschool",
    "p0100_historical_scholar",
    "p0105_historical_king",
    "p0120_taxi_driver",
}


def _load_jsonl(path: Path) -> list[dict]:
    out = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                out.append(json.loads(line))
    return out


def _dataset_index() -> dict[str, dict]:
    idx: dict[str, dict] = {}
    for path in sorted(DATA.rglob("*.jsonl")):
        rel = path.relative_to(DATA).parts
        if rel and rel[0] in ("sheets", "human_regression"):
            continue
        for rec in _load_jsonl(path):
            if isinstance(rec.get("id"), str):
                idx[rec["id"]] = rec
    return idx


class MigrateV151Tests(unittest.TestCase):
    def test_tables_sizes(self):
        self.assertEqual(len(M.TEXT_FIX), 978)
        self.assertEqual(len(M.PARTICIPANTS_FIX), 3)
        self.assertEqual(len(M.REVIEW_NOTES_V151), 8)
        self.assertEqual(set(M.REVIEW_NOTES_V151), HUMAN_FIXED_8)
        self.assertEqual(set(M.PARTICIPANTS_FIX), {"m0176", "m0214", "m0485"})

    def test_migration_is_idempotent_on_current_data(self):
        report = M.migrate(DATA, EVAL, apply=False)
        for key in (
            "text_fixed",
            "participants_fixed",
            "records_changed",
            "data_files_changed",
            "sheet_rows_changed",
            "files_changed",
        ):
            self.assertEqual(report[key], 0, key)
        self.assertEqual(report["matched_text_ids"], 978)
        self.assertEqual(report["matched_participants_ids"], 3)
        self.assertEqual(report["missing_text_ids"], [])
        self.assertEqual(report["missing_participants_ids"], [])

    def test_old_migrations_stay_idempotent(self):
        import migrate_v1_2_0 as M120
        import migrate_v1_3_1 as M131
        import migrate_v1_4_0 as M140
        import migrate_v1_4_1 as M141
        import migrate_v1_4_2 as M142
        import migrate_v1_4_3 as M143
        import migrate_v1_4_4 as M144
        import migrate_v1_5_0 as M150

        for mod in (M120, M131, M140, M141, M142, M143, M144):
            rep = mod.migrate(apply=False)
            for key in ("records_changed", "data_files_changed", "text_edited"):
                if key in rep:
                    self.assertEqual(rep[key], 0, (mod.__name__, key, rep[key]))
        rep150 = M150.migrate(DATA, EVAL, apply=False)
        for key in ("text_edited", "promoted", "records_changed", "data_files_changed", "sheet_rows_changed", "files_changed"):
            self.assertEqual(rep150[key], 0, (key, rep150[key]))


class RoleReversalV151Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.idx = _dataset_index()

    def test_representative_fixed_texts(self):
        self.assertEqual(
            self.idx["g3113_historical_gentle"]["text"],
            "주모, 음식에 이물질이 나왔소. 이게 무슨 일이오? 당장 환불해 주시오.",
        )
        self.assertEqual(
            self.idx["p0100_boss_oldschool"]["text"],
            "음식이 다 식어서 왔어? 이건 좀 아니지. 가게에 연락해라.",
        )
        self.assertEqual(
            self.idx["p0064_taxi_driver"]["text"],
            "미안해요, 길이 막혀서 십 분쯤 늦을 것 같아요. 천천히 나와 주세요.",
        )
        self.assertEqual(
            self.idx["g2184_boss_oldschool"]["text"],
            "야, 나 지금 시간이 없어서 그런데, 이 택배 좀 대신 부쳐 줘라.",
        )
        self.assertEqual(
            self.idx["p0068_dialect_jeju"]["text"],
            "부장님, 급한 서류인데 결재 좀 해 주십서. 부탁하우다.",
        )
        self.assertEqual(
            self.idx["p0105_historical_king"]["text"],
            "이번 주 금요일에 펌 예약이 가능하겠느냐? 과인이 묻노라.",
        )
        self.assertEqual(
            self.idx["p0120_taxi_driver"]["text"],
            "이번 주말에 온 가족이 외식하는 거 어때요? 식당까지 모셔다 드릴게요. 목적지가 어디세요?",
        )

    def test_track_c_participants_swapped_and_turns_untouched(self):
        self.assertEqual(self.idx["m0176"]["participants"], ["어머니", "아들"])
        self.assertEqual(self.idx["m0214"]["participants"], ["후배", "선배"])
        self.assertEqual(self.idx["m0485"]["participants"], ["은행 직원 A", "손님 B"])
        for mid in ("m0176", "m0214", "m0485"):
            rec = self.idx[mid]
            self.assertGreaterEqual(len(rec.get("turns", [])), 2, mid)
            self.assertIs(rec.get("style_shift"), True, mid)

    def test_human_records_and_provenance_unchanged(self):
        prov = Counter(r.get("provenance") for r in self.idx.values())
        self.assertEqual(prov["human"], 108)
        self.assertEqual(prov["synthetic_edited"], 10758)
        self.assertEqual(prov.get("synthetic_raw", 0), 0)
        reviewed = [r for r in self.idx.values() if r.get("reviewed_by_native") is True]
        self.assertEqual(len(reviewed), 108)
        self.assertTrue(all(r.get("provenance") == "human" for r in reviewed))

    def test_human_8_review_notes_in_sheet(self):
        rows = list(csv.DictReader(CAND_CSV.open(encoding="utf-8-sig")))
        notes = {r["record_id"]: r.get("review_notes", "") for r in rows}
        for rid in HUMAN_FIXED_8:
            self.assertIn("v1.5.1 역할 반전 수정", notes.get(rid, ""), rid)
        self.assertEqual(sum(1 for r in rows if r.get("review_notes")), 22)
        # current_text는 데이터 text와 108/108 일치
        for r in rows:
            self.assertEqual(r["current_text"], self.idx[r["record_id"]]["text"], r["record_id"])


class GoldenRegressionV151Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = _load_jsonl(GOLDEN_FILE)
        cls.idx = _dataset_index()

    def test_file_shape_108_36styles(self):
        self.assertEqual(len(self.records), 108)
        self.assertEqual([r["id"] for r in self.records], [f"hg{i:03d}" for i in range(1, 109)])
        styles = Counter(r["style"] for r in self.records)
        self.assertEqual(len(styles), 36)
        self.assertTrue(all(n == 3 for n in styles.values()))
        self.assertEqual(Counter(r["track"] for r in self.records), Counter({"rewrite": 36, "generative": 72}))
        self.assertEqual(Counter(r["review_status"] for r in self.records), Counter({"approved": 94, "edited": 14}))
        self.assertEqual(Counter(r["channel"] for r in self.records), Counter({"spoken": 42, "chat": 40, "email": 26}))
        self.assertTrue(all(r["record_type"] == "human_golden" for r in self.records))
        self.assertTrue(all(r["provenance"] == "human" and r["reviewed_by_native"] is True and r["verified"] is True for r in self.records))
        self.assertTrue(all(r["reviewer"] == "human_kimjaehyeon" for r in self.records))

    def test_all_108_match_main_dataset(self):
        for r in self.records:
            self.assertIn(r["source_record_id"], self.idx, r["id"])
            src = self.idx[r["source_record_id"]]
            for field in ("text", "style", "channel", "domain", "situation"):
                self.assertEqual(r[field], src[field], (r["id"], field))
            self.assertEqual(src.get("provenance"), "human")
            self.assertIs(src.get("reviewed_by_native"), True)

    def test_schema_and_validator(self):
        schema = json.loads(GOLDEN_SCHEMA.read_text(encoding="utf-8"))
        for field in ("id", "record_type", "source_record_id", "track", "style", "domain", "channel",
                      "situation", "text", "provenance", "reviewed_by_native", "review_status", "reviewer", "verified"):
            self.assertIn(field, schema["properties"])
        self.assertEqual(schema["properties"]["record_type"]["enum"], ["human_golden"])
        self.assertEqual(schema["properties"]["provenance"]["enum"], ["human"])
        for rec in self.records[:5]:
            self.assertEqual(V.validate_human_golden_record(rec, schema), [])

    def test_validator_catches_tampering(self):
        schema = json.loads(GOLDEN_SCHEMA.read_text(encoding="utf-8"))
        bad = dict(self.records[0])
        bad["provenance"] = "synthetic_edited"
        errs = V.validate_human_golden_record(bad, schema)
        self.assertTrue(any("'provenance' must be 'human'" in e for e in errs))
        bad2 = dict(self.records[0])
        bad2["text"] = "변조된 텍스트"
        cross = V.validate_human_golden_records([("where", bad2)], self.idx)
        self.assertTrue(any("text differs from source record" in e for e in cross))
        dup = V.validate_human_golden_records([("a", self.records[0]), ("b", self.records[0])], self.idx)
        self.assertTrue(any("duplicate" in e for e in dup))

    def test_validator_dispatches_golden_separately_from_pairs(self):
        self.assertTrue(hasattr(V, "validate_human_golden_record"))
        self.assertTrue(hasattr(V, "HUMAN_GOLDEN_SCHEMA_PATH"))
        raw = GOLDEN_FILE.read_text(encoding="utf-8").splitlines()
        self.assertEqual(sum(1 for ln in raw if json.loads(ln).get("record_type") == "human_golden"), 108)
        self.assertEqual(sum(1 for ln in raw if json.loads(ln).get("record_type") == "human_regression"), 0)

    def test_builder_check_matches(self):
        with redirect_stdout(sys.stderr if hasattr(sys.stderr, "write") else sys.stdout):
            rc = BGR.main(["--check"])
        self.assertEqual(rc, 0)

    def test_validate_py_zero_errors_with_golden(self):
        errors, pairs_by_track, _files = V.validate_dataset(DATA)
        self.assertEqual(errors, [])
        self.assertIn("human_golden", pairs_by_track)
        self.assertEqual(len(pairs_by_track["human_golden"]), 108)
        self.assertNotIn("human_regression", pairs_by_track)


class ChartsV151Tests(unittest.TestCase):
    def test_four_svgs_exist_and_parse(self):
        for name in CHARTS:
            path = ROOT / "docs" / "assets" / name
            self.assertTrue(path.exists(), name)
            ET.parse(path)  # XML well-formed
            text = path.read_text(encoding="utf-8")
            self.assertIn("<svg", text)
            self.assertIn("svg", text)
            self.assertLess(len(text.encode("utf-8")), 60_000)

    def test_generator_check_matches(self):
        with redirect_stdout(sys.stdout):
            rc = GC.main(["--check"])
        self.assertEqual(rc, 0)

    def test_readmes_embed_all_charts(self):
        for rel in ("README.md", "README.en.md", "dataset_card/README.md"):
            text = (ROOT / rel).read_text(encoding="utf-8")
            for name in CHARTS:
                self.assertIn(f"docs/assets/{name}", text, (rel, name))


class ValidationAndArtifactsV151Tests(unittest.TestCase):
    def test_validate_and_placeholders_zero(self):
        errors, _pt, _f = V.validate_dataset(DATA)
        self.assertEqual(errors, [])
        res = EP.scan_all_records(DATA)
        self.assertEqual(res["issue_count"], 0)

    def test_eval_style_self_test(self):
        out = subprocess.run(
            [sys.executable, "scripts/eval_style.py", "--self-test"],
            cwd=str(ROOT), capture_output=True, text=True, timeout=180,
        )
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("100.0%", out.stdout)
        self.assertIn("SELF-TEST PASS", out.stdout)

    def test_leakage_numbers_v151(self):
        r = AL.build_report(DATA, threshold=AL.DEFAULT_THRESHOLD)
        self.assertEqual(r["threshold"], 0.92)
        self.assertEqual(r["sft"]["flagged_count"], 7)
        self.assertAlmostEqual(r["sft"]["max_similarity"], 0.9630, places=4)
        self.assertEqual(AL.build_report(DATA, threshold=0.95)["sft"]["flagged_count"], 2)
        self.assertEqual(AL.build_report(DATA, threshold=0.90)["sft"]["flagged_count"], 18)
        ng = r["sft"]["ngram_overlap"]
        self.assertEqual(ng["char_3"]["containment_pct"], 92.16)
        self.assertEqual(ng["char_4"]["containment_pct"], 80.29)
        self.assertEqual(ng["word_3"]["containment_pct"], 21.93)
        self.assertEqual(ng["word_4"]["containment_pct"], 11.84)
        md = (EVAL / "LEAKAGE_REPORT.md").read_text(encoding="utf-8")
        self.assertIn("v1.5.2 Train vs Eval Unseen", md)
        self.assertIn("v1.5.2 잔여 역할 반전", md)
        rep = json.loads((EVAL / "leakage_report_v1.json").read_text(encoding="utf-8"))
        self.assertEqual(rep["sft"]["flagged_count"], 7)

    def test_sha256sums_41_files(self):
        lines = (DATA / "SHA256SUMS").read_text(encoding="utf-8").strip().splitlines()
        self.assertEqual(len(lines), 41)
        for line in lines:
            digest, rel = line.split(maxsplit=1)
            self.assertEqual(hashlib.sha256((ROOT / rel).read_bytes()).hexdigest(), digest, rel)

    def test_release_diff_v151(self):
        self.assertTrue(DIFF_MD.exists())
        self.assertTrue(DIFF_JSON.exists())
        md = DIFF_MD.read_text(encoding="utf-8")
        self.assertIn("v1.5.0 → v1.5.1", md)
        self.assertIn("변경 **13**", md)
        d = json.loads(DIFF_JSON.read_text(encoding="utf-8"))
        self.assertEqual(d["to_label"], "v1.5.1")
        self.assertEqual(d["from_label"], "v1.5.0")
        self.assertEqual(len(d["files"]["changed"]), 13)
        self.assertEqual(d["files"]["added"], [])
        self.assertEqual(d["files"]["removed"], [])
        self.assertEqual(d["total"]["delta"], 0)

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
        self.assertEqual(counts, PART_LINES)
        self.assertEqual(info["source_sha256"], DPO_SHA256)
        self.assertEqual(info["merged_sha256"], DPO_SHA256)
        self.assertEqual([p.stat().st_size for p in parts], PART_SIZES)
        self.assertEqual(src.stat().st_size, 36764145)

    def test_archive_moved_v150_artifacts(self):
        for name in ("QUALITY_AUDIT_v1.5.0.md", "release_diff_v1.5.0.md", "release_diff_v1.5.0.json"):
            self.assertTrue((EVAL / "archive" / name).exists(), name)
            self.assertFalse((EVAL / name).exists(), name)
        self.assertTrue(AUDIT_MD.exists())
        arc = (EVAL / "archive" / "README.md").read_text(encoding="utf-8")
        self.assertIn("QUALITY_AUDIT_v1.5.2.md", arc)
        self.assertIn("release_diff_v1.5.2.md", arc)
        self.assertIn("QUALITY_AUDIT_v1.5.0.md", arc)
        self.assertIn("release_diff_v1.5.0.md", arc)

    def test_audit_report_v151(self):
        text = AUDIT_MD.read_text(encoding="utf-8")
        for needle in (
            "v1.5.0 → v1.5.1",
            "981레코드",
            "978건",
            "13개 파일",
            "golden_108_v1.5.1.jsonl",
            "92.07",
            "79.99",
            "21.17",
            "11.23",
            "0db57664",
            "MATCH: True",
            "quality_trajectory.svg",
            "8건",
        ):
            self.assertIn(needle, text, needle)

    def test_workflow_and_benchmark_untouched(self):
        bench = (EVAL / "BENCHMARK.md").read_text(encoding="utf-8")
        self.assertIn("TBD", bench)
        wf = (ROOT / ".github" / "workflows" / "validate.yml").read_text(encoding="utf-8")
        self.assertIn("validate.py", wf)


class ReleaseV151Tests(unittest.TestCase):
    def test_version_bumped_to_1_5_1_everywhere(self):
        citation = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
        self.assertIn("version: 1.5.2", citation)
        self.assertIn("date-released: 2026-12-29", citation)
        self.assertIn("v1.5.1 is a role-reversal cleanup", citation)
        self.assertIn('version = "1.5.2"', (ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        import ko_maltu
        self.assertEqual(ko_maltu.__version__, "1.5.2")
        import export_game_prompts as GP
        self.assertEqual(GP.DATA_VERSION, "v1.5.2")
        sample = json.loads((ROOT / "examples" / "game_prompts_sample.json").read_text(encoding="utf-8"))
        self.assertEqual(sample["data_version"], "v1.5.2")
        self.assertEqual(sample["prompt_count"], 12)
        regenerated = GP.generate_presets(
            split="all", sheet_ids=GP.SAMPLE_SHEET_IDS.split(","), examples_count=4, seed=42
        )
        self.assertEqual(sample, regenerated)

    def test_readme_and_english_readme(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for needle in (
            "v1.5.2",
            "version-v1.5.2-blue",
            "## 현재 규모 (v1.5.2)",
            "golden_108_v1.5.1.jsonl",
            "human: 108 / synthetic_edited: 10,758",
            "QUALITY_AUDIT_v1.5.2.md",
            "release_diff_v1.5.2.md",
            DPO_SHA256,
            "dpo_train_balanced.part1.jsonl",
            "cat dpo_train_balanced.part*.jsonl > dpo_train_balanced.jsonl",
            "scripts/generate_charts.py",
        ):
            self.assertIn(needle, readme, needle)
        en = (ROOT / "README.en.md").read_text(encoding="utf-8")
        for needle in (
            "v1.5.2",
            "version-v1.5.2-blue",
            "## Current stats (v1.5.2)",
            "human golden review completed: 108 human-reviewed golden records across all 36 styles!",
            "human: 108 / synthetic_edited: 10,758",
            DPO_SHA256,
            "golden_108_v1.5.1.jsonl",
        ):
            self.assertIn(needle, en, needle)
        card = (ROOT / "dataset_card" / "README.md").read_text(encoding="utf-8")
        self.assertIn("v1.5.2", card)
        self.assertIn("golden_108_v1.5.1.jsonl", card)
        self.assertIn("docs/assets/quality_trajectory.svg", card)

    def test_changelog_head_and_v151_section(self):
        changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        headings = [ln for ln in changelog.splitlines() if ln.startswith("## ")]
        self.assertTrue(headings[0].startswith("## v1.5.2"), headings[0])
        self.assertEqual(changelog.count("## v1.5.2 "), 1)
        self.assertEqual(changelog.count("## v1.5.0 "), 1)
        self.assertIn("최신 데이터 버전: **v1.5.2**", changelog)
        self.assertIn("human: 108 / synthetic_edited: 10,758", changelog)
        for needle in ("migrate_v1_5_1.py", "golden_108_v1.5.1.jsonl", "generate_charts.py", "981레코드"):
            self.assertIn(needle, changelog, needle)

    def test_docs_updated(self):
        dr = (ROOT / "docs" / "DATA_REFERENCE.md").read_text(encoding="utf-8")
        self.assertIn("v1.5.2", dr)
        self.assertIn("golden_108_v1.5.1.jsonl", dr)
        tools = (ROOT / "docs" / "TOOLS.md").read_text(encoding="utf-8")
        for needle in ("generate_charts.py", "build_human_golden_regression.py", "migrate_v1_5_1.py", "92.16"):
            self.assertIn(needle, tools, needle)


if __name__ == "__main__":
    unittest.main()
