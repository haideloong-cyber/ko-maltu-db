#!/usr/bin/env python3
"""v0.7.0 캐릭터 시트 100종(80/20)·시트 주입 SFT·DPO 변환기·자동 채점기 단위 테스트.

    python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import copy
import io
import json
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import eval_sheet as ES  # noqa: E402
import export_dpo as DPO  # noqa: E402
import export_sft as SFT  # noqa: E402
import sheet_lib as L  # noqa: E402
import validate as V  # noqa: E402

DATA = ROOT / "data"


def _first_line(path: Path) -> dict:
    with path.open(encoding="utf-8") as f:
        return json.loads(f.readline())


class SheetDatasetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sheets = L.load_sheets(DATA, "all")
        cls.index = L.sheet_index(cls.sheets)
        cls.sheet_schema = V.load_schema(V.CHARACTER_SHEET_SCHEMA_PATH)

    def test_repo_sheets_100_split_80_20(self):
        self.assertEqual(len(self.sheets), 100)
        train = [s for s in self.sheets if s["split"] == "train"]
        ev = [s for s in self.sheets if s["split"] == "eval_unseen"]
        self.assertEqual(len(train), 80)
        self.assertEqual(len(ev), 20)
        self.assertEqual([s["sheet_id"] for s in train], [f"cs{i:03d}" for i in range(1, 81)])
        self.assertEqual([s["sheet_id"] for s in ev], [f"cs{i:03d}" for i in range(81, 101)])
        # 36종 말투 커버: train 전 스타일, eval은 20개 서로 다른 스타일
        self.assertEqual(len({s["style"] for s in train}), 36)
        self.assertEqual(len({s["style"] for s in ev}), 20)
        # 세계관 다양성
        self.assertEqual(
            {s["worldview"] for s in self.sheets},
            {"현대 일상", "판타지", "사극", "SF", "학원", "오피스", "시장·골목", "레트로"},
        )

    def test_all_sheets_pass_schema_and_sample_rules(self):
        for sheet in self.sheets:
            with self.subTest(sheet_id=sheet["sheet_id"]):
                self.assertEqual(V.validate_sheet_record(sheet, self.sheet_schema), [])

    def test_eval_unseen_disjoint_and_unique(self):
        names = [s["name"] for s in self.sheets]
        samples = [s["sample_line"] for s in self.sheets]
        self.assertEqual(len(set(names)), 100)
        self.assertEqual(len(set(samples)), 100)
        train_taboo = {tuple(s["taboo_words"]) for s in self.sheets if s["split"] == "train"}
        train_combo = {
            (s["name"], s["worldview"], s["relationship"], tuple(s["taboo_words"]))
            for s in self.sheets
            if s["split"] == "train"
        }
        ev = [s for s in self.sheets if s["split"] == "eval_unseen"]
        for sheet in ev:
            self.assertNotIn(tuple(sheet["taboo_words"]), train_taboo, sheet["sheet_id"])
            self.assertNotIn(
                (sheet["name"], sheet["worldview"], sheet["relationship"], tuple(sheet["taboo_words"])),
                train_combo,
                sheet["sheet_id"],
            )

    def test_validate_dataset_counts_sheets_separately(self):
        errors, pairs_by_track, files = V.validate_dataset(DATA)
        self.assertEqual(errors, [], msg="\n".join(errors[:20]))
        # v0.8.0 +2, v0.9.0 +3, v1.1.0 긴 호흡·감정 변주·거친 입력 방어 +3 (31 + 8 = 39 파일)
        self.assertEqual(files, 39)
        self.assertEqual(len(pairs_by_track["rewrite"]), 5000)
        self.assertEqual(len(pairs_by_track["generative"]), 4600)
        self.assertEqual(len(pairs_by_track["multiturn"]), 1040)
        # 시트는 별도로 100종 (train 80 / eval_unseen 20)
        self.assertEqual(len(pairs_by_track["sheets"]), 100)
        splits = [rec["split"] for _, rec in pairs_by_track["sheets"]]
        self.assertEqual(splits.count("train"), 80)
        self.assertEqual(splits.count("eval_unseen"), 20)

    def test_track_routing_sheets(self):
        self.assertEqual(V.track_for_path(DATA / "sheets" / "virtual_sheets_train.jsonl", DATA), "sheet")

    def test_schema_rejects_invalid_fields(self):
        base = copy.deepcopy(self.sheets[0])

        def errs(mutate) -> list[str]:
            rec = copy.deepcopy(base)
            mutate(rec)
            return V.validate_sheet_record(rec, self.sheet_schema)

        self.assertTrue(any("missing required field 'taboo_words'" in e for e in errs(lambda r: r.pop("taboo_words"))))
        self.assertTrue(any("does not match pattern" in e for e in errs(lambda r: r.update(sheet_id="cs01"))))
        self.assertTrue(any("'split': invalid value" in e for e in errs(lambda r: r.update(split="dev"))))
        self.assertTrue(any("'style': invalid value" in e for e in errs(lambda r: r.update(style="unknown_style"))))
        self.assertTrue(any("'worldview': invalid value" in e for e in errs(lambda r: r.update(worldview="중세"))))
        self.assertTrue(any("minimum 15" in e for e in errs(lambda r: r.update(max_sentence_chars=5))))
        self.assertTrue(
            any("missing required field 'forbidden_terms'" in e for e in errs(lambda r: r["addressing_rules"].pop("forbidden_terms")))
        )
        self.assertTrue(any("unexpected field(s): ['extra']" in e for e in errs(lambda r: r.update(extra="x"))))
        self.assertTrue(
            any("self_term" in e and "target_term" in e for e in errs(lambda r: r["addressing_rules"].update(self_term=r["addressing_rules"]["target_term"])))
        )

    def test_sample_line_violations_are_detected(self):
        base = copy.deepcopy(self.sheets[0])  # cs001
        sid = base["sheet_id"]
        self.assertEqual(L.check_sheet_sample(base), [])

        def check(mutate) -> list[str]:
            rec = copy.deepcopy(base)
            mutate(rec)
            return V.validate_sheet_record(rec, self.sheet_schema)

        taboo = base["taboo_words"][0]
        self.assertTrue(any("taboo_words" in e for e in check(lambda r: r.update(sample_line=f"{taboo} " + r["sample_line"]))))
        forbidden = base["addressing_rules"]["forbidden_terms"][0]
        self.assertTrue(
            any("forbidden_terms" in e for e in check(lambda r: r.update(sample_line=r["sample_line"].replace(r["addressing_rules"]["target_term"], forbidden))))
        )
        self.assertTrue(
            any("forbidden_endings" in e for e in check(lambda r: r.update(sample_line=r["sample_line"].rstrip(".") + "습니다.")))
        )
        self.assertTrue(
            any("allowed_endings" in e for e in check(lambda r: r.update(sample_line=r["sample_line"].rstrip(".") + "감.")))
        )
        self.assertTrue(
            any("max_sentence_chars" in e for e in check(lambda r: r.update(sample_line="손님 " + "가" * (r["max_sentence_chars"] + 5))))
        )

    def test_validate_sheet_records_duplicates_and_count(self):
        a = copy.deepcopy(self.sheets[0])
        b = copy.deepcopy(self.sheets[1])
        # duplicate sheet_id
        b2 = copy.deepcopy(b)
        b2["sheet_id"] = a["sheet_id"]
        self.assertTrue(any("duplicate sheet_id" in e for e in V.validate_sheet_records([("x:1", a), ("x:2", b2)])))
        # duplicate name
        b3 = copy.deepcopy(b)
        b3["name"] = a["name"]
        self.assertTrue(any("duplicate name" in e for e in V.validate_sheet_records([("x:1", a), ("x:2", b3)])))
        # duplicate sample_line
        b4 = copy.deepcopy(b)
        b4["sample_line"] = a["sample_line"]
        self.assertTrue(any("duplicate sample_line" in e for e in V.validate_sheet_records([("x:1", a), ("x:2", b4)])))
        # split mismatch
        self.assertTrue(
            any("'split' must be 'eval_unseen'" in e for e in V.validate_sheet_records([("x:1", a)], expected_split="eval_unseen"))
        )
        # 80/20 count check
        train = [(f"t:{i}", s) for i, s in enumerate(self.sheets[:79])]
        ev = [(f"e:{i}", s) for i, s in enumerate(self.sheets[80:])]
        errors = V.validate_sheet_dataset({"train": train, "eval_unseen": ev, "unknown": []})
        self.assertTrue(any("exactly 80" in e for e in errors), errors)

    def test_render_sheet_text_and_json(self):
        sheet = self.sheets[0]
        text = L.render_sheet(sheet, "text")
        self.assertIn(f"[캐릭터 시트 {sheet['sheet_id']}]", text)
        self.assertIn(sheet["style"], text)
        self.assertIn(sheet["sample_line"], text)
        parsed = json.loads(L.render_sheet(sheet, "json"))
        self.assertEqual(parsed, sheet)

    def test_assign_sheet_for_record_deterministic(self):
        rec = _first_line(DATA / "seed" / "sample_parallel.jsonl")  # s0001_polite_neutral
        first = L.assign_sheet_for_record(rec, "rewrite", self.sheets)
        again = L.assign_sheet_for_record(rec, "rewrite", self.sheets)
        self.assertEqual(first["sheet_id"], again["sheet_id"])
        self.assertEqual(first["style"], rec["style"])
        self.assertEqual(L.record_style_for_sheet("rewrite", rec), rec["style"])
        mt = _first_line(DATA / "multiturn" / "conversations_v1.jsonl")
        expected = next(t["style"] for t in mt["turns"] if t["speaker"] == "B")
        self.assertEqual(L.record_style_for_sheet("multiturn", mt), expected)


class ExportSftSheetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sheets = L.load_sheets(DATA, "all")
        cls.index = L.sheet_index(cls.sheets)
        cls.rw = _first_line(DATA / "seed" / "sample_parallel.jsonl")
        cls.mt = _first_line(DATA / "multiturn" / "conversations_v1.jsonl")

    def test_sheet_messages_text_injects_system(self):
        sheet = self.sheets[0]
        msgs = SFT.sheet_messages("rewrite", self.rw, sheet, "text")
        self.assertEqual([m["role"] for m in msgs], ["system", "user", "assistant"])
        self.assertTrue(msgs[0]["content"].startswith(f"[캐릭터 시트 {sheet['sheet_id']}]"))
        # user/assistant는 기존 변환과 동일
        orig = SFT.rewrite_messages(self.rw)
        self.assertEqual(msgs[1]["content"], orig[1]["content"])
        self.assertEqual(msgs[2]["content"], orig[2]["content"])

    def test_sheet_messages_json_is_pure_sheet(self):
        sheet = self.sheets[20]
        msgs = SFT.sheet_messages("rewrite", self.rw, sheet, "json")
        self.assertEqual(json.loads(msgs[0]["content"]), sheet)

    def test_multiturn_sheet_keeps_context(self):
        sheet = self.sheets[0]
        msgs = SFT.sheet_messages("multiturn", self.mt, sheet, "text")
        self.assertTrue(msgs[0]["content"].startswith(f"[캐릭터 시트 {sheet['sheet_id']}]"))
        self.assertIn("[참여자]", msgs[0]["content"])
        self.assertIn("[턴별 톤]", msgs[0]["content"])
        orig = SFT.multiturn_messages(self.mt)
        self.assertEqual(msgs[1:], orig[1:])

    def test_convert_tracks_with_sheet_split_partitions_10640(self):
        tr, counts_tr = SFT.convert_tracks(list(SFT.ALL_TRACKS), "openai", DATA, with_sheet=True, sheet_split="train")
        ev, counts_ev = SFT.convert_tracks(list(SFT.ALL_TRACKS), "openai", DATA, with_sheet=True, sheet_split="eval_unseen")
        self.assertEqual(len(tr) + len(ev), 10640)
        self.assertEqual(sum(counts_tr.values()) + sum(counts_ev.values()), 10640)
        self.assertTrue(tr and ev)
        for sample in tr[:50] + tr[-20:]:
            sys_text = sample["messages"][0]["content"]
            self.assertTrue(sys_text.startswith("[캐릭터 시트 cs"))
            sid = int(sys_text.split("[캐릭터 시트 cs")[1][:3])
            self.assertLessEqual(sid, 80)
        for sample in ev[:50] + ev[-20:]:
            sys_text = sample["messages"][0]["content"]
            sid = int(sys_text.split("[캐릭터 시트 cs")[1][:3])
            self.assertGreaterEqual(sid, 81)

    def test_with_sheet_json_sharegpt(self):
        samples, _ = SFT.convert_tracks(["rewrite"], "sharegpt", DATA, with_sheet=True, sheet_split="train", sheet_format="json")
        self.assertTrue(samples)
        conv = samples[0]["conversations"]
        self.assertEqual(conv[0]["from"], "system")
        parsed = json.loads(conv[0]["value"])
        self.assertIn("sheet_id", parsed)

    def test_backward_compat_without_sheet(self):
        samples, counts = SFT.convert_tracks(["rewrite"], "openai", DATA)
        self.assertEqual(counts, {"rewrite": 5000})
        self.assertEqual(samples[0]["messages"][0]["content"], SFT.SYSTEM_REWRITE)

    def test_cli_with_sheet_writes_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "sft_sheet_eval.jsonl"
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = SFT.main([
                    "--format", "openai", "--tracks", "generative", "--with-sheet",
                    "--sheet-split", "eval_unseen", "--out", str(out), "--show", "1",
                ])
            self.assertEqual(rc, 0)
            lines = out.read_text(encoding="utf-8").strip().splitlines()
            self.assertGreater(len(lines), 0)
            sample = json.loads(lines[0])
            self.assertIn("with_sheet", buf.getvalue())
            self.assertTrue(sample["messages"][0]["content"].startswith("[캐릭터 시트 cs"))


class ExportDpoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sheets = L.load_sheets(DATA, "all")
        cls.index = L.sheet_index(cls.sheets)

    def test_synthetic_pairs_cover_four_violation_types(self):
        pairs = DPO.build_synthetic_pairs(self.sheets)
        self.assertEqual(len(pairs), 400)
        self.assertEqual(
            {t: sum(1 for p in pairs if p["rejection_type"] == t) for t in DPO.REJECTION_TYPES[1:]},
            {"wrong_addressing": 100, "taboo_word": 100, "modern_slang": 100, "ending_mismatch": 100},
        )
        for p in pairs:
            self.assertEqual(set(p), {"prompt", "chosen", "rejected", "rejection_type", "sheet_id", "split"})
            self.assertNotEqual(p["chosen"], p["rejected"])
            sheet = self.index[p["sheet_id"]]
            self.assertEqual(p["split"], sheet["split"])
            self.assertIn(f"[캐릭터 시트 {p['sheet_id']}]", p["prompt"])
            a = L.analyze_text(sheet, p["rejected"])
            if p["rejection_type"] == "wrong_addressing":
                self.assertFalse(a["addressing_ok"])
            elif p["rejection_type"] == "taboo_word":
                self.assertTrue(a["taboo_hits"])
                self.assertFalse(a["slang_hits"])
            elif p["rejection_type"] == "modern_slang":
                self.assertTrue(a["slang_hits"])
            elif p["rejection_type"] == "ending_mismatch":
                self.assertFalse(a["ending_ok"])

    def _make_temp_dataset(self, tmp: Path) -> Path:
        data = tmp / "data"
        for sub in ("seed", "generative", "multiturn", "sheets"):
            (data / sub).mkdir(parents=True)
        shutil.copy(DATA / "seed" / "sample_parallel.jsonl", data / "seed" / "rw.jsonl")
        shutil.copy(DATA / "generative" / "native_ko_v1.jsonl", data / "generative" / "gen.jsonl")
        shutil.copy(DATA / "multiturn" / "conversations_v1.jsonl", data / "multiturn" / "mt.jsonl")
        for name in (L.SHEET_FILE_TRAIN, L.SHEET_FILE_EVAL):
            shutil.copy(DATA / "sheets" / name, data / "sheets" / name)
        return data

    def _expected_avoid_count(self, data: Path) -> int:
        n = 0
        for track in SFT.ALL_TRACKS:
            for rec in SFT.load_track_records(track, data):
                n += len([x for x in rec.get("avoid_examples", []) if isinstance(x, str) and x.strip()])
        return n

    def test_build_all_pairs_with_avoid_examples_and_filter(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = self._make_temp_dataset(Path(tmp))
            pairs = DPO.build_all_pairs(data, sheet_split="all")
            n_avoid = self._expected_avoid_count(data)
            self.assertEqual(sum(1 for p in pairs if p["rejection_type"] == "avoid_example"), n_avoid)
            # v0.8.0: 리밸런싱으로 시트 위반 반례가 25~35% 비중이 된다
            sheet_n = sum(1 for p in pairs if p["rejection_type"] != "avoid_example")
            self.assertGreater(sheet_n, 0)
            self.assertEqual(len(pairs), n_avoid + sheet_n)
            share = sheet_n / len(pairs)
            self.assertGreaterEqual(share, 0.25)
            self.assertLessEqual(share, 0.35)
            types = {p["rejection_type"] for p in pairs}
            self.assertEqual(types, set(DPO.REJECTION_TYPES))
            for p in pairs:
                self.assertEqual(len(p), 6)
                self.assertNotEqual(p["chosen"], p["rejected"])
                self.assertIn(p["split"], ("train", "eval_unseen"))
                self.assertIn(p["sheet_id"], self.index)
                self.assertIn(f"[캐릭터 시트 {p['sheet_id']}]", p["prompt"])
                self.assertTrue(p["chosen"] and p["rejected"])
            tr = DPO.build_all_pairs(data, sheet_split="train")
            ev = DPO.build_all_pairs(data, sheet_split="eval_unseen")
            self.assertTrue(all(p["split"] == "train" for p in tr))
            self.assertTrue(all(p["split"] == "eval_unseen" for p in ev))
            self.assertEqual(len(tr) + len(ev), len(pairs))

    def test_cli_writes_balanced_train_and_eval_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            data = self._make_temp_dataset(tmp_path)
            out_dir = tmp_path / "dist"
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = DPO.main(["--data-dir", str(data), "--out-dir", str(out_dir)])
            self.assertEqual(rc, 0)
            train_lines = (out_dir / "dpo_train_balanced.jsonl").read_text(encoding="utf-8").strip().splitlines()
            eval_lines = (out_dir / "dpo_eval_unseen_balanced.jsonl").read_text(encoding="utf-8").strip().splitlines()
            self.assertTrue(train_lines and eval_lines)
            first = json.loads(train_lines[0])
            self.assertEqual(set(first), {"prompt", "chosen", "rejected", "rejection_type", "sheet_id", "split"})
            self.assertEqual(json.loads(eval_lines[0])["split"], "eval_unseen")


class EvalSheetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sheets = L.load_sheets(DATA, "all")
        cls.index = L.sheet_index(cls.sheets)

    def test_chosen_sample_lines_score_perfect(self):
        items = [{"sheet_id": s["sheet_id"], "text": s["sample_line"]} for s in self.sheets]
        r = ES.evaluate_items(items, self.index)
        self.assertEqual(r["taboo_detection"]["rate_pct"], 0.0)
        self.assertEqual(r["ending_match"]["rate_pct"], 100.0)
        self.assertEqual(r["addressing_compliance"]["rate_pct"], 100.0)
        self.assertEqual(r["length"]["over_max_rate_pct"], 0.0)
        self.assertEqual(r["any_violation"]["rate_pct"], 0.0)

    def test_synthetic_rejected_detected_by_type(self):
        pairs = DPO.build_synthetic_pairs(self.sheets)
        by_type = {t: [] for t in DPO.REJECTION_TYPES[1:]}
        for p in pairs:
            by_type[p["rejection_type"]].append({"sheet_id": p["sheet_id"], "text": p["rejected"]})
        rep = {t: ES.evaluate_items(items, self.index) for t, items in by_type.items()}
        self.assertEqual(rep["wrong_addressing"]["addressing_compliance"]["rate_pct"], 0.0)
        self.assertEqual(rep["taboo_word"]["taboo_detection"]["rate_pct"], 100.0)
        self.assertEqual(rep["modern_slang"]["slang_detection"]["rate_pct"], 100.0)
        self.assertEqual(rep["ending_mismatch"]["ending_match"]["rate_pct"], 0.0)

    def test_self_test_runs_and_passes(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc, report = ES.run_self_test(DATA)
        self.assertEqual(rc, 0)
        self.assertTrue(report["all_passed"])
        self.assertEqual(report["chosen"]["matched"], 100)
        self.assertEqual(report["chosen"]["taboo_detection"]["rate_pct"], 0.0)
        self.assertEqual(report["chosen"]["ending_match"]["rate_pct"], 100.0)
        self.assertEqual(report["chosen"]["addressing_compliance"]["rate_pct"], 100.0)
        out = buf.getvalue()
        self.assertIn("SELF-TEST PASS", out)
        self.assertIn("chosen (100종 sample_line)", out)

    def test_predictions_cli_and_json_output(self):
        chosen = self.sheets[0]
        wrong_type = self.sheets[1]
        wrong_addressing = DPO.corrupt_wrong_addressing(wrong_type)
        with tempfile.TemporaryDirectory() as tmp:
            preds = Path(tmp) / "preds.jsonl"
            lines = [
                {"sheet_id": chosen["sheet_id"], "text": chosen["sample_line"]},
                {"sheet_id": wrong_type["sheet_id"], "text": wrong_addressing},
            ]
            preds.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in lines) + "\n", encoding="utf-8")
            out_json = Path(tmp) / "report.json"
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = ES.main(["--predictions", str(preds), "--json", str(out_json)])
            self.assertEqual(rc, 0)
            report = json.loads(out_json.read_text(encoding="utf-8"))
            self.assertEqual(report["total"], 2)
            self.assertEqual(report["matched"], 2)
            self.assertEqual(report["taboo_detection"]["detected"], 1)
            self.assertEqual(report["addressing_compliance"]["passed"], 1)

    def test_predictions_sheet_split_filter_marks_unmatched(self):
        with tempfile.TemporaryDirectory() as tmp:
            preds = Path(tmp) / "preds.jsonl"
            rec = {"sheet_id": "cs001", "text": self.sheets[0]["sample_line"]}
            preds.write_text(json.dumps(rec, ensure_ascii=False) + "\n", encoding="utf-8")
            out_json = Path(tmp) / "report.json"
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = ES.main(["--predictions", str(preds), "--sheet-split", "eval_unseen", "--json", str(out_json)])
            self.assertEqual(rc, 0)
            report = json.loads(out_json.read_text(encoding="utf-8"))
            self.assertEqual(report["matched"], 0)
            self.assertEqual(report["unmatched"], 1)

    def test_load_predictions_aliases(self):
        with tempfile.TemporaryDirectory() as tmp:
            preds = Path(tmp) / "p.jsonl"
            preds.write_text(json.dumps({"id": "cs001", "pred": "손님, 안녕하세요."}, ensure_ascii=False) + "\n", encoding="utf-8")
            items = ES.load_predictions(preds)
            self.assertEqual(items, [{"sheet_id": "cs001", "text": "손님, 안녕하세요."}])

    def test_length_distribution_metrics(self):
        sheet = self.sheets[0]
        items = [
            {"sheet_id": sheet["sheet_id"], "text": sheet["sample_line"]},
            {"sheet_id": sheet["sheet_id"], "text": "손님 " + "가" * (sheet["max_sentence_chars"] + 3)},
        ]
        r = ES.evaluate_items(items, self.index)
        self.assertEqual(r["length"]["over_max"], 1)
        self.assertEqual(r["length"]["over_max_rate_pct"], 50.0)
        self.assertGreaterEqual(r["length"]["p95"], r["length"]["median"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
