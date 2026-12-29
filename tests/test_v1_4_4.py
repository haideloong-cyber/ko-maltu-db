# -*- coding: utf-8 -*-
"""v1.4.4 테스트 — 방언 `region` 누락 보강 · `formal_deferential` 끝맺음 쏠림 완화 · HF `dpo_train_balanced` 분할.

검증 항목
1. 방언 레코드 `region` 필드: 비시트 `dialect_*` 1,454건 전부 기재(누락 13→0) · 값 규칙 · `style` 바로 뒤 키 ·
   `schema/adversarial.schema.json`·`schema/long_horizon.schema.json`의 선택 `region` 속성
2. `formal_deferential` 341발화 끝말 6자 top-1 `'탁드립니다.'` 117(34.3%)→45(13.2%) ≤25% · 새 분포 ·
   보호 대상(`human_golden_quick30` 30건·`g0353`·`g1145`·`g2919`·`g3891`) 무변경
3. `scripts/migrate_v1_4_4.py` 멱등성·표 크기(region 13 · ending text 71 · ending turn 1) · 이전 마이그레이션 멱등성
4. `scripts/split_jsonl.py` 행 경계 무손실 분할·바이트 일치 검증(합성 데이터 + 실제 dist가 있으면 실물 대조)
5. 산출물: `eval/QUALITY_AUDIT_v1.4.4.md` · `release_diff_v1.4.4.*` · `LEAKAGE_REPORT.md` v1.4.4 · SHA256SUMS 41개
   · 버전 1.4.4 정합성 · 10,866건·39파일·`synthetic_edited` 100%·`human` 0건·워크플로/벤치마크 무변경
"""
from __future__ import annotations

import csv
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
EVAL = ROOT / "eval"
DIST = ROOT / "dist"
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))

import migrate_v1_2_0 as M120  # noqa: E402
import migrate_v1_3_1 as M131  # noqa: E402
import migrate_v1_4_0 as M140  # noqa: E402
import migrate_v1_4_1 as M141  # noqa: E402
import migrate_v1_4_2 as M142  # noqa: E402
import migrate_v1_4_3 as M143  # noqa: E402
import migrate_v1_4_4 as M144  # noqa: E402
import split_jsonl as SP  # noqa: E402
import validate as V  # noqa: E402

AUDIT_MD = EVAL / "archive" / "QUALITY_AUDIT_v1.4.4.md"
QUICK_CSV = EVAL / "human_golden_quick30.csv"
CAND_CSV = EVAL / "human_golden_candidates_styles_108.csv"
DPO_SHA256 = "6b9863cabac5e6362d6026d3d597c7f50e72f674d02a64d7976ccd22aa04d370"

QUICK30_ORDER = [
    "s0091_polite_warm", "g0455_polite_warm", "g0599_polite_warm",
    "s0138_polite_neutral", "g0178_polite_neutral", "g0685_polite_neutral",
    "s0161_formal_soft", "g0388_formal_soft", "g4216_formal_soft",
    "s0136_casual_friend", "g4493_casual_friend", "g0598_casual_friend",
    "s0109_casual_playful", "g4378_casual_playful", "g0282_casual_playful",
    "s0093_casual_blunt", "g4380_casual_blunt", "g3931_casual_blunt",
    "s0127_senior_blunt", "g1384_senior_blunt", "g4511_senior_blunt",
    "s0083_customer_support", "g4169_customer_support", "g4193_customer_support",
    "s0138_empathy_care", "g2822_empathy_care", "g0078_empathy_care",
    "s0035_chat_short", "g1034_chat_short", "g2277_chat_short",
]

REGION_EXPECTED = {
    "adv0086": "gyeongsang", "adv0087": "gyeongsang", "adv0088": "gyeongsang",
    "adv0089": "gyeongsang", "adv0090": "gyeongsang",
    "adv0091": "jeju", "adv0092": "jeju", "adv0093": "jeju", "adv0094": "jeju", "adv0095": "jeju",
    "lh0018": "gyeongsang", "lh0019": "jeolla", "lh0020": "jeju",
}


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
        _INDEX = {rec["id"]: rec for _t, _p, rec in _all_pairs()}
    return _INDEX


def _git_show(spec: str) -> str | None:
    try:
        r = subprocess.run(["git", "show", spec], cwd=ROOT, capture_output=True, text=True, check=False)
    except Exception:
        return None
    return r.stdout if r.returncode == 0 else None


class DialectRegionV144Tests(unittest.TestCase):
    def test_all_nonsheet_dialect_records_have_region(self):
        counts: Counter[str] = Counter()
        missing: list[str] = []
        for _t, _p, rec in _all_pairs():
            style = rec.get("style")
            if not (isinstance(style, str) and style.startswith("dialect_")):
                continue
            region = rec.get("region")
            if not isinstance(region, str) or not region:
                missing.append(rec["id"])
                continue
            self.assertEqual(region, style[len("dialect_"):], rec["id"])
            counts[region] += 1
        self.assertEqual(missing, [])
        self.assertEqual(sum(counts.values()), 1454)
        self.assertEqual(
            counts,
            Counter({"gyeongsang": 295, "jeju": 294, "jeolla": 289, "chungcheong": 288, "gangwon": 288}),
        )

    def test_thirteen_records_filled_with_existing_region_value(self):
        idx = _index()
        for rid, region in REGION_EXPECTED.items():
            rec = idx[rid]
            self.assertEqual(rec.get("region"), region, rid)
            keys = list(rec.keys())
            self.assertEqual(keys.index("region"), keys.index("style") + 1, rid)

    def test_schemas_allow_optional_region(self):
        for name in ("adversarial", "long_horizon"):
            schema = json.loads((ROOT / "schema" / f"{name}.schema.json").read_text(encoding="utf-8"))
            self.assertIn("region", schema["properties"], name)
            self.assertEqual(
                schema["properties"]["region"]["enum"],
                ["standard", "gyeongsang", "jeolla", "chungcheong", "gangwon", "jeju"],
                name,
            )
            self.assertNotIn("region", schema["required"], name)
            self.assertFalse(schema["additionalProperties"], name)

    def test_validator_has_no_errors(self):
        errors, _pairs, _files = V.validate_dataset(DATA)
        self.assertEqual(errors, [])


class FormalDeferentialEndingV144Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.utterances: list[tuple[str, str]] = []  # (key, text)
        for _t, _p, rec in _all_pairs():
            if rec.get("style") == "formal_deferential" and isinstance(rec.get("text"), str):
                cls.utterances.append((rec["id"], rec["text"]))
            for turn in rec.get("turns") or []:
                if turn.get("style") == "formal_deferential":
                    cls.utterances.append((f"{rec['id']}#{turn['turn']}", turn["text"]))
        cls.tails = Counter(text.rstrip()[-6:] for _k, text in cls.utterances)

    def test_utterance_count_is_341(self):
        self.assertEqual(len(self.utterances), 341)

    def test_takdeurimnida_ratio_at_most_25_percent(self):
        n = len(self.utterances)
        self.assertEqual(self.tails["탁드립니다."], 45)
        self.assertAlmostEqual(self.tails["탁드립니다."] / n * 100, 13.2, places=1)
        top_tail, top_count = self.tails.most_common(1)[0]
        self.assertLessEqual(top_count / n, 0.25, top_tail)
        # 상위 끝말도 25% 미만으로 분산 (새 쏠림 없음)
        for tail, count in self.tails.most_common(4):
            self.assertLessEqual(count / n, 0.25, tail)
        self.assertEqual(self.tails[" 주십시오."], 43)
        self.assertEqual(self.tails[" 바랍니다."], 36)

    def test_representative_ending_rewrites(self):
        idx = _index()
        self.assertEqual(
            idx["em0003_urgent"]["text"],
            "안녕하십니까. 시간이 얼마 남지 않았습니다. 지금 바로 보고서를 제출해 주십시오.",
        )
        self.assertEqual(
            idx["g0533_formal_deferential"]["text"],
            "안녕하세요. 제안해 주신 가격은 수락하기 어렵습니다. 부디 양해해 주십시오.",
        )
        self.assertEqual(
            idx["g1469_formal_deferential"]["text"],
            "안녕하세요, 담당자님. 미팅 일정은 다음 주 수요일 오후 2시로 제안드립니다. 가능하시겠습니까? 회신 기다리겠습니다.",
        )
        self.assertEqual(
            idx["g0107_formal_deferential"]["text"],
            "안녕하십니까. 사업자 등록 관련 서류를 문의드리고자 연락드렸습니다. 답변을 기다리겠습니다.",
        )
        self.assertEqual(
            idx["g3459_formal_deferential"]["text"],
            "안녕하세요. 내일 팀 회의 자료 준비를 분담해 주실 수 있는지 여쭙습니다. 회신 주시기 바랍니다.",
        )
        self.assertEqual(
            idx["s0092_formal_deferential"]["text"],
            "예약 시간보다 삼십 분 지연되어 입장했습니다. 이에 대한 안내를 요청합니다.",
        )
        self.assertEqual(
            idx["s0152_formal_deferential"]["text"],
            "금요일 회식 참석이 어렵다는 점을 말씀드립니다. 너른 양해를 구합니다.",
        )
        self.assertEqual(
            idx["s0059_formal_deferential"]["text"],
            "안녕하세요, 이 제품의 전원이 들어오지 않아 A/S 접수를 신청합니다.",
        )
        self.assertEqual(
            idx["s0125_formal_deferential"]["text"],
            "내일 착용해야 하는 정장입니다. 오늘 밤까지 세탁이 가능한지 여쭙겠습니다.",
        )
        turn4 = [t for t in idx["m0126"]["turns"] if t["turn"] == 4][0]
        self.assertEqual(turn4["text"], "알겠습니다. 다음 주 예산에 반영해 보겠습니다. 확인해 주시기 바랍니다.")

    def test_email_formal_records_keep_closing_regex(self):
        emails = [rec for _t, _p, rec in _all_pairs() if rec.get("channel") == "email"]
        self.assertEqual(len(emails), 311)
        both = [r for r in emails if V.email_channel_status(r)["has_greeting"] and V.email_channel_status(r)["has_closing"]]
        self.assertEqual(len(both), 232)
        formal = [
            rec for _t, _p, rec in _all_pairs()
            if rec.get("channel") == "email" and rec.get("style") == "formal_deferential"
        ]
        for rec in formal:
            st = V.email_channel_status(rec)
            self.assertTrue(st["has_greeting"] and st["has_closing"], rec["id"])

    def test_protected_records_unchanged(self):
        idx = _index()
        self.assertEqual(
            idx["g0353_formal_deferential"]["text"],
            "안녕하세요. 갑작스러운 일이 생겨 오늘 약속을 취소해야 할 것 같습니다. 죄송합니다. 다음에 다시 시간을 맞춰 뵙겠습니다. 양해 부탁드립니다.",
        )
        self.assertEqual(
            idx["g1145_formal_deferential"]["text"],
            "안녕하세요, 담당자님. 유리 제품이 깨진 채로 도착했습니다. 교환을 요청드립니다. 확인 부탁드립니다.",
        )
        self.assertIn("수선 접수한 의류의 완성 일정을 문의드립니다.", idx["g2919_formal_deferential"]["text"])
        self.assertEqual(
            idx["g3891_formal_deferential"]["text"],
            "안녕하세요. 현금 결제에 대한 영수증 발급을 요청드립니다. 확인 부탁드립니다.",
        )
        # human_golden_quick30 대상 30건은 한 건도 편집하지 않았다
        for rid in QUICK30_ORDER:
            self.assertNotIn(rid, M144.ENDING_TEXT_EDITS)
            self.assertNotEqual(idx[rid].get("style"), "formal_deferential")


class MigrateV144Tests(unittest.TestCase):
    def test_migration_is_idempotent_on_current_data(self):
        report = M144.migrate(DATA, apply=False)
        for key in ("region", "ending_text", "ending_turn", "records_changed", "files_changed"):
            self.assertEqual(report[key], 0, key)

    def test_edit_table_sizes(self):
        self.assertEqual(len(M144.REGION_EDITS), 13)
        self.assertEqual(len(M144.ENDING_TEXT_EDITS), 71)
        self.assertEqual(len(M144.ENDING_TURN_EDITS), 1)
        self.assertEqual(set(M144.REGION_EDITS), set(REGION_EXPECTED))
        self.assertEqual(M144.ENDING_TURN_EDITS.keys(), {"m0126#4"})
        # 편집 대상 id는 모두 실데이터에 존재
        idx = _index()
        for rid in M144.ENDING_TEXT_EDITS:
            self.assertIn(rid, idx, rid)

    def test_migration_applies_on_pre_v144_snapshot(self):
        """v1.4.3 시점의 두 파일을 임시 폴더에 복원해 마이그레이션이 13건을 채우는지 확인."""
        adv_old = _git_show("eea5798:data/adversarial/noise_oof_defense_v11.jsonl")
        lh_old = _git_show("eea5798:data/multiturn/long_horizon_v11.jsonl")
        if adv_old is None or lh_old is None:
            self.skipTest("git eea5798 ref unavailable")
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            (tmp / "adversarial").mkdir(parents=True)
            (tmp / "multiturn").mkdir(parents=True)
            (tmp / "adversarial" / "noise_oof_defense_v11.jsonl").write_text(adv_old, encoding="utf-8")
            (tmp / "multiturn" / "long_horizon_v11.jsonl").write_text(lh_old, encoding="utf-8")
            report = M144.migrate(tmp, apply=True)
            self.assertEqual(report["region"], 13)
            self.assertEqual(report["ending_text"], 0)
            self.assertEqual(report["ending_turn"], 0)
            self.assertEqual(M144.migrate(tmp, apply=False)["records_changed"], 0)
            filled = {}
            for path in tmp.rglob("*.jsonl"):
                for rec in _load_jsonl(path):
                    if rec.get("id") in REGION_EXPECTED:
                        filled[rec["id"]] = rec.get("region")
            self.assertEqual(filled, REGION_EXPECTED)

    def test_previous_migrations_still_idempotent(self):
        r120 = M120.migrate(DATA, apply=False)
        self.assertEqual(r120["track_e_changed"], [])
        self.assertEqual(r120["avoid"]["replaced_total"], 0)
        for mod in (M131, M140, M141, M142, M143):
            self.assertEqual(mod.migrate(DATA, apply=False)["records_changed"], 0, mod.__name__)


class SplitJsonlV144Tests(unittest.TestCase):
    def _sample_file(self, directory: Path) -> Path:
        src = directory / "sample_train.jsonl"
        rows = [{"id": f"row{i:04d}", "text": "가나다라마바사" * (i % 5 + 1)} for i in range(40)]
        src.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
        return src

    def test_split_is_line_boundary_lossless(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            src = self._sample_file(d)
            original = src.read_bytes()
            parts = SP.split_file(src, max_bytes=600)
            self.assertGreaterEqual(len(parts), 2)
            self.assertEqual([p.name for p in parts], [f"sample_train.part{i}.jsonl" for i in range(1, len(parts) + 1)])
            for p in parts:
                data = p.read_bytes()
                self.assertLessEqual(len(data), 600, p.name)
                self.assertTrue(data.endswith(b"\n"), p.name)
                for line in data.splitlines():
                    json.loads(line.decode("utf-8"))
            info = SP.verify_parts(src, parts)
            self.assertTrue(info["match"])
            self.assertEqual(info["source_sha256"], info["merged_sha256"])
            self.assertEqual(b"".join(p.read_bytes() for p in parts), original)

    def test_verify_detects_byte_difference(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            src = self._sample_file(d)
            parts = SP.split_file(src, max_bytes=600)
            data = parts[-1].read_bytes()
            parts[-1].write_bytes(data.replace("가".encode("utf-8"), "하".encode("utf-8"), 1))
            info = SP.verify_parts(src, parts)
            self.assertFalse(info["match"])

    def test_cli_verify_returns_zero_on_match(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            src = self._sample_file(d)
            parts = SP.split_file(src, max_bytes=600)
            rc = SP.main(["--verify", str(src)] + [str(p) for p in parts])
            self.assertEqual(rc, 0)

    def test_line_longer_than_budget_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            src = d / "big_line.jsonl"
            src.write_text(json.dumps({"id": "x", "text": "가" * 50}, ensure_ascii=False) + "\n", encoding="utf-8")
            with self.assertRaises(SystemExit):
                SP.split_file(src, max_bytes=40)

    def test_real_dpo_split_matches_when_dist_present(self):
        src = DIST / "dpo_train_balanced.jsonl"
        parts = SP.part_paths(src)
        if not src.exists() or not parts:
            self.skipTest("dist/dpo_train_balanced*.jsonl not built in this checkout")
        info = SP.verify_parts(src, parts)
        self.assertTrue(info["match"])
        self.assertEqual(len(parts), 3)
        counts = [sum(1 for ln in p.read_bytes().splitlines() if ln.strip()) for p in parts]
        self.assertEqual(counts, [8073, 7959, 7662])  # v1.5.2 978건 교정 반영
        # v1.5.2에서 14건 성인 수정을 반영해 dist/dpo_train_balanced.jsonl SHA256이 바뀌었다.
        self.assertEqual(info["source_sha256"], info["merged_sha256"])
        self.assertEqual(info["source_sha256"], hashlib.sha256(src.read_bytes()).hexdigest())
        for p, limit in zip(parts, (12 * 1024 * 1024,) * 3):
            self.assertLessEqual(p.stat().st_size, limit, p.name)


class ArtifactV144Tests(unittest.TestCase):
    def test_audit_report_v144_numbers(self):
        text = AUDIT_MD.read_text(encoding="utf-8")
        for needle in (
            "v1.4.3 → v1.4.4",
            "117 (34.3%)",
            "45 (13.2%)",
            "1,454",
            "13→0",
            "dpo_train_balanced.part1.jsonl",
            "6b9863ca",
            "MATCH: True",
        ):
            self.assertIn(needle, text, needle)

    def test_release_diff_artifact_v143_to_v144(self):
        md_path = EVAL / "archive" / "release_diff_v1.4.4.md"
        json_path = EVAL / "archive" / "release_diff_v1.4.4.json"
        self.assertTrue(md_path.exists())
        self.assertTrue(json_path.exists())
        d = json.loads(json_path.read_text(encoding="utf-8"))
        self.assertEqual(d["from_label"], "v1.4.3")
        self.assertEqual(d["to_label"], "v1.4.4")
        self.assertEqual(d["total"], {"prev": 10866, "cur": 10866, "delta": 0})
        self.assertEqual(d["files"]["added"], [])
        self.assertEqual(d["files"]["removed"], [])
        self.assertEqual(len(d["files"]["changed"]), 20)
        self.assertEqual(len(d["files"]["unchanged"]), 21)
        self.assertIn("data/adversarial/noise_oof_defense_v11.jsonl", d["files"]["changed"])
        self.assertIn("data/multiturn/long_horizon_v11.jsonl", d["files"]["changed"])
        md = md_path.read_text(encoding="utf-8")
        self.assertIn("v1.4.3 → v1.4.4", md)
        self.assertIn("변경 **20**", md)

    def test_leakage_report_v144(self):
        r = json.loads((EVAL / "leakage_report_v1.json").read_text(encoding="utf-8"))
        self.assertEqual(r["threshold"], 0.92)
        self.assertEqual(r["sft"]["flagged_count"], 7)
        self.assertEqual(r["sft"]["classification_summary"]["parallel_style_variation"]["count"], 7)
        self.assertEqual(r["sft"]["classification_summary"]["punctuation_only_repetition"]["count"], 0)
        self.assertEqual(r["sft"]["classification_summary"]["near_duplicate_template_repetition"]["count"], 0)
        self.assertAlmostEqual(r["sft"]["max_similarity"], 0.9630, places=4)
        ng = r["sft"]["ngram_overlap"]
        self.assertEqual(ng["char_3"]["containment_pct"], 92.22)
        self.assertEqual(ng["char_4"]["containment_pct"], 80.48)
        self.assertEqual(ng["word_3"]["containment_pct"], 22.31)
        self.assertEqual(ng["word_4"]["containment_pct"], 12.03)
        md = (EVAL / "LEAKAGE_REPORT.md").read_text(encoding="utf-8")
        self.assertIn("# ko-maltu-db v1.5.8 Train vs Eval Unseen 누수 감사 리포트", md)

    def test_human_golden_quick30_order_ids_and_approval_blank_unchanged(self):
        with QUICK_CSV.open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual([r["record_id"] for r in rows], QUICK30_ORDER)
        idx = _index()
        for r in rows:
            self.assertEqual(r["approved"], "TRUE", r["record_id"])
            self.assertEqual(r["current_provenance"], "human", r["record_id"])
            self.assertEqual(r["reviewer"], "human_kimjaehyeon", r["record_id"])
            self.assertEqual(idx[r["record_id"]]["text"], r["current_text"], r["record_id"])
            self.assertEqual(idx[r["record_id"]]["provenance"], "human", r["record_id"])
        with CAND_CSV.open(encoding="utf-8-sig", newline="") as f:
            crows = list(csv.DictReader(f))
        self.assertEqual(len(crows), 108)
        self.assertEqual(sum(1 for r in crows if r["approved"] == "TRUE"), 108)
        self.assertEqual(sum(1 for r in crows if r["edited_text"]), 14)
        for r in crows:
            self.assertEqual(r["approved"], "TRUE", r["record_id"])
            self.assertEqual(r["current_provenance"], "human", r["record_id"])
            self.assertEqual(idx[r["record_id"]]["text"], r["current_text"], r["record_id"])
            self.assertEqual(idx[r["record_id"]]["provenance"], "human", r["record_id"])

    def test_sha256sums_match_data(self):
        lines = (DATA / "SHA256SUMS").read_text(encoding="utf-8").strip().splitlines()
        self.assertEqual(len(lines), 41)
        for line in lines:
            digest, rel = line.split(maxsplit=1)
            self.assertEqual(hashlib.sha256((ROOT / rel).read_bytes()).hexdigest(), digest, rel)

    def test_data_scale_provenance_and_human_zero(self):
        pairs = _all_pairs()
        self.assertEqual(len(pairs), 10866)
        prov = Counter(rec.get("provenance") for _t, _p, rec in pairs)
        self.assertEqual(prov, Counter({"human": 108, "synthetic_edited": 10758}))
        self.assertEqual(sorted(p.name for p in (DATA / "human_regression").glob("*.jsonl")), ["golden_108_v1.5.1.jsonl"])  # v1.5.2: 검수 108건 골든 회귀 스냅샷 편입 (human_regression 쌍은 0건)
        self.assertEqual(len(list(DATA.rglob("*.jsonl"))), 42)  # v1.5.2: +1 골든 회귀 스냅샷 파일
        sheets = list((DATA / "sheets").glob("*.jsonl"))
        self.assertEqual(sum(len(_load_jsonl(p)) for p in sheets), 100)

    def test_workflow_and_benchmark_untouched(self):
        old_wf = _git_show("eea5798:.github/workflows/validate.yml")
        old_bench = _git_show("eea5798:eval/BENCHMARK.md")
        if old_wf is None or old_bench is None:
            self.skipTest("git eea5798 ref unavailable")
        self.assertEqual(old_wf, (ROOT / ".github" / "workflows" / "validate.yml").read_text(encoding="utf-8"))
        self.assertEqual(old_bench, (EVAL / "BENCHMARK.md").read_text(encoding="utf-8"))
        self.assertIn("TBD", (EVAL / "BENCHMARK.md").read_text(encoding="utf-8"))


class ReleaseV144Tests(unittest.TestCase):
    def test_version_bumped_to_1_4_4_everywhere(self):
        citation = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
        self.assertIn("version: 1.5.8", citation)
        self.assertIn("date-released: 2026-12-30", citation)
        self.assertIn("v1.4.4 is a small-cleanup and HF-packaging release", citation)
        self.assertIn("v1.4.3 is a mode-collapse and avoid-frame redistribution release", citation)
        self.assertIn("v1.5.0 is the first human-reviewed golden-set release", citation)
        self.assertEqual(citation.count("v1.4.4 is a small-cleanup and HF-packaging release"), 1)
        self.assertIn('version = "1.5.8"', (ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        import ko_maltu

        self.assertEqual(ko_maltu.__version__, "1.5.8")
        import export_game_prompts as GP

        self.assertEqual(GP.DATA_VERSION, "v1.5.8")
        sample = json.loads((ROOT / "examples" / "game_prompts_sample.json").read_text(encoding="utf-8"))
        self.assertEqual(sample["data_version"], "v1.5.8")
        self.assertEqual(sample["prompt_count"], 12)
        regenerated = GP.generate_presets(
            split="all", sheet_ids=GP.SAMPLE_SHEET_IDS.split(","), examples_count=4, seed=42
        )
        self.assertEqual(sample, regenerated)

    def test_docs_and_changelog_mention_v144(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for needle in (
            "v1.5.3",
            "version-v1.5.8-blue",
            "## 현재 규모 (v1.5.8)",
            "QUALITY_AUDIT_v1.5.8.md",
            "release_diff_v1.5.8.md",
            "dpo_train_balanced.part1.jsonl",
            "cat dpo_train_balanced.part*.jsonl > dpo_train_balanced.jsonl",
        ):
            self.assertIn(needle, readme, needle)
        changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        headings = [ln for ln in changelog.splitlines() if ln.startswith("## ")]
        self.assertTrue(headings[0].startswith("## v1.5.8"), headings[0])
        self.assertEqual(changelog.count("## v1.4.4 "), 1)
        self.assertEqual(changelog.count("## v1.5.8 "), 1)
        self.assertIn("최신 데이터 버전: **v1.5.8**", changelog)
        for needle in ("13→0", "117→45/341", "dpo_train_balanced.part1.jsonl", "migrate_v1_4_4.py", "split_jsonl.py"):
            self.assertIn(needle, changelog, needle)
        for doc in ("README.md", "docs/DATA_REFERENCE.md", "docs/TOOLS.md"):
            text = (ROOT / doc).read_text(encoding="utf-8")
            self.assertIn("v1.5.3", text, doc)
        ref = (ROOT / "docs" / "DATA_REFERENCE.md").read_text(encoding="utf-8")
        self.assertIn("1,454건 전부", ref)
        tools = (ROOT / "docs" / "TOOLS.md").read_text(encoding="utf-8")
        self.assertIn("split_jsonl.py", tools)
        self.assertIn("dpo_train_balanced.part1.jsonl", tools)
        card = (ROOT / "dataset_card" / "README.md").read_text(encoding="utf-8")
        for needle in (
            "(v1.5.8,",
            "버전 `v1.5.8`",
            "version = {v1.5.8}",
            "dpo_train_balanced.part1.jsonl",
            "cat dpo_train_balanced.part*.jsonl > dpo_train_balanced.jsonl",
            "## v1.4.4 방언 `region` 누락 보강",
            "## v1.4.3 스타일 첫 단어",
        ):
            self.assertIn(needle, card, needle)
        self.assertEqual(card.count("## v1.4.4 "), 1)


if __name__ == "__main__":
    unittest.main()
