# ko-maltu-db — Korean Everyday Speech Style Parallel Dataset

[한국어](README.md) | **English**

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/haideloong-cyber/ko-maltu-db/blob/main/examples/quickstart_colab.ipynb)
![Validate Dataset](https://github.com/haideloong-cyber/ko-maltu-db/actions/workflows/validate.yml/badge.svg)
![version](https://img.shields.io/badge/version-v1.6.1-blue)
![license](https://img.shields.io/badge/data-CC--BY--4.0-green)
![code](https://img.shields.io/badge/code-MIT-blue)
[![Hugging Face](https://img.shields.io/badge/%F0%9F%A4%97-Hugging%20Face-yellow)](https://huggingface.co/datasets/haideloong-cyber/ko-maltu-db)

## What is `ko-maltu-db`?

`ko-maltu-db` is an open dataset of **natural, translationese-free everyday Korean speech**, built for LLM fine-tuning, chatbots, games, and creative tools. It pairs the **same intent across 36 speaking styles** side by side (`group_id`), adds intent-to-utterance generation, multi-turn conversations with shifting style/emotion/tension, and 100 structured character sheets that make rule-based evaluation and prompt injection possible.

- **GitHub**: <https://github.com/haideloong-cyber/ko-maltu-db>
- **Hugging Face**: <https://huggingface.co/datasets/haideloong-cyber/ko-maltu-db>
- **License**: data & docs **CC-BY-4.0**, code & schema **MIT** (commercial use allowed with attribution)

## Showcase — 36 styles, Before → After

![36 styles Before → After](docs/assets/style_before_after_showcase.gif)

Every pair is verbatim from the human-reviewed `provenance: "human"` golden set (108 records): see [docs/SHOWCASE.md](docs/SHOWCASE.md) for all 36 styles and [docs/assets/style_gallery_36.png](docs/assets/style_gallery_36.png) for the full poster.

## One-click skill ZIP — 100 sheets

- **Claude · ChatGPT · Cursor**: [`ko-maltu-db-skills-v1.6.1.zip`](https://github.com/haideloong-cyber/ko-maltu-db/releases/download/v1.6.1/ko-maltu-db-skills-v1.6.1.zip) — 100 character-sheet prompt cards + 36 style rules + human-reviewed few-shots, ready in one minute (install guide in the bundle `README.md`).
- Rebuild: `python3 scripts/build_skill_bundle.py` · showcase: `python3 scripts/build_showcase.py`

> **v1.6.1** is a data-unchanged showcase & skill-bundle release — ① 36-style Before → After showcase ([docs/SHOWCASE.md](docs/SHOWCASE.md)): 12-style animated GIF + 36-style gallery PNG, ② 100-sheet one-click skill ZIP (`dist/skills/ko-maltu-db-skills-v1.6.1.zip`): Claude `SKILL.md`·`CLAUDE.md`·100 sheet cards, ChatGPT `INSTRUCTIONS.md`·100-sheet pack, Cursor `.cursorrules`·`.mdc`, `index.json` (100 sheets × 36 styles), ③ `scripts/build_showcase.py` and `scripts/build_skill_bundle.py` (deterministic, `--check`). Records 10,866 · JSONL 39 · 100 sheets · `human: 108 / synthetic_edited: 10,758` · SFT/DPO/HF unchanged.

## Current stats (v1.6.1)

| Item | Value |
| --- | ---: |
| Total records | **10,866** |
| Data JSONL files | **39** (`data/`, plus 2 character-sheet files under `data/sheets/`) |
| Speaking styles | **36** (18 everyday + 12 character/regional dialect + 6 concept characters) |
| Domains / situations | **16** domains · **299** situations (Track A) |
| Character sheets | **100** (`data/sheets/`: train 80 `cs001`–`cs080` / eval_unseen 20 `cs081`–`cs100`) |
| Provenance | `human` **108 (1.0%)** (36 styles × 3: 94 approved as-is + 14 human-edited) · `synthetic_edited` **10,758 (99.0%)** — **human golden review completed: 108 human-reviewed golden records across all 36 styles!** |
| SFT samples (`sft_openai.jsonl`) | **10,640** (sheet-injected: train **8,802** / eval_unseen **1,838**) |
| DPO preference pairs | **28,605** (sheet violations **8,581 = 30.00%**; train 23,694 / eval_unseen 4,911) |
| Blind evaluation set | **60** items (`eval/unseen_60_rubric.jsonl`, 20 unseen sheets × 3 situations) |
| Checksums | `data/SHA256SUMS` — 41 files (39 data + 2 sheet files) |
| Golden regression snapshot (v1.5.1) | `data/human_regression/golden_108_v1.5.1.jsonl` — 108 human-reviewed records (36 styles × 3), cross-checked 108/108 against the main dataset |

> **v1.6.0** is a Cycle 9 audit release: ① DPO rejected first-char top-1 **`어` 574 (2.42%) → `저` 424 (1.79%)** and first-word top-1 **`내일` 220 (0.93%) → `제가` 184 (0.78%)** — `_HEAVY_FIRST_CHARS` grew from {이,오,아,안,그} to +{어,주,다,내,우} and `_ENDING_PREPEND_EXTRAS_160` spreads ending-mismatch prepends (unique first chars 425 → **438**, unique first words 2,506 → **2,552**); ② `taboo_word` **situation-aware fallback 697 (35.6%) → 1,396 pairs (71.2%)** — gate 2/5 → **4/5**, 15 scene pools 18 → **31–58 clauses each (619 total)**, fallback distinct sentences 761 → **1,130**, max repetition 13 → **6**, 78/78 eligible train sheets, magic/dragon pools 123 → **135** each and gwoin templates 24/16 → **44/30**; ③ **avoid first-word top-1 `약속` 163 (0.80%) → `업무` 127 (0.62%)**, **first-char top-1 `지`·`회` 342 (1.67%) → `이` 279 (1.36%)**, unique first words 2,176 → **2,232**, unique first chars 409 → **421** (+12) (`OPENING_RULES_160`, 54 rules); 20,476/20,476 unique kept, 0.9+ 3 pairs (max 0.987), 14-char tail max 36. Record count 10,866 · data JSONL 39 · 100 character sheets · `human: 108 / synthetic_edited: 10,758` unchanged (human 108 `text` untouched); SFT/DPO/HF (including `dpo_train_balanced.part1~3.jsonl`) rebuilt (SHA256 `f4a5effb…`). See [CHANGELOG.md](CHANGELOG.md) · [eval/QUALITY_AUDIT_v1.6.0.md](eval/QUALITY_AUDIT_v1.6.0.md) · [eval/release_diff_v1.6.0.md](eval/release_diff_v1.6.0.md).

### Charts (`docs/assets/`, pure SVG)

![Style distribution](docs/assets/style_distribution.svg)

![Track × channel matrix](docs/assets/channel_track_matrix.svg)

![Provenance coverage](docs/assets/provenance_coverage.svg)

![Quality trajectory v1.3.2 → v1.6.1](docs/assets/quality_trajectory.svg)

Generated with `python3 scripts/generate_charts.py` (standard library only, `--check` supported).

> **Honest provenance**: **human golden review completed: 108 human-reviewed golden records across all 36 styles!** A human reviewer (`human_kimjaehyeon`) checked all 108 candidates in `eval/human_golden_candidates_styles_108.csv` (36 styles × 3 = 108: 94 approved as-is + 14 human-edited; the 30-row `eval/human_golden_quick30.csv` is 30/30 approved). Those 108 records now carry `provenance: "human"` + `reviewed_by_native: true`; the remaining 10,758 records (and all 100 character sheets) stay honestly tagged `provenance: "synthetic_edited"` (**human: 108 / synthetic_edited: 10,758**). Only rows explicitly approved in the sheets are promoted via `scripts/apply_human_golden.py`.

### Track overview

| Track | Folder (files) | What it is | Records |
| --- | --- | --- | ---: |
| **A · Rewrite** | `data/seed/`, `data/personas/` (15) | Same `group_id` intent rewritten into parallel styles | **5,000** |
| **B · Generative** | `data/generative/` (15) | `situation` + `intent` → utterance, with `tension` | **4,600** |
| **C · Multi-turn** | `data/multiturn/` (7) | 2–4 turn dialogues, per-turn `style`·`emotion`·`tension` · `style_shift` 1,011/1,040 (97.2%) | **1,040 dialogues / 3,312 turns** |
| **D · Long horizon** | `data/multiturn/long_horizon_v11.jsonl` | 8–12 turn scenarios with `affection`·`stage` progression | **26 dialogues / 240 turns** |
| **E · Emotion matrix** | `data/emotion_matrix/emotion_matrix_v11.jsonl` | 20 (style, intent) groups × 5 emotions | **100** |
| **F · Adversarial input** | `data/adversarial/noise_oof_defense_v11.jsonl` | 20 sheets × 5 noise types (`typo`·`slang`·`code_mix`·`out_of_world`·`persona_break`) | **100** |
| **Total** | **39 JSONL** | 36 styles · 16 domains · 299 situations | **10,866** |

Each record also carries hard-negative `avoid_examples` (translationese / awkward counter-examples) for few-shot negative anchors and DPO `rejected` pairs.

## Quickstart

### 1) Colab (one click)

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/haideloong-cyber/ko-maltu-db/blob/main/examples/quickstart_colab.ipynb) — [`examples/quickstart_colab.ipynb`](examples/quickstart_colab.ipynb) walks through ① HF download → ② merging `dpo_train_balanced.part1~3.jsonl` with SHA256 verification → ③ stats, style distribution and samples → ④ `scripts/eval_sheet.py` rule-scoring demo → ⑤ (optional) `Qwen/Qwen2.5-7B-Instruct` LoRA SFT. Steps ①–④ run on CPU; ⑤ needs a GPU.

### 2) Hugging Face `datasets`

```python
from datasets import load_dataset

ds = load_dataset("haideloong-cyber/ko-maltu-db")                 # default · ko_maltu_db.jsonl (5,000)
gen = load_dataset("haideloong-cyber/ko-maltu-db", "generative")  # native_ko_v1.jsonl (4,600)
mt = load_dataset("haideloong-cyber/ko-maltu-db", "multiturn")    # conversations_v1.jsonl (1,040)
sft = load_dataset("haideloong-cyber/ko-maltu-db", "sft_openai")  # sft_openai.jsonl (10,640)
```

The dataset card defines **16 configs** (tracks, character sheets, SFT/DPO exports, `unseen_60_rubric`).

### 3) Clone & run locally (standard library only)

```bash
git clone https://github.com/haideloong-cyber/ko-maltu-db.git && cd ko-maltu-db
python3 scripts/validate.py                       # schema, duplicates, forbidden translationese, ... (stdlib only)
sha256sum -c data/SHA256SUMS                      # 41/41 OK
python3 -m ko_maltu list-styles                   # 36 styles + character sheets
python3 -m ko_maltu prompt casual_friend --emotion playful --k 3   # ready-to-paste system prompt
python3 examples/python_style_prompt.py --style polite_warm --dry-run   # OpenAI-compatible payload (no API key)
```

```python
from ko_maltu import get_prompt_bundle, get_fewshot_examples, get_stats

bundle = get_prompt_bundle("casual_friend", emotion="playful", k=3)  # or a sheet ID like "cs005"
print(bundle["system_prompt"])
stats = get_stats()
```

### 4) DPO `dpo_train_balanced` split files (v1.4.4, refreshed in v1.6.0)

The HF web uploader cannot take the 35.0 MiB single file (`dpo_train_balanced.jsonl`, 23,694 pairs), so the same bytes are published as **lossless line-boundary parts**: `dpo_train_balanced.part1.jsonl` (8,068 rows) · `part2.jsonl` (7,956 rows) · `part3.jsonl` (7,670 rows). Merge them in order:

```bash
cat dpo_train_balanced.part*.jsonl > dpo_train_balanced.jsonl
sha256sum dpo_train_balanced.jsonl
# f4a5effbf3ccfdec704caec9ae7144962d84d7afb2af062ee5364f8b3fe2e291  (identical to dist/dpo_train_balanced.jsonl)
```

To split or verify locally: `python3 scripts/split_jsonl.py dist/dpo_train_balanced.jsonl` and `python3 scripts/split_jsonl.py --verify dist/dpo_train_balanced.jsonl dist/dpo_train_balanced.part*.jsonl`.

### 5) Game · LLM integration in 10 lines

```bash
python3 examples/python_style_prompt.py --style boss_oldschool --user "또 늦었네?" --dry-run
OPENAI_API_KEY=sk-... python3 examples/python_style_prompt.py --style polite_warm --send
```

See [`examples/README.md`](examples/README.md) and [`examples/game_prompts_sample.json`](examples/game_prompts_sample.json) (12 ready-to-drop system prompts, 4 few-shot lines each).

## Evaluation

- **Tier 1 rule scoring** — `scripts/eval_sheet.py` checks taboo words, modern slang, allowed/forbidden endings, addressing rules, and max sentence length against character sheets (`--self-test`, `--predictions preds.jsonl`).
- **Tier 2 blind judging** — [`eval/RUBRIC.md`](eval/RUBRIC.md); prediction format in [`eval/PREDICTIONS_FORMAT.md`](eval/PREDICTIONS_FORMAT.md).
- **Baseline scores** — [`eval/BENCHMARK.md`](eval/BENCHMARK.md) is a reproducible template and its 4B–8B model scores are **TBD (not run)** because this project has no GPU; no scores are invented. `eval/run_baseline.py` fills the table on a GPU machine.
- **Leakage audit** — [`eval/LEAKAGE_REPORT.md`](eval/LEAKAGE_REPORT.md) at threshold 0.92: 0 sheet train/eval pairs, 7 flagged SFT pairs (all intended parallel variants, max similarity 0.9630).
- **Quality audits** — latest [`eval/QUALITY_AUDIT_v1.6.0.md`](eval/QUALITY_AUDIT_v1.6.0.md) (+ [`eval/audit_v1_6_0_summary.json`](eval/audit_v1_6_0_summary.json)); earlier versions (v1.3.2–v1.5.9 incl. [`eval/archive/QUALITY_AUDIT_v1.5.9.md`](eval/archive/QUALITY_AUDIT_v1.5.9.md), [`eval/archive/QUALITY_AUDIT_v1.5.8.md`](eval/archive/QUALITY_AUDIT_v1.5.8.md); [`eval/archive/QUALITY_AUDIT_v1.5.7.md`](eval/archive/QUALITY_AUDIT_v1.5.7.md), [`eval/archive/QUALITY_AUDIT_v1.5.6.md`](eval/archive/QUALITY_AUDIT_v1.5.6.md) · [`eval/archive/QUALITY_AUDIT_v1.5.5.md`](eval/archive/QUALITY_AUDIT_v1.5.5.md) · [`eval/archive/release_diff_v1.5.5.md`](eval/archive/release_diff_v1.5.5.md) · [`eval/archive/QUALITY_AUDIT_v1.5.4.md`](eval/archive/QUALITY_AUDIT_v1.5.4.md) · [`eval/archive/QUALITY_AUDIT_v1.5.3.md`](eval/archive/QUALITY_AUDIT_v1.5.3.md) · [`eval/archive/REWRITE_DRIFT_AUDIT_v1.5.3.md`](eval/archive/REWRITE_DRIFT_AUDIT_v1.5.3.md) · [`eval/archive/release_diff_v1.5.4.md`](eval/archive/release_diff_v1.5.4.md) · [`eval/archive/release_diff_v1.5.3.md`](eval/archive/release_diff_v1.5.3.md)) and release diffs (v1.0.0–v1.5.5) live in [`eval/archive/`](eval/archive/README.md).
- **Human golden review** — [`eval/HUMAN_GOLDEN_GUIDE.md`](eval/HUMAN_GOLDEN_GUIDE.md): **108/108 gold records across all 36 styles reviewed** (94 approved as-is + 14 edited; `provenance: human`, `reviewed_by_native: true`); regression pairs for real failure cases in [`eval/HUMAN_REGRESSION_GUIDE.md`](eval/HUMAN_REGRESSION_GUIDE.md) (currently 0 rows).

## Repository layout

```text
ko-maltu-db/
├─ README.md / README.en.md      # Korean / English overview
├─ CHANGELOG.md · CITATION.cff · CONTRIBUTING.md · taxonomy.md · LICENSE
├─ data/                         # 39 data JSONL + sheets/ (100 character sheets) + SHA256SUMS
├─ schema/                       # 8 JSON Schemas
├─ scripts/                      # validate · stats · export_sft/dpo/hf · eval_* · audit_leakage · split_jsonl · migrate_v*
├─ ko_maltu/                     # stdlib-only Python wrapper + CLI
├─ eval/                         # RUBRIC · BENCHMARK(TBD) · LEAKAGE_REPORT · QUALITY_AUDIT_v1.6.0 · audit_v1_6_0_summary · human_golden_* · archive/
├─ examples/                     # quickstart_colab.ipynb · python_style_prompt.py · game_prompts_sample.json · README.md
├─ dataset_card/README.md        # Hugging Face Dataset Card (16 configs)
├─ docs/                         # DATA_REFERENCE.md · TOOLS.md
└─ tests/                        # unittest suite (866 tests)
```

More detail: [`docs/DATA_REFERENCE.md`](docs/DATA_REFERENCE.md) · [`docs/TOOLS.md`](docs/TOOLS.md) · [`CHANGELOG.md`](CHANGELOG.md) · [Korean README](README.md).

## License & citation

- **Data** (`data/`, merged JSONL/Parquet): [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/)
- **Docs** (`*.md` including `README.md`, `CHANGELOG.md`, `docs/`, `dataset_card/`): CC-BY-4.0
- **Code & schema** (`scripts/`, `schema/`, `ko_maltu/`, `tests/`): MIT License

```bibtex
@dataset{ko_maltu_db_2026,
  author  = {Kim, Jaehyeon (haideloong-cyber) and ko-maltu-db contributors},
  title   = {ko-maltu-db: Korean Everyday Speech Style Parallel Dataset},
  year    = {2026},
  version = {v1.6.1},
  license = {CC-BY-4.0},
  url     = {https://github.com/haideloong-cyber/ko-maltu-db}
}
```

Citation metadata: [`CITATION.cff`](CITATION.cff) (CFF 1.2.0).
