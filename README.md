# ko-maltu-db (한국어 사람 말투 병렬 데이터셋)

**한국어** | [English](README.en.md)

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/haideloong-cyber/ko-maltu-db/blob/main/examples/quickstart_colab.ipynb)
![Validate Dataset](https://github.com/haideloong-cyber/ko-maltu-db/actions/workflows/validate.yml/badge.svg)
![version](https://img.shields.io/badge/version-v1.6.1-blue)
![license](https://img.shields.io/badge/data-CC--BY--4.0-green)
![code](https://img.shields.io/badge/code-MIT-blue)
[![Hugging Face](https://img.shields.io/badge/%F0%9F%A4%97-Hugging%20Face-yellow)](https://huggingface.co/datasets/haideloong-cyber/ko-maltu-db)

LLM·챗봇·게임·창작 도구가 **번역투 없는 진짜 한국어 일상 말투**를 학습하고 Few-shot으로 바로 참고할 수 있게 만든 오픈소스 데이터셋입니다.
같은 의도를 36종 말투로 나란히 담은 **리라이트 5,000건**, 상황·의도에서 곧바로 대사를 만드는 **생성형 4,600건**, 감정·긴장에 따라 말투가 흔들리는 **멀티턴 1,040대화(3,312턴)**에 긴 호흡·감정 변주·거친 입력 방어 트랙과 **가상 캐릭터 시트 100종**을 더해 총 **10,866건 · 데이터 JSONL 39개**입니다.
최초로 **36개 전 스타일 108건 사람 검수 골든셋**을 포함합니다 — 108건은 `provenance: "human"`(원문 통과 94건 + 직접 수정 14건, `reviewed_by_native: true`), 나머지 10,758건은 정직하게 `provenance: "synthetic_edited"`로 태깅되어 있습니다(**`human: 108 / synthetic_edited: 10,758`**). 데이터·문서 **CC-BY-4.0**, 코드·스키마 **MIT**로 상업적 이용도 가능합니다.

### 36가지 말투 Before → After — 한눈에 보기

![36가지 말투 Before → After](docs/assets/style_before_after_showcase.gif)

사람이 직접 검수한 `human` 108건 골든셋에서 뽑은 **36개 말투 전부**의 Before(건조한 표준문) → After(말투 적용) 예시입니다. 같은 뜻이 말투에 따라 이렇게 달라집니다 — 전체 표: [docs/SHOWCASE.md](docs/SHOWCASE.md) · 전체 포스터: [docs/assets/style_gallery_36.png](docs/assets/style_gallery_36.png)

### 바로 쓰기 — 100시트 원클릭 스킬 ZIP

- **Claude · ChatGPT · Cursor**: [`ko-maltu-db-skills-v1.6.1.zip`](https://github.com/haideloong-cyber/ko-maltu-db/releases/download/v1.6.1/ko-maltu-db-skills-v1.6.1.zip) — 캐릭터 시트 100종(프롬프트 카드 100장) + 36개 말투 규칙 + 사람 검수 few-shot을 1분 만에 붙이는 번들(압축 255KB · 설치법은 번들 안 `README.md`)
- 다시 만들기: `python3 scripts/build_skill_bundle.py` · 쇼케이스: `python3 scripts/build_showcase.py`

> **v1.6.1**은 **데이터 무변경 쇼케이스 · 스킬 번들 릴리즈**입니다 — ① 36개 말투 Before → After 쇼케이스([docs/SHOWCASE.md](docs/SHOWCASE.md)): 대표 12말투 애니메이션 GIF + 36말투 전체 갤러리 PNG, ② 100시트 원클릭 스킬 ZIP(`dist/skills/ko-maltu-db-skills-v1.6.1.zip`): Claude `SKILL.md`·`CLAUDE.md`·시트 카드 100장 + ChatGPT `INSTRUCTIONS.md`·100시트 팩 + Cursor `.cursorrules`·`.mdc` + `index.json`(100시트 × 36말투), ③ `scripts/build_showcase.py`·`scripts/build_skill_bundle.py`(둘 다 `--check` 결정적). 데이터 10,866건 · JSONL 39개 · 시트 100종 · `human: 108 / synthetic_edited: 10,758` · SFT/DPO/HF 무변경.

> v1.6.0은 **Cycle 9 감사 릴리즈**입니다 — ① DPO `rejected` 첫 글자 top-1 **`어` 574(2.42%)→`저` 424(1.79%)** · 첫 어절 top-1 **`내일` 220(0.93%)→`제가` 184(0.78%)** · 고유 첫 글자 425→**438** · 고유 첫 어절 2,506→**2,552** · `_HEAVY_FIRST_CHARS` +{어,주,다,내,우} · `_ENDING_PREPEND_EXTRAS_160`(§1), ② `taboo_word` **상황 인지 fallback 697(35.6%)→1,396쌍(71.2%)** · 장면 지점 2/5→**4/5** · 15장면 문장 252→**619종**(장면별 31~58종) · fallback 문장 **761→1,130종** · 최대 반복 **13→6** · 상황 인지 문장 807종 · 적격 시트 **78/78** · `마법`·`드래곤` 풀 123→**135종** · `과인` 44+30종(§2), ③ `avoid_examples` 첫 어절 top-1 **`약속` 163(0.80%)→`업무` 127(0.62%)** · 첫 글자 top-1 **`지`·`회` 342(1.67%)→`이` 279(1.36%)** · 고유 첫 어절 2,176→**2,232** · 고유 첫 글자 409→**421**(신규 12자) · `OPENING_RULES_160` 54규칙(§3). 레코드 10,866건·JSONL 39개·캐릭터 시트 100종·`human: 108 / synthetic_edited: 10,758` 그대로(human 108건 `text` 무수정), SFT·DPO·HF(`dpo_train_balanced.part1~3.jsonl` 포함) 재빌드(SHA256 `f4a5effb…`). 자세한 변경 기록은 [CHANGELOG.md](CHANGELOG.md) · [eval/QUALITY_AUDIT_v1.6.0.md](eval/QUALITY_AUDIT_v1.6.0.md) · [eval/release_diff_v1.6.0.md](eval/release_diff_v1.6.0.md).

## 현재 규모 (v1.6.1)

| 트랙 | 폴더 | 내용 | 건수 |
| --- | --- | --- | ---: |
| **A · 리라이트** (`rewrite`) | `data/seed/`, `data/personas/` (15개 파일) | 같은 `group_id` 의도를 말투별 병렬 변환 · 299개 상황 | **5,000건** |
| **B · 생성형** (`generative`) | `data/generative/` (15개 파일) | `situation`+`intent` → 대사 · 36종 말투 · 16개 도메인 | **4,600건** |
| **C · 멀티턴** (`multiturn`) | `data/multiturn/` (7개 파일) | 2~4턴 대화 · 턴별 `style`·`emotion`·`tension` | **1,040대화 / 3,312턴** |
| **D · 긴 호흡** (`long_horizon`) | `data/multiturn/long_horizon_v11.jsonl` | 8~12턴 시나리오 · `affection`·`stage`·`tension` 진행 | **26대화 / 240턴** |
| **E · 감정 변주** (`emotion_matrix`) | `data/emotion_matrix/emotion_matrix_v11.jsonl` | 20개 (style, intent) 그룹 × 5감정 | **100건** |
| **F · 거친 입력 방어** (`adversarial`) | `data/adversarial/noise_oof_defense_v11.jsonl` | 20시트 × 5공격 유형(`typo`·`slang`·`code_mix`·`out_of_world`·`persona_break`) | **100건** |
| **합계** | 데이터 JSONL **39개** | 36종 말투 · 16개 도메인 · 299개 상황 | **10,866건** |
| **캐릭터 시트** | `data/sheets/` (2개 파일) | train 80 (`cs001`~`cs080`) / eval_unseen 20 (`cs081`~`cs100`) | **100종** |

| 파생 산출물 | 규모 |
| --- | --- |
| SFT 기본 변환 (`export_sft.py`, 3트랙 rewrite+generative+multiturn) | **10,640 샘플** (트랙 D·E·F 226건 제외) |
| 시트 주입 SFT (`--with-sheet`) | train **8,802** / eval_unseen **1,838** (합 10,640) |
| DPO 선호도 페어 (`export_dpo.py`) | **28,605페어** · 시트 위반 **8,581(30.00%)** · train 23,694 / eval_unseen 4,911 · stage1 16,586 / stage2 7,108 |
| 블라인드 평가셋 (`eval/unseen_60_rubric.jsonl`) | **60문항** (`eval_unseen` 20시트 × 3상황) |
| 누수 감사 (임계치 `0.92`, `eval/LEAKAGE_REPORT.md`) | 시트 80/20 **0쌍** · SFT 재구성 **7쌍**(의도된 병렬 변이 7 · 템플릿 준중복 0, 최고 0.9630) |
| Hugging Face `configs` | **16종** (HF 루트 JSONL 16개와 1:1, `dataset_card/README.md`) |

- 멀티턴 **`style_shift: true` 1,011/1,040 (97.2%)** · 턴별 `tension` 4단계 · 트랙 D는 26개 대화 모두 호감도 상승 아크
- `provenance`: `human` **108** (1.0% · rewrite 36 + generative 72, 36개 전 스타일 × 3건) · `synthetic_edited` **10,758** (99.0%) · `synthetic_raw` 0 — 캐릭터 시트 100종은 전부 `synthetic_edited`
- `data/SHA256SUMS` **41개 파일**(데이터 39 + 시트 2), `python3 scripts/validate.py` → `OK: 10866 records across 39 file(s)`
- 사람 검수 108건 골든 회귀 스냅샷: `data/human_regression/golden_108_v1.5.1.jsonl`(hg001~hg108, 36개 스타일 × 3건, 정규 데이터와 108/108 일치 교차 검증)

### 데이터 한눈에 보기 — 차트 4종 (`docs/assets/`, 순수 SVG)

![36개 말투 분포](docs/assets/style_distribution.svg)

![트랙 × 채널 매트릭스](docs/assets/channel_track_matrix.svg)

![provenance 구성](docs/assets/provenance_coverage.svg)

![v1.3.2 → v1.6.1 품질 추이](docs/assets/quality_trajectory.svg)

생성 스크립트: `python3 scripts/generate_charts.py` (표준 라이브러리만, `--check` 지원).

### Hugging Face `dpo_train_balanced` 분할 파일 (v1.4.4 도입 · v1.6.0 갱신)

Hugging Face 웹 업로더 한도 때문에 35.0 MiB 단일 파일(`dpo_train_balanced.jsonl`, 23,694페어)이 루트에 올라가지 않아, 같은 내용을 **줄 경계에서 무손실 3분할**해 `dpo_train_balanced.part1.jsonl`(8,068행 · 12.00 MiB) · `dpo_train_balanced.part2.jsonl`(7,956행 · 12.00 MiB) · `dpo_train_balanced.part3.jsonl`(7,670행 · 11.18 MiB)로 제공합니다. 세 조각을 순서대로 합치면 로컬 `dist/dpo_train_balanced.jsonl`과 바이트 단위로 같습니다.

```bash
cat dpo_train_balanced.part*.jsonl > dpo_train_balanced.jsonl
sha256sum dpo_train_balanced.jsonl   # f4a5effbf3ccfdec704caec9ae7144962d84d7afb2af062ee5364f8b3fe2e291 (dist/dpo_train_balanced.jsonl과 동일)
```

로컬에서 직접 만들거나 검증할 때는 `python3 scripts/split_jsonl.py dist/dpo_train_balanced.jsonl` · `python3 scripts/split_jsonl.py --verify dist/dpo_train_balanced.jsonl dist/dpo_train_balanced.part*.jsonl`를 씁니다.

## 퀵스타트

```bash
git clone https://github.com/haideloong-cyber/ko-maltu-db.git && cd ko-maltu-db
python3 scripts/validate.py                       # 스키마·패턴·중복·금지 번역투 전수 검증 (표준 라이브러리만)
python3 -m ko_maltu list-styles                   # 36종 말투와 캐릭터 시트 목록
python3 -m ko_maltu prompt casual_friend --emotion playful --k 3   # 바로 붙여넣는 system prompt
python3 -m ko_maltu stats --json                  # 트랙·분포 통계 JSON
```

```python
from ko_maltu import get_prompt_bundle, get_fewshot_examples, get_stats

bundle = get_prompt_bundle("casual_friend", emotion="playful", k=3)  # 또는 시트 ID "cs005"
print(bundle["system_prompt"])              # 캐릭터 시트 + 실제 대사 3개 + 호칭·종결어미·금기어 규칙
print(bundle["taboo_words"], bundle["avoid_words"])
examples = get_fewshot_examples("polite_warm", k=3)   # 동일 group_id 중복 없이 선택
stats = get_stats()                                   # 트랙·style·tension·provenance 요약
```

`pip install -e .` 후에는 `ko-maltu` 명령으로도 같게 씁니다(의존성 0, Python ≥3.10). `KO_MALTU_DATA_DIR`로 데이터 경로를 바꿀 수 있습니다. Hugging Face에서 바로 로드하려면:

```python
from datasets import load_dataset
ds = load_dataset("haideloong-cyber/ko-maltu-db")                # default · ko_maltu_db.jsonl (train, 5,000)
gen = load_dataset("haideloong-cyber/ko-maltu-db", "generative")  # native_ko_v1.jsonl (4,600)
sft = load_dataset("haideloong-cyber/ko-maltu-db", "sft_openai")  # sft_openai.jsonl (10,640)
```

**클릭 한 번으로 실행** — [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/haideloong-cyber/ko-maltu-db/blob/main/examples/quickstart_colab.ipynb) [`examples/quickstart_colab.ipynb`](examples/quickstart_colab.ipynb)는 HF 다운로드 → `dpo_train_balanced.part1~3` 병합·SHA256 검증 → 통계·말투별 분포 미리보기 → `eval_sheet.py` 규칙 채점 → (선택) `Qwen/Qwen2.5-7B-Instruct` LoRA SFT까지 차례로 안내합니다. 게임·LLM API에 말투를 붙이는 최소 예제는 [`examples/python_style_prompt.py`](examples/python_style_prompt.py) · [`examples/game_prompts_sample.json`](examples/game_prompts_sample.json) · [examples/README.md](examples/README.md)를 보세요.

## 주요 특징

- **일상 대화 전반 커버**: 안부·부탁·거절·사과·칭찬·불만·일정·결제/예약·메신저·이메일 등 실제 자주 쓰는 상황 중심(16개 도메인, 299개 상황)
- **병렬 구조 (`group_id`)**: 같은 의도의 발화를 여러 말투로 1:1 비교·Few-shot·LoRA 학습에 바로 활용
- **36종 말투**: 일상 18 + 캐릭터·지역 사투리 12(경상·전라·충청·강원·제주) + 콘셉트 캐릭터 6
- **하드 네거티브 `avoid_examples`**: 레코드마다 번역투·부자연스러운 대조문을 필수로 담아 Few-shot negative anchor와 DPO `rejected`로 사용(고유 20,476종 = 전량 고유, 중복 0 · 전역 최대 반복 1회 · 상위 끝맺음 최대 60회·파일 내 최대 10회)
- **캐릭터 시트 100종**: 세계관·관계·호칭 규칙·금기어·허용/금지 종결어미·최대 문장 길이·대표 대사를 구조화(`schema/character_sheet.schema.json`)
- **실전 샤드**: 초단문·리액션 160건, 치환자·UI 태그·조사 보존 120건, AI 말투 회귀 방지 모름/거절 120건(강한 AI 표지 120/120)
- **표준 라이브러리만으로 동작**: 검증기·통계·SFT/DPO/HF 변환·평가 하네스·캐릭터 시트 채점·치환자 검사·누수 감사·릴리즈 diff 전부 외부 의존성 0
- **정직한 태깅**: `human` **108건**(36개 전 스타일 × 3건, 94 원문 통과 + 14 직접 수정, `reviewed_by_native: true`) · `synthetic_edited` **10,758건**(99.0%). 사람이 직접 검수·승인한 행만 `scripts/apply_human_golden.py`로 `provenance: "human"`·`reviewed_by_native: true`가 됩니다
- **자동 검증**: `scripts/validate.py` 규칙 14종(스키마·중복·번역투 금지어·인용 누수·메타-래퍼·조사·방언 교차·`long_horizon` 정합성·AI 회귀 보존·반말/존댓말 충돌·사물 존칭·`style_shift` 정합성·`spoken` 채널 메신저 자모 금지 등) + `tests/` 단위 테스트

### Track A 희소 구간(`email`·`customer_support`) 커버리지 정책

**결정: Track A는 5,000건 균형을 유지하고 인위적 패딩을 하지 않습니다.** 희소한 `email` 채널과 `customer_support` 말투는 **Track B 생성형·Track C 멀티턴에서 의도적으로 보강**합니다.

| 구분 | Track A 리라이트 (5,000건) | Track B 생성형 (4,600건) | Track C 멀티턴 (1,040대화 / 3,312턴) |
| --- | ---: | ---: | ---: |
| `channel: email` | **36건** (0.7%) | **233건** (5.1%) | **32대화** (3.1%) |
| `style: customer_support` | **80건** (1.6%) | **163건** (3.5%) | **245턴** / 195대화 (18.8%) |

세 트랙을 합치면 `email`은 301건(+트랙 E 10건 = 311건), `customer_support`는 레코드 243건 + 멀티턴 245턴입니다. `email` 채널 인사·맺음말 현황과 최신 감사 기준선은 [eval/QUALITY_AUDIT_v1.6.0.md](eval/QUALITY_AUDIT_v1.6.0.md)·[eval/archive/QUALITY_AUDIT_v1.5.9.md](eval/archive/QUALITY_AUDIT_v1.5.9.md)·[eval/archive/QUALITY_AUDIT_v1.5.8.md](eval/archive/QUALITY_AUDIT_v1.5.8.md)·[eval/archive/QUALITY_AUDIT_v1.5.7.md](eval/archive/QUALITY_AUDIT_v1.5.7.md)·[eval/archive/QUALITY_AUDIT_v1.5.6.md](eval/archive/QUALITY_AUDIT_v1.5.6.md)·[eval/archive/QUALITY_AUDIT_v1.5.5.md](eval/archive/QUALITY_AUDIT_v1.5.5.md)·[eval/archive/QUALITY_AUDIT_v1.5.4.md](eval/archive/QUALITY_AUDIT_v1.5.4.md)·[eval/archive/QUALITY_AUDIT_v1.5.3.md](eval/archive/QUALITY_AUDIT_v1.5.3.md)·[eval/archive/QUALITY_AUDIT_v1.5.1.md](eval/archive/QUALITY_AUDIT_v1.5.1.md)·[eval/archive/QUALITY_AUDIT_v1.5.0.md](eval/archive/QUALITY_AUDIT_v1.5.0.md)·[eval/archive/QUALITY_AUDIT_v1.4.4.md](eval/archive/QUALITY_AUDIT_v1.4.4.md)·[eval/archive/QUALITY_AUDIT_v1.4.3.md](eval/archive/QUALITY_AUDIT_v1.4.3.md)·[eval/archive/QUALITY_AUDIT_v1.4.2.md](eval/archive/QUALITY_AUDIT_v1.4.2.md)·[eval/archive/QUALITY_AUDIT_v1.4.1.md](eval/archive/QUALITY_AUDIT_v1.4.1.md)·[eval/archive/QUALITY_AUDIT_v1.4.0.md](eval/archive/QUALITY_AUDIT_v1.4.0.md)에 있습니다.

## 폴더 구조

```text
ko-maltu-db/
├─ README.md                  # 이 문서 (개요·퀵스타트)
├─ CHANGELOG.md               # v0.1.0~v1.6.1 버전별 패치노트 (구 README 상단 연혁 포함)
├─ CITATION.cff               # CFF 1.2.0 인용 메타데이터 (version 1.6.1)
├─ CONTRIBUTING.md · taxonomy.md · LICENSE
├─ data/
│  ├─ SHA256SUMS              # 41개 파일 체크섬
│  ├─ seed/ · personas/       # 트랙 A 리라이트 15개 파일 (5,000건)
│  ├─ generative/             # 트랙 B 생성형 15개 파일 (4,600건)
│  ├─ multiturn/              # 트랙 C 7개 파일 + 트랙 D long_horizon_v11.jsonl
│  ├─ emotion_matrix/         # 트랙 E emotion_matrix_v11.jsonl
│  ├─ adversarial/            # 트랙 F noise_oof_defense_v11.jsonl
│  ├─ sheets/                 # 캐릭터 시트 100종 (train 80 / eval_unseen 20)
│  └─ human_regression/       # 검수 108건 골든 회귀 스냅샷(golden_108_v1.5.1.jsonl) · 회귀쌍 스캐폴드(현재 0건)
├─ schema/                    # 9개 JSON Schema (maltu·generative·multiturn·sheet·long_horizon·emotion_matrix·adversarial·human_regression·human_golden_regression)
├─ scripts/                   # validate·stats·export_sft·export_dpo·export_hf·eval_*·audit_leakage·release_diff·migrate_v* 등
├─ ko_maltu/                  # stdlib-only Python 래퍼·CLI (pyproject.toml)
├─ eval/                      # RUBRIC·BENCHMARK(TBD)·LEAKAGE_REPORT·QUALITY_AUDIT_v1.6.0·audit_v1_6_0_summary·human_golden_*·release_diff_v1.6.0
│  └─ archive/                # 과거 버전 감사 리포트(QUALITY_AUDIT v1.3.2~v1.5.9) · release_diff v1.0.0~v1.5.9
├─ dataset_card/README.md     # Hugging Face Dataset Card (configs 16종)
├─ docs/                      # DATA_REFERENCE.md · TOOLS.md · SHOWCASE.md · assets/ (차트 SVG 4종 + 쇼케이스 GIF·PNG)
├─ examples/                  # quickstart_colab.ipynb · python_style_prompt.py · game_prompts_sample.json · README.md · human_regression_template.jsonl
├─ tests/                     # unittest 전체 (test_validate ~ test_v1_6_1)
└─ .github/                   # workflows/validate.yml · ISSUE_TEMPLATE/review-fix.yml
```

상세 폴더별 파일 설명·레코드 예시·분포 표는 [docs/DATA_REFERENCE.md](docs/DATA_REFERENCE.md)에 있습니다.

## 도구 한눈에 보기

| 하고 싶은 일 | 명령 |
| --- | --- |
| 전체 검증 | `python3 scripts/validate.py` |
| 단위 테스트 | `python3 -m unittest discover -s tests` |
| 데이터 체크섬 | `sha256sum -c data/SHA256SUMS` |
| 통계·스냅샷 | `python3 scripts/stats.py` · `python3 scripts/stats.py --json out.json --version v1.6.0` |
| SFT 변환 (OpenAI/ShareGPT) | `python3 scripts/export_sft.py --format openai --out dist/sft_openai.jsonl` |
| 시트 주입 SFT | `python3 scripts/export_sft.py --format openai --with-sheet --sheet-split train --out dist/sft_sheet_train_openai.jsonl` |
| DPO 페어 (stage1/2/balanced) | `python3 scripts/export_dpo.py --stage all` |
| DPO 대용량 분할 (HF 업로더 한도) | `python3 scripts/split_jsonl.py dist/dpo_train_balanced.jsonl` |
| Few-shot 프롬프트 | `python3 scripts/build_fewshot.py --style casual_friend --limit 3` |
| 게임 엔진용 system prompt | `python3 scripts/export_game_prompts.py --split all --out dist/game_prompts.json` |
| 말투별 system prompt → OpenAI 페이로드 | `python3 examples/python_style_prompt.py --style polite_warm --dry-run` |
| HF 패키징(로컬 dist/) | `python3 scripts/export_hf.py` |
| 누수 감사 (임계치 0.92) | `python3 scripts/audit_leakage.py` |
| 스타일·번역투 경량 평가 | `python3 scripts/eval_style.py --self-test` |
| 캐릭터 시트 채점 | `python3 scripts/eval_sheet.py --self-test` |
| 치환자·조사·태그 검사 | `python3 scripts/eval_placeholders.py --self-test` · `--scan-all` |
| 외부 LLM 예측 채점 (GPU 불필요) | `python3 scripts/eval_predictions.py --predictions preds.jsonl` |
| 릴리즈 diff | `python3 scripts/release_diff.py --prev-ref v1.5.9 --to-version v1.6.0 --out eval/release_diff_v1.6.0.md --json eval/release_diff_v1.6.0.json` |
| 시각화 차트 4종 | `python3 scripts/generate_charts.py` · `--check` |
| 쇼케이스(GIF·갤러리 PNG·SHOWCASE.md) | `python3 scripts/build_showcase.py` · `--check` (`--md-only`는 Pillow 불필요) |
| 100시트 스킬 ZIP (Claude·ChatGPT·Cursor) | `python3 scripts/build_skill_bundle.py` · `--check` → `dist/skills/ko-maltu-db-skills-v1.6.1.zip` |
| 골든 회귀 스냅샷 | `python3 scripts/build_human_golden_regression.py` · `--check` |
| 인간 검수 승인 반영 | `python3 scripts/apply_human_golden.py --input eval/human_golden_quick30.csv --dry-run` |
| 빠른 30건 검수 시트 재생성 | `python3 scripts/build_human_golden_quick30.py --check` |
| 검수 108건 골든 회귀 스냅샷 | `python3 scripts/build_human_golden_regression.py --check` |
| v1.6.0 Cycle 9 감사 교정(멱등 확인) | `python3 scripts/migrate_v1_6_0.py --check` · `python3 scripts/audit_v1_6_0.py` |
| v1.5.9 Cycle 8 감사 교정(멱등 확인) | `python3 scripts/migrate_v1_5_9.py --check` · `python3 scripts/audit_v1_5_9.py` |
| v1.5.8 Cycle 7 감사 교정(멱등 확인) | `python3 scripts/migrate_v1_5_8.py --check` · `python3 scripts/audit_v1_5_8.py` |
| v1.5.7 Cycle 6 감사 교정(멱등 확인) | `python3 scripts/migrate_v1_5_7.py --check` · `python3 scripts/audit_v1_5_7.py` |
| v1.5.6 Cycle 5 감사 교정(멱등 확인) | `python3 scripts/migrate_v1_5_6.py --check` · `python3 scripts/audit_v1_5_6.py` |
| v1.5.5 Cycle 4 감사 교정(멱등 확인) | `python3 scripts/migrate_v1_5_5.py --check` · `python3 scripts/audit_v1_5_5.py` |
| v1.5.3 Cycle 2 감사 교정(멱등 확인) | `python3 scripts/migrate_v1_5_3.py --check` |
| v1.5.2 잔여 역할 반전 교정(멱등 확인) | `python3 scripts/migrate_v1_5_2.py --check` |

각 도구의 옵션·출력·평가 지표·예시는 [docs/TOOLS.md](docs/TOOLS.md)를 참고하세요.

## 인간 검수와 품질

- **검수 시트**: `eval/human_golden_quick30.csv`·`.md` — 실전 핵심 말투 **10종 × 3건 = 30건**(`polite_warm`·`polite_neutral`·`formal_soft`·`casual_friend`·`casual_playful`·`casual_blunt`·`senior_blunt`·`customer_support`·`empathy_care`·`chat_short`). 전체 36말투 × 3건 = 108건 시트는 `eval/human_golden_candidates_styles_108.csv`·`.md`. **v1.5.0 검수 완료: 108/108 승인(원문 통과 94 · 직접 수정 14, 검수자 `human_kimjaehyeon`), quick30 30/30 승인(수정 8건), 두 시트 모두 `current_provenance: human`.** v1.5.1에서 이 108건을 `data/human_regression/golden_108_v1.5.1.jsonl` 골든 회귀 스냅샷으로 정식 편입했고, 역할 반전 교정 8건은 `review_notes`에 사유를 남겼습니다. v1.5.2에서 `s0083_customer_support` 1건을 추가 교정해 시트 `review_notes` 22행·골든 `hg022` 동기화를 마쳤습니다. v1.5.3·v1.5.4는 human 108건의 `text`를 건드리지 않았습니다(검수 시트 `review_notes` 22행·골든 스냅샷 그대로, v1.5.4는 human 18건의 `avoid_examples` 머리말만 제거). v1.5.5에서는 human `g3943_elder_grandma` 1건의 응대자 화법(`송금했다고 하면, 조금만 기다려 보렴.`)을 화자 입장(`방금 송금했는데 입금됐는지 좀 확인해 주겠니?`)으로 교정하고 검수 시트 `review_notes`·`current_text`/`edited_text`·골든 `hg047`을 동기화했으며, 나머지 human 107건 `text`는 무수정입니다(일부 human 레코드의 `avoid_examples`는 v1.5.5 반복 가족 축소·`주말` 변주로 갱신). v1.5.6에서는 human `p0120_taxi_driver` 1건의 택시 승차 유도 문구(`식당까지 모셔다 드릴게요. 목적지가 어디세요?`)를 상황에 맞는 외식 제안 말투로 교정하고 `review_notes`·`current_text`·quick30·골든 `hg100`을 동기화했으며, 나머지 human 107건 `text`는 무수정입니다(일부 human 레코드의 `avoid_examples`는 v1.5.6 0.9+ 근접쌍 교체·첫 토큰 분산으로 갱신). v1.5.7은 human 108건 `text`를 건드리지 않았고(검수 시트 `review_notes`·골든 스냅샷 그대로), 일부 human 레코드의 `avoid_examples`만 갱신해 시트 `current_text`·quick30을 동기화했습니다. v1.5.8은 human 108건 `text`를 건드리지 않았고(검수 시트 `review_notes`·골든 스냅샷 그대로), 일부 human 12건의 `avoid_examples`만 갱신해 시트 `current_text`·quick30을 동기화했습니다. v1.5.9도 human 108건 `text` 무수정(일부 human `avoid_examples`만 갱신·시트 동기화).
- **승인 규칙**: CSV의 `approved` 열이 비어 있으면 절대 반영되지 않습니다. 사람이 `TRUE` 등으로 표시한 행만 `provenance: "human"`·`reviewed_by_native: true`가 됩니다(`--dry-run` 지원). 절차는 [eval/HUMAN_GOLDEN_GUIDE.md](eval/HUMAN_GOLDEN_GUIDE.md).
- **감사 리포트**: [eval/QUALITY_AUDIT_v1.6.0.md](eval/QUALITY_AUDIT_v1.6.0.md) — v1.5.9→v1.6.0 전후 비교: **DPO rejected 첫 글자 top-1 `어` 574(2.42%)→`저` 424(1.79%)** · **첫 어절 top-1 `내일` 220(0.93%)→`제가` 184(0.78%)** · 고유 첫 글자 425→**438** · 고유 첫 어절 2,506→**2,552** · `taboo_word` **상황 인지 fallback 697→1,396쌍(71.2%)** · 장면 문장 252→**619종**(15장면) · fallback 문장 761→**1,130종** · 최대 반복 13→**6** · 적격 시트 78/78 · `avoid_examples` **첫 어절 top-1 `약속` 163(0.80%)→`업무` 127(0.62%)** · **첫 글자 top-1 `지`·`회` 342(1.67%)→`이` 279(1.36%)** · 고유 첫 글자 409→**421**(+12) · 0.9+ 3쌍 유지(최고 0.987, 20,476/20,476 고유) · 14자 끝말 최대 36 유지 · 누수 7쌍 유지(최고 0.9630) · DPO **28,605페어 · 시트 위반 8,581(30.00%)**, HF `dpo_train_balanced` 3분할 합산 SHA256 `f4a5effb…` 일치. 이전 기준선은 [eval/archive/QUALITY_AUDIT_v1.5.9.md](eval/archive/QUALITY_AUDIT_v1.5.9.md)·[eval/archive/QUALITY_AUDIT_v1.5.8.md](eval/archive/QUALITY_AUDIT_v1.5.8.md)·[eval/archive/QUALITY_AUDIT_v1.5.7.md](eval/archive/QUALITY_AUDIT_v1.5.7.md)·[eval/archive/QUALITY_AUDIT_v1.5.6.md](eval/archive/QUALITY_AUDIT_v1.5.6.md)·[eval/archive/QUALITY_AUDIT_v1.5.5.md](eval/archive/QUALITY_AUDIT_v1.5.5.md)·[eval/archive/QUALITY_AUDIT_v1.5.4.md](eval/archive/QUALITY_AUDIT_v1.5.4.md)·[eval/archive/QUALITY_AUDIT_v1.5.3.md](eval/archive/QUALITY_AUDIT_v1.5.3.md)·[eval/archive/REWRITE_DRIFT_AUDIT_v1.5.3.md](eval/archive/REWRITE_DRIFT_AUDIT_v1.5.3.md)·[eval/archive/release_diff_v1.5.8.md](eval/archive/release_diff_v1.5.8.md)·[eval/archive/QUALITY_AUDIT_v1.5.2.md](eval/archive/QUALITY_AUDIT_v1.5.2.md)·[eval/archive/QUALITY_AUDIT_v1.5.1.md](eval/archive/QUALITY_AUDIT_v1.5.1.md)·[eval/archive/QUALITY_AUDIT_v1.5.0.md](eval/archive/QUALITY_AUDIT_v1.5.0.md)·[eval/archive/QUALITY_AUDIT_v1.4.4.md](eval/archive/QUALITY_AUDIT_v1.4.4.md)·[eval/archive/QUALITY_AUDIT_v1.4.3.md](eval/archive/QUALITY_AUDIT_v1.4.3.md)·[eval/archive/QUALITY_AUDIT_v1.4.2.md](eval/archive/QUALITY_AUDIT_v1.4.2.md)·[eval/archive/QUALITY_AUDIT_v1.4.1.md](eval/archive/QUALITY_AUDIT_v1.4.1.md)·[eval/archive/QUALITY_AUDIT_v1.4.0.md](eval/archive/QUALITY_AUDIT_v1.4.0.md)·[eval/archive/QUALITY_AUDIT_v1.3.2.md](eval/archive/QUALITY_AUDIT_v1.3.2.md).
- **회귀셋**: 검수 108건 골든 스냅샷은 `data/human_regression/golden_108_v1.5.1.jsonl`(`record_type: "human_golden"`)에 있고, 실제 게임·소설 작성 중 사람이 고친 `ai_text → human_text` 쌍(`record_type: "human_regression"`)은 같은 폴더에 추가합니다(현재 0건, [eval/HUMAN_REGRESSION_GUIDE.md](eval/HUMAN_REGRESSION_GUIDE.md)).
- **벤치마크**: GPU가 없어 4B~8B 모델 점수는 [eval/BENCHMARK.md](eval/BENCHMARK.md)에 **TBD(미실행)** 그대로 두었습니다. 추정치를 채우지 않습니다.
- **이메일 채널 경고**: `channel: "email"` 레코드는 대표 발화 1건 중심 설계라 인사·맺음말 누락을 하드 오류가 아닌 경고로 집계합니다. v1.5.1 기준으로 격식 6말투 이메일 228건 전부와 일반 비격식 이메일 4건이 인사·맺음말을 모두 갖췄고(`both` 232/311 — 사람 수정 `g0598_casual_friend`로 1건 감소, v1.5.2에서도 동일), 남은 경고(누락 61건 · 한쪽만 18건)는 방언·캐릭터 말투 비격식 이메일입니다.
- **메신저 자모 금지(규칙 14)**: `channel: "spoken"` 레코드의 발화에 `ㅋㅋ/ㅎㅎ/ㅠㅠ/ㅜㅜ`·`ㅇㅋ` 같은 메신저 표기가 있으면 하드 오류입니다. 메신저·문자 상황은 `channel: "chat"`으로 두고, 대면·통화 발화는 웃음·숨·감탄·자연스러운 종결로 씁니다.
- **외부 제보**: 어색한 문장은 JSONL 편집·PR 없이 GitHub Issue Form(`.github/ISSUE_TEMPLATE/review-fix.yml`)으로 제보할 수 있습니다 — <https://github.com/haideloong-cyber/ko-maltu-db/issues/new?template=review-fix.yml>

## 문서 안내

| 문서 | 내용 |
| --- | --- |
| [README.en.md](README.en.md) | English README — overview, stats, quickstart, evaluation, license & citation |
| [examples/README.md](examples/README.md) | Colab 원클릭 노트북 · 게임·LLM 연동 최소 예제 사용법 |
| [CHANGELOG.md](CHANGELOG.md) | v0.1.0~v1.6.1 버전별 패치노트·로드맵 연혁 |
| [docs/DATA_REFERENCE.md](docs/DATA_REFERENCE.md) | 트랙·파일별 현황, provenance, 분포, 레코드 포맷·스키마 |
| [docs/SHOWCASE.md](docs/SHOWCASE.md) | 36개 말투 Before → After 쇼케이스 표·실측 지표·정직한 한계 (GIF·갤러리 PNG) |
| [docs/TOOLS.md](docs/TOOLS.md) | 검증·변환·평가·감사·릴리즈 도구 상세 사용법 |
| [taxonomy.md](taxonomy.md) · [CONTRIBUTING.md](CONTRIBUTING.md) | 36종 말투 분류 체계·작성 기준, 기여·검수 가이드 |
| [dataset_card/README.md](dataset_card/README.md) | Hugging Face Dataset Card (YAML `configs` 16종·사용법) |
| [eval/RUBRIC.md](eval/RUBRIC.md) · [eval/HUMAN_GOLDEN_GUIDE.md](eval/HUMAN_GOLDEN_GUIDE.md) | 2계층 블라인드 평가 루브릭, 인간 검수 2단계 절차 |
| [eval/LEAKAGE_REPORT.md](eval/LEAKAGE_REPORT.md) · [eval/QUALITY_AUDIT_v1.6.0.md](eval/QUALITY_AUDIT_v1.6.0.md) · [eval/audit_v1_6_0_summary.json](eval/audit_v1_6_0_summary.json) | 누수 감사 7쌍(의도된 병렬 변이) 분류, v1.5.9 → v1.6.0 Cycle 9 품질 감사·전수 스캔 요약 (이전 비교는 `eval/archive/QUALITY_AUDIT_v1.5.9.md`) |
| [eval/release_diff_v1.6.0.md](eval/release_diff_v1.6.0.md) | v1.5.9 → v1.6.0 데이터 diff (41개 파일 중 36개 변경 · 5개 동일 · 레코드 증감 0) |
| [eval/archive/release_diff_v1.5.9.md](eval/archive/release_diff_v1.5.9.md) | v1.5.8 → v1.5.9 데이터 diff (41개 파일 중 35개 변경 · 6개 동일 · 레코드 증감 0) |
| [eval/archive/release_diff_v1.5.7.md](eval/archive/release_diff_v1.5.7.md) | v1.5.6 → v1.5.7 데이터 diff (41개 파일 중 38개 변경 · 3개 동일 · 레코드 증감 0) |
| [eval/archive/release_diff_v1.5.6.md](eval/archive/release_diff_v1.5.6.md) | v1.5.5 → v1.5.6 데이터 diff (41개 파일 중 34개 변경 · 7개 동일 · 레코드 증감 0) |
| [eval/archive/release_diff_v1.5.5.md](eval/archive/release_diff_v1.5.5.md) | v1.5.4 → v1.5.5 데이터 diff (41개 파일 중 30개 변경 · 11개 동일 · 레코드 증감 0) |
| [eval/archive/release_diff_v1.5.4.md](eval/archive/release_diff_v1.5.4.md) | v1.5.3 → v1.5.4 데이터 diff (41개 파일 중 38개 변경 · 3개 동일 · 레코드 증감 0) |
| [eval/archive/release_diff_v1.5.3.md](eval/archive/release_diff_v1.5.3.md) | v1.5.2 → v1.5.3 데이터 diff (41개 파일 중 25개 변경 · 16개 동일 · 레코드 증감 0) |
| [eval/archive/README.md](eval/archive/README.md) | 과거 버전 감사 리포트(v1.3.2~v1.5.9) · 릴리즈 diff(v1.0.0~v1.5.9) 아카이브 색인 |

## 라이선스 & 인용

- **데이터**(`data/`, 병합본 JSONL/Parquet): [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/) — 출처를 표기하면 상업적 이용 포함 자유롭게 사용·수정·재배포 가능
- **문서**(`README.md`, `CHANGELOG.md`, `docs/`, `CONTRIBUTING.md`, `taxonomy.md`, `dataset_card/` 등 `*.md`): CC-BY-4.0
- **코드·스키마**(`scripts/`, `schema/`, `ko_maltu/`, `tests/`): MIT License

인용 메타데이터는 저장소 루트 [`CITATION.cff`](CITATION.cff)(CFF 1.2.0)에 있습니다.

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

- GitHub: <https://github.com/haideloong-cyber/ko-maltu-db>
- Hugging Face: <https://huggingface.co/datasets/haideloong-cyber/ko-maltu-db>
