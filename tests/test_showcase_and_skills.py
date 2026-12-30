# -*- coding: utf-8 -*-
"""v1.6.1 테스트 — 36개 말투 Before → After 쇼케이스(GIF·갤러리 PNG·SHOWCASE.md) · 100시트 원클릭 스킬 ZIP.

검증 항목
1. 쇼케이스 데이터: `provenance: "human"` 리라이트 36건(36개 말투 × 1건)이 데이터 원문과 일치
2. docs/SHOWCASE.md: 36개 말투 전수 표 · 실측 지표 · 정직한 한계(TBD) · 상대 링크 해석
3. docs/assets/style_before_after_showcase.gif · style_gallery_36.png: 시그니처·해상도·프레임·용량(GitHub README 경량)
4. `scripts/build_showcase.py --check`(Pillow·한글 폰트가 있을 때만) · `--md-only` 일치
5. `scripts/build_skill_bundle.py`: 결정적 ZIP(고정 타임스탬프) · 필수 파일(Claude/ChatGPT/Cursor) ·
   100장 시트 카드 누락 0 · index.json 100시트 × 36말투 · README 설치 안내 3종
6. README.md / README.en.md 상단 쇼케이스·스킬 ZIP 안내 · 데이터 불변식(10,866건 등) 유지
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
DOCS = ROOT / "docs"
ASSETS = DOCS / "assets"
SCRIPTS = ROOT / "scripts"
GIF = ASSETS / "style_before_after_showcase.gif"
GALLERY = ASSETS / "style_gallery_36.png"
SHOWCASE = DOCS / "SHOWCASE.md"
ZIP_NAME = "ko-maltu-db-skills-v1.6.1.zip"
DIST_ZIP = ROOT / "dist" / "skills" / ZIP_NAME
ZIP_URL = "https://github.com/haideloong-cyber/ko-maltu-db/releases/download/v1.6.1/ko-maltu-db-skills-v1.6.1.zip"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(ROOT))

import build_showcase as BS  # noqa: E402
import build_skill_bundle as SK  # noqa: E402

STYLES_36 = [s for s, _, _ in BS.STYLE_ORDER]
REQUIRED_ZIP_FILES = [
    "README.md",
    "index.json",
    "claude/SKILL.md",
    "claude/CLAUDE.md",
    "chatgpt/INSTRUCTIONS.md",
    "chatgpt/ko_maltu_100_sheets.md",
    "chatgpt/ko_maltu_100_sheets.json",
    "cursor/.cursorrules",
    "cursor/.cursor/rules/ko-maltu-style.mdc",
    "styles/36_styles.md",
    "styles/36_styles.json",
]


def _pil_and_font_available() -> bool:
    try:
        import PIL  # noqa: F401
        BS._find_font("NotoSansCJKkr-Regular.ttf")
        return True
    except BaseException:
        return False


def _load_human_pairs() -> list[dict]:
    return BS.load_showcase_pairs(DATA)


class TestShowcaseData(unittest.TestCase):
    def test_pairs_are_36_human_rewrites_one_per_style(self):
        pairs = _load_human_pairs()
        self.assertEqual(len(pairs), 36)
        self.assertEqual([p["style"] for p in pairs], STYLES_36)
        self.assertEqual(len({p["style"] for p in pairs}), 36)
        self.assertEqual(len({p["id"] for p in pairs}), 36)
        # 데이터 원문과 1:1 일치하고 provenance는 human
        by_id = {}
        for path in sorted(DATA.rglob("*.jsonl")):
            rel = path.relative_to(DATA).parts
            if rel and rel[0] in ("sheets", "human_regression"):
                continue
            with path.open(encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        rec = json.loads(line)
                        if rec.get("id") in {p["id"] for p in pairs}:
                            by_id[rec["id"]] = rec
        for p in pairs:
            rec = by_id[p["id"]]
            self.assertEqual(rec.get("provenance"), "human", p["id"])
            self.assertEqual(rec.get("base_text"), p["before"], p["id"])
            self.assertEqual(rec.get("text"), p["after"], p["id"])
            self.assertNotEqual(p["before"], p["after"], p["id"])


class TestShowcaseMarkdown(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pairs = _load_human_pairs()
        cls.md = SHOWCASE.read_text(encoding="utf-8")

    def test_table_contains_all_36_styles_verbatim(self):
        rows = [ln for ln in self.md.splitlines() if ln.startswith("| ") and ln.count("|") >= 7]
        table_rows = [ln for ln in rows if re.match(r"^\|\s*\d+\s*\|", ln)]
        self.assertEqual(len(table_rows), 36)
        for p in self.pairs:
            self.assertIn(f"`{p['style']}`", self.md, p["style"])
            self.assertIn(p["before"], self.md, p["style"])
            self.assertIn(p["after"], self.md, p["style"])
            self.assertIn(p["ko_name"], self.md, p["style"])
        for style in STYLES_36:
            self.assertIn(f"| `{style}` |", self.md, style)

    def test_md_matches_generator(self):
        expected = BS.render_showcase_md(self.pairs)
        self.assertEqual(self.md, expected)

    def test_verified_metrics_and_honest_limits(self):
        for needle in (
            "10,866", "39", "100종", "108건", "36종", "28,605", "20,476",
            "100.0%", "268 → 0", "v1.4.2", "TBD", "미실행", "GPU",
            "eval/BENCHMARK.md", "CC-BY-4.0",
        ):
            self.assertIn(needle, self.md, needle)
        # 거짓 모델 점수 금지: TBD가 아닌 실측 점수 표기를 넣지 않는다
        self.assertNotIn("0-shot accuracy", self.md)
        self.assertIn("추정치 없이 TBD", self.md)

    def test_relative_links_resolve(self):
        for target in re.findall(r"\]\(([^)]+)\)", self.md):
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            path = (SHOWCASE.parent / target.split("#", 1)[0]).resolve()
            self.assertTrue(path.exists(), f"broken link {target}")
            self.assertTrue(str(path).startswith(str(ROOT.resolve())), f"link escapes repo {target}")
        self.assertIn("assets/style_before_after_showcase.gif", self.md)
        self.assertIn("assets/style_gallery_36.png", self.md)


class TestShowcaseImages(unittest.TestCase):
    def test_gif_header_frames_and_size(self):
        self.assertTrue(GIF.exists())
        raw = GIF.read_bytes()
        self.assertEqual(raw[:6], b"GIF89a")
        w, h = struct.unpack("<HH", raw[6:10])
        self.assertEqual((w, h), (1000, 600))
        self.assertLess(len(raw), 4 * 1024 * 1024, "GIF는 GitHub README에 가볍도록 4MB 이하")
        self.assertGreater(len(raw), 50_000)
        # 프레임(이미지 디스크립터 0x2C) 개수 = 대표 12말투 × (BEFORE + 페이드 4단계) = 60
        # stdlib만으로는 블록을 정확히 파싱하므로 GIF 구조를 따라가며 센다.
        frames = _count_gif_frames(raw)
        self.assertEqual(frames, 60)
        self.assertEqual(len(BS.GIF_FEATURED), 12)
        self.assertTrue(set(BS.GIF_FEATURED) <= set(STYLES_36))

    def test_gallery_png_header_and_size(self):
        self.assertTrue(GALLERY.exists())
        raw = GALLERY.read_bytes()
        self.assertEqual(raw[:8], b"\x89PNG\r\n\x1a\n")
        # IHDR: width, height는 오프셋 16..24
        w, h = struct.unpack(">II", raw[16:24])
        self.assertEqual(w, 1800)
        self.assertGreater(h, 3000)
        self.assertLess(len(raw), 2 * 1024 * 1024)
        self.assertGreater(len(raw), 100_000)

    def test_build_showcase_check(self):
        # SHOWCASE.md는 Pillow 없이도 결정적 일치
        proc = subprocess.run([sys.executable, str(SCRIPTS / "build_showcase.py"), "--md-only", "--check"],
                              capture_output=True, text=True, cwd=str(ROOT))
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("OK: 1 showcase file(s) match", proc.stdout)
        if not _pil_and_font_available():
            self.skipTest("Pillow/한글 폰트 없음 — 이미지 바이트 --check 생략(저장 산출물은 위 테스트로 검증)")
        proc = subprocess.run([sys.executable, str(SCRIPTS / "build_showcase.py"), "--check"],
                              capture_output=True, text=True, cwd=str(ROOT))
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("OK: 3 showcase file(s) match", proc.stdout)


def _count_gif_frames(raw: bytes) -> int:
    """GIF 블록을 따라가며 이미지 디스크립터(0x2C) 개수를 센다."""
    pos = 6  # header
    w, h, packed, bg, aspect = struct.unpack("<HHBBB", raw[pos:pos + 7])
    pos += 7
    if packed & 0x80:
        pos += 3 * (2 ** ((packed & 0x07) + 1))
    count = 0
    while pos < len(raw):
        b = raw[pos]
        pos += 1
        if b == 0x3B:  # trailer
            break
        if b == 0x21:  # extension
            pos += 1  # label
            while pos < len(raw):
                size = raw[pos]
                pos += 1
                if size == 0:
                    break
                pos += size
        elif b == 0x2C:  # image descriptor
            count += 1
            packed = raw[pos + 8]
            pos += 9
            if packed & 0x80:
                pos += 3 * (2 ** ((packed & 0x07) + 1))
            pos += 1  # LZW min code size
            while pos < len(raw):
                size = raw[pos]
                pos += 1
                if size == 0:
                    break
                pos += size
        else:
            raise AssertionError(f"unexpected GIF block 0x{b:02x} at {pos - 1}")
    return count


class TestSkillBundle(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmpdir = Path(tempfile.mkdtemp(prefix="ko_maltu_skill_"))
        cls.zip_path = cls.tmpdir / ZIP_NAME
        res = SK.build_bundle(cls.zip_path, ROOT)
        cls.res = res
        cls.zf = zipfile.ZipFile(cls.zip_path)
        cls.names = cls.zf.namelist()
        cls.sheets = SK.load_sheets(ROOT)

    @classmethod
    def tearDownClass(cls):
        cls.zf.close()
        shutil.rmtree(cls.tmpdir, ignore_errors=True)

    def test_zip_integrity_and_required_files(self):
        self.assertIsNone(self.zf.testzip())
        self.assertEqual(len(self.names), len(set(self.names)))
        for name in REQUIRED_ZIP_FILES:
            self.assertIn(name, self.names, name)
        self.assertLess(self.res["size"], 2 * 1024 * 1024)
        self.assertGreater(self.res["size"], 100_000)

    def test_100_sheet_cards_present_and_complete(self):
        cards = [n for n in self.names if n.startswith("claude/sheets/") and n.endswith(".md")]
        self.assertEqual(len(cards), 100)
        self.assertEqual(cards, sorted(cards))
        for s in self.sheets:
            name = f"claude/sheets/{s['sheet_id']}.md"
            self.assertIn(name, self.names)
            text = self.zf.read(name).decode("utf-8")
            self.assertIn(s["sheet_id"], text)
            self.assertIn(s["name"], text)
            self.assertIn(s["style"], text)
            self.assertIn(s["sample_line"], text)
            self.assertIn("시스템 프롬프트", text)
            self.assertIn("사람 검수(human) 예시", text)
            for ending in s.get("allowed_endings", []):
                self.assertIn(ending, text, (name, ending))

    def test_index_covers_100_sheets_and_36_styles(self):
        idx = json.loads(self.zf.read("index.json"))
        self.assertEqual(idx["name"], "ko-maltu-db-skills")
        self.assertEqual(idx["bundle_version"], "v1.6.1")
        self.assertEqual(idx["counts"]["sheets"], 100)
        self.assertEqual(idx["counts"]["train"], 80)
        self.assertEqual(idx["counts"]["eval_unseen"], 20)
        self.assertEqual(idx["counts"]["styles"], 36)
        self.assertEqual(idx["counts"]["records"], 10866)
        self.assertEqual(idx["counts"]["human"], 108)
        self.assertEqual(len(idx["sheets"]), 100)
        self.assertEqual([s["sheet_id"] for s in idx["sheets"]], [s["sheet_id"] for s in self.sheets])
        self.assertEqual([s["style"] for s in idx["styles"]], STYLES_36)
        style_ids = [s for st in idx["styles"] for s in st["sheet_ids"]]
        self.assertEqual(sorted(style_ids), sorted(s["sheet_id"] for s in self.sheets))
        for st in idx["styles"]:
            self.assertEqual(st["sheet_count"], len(st["sheet_ids"]))
            self.assertGreater(st["sheet_count"], 0)
            self.assertTrue(st["signature"])
        # styles/36_styles.md · .json도 같은 36개
        styles_json = json.loads(self.zf.read("styles/36_styles.json"))
        self.assertEqual([s["style"] for s in styles_json["styles"]], STYLES_36)
        md = self.zf.read("styles/36_styles.md").decode("utf-8")
        for st in STYLES_36:
            self.assertIn(f"`{st}`", md)

    def test_readme_install_guides_for_three_tools(self):
        readme = self.zf.read("README.md").decode("utf-8")
        for needle in (
            "Claude", "~/.claude/skills/ko-maltu-db", "SKILL.md",
            "ChatGPT", "Instructions", "Knowledge", "ko_maltu_100_sheets.md",
            "Cursor", ".cursorrules", ".cursor/rules/ko-maltu-style.mdc",
            "English (quick start)", "CC-BY-4.0",
        ):
            self.assertIn(needle, readme, needle)
        skill = self.zf.read("claude/SKILL.md").decode("utf-8")
        self.assertTrue(skill.startswith("---\nname: ko-maltu-db\n"))
        self.assertIn("description:", skill.split("---")[1])
        mdc = self.zf.read("cursor/.cursor/rules/ko-maltu-style.mdc").decode("utf-8")
        self.assertTrue(mdc.startswith("---\ndescription:"))
        self.assertIn("alwaysApply: false", mdc)
        gpt = self.zf.read("chatgpt/INSTRUCTIONS.md").decode("utf-8")
        self.assertIn("복사용 Instructions", gpt)
        self.assertIn("ko_maltu_100_sheets.md", gpt)
        pack = json.loads(self.zf.read("chatgpt/ko_maltu_100_sheets.json"))
        self.assertEqual(len(pack["sheets"]), 100)
        self.assertEqual(len(pack["styles"]), 36)
        pack_md = self.zf.read("chatgpt/ko_maltu_100_sheets.md").decode("utf-8")
        for s in self.sheets:
            self.assertIn(s["sheet_id"], pack_md)

    def test_zip_is_deterministic_with_fixed_timestamps(self):
        with zipfile.ZipFile(self.zip_path) as zf:
            for info in zf.infolist():
                self.assertEqual(info.date_time, (2026, 12, 30, 0, 0, 0), info.filename)
        other = self.tmpdir / "again.zip"
        res2 = SK.build_bundle(other, ROOT)
        self.assertEqual(res2["sha256"], self.res["sha256"])
        self.assertEqual(res2["size"], self.res["size"])
        self.assertEqual(hashlib.sha256(other.read_bytes()).hexdigest(), hashlib.sha256(self.zip_path.read_bytes()).hexdigest())

    def test_script_cli_check_and_dist_zip_if_present(self):
        proc = subprocess.run(
            [sys.executable, str(SCRIPTS / "build_skill_bundle.py"), "--out", str(self.zip_path), "--check"],
            capture_output=True, text=True, cwd=str(ROOT),
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("matches", proc.stdout)
        if DIST_ZIP.exists():
            self.assertEqual(DIST_ZIP.read_bytes(), self.zip_path.read_bytes(),
                             "dist/skills ZIP이 스크립트 출력과 다릅니다 — build_skill_bundle.py를 다시 실행하세요")
        else:
            self.skipTest("dist/skills ZIP 없음(CI checkout은 dist 미포함) — 임시 빌드로 검증 완료")


class TestReadmeTopAndInvariants(unittest.TestCase):
    def test_readmes_feature_showcase_and_skill_zip_before_stats(self):
        for fn, marker in (("README.md", "## 현재 규모 (v1.6.1)"), ("README.en.md", "## Current stats (v1.6.1)")):
            text = (ROOT / fn).read_text(encoding="utf-8")
            top = text.split(marker, 1)[0]
            for needle in (
                "assets/style_before_after_showcase.gif",
                "assets/style_gallery_36.png",
                "docs/SHOWCASE.md",
                ZIP_URL,
                "v1.6.1",
            ):
                self.assertIn(needle, top, f"{fn}: {needle}")
            self.assertIn("version-v1.6.1-blue", text)
            self.assertIn(marker, text)
            self.assertLess(top.index("style_before_after_showcase.gif"), len(top))

    def test_data_invariants_unchanged(self):
        self.assertEqual((DATA / "SHA256SUMS").read_text(encoding="utf-8").count("\n"), 41)
        sheets = SK.load_sheets(ROOT)
        self.assertEqual(len(sheets), 100)
        pairs = _load_human_pairs()
        self.assertEqual(len(pairs), 36)
        # eval/BENCHMARK.md는 여전히 TBD(거짓 벤치마크 없음)
        bench = (ROOT / "eval" / "BENCHMARK.md").read_text(encoding="utf-8")
        self.assertIn("TBD", bench)
        self.assertIn("아직 미실행", bench)


if __name__ == "__main__":
    unittest.main()
