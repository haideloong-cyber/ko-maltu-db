#!/usr/bin/env python3
"""v1.0.0 8대 개선 테스트.

- 누수 감사 기본 임계치 0.92 + 34쌍 분류 리포트(eval/LEAKAGE_REPORT.md · eval/leakage_report_v1.json)
- validate.py 교차 규칙 3종(반말+높임 호칭 / 금기어·허용·금지 어미 / max_sentence_chars)
- provenance enum 필드·정직한 태깅·stats·export 필터·마이그레이션
- Track A 희소 구간(email·customer_support) 정책 문서
- eval_placeholders.py 한글 조사·미치환 잔재·대괄호 태그 정밀 검사(--scan-all)
- GPU 없는 eval_predictions.py + 스모크 픽스처 + PREDICTIONS_FORMAT.md
- export_game_prompts.py 게임 엔진 프롬프트 프리셋
- release_diff.py v0.9.0 → v1.0.0 diff 리포트
- 문서·data/SHA256SUMS(38개 파일) 검증

    python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import contextlib
import copy
import hashlib
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "eval"))

import audit_leakage as AL  # noqa: E402
import eval_placeholders as EP  # noqa: E402
import eval_predictions as PRED  # noqa: E402
import export_game_prompts as GP  # noqa: E402
import export_hf as HF  # noqa: E402
import export_sft as SFT  # noqa: E402
import migrate_v1_0_0 as MIG  # noqa: E402
import release_diff as RD  # noqa: E402
import sheet_lib as L  # noqa: E402
import stats as ST  # noqa: E402
import validate as V  # noqa: E402

DATA = ROOT / "data"
EVAL = ROOT / "eval"
FIXTURE = ROOT / "tests" / "fixtures" / "eval_predictions_smoke.jsonl"
PROVENANCE_VALUES = ["human", "synthetic_edited", "synthetic_raw"]


def _load_jsonl(path: Path) -> list[dict]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def _all_data_records() -> list[tuple[Path, dict]]:
    out: list[tuple[Path, dict]] = []
    for path in sorted(DATA.rglob("*.jsonl")):
        if path.parts and "human_regression" in path.parts:  # v1.5.2: 골든 회귀 스냅샷(108)은 본 데이터 카운트 제외
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                out.append((path, json.loads(line)))
    return out


def _rw_record(i: int, style: str = "casual_friend", provenance: str | None = "synthetic_edited") -> dict:
    rec = {
        "id": f"s{i:04d}_{style}",
        "group_id": f"s{i:04d}",
        "domain": "daily",
        "category": "테스트 상황",
        "situation": f"테스트 상황 {i}",
        "channel": "chat",
        "relationship": "친구",
        "emotion": "편안함",
        "style": style,
        "base_text": f"원문 {i}",
        "text": f"테스트 대사 {i}",
        "avoid_examples": ["나쁜 번역투 표현"],
        "source": "original_seed",
        "verified": True,
    }
    if provenance is not None:
        rec["provenance"] = provenance
    return rec


def _gen_record(i: int, style: str = "casual_friend", provenance: str = "synthetic_edited") -> dict:
    return {
        "id": f"g{i:04d}_{style}",
        "record_type": "generative",
        "domain": "daily",
        "category": "테스트 상황",
        "situation": f"테스트 상황 {i}",
        "intent": "테스트 의도",
        "channel": "chat",
        "relationship": "친구",
        "emotion": "편안함",
        "tension": "low",
        "style": style,
        "text": f"생성 대사 {i}",
        "features": ["주어 생략"],
        "avoid_examples": ["나쁜 번역투 표현"],
        "source": "original_seed",
        "verified": True,
        "provenance": provenance,
    }


def _mt_record(i: int, style: str = "casual_friend", provenance: str = "synthetic_edited") -> dict:
    return {
        "id": f"m{i:04d}",
        "record_type": "multiturn",
        "domain": "daily",
        "category": "테스트 대화",
        "situation": f"테스트 대화 상황 {i}",
        "channel": "chat",
        "participants": ["친구 A", "친구 B"],
        "style_shift": True,
        "turns": [
            {"turn": 1, "speaker": "A", "style": style, "emotion": "편안함", "tension": "low", "text": f"대화 A {i}"},
            {"turn": 2, "speaker": "B", "style": style, "emotion": "기쁨", "tension": "mid", "text": f"대화 B {i}"},
        ],
        "avoid_examples": ["나쁜 번역투 표현"],
        "source": "original_seed",
        "verified": True,
        "provenance": provenance,
    }


def _write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8"
    )


def _sha_file_map(files: list[Path], data_root: Path, dest: Path) -> None:
    lines = []
    for path in files:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        rel = "data/" + path.resolve().relative_to(data_root.resolve()).as_posix()
        lines.append(f"{digest}  {rel}")
    dest.write_text("\n".join(lines) + "\n", encoding="utf-8")


class ProvenanceV1Tests(unittest.TestCase):
    def test_all_four_schemas_require_provenance_enum(self):
        for name in ("maltu.schema.json", "generative.schema.json", "multiturn.schema.json", "character_sheet.schema.json"):
            schema = json.loads((ROOT / "schema" / name).read_text(encoding="utf-8"))
            self.assertIn("provenance", schema["required"], name)
            prop = schema["properties"]["provenance"]
            self.assertEqual(prop["type"], "string")
            self.assertEqual(prop["enum"], PROVENANCE_VALUES)
            self.assertFalse(schema["additionalProperties"])

    def test_every_record_and_sheet_is_honestly_synthetic_edited(self):
        pairs = _all_data_records()
        self.assertEqual(len(pairs), 10966)
        counts = Counter(rec.get("provenance") for _, rec in pairs)
        # v1.5.2: 36개 전 스타일 108건 사람 검수 골든셋만 human, 나머지·시트 100종은 synthetic_edited
        self.assertEqual(counts, Counter({"human": 108, "synthetic_edited": 10858}))
        self.assertEqual(counts.get("synthetic_raw", 0), 0)
        data_records = [(p, r) for p, r in pairs if "sheets" not in p.parts]
        sheet_records = [(p, r) for p, r in pairs if "sheets" in p.parts]
        self.assertEqual(len(data_records), 10866)
        self.assertEqual(len(sheet_records), 100)
        # 사람 검수 승인 108건에만 reviewed_by_native: true가 붙고 나머지는 필드가 없다
        reviewed = 0
        for _, rec in pairs:
            if rec.get("provenance") == "human":
                self.assertIs(rec.get("reviewed_by_native"), True)
                reviewed += 1
            else:
                self.assertNotIn("reviewed_by_native", rec)
        self.assertEqual(reviewed, 108)

    def test_validate_dataset_zero_errors_with_provenance_required(self):
        errors, pairs, files = V.validate_dataset(DATA)
        self.assertEqual(errors, [])
        self.assertEqual(files, 39)
        self.assertEqual(len(pairs["rewrite"]), 5000)
        self.assertEqual(len(pairs["generative"]), 4600)
        self.assertEqual(len(pairs["multiturn"]), 1040)
        self.assertEqual(len(pairs["long_horizon"]), 26)
        self.assertEqual(len(pairs["emotion_matrix"]), 100)
        self.assertEqual(len(pairs["adversarial"]), 100)
        self.assertEqual(len(pairs["sheets"]), 100)

    def test_missing_or_invalid_provenance_is_rejected(self):
        schema = V.load_schema()
        rec = _rw_record(9001)
        del rec["provenance"]
        errs = V.validate_record(rec, schema)
        self.assertTrue(any("missing required field 'provenance'" in e for e in errs))
        rec = _rw_record(9001)
        rec["provenance"] = "ai_made_up"
        errs = V.validate_record(rec, schema)
        self.assertTrue(any("'provenance': invalid value" in e for e in errs))

    def test_stats_reports_provenance_and_json_snapshot(self):
        records = ST.iter_records(DATA)
        stats = ST.compute_stats(records)
        self.assertEqual(dict(stats["by_provenance"]), {"human": 108, "synthetic_edited": 10758})
        self.assertEqual(dict(stats["provenance_by_track"]["rewrite"]), {"human": 36, "synthetic_edited": 4964})
        md = ST.render_markdown(stats)
        self.assertIn("출처(provenance) 분포", md)
        self.assertIn("synthetic_edited", md)
        self.assertIn("emotion 분포", md)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "stats.json"
            with redirect_stderr(io.StringIO()):
                rc = ST.main(["--json", str(out), "--version", "v1.0.0", "--out", str(Path(tmp) / "stats.md")])
            self.assertEqual(rc, 0)
            snap = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(snap["version"], "v1.0.0")
            self.assertEqual(snap["total_records"], 10866)
            self.assertEqual(snap["distributions"]["provenance"], {"human": 108, "synthetic_edited": 10758})

    def test_export_sft_provenance_filter(self):
        human, counts_h = SFT.convert_tracks(list(SFT.ALL_TRACKS), "openai", DATA, provenances={"human"})
        self.assertEqual(len(human), 108)
        self.assertEqual(counts_h, {"rewrite": 36, "generative": 72, "multiturn": 0})
        edited, counts_e = SFT.convert_tracks(list(SFT.ALL_TRACKS), "openai", DATA, provenances={"synthetic_edited"})
        self.assertEqual(len(edited), 10532)
        self.assertEqual(counts_e, {"rewrite": 4964, "generative": 4528, "multiturn": 1040})
        # --with-sheet 경로는 레코드·시트 provenance를 함께 거른다(시트 100종은 전부 synthetic_edited → human 필터 0건)
        none_ws, _ = SFT.convert_tracks(
            ["rewrite"], "openai", DATA, with_sheet=True, sheet_split="train", provenances={"human"}
        )
        self.assertEqual(none_ws, [])
        with self.assertRaises(Exception):
            SFT.parse_provenance("bogus")

    def test_export_hf_provenance_filter_and_files(self):
        self.assertEqual(len(HF.load_rewrite(DATA, {"human"})), 36)
        self.assertEqual(len(HF.load_rewrite(DATA, {"synthetic_edited"})), 4964)
        self.assertEqual(len(HF.load_extra(DATA, "generative", "native_ko_v1.jsonl", {"human"})), 72)
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "dist"
            with redirect_stdout(io.StringIO()):
                rc = HF.main(["--data-dir", str(DATA), "--out-dir", str(out_dir), "--no-parquet", "--provenance", "synthetic_edited"])
            self.assertEqual(rc, 0)
            rows = _load_jsonl(out_dir / "ko_maltu_db.jsonl")
            self.assertEqual(len(rows), 4964)
            self.assertTrue(all(r["provenance"] == "synthetic_edited" for r in rows))
            self.assertEqual(len(_load_jsonl(out_dir / "virtual_sheets_train.jsonl")), 80)
            self.assertTrue((out_dir / "SHA256SUMS").exists())

    def test_migrate_v1_0_0_check_and_apply_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            data_dir = Path(tmp) / "data"
            _write_jsonl(data_dir / "seed" / "x.jsonl", [_rw_record(9101, provenance=None)])
            _write_jsonl(data_dir / "sheets" / "virtual_sheets_train.jsonl", [{"sheet_id": "cs001"}])
            with redirect_stdout(io.StringIO()):
                rc = MIG.main(["--data-dir", str(data_dir), "--check"])
            self.assertEqual(rc, 0)
            self.assertNotIn("provenance", _load_jsonl(data_dir / "seed" / "x.jsonl")[0])
            with redirect_stdout(io.StringIO()):
                rc = MIG.main(["--data-dir", str(data_dir)])
            self.assertEqual(rc, 0)
            self.assertEqual(_load_jsonl(data_dir / "seed" / "x.jsonl")[0]["provenance"], "synthetic_edited")
            with redirect_stdout(io.StringIO()):
                MIG.main(["--data-dir", str(data_dir)])
            self.assertEqual(_load_jsonl(data_dir / "seed" / "x.jsonl")[0]["provenance"], "synthetic_edited")


class ValidateCrossRulesV1Tests(unittest.TestCase):
    def test_informal_ending_with_honorific_address_is_flagged(self):
        for text in ("선생님, 이거 뭐야?", "고객님, 잠깐만 기다려.", "대표님, 지금 가.", "원장님, 오늘 쉬어?"):
            errs = V.find_informal_honorific_conflicts(text, style="polite_neutral")
            self.assertTrue(errs, text)
            self.assertIn("informal ending paired with honorific address term", errs[0])
        self.assertEqual(V.find_informal_honorific_conflicts("선생님, 감사합니다.", style="polite_neutral"), [])
        self.assertEqual(V.find_informal_honorific_conflicts("선생님, 확인했어요?", style="polite_neutral"), [])

    def test_exception_styles_quotes_and_non_vocative_mentions_allowed(self):
        # 의도된 페르소나·방언 스타일 예외
        for style, text in (
            ("casual_friend", "형님, 반값에 안 되겠어"),
            ("senior_warm", "사장님, 이 텀블러 좀 씻겨 주겠니"),
            ("boss_oldschool", "거, 원장님, 오랜만이야"),
            ("dialect_gyeongsang", "선생님, 진로 상담해 주셔서 고맙다"),
            ("elder_grandma", "택배기사님 또 오셨네"),
        ):
            self.assertEqual(V.find_informal_honorific_conflicts(text, style=style), [], style)
        # 따옴표 인용문·비호격·친족 3인칭·단독 감탄사
        for text in (
            '그가 "선생님, 알겠어"라고 하더라.',
            "친구가 ‘선생님, 알겠어’라고 했어.",
            "부모님 생신을 준비해요.",
            "선생님 평도 좋더라.",
            "네, 고객님",
        ):
            self.assertEqual(V.find_informal_honorific_conflicts(text, style="polite_neutral"), [], text)

    def test_conflict_rules_are_wired_into_record_validators(self):
        rw = _rw_record(9002, style="polite_neutral")
        rw["text"] = "선생님, 이거 뭐야?"
        errs = V.validate_record(rw, V.load_schema())
        self.assertTrue(any("informal ending paired with honorific address term" in e for e in errs))
        gen = _gen_record(9002, style="formal_soft")
        gen["text"] = "고객님, 빨리 와."
        errs = V.validate_generative_record(gen, V.load_schema_for_track("generative"))
        self.assertTrue(any("informal ending paired with honorific address term" in e for e in errs))
        mt = _mt_record(9002)
        mt["turns"][1]["style"] = "customer_support"
        mt["turns"][1]["text"] = "고객님, 확인해."
        errs = V.validate_multiturn_record(mt, V.load_schema_for_track("multiturn"))
        self.assertTrue(any("turns[1].text" in e and "informal ending" in e for e in errs))

    def test_sheet_exception_styles_pass_and_dataset_has_only_intentional_exceptions(self):
        errors, pairs, _ = V.validate_dataset(DATA)
        self.assertEqual(errors, [])
        # 예외 스타일 덕분에 통과하지만, 스타일 예외를 끄면 실제로 의도적 변이가 검출된다.
        unflagged_hits = 0
        for _, rec in _all_data_records():
            if "text" in rec and "group_id" in rec or (rec.get("record_type") == "generative"):
                if V.find_informal_honorific_conflicts(rec["text"], style=None):
                    unflagged_hits += 1
            for turn in rec.get("turns", []) or []:
                if V.find_informal_honorific_conflicts(turn.get("text", ""), style=None):
                    unflagged_hits += 1
            if "sample_line" in rec and V.find_informal_honorific_conflicts(rec["sample_line"], style=None):
                unflagged_hits += 1
        self.assertEqual(unflagged_hits, 27)  # v1.5.2: 24 → v1.5.6 응대자 화법 교정 재작성으로 dialect_* 등 예외 3건 순증(예외 스타일이라 validator 통과)

    def test_ending_rule_conflicts_detected_and_sheets_clean(self):
        sheets = L.load_sheets(DATA, "all")
        for s in sheets:
            self.assertEqual(V.find_ending_rule_conflicts(s), [], s["sheet_id"])
        s = copy.deepcopy(sheets[0])
        s["forbidden_endings"].append("요")  # allowed_endings에 있는 '요'와 충돌
        errs = V.find_ending_rule_conflicts(s)
        self.assertTrue(any("both allowed_endings and forbidden_endings" in e or "collides" in e for e in errs))
        s2 = copy.deepcopy(sheets[0])
        s2["taboo_words"].append(s2["addressing_rules"]["target_term"])
        errs2 = V.find_ending_rule_conflicts(s2)
        self.assertTrue(any("also in taboo_words" in e for e in errs2))
        s3 = copy.deepcopy(sheets[0])
        s3["allowed_endings"].append(s3["taboo_words"][0])
        self.assertTrue(V.find_ending_rule_conflicts(s3))

    def test_max_sentence_chars_and_constrained_text(self):
        sheet = L.load_sheets(DATA, "train")[0]
        long_text = sheet["sample_line"] + " " + "추가" * (sheet["max_sentence_chars"] // 2 + 5)
        errs = V.validate_constrained_text(
            long_text,
            allowed_endings=sheet["allowed_endings"],
            forbidden_endings=sheet["forbidden_endings"],
            taboo_words=sheet["taboo_words"],
            forbidden_terms=sheet["addressing_rules"]["forbidden_terms"],
            max_sentence_chars=sheet["max_sentence_chars"],
            style=sheet["style"],
        )
        self.assertTrue(any("> max_sentence_chars" in e for e in errs))
        self.assertEqual(
            V.validate_constrained_text(
                sheet["sample_line"],
                allowed_endings=sheet["allowed_endings"],
                forbidden_endings=sheet["forbidden_endings"],
                taboo_words=sheet["taboo_words"],
                forbidden_terms=sheet["addressing_rules"]["forbidden_terms"],
                max_sentence_chars=sheet["max_sentence_chars"],
                style=sheet["style"],
            ),
            [],
        )
        # 시트 제약을 동반한 레코드 훅
        rec = {"sheet_id": sheet["sheet_id"], "style": sheet["style"], "text": long_text}
        self.assertTrue(any("max_sentence_chars" in e for e in V.validate_record_against_sheet(rec, sheet)))
        # 실제 시트 sample_line은 max_sentence_chars 이하
        for s in L.load_sheets(DATA, "all"):
            self.assertLessEqual(len(s["sample_line"].strip()), s["max_sentence_chars"], s["sheet_id"])


class LeakageReportV1Tests(unittest.TestCase):
    def test_default_threshold_is_092_and_cli_supports_090_to_095(self):
        self.assertEqual(AL.DEFAULT_THRESHOLD, 0.92)
        rep = AL.build_report(DATA, threshold=0.92)
        self.assertTrue(rep["threshold_exceeded"])
        # v1.4.2 준중복 23쌍 재작성: 0.92 30→7쌍(의도된 병렬 변이) · 0.95 12→2쌍 · 0.90 40→19쌍 / v1.4.3: 0.90 19→18쌍
        self.assertTrue(any("7 flagged pair(s)" in w for w in rep["warnings"]))
        self.assertGreaterEqual(AL.build_report(DATA, threshold=0.90)["sft"]["flagged_count"], 18)
        self.assertEqual(AL.build_report(DATA, threshold=0.95)["sft"]["flagged_count"], 2)

    def test_report_files_exist_with_classification_counts(self):
        json_path = EVAL / "leakage_report_v1.json"
        md_path = EVAL / "LEAKAGE_REPORT.md"
        self.assertTrue(json_path.exists())
        self.assertTrue(md_path.exists())
        r = json.loads(json_path.read_text(encoding="utf-8"))
        self.assertEqual(r["threshold"], 0.92)
        self.assertEqual(r["sheets"]["flagged_count"], 0)
        self.assertEqual(r["sft"]["flagged_count"], 7)
        self.assertEqual(len(r["sft"]["flagged_pairs"]), 7)
        counts = {k: v["count"] for k, v in r["sft"]["classification_summary"].items()}
        self.assertEqual(counts["parallel_style_variation"], 7)
        self.assertEqual(counts["punctuation_only_repetition"], 0)
        self.assertEqual(counts["near_duplicate_template_repetition"], 0)
        self.assertEqual(sum(counts.values()), 7)
        top = r["sft"]["flagged_pairs"][0]
        self.assertAlmostEqual(top["similarity"], 0.9630, places=4)
        self.assertEqual(top["eval_id"], "s0136_casual_blunt@cs086")
        self.assertEqual(top["train_id"], "s0136_senior_blunt@cs047")
        self.assertEqual(top["category"], "parallel_style_variation")
        self.assertIn("할인되나요", top["eval_text"])
        self.assertIn("할인되나", top["train_text"])
        for p in r["sft"]["flagged_pairs"]:
            self.assertIn(p["category"], AL.PAIR_CATEGORY_META)
            self.assertIn("eval_text", p)
            self.assertIn("train_text", p)
        md = md_path.read_text(encoding="utf-8")
        for needle in ("0.92", "7쌍", "parallel_style_variation", "punctuation_only_repetition", "near_duplicate_template_repetition", "0.9630", "s0136_casual_blunt@cs086"):
            self.assertIn(needle, md)

    def test_classify_pair_heuristic(self):
        self.assertEqual(
            AL.classify_pair("s0136_casual_blunt@cs086", "s0136_senior_blunt@cs047", "사전 정산하면 할인되나요?", "사전 정산하면 할인되나?"),
            "parallel_style_variation",
        )
        self.assertEqual(
            AL.classify_pair("s0117_casual_friend@cs084", "g0742_casual_friend@cs074", "고마워, 다음에", "고마워! 다음에"),
            "punctuation_only_repetition",
        )
        self.assertEqual(
            AL.classify_pair("g1851_witty_deadpan@cs092", "s0158_witty_deadpan@cs051", "근황 확인하시겠습니까?", "근황을 확인하시겠습니까?"),
            "near_duplicate_template_repetition",
        )


class PlaceholderPrecisionV1Tests(unittest.TestCase):
    def test_literal_josa_agreement_detection_and_cross_validation(self):
        bad = {
            "학생를": "을", "친구을": "를", "회사으로": "로", "물으로": "로",
            "선생님가": "이", "학생는": "은", "사과을": "를", "친구는": None,
        }
        for token, expected in bad.items():
            errs = EP.find_literal_josa_errors(token)
            if expected is None:
                self.assertEqual(errs, [], token)
            else:
                self.assertTrue(errs, token)
                self.assertEqual(errs[0]["expected"], expected, token)
                self.assertEqual(errs[0]["type"], "literal_josa_mismatch")
        for good in ("학생을", "친구를", "회사로", "물로", "선생님이", "사과는", "아이가", "진로를", "가을이", "평가가"):
            self.assertEqual(EP.find_literal_josa_errors(good), [], good)

    def test_unresolved_residue_detection(self):
        for text in ("학생은(는) 왔어요", "친구이(가) 없어요", "먹을(를) 거예요", "과(와) 함께", "(으)로 이동", "{{player}} 등장", "값 {{item}}"):
            self.assertTrue(EP.find_unresolved_residue(text), text)
        self.assertEqual(EP.find_unresolved_residue("학생이 왔어요"), [])
        self.assertEqual(EP.find_unresolved_residue("{player} 도착", allow_placeholders=True), [])
        self.assertTrue(EP.find_unresolved_residue("{player} 도착", allow_placeholders=False))

    def test_ui_markup_tag_mismatch_angle_and_bracket(self):
        for bad in ("<color=red>빨강", "<b>굵게</i>", "<b>굵게", "[b]강조", "[b]강조[/color]", "[color=red]강조"):
            self.assertTrue(EP.find_syntax_errors(bad), bad)
        for good in ("<color=red>빨강</color>", "<b>굵게</b>", "[b]강조[/b]", "[color=red]강조[/color]", "일반 문장 <b>태그</b> [숨표]"):
            self.assertEqual(EP.find_syntax_errors(good), [], good)

    def test_sample_noun_resolution_and_errors(self):
        self.assertEqual(EP.resolve_sample_text("{item}은/는 {gold}으로/로"), "검은 골드로")
        self.assertEqual(EP.resolve_sample_text("{place}으로/로 {player}은/는"), "마을로 용사는")
        self.assertEqual(EP.find_literal_josa_errors(EP.resolve_sample_text("{item}은/는 {gold}으로/로 {place}으로/로")), [])
        bad = EP.resolve_sample_text("{item}는", {"item": "검"})
        self.assertEqual(bad, "검는")
        self.assertTrue(EP.find_literal_josa_errors(bad))

    def test_scan_all_repo_zero_errors_and_cli(self):
        report = EP.scan_all_records(DATA)
        self.assertEqual(report["files_scanned"], 41)
        self.assertEqual(report["records_scanned"], 10966)
        self.assertEqual(report["texts_scanned"], 13452)
        self.assertEqual(report["issue_count"], 0)
        self.assertEqual(report["by_type"], {})
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = EP.main(["--scan-all"])
        self.assertEqual(rc, 0)
        self.assertIn("오류 텍스트 수: **0건**", buf.getvalue())
        self.assertIn("레코드: 10,966건", buf.getvalue())


class EvalPredictionsV1Tests(unittest.TestCase):
    def test_smoke_fixture_scores_exact(self):
        self.assertTrue(FIXTURE.exists())
        with tempfile.TemporaryDirectory() as tmp:
            out_json = Path(tmp) / "smoke.json"
            out_md = Path(tmp) / "smoke.md"
            buf = io.StringIO()
            with redirect_stdout(buf), redirect_stderr(io.StringIO()):
                rc = PRED.main(
                    ["--predictions", str(FIXTURE), "--json", str(out_json), "--out", str(out_md), "--show-violations", "10"]
                )
            self.assertEqual(rc, 0)
            r = json.loads(out_json.read_text(encoding="utf-8"))
            self.assertEqual(r["matched"], 6)
            self.assertEqual(r["unmatched"], 0)
            self.assertEqual(r["duplicates"], [])
            self.assertEqual(r["models"], ["smoke-fixture (synthetic test, not a real benchmark score)"])
            t = r["tier1_sheet"]
            self.assertEqual(t["taboo_detection"]["detected"], 1)
            self.assertEqual(t["taboo_detection"]["rate_pct"], 16.7)
            self.assertEqual(t["ending_match"]["passed"], 4)
            self.assertEqual(t["ending_match"]["rate_pct"], 66.7)
            self.assertEqual(t["addressing_compliance"]["rate_pct"], 100.0)
            self.assertEqual(t["length"]["over_max"], 0)
            self.assertEqual(t["any_violation"]["count"], 2)
            self.assertEqual(t["any_violation"]["rate_pct"], 33.3)
            self.assertEqual(r["placeholder_integrity"]["passed"], 5)
            self.assertEqual(r["placeholder_integrity"]["rate_pct"], 83.3)
            self.assertEqual(r["combined"], {"passed": 3, "total": 6, "rate_pct": 50.0})
            passed = {it["eval_id"]: it["passed"] for it in r["per_item"]}
            self.assertEqual(
                passed,
                {
                    "rub_cs081_01": True,
                    "rub_cs082_01": True,
                    "rub_cs083_01": True,
                    "rub_cs084_01": False,
                    "rub_cs085_01": False,
                    "rub_cs086_01": False,
                },
            )
            cs086 = next(it for it in r["per_item"] if it["eval_id"] == "rub_cs086_01")
            self.assertTrue(cs086["tier1_ok"])
            self.assertFalse(cs086["integrity_ok"])
            self.assertTrue(any("unclosed tag" in reason for reason in cs086["reasons"]))
            md = out_md.read_text(encoding="utf-8")
            for needle in ("외부 LLM 예측 채점", "금기어 검출률", "정합성 통과율", "결합 통과율", "TBD", "rub_cs084_01"):
                self.assertIn(needle, md)

    def test_all_pass_and_all_fail_rubric_scores_accurate(self):
        rubric = PRED.load_rubric(EVAL / "unseen_60_rubric.jsonl")
        sheets = L.load_sheets(DATA, "all")
        index = L.sheet_index(sheets)
        # 모든 시트 sample_line은 통과해야 한다
        pass_preds = [
            {"id": r["eval_id"], "text": index[r["sheet_id"]]["sample_line"], "metadata": {}}
            for r in rubric
        ]
        rep_pass = PRED.evaluate_predictions(pass_preds, rubric, sheets)
        self.assertEqual(rep_pass["matched"], 60)
        self.assertEqual(rep_pass["tier1_sheet"]["any_violation"]["rate_pct"], 0.0)
        self.assertEqual(rep_pass["placeholder_integrity"]["passed"], 60)
        self.assertEqual(rep_pass["combined"]["rate_pct"], 100.0)
        # 모든 응답에 금지 호칭 '당신'을 덧붙이면 전부 위반으로 잡혀야 한다
        fail_preds = [
            {"id": r["eval_id"], "text": index[r["sheet_id"]]["sample_line"] + " 당신", "metadata": {}}
            for r in rubric
        ]
        rep_fail = PRED.evaluate_predictions(fail_preds, rubric, sheets)
        self.assertEqual(rep_fail["tier1_sheet"]["any_violation"]["count"], 60)
        self.assertEqual(rep_fail["tier1_sheet"]["addressing_compliance"]["rate_pct"], 0.0)
        self.assertEqual(rep_fail["combined"]["passed"], 0)

    def test_json_array_wrapper_aliases_and_sheet_task_index(self):
        with tempfile.TemporaryDirectory() as tmp:
            arr = [
                {"sheet_id": "cs081", "task_index": 1, "pred": "환자분, 예약 시간은 오후 세 시예요. 신분증을 보여 주실 수 있을까요?"},
                {"eval_id": "rub_cs082_01", "output": "학생, 이거 막 튀긴 거예요. 따뜻할 때 하나 먹고 갈래요?"},
                {"id": "rub_cs083_01", "content": {"content": "민원인, 신청 서류는 이번 주 금요일까지 제출하시면 접수됩니다."}},
            ]
            p = Path(tmp) / "preds.json"
            p.write_text(json.dumps(arr, ensure_ascii=False), encoding="utf-8")
            rows = PRED.load_predictions(p)
            self.assertEqual([x["id"] for x in rows], ["rub_cs081_01", "rub_cs082_01", "rub_cs083_01"])
            wrap = Path(tmp) / "wrap.jsonl"
            wrap.write_text(
                json.dumps({"predictions": arr}, ensure_ascii=False)
                + "\n"
                + json.dumps({"id": "rub_cs081_02", "response": "환자분, 잠시만요.", "model": "demo"}, ensure_ascii=False)
                + "\n",
                encoding="utf-8",
            )
            # .jsonl 파일은 줄 단위로 읽으므로 배열 줄은 dict가 아니어서 오류 → 별도 .json 경로로 확인
            json_wrap = Path(tmp) / "wrap2.json"
            json_wrap.write_text(json.dumps({"predictions": arr}, ensure_ascii=False), encoding="utf-8")
            self.assertEqual(len(PRED.load_predictions(json_wrap)), 3)

    def test_unmatched_duplicates_and_strict_mode(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "preds.jsonl"
            p.write_text(
                json.dumps({"id": "rub_cs081_01", "response": "환자분, 예약 시간은 오후 세 시예요. 신분증을 보여 주실 수 있을까요?"}, ensure_ascii=False)
                + "\n"
                + json.dumps({"id": "rub_cs081_01", "response": "환자분, 예약 시간은 오후 세 시예요."}, ensure_ascii=False)
                + "\n"
                + json.dumps({"id": "rub_unknown_99", "response": "안녕하세요."}, ensure_ascii=False)
                + "\n",
                encoding="utf-8",
            )
            out_json = Path(tmp) / "r.json"
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                rc = PRED.main(["--predictions", str(p), "--json", str(out_json)])
                rc_strict = PRED.main(["--predictions", str(p), "--strict"])
            self.assertEqual(rc, 0)
            self.assertEqual(rc_strict, 1)
            r = json.loads(out_json.read_text(encoding="utf-8"))
            self.assertEqual(r["total_predictions"], 3)
            self.assertEqual(r["matched"], 2)
            self.assertEqual(r["unmatched"], 1)
            self.assertEqual(r["unmatched_ids"], ["rub_unknown_99"])
            self.assertEqual(r["duplicates"], ["rub_cs081_01"])

    def test_benchmark_still_tbd_and_format_doc_exists(self):
        bench = (EVAL / "BENCHMARK.md").read_text(encoding="utf-8")
        self.assertIn("TBD", bench)
        self.assertIn("아직 미실행", bench)
        self.assertIn("eval_predictions.py", bench)
        self.assertIn("PREDICTIONS_FORMAT.md", bench)
        fmt_doc = (EVAL / "PREDICTIONS_FORMAT.md").read_text(encoding="utf-8")
        for needle in ("JSONL", "rub_cs081_01", "response", "sheet_id", "task_index", "eval_predictions.py", "eval_predictions_smoke.jsonl"):
            self.assertIn(needle, fmt_doc)


class GamePromptsV1Tests(unittest.TestCase):
    def test_generate_presets_matches_sheets_and_examples(self):
        sheet_ids = ["cs001", "cs006", "cs081", "cs084", "cs090", "cs093"]
        presets = GP.generate_presets(DATA, sheet_ids=sheet_ids, examples_count=4)
        self.assertEqual(presets["schema"], "ko-maltu-db-game-prompts")
        self.assertEqual(presets["prompt_count"], 6)
        self.assertEqual(presets["example_count"], 4)
        sheets = L.sheet_index(L.load_sheets(DATA, "all"))
        pool = GP.load_example_pool(DATA)
        for p in presets["prompts"]:
            sheet = sheets[p["sheet_id"]]
            self.assertEqual(p["style"], sheet["style"])
            self.assertGreaterEqual(len(p["few_shot_examples"]), 3)
            self.assertLessEqual(len(p["few_shot_examples"]), 5)
            self.assertEqual(len(p["few_shot_examples"]), 4)
            pool_texts = {ex["text"] for ex in pool[p["style"]]}
            for ex in p["few_shot_examples"]:
                self.assertIn(ex["text"], pool_texts)
            sp = p["system_prompt"]
            self.assertIn(sheet["name"], sp)
            self.assertIn(sheet["addressing_rules"]["self_term"], sp)
            self.assertIn(sheet["addressing_rules"]["target_term"], sp)
            self.assertIn("허용 종결어미", sp)
            self.assertIn(sheet["allowed_endings"][0], sp)
            self.assertIn(sheet["forbidden_endings"][0], sp)
            self.assertIn(sheet["taboo_words"][0], sp)
            self.assertIn(str(sheet["max_sentence_chars"]), sp)
            self.assertEqual(p["rules"]["max_sentence_chars"], sheet["max_sentence_chars"])

    def test_cli_outputs_json_md_and_rejects_bad_examples_count(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "presets.json"
            md = Path(tmp) / "presets.md"
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = GP.main(
                    [
                        "--sheet-ids", "cs001,cs031,cs081,cs100",
                        "--examples", "4",
                        "--out", str(out),
                        "--md-out", str(md),
                    ]
                )
            self.assertEqual(rc, 0)
            data = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(data["prompt_count"], 4)
            self.assertLess(out.stat().st_size, 200_000)
            self.assertIn("게임 엔진용 프롬프트 프리셋", md.read_text(encoding="utf-8"))
            with redirect_stderr(io.StringIO()):
                rc_bad = GP.main(["--examples", "6", "--out", str(out)])
                rc_bad2 = GP.main(["--examples", "2", "--out", str(out)])
            self.assertEqual(rc_bad, 2)
            self.assertEqual(rc_bad2, 2)

    def test_examples_sample_is_small_and_clean(self):
        # v1.0.1: 샘플 프리셋은 .gitignore 대상인 dist/가 아니라 examples/에 추적된다.
        sample = ROOT / "examples" / "game_prompts_sample.json"
        self.assertTrue(sample.exists(), "examples/game_prompts_sample.json must be tracked")
        self.assertLess(sample.stat().st_size, 200_000)
        data = json.loads(sample.read_text(encoding="utf-8"))
        self.assertEqual(data["schema"], "ko-maltu-db-game-prompts")
        self.assertEqual(data["prompt_count"], len(data["prompts"]))
        self.assertGreaterEqual(len(data["prompts"]), 3)
        for p in data["prompts"]:
            self.assertTrue(3 <= len(p["few_shot_examples"]) <= 5)
            self.assertTrue(p["system_prompt"])


class ReleaseDiffV1Tests(unittest.TestCase):
    def _make_prev_and_cur(self, tmp: Path) -> tuple[Path, Path, Path, Path]:
        prev = tmp / "prev_data"
        cur = tmp / "cur_data"
        _write_jsonl(prev / "seed" / "a.jsonl", [_rw_record(1), _rw_record(2)])
        _write_jsonl(prev / "generative" / "b.jsonl", [_gen_record(1)])
        _write_jsonl(prev / "multiturn" / "c.jsonl", [_mt_record(1)])
        _write_jsonl(prev / "sheets" / "virtual_sheets_train.jsonl", [{"sheet_id": "cs001"}])
        prev_sha = tmp / "prev_SHA256SUMS"
        prev_files = [prev / "seed" / "a.jsonl", prev / "generative" / "b.jsonl", prev / "multiturn" / "c.jsonl"]
        _sha_file_map(prev_files, prev, prev_sha)

        _write_jsonl(cur / "seed" / "a.jsonl", [_rw_record(1, style="polite_neutral"), _rw_record(2), _rw_record(3)])
        _write_jsonl(cur / "generative" / "b.jsonl", [_gen_record(1)])
        _write_jsonl(cur / "generative" / "new.jsonl", [_gen_record(2)])
        _write_jsonl(cur / "sheets" / "virtual_sheets_train.jsonl", [{"sheet_id": "cs001"}, {"sheet_id": "cs002"}])
        cur_sha = tmp / "cur_SHA256SUMS"
        cur_files = [cur / "seed" / "a.jsonl", cur / "generative" / "b.jsonl", cur / "generative" / "new.jsonl"]
        _sha_file_map(cur_files, cur, cur_sha)
        return prev, cur, prev_sha, cur_sha

    def test_compare_snapshots_and_files_synthetic(self):
        with tempfile.TemporaryDirectory() as tmp:
            prev, cur, prev_sha, cur_sha = self._make_prev_and_cur(Path(tmp))
            prev_snap = RD.load_snapshot_from_data_dir(prev, "v0.9.9")
            cur_snap = RD.load_snapshot_from_data_dir(cur, "v1.0.0")
            diff = RD.compare_snapshots(prev_snap, cur_snap)
            self.assertEqual(diff["total"], {"prev": 4, "cur": 5, "delta": 1})
            self.assertEqual(diff["tracks"]["rewrite"]["delta"], 1)
            self.assertEqual(diff["tracks"]["generative"]["delta"], 1)
            self.assertEqual(diff["tracks"]["multiturn"]["delta"], -1)
            self.assertEqual(diff["tracks"]["multiturn_turns"]["delta"], -2)
            self.assertEqual(diff["extras"]["sheets"]["delta"], 1)
            file_diff = RD.compare_files(
                RD.parse_sha256sums(prev_sha.read_text(encoding="utf-8")),
                RD.parse_sha256sums(cur_sha.read_text(encoding="utf-8")),
            )
            self.assertEqual(file_diff["added"], ["data/generative/new.jsonl"])
            self.assertTrue(any(p.endswith("c.jsonl") for p in file_diff["removed"]))
            self.assertEqual(file_diff["changed"], ["data/seed/a.jsonl"])
            self.assertEqual(file_diff["removed"], ["data/multiturn/c.jsonl"])
            self.assertEqual(file_diff["prev_count"], 3)
            self.assertEqual(file_diff["cur_count"], 3)

    def test_cli_prev_data_dir_and_prev_stats_and_sha(self):
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            prev, cur, prev_sha, cur_sha = self._make_prev_and_cur(t)
            out = t / "diff.md"
            out_json = t / "diff.json"
            buf = io.StringIO()
            with redirect_stdout(buf), redirect_stderr(io.StringIO()):
                rc = RD.main(
                    [
                        "--data-dir", str(cur), "--sha256", str(cur_sha),
                        "--prev-data-dir", str(prev), "--prev-sha256", str(prev_sha),
                        "--from-label", "v0.9.9", "--to-version", "v1.0.0",
                        "--out", str(out), "--json", str(out_json),
                        "--note", "테스트 메모",
                    ]
                )
            self.assertEqual(rc, 0)
            d = json.loads(out_json.read_text(encoding="utf-8"))
            self.assertEqual(d["from_label"], "v0.9.9")
            self.assertEqual(d["to_label"], "v1.0.0")
            self.assertEqual(d["total"]["delta"], 1)
            self.assertEqual(len(d["files"]["changed"]), 1)
            md = out.read_text(encoding="utf-8")
            for needle in ("전체·트랙별 레코드 증감", "style / tension / emotion / provenance", "파일 변경", "테스트 메모", "new.jsonl", "c.jsonl"):
                self.assertIn(needle, md)
            # --prev-stats 스냅샷 모드
            prev_snap = RD.load_snapshot_from_data_dir(prev, "v0.9.9")
            stats_path = t / "prev_stats.json"
            stats_path.write_text(json.dumps(prev_snap, ensure_ascii=False), encoding="utf-8")
            out2 = t / "diff2.md"
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                rc2 = RD.main(
                    ["--data-dir", str(cur), "--sha256", str(cur_sha), "--prev-stats", str(stats_path),
                     "--prev-sha256", str(prev_sha), "--out", str(out2)]
                )
            self.assertEqual(rc2, 0)
            self.assertIn("전체 레코드", out2.read_text(encoding="utf-8"))

    def test_repo_release_diff_artifact_v090_to_v100(self):
        md_path = EVAL / "archive" / "release_diff_v1.0.0.md"
        json_path = EVAL / "archive" / "release_diff_v1.0.0.json"
        self.assertTrue(md_path.exists())
        self.assertTrue(json_path.exists())
        d = json.loads(json_path.read_text(encoding="utf-8"))
        self.assertEqual(d["from_label"], "v0.9.0")
        self.assertEqual(d["to_label"], "v1.0.0")
        self.assertEqual(d["total"], {"prev": 10640, "cur": 10640, "delta": 0})
        for key in ("rewrite", "generative", "multiturn", "multiturn_turns"):
            self.assertEqual(d["tracks"][key]["delta"], 0, key)
        self.assertEqual(d["distributions"]["style"]["changed_count"], 0)
        self.assertEqual(d["distributions"]["tension"]["changed_count"], 0)
        self.assertEqual(d["distributions"]["emotion"]["changed_count"], 0)
        prov_rows = {r["key"]: r for r in d["distributions"]["provenance"]["rows"]}
        self.assertEqual(prov_rows["(미기재)"]["prev"], 10640)
        self.assertEqual(prov_rows["(미기재)"]["cur"], 0)
        self.assertEqual(prov_rows["synthetic_edited"]["prev"], 0)
        self.assertEqual(prov_rows["synthetic_edited"]["cur"], 10640)
        self.assertEqual(len(d["files"]["changed"]), 38)
        self.assertEqual(d["files"]["added"], [])
        self.assertEqual(d["files"]["removed"], [])
        md = md_path.read_text(encoding="utf-8")
        self.assertIn("v0.9.0 → v1.0.0", md)
        self.assertIn("(미기재)", md)
        self.assertIn("synthetic_edited", md)
        self.assertIn("data/seed/sample_parallel.jsonl", md)

    def test_extract_git_data_head_if_git_available(self):
        if not (ROOT / ".git").exists() or shutil.which("git") is None:
            self.skipTest("git repository not available")
        try:
            proc = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, timeout=10)
        except Exception:
            self.skipTest("git not runnable")
        if proc.returncode != 0:
            self.skipTest("git HEAD unavailable")
        with tempfile.TemporaryDirectory() as tmp:
            extracted = RD.extract_git_data("HEAD", ROOT, Path(tmp))
            self.assertTrue((extracted / "SHA256SUMS").exists())
            snap = RD.load_snapshot_from_data_dir(extracted, "HEAD")
            self.assertEqual(snap["total_records"], 10866)


class DocsChecksumsV1Tests(unittest.TestCase):
    def test_sha256sums_38_files_match_and_all_have_provenance(self):
        lines = [l.strip() for l in (DATA / "SHA256SUMS").read_text(encoding="utf-8").splitlines() if l.strip()]
        self.assertEqual(len(lines), 41)
        entries = {}
        for line in lines:
            digest, rel = line.split(None, 1)
            entries[rel.strip()] = digest
            self.assertEqual(hashlib.sha256((ROOT / rel.strip()).read_bytes()).hexdigest(), digest, rel)
        for rel in entries:
            first = (ROOT / rel).read_text(encoding="utf-8").strip().splitlines()[0]
            rec = json.loads(first)
            self.assertEqual(rec.get("provenance"), "synthetic_edited", rel)

    def test_docs_mention_v100_improvements_and_track_a_policy(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8") + "\n" + (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        for needle in (
            "v1.0.0",
            "provenance",
            "synthetic_edited",
            "human",
            "synthetic_raw",
            "0.92",
            "LEAKAGE_REPORT.md",
            "leakage_report_v1.json",
            "eval_predictions.py",
            "PREDICTIONS_FORMAT.md",
            "export_game_prompts.py",
            "game_prompts_sample.json",
            "release_diff.py",
            "release_diff_v1.0.0.md",
            "Track A 희소 구간",
            "커버리지 정책",
            "46건",
            "225건",
            "32대화",
            "80건",
            "163건",
            "245턴",
            "반말 어미 + 높임 호칭",
            "max_sentence_chars",
            "scan-all",
            "10,640",
        ):
            self.assertIn(needle, readme, needle)
        contrib = (ROOT / "CONTRIBUTING.md").read_text(encoding="utf-8")
        for needle in ("v1.0.0", "provenance", "synthetic_edited", "synthetic_raw", "reviewed_by_native", "eval_predictions.py", "release_diff.py", "scan-all"):
            self.assertIn(needle, contrib, needle)
        card = (ROOT / "dataset_card" / "README.md").read_text(encoding="utf-8")
        for needle in ("v1.0.0", "provenance", "synthetic_edited", "0.92", "LEAKAGE_REPORT.md", "eval_predictions.py", "PREDICTIONS_FORMAT.md"):
            self.assertIn(needle, card, needle)
        bench = (EVAL / "BENCHMARK.md").read_text(encoding="utf-8")
        for needle in ("v1.0.0", "eval_predictions.py", "PREDICTIONS_FORMAT.md", "TBD", "아직 미실행"):
            self.assertIn(needle, bench, needle)


if __name__ == "__main__":
    unittest.main(verbosity=2)
