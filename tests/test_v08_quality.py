#!/usr/bin/env python3
"""v0.8.0 희소 구간 보강·DPO 리밸런싱·2단계 분리·누수 감사·60건 블라인드 루브릭 테스트.

    python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import copy
import hashlib
import io
import json
import sys
import tempfile
import unittest
from collections import Counter
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import audit_leakage as AL  # noqa: E402
import eval_sheet as ES  # noqa: E402
import export_dpo as DPO  # noqa: E402
import sheet_lib as L  # noqa: E402
import validate as V  # noqa: E402

DATA = ROOT / "data"


class RareV8DataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gen = [
            json.loads(line)
            for line in (DATA / "generative" / "native_ko_rare_v8.jsonl")
            .read_text(encoding="utf-8")
            .splitlines()
            if line.strip()
        ]
        cls.mt = [
            json.loads(line)
            for line in (DATA / "multiturn" / "conversations_rare_v8.jsonl")
            .read_text(encoding="utf-8")
            .splitlines()
            if line.strip()
        ]

    def test_generative_rare_v8_counts_and_balance(self):
        self.assertEqual(len(self.gen), 200)
        self.assertEqual([r["id"] for r in self.gen][0], "g4001_customer_support")
        self.assertEqual([r["id"] for r in self.gen][-1], "g4200_customer_support")
        # g4001~g4200 연속 번호
        nums = [int(r["id"].split("_")[0][1:]) for r in self.gen]
        self.assertEqual(nums, list(range(4001, 4201)))
        # 채널 email 최소 60건 · tension explosive 최소 56건
        # (v1.1.0에서 응답자 사과 발화인데 항의 메타데이터가 붙어 있던 10건을 high로 바로잡아 66→56)
        self.assertGreaterEqual(sum(1 for r in self.gen if r["channel"] == "email"), 60)
        self.assertGreaterEqual(sum(1 for r in self.gen if r["tension"] == "explosive"), 56)
        # customer_support + 지역 방언 5종 균형 보강
        style_counts = Counter(r["style"] for r in self.gen)
        expected_styles = {
            "customer_support",
            "dialect_gyeongsang",
            "dialect_jeolla",
            "dialect_chungcheong",
            "dialect_gangwon",
            "dialect_jeju",
        }
        self.assertEqual(set(style_counts), expected_styles)
        self.assertLessEqual(max(style_counts.values()) - min(style_counts.values()), 2)
        self.assertEqual(style_counts["customer_support"], 35)
        for dialect in (
            "dialect_gyeongsang",
            "dialect_jeolla",
            "dialect_chungcheong",
            "dialect_gangwon",
            "dialect_jeju",
        ):
            self.assertEqual(style_counts[dialect], 33)
        # 지역 메타데이터
        regions = {r["style"]: r.get("region") for r in self.gen}
        self.assertEqual(regions["dialect_gyeongsang"], "gyeongsang")
        self.assertEqual(regions["dialect_jeolla"], "jeolla")
        self.assertEqual(regions["dialect_chungcheong"], "chungcheong")
        self.assertEqual(regions["dialect_gangwon"], "gangwon")
        self.assertEqual(regions["dialect_jeju"], "jeju")
        self.assertEqual(regions["customer_support"], "standard")

    def test_multiturn_rare_v8_counts(self):
        self.assertEqual(len(self.mt), 40)
        self.assertEqual([r["id"] for r in self.mt], [f"m{i}" for i in range(1001, 1041)])
        self.assertTrue(all(2 <= len(r["turns"]) <= 4 for r in self.mt))
        self.assertGreaterEqual(
            sum(1 for r in self.mt if any(t["tension"] == "explosive" for t in r["turns"])), 25
        )
        self.assertGreaterEqual(sum(1 for r in self.mt if r["channel"] == "email"), 10)
        all_turn_styles = {t["style"] for r in self.mt for t in r["turns"]}
        for style in (
            "customer_support",
            "dialect_gyeongsang",
            "dialect_jeolla",
            "dialect_chungcheong",
            "dialect_gangwon",
            "dialect_jeju",
        ):
            self.assertIn(style, all_turn_styles)

    def test_validate_v08_totals_and_no_translationese(self):
        errors, pairs_by_track, files = V.validate_dataset(DATA)
        self.assertEqual(errors, [], msg="\n".join(errors[:20]))
        self.assertEqual(files, 39)
        self.assertEqual(len(pairs_by_track["rewrite"]), 5000)
        self.assertEqual(len(pairs_by_track["generative"]), 4600)
        self.assertEqual(len(pairs_by_track["multiturn"]), 1040)
        self.assertEqual(sum(len(r["turns"]) for _, r in pairs_by_track["multiturn"]), 3312)
        for rec in self.gen:
            self.assertEqual(V.find_translationese(rec["text"]), [])
        for rec in self.mt:
            for turn in rec["turns"]:
                self.assertEqual(V.find_translationese(turn["text"]), [])
        # 새 텍스트 전체 고유
        gen_texts = [r["text"] for r in self.gen]
        self.assertEqual(len(gen_texts), len(set(gen_texts)))
        mt_texts = [t["text"] for r in self.mt for t in r["turns"]]
        self.assertEqual(len(mt_texts), len(set(mt_texts)))
        self.assertEqual(set(gen_texts) & set(mt_texts), set())


class DpoRebalanceV08Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sheets = L.load_sheets(DATA, "all")
        cls.index = L.sheet_index(cls.sheets)
        cls.pairs = DPO.build_balanced_pairs(DATA, sheet_split="all")
        cls.summary = DPO.summarize(cls.pairs)

    def test_overall_and_per_split_share_25_35(self):
        self.assertTrue(0.25 <= self.summary["sheet_violation_share_pct"] / 100.0 <= 0.35)
        for split in ("train", "eval_unseen"):
            sp = self.summary["per_split"][split]
            self.assertTrue(
                0.25 <= sp["sheet_violation_share_pct"] / 100.0 <= 0.35,
                msg=f"{split}: {sp}",
            )
        self.assertEqual(self.summary["total"], 28605)
        self.assertEqual(self.summary["by_rejection_type"]["avoid_example"], 20024)
        self.assertEqual(self.summary["by_split"], {"train": 23694, "eval_unseen": 4911})

    def test_sheet_violation_types_augmented_beyond_100_each(self):
        by_type = self.summary["by_rejection_type"]
        # v0.7.0의 유형별 100쌍에서 대폭 증강
        # v1.4.0 이메일 인사·맺음말 정비로 wrong_addressing +1 · ending_mismatch -1 (합계 8,581 유지)
        # v1.4.1 spoken 자모·Track F·channel·avoid_examples 정리로 taboo_word +2 · modern_slang +1 · ending_mismatch -3 (합계 8,581 유지)
        # v1.4.2 비격식 이메일·준중복 재작성으로 wrong_addressing -1 · modern_slang +1 (합계 8,581 유지)
        # v1.4.3 스타일·avoid_examples 재작성으로 wrong_addressing +6 · taboo_word -2 · modern_slang -2 · ending_mismatch -2 (합계 8,581 유지)
        self.assertEqual(by_type["wrong_addressing"], 1444)  # v1.5.5 corruptor 개선(over_max 제외)
        self.assertEqual(by_type["taboo_word"], 2478)  # v1.5.5
        self.assertEqual(by_type["modern_slang"], 2478)  # v1.5.5
        self.assertEqual(by_type["ending_mismatch"], 2181)  # v1.5.5
        self.assertEqual(sum(by_type[t] for t in DPO.SHEET_VIOLATION_TYPES), 8581)

    def test_all_pairs_contract_and_synthetic_detection_100pct(self):
        for p in self.pairs:
            self.assertEqual(len(p), 6)
            self.assertNotEqual(p["chosen"], p["rejected"])
            self.assertTrue(p["chosen"] and p["rejected"])
            self.assertIn(p["split"], ("train", "eval_unseen"))
            self.assertIn(p["sheet_id"], self.index)
            self.assertIn(f"[캐릭터 시트 {p['sheet_id']}]", p["prompt"])
        sheet_pairs = [p for p in self.pairs if p["rejection_type"] in DPO.SHEET_VIOLATION_TYPES]
        self.assertEqual(len(sheet_pairs), 8581)
        det = Counter()
        for p in sheet_pairs:
            sheet = self.index[p["sheet_id"]]
            rtype = p["rejection_type"]
            a_chosen = L.analyze_text(sheet, p["chosen"])
            a_rej = L.analyze_text(sheet, p["rejected"])
            # chosen은 의도한 지표에서 깨끗
            self.assertTrue(DPO._chosen_clean_for(rtype, a_chosen), msg=f"{rtype}: {p['chosen']}")
            # rejected는 의도한 지표에서 실제 위반으로 검출
            self.assertTrue(DPO._matches_violation(rtype, a_rej), msg=f"{rtype}: {p['rejected']}")
            det[rtype] += 1
        self.assertEqual(det, Counter({t: self.summary["by_rejection_type"][t] for t in DPO.SHEET_VIOLATION_TYPES}))

    def test_stage_cli_all_writes_four_files_and_invariants(self):
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp)
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = DPO.main(["--stage", "all", "--out-dir", str(out_dir)])
            self.assertEqual(rc, 0)
            files = sorted(p.name for p in out_dir.glob("*.jsonl"))
            self.assertEqual(
                files,
                [
                    "dpo_eval_unseen_balanced.jsonl",
                    "dpo_stage1_translationese.jsonl",
                    "dpo_stage2_sheet_compliance.jsonl",
                    "dpo_train_balanced.jsonl",
                ],
            )
            def load(name: str) -> list[dict]:
                return [
                    json.loads(line)
                    for line in (out_dir / name).read_text(encoding="utf-8").splitlines()
                    if line.strip()
                ]

            s1 = load("dpo_stage1_translationese.jsonl")
            s2 = load("dpo_stage2_sheet_compliance.jsonl")
            tr = load("dpo_train_balanced.jsonl")
            ev = load("dpo_eval_unseen_balanced.jsonl")
            self.assertEqual(len(s1), 16586)
            self.assertEqual(len(s2), 7108)
            self.assertEqual(len(tr), 23694)
            self.assertEqual(len(ev), 4911)
            self.assertTrue(all(p["rejection_type"] == "avoid_example" for p in s1))
            self.assertTrue(all(p["split"] == "train" for p in s1))
            self.assertTrue(all(p["rejection_type"] in DPO.SHEET_VIOLATION_TYPES for p in s2))
            self.assertTrue(all(p["split"] == "train" for p in s2))
            self.assertEqual(len(s1) + len(s2), len(tr))
            key = lambda p: (p["sheet_id"], p["rejection_type"], p["chosen"], p["rejected"])
            self.assertEqual(Counter(map(key, s1 + s2)), Counter(map(key, tr)))
            for subset in (tr, ev):
                share = sum(1 for p in subset if p["rejection_type"] in DPO.SHEET_VIOLATION_TYPES) / len(subset)
                self.assertTrue(0.25 <= share <= 0.35, msg=f"share={share}")
            self.assertEqual(sum(1 for p in ev if p["rejection_type"] == "avoid_example"), 3438)
            self.assertEqual(sum(1 for p in ev if p["rejection_type"] in DPO.SHEET_VIOLATION_TYPES), 1473)

    def test_stage_1_and_2_single_output_flags(self):
        with tempfile.TemporaryDirectory() as tmp:
            out1 = Path(tmp) / "s1.jsonl"
            out2 = Path(tmp) / "s2.jsonl"
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc1 = DPO.main(["--stage", "1", "--out", str(out1)])
                rc2 = DPO.main(["--stage", "2", "--out", str(out2)])
            self.assertEqual((rc1, rc2), (0, 0))
            s1 = [json.loads(l) for l in out1.read_text(encoding="utf-8").splitlines() if l.strip()]
            s2 = [json.loads(l) for l in out2.read_text(encoding="utf-8").splitlines() if l.strip()]
            self.assertTrue(s1 and all(p["rejection_type"] == "avoid_example" for p in s1))
            self.assertTrue(s2 and all(p["rejection_type"] in DPO.SHEET_VIOLATION_TYPES for p in s2))


class AuditLeakageV08Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = AL.build_report(DATA, threshold=AL.DEFAULT_THRESHOLD)

    def test_repo_audit_report_fields_and_honest_numbers(self):
        r = self.report
        # v1.0.0: 기본 임계치가 0.99 → 0.92로 하향되어 기존 준중복(최고 0.9863)이 플래그된다.
        self.assertEqual(r["threshold"], 0.92)
        self.assertTrue(r["threshold_exceeded"])
        self.assertEqual(r["sheets"]["flagged_count"], 0)
        # v1.4.2 준중복 23쌍을 실제 상황 디테일로 재작성해 30→7쌍(전부 의도된 동일 상황 병렬 말투 변이)
        self.assertEqual(r["sft"]["flagged_count"], 7)
        self.assertEqual(r["sft"]["classification_summary"]["parallel_style_variation"]["count"], 7)
        self.assertEqual(r["sft"]["classification_summary"]["punctuation_only_repetition"]["count"], 0)
        self.assertEqual(r["sft"]["classification_summary"]["near_duplicate_template_repetition"]["count"], 0)
        for name in ("sheets", "sft"):
            rep = r[name]
            self.assertEqual(rep["exact_overlap"]["count"], 0)
            for key in ("char_3", "char_4", "word_3", "word_4"):
                ng = rep["ngram_overlap"][key]
                self.assertIn("containment_pct", ng)
                self.assertGreaterEqual(ng["containment_pct"], 0.0)
                self.assertLessEqual(ng["containment_pct"], 100.0)
            self.assertEqual(len(rep["top_pairs"]), 5)
            self.assertEqual(rep["max_similarity"], rep["top_pairs"][0]["similarity"])
            for p in rep["top_pairs"]:
                self.assertTrue(0.0 <= p["similarity"] <= 1.0)
                self.assertIn("sequence_matcher", p)
                self.assertIn("word3_jaccard", p)
                self.assertIn("char3_jaccard", p)
        # 실제 감사 실측치 (숨기지 않고 고정)
        self.assertEqual(r["sheets"]["train_count"], 80)
        self.assertEqual(r["sheets"]["eval_count"], 20)
        self.assertEqual(r["sheets"]["ngram_overlap"]["char_3"]["containment_pct"], 83.64)
        self.assertEqual(r["sheets"]["ngram_overlap"]["char_4"]["containment_pct"], 75.75)
        self.assertEqual(r["sheets"]["ngram_overlap"]["word_3"]["containment_pct"], 42.13)
        self.assertEqual(r["sheets"]["ngram_overlap"]["word_4"]["containment_pct"], 33.53)
        self.assertAlmostEqual(r["sheets"]["max_similarity"], 0.8512, places=3)
        # SFT 재구성 = sample_line 80 + 배정 chosen 8802 / 20 + 1838 (v1.3.1 relabel 반영)
        self.assertEqual(r["sft"]["train_count"], 8882)
        self.assertEqual(r["sft"]["eval_count"], 1858)
        self.assertAlmostEqual(r["sft"]["max_similarity"], 0.9630, places=3)
        self.assertIn("reconstructed_from_data", r["sft"]["source"])

    def test_threshold_crossing_flags_warning(self):
        rep = AL.build_report(DATA, threshold=0.95)
        self.assertTrue(rep["threshold_exceeded"])
        self.assertTrue(any("sft" in w for w in rep["warnings"]))
        # 0.90~0.95 범위 CLI 임계치도 동작한다
        rep90 = AL.build_report(DATA, threshold=0.90)
        self.assertEqual(rep90["threshold"], 0.90)
        self.assertGreaterEqual(rep90["sft"]["flagged_count"], 18)  # v1.4.3: 0.90 기준 18쌍

    def test_audit_corpus_exact_and_ngram(self):
        rep = AL.audit_corpus(
            ["t1"],
            ["안녕하세요, 오늘 날씨가 정말 좋네요."],
            ["e1"],
            ["안녕하세요, 오늘 날씨가 정말 좋네요."],
        )
        self.assertEqual(rep["exact_overlap"]["count"], 1)
        self.assertEqual(rep["max_similarity"], 1.0)
        self.assertEqual(rep["ngram_overlap"]["char_3"]["containment_pct"], 100.0)
        self.assertEqual(rep["ngram_overlap"]["word_3"]["containment_pct"], 100.0)

    def _tiny_data_dir(self, tmp: Path, duplicate: bool = False) -> Path:
        """감사 CLI 테스트용 최소 data 디렉터리(시트 1+1, 3트랙 폴더 없음)."""
        data = tmp / "data"
        (data / "sheets").mkdir(parents=True)
        train = L.load_sheets(DATA, "train")[0]
        if duplicate:
            ev = copy.deepcopy(train)
            ev["split"] = "eval_unseen"
        else:
            ev = copy.deepcopy(L.load_sheets(DATA, "eval_unseen")[0])
        (data / "sheets" / L.SHEET_FILE_TRAIN).write_text(
            json.dumps(train, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        (data / "sheets" / L.SHEET_FILE_EVAL).write_text(
            json.dumps(ev, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        return data

    def test_cli_json_and_threshold_exit_code(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            data = self._tiny_data_dir(tmp_path)
            out_json = tmp_path / "audit.json"
            buf = io.StringIO()
            with redirect_stdout(buf), redirect_stderr(io.StringIO()):
                rc = AL.main(["--data-dir", str(data), "--threshold", "0.99", "--json", str(out_json)])
            self.assertEqual(rc, 0)
            report = json.loads(out_json.read_text(encoding="utf-8"))
            self.assertFalse(report["threshold_exceeded"])
            self.assertEqual(report["sheets"]["train_count"], 1)
            self.assertEqual(report["sheets"]["eval_count"], 1)
            # 낮은 threshold -> 경고 + 비정상 종료 코드 2
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                rc2 = AL.main(["--data-dir", str(data), "--threshold", "0.3"])
            self.assertEqual(rc2, 2)
            # 완전 중복이면 threshold 0.99도 초과
            dup_data = self._tiny_data_dir(tmp_path / "dup", duplicate=True)
            dup_report = AL.build_report(dup_data, threshold=0.99)
            self.assertEqual(dup_report["sheets"]["exact_overlap"]["count"], 1)
            self.assertTrue(dup_report["threshold_exceeded"])


class RubricEvalV08Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = [
            json.loads(line)
            for line in (ROOT / "eval" / "unseen_60_rubric.jsonl")
            .read_text(encoding="utf-8")
            .splitlines()
            if line.strip()
        ]
        cls.sheets = L.load_sheets(DATA, "eval_unseen")
        cls.index = L.sheet_index(cls.sheets)

    def test_exactly_60_records_20_sheets_x_3(self):
        self.assertEqual(len(self.rows), 60)
        by_sheet = Counter(r["sheet_id"] for r in self.rows)
        self.assertEqual(len(by_sheet), 20)
        self.assertEqual(set(by_sheet), set(self.index))
        self.assertTrue(all(v == 3 for v in by_sheet.values()))
        ids = [r["eval_id"] for r in self.rows]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(ids[0], "rub_cs081_01")
        self.assertEqual(ids[-1], "rub_cs100_03")

    def test_rubric_schema_and_sheet_consistency(self):
        required = {
            "eval_id",
            "sheet_id",
            "style",
            "worldview",
            "situation",
            "intent",
            "sheet_summary",
            "reference_hint",
            "rubric_criteria",
            "disqualifiers",
        }
        expected_keys = [
            "rule_compliance",
            "personality_reflection",
            "colloquial_naturalness",
            "relationship_rhythm",
            "worldview_immersion",
        ]
        for r in self.rows:
            self.assertEqual(set(r), required)
            sheet = self.index[r["sheet_id"]]
            self.assertEqual(r["style"], sheet["style"])
            self.assertEqual(r["worldview"], sheet["worldview"])
            self.assertEqual(r["sheet_summary"], L.render_sheet_text(sheet))
            self.assertGreaterEqual(len(r["situation"]), 3)
            self.assertGreaterEqual(len(r["intent"]), 2)
            rules = sheet["addressing_rules"]
            self.assertIn(rules["target_term"], r["reference_hint"])
            self.assertIn(rules["self_term"], r["reference_hint"])
            self.assertIn(sheet["allowed_endings"][0], r["reference_hint"])
            self.assertEqual([c["key"] for c in r["rubric_criteria"]], expected_keys)
            for c in r["rubric_criteria"]:
                self.assertEqual(c["scale"], "1-5")
                self.assertTrue(c["description"])
                self.assertEqual(set(c["anchors"]), {"1", "3", "5"})
            for w in sheet["taboo_words"]:
                self.assertIn(w, r["disqualifiers"])
            for w in rules["forbidden_terms"]:
                self.assertIn(w, r["disqualifiers"])
            self.assertEqual(len(r["disqualifiers"]), len(set(r["disqualifiers"])))

    def test_rubric_tier1_samples_score_clean(self):
        items = [
            {"sheet_id": r["sheet_id"], "text": self.index[r["sheet_id"]]["sample_line"]}
            for r in self.rows
        ]
        report = ES.evaluate_items(items, self.index)
        self.assertEqual(report["matched"], 60)
        self.assertEqual(report["any_violation"]["rate_pct"], 0.0)
        self.assertEqual(report["taboo_detection"]["rate_pct"], 0.0)
        self.assertEqual(report["ending_match"]["rate_pct"], 100.0)
        self.assertEqual(report["addressing_compliance"]["rate_pct"], 100.0)
        self.assertEqual(report["length"]["over_max_rate_pct"], 0.0)

    def test_rubric_md_exists_and_has_procedure(self):
        md = (ROOT / "eval" / "RUBRIC.md").read_text(encoding="utf-8")
        for needle in (
            "unseen_60_rubric.jsonl",
            "eval_sheet.py",
            "LLM-as-a-Judge",
            "personality_reflection",
            "colloquial_naturalness",
            "relationship_rhythm",
            "worldview_immersion",
            "disqualifiers",
            "--sheet-split eval_unseen",
        ):
            self.assertIn(needle, md)


class DocsChecksumsV08Tests(unittest.TestCase):
    def test_sha256sums_has_38_files_including_new_shards(self):
        lines = [
            line.strip()
            for line in (DATA / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        self.assertEqual(len(lines), 41)
        entries = {}
        for line in lines:
            digest, rel = line.split("  ", 1)
            entries[rel] = digest
        self.assertIn("data/generative/native_ko_rare_v8.jsonl", entries)
        self.assertIn("data/multiturn/conversations_rare_v8.jsonl", entries)
        self.assertIn("data/generative/short_reactions_v9.jsonl", entries)
        self.assertIn("data/generative/placeholder_josa_v9.jsonl", entries)
        self.assertIn("data/generative/in_character_refusal_v9.jsonl", entries)
        for rel, digest in entries.items():
            path = ROOT / rel
            self.assertTrue(path.exists(), rel)
            h = hashlib.sha256(path.read_bytes()).hexdigest()
            self.assertEqual(h, digest, rel)

    def test_readme_fixes_track_a_count_and_documents_v08(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8") + "\n" + (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertNotIn("17개 파일", readme)
        self.assertIn("15개 파일", readme)
        for needle in (
            "v0.8.0",
            "audit_leakage.py",
            "unseen_60_rubric.jsonl",
            "RUBRIC.md",
            "dpo_stage1_translationese.jsonl",
            "dpo_stage2_sheet_compliance.jsonl",
            "dpo_train_balanced.jsonl",
            "dpo_eval_unseen_balanced.jsonl",
            "--stage",
            "10,640",
            "v0.9.0",
        ):
            self.assertIn(needle, readme)
        card = (ROOT / "dataset_card" / "README.md").read_text(encoding="utf-8")
        for needle in ("v0.8.0", "audit_leakage.py", "unseen_60_rubric.jsonl", "dpo_train_balanced.jsonl"):
            self.assertIn(needle, card)
        contrib = (ROOT / "CONTRIBUTING.md").read_text(encoding="utf-8")
        for needle in ("v0.8.0", "audit_leakage.py", "unseen_60_rubric.jsonl", "dpo_stage2_sheet_compliance.jsonl"):
            self.assertIn(needle, contrib)
        # 트랙 A 파일 수 실측: seed 9 + personas 6 = 15
        track_a_files = list((DATA / "seed").glob("*.jsonl")) + list((DATA / "personas").glob("*.jsonl"))
        self.assertEqual(len(track_a_files), 15)


if __name__ == "__main__":
    unittest.main(verbosity=2)
