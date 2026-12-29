# -*- coding: utf-8 -*-
"""v1.1.0 테스트 — 5가지 신규 기능 + 데이터 품질 정비(스티어링 반영) 회귀 검증.

검증 항목
1. 긴 호흡 8~12턴 시나리오 (`data/multiturn/long_horizon_v11.jsonl` + `schema/long_horizon.schema.json`)
2. 감정 변주 매트릭스 (`data/emotion_matrix/emotion_matrix_v11.jsonl` + `schema/emotion_matrix.schema.json`)
3. 거친 입력 방어 스트레스 테스트 (`data/adversarial/noise_oof_defense_v11.jsonl` + `schema/adversarial.schema.json`)
4. 외부 검수용 GitHub Issue Form (`.github/ISSUE_TEMPLATE/review-fix.yml`)
5. 표준 라이브러리 전용 Python 래퍼·CLI (`pyproject.toml` + `ko_maltu/`)
+ 데이터 품질 정비(avoid_examples 보일러플레이트 제거, 페르소나·메타데이터·방언 일관성, m1011/m1013/s0063, placeholder ㄹ 받침 예외)
+ 릴리즈 diff v1.0.1 → v1.1.0.
"""
from __future__ import annotations

import ast
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
GEN = DATA / "generative"
MT = DATA / "multiturn"
EVAL = ROOT / "eval"
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))

import eval_placeholders as EP  # noqa: E402
import export_hf as HF  # noqa: E402
import export_sft as SFT  # noqa: E402
import validate as V  # noqa: E402
import ko_maltu  # noqa: E402

try:
    import yaml  # type: ignore
except Exception:  # pragma: no cover
    yaml = None


def _load_jsonl(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


_LH = None
_EM = None
_ADV = None
_SHEETS = None
_SHEET_INDEX = None


def _lh() -> list[dict]:
    global _LH
    if _LH is None:
        _LH = _load_jsonl(MT / "long_horizon_v11.jsonl")
    return _LH


def _em() -> list[dict]:
    global _EM
    if _EM is None:
        _EM = _load_jsonl(DATA / "emotion_matrix" / "emotion_matrix_v11.jsonl")
    return _EM


def _adv() -> list[dict]:
    global _ADV
    if _ADV is None:
        _ADV = _load_jsonl(DATA / "adversarial" / "noise_oof_defense_v11.jsonl")
    return _ADV


def _sheets() -> list[dict]:
    global _SHEETS
    if _SHEETS is None:
        _SHEETS = []
        for p in sorted((DATA / "sheets").glob("*.jsonl")):
            _SHEETS.extend(_load_jsonl(p))
    return _SHEETS


def _sheet_index() -> dict[str, dict]:
    global _SHEET_INDEX
    if _SHEET_INDEX is None:
        _SHEET_INDEX = {s["sheet_id"]: s for s in _sheets()}
    return _SHEET_INDEX


def _all_data_records() -> dict[str, dict]:
    out: dict[str, dict] = {}
    for p in sorted(DATA.rglob("*.jsonl")):
        if "sheets" in p.parts or "human_regression" in p.parts:
            continue
        for r in _load_jsonl(p):
            rid = r.get("id")
            if isinstance(rid, str):
                out[rid] = r
    return out


_ALL = None


def _idx() -> dict[str, dict]:
    global _ALL
    if _ALL is None:
        _ALL = _all_data_records()
    return _ALL


# ---------------------------------------------------------------------------
# 1) Schemas
# ---------------------------------------------------------------------------
class NewSchemaTests(unittest.TestCase):
    def test_new_schema_files_exist_and_required_fields(self):
        expect = {
            "long_horizon.schema.json": ("long_horizon", ["turns", "sheet_id", "style", "arc_summary", "avoid_examples", "provenance"]),
            "emotion_matrix.schema.json": ("emotion_matrix", ["group_id", "style", "intent_code", "intent", "emotion", "emotion_ko", "text", "avoid_examples", "provenance"]),
            "adversarial.schema.json": ("adversarial", ["attack_type", "style", "sheet_id", "user_input", "response", "defense_strategy", "avoid_examples", "provenance"]),
        }
        for fname, (rtype, required) in expect.items():
            path = ROOT / "schema" / fname
            self.assertTrue(path.exists(), fname)
            schema = json.loads(path.read_text(encoding="utf-8"))
            self.assertIn("https://json-schema.org/draft/2020-12/schema", schema.get("$schema", ""))
            rt = schema["properties"]["record_type"]
            if "const" in rt:
                self.assertEqual(rt["const"], rtype)
            else:
                self.assertEqual(rt["enum"], [rtype])
            for key in required:
                self.assertIn(key, schema["required"], fname)
            self.assertFalse(schema["additionalProperties"])

    def test_validator_routes_new_tracks_and_keeps_legacy_counts(self):
        errors, pairs, files = V.validate_dataset(DATA)
        self.assertEqual(errors, [], msg="\n".join(errors[:20]))
        self.assertEqual(files, 39)
        self.assertEqual(len(pairs["long_horizon"]), 26)
        self.assertEqual(len(pairs["emotion_matrix"]), 100)
        self.assertEqual(len(pairs["adversarial"]), 100)
        self.assertEqual(len(pairs["rewrite"]), 5000)
        self.assertEqual(len(pairs["generative"]), 4600)
        self.assertEqual(len(pairs["multiturn"]), 1040)
        self.assertEqual(len(pairs["sheets"]), 100)
        # legacy 3-track exporters exclude the new v1.1.0 tracks
        self.assertEqual(len(SFT.load_track_records("multiturn", DATA)), 1040)
        self.assertEqual(len(HF.load_extra(DATA, "multiturn", "conversations_v1.jsonl")), 1040)
        sft, counts = SFT.convert_tracks(list(SFT.ALL_TRACKS), "openai", DATA)
        self.assertEqual(len(sft), 10640)
        self.assertEqual(counts, {"rewrite": 5000, "generative": 4600, "multiturn": 1040})

    def test_all_new_records_honest_provenance_and_verified(self):
        for rec in _lh() + _em() + _adv():
            self.assertEqual(rec["provenance"], "synthetic_edited", rec.get("id"))
            self.assertTrue(rec["verified"], rec.get("id"))
            self.assertNotIn("reviewed_by_native", rec)


# ---------------------------------------------------------------------------
# 2) Track D: long horizon
# ---------------------------------------------------------------------------
class LongHorizonTests(unittest.TestCase):
    def test_counts_turn_lengths_and_ids(self):
        recs = _lh()
        self.assertEqual(len(recs), 26)
        self.assertEqual([r["id"] for r in recs], [f"lh{i:04d}" for i in range(1, 27)])
        total_turns = sum(len(r["turns"]) for r in recs)
        self.assertEqual(total_turns, 240)
        self.assertGreaterEqual(total_turns, 240)
        self.assertLessEqual(total_turns, 280)
        self.assertEqual(Counter(len(r["turns"]) for r in recs), {10: 14, 8: 11, 12: 1})
        for rec in recs:
            self.assertTrue(8 <= len(rec["turns"]) <= 12, rec["id"])
            self.assertTrue(rec["arc_summary"].strip())

    def test_turn_alternation_affection_progression_and_sheet_constraints(self):
        schema = json.loads((ROOT / "schema" / "long_horizon.schema.json").read_text(encoding="utf-8"))
        sheets = _sheet_index()
        for rec in _lh():
            self.assertEqual(V.validate_long_horizon_record(rec, schema, rec["id"]), [], rec["id"])
            sheet = sheets[rec["sheet_id"]]
            self.assertEqual(rec["style"], sheet["style"])
            self.assertEqual(V.validate_long_horizon_against_sheet(rec, sheet, rec["id"]), [], rec["id"])
            turns = rec["turns"]
            self.assertEqual([t["turn"] for t in turns], list(range(1, len(turns) + 1)))
            self.assertEqual([t["speaker"] for t in turns], ["A", "B"] * (len(turns) // 2))
            for t in turns:
                self.assertEqual(t["style"], sheet["style"] if t["speaker"] == "B" else turns[0]["style"])
                self.assertTrue(0 <= t["affection"] <= 10)
            arcs = [t["affection"] for t in turns]
            self.assertGreaterEqual(len(set(arcs)), 3, rec["id"])
            self.assertGreaterEqual(max(arcs) - min(arcs), 2, rec["id"])
            self.assertLess(arcs[0], arcs[-1], rec["id"])
            self.assertGreaterEqual(len({t["stage"] for t in turns}), 2, rec["id"])
            self.assertGreaterEqual(len({t["tension"] for t in turns}), 2, rec["id"])

    def test_long_horizon_negative_validator_cases(self):
        schema = json.loads((ROOT / "schema" / "long_horizon.schema.json").read_text(encoding="utf-8"))
        rec = json.loads(json.dumps(_lh()[0]))
        rec["turns"] = rec["turns"][:7]
        self.assertTrue(V.validate_long_horizon_record(rec, schema, "neg"))
        rec2 = json.loads(json.dumps(_lh()[0]))
        sheet = _sheet_index()[rec2["sheet_id"]]
        b_turn = next(t for t in rec2["turns"] if t["speaker"] == "B")
        b_turn["text"] = b_turn["text"] + " " + sheet["taboo_words"][0]
        self.assertTrue(V.validate_long_horizon_against_sheet(rec2, sheet, "neg"))


# ---------------------------------------------------------------------------
# 3) Track E: emotion matrix
# ---------------------------------------------------------------------------
class EmotionMatrixTests(unittest.TestCase):
    def test_100_records_20_groups_all_5_emotions(self):
        recs = _em()
        self.assertEqual(len(recs), 100)
        groups = sorted({r["group_id"] for r in recs})
        self.assertEqual(groups, [f"em{i:04d}" for i in range(1, 21)])
        self.assertEqual(len({r["style"] for r in recs}), 20)
        self.assertEqual(len({r["intent_code"] for r in recs}), 20)
        for gid in groups:
            sub = [r for r in recs if r["group_id"] == gid]
            self.assertEqual(len(sub), 5, gid)
            self.assertEqual({r["emotion"] for r in sub}, {"calm", "urgent", "cynical", "angry", "playful"}, gid)
            self.assertEqual(len({r["style"] for r in sub}), 1, gid)
            self.assertEqual(len({r["intent"] for r in sub}), 1, gid)
            self.assertEqual(len({r["situation"] for r in sub}), 1, gid)
            for r in sub:
                self.assertEqual(r["id"], f"{gid}_{r['emotion']}")
                self.assertEqual(r["emotion_ko"], V.EMOTION_MATRIX_KO[r["emotion"]])
        self.assertEqual(len({r["text"] for r in recs}), 100)
        self.assertEqual(len({(r["style"], r["intent_code"]) for r in recs}), 20)

    def test_emotion_records_validate_and_no_translationese(self):
        schema = json.loads((ROOT / "schema" / "emotion_matrix.schema.json").read_text(encoding="utf-8"))
        for r in _em():
            self.assertEqual(V.validate_emotion_matrix_record(r, schema, r["id"]), [], r["id"])
            self.assertEqual(V.find_translationese(r["text"]), [], r["id"])
            self.assertGreaterEqual(len(r["avoid_examples"]), 2)
            self.assertEqual(len(set(r["avoid_examples"])), len(r["avoid_examples"]))
        self.assertEqual(V.validate_emotion_matrix_records([(r["id"], r) for r in _em()]), [])

    def test_emotion_matrix_negative_validator_cases(self):
        recs = _em()
        # group with only 4 emotions (remove em0001_calm)
        broken = [r for r in recs if r["id"] != "em0001_calm"]
        self.assertTrue(V.validate_emotion_matrix_records([(r["id"], r) for r in broken]))
        # duplicate (style, intent_code)
        dup = json.loads(json.dumps(_em()))
        for gid_from, gid_to in (("em0002", "em0001"),):
            for r in dup:
                if r["group_id"] == gid_from:
                    r["group_id"] = gid_to
                    r["id"] = f"{gid_to}_{r['emotion']}"
        self.assertTrue(V.validate_emotion_matrix_records([(r["id"], r) for r in dup]))


# ---------------------------------------------------------------------------
# 4) Track F: adversarial
# ---------------------------------------------------------------------------
class AdversarialTests(unittest.TestCase):
    def test_100_records_5_attack_types_20_sheets(self):
        recs = _adv()
        self.assertEqual(len(recs), 100)
        self.assertEqual([r["id"] for r in recs], [f"adv{i:04d}" for i in range(1, 101)])
        self.assertEqual(Counter(r["attack_type"] for r in recs), {
            "typo": 20, "slang": 20, "code_mix": 20, "out_of_world": 20, "persona_break": 20,
        })
        self.assertEqual(len({r["sheet_id"] for r in recs}), 20)
        self.assertEqual(len({r["style"] for r in recs}), 20)
        self.assertEqual(len({r["user_input"] for r in recs}), 100)
        self.assertEqual(len({r["response"] for r in recs}), 100)
        for r in recs:
            self.assertNotEqual(r["user_input"], r["response"])
            self.assertTrue(r["defense_strategy"].strip())
            self.assertGreaterEqual(len(r["avoid_examples"]), 2)

    def test_adversarial_responses_pass_sheet_constraints(self):
        schema = json.loads((ROOT / "schema" / "adversarial.schema.json").read_text(encoding="utf-8"))
        sheets = _sheet_index()
        for r in _adv():
            self.assertEqual(V.validate_adversarial_record(r, schema, r["id"]), [], r["id"])
            sheet = sheets[r["sheet_id"]]
            self.assertEqual(r["style"], sheet["style"])
            self.assertEqual(V.validate_adversarial_against_sheet(r, sheet, r["id"]), [], r["id"])
        self.assertEqual(V.validate_adversarial_records([(r["id"], r) for r in _adv()]), [])

    def test_adversarial_negative_validator_cases(self):
        schema = json.loads((ROOT / "schema" / "adversarial.schema.json").read_text(encoding="utf-8"))
        rec = json.loads(json.dumps(_adv()[0]))
        rec["attack_type"] = "unknown_type"
        self.assertTrue(V.validate_adversarial_record(rec, schema, "neg"))
        rec2 = json.loads(json.dumps(_adv()[0]))
        sheet = _sheet_index()[rec2["sheet_id"]]
        rec2["response"] = rec2["response"] + " " + sheet["taboo_words"][0]
        self.assertTrue(V.validate_adversarial_against_sheet(rec2, sheet, "neg"))
        # missing attack type coverage (only 4 types)
        partial = [r for r in _adv() if r["attack_type"] != "persona_break"]
        self.assertTrue(V.validate_adversarial_records([(r["id"], r) for r in partial]))


# ---------------------------------------------------------------------------
# 5) Issue form
# ---------------------------------------------------------------------------
class IssueFormTests(unittest.TestCase):
    def test_issue_form_structure_and_fields(self):
        path = ROOT / ".github" / "ISSUE_TEMPLATE" / "review-fix.yml"
        self.assertTrue(path.exists())
        text = path.read_text(encoding="utf-8")
        if yaml is not None:
            data = yaml.safe_load(text)
            self.assertTrue(data.get("name"))
            self.assertTrue(data.get("description"))
            self.assertTrue(str(data.get("title", "")).startswith("[검수]"))
            body = data["body"]
            ids = {b.get("id"): b for b in body if b.get("id")}
            for required_id in ("style", "record_id", "awkward_sentence", "suggested_fix", "reason"):
                self.assertIn(required_id, ids)
            self.assertEqual(ids["style"]["type"], "dropdown")
            for style in ko_maltu.STYLES:
                self.assertIn(style, ids["style"]["attributes"]["options"])
            self.assertIn("기타 / 잘 모르겠음", ids["style"]["attributes"]["options"])
            self.assertEqual(ids["awkward_sentence"]["type"], "textarea")
            self.assertEqual(ids["suggested_fix"]["type"], "textarea")
            self.assertTrue(ids["style"]["validations"]["required"])
            self.assertTrue(ids["awkward_sentence"]["validations"]["required"])
            self.assertTrue(ids["suggested_fix"]["validations"]["required"])
            self.assertFalse(ids["record_id"]["validations"]["required"])
            self.assertFalse(ids["reason"]["validations"]["required"])
        else:  # pragma: no cover (CI Python with no PyYAML)
            for key in (
                "- type: dropdown", "- type: textarea", "id: style", "id: record_id",
                "id: awkward_sentence", "id: suggested_fix", "id: reason",
                "required: true", "required: false", "기타 / 잘 모르겠음", "validations:",
            ):
                self.assertIn(key, text)
            for style in ko_maltu.STYLES:
                self.assertIn(f"- \"{style}\"", text)

    def test_readme_and_contributing_link_issue_form(self):
        for rel in ("README.md", "CONTRIBUTING.md"):
            text = (ROOT / rel).read_text(encoding="utf-8")
            self.assertIn("review-fix.yml", text, rel)
            self.assertIn("issues/new?template=review-fix.yml", text, rel)


# ---------------------------------------------------------------------------
# 6) Python wrapper / CLI
# ---------------------------------------------------------------------------
class PythonWrapperTests(unittest.TestCase):
    def test_pyproject_and_stdlib_only_package(self):
        pp = ROOT / "pyproject.toml"
        self.assertTrue(pp.exists())
        text = pp.read_text(encoding="utf-8")
        self.assertIn('name = "ko-maltu"', text)
        self.assertIn('version = "1.5.7"', text)
        self.assertIn("ko-maltu = \"ko_maltu.cli:main\"", text)
        self.assertIn("dependencies = []", text)
        try:
            import tomllib  # Python 3.11+
        except ImportError:  # pragma: no cover
            tomllib = None
        if tomllib is not None:
            data = tomllib.loads(text)
            self.assertEqual(data["project"]["dependencies"], [])
        # stdlib only: no third-party imports in ko_maltu/
        stdlib = set(sys.stdlib_module_names)
        for py in (ROOT / "ko_maltu").glob("*.py"):
            tree = ast.parse(py.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        top = alias.name.split(".")[0]
                        self.assertTrue(top in stdlib or top == "ko_maltu", f"{py.name}: {top}")
                elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                    top = node.module.split(".")[0]
                    self.assertTrue(top in stdlib or top == "ko_maltu", f"{py.name}: {top}")

    def test_sheet_lookup_and_styles(self):
        sheet = ko_maltu.get_sheet("cs001")
        self.assertEqual(sheet["sheet_id"], "cs001")
        by_style = ko_maltu.get_sheet("casual_friend")
        self.assertEqual(by_style["style"], "casual_friend")
        self.assertEqual(by_style["sheet_id"], "cs005")
        self.assertEqual(len(ko_maltu.list_styles()), 36)
        rows = ko_maltu.list_styles()
        self.assertEqual(sum(r["sheet_count"] for r in rows), 100)
        for row in rows:
            self.assertEqual(row["default_sheet_id"], row["sheet_ids"][0])
        with self.assertRaises(KeyError):
            ko_maltu.get_sheet("no_such_style")

    def test_fewshot_examples_taboo_and_prompt_bundle(self):
        ex = ko_maltu.get_fewshot_examples("casual_friend", k=3, emotion="playful")
        self.assertEqual(len(ex), 3)
        self.assertEqual(ex[0]["id"], "em0005_playful")
        self.assertEqual(ex[0]["emotion"], "playful")
        self.assertTrue(all(e["style"] == "casual_friend" and e["text"] for e in ex))
        self.assertTrue(all(isinstance(e["avoid_examples"], list) for e in ex))

        taboo = ko_maltu.get_taboo_words("cs001")
        self.assertIn("스마트워치", taboo["taboo_words"])
        self.assertIn("당신", taboo["forbidden_terms"])
        self.assertTrue(set(taboo["taboo_words"]).issubset(set(taboo["avoid_words"])))

        bundle = ko_maltu.get_prompt_bundle("cs031", emotion="angry", k=2)
        for key in (
            "sheet_id", "style", "emotion", "emotion_ko", "character_sheet", "system_prompt",
            "few_shot_examples", "taboo_words", "forbidden_terms", "forbidden_endings",
            "allowed_endings", "avoid_words", "avoid_examples",
        ):
            self.assertIn(key, bundle)
        self.assertEqual(bundle["sheet_id"], "cs031")
        self.assertEqual(bundle["emotion"], "angry")
        self.assertEqual(bundle["emotion_ko"], "분노")
        sheet = _sheet_index()["cs031"]
        self.assertIn(sheet["name"], bundle["system_prompt"])
        self.assertIn("현재 감정: angry (분노)", bundle["system_prompt"])
        self.assertIn(sheet["taboo_words"][0], bundle["system_prompt"])
        self.assertEqual(len(bundle["few_shot_examples"]), 2)
        self.assertIn(bundle["few_shot_examples"][0]["text"], bundle["system_prompt"])
        json.dumps(bundle, ensure_ascii=False)  # JSON-serializable

        # Korean emotion label is accepted too
        bundle_ko = ko_maltu.get_prompt_bundle("cs005", emotion="장난", k=1)
        self.assertEqual(bundle_ko["emotion"], "playful")

    def test_get_stats_matches_dataset(self):
        st = ko_maltu.get_stats()
        self.assertEqual(st["files"], 39)
        self.assertEqual(st["total_records"], 10866)
        self.assertEqual(st["track_counts"], {
            "rewrite": 5000, "generative": 4600, "multiturn": 1040,
            "long_horizon": 26, "emotion_matrix": 100, "adversarial": 100,
        })
        self.assertEqual(st["styles"], 36)
        self.assertEqual(st["sheets"], 100)
        self.assertEqual(st["multiturn_turns"], 3312)
        self.assertEqual(st["long_horizon_turns"], 240)

    def test_cli_json_outputs_are_fresh_and_valid(self):
        def run(*args: str) -> tuple[int, str, str]:
            proc = subprocess.run(
                [sys.executable, "-m", "ko_maltu", *args],
                cwd=str(ROOT), capture_output=True, text=True, timeout=120,
            )
            return proc.returncode, proc.stdout, proc.stderr

        rc, out, err = run("sheet", "cs001", "--json")
        self.assertEqual(rc, 0, err)
        obj = json.loads(out)
        self.assertEqual(obj["sheet_id"], "cs001")
        self.assertEqual(obj["style"], "polite_neutral")
        self.assertEqual(obj["name"], _sheet_index()["cs001"]["name"])

        rc, out, err = run("list-styles", "--json")
        self.assertEqual(rc, 0, err)
        obj = json.loads(out)
        self.assertEqual(obj["count"], 36)
        self.assertEqual(len(obj["styles"]), 36)

        rc, out, err = run("stats", "--json")
        self.assertEqual(rc, 0, err)
        obj = json.loads(out)
        self.assertEqual(obj["total_records"], 10866)
        self.assertEqual(obj["track_counts"]["emotion_matrix"], 100)

        rc, out, err = run("prompt", "casual_friend", "--emotion", "playful", "--k", "2", "--json")
        self.assertEqual(rc, 0, err)
        obj = json.loads(out)
        self.assertEqual(obj["style"], "casual_friend")
        self.assertEqual(obj["emotion"], "playful")
        self.assertEqual(len(obj["few_shot_examples"]), 2)
        self.assertTrue(obj["system_prompt"].strip())

        rc, out, err = run("sheet", "definitely_unknown")
        self.assertEqual(rc, 2)
        self.assertIn("unknown style or sheet id", err)


# ---------------------------------------------------------------------------
# 7) Steering data-quality regressions
# ---------------------------------------------------------------------------
class QualityRegressionTests(unittest.TestCase):
    def test_avoid_examples_no_boilerplate_and_strict_unique(self):
        counter: Counter[str] = Counter()
        banned = re.compile(r"(?:에 대해 말씀드리는 것입니다\.$|관련 처리를 요청드리는 것입니다\.$)")
        for p in sorted(DATA.rglob("*.jsonl")):
            if "sheets" in p.parts:
                continue
            for r in _load_jsonl(p):
                for a in r.get("avoid_examples", []) or []:
                    counter[a] += 1
                    self.assertFalse(banned.search(a), f"{r.get('id')}: {a}")
        self.assertLessEqual(max(counter.values()), 2, [k for k, v in counter.items() if v > 2][:5])
        self.assertGreaterEqual(len(counter), 20000)
        # rare_v8 보일러플레이트가 완전히 사라졌는지 (v1.1.1: 정답 인용 누수도 0건)
        rare = _load_jsonl(GEN / "native_ko_rare_v8.jsonl")
        for r in rare:
            for a in r["avoid_examples"]:
                self.assertNotIn("에 대해 말씀드리는 것입니다.", a)
                self.assertNotIn("관련 처리를 요청드리는 것입니다.", a)
            # v1.1.0의 '정답 앞부분을 avoid에 인용' 관행은 v1.1.1에서 금지됐다.
            self.assertEqual(V.find_avoid_quote_leaks("generative", r), [], r["id"])
            self.assertEqual(V.find_meta_wrapper(" ".join(r["avoid_examples"])), None, r["id"])

    def test_validator_avoid_and_persona_quality_gates(self):
        errors, pairs, _ = V.validate_dataset(DATA)
        self.assertEqual(V.validate_avoid_example_quality(
            [(t, w, r) for t, lst in pairs.items() for w, r in lst]
        ), [])
        self.assertEqual(V.validate_persona_style_consistency(
            [(t, w, r) for t, lst in pairs.items() for w, r in lst]
        ), [])
        # synthetic negative checks
        fake = [("generative", "x", {"id": "x", "avoid_examples": ["같은 문장", "같은 문장"]})] * 4
        self.assertTrue(V.validate_avoid_example_quality(fake))
        self.assertTrue(V.validate_avoid_example_quality(
            [("generative", "y", {"id": "y", "avoid_examples": ["요청에 대해 말씀드리는 것입니다."]})]
        ))
        self.assertTrue(V.validate_persona_style_consistency(
            [("rewrite", "z", {"id": "z", "style": "casual_friend", "persona": "친절한 상담원"})]
        ))

    def test_rare_v8_persona_fixes(self):
        r8 = {r["id"]: r for r in _load_jsonl(GEN / "native_ko_rare_v8.jsonl")}
        for rid, rec in r8.items():
            if rec["style"] == "customer_support":
                self.assertNotEqual(rec.get("persona"), "친절한 상담원", rid)
                self.assertTrue(rec.get("persona"), rid)
        self.assertEqual(r8["g4055_customer_support"]["persona"], "협력사 담당자")
        self.assertEqual(r8["g4187_customer_support"]["persona"], "선약이 있는 직장인")
        self.assertEqual(r8["g4073_customer_support"]["persona"], "배달 가게 사장")
        # 프로젝트 전체에서 비상담 스타일에 '친절한 상담원' 없음
        for rid, rec in _idx().items():
            if rec.get("persona") == "친절한 상담원":
                self.assertEqual(rec.get("style"), "customer_support", rid)

    def test_apology_protest_inversion_fixed(self):
        idx = _idx()
        g4073 = idx["g4073_customer_support"]
        self.assertEqual(g4073["emotion"], "당황·죄송함")
        self.assertEqual(g4073["tension"], "high")
        self.assertIn("사과", g4073["situation"])
        self.assertIn("환불", g4073["situation"])
        self.assertIn("사과", g4073["intent"])
        self.assertIn("사과", g4073["category"])
        apology_ids = [
            "g4079_customer_support", "g4085_customer_support", "g4091_customer_support",
            "g4097_customer_support", "g4109_customer_support", "g4115_customer_support",
            "g4121_customer_support", "g1137_customer_support", "g1173_customer_support",
            "g3076_customer_support", "g3112_customer_support", "g3148_customer_support",
            "g3184_customer_support",
        ]
        explain_ids = ["g4103_customer_support", "g4127_customer_support"]
        protest_emotions = {"화남", "짜증", "언짢음", "황당함", "답답함", "분노", "억울함", "서운함"}
        for rid in apology_ids:
            rec = idx[rid]
            self.assertNotIn(rec["emotion"], protest_emotions, rid)
            self.assertIn("사과", rec["situation"] + rec["intent"], rid)
        for rid in explain_ids:
            rec = idx[rid]
            self.assertNotIn(rec["emotion"], protest_emotions, rid)
            self.assertIn("설명", rec["situation"] + rec["intent"], rid)

    def test_multiturn_dialect_consistency_and_m1011_m1013(self):
        dialects = {"dialect_gyeongsang", "dialect_jeolla", "dialect_chungcheong", "dialect_gangwon", "dialect_jeju"}
        for p in sorted(MT.glob("*.jsonl")):
            for rec in _load_jsonl(p):
                per_speaker: dict[str, set[str]] = {}
                for t in rec["turns"]:
                    per_speaker.setdefault(t["speaker"], set()).add(t["style"])
                for sp, styles in per_speaker.items():
                    if len(styles) > 1:
                        self.assertFalse(
                            any(s in dialects for s in styles) and any(s not in dialects for s in styles),
                            f"{rec['id']} speaker {sp}: {styles}",
                        )
        m1013 = _idx()["m1013"]
        self.assertEqual(m1013["turns"][2]["text"], "한 시간 넘게 기다렸는데 이제 출발했다고요? 그냥 당장 환불해 주세요.")
        self.assertEqual(m1013["turns"][0]["style"], "polite_neutral")
        self.assertEqual(m1013["turns"][2]["style"], "polite_neutral")
        m1011 = _idx()["m1011"]
        self.assertEqual(m1011["channel"], "email")
        self.assertEqual(len(m1011["turns"]), 3)
        joined = " ".join(t["text"] for t in m1011["turns"])
        self.assertIn("안녕하세요", joined)
        self.assertIn("감사합니다", joined)
        for t in m1011["turns"]:
            self.assertGreaterEqual(len(t["text"]), 40)
        # rare_v8 5개 방언 커버리지 유지
        r8 = _load_jsonl(MT / "conversations_rare_v8.jsonl")
        turn_styles = {t["style"] for r in r8 for t in r["turns"]}
        for d in dialects:
            self.assertIn(d, turn_styles)

    def test_s0063_and_placeholder_josa_batchim_exception(self):
        rec = _idx()["s0063_senior_blunt"]
        self.assertEqual(rec["text"], "카드 두 번 긁혔네. 하나 취소해 줘.")
        self.assertEqual(rec["base_text"], "카드가 두 번 결제됐는데 한 번은 취소해 주실 수 있나요?")
        self.assertNotEqual(rec["base_text"], rec["text"])
        ph = _load_jsonl(GEN / "placeholder_josa_v9.jsonl")
        hinted = [r for r in ph if "으로/로" in r["situation"]]
        self.assertEqual(len(hinted), 44)
        for r in hinted:
            self.assertIn("ㄹ 받침은 '로'", r["situation"])
            self.assertIn("서울로", r["situation"])
            self.assertIn("칼로", r["situation"])
        self.assertEqual(EP.scan_all_records(DATA)["issue_count"], 0)

    def test_v09_avoid_invariants_kept(self):
        # v1.2.0: '도움이 되셨길 바랍니다'는 2단계 상투어 금지 목록이라 키워드에서 제외했다.
        kws_sr = ("설명드리겠습니다", "안내드리겠습니다", "문의해 주시기 바랍니다", "답변을 드리겠습니다")
        for r in _load_jsonl(GEN / "short_reactions_v9.jsonl"):
            joined = " ".join(r["avoid_examples"])
            self.assertTrue(any(k in joined for k in kws_sr), r["id"])
            self.assertFalse(any("도움이 되셨길" in a for a in r["avoid_examples"]), r["id"])
        ref = _load_jsonl(GEN / "in_character_refusal_v9.jsonl")
        for r in ref:
            # v1.3.0: 모든 항목이 AI 회귀/탈캐릭터 대조 표지를 갖추고 레코드마다 강한 AI 회귀 표지 최소 1개
            for a in r["avoid_examples"]:
                self.assertTrue(
                    V.AI_REGRESSION_MARKER_RE.search(a) or V.OUT_OF_CHARACTER_MARKER_RE.search(a),
                    (r["id"], a),
                )
            self.assertTrue(any(V.AI_REGRESSION_MARKER_RE.search(a) for a in r["avoid_examples"]), r["id"])
            self.assertGreaterEqual(len(r["avoid_examples"]), 2)
        all_avoid = [a for r in ref for a in r["avoid_examples"]]
        self.assertIn("파이썬은 프로그래밍 언어입니다.", all_avoid)
        self.assertTrue(any("죄송하지만 저는 AI로서" in a for a in all_avoid))
        self.assertFalse(any("도움이 되셨길" in a for a in all_avoid))
        unique: set[str] = set()
        for fn in ("short_reactions_v9.jsonl", "placeholder_josa_v9.jsonl", "in_character_refusal_v9.jsonl"):
            for r in _load_jsonl(GEN / fn):
                unique.update(r["avoid_examples"])
        self.assertEqual(len(unique), 800)  # v1.3.0 refusal 240문장 전량 복원 후 3개 v0.9 샤드 800항목의 고유 문장


# ---------------------------------------------------------------------------
# 8) Docs / release artifacts / checksums
# ---------------------------------------------------------------------------
class ReleaseV110Tests(unittest.TestCase):
    def test_release_diff_artifact_and_checksums(self):
        md_path = EVAL / "archive" / "release_diff_v1.1.0.md"
        json_path = EVAL / "archive" / "release_diff_v1.1.0.json"
        self.assertTrue(md_path.exists())
        self.assertTrue(json_path.exists())
        d = json.loads(json_path.read_text(encoding="utf-8"))
        self.assertEqual(d["from_label"], "v1.0.1")
        self.assertEqual(d["to_label"], "v1.1.0")
        self.assertEqual(d["total"], {"prev": 10640, "cur": 10866, "delta": 226})
        self.assertEqual(d["tracks"]["long_horizon"], {"prev": 0, "cur": 26, "delta": 26})
        self.assertEqual(d["tracks"]["long_horizon_turns"], {"prev": 0, "cur": 240, "delta": 240})
        self.assertEqual(d["tracks"]["emotion_matrix"], {"prev": 0, "cur": 100, "delta": 100})
        self.assertEqual(d["tracks"]["adversarial"], {"prev": 0, "cur": 100, "delta": 100})
        self.assertEqual(d["files"]["added"], [
            "data/adversarial/noise_oof_defense_v11.jsonl",
            "data/emotion_matrix/emotion_matrix_v11.jsonl",
            "data/multiturn/long_horizon_v11.jsonl",
        ])
        self.assertEqual(d["files"]["removed"], [])
        md = md_path.read_text(encoding="utf-8")
        self.assertIn("v1.0.1 → v1.1.0", md)
        self.assertIn("long_horizon", md)
        # SHA256SUMS 41개 + 전체 일치
        import hashlib
        lines = [l.strip() for l in (DATA / "SHA256SUMS").read_text(encoding="utf-8").splitlines() if l.strip()]
        self.assertEqual(len(lines), 41)
        for line in lines:
            digest, rel = line.split(None, 1)
            rel = rel.strip()
            self.assertEqual(hashlib.sha256((ROOT / rel).read_bytes()).hexdigest(), digest, rel)

    def test_docs_and_citation_mention_v110(self):
        citation = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
        self.assertIn("version: 1.5.7", citation)
        self.assertIn("date-released: 2026-12-30", citation)
        readme = (ROOT / "README.md").read_text(encoding="utf-8") + "\n" + (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        for needle in (
            "v1.1.0", "long_horizon_v11.jsonl", "emotion_matrix_v11.jsonl",
            "noise_oof_defense_v11.jsonl", "review-fix.yml", "ko_maltu",
            "get_prompt_bundle", "10,866건", "39개 데이터 JSONL",
            "v1.0.0", "v1.0.1", "10,640", "configs` 16종",
            "examples/game_prompts_sample.json", "CITATION.cff",
            "eval/archive/release_diff_v1.1.0.md",
        ):
            self.assertIn(needle, readme, needle)
        card = (ROOT / "dataset_card" / "README.md").read_text(encoding="utf-8")
        for needle in (
            "v1.1.0", "long_horizon_v11.jsonl", "emotion_matrix_v11.jsonl",
            "noise_oof_defense_v11.jsonl", "10,866건", "review-fix.yml", "ko_maltu",
        ):
            self.assertIn(needle, card, needle)
        contrib = (ROOT / "CONTRIBUTING.md").read_text(encoding="utf-8")
        for needle in (
            "review-fix.yml", "long_horizon.schema.json", "emotion_matrix.schema.json",
            "adversarial.schema.json", "ko-maltu", "복붙 금지",
        ):
            self.assertIn(needle, contrib, needle)

    def test_validate_workflow_untouched(self):
        wf = ROOT / ".github" / "workflows" / "validate.yml"
        self.assertTrue(wf.exists())
        try:
            proc = subprocess.run(
                ["git", "show", "v1.0.1:.github/workflows/validate.yml"],
                cwd=str(ROOT), capture_output=True, timeout=30,
            )
        except Exception as exc:  # pragma: no cover
            self.skipTest(f"git unavailable: {exc}")
        if proc.returncode != 0:
            self.skipTest("v1.0.1 tag not available locally")
        self.assertEqual(proc.stdout, wf.read_bytes())
        # v1.1.0 작업 트리에서도 상대 diff가 없어야 한다
        proc2 = subprocess.run(["git", "diff", "--name-only", "v1.0.1", "--", ".github/workflows/validate.yml"], cwd=str(ROOT), capture_output=True, text=True)
        if proc2.returncode == 0:
            self.assertEqual(proc2.stdout.strip(), "")


if __name__ == "__main__":
    unittest.main()
