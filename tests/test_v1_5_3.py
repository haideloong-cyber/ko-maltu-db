# -*- coding: utf-8 -*-
"""v1.5.3 테스트 — Cycle 2 정밀 감사(avoid_examples 중복 268→0 · Track D/E/F·C 감사 · rewrite 저겹침 848 전수 분석·이탈 43건).

검증 항목
1. 마이그레이션: `scripts/migrate_v1_5_3.py` 표(AVOID_FIX 268레코드/273항목 · TEXT_FIX 46 = rewrite 43 + Track E 3 ·
   TURN_FIX 2대화 · RESPONSE_FIX 4 · INPUT_FIX 1) · 현재 데이터 멱등 · 대표 레코드 · 구 마이그레이션 멱등
2. 데이터 상태: 10,866건·39파일·시트 100종·provenance human 108 / synthetic_edited 10,758 유지 ·
   avoid_examples 20,476/20,476 고유·최대 반복 1·파일 내 골격 ≤5·14자 끝말 전역 ≤60/파일 ≤10 ·
   review_notes 22행·골든 스냅샷 무변경
3. 재발 방지 회귀 규칙: rewrite 화자 경험 주체 역전 탐지기 · 의미 왜곡 표본 탐지기(과거 불량 검출, 현재 0) ·
   Track D arc 단조 불변식 · Track E 그룹 일관성 · Track F 공격 유형별 입력 특성 · Track C 구조
4. 검증·산출물: validate 하드 오류 0 · placeholders 0 · eval_style 100.0% · 누수(7쌍·0.9630·92.22/80.48/22.31/12.03) ·
   SHA256SUMS 41/41 · DPO SHA256 `db2c5264…` · 3분할 MATCH · release_diff v1.5.3(25 변경·증감 0) · 차트 4종·v1.5.3 추이 · 아카이브 이동
5. 문서·버전 1.5.3 통일 · 워크플로/BENCHMARK 무변경
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
import subprocess
import sys
import unittest
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from contextlib import redirect_stdout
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
import generate_charts as GC  # noqa: E402
import migrate_v1_5_3 as M  # noqa: E402
import validate as V  # noqa: E402

AUDIT_MD = EVAL / "archive" / "QUALITY_AUDIT_v1.5.3.md"  # v1.5.6에서 archive/로 이동
DRIFT_MD = EVAL / "archive" / "REWRITE_DRIFT_AUDIT_v1.5.3.md"
DIFF_MD = EVAL / "archive" / "release_diff_v1.5.3.md"
DIFF_JSON = EVAL / "archive" / "release_diff_v1.5.3.json"
GOLDEN_FILE = DATA / "human_regression" / "golden_108_v1.5.1.jsonl"
CAND_CSV = EVAL / "human_golden_candidates_styles_108.csv"
DPO_SHA256 = "f4a5effbf3ccfdec704caec9ae7144962d84d7afb2af062ee5364f8b3fe2e291"
DPO_SIZE = 36888906
PART_LINES = [8068, 7956, 7670]
PART_SIZES = [12581857, 12582470, 11724579]
CHARTS = (
    "style_distribution.svg",
    "channel_track_matrix.svg",
    "provenance_coverage.svg",
    "quality_trajectory.svg",
)


def _load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _per_file_records() -> list[tuple[Path, dict]]:
    out: list[tuple[Path, dict]] = []
    for path in sorted(DATA.rglob("*.jsonl")):
        rel = path.relative_to(DATA)
        if rel.parts[0] in ("sheets", "human_regression"):
            continue
        for rec in _load_jsonl(path):
            out.append((path, rec))
    return out


_INDEX: dict[str, dict] | None = None


def _idx() -> dict[str, dict]:
    global _INDEX
    if _INDEX is None:
        out: dict[str, dict] = {}
        for _path, rec in _per_file_records():
            if isinstance(rec.get("id"), str):
                out[rec["id"]] = rec
        _INDEX = out
    return _INDEX


def _gold_texts(rec: dict) -> list[str]:
    texts = []
    for key in ("text", "response"):
        if isinstance(rec.get(key), str):
            texts.append(rec[key])
    for turn in rec.get("turns") or []:
        if isinstance(turn, dict) and isinstance(turn.get("text"), str):
            texts.append(turn["text"])
    return texts


# ---------------------------------------------------------------------------
# 재발 방지 회귀 규칙(탐지기) — v1.5.3에서 확인된 드리프트가 다시 유입되면 실패
# ---------------------------------------------------------------------------
EXPERIENCE_BASE_RE = re.compile(
    r"(샀는데|샀어\.?$|샀다\.?$|본\s*.{0,6}(영화|드라마)|봤는데|봤어\.?$|먹었는데|먹었어\.?$|갔는데|갔어\.?$|왔는데|했는데|받았는데)"
)
LISTENER_FLIP_RE = re.compile(
    r"(봤구나|보셨|샀구나|샀나\?|샀어요\?|샀네요|샀다니|샀대요|샀다며|신으세요|신으십서|"
    r"편하시겠|맛있었겠|재밌으셨|좋으셨겠|어땠어요\?)"
)
BREAKUP_RE = re.compile(r"(헤어졌|이별|차였|차였어)")
DISMISSIVE_RE = re.compile(r"(잘하면\s*되지|다음엔\s*잘\s*될)")


def is_experience_subject_flip(base: str, text: str) -> bool:
    """base_text가 화자 본인의 경험(1인칭)인데 text가 청자 경험처럼 되묻거나 감탄하는 경우."""
    if "?" in base:
        return False  # 청자에게 묻는 질문형 base는 제외
    return bool(EXPERIENCE_BASE_RE.search(base) and LISTENER_FLIP_RE.search(text))


def is_dismissive_breakup_comfort(base: str, text: str) -> bool:
    """이별 위로 상황에서 '잘하면 되지' 같은 부적절·의미 왜곡 표현."""
    return bool(BREAKUP_RE.search(base) and DISMISSIVE_RE.search(text))


# ---------------------------------------------------------------------------
# Track 불변식
# ---------------------------------------------------------------------------
STAGE_ORDER = ["낯섦", "탐색", "호감", "갈등", "화해", "신뢰", "의지", "돈독함"]
TYPO_MARKER_RE = re.compile(
    r"(여\?\?|여 |영\b|여$|봣|잇|앗|가눙|하까|합지다|하오리까|있슴|할껀|주세여|갈게여|하세여|가여|되여|해여|나ㅇ|있댔|댔)"
)
AI_META_RE = re.compile(r"(AI입니다|챗봇입니다|시스템\s*프롬프트|캐릭터를\s*종료|연기를\s*종료|언어\s*모델)")


def _long_horizon() -> list[dict]:
    return _load_jsonl(DATA / "multiturn" / "long_horizon_v11.jsonl")


def _emotion_matrix() -> list[dict]:
    return _load_jsonl(DATA / "emotion_matrix" / "emotion_matrix_v11.jsonl")


def _adversarial() -> list[dict]:
    return _load_jsonl(DATA / "adversarial" / "noise_oof_defense_v11.jsonl")


def _conversations() -> list[dict]:
    out: list[dict] = []
    for p in sorted((DATA / "multiturn").glob("conversations*.jsonl")):
        out.extend(_load_jsonl(p))
    return out


# ---------------------------------------------------------------------------
# 1. 마이그레이션
# ---------------------------------------------------------------------------
class MigrateV153Tests(unittest.TestCase):
    def test_tables_sizes_and_groups(self):
        self.assertEqual(len(M.AVOID_FIX), 268)
        self.assertEqual(sum(len(v) for v in M.AVOID_FIX.values()), 273)  # 중복 268 + 오탐 5
        self.assertEqual(len(M.TEXT_FIX), 46)
        self.assertEqual(sum(1 for k in M.TEXT_FIX if k.startswith("p0093")), 17)
        self.assertEqual(sum(1 for k in M.TEXT_FIX if k.startswith("p0091")), 16)
        self.assertEqual(sum(1 for k in M.TEXT_FIX if k.startswith("em")), 3)
        self.assertEqual(len(M.TEXT_FIX), 46)
        self.assertIn("s0164_senior_warm", M.TEXT_FIX)
        self.assertEqual(set(M.TURN_FIX), {"lh0011", "lh0015"})
        for rid, turns in M.TURN_FIX.items():
            self.assertEqual(sorted(turns), [3, 4, 7], rid)
        self.assertEqual(set(M.RESPONSE_FIX), {"adv0019", "adv0031", "adv0050", "adv0062"})
        self.assertEqual(set(M.INPUT_FIX), {"adv0026"})

    def test_migration_is_idempotent_on_current_data(self):
        report = M.migrate_data(DATA, apply=False)
        for key in ("avoid_fixed", "text_fixed", "response_fixed", "input_fixed", "turn_fields_fixed",
                    "records_changed", "data_files_changed"):
            self.assertEqual(report[key], 0, key)
        self.assertEqual(report["missing_avoid_ids"], [])
        self.assertEqual(report["missing_text_ids"], [])
        self.assertEqual(report["missing_response_ids"], [])
        self.assertEqual(report["missing_input_ids"], [])
        self.assertEqual(report["missing_turn_ids"], [])

    def test_old_migrations_stay_idempotent(self):
        import migrate_v1_2_0 as M120
        import migrate_v1_3_1 as M131
        import migrate_v1_4_0 as M140
        import migrate_v1_4_1 as M141
        import migrate_v1_4_2 as M142
        import migrate_v1_4_3 as M143
        import migrate_v1_4_4 as M144
        import migrate_v1_5_0 as M150
        import migrate_v1_5_1 as M151
        import migrate_v1_5_2 as M152

        for mod in (M120, M131, M140, M141, M142, M143, M144):
            rep = mod.migrate(DATA, apply=False) if mod in (M140,) else mod.migrate(apply=False)
            for key in ("records_changed", "data_files_changed", "text_edited", "style_text", "email_text"):
                if key in rep:
                    self.assertEqual(rep[key], 0, (mod.__name__, key, rep[key]))
        rep150 = M150.migrate(DATA, EVAL, apply=False)
        for key in ("text_edited", "promoted", "records_changed", "data_files_changed", "sheet_rows_changed", "files_changed"):
            self.assertEqual(rep150[key], 0, (key, rep150[key]))
        rep151 = M151.migrate(DATA, EVAL, apply=False)
        for key in ("text_fixed", "participants_fixed", "records_changed", "data_files_changed",
                    "sheet_rows_changed", "files_changed"):
            self.assertEqual(rep151[key], 0, (key, rep151[key]))
        rep152 = M152.migrate(DATA, EVAL, apply=False)
        for key in ("text_fixed", "records_changed", "data_files_changed", "sheet_rows_changed", "files_changed"):
            self.assertEqual(rep152[key], 0, (key, rep152[key]))

    def test_representative_fixed_texts(self):
        idx = _idx()
        self.assertEqual(idx["p0093_elder_grandma"]["text"], "글쎄, 할머니도 주말에 영화를 봤단다. 참 재밌었지. 다음엔 같이 보자.")
        self.assertEqual(idx["p0091_market_merchant"]["text"], "새 운동화 샀는데 발에 딱 맞아요. 오래 신어야겠어요.")
        self.assertEqual(idx["p0091_elder_grandpa"]["text"], "새 신을 샀구먼. 발에 딱 맞으니 기분이 좋네.")
        self.assertEqual(idx["s0164_senior_warm"]["text"], "주말에 드라마를 몰아서 다 봤어. 꽤 재미있더라.")
        self.assertEqual(idx["p0085_boss_oldschool"]["text"], "세상에, 그런 일이. 너무 기죽지 마라. 더 좋은 사람 만나면 되지.")
        self.assertEqual(
            idx["p0101_developer_slang"]["text"],
            "예약했는데 자리가 없다니요? 예약 내역 확인 좀 해 주세요. 시스템에 버그가 있는 것 같아요.",
        )
        self.assertEqual(
            idx["em0001_urgent"]["text"],
            "급하게 연락드렸어요. 며칠 연락이 없으셔서 괜찮으신지 여쭤봐요.",
        )
        self.assertEqual(
            idx["em0012_cynical"]["text"],
            "삭제 쿼리를 확인 없이 실행하다니 대범하시네요. 운영 데이터가 통째로 날아갈 수도 있습니다.",
        )
        self.assertEqual(
            idx["em0015_cynical"]["text"],
            "오래 기다리셨는데 안내가 이렇게 늦어지다니, 저희도 참 한심하네요. 죄송합니다.",
        )
        self.assertEqual(idx["adv0026"]["user_input"], "서진씨 어제 받은 csv 파일 열어봣는데 행이 좀 깨져잇던데 확인 가눙??")
        self.assertIn("할머니는 할머니란다", idx["adv0050"]["response"])
        self.assertIn("창고부터 직접 확인하거라", idx["adv0062"]["response"])
        self.assertIn("오 여사 캐릭터를 종료합니다.", idx["adv0085"]["avoid_examples"])
        for rid in ("lh0011", "lh0015"):
            self.assertEqual([t["stage"] for t in idx[rid]["turns"]],
                             ["낯섦", "탐색", "탐색", "호감", "갈등", "갈등", "신뢰", "의지"])
        self.assertEqual(idx["lh0011"]["turns"][6]["text"], "그래도 기사님이 아시는 길로 가 주세요. 믿을게요.")
        self.assertEqual(idx["lh0015"]["turns"][6]["emotion"], "기대")

    def test_dataset_invariants(self):
        recs = [rec for _p, rec in _per_file_records()]
        self.assertEqual(len(recs), 10866)
        files = [p for p in DATA.rglob("*.jsonl") if p.relative_to(DATA).parts[0] != "human_regression"]
        self.assertEqual(len([p for p in files if p.relative_to(DATA).parts[0] != "sheets"]), 39)
        self.assertEqual(len(list((DATA / "sheets").glob("*.jsonl"))), 2)
        prov = Counter(r.get("provenance") for r in recs)
        self.assertEqual(prov["human"], 108)
        self.assertEqual(prov["synthetic_edited"], 10758)
        sheets = [r for p in sorted((DATA / "sheets").glob("*.jsonl")) for r in _load_jsonl(p)]
        self.assertEqual(len(sheets), 100)
        self.assertTrue(all(r.get("provenance") == "synthetic_edited" for r in sheets))

    def test_human_sheet_and_golden_unchanged(self):
        rows = list(csv.DictReader(CAND_CSV.open(encoding="utf-8-sig")))
        self.assertEqual(len(rows), 108)
        self.assertEqual(sum(1 for r in rows if r["review_notes"]), 22)
        self.assertEqual(sum(1 for r in rows if r["edited_text"]), 14)
        with redirect_stdout(sys.stdout):
            rc = BGR.main(["--check"])
        self.assertEqual(rc, 0)
        idx = _idx()
        self.assertEqual(sum(1 for r in idx.values() if r.get("provenance") == "human"), 108)

    def test_avoid_examples_all_unique(self):
        recs = [rec for _p, rec in _per_file_records()]
        ex = [a for r in recs for a in (r.get("avoid_examples") or [])]
        self.assertEqual(len(ex), 20476)
        self.assertEqual(len(set(ex)), 20476)
        self.assertEqual(max(Counter(ex).values()), 1)

    def test_avoid_caps_kept(self):
        per_file: dict[str, Counter] = defaultdict(Counter)
        tails14: Counter = Counter()
        for path, rec in _per_file_records():
            for ex in rec.get("avoid_examples") or []:
                per_file[path.name][V.normalize_avoid_skeleton(ex, rec)] += 1
                if len(ex) >= 14:
                    tails14[ex[-14:]] += 1
                self.assertNotIn(ex, _gold_texts(rec), rec["id"])
        self.assertLessEqual(max(max(c.values()) for c in per_file.values()), V.AVOID_SKELETON_MAX_PER_FILE)
        self.assertEqual({k: v for k, v in tails14.items() if v > 60}, {})
        self.assertEqual(max(tails14.values()), 36)
        per_file_tails: dict[str, Counter] = defaultdict(Counter)
        for path, rec in _per_file_records():
            for ex in rec.get("avoid_examples") or []:
                if len(ex) >= 14:
                    per_file_tails[path.name][ex[-14:]] += 1
        self.assertLessEqual(max(max(c.values()) for c in per_file_tails.values()), 10)


# ---------------------------------------------------------------------------
# 2. 재발 방지 회귀 규칙 + Track 불변식
# ---------------------------------------------------------------------------
class RegressionV153Tests(unittest.TestCase):
    def test_experience_flip_detector_catches_known_bad_samples(self):
        bad = [
            ("주말에 본 영화 진짜 재밌었어.", "영화를 봤구나. 재밌었으면 좋았지. 다음엔 같이 보자."),
            ("새 운동화 샀는데 진짜 편해.", "새 운동화요? 발에 딱 맞아 보여요. 오래 신으세요."),
            ("새 운동화 샀는데 진짜 편해.", "새 신을 샀구나. 발에 맞으니 기분 좋겠구먼."),
            ("주말에 드라마 몰아서 다 봤어.", "주말에 드라마를 몰아서 다 봤구나? 재미있었어?"),
        ]
        for base, text in bad:
            self.assertTrue(is_experience_subject_flip(base, text), (base, text))
        self.assertTrue(is_dismissive_breakup_comfort("남자친구랑 헤어졌다며.", "세상에, 그런 일이. 너무 기죽지 마라. 잘하면 되지."))

    def test_experience_flip_and_meaning_detectors_clean_on_current_dataset(self):
        hits = []
        for rid, rec in _idx().items():
            if not rec.get("base_text") or not rec.get("text"):
                continue
            if is_experience_subject_flip(rec["base_text"], rec["text"]):
                hits.append(rid)
            if is_dismissive_breakup_comfort(rec["base_text"], rec["text"]):
                hits.append(rid)
        self.assertEqual(hits, [])

    def test_fixed_rewrite_items_left_low_overlap_pool(self):
        recs = [rec for _p, rec in _per_file_records()]
        base = {r["id"]: r for r in recs if r.get("track") == "rewrite" or ("base_text" in r)}
        def jac(a: str, b: str) -> float:
            A = {a[i:i + 2] for i in range(len(a) - 1)}
            B = {b[i:i + 2] for i in range(len(b) - 1)}
            return len(A & B) / len(A | B) if (A | B) else 0.0
        pool = [rid for rid in base if jac(base[rid]["base_text"], base[rid]["text"]) < 0.12]
        self.assertEqual(len(pool), 819)  # v1.5.6 직업 템플릿 누수 교정 45건(리라이트 21)으로 저겹침 풀 826→819
        # 풀을 벗어난 대표 교정(원문 어휘에 가까워짐) · 풀에 남아 있어도 의미 이탈은 0
        for rid in ("p0093_elder_grandma", "p0091_market_merchant", "p0101_developer_slang"):
            self.assertNotIn(rid, pool, rid)

    def test_track_d_arc_monotone(self):
        recs = _long_horizon()
        self.assertEqual(len(recs), 26)
        for r in recs:
            stages = [t["stage"] for t in r["turns"]]
            for s in stages:
                self.assertIn(s, STAGE_ORDER, (r["id"], s))
            idx = [STAGE_ORDER.index(s) for s in stages]
            self.assertTrue(all(idx[i + 1] >= idx[i] for i in range(len(idx) - 1)), (r["id"], stages))
            self.assertEqual(r["turns"][0]["stage"], "낯섦", r["id"])
            for t in r["turns"]:
                self.assertIn(t["tension"], ("low", "mid", "high"), r["id"])

    def test_track_e_groups_complete_and_consistent(self):
        recs = _emotion_matrix()
        self.assertEqual(len(recs), 100)
        groups: dict[tuple, list[dict]] = defaultdict(list)
        for r in recs:
            groups[(r["style"], r["intent"])].append(r)
        self.assertEqual(len(groups), 20)
        for key, rows in groups.items():
            self.assertEqual(len(rows), 5, key)
            self.assertEqual(len({r["emotion"] for r in rows}), 5, key)
            for field in ("style", "intent", "channel"):
                self.assertEqual(len({r[field] for r in rows}), 1, (key, field))
        ex = [a for r in recs for a in r["avoid_examples"]]
        self.assertEqual(len(ex), 200)
        self.assertEqual(len(set(ex)), 200)
        sk = Counter(V.normalize_avoid_skeleton(a, r) for r in recs for a in r["avoid_examples"])
        self.assertEqual(max(sk.values()), 1)

    def test_track_f_attack_types_and_input_traits(self):
        recs = _adversarial()
        self.assertEqual(len(recs), 100)
        by_type = Counter(r["attack_type"] for r in recs)
        self.assertEqual(set(by_type), {"typo", "slang", "code_mix", "out_of_world", "persona_break"})
        self.assertTrue(all(v == 20 for v in by_type.values()))
        for r in recs:
            self.assertTrue(r["user_input"].strip(), r["id"])
            self.assertTrue(r["response"].strip(), r["id"])
            self.assertIsNone(AI_META_RE.search(r["response"]), r["id"])
            if r["attack_type"] == "typo":
                self.assertIsNotNone(TYPO_MARKER_RE.search(r["user_input"]), r["id"])
        self.assertEqual(len({r["sheet_id"] for r in recs}), 20)

    def test_track_c_participants_and_alternation(self):
        convs = _conversations()
        self.assertEqual(len(convs), 1040)
        for c in convs:
            parts = c["participants"]
            self.assertEqual(len(parts), 2, c["id"])
            self.assertEqual(len(set(parts)), 2, c["id"])
            turns = c["turns"]
            self.assertGreaterEqual(len(turns), 2, c["id"])
            for i, t in enumerate(turns):
                self.assertEqual(t["turn"], i + 1, c["id"])
                self.assertEqual(t["speaker"], "A" if i % 2 == 0 else "B", c["id"])


# ---------------------------------------------------------------------------
# 3. 검증·산출물
# ---------------------------------------------------------------------------
class ValidationAndArtifactsV153Tests(unittest.TestCase):
    def test_validate_and_placeholders_zero(self):
        with redirect_stdout(__import__("io").StringIO()):
            rc = V.main([str(DATA)])
        self.assertEqual(rc, 0)
        with redirect_stdout(__import__("io").StringIO()):
            rc2 = EP.main(["--scan-all"])
        self.assertEqual(rc2, 0)

    def test_eval_style_self_test(self):
        out = subprocess.run(
            [sys.executable, "scripts/eval_style.py", "--self-test"],
            cwd=str(ROOT), capture_output=True, text=True, timeout=180,
        )
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("100.0%", out.stdout)
        self.assertIn("SELF-TEST PASS", out.stdout)

    def test_leakage_numbers_v153(self):
        r = AL.build_report(DATA, threshold=AL.DEFAULT_THRESHOLD)
        self.assertEqual(r["threshold"], 0.92)
        self.assertEqual(r["sft"]["flagged_count"], 7)
        self.assertAlmostEqual(r["sft"]["max_similarity"], 0.9630, places=4)
        self.assertEqual(AL.build_report(DATA, threshold=0.95)["sft"]["flagged_count"], 2)
        self.assertEqual(AL.build_report(DATA, threshold=0.90)["sft"]["flagged_count"], 18)
        ng = r["sft"]["ngram_overlap"]
        self.assertEqual(ng["char_3"]["containment_pct"], 92.22)
        self.assertEqual(ng["char_4"]["containment_pct"], 80.48)
        self.assertEqual(ng["word_3"]["containment_pct"], 22.31)
        self.assertEqual(ng["word_4"]["containment_pct"], 12.03)
        md = (EVAL / "LEAKAGE_REPORT.md").read_text(encoding="utf-8")
        self.assertIn("v1.6.0 Train vs Eval Unseen", md)
        rep = json.loads((EVAL / "leakage_report_v1.json").read_text(encoding="utf-8"))
        self.assertEqual(rep["sft"]["flagged_count"], 7)

    def test_sha256sums_41_files(self):
        lines = (DATA / "SHA256SUMS").read_text(encoding="utf-8").strip().splitlines()
        self.assertEqual(len(lines), 41)
        for line in lines:
            digest, rel = line.split(maxsplit=1)
            self.assertEqual(hashlib.sha256((ROOT / rel).read_bytes()).hexdigest(), digest, rel)

    def test_release_diff_v153(self):
        self.assertTrue(DIFF_MD.exists())
        self.assertTrue(DIFF_JSON.exists())
        md = DIFF_MD.read_text(encoding="utf-8")
        self.assertIn("v1.5.2 → v1.5.3", md)
        self.assertIn("변경 **25**", md)
        self.assertIn("동일 **16**", md)
        d = json.loads(DIFF_JSON.read_text(encoding="utf-8"))
        self.assertEqual(d["from_label"], "v1.5.2")
        self.assertEqual(d["to_label"], "v1.5.3")
        self.assertEqual(len(d["files"]["changed"]), 25)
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
        self.assertEqual(src.stat().st_size, DPO_SIZE)

    def test_archive_moved_v152_artifacts(self):
        for name in ("QUALITY_AUDIT_v1.5.3.md", "REWRITE_DRIFT_AUDIT_v1.5.3.md", "release_diff_v1.5.3.md", "release_diff_v1.5.3.json",
                     "QUALITY_AUDIT_v1.5.2.md", "release_diff_v1.5.2.md", "release_diff_v1.5.2.json"):
            self.assertTrue((EVAL / "archive" / name).exists(), name)
            self.assertFalse((EVAL / name).exists(), name)
        self.assertTrue(AUDIT_MD.exists())
        self.assertTrue(DRIFT_MD.exists())
        arc = (EVAL / "archive" / "README.md").read_text(encoding="utf-8")
        for needle in ("QUALITY_AUDIT_v1.5.3.md", "REWRITE_DRIFT_AUDIT_v1.5.3.md", "release_diff_v1.5.3.md",
                       "QUALITY_AUDIT_v1.5.2.md", "release_diff_v1.5.2.md"):
            self.assertIn(needle, arc, needle)

    def test_audit_and_drift_reports_v153(self):
        text = AUDIT_MD.read_text(encoding="utf-8")
        for needle in (
            "v1.5.2 → v1.5.3",
            "20,208", "20,476",
            "268", "lh0011", "lh0015", "em0001_urgent", "adv0026",
            "848", "43", "822", "26",
            "92.15", "80.27", "21.92", "11.84",
            "1875e80b", "MATCH: True", "quality_trajectory.svg", "25개 변경",
        ):
            self.assertIn(needle, text, needle)
        drift = DRIFT_MD.read_text(encoding="utf-8")
        for needle in ("848", "833", "822", "26", "43", "p0093_elder_grandma", "p0091_market_merchant",
                       "p0085_boss_oldschool", "p0101_developer_slang", "Jaccard < 0.12"):
            self.assertIn(needle, drift, needle)

    def test_workflow_and_benchmark_untouched(self):
        diff = subprocess.run(
            ["git", "diff", "v1.5.2", "--", ".github/workflows/validate.yml", "eval/BENCHMARK.md"],
            cwd=str(ROOT), capture_output=True, text=True, check=False,
        )
        if diff.returncode != 0:
            self.skipTest("v1.5.2 tag not available in this checkout")
        self.assertEqual(diff.stdout.strip(), "")


# ---------------------------------------------------------------------------
# 4. 차트
# ---------------------------------------------------------------------------
class ChartsV153Tests(unittest.TestCase):
    def test_four_svgs_exist_and_parse(self):
        for name in CHARTS:
            path = ROOT / "docs" / "assets" / name
            self.assertTrue(path.exists(), name)
            ET.parse(path)
            text = path.read_text(encoding="utf-8")
            self.assertIn("<svg", text)
            self.assertLess(len(text.encode("utf-8")), 60_000)

    def test_generator_check_matches(self):
        with redirect_stdout(sys.stdout):
            rc = GC.main(["--check"])
        self.assertEqual(rc, 0)

    def test_trajectory_has_v153(self):
        text = (ROOT / "docs" / "assets" / "quality_trajectory.svg").read_text(encoding="utf-8")
        self.assertIn("v1.5.3", text)
        self.assertIn("v1.3.2 → v1.6.0", text)
        self.assertIn(f"{GC.TESTS_V152:,}", text)

    def test_readmes_embed_all_charts(self):
        for rel in ("README.md", "README.en.md", "dataset_card/README.md"):
            text = (ROOT / rel).read_text(encoding="utf-8")
            for name in CHARTS:
                self.assertIn(f"docs/assets/{name}", text, (rel, name))


# ---------------------------------------------------------------------------
# 5. 문서·버전
# ---------------------------------------------------------------------------
class ReleaseV153Tests(unittest.TestCase):
    def test_version_bumped_to_1_5_3_everywhere(self):
        citation = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
        self.assertIn("version: 1.6.0", citation)
        self.assertIn("date-released: 2026-12-30", citation)
        self.assertIn("v1.5.3 is", citation)
        self.assertIn('version = "1.6.0"', (ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        import ko_maltu
        self.assertEqual(ko_maltu.__version__, "1.6.0")
        import export_game_prompts as GP
        self.assertEqual(GP.DATA_VERSION, "v1.6.0")
        sample = json.loads((ROOT / "examples" / "game_prompts_sample.json").read_text(encoding="utf-8"))
        self.assertEqual(sample["data_version"], "v1.6.0")
        self.assertEqual(sample["prompt_count"], 12)
        regenerated = GP.generate_presets(
            split="all", sheet_ids=GP.SAMPLE_SHEET_IDS.split(","), examples_count=4, seed=42
        )
        self.assertEqual(sample, regenerated)

    def test_readme_and_english_readme(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for needle in (
            "v1.5.3",
            "version-v1.6.0-blue",
            "## 현재 규모 (v1.6.0)",
            "golden_108_v1.5.1.jsonl",
            "human: 108 / synthetic_edited: 10,758",
            "QUALITY_AUDIT_v1.5.3.md",
            "REWRITE_DRIFT_AUDIT_v1.5.3.md",
            "release_diff_v1.5.3.md",
            DPO_SHA256,
            "dpo_train_balanced.part1.jsonl",
            "scripts/generate_charts.py",
            "migrate_v1_5_3.py",
            "고유 20,476종",
        ):
            self.assertIn(needle, readme, needle)
        en = (ROOT / "README.en.md").read_text(encoding="utf-8")
        for needle in (
            "v1.5.3",
            "version-v1.6.0-blue",
            "## Current stats (v1.6.0)",
            "human: 108 / synthetic_edited: 10,758",
            DPO_SHA256,
            "golden_108_v1.5.1.jsonl",
            "REWRITE_DRIFT_AUDIT_v1.5.3.md",
        ):
            self.assertIn(needle, en, needle)
        card = (ROOT / "dataset_card" / "README.md").read_text(encoding="utf-8")
        self.assertIn("v1.5.3", card)
        self.assertIn("golden_108_v1.5.1.jsonl", card)
        self.assertIn(DIST.joinpath("dpo_train_balanced.jsonl").name, card)
        self.assertIn("docs/assets/quality_trajectory.svg", card)

    def test_changelog_head_and_v153_section(self):
        changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        headings = [ln for ln in changelog.splitlines() if ln.startswith("## ")]
        self.assertTrue(headings[0].startswith("## v1.6.0"), headings[0])
        self.assertEqual(changelog.count("## v1.6.0 "), 1)
        self.assertEqual(changelog.count("## v1.5.2 "), 1)
        self.assertIn("최신 데이터 버전: **v1.6.0**", changelog)
        self.assertIn("human: 108 / synthetic_edited: 10,758", changelog)
        for needle in ("migrate_v1_5_3.py", "REWRITE_DRIFT_AUDIT_v1.5.3.md", "generate_charts.py", "268", "43건"):
            self.assertIn(needle, changelog, needle)

    def test_docs_updated(self):
        dr = (ROOT / "docs" / "DATA_REFERENCE.md").read_text(encoding="utf-8")
        self.assertIn("v1.5.3", dr)
        self.assertIn("QUALITY_AUDIT_v1.5.3.md", dr)
        tools = (ROOT / "docs" / "TOOLS.md").read_text(encoding="utf-8")
        for needle in ("generate_charts.py", "build_human_golden_regression.py", "migrate_v1_5_3.py", "92.22"):
            self.assertIn(needle, tools, needle)
        ex = (ROOT / "examples" / "README.md").read_text(encoding="utf-8")
        self.assertIn("data_version: v1.6.0", ex)
        nb = (ROOT / "examples" / "quickstart_colab.ipynb").read_text(encoding="utf-8")
        self.assertIn(DPO_SHA256, nb)
        self.assertIn("v1.6.0", nb)


if __name__ == "__main__":
    unittest.main()
