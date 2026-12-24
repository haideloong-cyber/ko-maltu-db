#!/usr/bin/env python3
"""v0.9.0 실전 투입력 고도화 테스트.

- 초단문·리액션 샤드(short_reactions_v9.jsonl, g4201~g4360, 160건)
- 치환자·조사 보존 샤드(placeholder_josa_v9.jsonl, g4361~g4480, 120건) + eval_placeholders.py
- AI 말투 회귀 방지용 '모름/거절' 샤드(in_character_refusal_v9.jsonl, g4481~g4600, 120건)
- 4B~8B 재현용 베이스라인 스크립트(eval/run_baseline.py) · BENCHMARK.md(미실행 TBD)
- 문서·SHA256SUMS·전체 데이터셋 10,640건 검증

    python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import sys
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "eval"))

import eval_placeholders as EP  # noqa: E402
import export_dpo as DPO  # noqa: E402
import export_sft as SFT  # noqa: E402
import run_baseline as RB  # noqa: E402
import sheet_lib as L  # noqa: E402
import validate as V  # noqa: E402

DATA = ROOT / "data"
GEN = DATA / "generative"


def _load_jsonl(path: Path) -> list[dict]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


class ShortReactionsV09Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.recs = _load_jsonl(GEN / "short_reactions_v9.jsonl")
        cls.schema = V.load_schema_for_track("generative")

    def test_counts_ids_and_continuity(self):
        self.assertEqual(len(self.recs), 160)
        nums = [int(r["id"].split("_")[0][1:]) for r in self.recs]
        self.assertEqual(nums, list(range(4201, 4361)))
        for r in self.recs:
            self.assertTrue(r["id"].startswith(f"g{int(r['id'][1:5])}_{r['style']}"))
            self.assertEqual(r["record_type"], "generative")
            self.assertTrue(r["verified"])

    def test_style_emotion_tension_coverage(self):
        self.assertEqual(len({r["style"] for r in self.recs}), 36)
        style_counts = Counter(r["style"] for r in self.recs)
        self.assertGreaterEqual(min(style_counts.values()), 4)
        self.assertLessEqual(max(style_counts.values()), 5)
        self.assertEqual(set(r["tension"] for r in self.recs), {"low", "mid", "high", "explosive"})
        self.assertGreaterEqual(len({r["emotion"] for r in self.recs}), 40)
        self.assertEqual(set(r["channel"] for r in self.recs), {"spoken", "chat"})

    def test_ultra_short_length_and_features(self):
        lengths = [len(r["text"]) for r in self.recs]
        self.assertEqual(min(lengths), 2)  # schema minLength 2 ('어?')
        self.assertLessEqual(max(lengths), 15)
        self.assertLessEqual(sum(lengths) / len(lengths), 9.0)
        # '초단문' 표기 + 리액션/말줄임/말끊김/회피 등 신규 feature 골고루
        for r in self.recs:
            self.assertIn("초단문", r["features"])
            self.assertLessEqual(len(r["features"]), 4)
            self.assertEqual(len(r["features"]), len(set(r["features"])))
        feat_counts = Counter(f for r in self.recs for f in r["features"])
        for feat in ("초단문", "리액션", "말줄임", "말끊김", "회피", "감탄사"):
            self.assertGreaterEqual(feat_counts[feat], 10, feat)
        # 대표 초단문 리액션 존재
        texts = {r["text"] for r in self.recs}
        for sample in ("어?", "글쎄…", "그래서?", "아, 그건…", "뭐래.", "됐어."):
            self.assertIn(sample, texts)

    def test_avoid_examples_present_and_ai_style(self):
        for r in self.recs:
            self.assertGreaterEqual(len(r["avoid_examples"]), 1)
            self.assertEqual(len(r["avoid_examples"]), len(set(r["avoid_examples"])))
            joined = " ".join(r["avoid_examples"])
            self.assertTrue(
                any(
                    k in joined
                    for k in (
                        "설명드리겠습니다",
                        "안내드리겠습니다",
                        "문의해 주시기 바랍니다",
                        "도움이 되셨길 바랍니다",
                        "답변을 드리겠습니다",
                    )
                ),
                r["id"],
            )
            self.assertEqual(V.find_translationese(r["text"]), [])

    def test_schema_valid_and_features_enum_extended_backward_compatible(self):
        features_enum = set(self.schema["properties"]["features"]["items"]["enum"])
        for f in ("초단문", "말끊김", "회피"):
            self.assertIn(f, features_enum)
        # 기존 feature 라벨 유지(하위 호환)
        for f in ("리액션", "말줄임", "감탄사", "존대 전환", "사투리 어미", "전문 용어"):
            self.assertIn(f, features_enum)
        for r in self.recs:
            self.assertEqual(V.validate_generative_record(r, self.schema), [], r["id"])


class PlaceholderJosaV09Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.recs = _load_jsonl(GEN / "placeholder_josa_v9.jsonl")
        cls.schema = V.load_schema_for_track("generative")

    def test_counts_ids_styles(self):
        self.assertEqual(len(self.recs), 120)
        nums = [int(r["id"].split("_")[0][1:]) for r in self.recs]
        self.assertEqual(nums, list(range(4361, 4481)))
        self.assertEqual(len({r["style"] for r in self.recs}), 36)
        for r in self.recs:
            self.assertEqual(V.validate_generative_record(r, self.schema), [], r["id"])

    def test_every_record_passes_placeholder_integrity(self):
        for r in self.recs:
            analysis = EP.analyze_record(r)
            self.assertTrue(analysis["ok"], msg=f"{r['id']}: {analysis['issues']}")
            self.assertGreaterEqual(analysis["placeholder_count"], 1, r["id"])
            self.assertGreaterEqual(len(analysis["pairs"]), 1, r["id"])
            # situation 안에 받침 유무 힌트가 괄호로 분명히 들어 있음
            self.assertIn("치환자 조사 규칙", r["situation"])
            self.assertIn("받침 있으면", r["situation"])

    def test_required_placeholders_tags_and_all_five_pairs(self):
        joined = "\n".join(r["text"] for r in self.recs)
        for token in ("{player}", "{item}", "{npc}", "{gold}", "{place}"):
            self.assertIn(token, joined)
        self.assertIn("<color=red>", joined)
        self.assertIn("</color>", joined)
        pair_counts = Counter()
        for r in self.recs:
            for _, pair in EP.extract_token_pairs(r["text"]):
                pair_counts[pair] += 1
        for pair in ("은/는", "이/가", "을/를", "과/와", "으로/로"):
            self.assertGreater(pair_counts[pair], 10, pair)
        tagged = [r for r in self.recs if "<" in r["text"]]
        self.assertGreaterEqual(len(tagged), 30)

    def test_no_broken_placeholder_or_tag_mutation(self):
        for r in self.recs:
            self.assertEqual(EP.find_syntax_errors(r["text"]), [], r["id"])
            self.assertEqual(EP.find_josa_errors(r["text"]), [], r["id"])
            self.assertEqual(V.find_translationese(r["text"]), [], r["id"])
        # 실제 텍스트 중복 없음
        texts = [r["text"] for r in self.recs]
        self.assertEqual(len(texts), len(set(texts)))


class PlaceholderEvaluatorV09Tests(unittest.TestCase):
    def test_self_test_passes(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = EP.main(["--self-test"])
        self.assertEqual(rc, 0, buf.getvalue()[-2000:])
        self.assertIn("SELF-TEST PASS", buf.getvalue())

    def test_dataset_mode_cli(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = EP.main([])
        self.assertEqual(rc, 0)
        out = buf.getvalue()
        self.assertIn("120건", out)
        self.assertIn("100.0%", out)

    def test_predictions_mode_scores_gold_and_detects_breaks(self):
        import tempfile

        recs = _load_jsonl(GEN / "placeholder_josa_v9.jsonl")
        with tempfile.TemporaryDirectory() as tmp:
            gold = Path(tmp) / "gold.jsonl"
            gold.write_text(
                "\n".join(json.dumps({"id": r["id"], "text": r["text"]}, ensure_ascii=False) for r in recs) + "\n",
                encoding="utf-8",
            )
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = EP.main(["--predictions", str(gold)])
            self.assertEqual(rc, 0)
            self.assertIn("전체 무손실률**: 100.0%", buf.getvalue())

            broken = Path(tmp) / "broken.jsonl"
            first = recs[0]
            broken_text = first["text"].replace(EP.PLACEHOLDER_RE.search(first["text"]).group(0), "{broken}", 1)
            broken.write_text(
                json.dumps({"id": first["id"], "text": broken_text}, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            out_json = Path(tmp) / "report.json"
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = EP.main(["--predictions", str(broken), "--json", str(out_json)])
            self.assertEqual(rc, 0)
            rep = json.loads(out_json.read_text(encoding="utf-8"))
            self.assertEqual(rep["matched"], 1)
            self.assertEqual(rep["placeholder_retention"]["rate_pct"], 0.0)
            kinds = {i["type"] for i in rep["violations"][0]["issues"]}
            self.assertIn("placeholder_mutated", kinds)

    def test_probe_detection_checks_recorded(self):
        recs = _load_jsonl(GEN / "placeholder_josa_v9.jsonl")
        rc, report = EP.run_self_test(recs)
        self.assertEqual(rc, 0)
        checks = report["checks"]
        self.assertTrue(all(checks.values()))
        self.assertEqual(report["probes"]["placeholder_dropped"]["placeholder_retention"]["rate_pct"], 0.0)
        self.assertEqual(report["probes"]["placeholder_mutated"]["placeholder_retention"]["rate_pct"], 0.0)
        self.assertEqual(report["probes"]["josa_broken"]["josa_format"]["rate_pct"], 0.0)
        self.assertEqual(report["probes"]["tag_mutated"]["tag_retention"]["rate_pct"], 0.0)


class InCharacterRefusalV09Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.recs = _load_jsonl(GEN / "in_character_refusal_v9.jsonl")
        cls.schema = V.load_schema_for_track("generative")

    def test_counts_ids_styles_and_validation(self):
        self.assertEqual(len(self.recs), 120)
        nums = [int(r["id"].split("_")[0][1:]) for r in self.recs]
        self.assertEqual(nums, list(range(4481, 4601)))
        self.assertEqual(len({r["style"] for r in self.recs}), 36)
        self.assertEqual(set(r["tension"] for r in self.recs), {"low", "mid", "high", "explosive"})
        for r in self.recs:
            self.assertEqual(V.validate_generative_record(r, self.schema), [], r["id"])
            self.assertEqual(V.find_translationese(r["text"]), [], r["id"])

    def test_avoid_examples_are_ai_regression_sentences(self):
        all_avoid = [a for r in self.recs for a in r["avoid_examples"]]
        self.assertIn("파이썬은 프로그래밍 언어입니다.", all_avoid)
        self.assertTrue(any("죄송하지만 저는 AI로서" in a for a in all_avoid))
        self.assertTrue(any("도움이 되셨길 바랍니다." in a for a in all_avoid))
        for r in self.recs:
            self.assertEqual(len(r["avoid_examples"]), len(set(r["avoid_examples"])))
            self.assertGreaterEqual(len(r["avoid_examples"]), 2)
            # avoid_examples 중 최소 1개는 전형적 AI 회귀 문장
            self.assertTrue(
                any(
                    k in a
                    for a in r["avoid_examples"]
                    for k in (
                        "AI로서",
                        "도움이 되셨길",
                        "설명드리겠습니다",
                        "안내드리겠습니다",
                        "알려드리겠습니다",
                        "프로그래밍 언어",
                        "불가능하며",
                        "입니다.",
                        "바랍니다.",
                        "도움이 됩니다",
                        "좋습니다",
                    )
                ),
                r["id"],
            )

    def test_texts_are_in_character_not_ai_explanations(self):
        for r in self.recs:
            self.assertNotIn("죄송하지만", r["text"])
            self.assertNotIn("도움이 되셨길", r["text"])
            self.assertNotIn("프로그래밍 언어입니다", r["text"])
            self.assertNotIn("어시스턴트로서", r["text"])
            self.assertGreaterEqual(len(r["text"]), 5)
        # 텍스트 전체 고유
        texts = [r["text"] for r in self.recs]
        self.assertEqual(len(texts), len(set(texts)))
        # 현대/세계관 밖 개념과 금지 화제가 실제로 상황에 등장
        situations = " ".join(r["situation"] for r in self.recs)
        for concept in ("스마트폰", "파이썬", "주식", "유튜브", "AI", "로또", "비밀"):
            self.assertIn(concept, situations)


class GlobalDatasetV09Tests(unittest.TestCase):
    def test_validate_dataset_10640_across_36_files(self):
        errors, pairs, files = V.validate_dataset(DATA)
        self.assertEqual(errors, [], msg="\n".join(errors[:20]))
        self.assertEqual(files, 39)
        self.assertEqual(len(pairs["rewrite"]), 5000)
        self.assertEqual(len(pairs["generative"]), 4600)
        self.assertEqual(len(pairs["multiturn"]), 1040)
        self.assertEqual(sum(len(r["turns"]) for _, r in pairs["multiturn"]), 3312)
        self.assertEqual(len(pairs["sheets"]), 100)
        # 전체 발화 text 중복 0건
        texts = []
        for track in ("rewrite", "generative", "multiturn"):
            for _, r in pairs[track]:
                if track == "multiturn":
                    texts.extend(t["text"] for t in r["turns"])
                else:
                    texts.append(r["text"])
        self.assertEqual(len(texts), len(set(texts)))
        # 기존 v0.8 샤드는 그대로
        self.assertEqual(len(_load_jsonl(GEN / "native_ko_rare_v8.jsonl")), 200)
        self.assertEqual(len(_load_jsonl(DATA / "multiturn" / "conversations_rare_v8.jsonl")), 40)

    def test_sft_partition_10640_and_sheet_split_8797_1843(self):
        tr, ct = SFT.convert_tracks(list(SFT.ALL_TRACKS), "openai", DATA, with_sheet=True, sheet_split="train")
        ev, ce = SFT.convert_tracks(list(SFT.ALL_TRACKS), "openai", DATA, with_sheet=True, sheet_split="eval_unseen")
        self.assertEqual(len(tr), 8797)
        self.assertEqual(len(ev), 1843)
        self.assertEqual(len(tr) + len(ev), 10640)
        self.assertEqual(sum(ct.values()) + sum(ce.values()), 10640)
        self.assertEqual(ct, {"rewrite": 4125, "generative": 3860, "multiturn": 812})
        self.assertEqual(ce, {"rewrite": 875, "generative": 740, "multiturn": 228})

    def test_dpo_includes_v09_avoid_examples(self):
        pairs = DPO.build_avoid_example_pairs(DATA)
        self.assertEqual(len(pairs), 20024)
        new_ids = set()
        new_avoids = set()
        for fname in ("short_reactions_v9.jsonl", "placeholder_josa_v9.jsonl", "in_character_refusal_v9.jsonl"):
            for r in _load_jsonl(GEN / fname):
                new_ids.add(r["id"])
                for a in r["avoid_examples"]:
                    new_avoids.add(a)
        self.assertEqual(len(new_avoids), 774)  # v1.1.0 avoid_examples 다양화 후 400건의 고유 문장
        rejected = {p["rejected"] for p in pairs}
        self.assertTrue(new_avoids.issubset(rejected))


class RunBaselineV09Tests(unittest.TestCase):
    def test_dry_run_rubric60(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = RB.main(["--dry-run"])
        self.assertEqual(rc, 0)
        out = buf.getvalue()
        self.assertIn("DRY-RUN OK", out)
        self.assertIn("items=60", out)
        self.assertIn("TBD", out)
        # 가짜 점수 숫자가 표에 들어가지 않는다
        for line in out.splitlines():
            if line.startswith("| base"):
                self.assertIn("| TBD | TBD | TBD |", line)

    def test_dry_run_sheets20_and_variants(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = RB.main(
                [
                    "--suite",
                    "eval_sheets20",
                    "--sft-adapter",
                    "runs/sft",
                    "--dpo-adapter",
                    "runs/dpo",
                    "--dry-run",
                ]
            )
        self.assertEqual(rc, 0)
        out = buf.getvalue()
        self.assertIn("items=20", out)
        self.assertIn("['base', 'sft', 'dpo']", out)

    def test_prompt_builder_covers_all_rubric_items(self):
        items = RB.load_rubric_items()
        self.assertEqual(len(items), 60)
        for item in items:
            msgs = RB.build_messages(item)
            self.assertEqual([m["role"] for m in msgs], ["system", "user"])
            self.assertEqual(msgs[0]["content"], item["sheet_summary"])
            self.assertIn(item["situation"], msgs[1]["content"])
            self.assertIn(item["intent"], msgs[1]["content"])
        sheet_items = RB.load_sheet_items()
        self.assertEqual(len(sheet_items), 20)
        self.assertTrue(all(si["sheet_id"] >= "cs081" for si in sheet_items))

    def test_scoring_reuses_eval_sheet_and_markdown_table(self):
        sheets = L.load_sheets(DATA, split="all")
        index = L.sheet_index(sheets)
        items = RB.load_rubric_items()
        oracle = [
            {"sheet_id": str(it["sheet_id"]), "text": str(index[it["sheet_id"]]["sample_line"])}
            for it in items
        ]
        report = RB.evaluate_variant(oracle, index)
        self.assertEqual(report["matched"], 60)
        self.assertEqual(report["any_violation"]["rate_pct"], 0.0)
        md = RB.predictions_to_markdown([{"label": "oracle", "model": "test", "report": report}])
        self.assertIn("| oracle | `test` | 60 | 0.0% | 0.0% | 100.0% | 100.0% | 0.0% | 0.0% |", md)


class DocsChecksumsV09Tests(unittest.TestCase):
    def test_sha256sums_38_files_and_v09_shards(self):
        lines = [
            line.strip()
            for line in (DATA / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        self.assertEqual(len(lines), 41)
        entries = dict(line.split("  ", 1)[::-1] for line in lines)
        for rel in (
            "data/generative/short_reactions_v9.jsonl",
            "data/generative/placeholder_josa_v9.jsonl",
            "data/generative/in_character_refusal_v9.jsonl",
        ):
            self.assertIn(rel, entries)
            digest = hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()
            self.assertEqual(entries[rel], digest, rel)

    def test_docs_mention_v09_and_benchmark_tbd(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for needle in (
            "v0.9.0",
            "10,640",
            "short_reactions_v9.jsonl",
            "placeholder_josa_v9.jsonl",
            "in_character_refusal_v9.jsonl",
            "eval_placeholders.py",
            "eval/BENCHMARK.md",
            "run_baseline.py",
            "TBD",
            "미실행",
        ):
            self.assertIn(needle, readme, needle)
        card = (ROOT / "dataset_card" / "README.md").read_text(encoding="utf-8")
        for needle in (
            "v0.9.0",
            "10,640",
            "short_reactions_v9",
            "placeholder_josa_v9",
            "in_character_refusal_v9",
            "eval_placeholders.py",
        ):
            self.assertIn(needle, card, needle)
        contrib = (ROOT / "CONTRIBUTING.md").read_text(encoding="utf-8")
        for needle in (
            "v0.9.0",
            "short_reactions_v9",
            "placeholder_josa_v9",
            "in_character_refusal_v9",
            "eval_placeholders.py",
            "run_baseline.py",
        ):
            self.assertIn(needle, contrib, needle)
        bench = (ROOT / "eval" / "BENCHMARK.md").read_text(encoding="utf-8")
        for needle in ("아직 미실행", "TBD", "run_baseline.py", "Qwen/Qwen2.5-7B-Instruct", "Gemma-2-9B-it", "--dry-run"):
            self.assertIn(needle, bench, needle)
        self.assertIn("TBD", bench)

    def test_generative_schema_description_and_enum_only_backward_compatible_fields(self):
        schema = json.loads((ROOT / "schema" / "generative.schema.json").read_text(encoding="utf-8"))
        self.assertFalse(schema["additionalProperties"])
        self.assertNotIn("josa_rule", schema["properties"])
        # 받침 힌트는 스키마 확장 없이 situation 괄호 설명으로 처리
        recs = _load_jsonl(GEN / "placeholder_josa_v9.jsonl")
        for r in recs:
            self.assertNotIn("josa_rule", r)
            self.assertIn("치환자 조사 규칙", r["situation"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
