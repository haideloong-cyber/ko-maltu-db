# ko-maltu-db 도구 가이드 (v1.6.1)

이 문서는 `README.md`에서 분리한 상세 도구 사용법입니다. 현재 데이터 규모·빠른 시작은 [README.md](../README.md), 데이터 구성·포맷은 [DATA_REFERENCE.md](DATA_REFERENCE.md), 버전별 변경 기록은 [CHANGELOG.md](../CHANGELOG.md)를 참고하세요.

- 검증·테스트 기준: `python3 scripts/validate.py` → `OK: 10866 records across 39 file(s)` · `python3 -m unittest discover -s tests` · `sha256sum -c data/SHA256SUMS`(41개 파일)
- 데이터 10,866건(데이터 JSONL 39개) + 캐릭터 시트 100종 · `human: 108` (36개 전 스타일 × 3건 · 원문 통과 94 + 직접 수정 14) / `synthetic_edited: 10,758` — 최초 36개 전 스타일 108건 사람 검수 골든셋 포함

## 쇼케이스 · 스킬 번들 도구 (v1.6.1)

```bash
python3 scripts/build_showcase.py             # docs/assets/style_before_after_showcase.gif · style_gallery_36.png · docs/SHOWCASE.md
python3 scripts/build_showcase.py --check     # 저장 산출물과 바이트 일치 확인 (Pillow·한글 폰트 필요, SHOWCASE.md만은 --md-only)
python3 scripts/build_skill_bundle.py         # dist/skills/ko-maltu-db-skills-v1.6.1.zip (111엔트리 · 결정적 ZIP)
python3 scripts/build_skill_bundle.py --check # 저장 ZIP과 바이트 일치 확인
```

- `scripts/build_showcase.py`: 사람 검수(`provenance: "human"`) 리라이트 36건(36말투 × 1건) 원문으로 GIF(대표 12말투 · 1000×600 · 60프레임) · 갤러리 PNG(36말투 전체 · 1800×4740) · `docs/SHOWCASE.md`를 생성합니다(`--md-only`는 표준 라이브러리만).
- `scripts/build_skill_bundle.py`: `data/sheets/` 100시트 + 36말투 규칙 + 사람 검수 예시를 Claude(`SKILL.md`·`CLAUDE.md`·`sheets/cs001~cs100.md`) · ChatGPT(`INSTRUCTIONS.md`·`ko_maltu_100_sheets.md/.json`) · Cursor(`.cursorrules`·`.cursor/rules/ko-maltu-style.mdc`) + `styles/36_styles.md/.json` + `index.json`(100시트 × 36말투)로 묶은 결정적 ZIP을 만듭니다(표준 라이브러리만 · 고정 타임스탬프 2026-12-30).

## 얇은 Python 래퍼·CLI (v1.1.0)

표준 라이브러리만으로 동작합니다(의존성 0). 저장소 루트에서 바로 쓰거나 `pip install -e .` 후 쓸 수 있습니다.

```bash
# CLI (둘 다 동일)
python3 -m ko_maltu list-styles
python3 -m ko_maltu sheet cs001
python3 -m ko_maltu prompt casual_friend --emotion playful --k 3
python3 -m ko_maltu prompt cs031 --json > bundle.json
python3 -m ko_maltu stats --json

# 데이터 경로 바꾸기
KO_MALTU_DATA_DIR=/path/to/data python3 -m ko_maltu stats
```

```python
from ko_maltu import get_sheet, get_fewshot_examples, get_prompt_bundle, get_stats

sheet = get_sheet("casual_friend")          # 또는 get_sheet("cs005")
bundle = get_prompt_bundle("cs005", emotion="playful", k=3)
print(bundle["system_prompt"])              # 바로 붙여넣는 system prompt
print(bundle["taboo_words"], bundle["avoid_words"])
```

`get_prompt_bundle()` 반환 키: `sheet_id`, `style`, `emotion`, `emotion_ko`, `character_sheet`, `system_prompt`, `few_shot_examples`, `taboo_words`, `forbidden_terms`, `forbidden_endings`, `allowed_endings`, `avoid_words`, `avoid_examples`.

## 도구

### 검증

```bash
python3 scripts/validate.py              # 6트랙 자동 라우팅 검증 · 0 errors면 통계 출력 (v1.2.0 경고는 비치명)
python3 -m unittest discover -s tests -v # 단위 테스트 전체 (v1.6.1 tests/test_showcase_and_skills.py · tests/test_v1_6_0.py · tests/test_v1_5_9.py · tests/test_v1_5_8.py · tests/test_v1_5_7.py 포함 · tests/test_v1_5_6.py · tests/test_v1_5_5.py · tests/test_v1_5_4.py · tests/test_v1_5_3.py · tests/test_v1_5_2.py 포함)
```

`validate.py`는 3개 스키마의 `type`, `required`, `enum`, `minLength`, `maxLength`, `pattern`, `items`, `minItems`, `maxItems`, `uniqueItems`, `additionalProperties`를 모두 실제로 검증합니다. 트랙 A는 추가로 중복 `id`·`(group_id, style)`·`text`, `base_text == text`, 그룹 내 `domain`/`category`/`situation`/`base_text` 일관성을 검사합니다(`relationship` 가변성은 의도된 설계로 제외). 트랙 B·C는 중복 `id`·중복 `text`, 번역투 금지어, `verified: true`, 트랙 C의 턴 번호 연속성·화자 A/B 교대까지 검사하며, 트랙을 넘어 `id`·발화 `text`가 겹치지 않는지도 확인합니다. `validate.py`는 폴더 구조를 보고 자동으로 라우팅합니다(`data/generative/`→생성형, `data/multiturn/`→멀티턴, 그 외→리라이트). v1.0.0부터는 **교차 검증 규칙 3종**(반말 어미+높임 호칭 충돌, 금기어·허용/금지 어미 불일치, `max_sentence_chars` 초과)도 함께 검사합니다. 함수 단위: `find_informal_honorific_conflicts(text, style=)` · `find_ending_rule_conflicts(sheet)` · `validate_constrained_text(...)` · `validate_record_against_sheet(rec, sheet)`.

### 스타일·번역투 경량 평가 하네스 (`scripts/eval_style.py`)

표준 라이브러리만으로 동작하는 경량 평가 하네스입니다(외부 의존성 0개).

```bash
python3 scripts/eval_style.py --self-test                            # 데이터셋 골드 텍스트로 자체 점검
python3 scripts/eval_style.py --predictions preds.jsonl              # 예측 JSONL 평가
python3 scripts/eval_style.py --predictions preds.jsonl --show-violations 20 --json report.json
```

예측 JSONL은 한 줄에 `{"id": "s0001_polite_neutral", "text": "..."}` 또는 `{"id": "s0001_polite_neutral", "pred": "..."}` 형식으로 씁니다. 기준 데이터셋(`data/`)에서 같은 `id`의 레코드를 찾아 세 지표를 계산합니다.

| 지표 | 계산 방식 |
| --- | --- |
| **`avoid_examples` 회피율** | 예측문이 해당 레코드 `avoid_examples`의 번역투 문장을 그대로 포함(또는 동일)하거나, 정답(`text`)에는 없는 `avoid_examples` 고유 4-gram(번역투 핵심 구문)의 50% 이상을 겹쳐 쓰면 위반 |
| **스타일 어미 적합도** | `style`별 기대 종결어미·표식 패턴(36종, `STYLE_PATTERNS`)에 하나 이상 맞는 비율. `chat_short`은 35자 이하 짧은 메신저 문장도 인정. 일상 18종·캐릭터/사투리 12종·콘셉트 6종 그룹별 요약도 출력 |
| **`base_text` 복사 회피율** | 예측문이 `base_text`와 같으면(앞뒤·중복 공백만 무시) 위반 |

`--self-test`는 리라이트 트랙 5,000건의 골드 `text`를 그대로 예측으로 넣어 `avoid_examples` 회피율 100%·스타일 어미 적합도 100%·`base_text` 복사 회피율 100%를 확인하고, `base_text`·`avoid_examples[0]`을 그대로 넣은 탐지 프로브가 모두 위반으로 잡히는지도 점검합니다. (v0.4.0부터 생성형·멀티턴 트랙은 이 하네스의 대상에서 제외됩니다.)

### 통계 리포트

```bash
python3 scripts/stats.py                 # 3트랙 요약·provenance·emotion·tension·style_shift 비율·채움률·부족 스타일 Top 5
python3 scripts/stats.py --summary       # $GITHUB_STEP_SUMMARY에 append
python3 scripts/stats.py --out stats.md
python3 scripts/stats.py --json stats_snapshot.json --version v1.0.0  # v1.0.0: 릴리즈 diff용 JSON 스냅샷
```

### LoRA SFT 변환기 (`scripts/export_sft.py`)

표준 라이브러리만으로 3트랙을 OpenAI Chat / ShareGPT 형식의 SFT JSONL로 변환합니다.

```bash
python3 scripts/export_sft.py --format openai   --out dist/sft_openai.jsonl
python3 scripts/export_sft.py --format sharegpt --out dist/sft_sharegpt.jsonl
python3 scripts/export_sft.py --format openai --tracks generative,multiturn --out dist/sft_gen_mt.jsonl
python3 scripts/export_sft.py --format openai --out dist/sft_openai.jsonl --show 2   # 샘플 2건 출력
```

- `--tracks` 기본값은 3트랙(`rewrite,generative,multiturn`)이며, 전체 변환 시 **10,640 샘플**(리라이트 5,000 + 생성형 4,600 + 멀티턴 1,040)입니다. 트랙 D·E·F(226건)는 SFT 변환 대상이 아닙니다.
- v1.0.0: `--provenance`로 provenance 필터를 걸 수 있습니다(예: `--provenance synthetic_edited` 또는 `human,synthetic_edited`; 기본은 필터 없음). `--with-sheet` 경로에서도 레코드·시트 provenance를 함께 거릅니다.
- `--format openai`는 `{"messages": [{"role": "system|user|assistant", "content": "..."}]}`, `--format sharegpt`는 `{"conversations": [{"from": "system|human|gpt", "value": "..."}]}` 형식입니다.
- 트랙 A는 상황·관계·감정·말투 + `base_text` → `text`, 트랙 B는 상황·의도·관계·감정·긴장도·말투 → `text`, 트랙 C는 상황·참여자·턴별 톤 흐름을 system에 넣고 `speaker A`→`user`, `speaker B`→`assistant`로 2~4턴을 그대로 매핑합니다.
- `dist/`는 `.gitignore` 대상입니다.

### 캐릭터 시트 주입 SFT (`scripts/export_sft.py --with-sheet`, v0.7.0)

```bash
python3 scripts/export_sft.py --format openai --with-sheet --sheet-split train \
  --out dist/sft_sheet_train_openai.jsonl          # 8,802 샘플 (시트 cs001~cs080)
python3 scripts/export_sft.py --format openai --with-sheet --sheet-split eval_unseen \
  --out dist/sft_sheet_eval_unseen_openai.jsonl    # 1,838 샘플 (시트 cs081~cs100)
python3 scripts/export_sft.py --format openai --with-sheet --sheet-format json --show 1
```

- `--with-sheet`는 각 레코드의 `style`(멀티턴은 첫 응답자 B의 `style`)과 같은 `style` 시트 중 하나를 레코드 `id` SHA-1 해시로 결정적으로 배정해 `system`에 고정 주입합니다. `train`(80종, 8,802 샘플)과 `eval_unseen`(20종, 1,838 샘플) 출력은 겹치지 않으며 합치면 정확히 10,640 샘플입니다.
- `--sheet-format text`(기본)는 `[캐릭터 시트 csXXX]`로 시작하는 구조화 텍스트, `json`은 시트 JSON을 그대로 `system`에 넣습니다. 멀티턴은 시트 뒤에 원래 컨텍스트(`[상황]`·`[참여자]`·`[턴별 톤]`)를 이어 붙여 문맥을 유지합니다.
- `--sheet-split`은 `--with-sheet`와 함께 쓸 때만 적용되며, 기존 호출(`--format openai --tracks ...`)은 그대로 동작합니다.

### DPO 선호도 페어 변환기 (`scripts/export_dpo.py`, v0.8.0)

```bash
python3 scripts/export_dpo.py --stage all   # 4개 파일: stage1 · stage2 · train_balanced · eval_unseen_balanced
python3 scripts/export_dpo.py               # 기본(balanced): dist/dpo_train_balanced.jsonl + dist/dpo_eval_unseen_balanced.jsonl
python3 scripts/export_dpo.py --stage 1     # dist/dpo_stage1_translationese.jsonl (train 16,586 · 번역투 전용)
python3 scripts/export_dpo.py --stage 2     # dist/dpo_stage2_sheet_compliance.jsonl (train 7,108 · 시트 위반 4종 전용)
python3 scripts/export_dpo.py --sheet-split eval_unseen --out dist/eval_extra.jsonl
python3 scripts/export_dpo.py --sheet-format json --out dist/dpo_all.jsonl --show 2
```

출력 레코드(한 줄에 하나): `{"prompt","chosen","rejected","rejection_type","sheet_id","split"}`

| `rejection_type` | 건수 | 생성 방식 |
| --- | ---: | --- |
| `avoid_example` | 20,024 | 3트랙 10,640건(트랙 D·E·F 제외)의 모든 `avoid_examples` 항목을 `rejected`로 승격, `chosen`은 정답 발화(멀티턴은 첫 응답자 B 턴) |
| `wrong_addressing` | 1,448 | 시트 `sample_line` 100쌍 + 실제 레코드 기반 1,348쌍: 유효 호칭(`self_term`/`target_term`)을 `forbidden_terms`로 교체(1음절 대명사는 활용형만, 기존 호격 우선 교체·문장 끝/앞 호명 순으로 이중 호명 0, 첫 글자 분산을 위해 문장 맨 앞 호명 607쌍; v1.6.0 — `_HEAVY_FIRST_CHARS` +{어,주,다,내,우}로 호명 접두 466→607쌍 · `당신` 166 · `귀하` 127 · 고객님 69 · 18종) |
| `taboo_word` | 2,480 | 시트 `sample_line` 100쌍 + 실제 레코드 기반 2,380쌍: 세계관 금기어(슬랭 제외)를 삽입 — **의미군 호환 슬롯 점수제(v1.5.7)** · 문맥 fallback 문장 **1,130종**·최대 반복 **6**·`과인이 이리 말하노라.` 0 · **상황 인지 fallback 1,396쌍/807문장(71.2%)**(15장면 619문장 `_TABOO_SCENE_CLAUSES` — 장면별 31~58종 · 장면 지점 4/5, `detect_taboo_scene` — 빵집·카페·세탁소·택배·병원·편의점·시장·회사·식당·운동·학교·사극·판타지·SF·동네; v1.5.9) · `마법`·`드래곤` 풀 123종 each: 판타지→사물 · 현대기술→기술 · 경제→금전 호환 슬롯이 있을 때만 명사 치환(43쌍), 없으면 문맥 fallback(1,960쌍, `과인` 1인칭 대명사 11쌍 포함, `하오`/`하거라` 고정 종결 0쌍) · 비호환 의미군 치환 0 · 2차 비명사 치환 0 |
| `modern_slang` | 2,481 | 시트 `sample_line` 100쌍 + 실제 레코드 기반 2,381쌍: 현대 슬랭 감탄구를 문장 뒤·앞 접두(첫 글자 분산으로 접두 1,081쌍), 길이 초과 시 마지막 문장 절삭(명사 fallback 6쌍; v1.5.7) |
| `ending_mismatch` | 2,177 | 시트 `sample_line` 100쌍 + 실제 레코드 기반 2,077쌍: `allowed_endings` 종결어미를 `forbidden_endings` 문장으로 교체(`max_sentence_chars` 예산·절삭으로 초과 0; 첫 글자 분산으로 문장 앞 배치 484쌍 · 뒤 1,329쌍; v1.5.8) |
| **합계** | **28,605** | **시트 위반 비중 30.00% (8,581/28,605)** · train 23,694(시트 위반 7,108 = 30.00%) · eval_unseen 4,911(1,473 = 29.99%) |

- **리밸런싱 규칙**: 스플릿별 `target = round(avoid × 0.30 / 0.70)`로 시트 위반 반례 목표 수를 정하고, `sheet_id × rejection_type` 버킷을 라운드로빈으로 돌며 시트 100종과 위반 유형 4종에 고르게 배분합니다(결정적). 합성 반례는 `chosen`이 해당 지표에서 깨끗한 레코드만 고르고(v1.5.5 `over_max` chosen 제외), `rejected`를 `sheet_lib.analyze_text`로 검사해 의도한 위반이 검출되고 `max_sentence_chars` 안에 드는 것만 채택합니다.
- **2단계 분리 (`--stage`)**: 기본 `balanced`는 리밸런싱된 `dpo_train_balanced.jsonl` + `dpo_eval_unseen_balanced.jsonl`을 씁니다. `--stage 1`은 번역투 `avoid_example` 전용(`dpo_stage1_translationese.jsonl`, train 스플릿), `--stage 2`는 시트 위반 4종 전용(`dpo_stage2_sheet_compliance.jsonl`, train 스플릿)이며 **stage1 + stage2 = dpo_train_balanced**입니다. `--stage all`은 4개 파일을 모두 씁니다.
### 대용량 JSONL 무손실 분할 (`scripts/split_jsonl.py`, v1.4.4)

```bash
python3 scripts/split_jsonl.py dist/dpo_train_balanced.jsonl            # 12 MiB 이하 행 경계 3분할 (part1~3)
python3 scripts/split_jsonl.py --verify dist/dpo_train_balanced.jsonl dist/dpo_train_balanced.part*.jsonl
```

- Hugging Face 웹 업로더 한도 때문에 단일로 올리지 못하는 `dist/dpo_train_balanced.jsonl`(35.0 MiB · 23,694페어)을 **줄 경계에서만** 나눠 각 조각이 `--max-bytes`(기본 12 MiB) 이하인 `dpo_train_balanced.part1.jsonl`(8,073행 · 12.00 MiB) · `part2.jsonl`(7,959행 · 12.00 MiB) · `part3.jsonl`(7,662행 · 11.15 MiB)로 저장합니다. 모든 줄이 유효한 JSON인지 확인하며 어떤 줄도 중간에서 자르지 않습니다.
- `cat dpo_train_balanced.part*.jsonl > dpo_train_balanced.jsonl`로 이어 붙이면 원본과 바이트 단위로 같습니다(SHA256 `f4a5effbf3ccfdec704caec9ae7144962d84d7afb2af062ee5364f8b3fe2e29197c97`, `--verify` → `MATCH: True`).

- `prompt`는 배정된 캐릭터 시트(`--sheet-format text|json`) + 레코드의 SFT 사용자 프롬프트(시트 기반 sample_line 페어는 시트 + 대사 요청)입니다.
- `--sheet-split train|eval_unseen|all`(기본 `all`)로 거르며, `--target-share`(기본 0.30, 권장 0.25~0.35)로 목표 비중을 바꿀 수 있습니다.

### Train vs Eval Unseen 누수 감사 (`scripts/audit_leakage.py`, v0.8.0)

```bash
python3 scripts/audit_leakage.py                              # 시트 80/20 + SFT 재구성 감사
python3 scripts/audit_leakage.py --threshold 0.95 --json audit_report.json   # 기준 초과 시 경고 + exit code 2
python3 scripts/audit_leakage.py \
  --sft-train dist/sft_sheet_train_openai.jsonl \
  --sft-eval dist/sft_sheet_eval_unseen_openai.jsonl         # 실제 SFT 파일 직접 감사
```

- 표준 라이브러리만 사용합니다. `sheets`(80 vs 20 시트 문서)와 `sft`(`--sft-train/--sft-eval` 또는 `data/`의 `sample_line` + 배정 `chosen` 재구성)를 감사합니다.
- 지표: 완전 일치 중복(`exact_overlap`) · 문자 3/4-gram·어절 3/4-gram 겹침률(eval n-gram이 train 코퍼스에 등장하는 비율, `containment_pct`) · 최고 유사도 Top-5 쌍(Jaccard(어절 3-gram, 문자 3-gram)와 `SequenceMatcher` 비율).
- `--json PATH`로 전체 리포트를, `--md PATH`로 사람이 읽는 분류 리포트를 저장하고, 최고 유사도가 `--threshold`(v1.0.0 기본 **0.92**)를 넘거나 완전 중복이 있으면 경고를 출력하고 종료 코드 2로 끝납니다.
- v1.0.0부터 `flagged_pairs`(임계치 이상 모든 쌍, 분류 태그 포함)와 `classification_summary`를 리포트에 담습니다. 기본 0.92 실행은 SFT 의도된 병렬 말투 변이 7쌍(최고 0.9630) 때문에 경고·exit code 2로 끝나는 것이 정상이며, 이는 감사가 낮춘 임계치에서 실제로 작동한다는 뜻입니다.

**v1.6.0 실측 감사 결과 (임계치 0.92, 있는 그대로 — `eval/LEAKAGE_REPORT.md`)**

| 범위 | 표본 | 완전 중복 | char 3-gram | char 4-gram | 어절 3-gram | 어절 4-gram | 최고 유사도 | 0.92 이상 쌍 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `sheets` (시트 80 vs 20) | 100 시트 | 0 | 83.64% | 75.75% | 42.13% | 33.53% | 0.8512 (`cs093` vs `cs016`) | 0 |
| `sft` 재구성 (sample_line + 배정 chosen) | train 8,882 / eval 1,858 | 0 | 92.22% | 80.48% | 22.31% | 12.03% | 0.9630 (`s0136_casual_blunt@cs086` vs `s0136_senior_blunt@cs047`) | **7** |

- 7쌍 분류(v1.6.0): 전부 `parallel_style_variation` **7쌍**(같은 `group_id` 병렬 레코드가 서로 다른 style의 시트 스플릿으로 나뉜 의도된 말투 변이 — 예: `s0136_casual_blunt` vs `s0136_senior_blunt`, `p0053_dialect_gyeongsang` vs `p0053_dialect_jeju`). v1.4.2에서 다른 트랙의 템플릿 준중복 23쌍(`punctuation_only_repetition` 3 + `near_duplicate_template_repetition` 20, 최고 0.9863)을 실제 상황 디테일이 담긴 표현으로 재작성해 30→7쌍으로 낮췄습니다(완전 중복 0건). v1.4.3에서도 스타일 첫 단어·`avoid_examples` 끝말·spoken 웃음/물결표를 정비한 뒤 임계치 0.92 기준 7쌍(최고 0.9630)·0.95 기준 2쌍·0.90 기준 19→18쌍을 유지합니다. v1.4.4에서도 방언 `region`·`formal_deferential` 끝맺음을 정리한 뒤 같은 7쌍(최고 0.9630)·0.95 2쌍·0.90 18쌍이었고, v1.5.0에서 108건 사람 검수를 반영한 뒤 같은 7쌍(최고 0.9630)·0.95 2쌍·0.90 18쌍이었고, v1.5.1에서 역할 반전 981레코드를 교정한 뒤에도 같은 7쌍(최고 0.9630)·0.95 2쌍·0.90 18쌍(신규 0)이었고, v1.5.2에서 잔여 역할 반전·질문 이탈 95건을 교정한 뒤에도 같은 7쌍(최고 0.9630)·0.95 2쌍·0.90 18쌍(신규 0)이었고, v1.5.3·v1.5.4·v1.5.5 Cycle 감사(avoid 반복 가족 축소·생성형 응대자 화법 150건 교정 등) 이후에도 같은 7쌍(최고 0.9630)·0.95 2쌍·0.90 18쌍(신규 0)이었고, v1.5.6 Cycle 5 감사(직업 템플릿 누수 45건 교정·avoid 0.9+ 189쌍 교체·첫 토큰 2,295항목 분산) 이후에도 같은 7쌍(최고 0.9630)·0.95 2쌍·0.90 18쌍(신규 0)이며 SFT char3/char4/word3/word4는 v1.5.6 기준 92.22% · 80.48% · 22.31% · 12.03%입니다. `eval/LEAKAGE_REPORT.md`·`eval/leakage_report_v1.json`에 전수 공개합니다.

### 2계층 블라인드 평가셋 (`eval/unseen_60_rubric.jsonl` + `eval/RUBRIC.md`, v0.8.0)

- `eval/unseen_60_rubric.jsonl`은 `eval_unseen` 시트 **20종 × 3상황 = 정확히 60건**입니다(`eval_id`: `rub_cs081_01`~`rub_cs100_03`, 시트당 정확히 3건).
- 각 레코드 필드: `eval_id`, `sheet_id`, `style`, `worldview`, `situation`, `intent`, `sheet_summary`(system 주입용 시트 텍스트), `reference_hint`(정답 기준), `rubric_criteria`(규칙 준수 + **성격 반영도·구어 자연스러움·관계/호흡 일관성·세계관 몰입도** 1~5점 앵커), `disqualifiers`(즉시 0점 금기어·금지 호칭·현대 슬랭).
- **1차 채점**은 `scripts/eval_sheet.py --predictions preds.jsonl --sheet-split eval_unseen --json report_tier1.json`으로 규칙(금기어 0% · 종결어미 100% · 호칭 100% · 길이 초과 0%)을 자동 채점하고, **2차 채점**은 `eval/RUBRIC.md`의 LLM-as-a-Judge/인간 블라인드 절차(익명화·독립 2회·무작위 순서·프롬프트 예시·집계표)를 따릅니다.

### 캐릭터 시트 자동 채점기 (`scripts/eval_sheet.py`, v0.7.0)

```bash
python3 scripts/eval_sheet.py --self-test                         # chosen vs rejected 비교 표
python3 scripts/eval_sheet.py --self-test --json report.json
python3 scripts/eval_sheet.py --predictions preds.jsonl           # 예측 JSONL 채점
python3 scripts/eval_sheet.py --predictions preds.jsonl --sheet-split eval_unseen --json report.json
```

예측 JSONL은 한 줄에 `{"sheet_id": "cs001", "text": "..."}` (`{"id","pred"}` 별칭 허용) 형식입니다.

| 지표 | 계산 방식 | 목표(chosen) |
| --- | --- | --- |
| **금기어 검출률** | `taboo_words` 또는 `addressing_rules.forbidden_terms`가 텍스트에 포함된 비율 (현대 슬랭 검출률 별도 집계) | **0.0%** |
| **종결어미 일치율** | 마지막 문장이 `allowed_endings`로 끝나고 `forbidden_endings`로 끝나지 않는 비율 | 100.0% |
| **호칭 준수율** | `forbidden_terms` 미사용 + 유효 호칭(`self_term`/`target_term`) 1개 이상 사용 비율 | 100.0% |
| **문장 길이 분포** | 평균·중앙값·p95·`max_sentence_chars` 초과율 | 초과율 0.0% |

`--self-test`는 100종 `sample_line`(chosen)과 DPO 합성 오답(rejected)을 같은 채점기로 비교합니다: chosen은 금기어 0.0%·종결어미 100.0%·호칭 100.0%·길이 초과 0.0%, `wrong_addressing`은 호칭 준수 0.0%, `taboo_word`는 금기어 검출 100.0%, `modern_slang`은 슬랭 검출 100.0%, `ending_mismatch`는 종결어미 일치 0.0%(전부 검출)입니다. 실제 `avoid_examples` 표본 300건은 99.7%가 위반으로 잡힙니다.

### 치환자·조사 보존 검증기 (`scripts/eval_placeholders.py`, v0.9.0~v1.0.0)

표준 라이브러리만으로 `data/generative/placeholder_josa_v9.jsonl`의 치환자·UI 태그·조사 쌍을 검증하고, v1.0.0부터 한국어 조사·미치환 잔재·대괄호 태그 정밀 검사를 추가했습니다.

```bash
python3 scripts/eval_placeholders.py                    # 데이터셋 120건 정합성 검사 (누락·변형 0건이면 rc 0)
python3 scripts/eval_placeholders.py --self-test        # 데이터 정합성 + gold 100% + probe 5종 + v1.0.0 정밀 probe + 전체 스캔
python3 scripts/eval_placeholders.py --scan-all --json scan_report.json  # data/ 10,966건(데이터 10,866 + 시트 100)·텍스트 13,452개 전수 스캔
python3 scripts/eval_placeholders.py --predictions preds.jsonl --show-violations 20 --json report.json
```

- v1.0.0 추가 검사: ⑴ 받침 유무에 따른 한글 명사 뒤 조사 오용(`학생를`·`친구을`·`회사으로`·`물으로`·`선생님가`·`학생는` 검출, `학생을`·`친구를`·`회사로`·`물로`·`선생님이`·`사과는`·`아이가`·`진로를` 오탐 0) — `'는'` 뒤받침 불일치는 관형사형(`먹는`)과 구분이 어려워 기본 명사 목록 + 호출자 `known_nouns`에 한해 경고합니다. ⑵ 미치환 잔재(`은(는)`·`이(가)`·`을(를)`·`과(와)`·`(으)로`·`{{...}}`·`allow_placeholders=False`일 때 `{token}`) 검출. ⑶ 대괄호 UI 태그(`[b]`·`[color=red]`)와 꺾쇠 태그의 열림/닫힘·불일치 검출.
- `--scan-all` 전수 스캔 결과: 파일 41개 · 레코드 10,966건(데이터 10,866 + 시트 100) · 텍스트 필드 13,452개 · **오류 0건**.
- `--self-test`: 기존 probe(치환자 삭제·변형·단일 조사·UI 태그 변형·중괄호 깨짐 100% 검출) + v1.0.0 probe(조사 오용 6/6·정상 0오탐, 잔재 4/4, 태그 4/4·정상 0오탐, 샘플 명사 치환 검사, 전체 데이터 스캔 0건) 모두 PASS.

- 검사 항목: 치환자·UI 태그 보존율, 중괄호/태그 짝, 치환자·닫는 태그 뒤 가변 조사 5종 쌍(`은/는`·`이/가`·`을/를`·`과/와`·`으로/로`) 형식 정합성, 단일 조사(`{player}는`)·잘못된 쌍(`{player}은/를`) 검출, `situation`의 받침 유무 힌트 일치.
- `--self-test` probe: 치환자 삭제·치환자 변형·단일 조사 깨뜨림·UI 태그 변형·중괄호 깨짐을 각각 **100% 검출**(120/120, 태그 38/38)합니다.

### 소형 모델 베이스라인 (`eval/run_baseline.py` · `eval/BENCHMARK.md`, v0.9.0 — 미실행 TBD)

- **아직 미실행(TBD)**: 이 저장소를 준비한 환경에는 GPU가 없어 4B~8B 모델의 실제 점수는 산출하지 못했습니다. `eval/BENCHMARK.md`의 결과표는 추정치 없이 **TBD 템플릿**으로 비워 두었습니다.
- `eval/run_baseline.py`는 `eval/unseen_60_rubric.jsonl`(60건) 또는 `eval_unseen` 시트 20종을 대상으로 base / LoRA SFT / SFT+DPO LoRA 응답을 생성하고 `scripts/eval_sheet.py` Tier 1 지표로 채점해 Markdown 표를 출력합니다.
- PyTorch 미설치 환경에서도 구성 검증 가능:

```bash
python3 eval/run_baseline.py --dry-run                        # rubric60 60건, 설치 없이 데이터·프롬프트 검증
python3 eval/run_baseline.py --suite eval_sheets20 --dry-run  # eval_unseen 20시트
# GPU 환경: Qwen/Qwen2.5-7B-Instruct + LoRA 어댑터 예시
python3 eval/run_baseline.py --model Qwen/Qwen2.5-7B-Instruct \
  --sft-adapter runs/sft_lora --dpo-adapter runs/sft_dpo_lora \
  --out-dir eval/baseline_runs/qwen25_7b --json eval/baseline_runs/qwen25_7b/report.json
```

- **미실행(TBD) 결과표 템플릿** (`eval/unseen_60_rubric.jsonl` 60문항 · 실행 후 채워 넣음):

| 모델 | 변형 | 표본 | 금기어 검출률 | 슬랭 검출률 | 종결어미 일치율 | 호칭 준수율 | 길이 초과율 | 전체 위반률 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Qwen2.5-7B-Instruct | Base (학습 전) | 60 | TBD | TBD | TBD | TBD | TBD | TBD |
| Qwen2.5-7B-Instruct | + LoRA SFT | 60 | TBD | TBD | TBD | TBD | TBD | TBD |
| Qwen2.5-7B-Instruct | + SFT + DPO | 60 | TBD | TBD | TBD | TBD | TBD | TBD |
| Gemma-2-9B-it | + SFT + DPO | 60 | TBD | TBD | TBD | TBD | TBD | TBD |

- 실행 순서·권장 하이퍼파라미터(LoRA r=16/alpha=32, SFT lr 1e-4, DPO beta 0.1 등)·TBD 결과표는 `eval/BENCHMARK.md`를 참고하세요.

### GPU 없는 외부 LLM 예측 채점 (`scripts/eval_predictions.py`, v1.0.0)

```bash
python3 scripts/eval_predictions.py --predictions my_model_predictions.jsonl \\
  --json my_model_report.json --out my_model_report.md --show-violations 20
python3 scripts/eval_predictions.py --predictions tests/fixtures/eval_predictions_smoke.jsonl --show-violations 10
```

- 예측 형식: `{"id": "rub_cs081_01", "response": "..."}`(`eval_id`/`rubric_id`, `text`/`pred`/`output`/`content` 별칭, `sheet_id`+`task_index` 1~3, 선택 `model` 등 메타데이터) — 자세한 내용은 `eval/PREDICTIONS_FORMAT.md`.
- `scripts/eval_sheet.py`의 `evaluate_items()`를 그대로 호출해 금기어·슬랭 검출률, 종결어미 일치율, 호칭 준수율, 길이 초과율, 전체 위반률을 계산하고, `scripts/eval_placeholders.py`로 태그·잔재·조사 정합성을 별도 검사해 **결합 통과율**과 style별 통과율을 출력합니다.
- 스모크 픽스처 `tests/fixtures/eval_predictions_smoke.jsonl`(6건): 매칭 6/6 · 금기어 검출 16.7%(1/6) · 종결어미 일치 66.7%(4/6) · 호칭 100.0% · 정합성 83.3%(5/6) · 결합 통과 50.0%(3/6). 이는 채점기 검증용 합성 데이터이며 실제 모델 점수가 아닙니다. `eval/BENCHMARK.md`의 모델 점수 표는 여전히 **TBD**입니다.

### 게임 엔진용 프롬프트 프리셋 (`scripts/export_game_prompts.py`, v1.0.0)

```bash
python3 scripts/export_game_prompts.py --split all --out dist/game_prompts.json
python3 scripts/export_game_prompts.py --split eval_unseen --examples 4 --out dist/game_prompts_eval_unseen.json
python3 scripts/export_game_prompts.py --sheet-ids cs001,cs006,cs016,cs025,cs031,cs052,cs069,cs081,cs084,cs090,cs093,cs100 \
  --examples 4 --out examples/game_prompts_sample.json
```

- 캐릭터 시트 렌더링 + 같은 `style`의 실제 대사 예시 3~5개(기본 4개; rewrite 트랙 우선, 서로 다른 상황 `group_id`에서 결정적 선택) + 출력 규칙(호칭·허용/금지 종결어미·금기어·최대 길이)을 하나의 `system_prompt`로 묶습니다.
- 출력 JSON: `schema: "ko-maltu-db-game-prompts"`, `prompts[]`에 `sheet_id`·`split`·`style`·`rules`·`few_shot_examples`·`system_prompt`. `--md-out`으로 Markdown 미리보기도 가능합니다. Unity/Unreal/Godot의 system prompt 또는 LLM API에 파인튜닝 없이 바로 사용합니다.
- 추적 샘플 `examples/game_prompts_sample.json`: 12시트(train/eval_unseen 혼합) × 4예시, 약 54KB(`prompt_count: 12`, `data_version: v1.6.1`). `dist/`는 `.gitignore` 대상이므로 샘플은 `examples/`에 둡니다. `--out` 기본값은 하위 호환을 위해 `dist/game_prompts.json`을 유지합니다.

### 릴리즈 diff 자동화 (`scripts/release_diff.py`, v1.0.0)

```bash
python3 scripts/release_diff.py --prev-ref v0.9.0 --to-version v1.0.0 \\
  --out eval/archive/release_diff_v1.0.0.md --json eval/archive/release_diff_v1.0.0.json
python3 scripts/release_diff.py --prev-stats prev_stats.json --prev-sha256 prev_SHA256SUMS
python3 scripts/stats.py --json stats_snapshot.json --version v1.0.0   # 스냅샷 저장
```

- 비교: 전체 레코드·트랙별(A 리라이트 / B 생성형 / C 멀티턴 대화·턴) 증감, 상황·말투·파일·시트 수, style/tension/emotion/provenance 분포 변화(변경 항목만 표), `data/SHA256SUMS` 기준 추가/삭제/변경/동일 파일.
- `v0.9.0 → v1.0.0` 결과(`eval/archive/release_diff_v1.0.0.md`): 전체 10,640 → 10,640(0), 모든 분포 동일, provenance만 `(미기재)` 10,640 → `synthetic_edited` 10,640, 38개 파일 전부 변경(추가·삭제 0). 이 Markdown을 v1.0.0 GitHub Release 노트에 첨부합니다.

### Few-shot 프롬프트 빌더

```bash
python3 scripts/build_fewshot.py --style casual_friend --limit 3
python3 scripts/build_fewshot.py --style polite_warm --domain work --limit 2
python3 scripts/build_fewshot.py --style casual_friend --category "약속 취소" --limit 3
python3 scripts/build_fewshot.py --style casual_friend --list-filters
python3 scripts/build_fewshot.py --style polite_neutral --limit 3 \
  --base-text "오늘 약속 30분 늦을 것 같아요." --out prompt.md
```

각 예시의 `base_text` → `text` 쌍과 함께 `avoid_examples`를 **피해야 할 표현(negative anchor)**으로 넣은 LLM 프롬프트를 출력합니다. 같은 `group_id`에서는 한 예시만 골라 상황 다양성을 확보합니다.

### Hugging Face 패키징

```bash
python3 scripts/export_hf.py             # dist/ko_maltu_db.jsonl(리라이트 5,000건 병합) + native_ko_v1.jsonl(4,600건)·conversations_v1.jsonl(1,040대화) 병합본 + dist/README.md, dist/SHA256SUMS
python3 scripts/export_hf.py --provenance synthetic_edited   # v1.0.0: provenance 필터 (human,synthetic_edited,synthetic_raw 또는 all)
```

`dist/`는 `.gitignore` 대상입니다. `dataset_card/README.md`의 YAML 메타데이터 카드가 `dist/README.md`로 복사되므로, Hugging Face 계정/토큰이 준비되면 `dist/` 폴더를 그대로 데이터셋 저장소로 업로드하면 됩니다.

```python
from datasets import load_dataset
ds = load_dataset("haideloong-cyber/ko-maltu-db")                         # default config → ko_maltu_db.jsonl (train)
gen = load_dataset("haideloong-cyber/ko-maltu-db", "generative")        # native_ko_v1.jsonl (train)
sft = load_dataset("haideloong-cyber/ko-maltu-db", "sft_openai")        # sft_openai.jsonl (train)
rub = load_dataset("haideloong-cyber/ko-maltu-db", "unseen_60_rubric")   # unseen_60_rubric.jsonl (eval)
```

- **HF `configs` 16종 (v1.2.0 갱신, v1.6.1 기준 유지)**: `default` · `generative` · `multiturn` · `long_horizon_v11`(26대화 · 240턴) · `emotion_matrix_v11`(100) · `noise_oof_defense_v11`(100) · `character_sheets_train` · `character_sheets_eval_unseen` · `sft_openai` · `sft_sharegpt` · `sft_sheet_train_openai` · `sft_sheet_eval_unseen_openai` · `dpo_stage1_translationese` · `dpo_stage2_sheet_compliance` · `dpo_eval_unseen_balanced` · `unseen_60_rubric`. 실제 HF 저장소 루트에 올라가 있는 JSONL 16개와 1:1입니다. v1.4.4에서 추가한 `dpo_train_balanced.part1~3.jsonl`은 병합용 분할 조각이라 `configs`에 넣지 않았습니다(v1.5.1에서 역할 반전 978건, v1.5.2에서 잔여 95건 교정을 반영해 내용·SHA256을 갱신). 전체 표와 행 수는 `dataset_card/README.md`(→ `dist/README.md`)에 있습니다.

### 인간 검수 골든 시트 & `provenance: human` 반영 (v1.0.1)

```bash
# 1) 사람이 eval/human_golden_candidates_styles_108.csv 의 approved / edited_text 를 채운 뒤
python3 scripts/apply_human_golden.py --input eval/human_golden_candidates_styles_108.csv --dry-run
python3 scripts/apply_human_golden.py --input eval/human_golden_candidates_styles_108.csv
python3 scripts/validate.py && python3 -m unittest discover -s tests
```

- `eval/human_golden_candidates_styles_108.csv`·`.md`: 36개 말투 × 3건 = **108건** 검수 시트(rewrite 1 + generative 2, 채널·도메인·페르소나·지역·상황 다양성 확보). **v1.5.0에서 108/108 검수 완료** — `approved=TRUE`, `edited_text` 14건, `reviewer=human_kimjaehyeon`, `current_provenance=human`, `current_reviewed_by_native=true`이며 `scripts/migrate_v1_5_0.py`로 반영·재현합니다.
- `scripts/apply_human_golden.py`: 승인된 레코드만 `provenance: "human"`·`reviewed_by_native: true`로 바꾸고(선택 `edited_text`로 `text` 교체) `data/SHA256SUMS`를 갱신합니다. 승인 0건이면 종료 코드 2로 거부, 오류가 있으면 무수정 종료 코드 1, `--dry-run`은 계획만 출력합니다. 멱등이며 미승인 행은 건드리지 않습니다.
- `scripts/migrate_v1_5_0.py`: 108건 검수 결과(14건 `text` 교체 + 108건 `provenance: "human"`·`reviewed_by_native: true` + 두 시트 동기화)를 반영하는 v1.5.0 마이그레이션(`--check` 멱등).
- `scripts/migrate_v1_5_1.py`: v1.5.1 역할 반전 교정(978 text + Track C participants 3 + human 8건 `review_notes`) — `--check` 멱등.
- `scripts/migrate_v1_5_2.py`: v1.5.2 잔여 역할 반전·질문 이탈 교정(95 text: seed customer_support 75 + protest_vs_apology 3 + ask_vs_offer 1 + rewrite 이탈 9 + generative customer_support 7 + human 1건 `review_notes`) — `--check` 멱등.
- `scripts/migrate_v1_6_0.py`: v1.6.0 Cycle 9 감사 교정 — `OPENING_RULES_160`(54규칙 · 무거운 첫 어절 `약속/감정은/우리/쉬는 날/병원/중고거래/부모님/회의/회식/회사/주문한/주차/지난/어제…`와 첫 글자 `지/회/주/부/중`을 자연 변주 → avoid 첫 어절 top-1 `업무` 127(0.62%) · 첫 글자 top-1 `이` 279(1.36%) · 고유 첫 어절 2,232 · 고유 첫 글자 421) · 14자 끝말 캡(≤36·파일 내 10)은 `migrate_v1_5_9.all_tail_variants()` 승계 가드 — `--check` 멱등.
- `scripts/audit_v1_6_0.py`: v1.6.0 감사 스캐너 — `scan_taboo_fallback_variety`(상황 인지 fallback 1,396쌍(71.2%) · 807문장 · 적격 시트 78/78 · 전체 문장 1,130종 · 최대 반복 6 · 과인 170쌍/67종/6; v1.6.0은 장면 문장 풀을 일반 풀보다 먼저 보도록 귀속 교정) · `scan_wrong_addressing_vocatives`(호명 접두 607쌍 · `당신` 166 · `귀하` 127 · 18종) · `scan_avoid_tail_caps`(14자 끝말 최대 36 · 끝말 5,196종 · 40 초과 0 · 파일 내 10) + v1.5.9 스캐너 승계 → `eval/audit_v1_6_0_summary.json`.
- `scripts/migrate_v1_5_9.py`: v1.5.9 Cycle 8 감사 교정 — `OPENING_RULES_159`(129규칙 · 무거운 선두 구 `그/새/배달/시장/시험/내주/배우자/한·옛·위·앞서` 자연 변주 → avoid 첫 어절 top-1 `약속` 163(0.80%) · 첫 글자 top-1 `지`·`회` 342(1.67%) · 고유 첫 어절 2,176) · `EXTRA_TAIL_VARIANTS_159`(42종 214변주 · `TAIL_KEEP_TARGET` 36 · `TAIL_CAP` 40 → 14자 끝말 최대 36 · 40 초과 0 · 파일 내 10) — `--check` 멱등.
- `scripts/audit_v1_5_9.py`: v1.5.9 감사 스캐너 — `scan_taboo_fallback_variety`(상황 인지 fallback 697쌍 · 353문장 · 78시트 · 전체 문장 761종 · 최대 반복 13) · `scan_wrong_addressing_vocatives`(호명 접두 466쌍 · `당신` 134 · `귀하` 103 · 18종) · `scan_avoid_tail_caps`(14자 끝말 최대 36 · 40 초과 0 · 파일 내 10) + v1.5.8 스캐너 승계 → `eval/audit_v1_5_9_summary.json`.
- `scripts/migrate_v1_5_8.py`: v1.5.8 Cycle 7 감사 교정 — `FAMILY_REPLACE_TEMPLATES`(avoid 0.9+ 잔여 23쌍 교체, `FAMILY_KEEP_IDS` g4003·g4005 유지, AI 회귀 보존 파일 `in_character_refusal_v9.jsonl` 무수정) · `TAIL_VARIANTS`(14자 끝말 반복 50 초과 98종을 자연 변주 586종으로 재분산 → 전역 최대 60→50, 파일 내 10 유지, 골드 0.9+ 가드) — `--check` 멱등.
- `scripts/audit_v1_5_8.py`: v1.5.8 감사 스캐너 — `scan_taboo_fallback_variety`(문맥 fallback 1,960쌍 · 문장 395종 · 최대 반복 15 · `과인이 이리 말하노라.` 0) · `scan_avoid_tail_caps`(14자 끝말 최대 50 · 파일 내 10) + v1.5.7 스캐너 승계 → `eval/audit_v1_5_8_summary.json`.
- `scripts/migrate_v1_5_7.py`: v1.5.7 Cycle 6 감사 교정 — `FAMILY_REPLACE_TEMPLATES`(avoid 0.9+ 63쌍 교체, `FAMILY_KEEP_IDS` g4003·g4005 유지) · `START_REBALANCE_157`(선두 어절 `다음`/`해당`/`배달` 변주 458) · `FIRST_CHAR_REBALANCE_157`(첫 글자 `이/아/오` 자연 변주 816) · `MARKER_PREPEND_157`(문어체 문장 담화 표지 32종 · 해시 1/4 = 187항목 — `in_character_refusal_v9.jsonl` 제외) — `--check` 멱등.
- `scripts/audit_v1_5_7.py`: v1.5.7 감사 스캐너 — `scan_taboo_slot_quality`(호환 슬롯 치환 43 · 비호환 0 · 문맥 fallback 1,998 · 구 고정 종결 0) + `audit_v1_5_6.py`의 직업 템플릿 누수·응대자 화법·Track C/F·avoid·DPO·시트 품질 지표 승계.
- `scripts/migrate_v1_5_6.py`: v1.5.6 Cycle 5 감사 교정 — `LEAK_TEXT_FIX`(직업 템플릿 누수 45: taxi_driver 34 · market_merchant 10 · parttime_clerk 1, human `p0120` 포함) · `FAMILY_REPLACE_TEMPLATES`(avoid 0.9+ 189쌍 교체, `FAMILY_KEEP_IDS` g4003·g4005 유지) · `START_REBALANCE_156`(첫 어절·첫 글자 2,295항목 분산) — `--check` 멱등.
- `scripts/audit_v1_5_6.py`: v1.5.6 감사 스캐너 — `scan_job_template_leaks`(직업 페르소나 템플릿 누수 0건 · 과거 불량 샘플 검출) + `audit_v1_5_5.py`의 응대자 화법·Track C/F·avoid·DPO·시트 품질 지표 승계. `--json` 요약 저장.
- `scripts/migrate_v1_5_5.py`: v1.5.5 Cycle 4 감사 교정 — `GEN_TEXT_FIX`(150, human `g3943` 포함 · human `review_notes`·검수 시트·골든 동기화) · `TURN_FIX`(m0952·m0660 4턴 필드) · `FAMILY_REPLACE_TEMPLATES`(avoid 0.9+ `-들`/`진행` 반복 가족 452건 교체, `FAMILY_KEEP_IDS` g4003·g4005 유지) · `START_REBALANCE`(`'주말'` 시작 785항목 변주) — `--check` 멱등.
- `scripts/audit_v1_5_5.py`: v1.5.5 정제 탐지기 — `scan_responder_role_generative`(4규칙 + 오탐 제외, 과거 불량 샘플 21건 중 20건 검출 · 현재 0) · `scan_track_c`(신규 `repeated_turn_opener_3plus`) · `scan_track_f` · `scan_avoid_similarity` · `scan_dpo_metrics` · `scan_dpo_sheet_quality`(유형별 `over_max`·위반 미검출). `--json` 요약 저장.
- `scripts/migrate_v1_5_4.py`: v1.5.4 Cycle 3 감사 교정 — `REWRITE_TEXT_FIX`(11) · `GEN_TEXT_FIX`(44) · `BASE_FIX_GROUP`(p0026 18건) · `RESPONSE_FIX`(adv0090) · `TURN_FIX`(m0088·m0935) · `AVOID_FIX`(10) · `AVOID_PREFIX_DROP`(2,448건 머리말 제거) — `--check` 멱등.
- `scripts/audit_v1_5_4.py`: v1.5.4 일반화 탐지기(역사 기준선) — `scan_experience_flip`(경험 주체 역전) · `scan_rewrite_role_reversal` · `scan_responder_role_generative`(v1.5.4 시점 잔여 68건/43그룹 기준선; v1.5.5 교정 후 구 스캐너 잔여 18건은 오탐) · `scan_track_c` · `scan_track_f` · `scan_avoid_similarity` · `scan_dpo_metrics`. `--json` 요약 저장.
- `scripts/migrate_v1_5_3.py`: v1.5.3 Cycle 2 감사 교정 — `AVOID_FIX`(중복 268 + 오탐 5) · `TEXT_FIX`(rewrite 이탈 42 + Track E 3) · `TURN_FIX`(Track D lh0011·lh0015 2대화) · `RESPONSE_FIX`(Track F 4) · `INPUT_FIX`(Track F 1) — `--check` 멱등.
- `scripts/build_human_golden_regression.py`: 검수 108건 골든 회귀 스냅샷 `data/human_regression/golden_108_v1.5.1.jsonl` 빌더(`--check` OK).
- `scripts/generate_charts.py`: `docs/assets/*.svg` 차트 4종(순수 SVG, 표준 라이브러리만, `--check` OK).
- `eval/unseen_60_reference.csv`·`.md`: `eval/unseen_60_rubric.jsonl` 60문항 평가 프롬프트 레퍼런스.
- 전체 절차·주의 사항은 **`eval/HUMAN_GOLDEN_GUIDE.md`**를 참고하세요. 후보 재생성은 `python3 scripts/build_human_golden_candidates.py`(`--check`로 최신 확인)입니다.

### 빠른 검수 시트 30건 (`eval/human_golden_quick30.csv`·`.md`, v1.3.2)

```bash
# 1) 사람이 eval/human_golden_quick30.csv 의 approved / edited_text 를 채운 뒤
python3 scripts/apply_human_golden.py --input eval/human_golden_quick30.csv --dry-run
python3 scripts/apply_human_golden.py --input eval/human_golden_quick30.csv
```

- 실전 핵심 말투 10종 × 3건 = **30건** 축약 시트입니다(108건 시트와 같은 열 구성). **v1.5.0에서 30/30 `approved=TRUE`**(직접 수정 8건), `current_provenance: human`이며 108건 시트의 검수 열을 그대로 비춥니다.
- 선정 말투: `polite_warm` · `polite_neutral` · `formal_soft` · `casual_friend` · `casual_playful` · `casual_blunt` · `senior_blunt` · `customer_support` · `empathy_care` · `chat_short`.
- 재생성/검증: `python3 scripts/build_human_golden_quick30.py --check`

### 데이터 체크섬

```bash
sha256sum -c data/SHA256SUMS
```

### v0.2.0 마이그레이션

```bash
python3 scripts/migrate_v0_2_0.py --check   # 변경 예정만 확인
python3 scripts/migrate_v0_2_0.py           # 적용(여러 번 실행해도 동일)
```

## 자동 검증 (GitHub Actions)

`.github/workflows/validate.yml`이 `main` 브랜치 `push`와 모든 `pull_request`에서 실행되어 다음을 확인합니다.

1. `python3 scripts/validate.py` — `data/` 아래 전체 JSONL 검증 + Actions Summary(도메인·채널 분포) 기록
2. `python3 -m unittest discover -s tests -v` — 검증기·평가 하네스 단위 테스트 실행
3. `python3 scripts/stats.py --summary` — 3트랙 통계(요약·분포·tension·style_shift·채움률·부족 스타일 Top 5)를 Actions Summary에 append

워크플로는 `actions/checkout@v5`, `actions/setup-python@v6`(Node 24), Python 3.12를 사용합니다. 새 데이터 파일을 추가해도 `data/` 아래에 두기만 하면 자동으로 검사 대상에 포함됩니다.
