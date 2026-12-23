# ko-maltu-db (한국어 사람 말투 병렬 데이터셋)

![Validate Dataset](https://github.com/haideloong-cyber/ko-maltu-db/actions/workflows/validate.yml/badge.svg)
![version](https://img.shields.io/badge/version-v0.9.0-blue)
![license](https://img.shields.io/badge/data-CC--BY--4.0-green)

LLM·챗봇·창작 도구가 **번역투 없는 진짜 한국어 일상 말투**를 참고하고 변환할 수 있도록 만든 오픈소스 데이터셋입니다.
v0.6.0에서 3트랙 10,000건으로 확장했고, v0.8.0에서 희소 구간을 보강(+200 생성형 · +40 멀티턴)했으며, v0.9.0에서 실전 투입력 샤드(+160 초단문·리액션 · +120 치환자·조사 보존 · +120 모름/거절)를 더해 **총 3트랙 10,640건(36개 데이터 파일)**이 되었습니다: 같은 의도를 여러 말투로 나란히 담은 **트랙 A 리라이트**(5,000건 · 299개 상황), `base_text` 없이 상황·의도에서 곧바로 한국어 원어민 대사를 생성하는 **트랙 B 순수 생성형**(4,600건), 감정·긴장 변화에 따라 말투가 흔들리는 **트랙 C 멀티턴 대화**(1,040대화 · 3,312턴)입니다.
v0.7.0에서는 3트랙 데이터 위에 **가상 캐릭터 시트 100종(80 train / 20 eval_unseen)**을 추가하고, 시트를 `system` 프롬프트에 주입하는 SFT 확장(`--with-sheet`), `avoid_examples` 승격 + 시트 기반 합성 위반 오답 DPO 변환기(`scripts/export_dpo.py`), 4대 지표 자동 채점기(`scripts/eval_sheet.py`)를 도입했습니다.
v0.8.0에서는 실전 LoRA SFT + DPO 학습 전 리스크를 정리했습니다: **희소 구간 소폭 보강**(+200 생성형 · +40 멀티턴, 신규 샤드 2개), **DPO 리밸런싱**(시트 위반 반례 비중 **30.00%**, 27,463페어)과 **2단계 분리 출력**(`--stage 1|2|balanced|all`), **Train vs Eval Unseen 누수 감사**(`scripts/audit_leakage.py`), **2계층 블라인드 평가셋 60건**(`eval/unseen_60_rubric.jsonl` + `eval/RUBRIC.md`)입니다.
v0.9.0에서는 게임 등 실전 투입에 필요한 3종 샤드를 추가했습니다: **초단문·리액션·말줄임** 160건(`data/generative/short_reactions_v9.jsonl`), **치환자·UI 태그·조사 쌍 보존** 120건(`data/generative/placeholder_josa_v9.jsonl`)과 자동 검증기(`scripts/eval_placeholders.py`), **AI 말투 회귀 방지용 모름/거절** 120건(`data/generative/in_character_refusal_v9.jsonl`), 그리고 4B~8B 오픈 모델 **재현용 베이스라인 스크립트**(`eval/run_baseline.py`)·**미실행(TBD) 결과표 템플릿**(`eval/BENCHMARK.md`)입니다. 기존 데이터 33개 파일·시트 2개·워크플로는 수정하지 않았습니다.

기존 `SmileStyle`(2022)이 소규모 토이 데이터셋·비상업(CC-BY-NC) 라이선스였던 한계를 넘어, **상황·화자 관계·감정·실제 어미 규칙**까지 구조화하고 누구나 상업적으로도 쓸 수 있도록(데이터·문서 CC-BY-4.0, 코드 MIT) 설계했습니다.

## 특징

- **일상 대화 전반 커버**: 안부·부탁·거절·사과·칭찬·농담·불만·일정 조율·결제/예약·메신저 등 실제 자주 쓰는 상황 중심
- **병렬 구조 (`group_id`)**: 같은 의도의 발화를 여러 말투로 1:1 대응시켜 비교·Few-shot 프롬프팅·LoRA 학습에 바로 활용
- **2단계 분류 체계**: 16개 상위 `domain` enum + 정규화된 `category`(구분자 혼용 제거)
- **관계/상황 메타데이터**: `화자 관계`, `채널(대면/카톡/이메일)`, `감정`, `페르소나·지역`, `피해야 할 번역투(avoid_examples, 필수)`
- **Few-shot 도구 내장**: `avoid_examples`를 negative anchor로 포함한 프롬프트 생성기(`scripts/build_fewshot.py`)와 Hugging Face 패키징(`scripts/export_hf.py`)
- **경량 평가 하네스**: 표준 라이브러리만으로 도는 `scripts/eval_style.py` — `avoid_examples` 회피율·스타일 어미 적합도·`base_text` 복사 회피율을 `--self-test`와 `--predictions`로 채점
- **클린 라이선스**: 무단 크롤링 원문 대신 직접 작성·합성 후 검수를 거친 문장만 수록
- **3트랙 구조 (v0.4.0~, v0.6.0 확장)**: 리라이트(`rewrite`) + 순수 생성형(`generative`) + 멀티턴(`multiturn`). 생성형은 `situation`+`intent`→`text`, 멀티턴은 `turns`(2~4턴)와 턴별 `emotion`·`tension`·`style` 메타데이터를 담습니다
- **LoRA SFT 변환기**: 표준 라이브러리만으로 도는 `scripts/export_sft.py` — `--format openai`/`sharegpt`, `--tracks rewrite,generative,multiturn` 선택 변환(전체 10,640 샘플)
- **캐릭터 시트 100종 (v0.7.0)**: `data/sheets/`에 `cs001`~`cs080`(train 80) · `cs081`~`cs100`(eval_unseen 20). 세계관·관계·호칭 규칙·금기어·허용/금지 종결어미·최대 문장 길이·대표 대사(`sample_line`)를 구조화 (`schema/character_sheet.schema.json`)
- **시트 주입 SFT (`--with-sheet`)**: `scripts/export_sft.py`에 `--with-sheet`, `--sheet-format text|json`, `--sheet-split train|eval_unseen|all` 추가 — 레코드와 같은 말투의 시트를 `system`에 고정 주입
- **DPO 선호도 페어 변환기 (v0.9.0 갱신 · 리밸런싱 30% · 2단계 분리)**: `scripts/export_dpo.py` — 10,640건의 `avoid_examples`(**20,024개**)를 `rejected`로 승격하고, 시트 위반 반례 4종(`wrong_addressing`·`taboo_word`·`modern_slang`·`ending_mismatch`)을 **시트 `sample_line` 400쌍 + 실제 레코드 기반 8,182쌍 = 8,582쌍**으로 증강해 **총 28,606페어**(시트 위반 비중 **30.00%**, train 23,680 / eval_unseen 4,926)를 만듭니다. `--stage 1|2|balanced|all`로 번역투 전용(`dpo_stage1_translationese.jsonl`, train 16,576)·시트 준수 전용(`dpo_stage2_sheet_compliance.jsonl`, train 7,104)·리밸런싱 train/eval(`dpo_train_balanced.jsonl`·`dpo_eval_unseen_balanced.jsonl`)을 분리 출력합니다.
- **캐릭터 시트 자동 채점기**: `scripts/eval_sheet.py` — 금기어 검출률(목표 0.0%)·종결어미 일치율·호칭 준수율·문장 길이 분포(평균·중앙값·p95·`max_sentence_chars` 초과율), `--self-test`/`--predictions`/`--json`
- **누수 감사 (v0.8.0)**: `scripts/audit_leakage.py` — train vs eval_unseen 시트 80/20과 `sft_sheet_train_openai.jsonl` vs `sft_sheet_eval_unseen_openai.jsonl`(또는 `sample_line` + 배정 `chosen` 재구성)의 완전 일치 중복·문자/어절 3·4-gram 겹침률·최고 유사도 Top-5 쌍을 표준 라이브러리만으로 리포트(`--json`, `--threshold` 초과 시 경고·exit code 2)
- **2계층 블라인드 평가셋 (v0.8.0)**: `eval/unseen_60_rubric.jsonl` — `eval_unseen` 20시트 × 3상황 = **정확히 60건**, `eval/RUBRIC.md`에 1차 `eval_sheet.py` 규칙 채점 + 2차 LLM-as-a-Judge/인간 블라인드 채점 루브릭·프롬프트 예시
- **초단문·리액션·말줄임 샤드 (v0.9.0)**: `data/generative/short_reactions_v9.jsonl` — `g4201`~`g4360` **+160건**. 2~13자(중앙값 6자)의 진짜 초단문·추임새·말끊김·회피 대사. 36종 말투·14개 도메인·`tension` 4단계·70가지 감정. `features`에 `초단문`(160)·`리액션`(50)·`말줄임`(15)·`말끊김`(10)·`회피`(13) 표기(스키마 enum에 `초단문`·`말끊김`·`회피` 3종 하위 호환 추가)
- **치환자·조사 보존 샤드 + 검증기 (v0.9.0)**: `data/generative/placeholder_josa_v9.jsonl` — `g4361`~`g4480` **+120건**. `{player}`·`{item}`·`{place}`·`{npc}`·`{gold}`·`{quest}`·`{party}`·`{shop}`·`{boss}`·`{skill}`·`{monster}` 11종 치환자 276개, `<color=red>`·`<color=#ffd700>`·`<b>` UI 태그 38건(82태그), 조사 쌍 `은/는` 70·`을/를` 65·`으로/로` 44·`이/가` 41·`과/와` 22. 받침 유무 힌트는 스키마를 깨지 않도록 `situation` 괄호 설명으로 넣습니다. `scripts/eval_placeholders.py`가 누락·변형·조사 쌍 형식을 자동 채점합니다
- **AI 말투 회귀 방지용 모름/거절 샤드 (v0.9.0)**: `data/generative/in_character_refusal_v9.jsonl` — `g4481`~`g4600` **+120건**. 스마트폰·파이썬·주식·유튜브·AI 등 현대/세계관 밖 개념과 금지 화제(정체·개인정보·의료·로또 등)를 캐릭터답게 얼버무리거나 거절. `avoid_examples` 240개(76종)에 “죄송하지만 저는 AI로서…”, “파이썬은 프로그래밍 언어입니다.”, “도움이 되셨길 바랍니다.” 같은 전형적 AI 회귀 문장을 넣어 DPO 오답으로 바로 재활용됩니다
- **소형 모델 베이스라인 재현 스크립트·결과표 템플릿 (v0.9.0, 미실행 TBD)**: `eval/run_baseline.py` — `eval/unseen_60_rubric.jsonl` 60건 또는 `eval_unseen` 20시트로 base vs LoRA SFT vs SFT+DPO를 추론하고 `scripts/eval_sheet.py`로 채점해 Markdown 표를 출력합니다. `--dry-run`은 PyTorch 없이 구성만 검증합니다. GPU가 없어 **모델 점수는 아직 미실행(TBD)**이며 `eval/BENCHMARK.md`에 실행 명령·하이퍼파라미터·TBD 표를 정리했습니다

## 데이터 현황 (v0.9.0)

### 3트랙 요약

| 트랙 | 폴더 | 스키마 | 내용 | 건수 |
| --- | --- | --- | --- | ---: |
| **A · 리라이트** (`rewrite`) | `data/seed/`, `data/personas/` | `schema/maltu.schema.json` | 같은 의도의 병렬 변환 레코드(하위 호환 유지) | **5,000건** · 299개 상황 |
| **B · 순수 생성형** (`generative`) | `data/generative/` (`native_ko_v1` + `batch1`~`batch9` + `rare_v8` + `v9` 3종) | `schema/generative.schema.json` | `situation`+`intent` → 자연스러운 한국어 `text` | **4,600건** · 36종 말투 · 16개 도메인 |
| **C · 멀티턴** (`multiturn`) | `data/multiturn/` (`conversations_v1` + `batch1`~`batch5` + `rare_v8`) | `schema/multiturn.schema.json` | 2~4턴 대화 1,040개(총 3,312턴), `style_shift` 98.5% | **1,040대화 / 3,312턴** |
| **합계** | 36개 데이터 JSONL | | | **10,640건** |

- 트랙 B **`tension` 분포**: `low` 2,880 · `mid` 1,221 · `high` 332 · `explosive` 167
- 트랙 C **턴별 `tension` 분포**: `low` 1,797 · `mid` 1,204 · `high` 270 · `explosive` 41 · **`style_shift: true` 1,024/1,040 (98.5%)**
- 트랙 B 말투는 36종을 고르게 배분했고(v0.6.0까지 110~116), v0.8.0 희소 보강 200건으로 `customer_support` 35건 · 지역 방언 5종 각 33건을 더했으며, v0.9.0 3종 샤드(전체 36종 말투 커버)를 더해 스타일별 **120~163건**이 되었습니다.
- 트랙 C 턴 수 구성: 2턴 158대화 · 3턴 532대화 · 4턴 350대화(총 3,312턴)
- 리라이트 트랙(트랙 A)은 v0.5.0까지의 10개 파일에 v0.6.0 신규 샤드 5개(`everyday_ko_batch3`~`batch5`, `characters_and_dialects_v4`, `v5`)를 더해 **15개 파일**(`data/seed/` 9개 + `data/personas/` 6개)입니다.

### v0.9.0 실전 투입력 고도화 (신규 샤드 3개 — 기존 파일 무수정)

| 파일 | 건수 | 실측 구성 |
| --- | ---: | --- |
| `data/generative/short_reactions_v9.jsonl` | **+160건** (`g4201`~`g4360`) | 2~13자 초단문(중앙값 6자) · 36종 말투 · 14개 도메인 · `tension` low 103 / mid 33 / high 17 / explosive 7 · `spoken` 110 / `chat` 50 · 감정 70종 · `features` 초단문 160·리액션 50·말줄임 15·말끊김 10·회피 13 |
| `data/generative/placeholder_josa_v9.jsonl` | **+120건** (`g4361`~`g4480`) | 치환자 11종 276개 · UI 태그 38건(82태그: `<color=red>`·`<color=#ffd700>`·`<b>`) · 조사 쌍 `은/는` 70 · `을/를` 65 · `으로/로` 44 · `이/가` 41 · `과/와` 22 · 36종 말투 · 13개 도메인 · `situation`에 받침 유무 힌트 |
| `data/generative/in_character_refusal_v9.jsonl` | **+120건** (`g4481`~`g4600`) | 현대·세계관 밖 개념 + 금지 화제 · 36종 말투 · `tension` low 71 / mid 38 / high 7 / explosive 4 · `avoid_examples` 240개(76종)에 전형적 AI 회귀 문장 |

- 기존 33개 데이터 JSONL·시트 2개·`.github/workflows/validate.yml`은 **수정하지 않았습니다**. 전체 `text` 중복 0건 · 번역투 금지어 0건 · `validate.py` 에러 0건.
- `schema/generative.schema.json`의 `features` enum에 `초단문`·`말끊김`·`회피` 3종만 추가했습니다(기존 레코드는 그대로 유효한 하위 호환 변경). `additionalProperties: false`는 유지했고 받침 힌트는 별도 필드 대신 `situation` 괄호 설명으로 처리했습니다.
- `scripts/eval_placeholders.py`: 치환자·UI 태그 누락/변형, 중괄호·태그 짝, 단일 조사(`{player}는`)·잘못된 쌍(`{player}은/를`)을 자동 검출하고 `--self-test` probe(삭제·변형·단일 조사·태그 변형·중괄호 깨짐)를 100% 검출합니다.
- `data/SHA256SUMS`는 3트랙 **36개** + 시트 2개 = **38개 파일**을 포함합니다.

### v0.8.0 희소 구간 보강 (신규 샤드 2개 — 기존 파일 무수정)

| 파일 | 트랙 | 건수 | 보강 내용 |
| --- | --- | ---: | --- |
| `data/generative/native_ko_rare_v8.jsonl` | B · 생성형 | **+200건** (`g4001`~`g4200`) | `channel: email` **68건** · `tension: explosive` **66건** · `customer_support` **35건** + 지역 방언 5종(`dialect_gyeongsang`·`dialect_jeolla`·`dialect_chungcheong`·`dialect_gangwon`·`dialect_jeju`) 각 **33건** |
| `data/multiturn/conversations_rare_v8.jsonl` | C · 멀티턴 | **+40대화** (`m1001`~`m1040`, 124턴) | 2턴 10 · 3턴 16 · 4턴 14대화 · `explosive` 텐션 포함 **28대화** · `channel: email` **12대화** · 지역 방언 5종·`customer_support` 포함 |

- 기존 31개 데이터 파일과 `data/seed/`·`data/personas/`·`data/sheets/`는 **수정하지 않았습니다**. 전체 `text` 중복 0건 · 번역투 금지어 0건 · `validate.py` 에러 0건.
- v0.8.0 시점의 `data/SHA256SUMS`는 기존 33개(3트랙 31 + 시트 2) + 신규 샤드 2개 = 35개 파일이었고, v0.9.0에서 3개 샤드를 더해 현재는 **38개 파일**입니다.

### 캐릭터 시트 100종 (v0.7.0 · 80 train / 20 eval_unseen)

| 파일 | 스플릿 | 시트 | 내용 |
| --- | --- | ---: | --- |
| `data/sheets/virtual_sheets_train.jsonl` | `train` | **80종** (`cs001`~`cs080`) | 36종 말투 전부 커버(말투별 2~3종) · 8개 세계관 |
| `data/sheets/virtual_sheets_eval_unseen.jsonl` | `eval_unseen` | **20종** (`cs081`~`cs100`) | 학습 시트와 겹치지 않는 20개 말투·이름·세계관·관계·금기어 조합 |
| **합계** | | **100종** | `schema/character_sheet.schema.json` |

- 시트 필드: `sheet_id`(`^cs[0-9]{3}$`), `split`(`train`/`eval_unseen`), `name`, `style`(36종), `worldview`(현대 일상·판타지·사극·SF·학원·오피스·시장·골목·레트로), `relationship`, `addressing_rules`(`self_term`/`target_term`/`forbidden_terms`), `personality_traits`, `speech_habits`, `taboo_words`(세계관 금기어 + 현대 슬랭), `allowed_endings`, `forbidden_endings`, `max_sentence_chars`, `sample_line`.
- `scripts/validate.py`가 모든 시트의 스키마를 검증하고, 각 `sample_line`이 해당 시트의 `taboo_words`·`forbidden_terms`·`forbidden_endings` 0건 위반인지, `allowed_endings`로 끝나고 `max_sentence_chars`·호칭 규칙을 지키는지 자동 검사합니다.
- 시트는 3트랙 데이터와 분리해 집계합니다: `OK: 10640 records across 36 file(s)` + `sheets 100 (train 80 / eval_unseen 20) across 2 file(s)`.
- `data/SHA256SUMS`는 3트랙 36개 파일 + 시트 2개 파일 = **38개 파일**을 포함합니다.

### 트랙 A 파일별 현황

| 파일 | 상황 (`group_id`) | 레코드 | 말투 |
| --- | --- | --- | --- |
| `data/seed/sample_parallel.jsonl` | 5개 (`s0001`~`s0005`) | 40건 | 18종 |
| `data/seed/everyday_ko_v1.jsonl` | 30개 (`s0006`~`s0035`) | 288건 | 18종 |
| `data/seed/everyday_ko_v2.jsonl` | 26개 (`s0036`~`s0061`) | 260건 | 18종 |
| `data/seed/everyday_ko_balance_v3.jsonl` | 43개 (기존 36개 그룹 보충 + 신규 `s0062`~`s0068`) | 120건 | 17종 |
| `data/personas/characters_and_dialects_v1.jsonl` | 14개 (`p0001`~`p0014`) | 168건 | 12종 (캐릭터·사투리) |
| `data/personas/archetypes_v1.jsonl` | 14개 (`p0001`~`p0014`) | 84건 | 6종 (콘셉트 캐릭터) |
| `data/personas/characters_and_dialects_v2.jsonl` | 10개 (`p0015`~`p0024`) | 180건 | 18종 (캐릭터·사투리 12종 + 콘셉트 6종) |
| `data/seed/everyday_ko_batch1.jsonl` | 54개 (신규 `s0069`~`s0088` 20개 + 기존 그룹 보충 34개) | 436건 | 18종 |
| `data/seed/everyday_ko_batch2.jsonl` | 66개 (신규 `s0089`~`s0123` 35개 + 기존 그룹 보충 31개) | 684건 | 18종 |
| `data/personas/characters_and_dialects_v3.jsonl` | 30개 (`p0025`~`p0054`) | 540건 | 18종 |
| `data/seed/everyday_ko_batch3.jsonl` | 16개 (`s0124`~`s0139`) | 288건 | 18종 |
| `data/seed/everyday_ko_batch4.jsonl` | 13개 (`s0140`~`s0152`) | 224건 | 18종 |
| `data/seed/everyday_ko_batch5.jsonl` | 13개 신규(`s0153`~`s0165`) + 기존 그룹 보충 | 248건 | 17종 |
| `data/personas/characters_and_dialects_v4.jsonl` | 40개 (`p0055`~`p0094`) | 720건 | 18종 |
| `data/personas/characters_and_dialects_v5.jsonl` | 40개 (`p0095`~`p0134`) | 720건 | 18종 |
| **합계** | **299개 상황** | **5,000건** | **36종** |

### domain 분포 (`python3 scripts/stats.py` 출력과 동일)

| domain | 설명 | 레코드 | 비율 |
| --- | --- | ---: | ---: |
| `service` | 서비스 이용 | 456 | 9.1% |
| `complaint` | 불만·환불 | 452 | 9.0% |
| `inquiry` | 문의·확인 | 442 | 8.8% |
| `commerce` | 거래·결제 | 433 | 8.7% |
| `daily` | 일상·잡담 | 343 | 6.9% |
| `request` | 부탁·요청 | 330 | 6.6% |
| `schedule` | 일정·약속 | 282 | 5.6% |
| `gratitude` | 감사·칭찬·축하 | 281 | 5.6% |
| `apology` | 사과·화해 | 271 | 5.4% |
| `greeting` | 인사·안부 | 265 | 5.3% |
| `comfort` | 위로·공감 | 252 | 5.0% |
| `social` | 모임·초대·공지 | 249 | 5.0% |
| `family_romance` | 가족·연인 | 243 | 4.9% |
| `refusal` | 거절·양보 | 237 | 4.7% |
| `opinion` | 의견·피드백 | 232 | 4.6% |
| `work` | 직장·업무 | 232 | 4.6% |

### 채널·지역 분포

| channel | 레코드 | 비율 | | region | 레코드 | 비율 |
| --- | ---: | ---: | --- | --- | ---: | ---: |
| `chat` | 2,634 | 52.7% | | (미기재) | 2,588 | 51.8% |
| `spoken` | 2,320 | 46.4% | | `standard` | 1,742 | 34.8% |
| `email` | 46 | 0.9% | | `gyeongsang` | 134 | 2.7% |
| | | | | `jeolla` | 134 | 2.7% |
| | | | | `chungcheong` | 134 | 2.7% |
| | | | | `gangwon` | 134 | 2.7% |
| | | | | `jeju` | 134 | 2.7% |

### 스플릿별 (group_id × style) 채움률

| 스플릿 | 상황 | 말투 | 채워진 칸 | 전체 칸 | 채움률 | 레코드 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `seed/` | 165 | 18 | 2,588 | 2,970 | 87.1% | 2,588 |
| `personas/` | 134 | 18 | 2,412 | 2,412 | 100.0% | 2,412 |

**부족한 스타일 Top 5 (`seed/`, 상황 대비 커버율)**

| style | 커버한 상황 | 커버율 | 레코드 |
| --- | ---: | ---: | ---: |
| `customer_support` | 80/165 | 48.5% | 80 |
| `dry_logical` | 134/165 | 81.2% | 134 |
| `robot_concise` | 135/165 | 81.8% | 135 |
| `casual_blunt` | 136/165 | 82.4% | 136 |
| `empathy_care` | 136/165 | 82.4% | 136 |

v0.5.0에서 고객 응대 성격의 신규 상황 43개와 기존 그룹 보충 142건으로 `customer_support`를 18건에서 61건으로 늘렸고, v0.6.0에서는 신규 시드 상황 42개(`s0124`~`s0165`)와 기존 그룹 보충 27건, 새 페르소나 80개(`p0055`~`p0134`)를 더해 5,000건이 되었습니다.

`personas/`는 134개 상황 × 18종 말투가 모두 100% 채워져 있습니다. 전체 카테고리·말투별 상세 통계는 `python3 scripts/stats.py`로 확인합니다.

### 파일별 설명

- `sample_parallel.jsonl`: 기본 예시 5개 상황 × 8개 말투 = 40건
- `everyday_ko_v1.jsonl`: 일상 30개 상황(`s0006`~`s0035`) × 8~11개 말투 = 288건
- `everyday_ko_v2.jsonl`: 겹치지 않는 일상 장면 26개(`s0036`~`s0061`) × 10개 말투 = 260건 — 택배 오배송 문의, 병원 예약·증상, 카페 주문 변경, 층간소음·주차 양해, 중고거래 가격 제안·직거래, 회식 장소·메뉴 조율, 연차 신청, 업무 인수인계·마감 연장, 돈 빌리기·더치페이, 선물 추천, 사진 부탁, 소개팅·모임 첫인사, 운동 다짐, 발표 전 긴장, 연인 서운함, 부모님 안부·용돈, 집들이 초대, 여행 일정, A/S 접수, 구독 해지 문의, 단톡방 공지 등
- `everyday_ko_balance_v3.jsonl`: v0.3.0 밸런스 보충 120건 — 부족 스타일 5종 집중 보강(`empathy_care` +17, `energetic_extrovert` +16, `senior_blunt` +14, `historical_gentle` +10, `customer_support` +7)과 고객 응대·상담 상황 신규 7개(`s0062`~`s0068`) × 10개 말투. 기존 36개 그룹(`s0001`, `s0002`, `s0003`, `s0004`, `s0006`, `s0007`, `s0009`, `s0011`, `s0012`, `s0013`, `s0014`, `s0016`, `s0017`, `s0018`, `s0019`, `s0020`, `s0024`, `s0025`, `s0028`, `s0030`, `s0031`, `s0032`, `s0033`, `s0034`, `s0035`, `s0042`, `s0043`, `s0044`, `s0045`, `s0046`, `s0047`, `s0050`, `s0052`, `s0057`, `s0058`, `s0061`)에 빠진 말투를 보충하고, 응대 상황 7개(미용실 예약 변경, 카드 이중 결제 취소, 환불 처리 지연 문의, 호텔 체크인 시간 문의, 예약 일정 변경 문의, 현금영수증 발급 문의, 배송지 주소 변경 문의)는 신규 그룹으로 추가
- `characters_and_dialects_v1.jsonl`: 14개 장면(`p0001`~`p0014`) × 12개 캐릭터·사투리 말투 = 168건. `persona`, `region`, `avoid_examples` 포함
- `archetypes_v1.jsonl`: 같은 14개 장면 × 콘셉트 캐릭터 6종 = 84건
- `characters_and_dialects_v2.jsonl`: 신규 10개 장면(`p0015`~`p0024`) × 18종(캐릭터·사투리 12 + 콘셉트 6) = 180건
- `everyday_ko_batch1.jsonl`: v0.5.0 신규 샤드 — 신규 상황 20개(`s0069`~`s0088`, 고객 응대·거래·요청 성격) × 18종(일부 17종) + 기존 그룹 보충 34건 = 436건
- `everyday_ko_batch2.jsonl`: v0.5.0 신규 샤드 — 신규 상황 35개(`s0089`~`s0123`, 불만·문의·일상) × 18종(일부 17종) + 기존 그룹 보충 31건 = 684건
- `characters_and_dialects_v3.jsonl`: v0.5.0 신규 페르소나 30개(`p0025`~`p0054`) × 18종 = 540건
- `everyday_ko_batch3.jsonl`: v0.6.0 신규 샤드 — 신규 상황 16개(`s0124`~`s0139`) × 18종 = 288건
- `everyday_ko_batch4.jsonl`: v0.6.0 신규 샤드 — 신규 상황 13개(`s0140`~`s0152`) × 17~18종 = 224건
- `everyday_ko_batch5.jsonl`: v0.6.0 신규 샤드 — 신규 상황 13개(`s0153`~`s0165`) × 17~18종 + 기존 그룹 보충 27건 = 248건
- `characters_and_dialects_v4.jsonl`·`characters_and_dialects_v5.jsonl`: v0.6.0 신규 페르소나 80개(`p0055`~`p0134`) × 18종 = 각 720건(합계 1,440건)
- `native_ko_batch1.jsonl`~`native_ko_batch4.jsonl`: v0.5.0 트랙 B 확장 — 각 400건(50개 상황 가족 × 8종), `g0201`~`g1800`
- `native_ko_batch5.jsonl`~`native_ko_batch9.jsonl`: v0.6.0 트랙 B 확장 — 각 440건(55개 상황 가족 × 8종), `g1801`~`g4000`
- `conversations_batch1.jsonl`·`conversations_batch2.jsonl`: v0.5.0 트랙 C 확장 — 각 170대화(`m0061`~`m0230`, `m0231`~`m0400`), 총 1,084턴
- `conversations_batch3.jsonl`~`conversations_batch5.jsonl`: v0.6.0 트랙 C 확장 — 각 200대화(`m0401`~`m0600`, `m0601`~`m0800`, `m0801`~`m1000`), 총 1,912턴
- `native_ko_rare_v8.jsonl`: v0.8.0 희소 보강 — `g4001`~`g4200` 200건. `email` 68건 · `explosive` 66건 · `customer_support` 35건 + 지역 방언 5종 각 33건(`region`·`persona` 포함)
- `conversations_rare_v8.jsonl`: v0.8.0 희소 보강 — `m1001`~`m1040` 40대화 / 124턴. `explosive` 포함 28대화 · `email` 12대화 · 지역 방언·`customer_support` 포함
- `short_reactions_v9.jsonl`: v0.9.0 초단문·리액션 — `g4201`~`g4360` 160건. 2~13자 초단문·추임새·말끊김·회피 대사, 36종 말투·14개 도메인·`tension` 4단계
- `placeholder_josa_v9.jsonl`: v0.9.0 치환자·조사 보존 — `g4361`~`g4480` 120건. 치환자 11종 276개·UI 태그 38건·5종 조사 쌍(`은/는`·`이/가`·`을/를`·`과/와`·`으로/로`), `situation`에 받침 힌트
- `in_character_refusal_v9.jsonl`: v0.9.0 모름/거절 — `g4481`~`g4600` 120건. 현대/세계관 밖 개념·금지 화제에 캐릭터답게 회피, `avoid_examples`에 전형적 AI 회귀 문장

## 폴더 구조

```text
ko-maltu-db/
├─ data/
│  ├─ SHA256SUMS                 # 데이터 파일 38개(3트랙 36 + 시트 2) 체크섬 (sha256sum -c data/SHA256SUMS)
│  ├─ sheets/
│  │  ├─ virtual_sheets_train.jsonl       # v0.7.0 캐릭터 시트 80종 (cs001~cs080, train)
│  │  └─ virtual_sheets_eval_unseen.jsonl # v0.7.0 캐릭터 시트 20종 (cs081~cs100, eval_unseen)
│  ├─ seed/
│  │  ├─ sample_parallel.jsonl   # 기본 예시 데이터 (5개 상황 × 8개 말투 = 40건)
│  │  ├─ everyday_ko_v1.jsonl    # 일상 확장 시드 데이터 (30개 상황 × 8~11개 말투 = 288건)
│  │  ├─ everyday_ko_v2.jsonl    # 일상 확장 시드 데이터 v2 (26개 상황 × 10개 말투 = 260건)
│  │  ├─ everyday_ko_balance_v3.jsonl  # v0.3.0 밸런스 보충 + 고객 응대 신규 상황 7개 (120건)
│  │  ├─ everyday_ko_batch1.jsonl      # v0.5.0 신규 샤드 (신규 20개 상황 + 기존 보충 = 436건)
│  │  ├─ everyday_ko_batch2.jsonl      # v0.5.0 신규 샤드 (신규 35개 상황 + 기존 보충 = 684건)
│  │  ├─ everyday_ko_batch3.jsonl      # v0.6.0 신규 샤드 (신규 16개 상황 = 288건)
│  │  ├─ everyday_ko_batch4.jsonl      # v0.6.0 신규 샤드 (신규 13개 상황 = 224건)
│  │  └─ everyday_ko_batch5.jsonl      # v0.6.0 신규 샤드 (신규 13개 상황 + 기존 보충 = 248건)
│  ├─ personas/
│  │  ├─ characters_and_dialects_v1.jsonl  # 캐릭터·사투리 (14개 상황 × 12개 말투 = 168건)
│  │  ├─ archetypes_v1.jsonl              # 콘셉트 캐릭터 6종 (14개 상황 × 6개 말투 = 84건)
│  │  ├─ characters_and_dialects_v2.jsonl  # 캐릭터·사투리 12종 + 콘셉트 6종 (10개 상황 × 18개 말투 = 180건)
│  │  ├─ characters_and_dialects_v3.jsonl  # v0.5.0 신규 페르소나 30개 × 18종 (540건)
│  │  ├─ characters_and_dialects_v4.jsonl  # v0.6.0 신규 페르소나 40개 × 18종 (720건)
│  │  └─ characters_and_dialects_v5.jsonl  # v0.6.0 신규 페르소나 40개 × 18종 (720건)
│  ├─ generative/
│  │  ├─ native_ko_v1.jsonl      # 트랙 B 순수 생성형 200건 (36종 말투 · 16개 도메인)
│  │  ├─ native_ko_batch1~4.jsonl # v0.5.0 트랙 B 확장 샤드 (각 400건, 합계 1,600건)
│  │  ├─ native_ko_batch5~9.jsonl # v0.6.0 트랙 B 확장 샤드 (각 440건, 합계 2,200건)
│  │  ├─ native_ko_rare_v8.jsonl  # v0.8.0 희소 보강 200건 (g4001~g4200 · email/explosive/방언·CS)
│  │  ├─ short_reactions_v9.jsonl # v0.9.0 초단문·리액션 160건 (g4201~g4360 · 2~13자)
│  │  ├─ placeholder_josa_v9.jsonl # v0.9.0 치환자·조사 보존 120건 (g4361~g4480 · 태그 38건)
│  │  └─ in_character_refusal_v9.jsonl # v0.9.0 모름/거절 120건 (g4481~g4600)
│  └─ multiturn/
│     ├─ conversations_v1.jsonl  # 트랙 C 멀티턴 60대화 / 192턴
│     ├─ conversations_batch1~2.jsonl # v0.5.0 트랙 C 확장 샤드 (각 170대화, 합계 340대화 / 1,084턴)
│     ├─ conversations_batch3~5.jsonl # v0.6.0 트랙 C 확장 샤드 (각 200대화, 합계 600대화 / 1,912턴)
│     └─ conversations_rare_v8.jsonl  # v0.8.0 희소 보강 40대화 / 124턴 (m1001~m1040)
├─ schema/
│  ├─ maltu.schema.json          # 트랙 A 리라이트 레코드 스키마 (v0.2.0 구조 유지)
│  ├─ generative.schema.json     # 트랙 B 순수 생성형 레코드 스키마 (v0.4.0~)
│  ├─ multiturn.schema.json      # 트랙 C 멀티턴 대화 스키마 (v0.4.0~)
│  └─ character_sheet.schema.json # v0.7.0 캐릭터 시트 스키마
├─ scripts/
│  ├─ validate.py                # 3트랙 자동 라우팅 엄격 검증(스키마·패턴·enum·중복·번역투 금지어·턴 연속성)
│  ├─ eval_style.py              # 경량 평가 하네스 (리라이트 트랙 5,000건 대상 · self-test/predictions)
│  ├─ stats.py                   # 3트랙 마크다운 통계 리포트(--summary로 GITHUB_STEP_SUMMARY 지원)
│  ├─ export_sft.py              # LoRA SFT 변환기 (openai/sharegpt · 트랙 선택 · --with-sheet 시트 주입)
│  ├─ export_dpo.py              # v0.8.0 DPO 선호도 페어 변환기 (리밸런싱 30% · --stage 1|2|balanced|all)
│  ├─ eval_sheet.py              # v0.7.0 캐릭터 시트 자동 채점기 (4대 지표 · --self-test/--predictions/--json)
│  ├─ audit_leakage.py           # v0.8.0 Train vs Eval Unseen 누수 감사 (n-gram·Jaccard·SequenceMatcher · --json/--threshold)
│  ├─ eval_placeholders.py       # v0.9.0 치환자·UI 태그·조사 쌍 자동 검증기 (누락·변형·단일 조사 검출 · --self-test)
│  ├─ sheet_lib.py               # v0.7.0 캐릭터 시트 공용 라이브러리 (로드·렌더·배정·위반 분석)
│  ├─ build_fewshot.py           # avoid_examples negative anchor 포함 Few-shot 프롬프트 빌더
│  ├─ export_hf.py               # 리라이트 병합 dist/ko_maltu_db.jsonl + 생성형·멀티턴 병합본 + SHA256SUMS
│  └─ migrate_v0_2_0.py          # v0.1.0 → v0.2.0 데이터 마이그레이션(domain·category·6건 수정)
├─ tests/
│  ├─ test_validate.py           # 검증기·3트랙 라우팅 단위 테스트
│  ├─ test_eval_style.py         # 평가 하네스 단위 테스트 (24건)
│  ├─ test_v04_tracks.py         # v0.4.0 생성형·멀티턴 스키마 + export_sft·stats 단위 테스트
│  ├─ test_v07_sheets_dpo.py     # v0.7.0 시트 80/20·--with-sheet SFT·export_dpo·eval_sheet 단위 테스트
│  ├─ test_v08_quality.py        # v0.8.0 희소 보강·DPO 리밸런싱·2단계 분리·누수 감사·60건 루브릭·SHA·문서 검증
│  └─ test_v09_practical.py      # v0.9.0 초단문·치환자·모름거절 샤드·eval_placeholders·run_baseline·BENCHMARK·문서·SHA 검증
├─ eval/
│  ├─ unseen_60_rubric.jsonl     # v0.8.0 2계층 블라인드 평가셋 (eval_unseen 20시트 × 3상황 = 60건)
│  ├─ RUBRIC.md                  # v0.8.0 1차 규칙 채점 + 2차 LLM/인간 블라인드 루브릭 절차 및 프롬프트 예시
│  ├─ run_baseline.py            # v0.9.0 4B~8B 오픈 모델 base vs SFT vs SFT+DPO 재현용 실행 스크립트 (--dry-run 무설치 OK)
│  └─ BENCHMARK.md               # v0.9.0 소형 모델 베이스라인 실행법·하이퍼파라미터·TBD 결과표 템플릿 (아직 미실행)
├─ dataset_card/
│  └─ README.md                  # Hugging Face Datasets YAML 메타데이터 카드
├─ .github/
│  ├─ workflows/validate.yml     # push(main)·PR 시 자동 검증 워크플로 (GitHub Actions)
│  └─ ISSUE_TEMPLATE/new-style-sample.yml
├─ taxonomy.md                   # 말투·도메인 분류 체계 및 작성 기준
├─ CONTRIBUTING.md               # 기여 및 검수 가이드
└─ LICENSE                       # 데이터·문서 CC-BY-4.0 / 코드 MIT
```

## 데이터 포맷 (JSONL)

트랙마다 `data/` 하위 폴더가 다르며, `scripts/validate.py`가 폴더를 보고 알맞은 스키마로 자동 라우팅해 검증합니다. 한 줄에 하나의 JSON 객체가 들어갑니다.

### 트랙 A · 리라이트 레코드 예시 (`data/seed/`, `data/personas/`)

```json
{
  "id": "s0001_polite_warm",
  "group_id": "s0001",
  "domain": "schedule",
  "category": "약속 시간 변경",
  "situation": "오늘 약속 시간을 30분 미루자고 상대에게 부탁하는 상황",
  "channel": "chat",
  "relationship": "직장 동료",
  "emotion": "미안함",
  "style": "polite_warm",
  "base_text": "오늘 약속을 30분만 늦출 수 있을까요?",
  "text": "죄송한데 오늘 약속 30분만 미뤄도 될까요? 제가 지금 좀 늦어질 것 같아서요.",
  "avoid_examples": ["미안하지만 당신은 30분을 기다려 줄 수 있나요?"],
  "source": "original_seed",
  "verified": true
}
```

### 트랙 B · 순수 생성형 레코드 예시 (`data/generative/`)

`base_text` 없이 `situation`(상황)과 `intent`(의도)에서 곧바로 한국어 원어민 대사 `text`를 만듭니다. 생략·도치·말줄임·감탄사 같은 한국어 고유 리듬을 살립니다.

```json
{
  "id": "g0002_casual_friend",
  "record_type": "generative",
  "domain": "greeting",
  "category": "오랜만 안부",
  "situation": "몇 달 만에 오랜 친구에게 안부 문자를 보내는 상황",
  "intent": "오랜만에 근황을 묻기",
  "channel": "chat",
  "relationship": "오랜만에 연락한 친구",
  "emotion": "반가움",
  "tension": "low",
  "style": "casual_friend",
  "text": "야 뭐 하고 지내? 진짜 오랜만이다 ㅋㅋ",
  "features": ["호격", "축약", "리액션"],
  "avoid_examples": ["당신의 근황이 궁금하여 연락드립니다."],
  "source": "original_seed",
  "verified": true
}
```

- 필수 필드: `id`(`^g[0-9]{4}_[a-z0-9_]+$`), `record_type`(`"generative"`), `domain`(16종), `category`, `situation`, `intent`, `channel`(`spoken`/`chat`/`email`), `relationship`, `emotion`, `tension`(`low`/`mid`/`high`/`explosive`), `style`(36종), `text`, `features`(1~4개), `avoid_examples`(1개 이상, 중복 금지), `source`(`"original_seed"`), `verified`(`true`)
- 선택 필드: `persona`, `region`(6종), `reviewed_by_native`
- 검증기가 중복 `id`·중복 `text`와 `text`의 기계적 번역투 금지어(예: `당신`, `그것`, `하는 것이`, `할 수 있습니다`, `에 대해`, `것입니다` 등)를 검사합니다.

### 트랙 C · 멀티턴 대화 예시 (`data/multiturn/`)

직전 발화자와 감정선(`emotion`·`tension`) 변화에 따라 한국어 어미·존반말·호흡이 자연스럽게 흔들리는 2~4턴 대화입니다.

```json
{
  "id": "m0005",
  "record_type": "multiturn",
  "domain": "schedule",
  "category": "약속 지각",
  "situation": "약속 장소에 먼저 도착한 친구와 30분 늦겠다는 친구가 다투다 화해하는 상황",
  "channel": "chat",
  "participants": ["기다린 친구", "늦어진 친구"],
  "style_shift": true,
  "turns": [
    {"turn": 1, "speaker": "A", "style": "casual_friend", "emotion": "편안함", "tension": "low", "text": "오늘 어디서 보기로 했지? 두 시 맞지?"},
    {"turn": 2, "speaker": "B", "style": "polite_warm", "emotion": "미안함", "tension": "mid", "text": "아, 그게… 지금 막 출발했어요. 30분만 늦어도 될까요?"},
    {"turn": 3, "speaker": "A", "style": "casual_blunt", "emotion": "짜증", "tension": "high", "text": "또?! 지난번에도 늦었잖아. 나 벌써 도착했는데."},
    {"turn": 4, "speaker": "B", "style": "casual_shy", "emotion": "미안함", "tension": "low", "text": "정말 미안해… 지금 바로 달려갈게. 오늘은 내가 커피 살게."}
  ],
  "avoid_examples": ["약속 시간을 30분 연기하는 것이 가능합니까?", "지각에 대한 사과를 표합니다."],
  "source": "original_seed",
  "verified": true
}
```

- 필수 필드: `id`(`^m[0-9]{4}$`), `record_type`(`"multiturn"`), `domain`, `category`, `situation`, `channel`, `participants`(역할명 2개), `style_shift`(boolean), `turns`(2~4개), `avoid_examples`, `source`(`"original_seed"`), `verified`(`true`)
- 각 턴 필수 필드: `turn`(1부터 연속), `speaker`(`A`→`B`→`A`→`B` 교대), `style`(36종), `emotion`, `tension`, `text`
- 검증기가 턴 번호 연속성, 화자 교대, 중복 `id`·중복 턴 `text`, 번역투 금지어, `avoid_examples` 필수/중복을 검사합니다.

### 스키마 주요 변경 (v0.2.0)

| 필드 | 필수 | 설명 |
| --- | --- | --- |
| `domain` | ✅ | 상위 도메인 16종 enum: `greeting`, `schedule`, `request`, `refusal`, `apology`, `gratitude`, `comfort`, `daily`, `inquiry`, `complaint`, `service`, `opinion`, `work`, `family_romance`, `social`, `commerce` |
| `category` | ✅ | 정규화된 세부 카테고리. `/` 없이 공백과 `·`만 사용(패턴 검증) |
| `avoid_examples` | ✅ | **필수** 배열. `minItems: 1`, `uniqueItems: true`, 항목당 2자 이상 |
| `id` / `group_id` | ✅ | `id`는 `^[sp][0-9]{4}_[a-z0-9_]+$`, `group_id`는 `^[sp][0-9]{4}$` 패턴이며 `id == "{group_id}_{style}"` |
| `persona` / `region` | 선택 | 페르소나 레코드의 화자 역할·권역 |
| `reviewed_by_native` | 선택 | 방언·캐릭터 말투의 원어민·구사자 검수 여부(`boolean`). 없으면 미검수 기록 없음 |

- 1,020건 전부 `domain` 추가 + `category` 정규화 마이그레이션 완료(`scripts/migrate_v0_2_0.py`, idempotent).
- `base_text == text`였던 6건(`p0013_market_merchant`, `s0009_chat_short`, `s0048_casual_friend`, `s0049_casual_friend`, `s0052_senior_blunt`, `s0057_casual_blunt`)은 말투에 맞는 변환문으로 수정.
- 응대자(`customer_support`)가 고객 발화와 한 `group_id`에 짝지어진 5개 그룹(`s0005`, `s0022`, `s0023`, `s0026`, `s0027`)만 `situation`/`base_text`가 레코드별로 다를 수 있습니다. 이 예외에서도 `domain`/`category`는 동일해야 합니다(검증기 `RESPONDER_EXCEPTION_GROUPS`에 명시).
- **`relationship`(화자 관계)은 같은 `group_id` 안에서 달라도 됩니다(의도된 설계).** `personas/`(`p0001`~`p0024`)처럼 화자 페르소나·아키타입(할머니·상인·택시기사·왕·선비 등) 성격에 따라 동일 `group_id` 안에서 관계가 달라지는 것은 허용됩니다. `seed/`에서도 말투·화자에 따라 관계가 달라질 수 있습니다(예: `s0001`의 `polite_neutral`=`지인`, `casual_friend`=`친한 친구`). `domain`·`category`·`situation`·`base_text` 일관성은 계속 엄격히 검증합니다(응대자 예외 5개 그룹 제외).

### v0.3.0 변경 사항 (스키마 구조 변경 없음)

- `data/seed/everyday_ko_balance_v3.jsonl` **120건 추가** — `seed/`에서 비중이 낮던 말투 5종(`customer_support`, `empathy_care`, `historical_gentle`, `senior_blunt`, `energetic_extrovert`)을 자연스러운 상황에 집중 보충하고, 고객 응대·상담 상황 7개(`s0062`~`s0068`) × 10개 말투를 신규 그룹으로 추가(총 **92개 상황 · 1,140건**).
- **`relationship` 가변성 규칙 문서화** — 동일 `group_id` 안에서 화자 페르소나·아키타입·말투에 따라 `relationship`이 달라지는 것은 의도된 설계로 허용됨을 `README.md`, `CONTRIBUTING.md`, `scripts/validate.py`에 명시.
- **경량 평가 하네스 `scripts/eval_style.py` + `tests/test_eval_style.py`** — 표준 라이브러리만으로 `avoid_examples` 회피율·스타일 어미 적합도·`base_text` 복사 회피율을 채점(`--self-test` / `--predictions`).

### v0.4.0 변경 사항 — 3트랙 구축

- **트랙 B 순수 생성형** `data/generative/native_ko_v1.jsonl` **200건** — `base_text` 없이 `situation`+`intent`→`text`. 36종 말투를 고르게 배분(`customer_support` 10, `witty_deadpan`·`formal_deferential`·`historical_gentle` 9, `casual_shy` 8, 나머지 31종 각 5)하고 16개 도메인·`tension` 4종을 담았습니다. `schema/generative.schema.json` 추가.
- **트랙 C 멀티턴 대화** `data/multiturn/conversations_v1.jsonl` **60대화 · 192턴** — 2~4턴 대화, 턴별 `style`·`emotion`·`tension`, `participants`·`style_shift`(45/60 = 75.0%) 포함. `low→mid→high→low`, `mid→explosive→low` 같은 긴장 전이를 담고 `schema/multiturn.schema.json` 추가.
- **검증기 자동 라우팅** — `data/seed/`·`data/personas/`는 `maltu.schema.json`, `data/generative/`는 `generative.schema.json`, `data/multiturn/`은 `multiturn.schema.json`으로 검증합니다. 중복 `id`·중복 `text`(트랙 C는 턴별), `turns` 번호 연속성, 화자 A/B 교대, `avoid_examples` 필수/중복, 번역투 금지어(`당신`, `그것`, `하는 것이`, `할 수 있습니다`, `에 대해`, `것입니다` 등) 0건을 엄격히 검사합니다.
- **LoRA SFT 변환기** `scripts/export_sft.py` — 표준 라이브러리만으로 `--format openai`(`{"messages": [...]}`) / `--format sharegpt`(`{"conversations": [...]}`), `--tracks rewrite,generative,multiturn` 선택 변환(전체 5,000 샘플). `--show N`으로 샘플 미리보기.
- **통계·HF 패키징 갱신** — `scripts/stats.py`가 3트랙 요약·`tension` 분포·`style_shift` 비율을 출력하고, `scripts/export_hf.py`는 기존 리라이트 병합 `dist/ko_maltu_db.jsonl`을 유지하면서 `dist/native_ko_v1.jsonl`·`dist/conversations_v1.jsonl`을 함께 복사합니다.
- `data/SHA256SUMS`가 9개 데이터 파일을 모두 포함합니다.

### v0.9.0 변경 사항 — 실전 투입력 고도화 (초단문·치환자·모름/거절 + 베이스라인 템플릿)

- **초단문·리액션·말줄임 샤드** — `data/generative/short_reactions_v9.jsonl` **+160건**(`g4201`~`g4360`). 설명조 장문 버릇을 깨기 위한 2~13자(중앙값 6자) 초단문·추임새·말끊김·회피 대사(`"어?"`, `"글쎄…"`, `"그래서?"`, `"아, 그건…"`, `"뭐래."`, `"됐어."` 등). 36종 말투·14개 도메인·`tension` 4단계(low 103/mid 33/high 17/explosive 7)·70가지 감정. `features`에 `초단문`·`말끊김`·`회피`를 쓰기 위해 `schema/generative.schema.json` enum에 3종을 하위 호환으로 추가했습니다.
- **치환자·조사 보존 샤드 & 자동 검증기** — `data/generative/placeholder_josa_v9.jsonl` **+120건**(`g4361`~`g4480`). `{player}`·`{item}`·`{place}`·`{npc}`·`{gold}`·`{quest}`·`{party}`·`{shop}`·`{boss}`·`{skill}`·`{monster}` 11종 치환자 276개와 `<color=red>`·`<color=#ffd700>`·`<b>` UI 태그 38건(82태그), 가변 조사 5종 쌍(`은/는` 70·`을/를` 65·`으로/로` 44·`이/가` 41·`과/와` 22). 스키마 `additionalProperties: false`를 깨지 않도록 별도 필드 없이 `situation`에 받침 유무 힌트를 괄호로 명시했습니다. `scripts/eval_placeholders.py`(표준 라이브러리만)가 데이터 정합성·치환자/태그 보존율·조사 쌍 형식 정합성을 자동 채점하고 `--self-test`에서 삭제·변형·단일 조사·태그 변형·중괄호 깨짐 probe를 100% 검출합니다.
- **AI 말투 회귀 방지용 모름/거절 샤드** — `data/generative/in_character_refusal_v9.jsonl` **+120건**(`g4481`~`g4600`). 스마트폰·파이썬·주식·유튜브·AI·비트코인 등 현대/세계관 밖 개념과 정체·개인정보·의료·로또·정치·탈캐릭터 등 금지 화제에 AI처럼 친절히 설명하지 않고 캐릭터답게 얼버무리거나 거절·화제 전환합니다. 36종 말투·`tension` 4단계, `avoid_examples` 240개(76종)에 “죄송하지만 저는 AI로서…”, “파이썬은 프로그래밍 언어입니다.”, “도움이 되셨길 바랍니다.” 등 전형적 AI 회귀 문장을 넣어 DPO 오답으로 바로 활용됩니다.
- **4B~8B 베이스라인 재현 스크립트·결과표 템플릿** — `eval/run_baseline.py`는 `eval/unseen_60_rubric.jsonl`(60건) 또는 `eval_unseen` 20시트로 base / LoRA SFT / SFT+DPO 응답을 생성하고 `scripts/eval_sheet.py` Tier 1 규칙 채점 표를 출력합니다. PyTorch 미설치 환경에서도 `--help`·`--dry-run`이 동작합니다. 작업 환경에 GPU가 없어 **점수는 아직 미실행(TBD)**이며, 추정 숫자를 넣지 않았습니다. 실행 명령·하이퍼파라미터·TBD 결과표는 `eval/BENCHMARK.md`에 있습니다.
- **검증·문서·체크섬·테스트** — `python3 scripts/validate.py` → `OK: 10640 records across 36 file(s)` (rewrite 5,000 + generative 4,600 + multiturn 1,040/3,312턴, 시트 100종 분리). `data/SHA256SUMS` 38개 파일(3트랙 36 + 시트 2). DPO 재실행 결과 **28,606페어**(`avoid_example` 20,024 + 시트 위반 8,582, 시트 위반 비중 **30.00%**, train 23,680 / eval_unseen 4,926; stage1 16,576 / stage2 7,104). `export_sft --with-sheet` 분할 train **8,797** / eval_unseen **1,843** (합 10,640). `tests/test_v09_practical.py` 26건 추가(전체 **179건 PASS**), 기존 테스트 하드코딩 건수와 v0.8 감사 실측치 갱신.

### v0.8.0 변경 사항 — 희소 구간 보강 · DPO 리밸런싱·2단계 분리 · 누수 감사 · 60건 블라인드 평가

- **희소 구간 소폭 보강 (신규 샤드 2개)** — `data/generative/native_ko_rare_v8.jsonl` **+200건**(`g4001`~`g4200`, `channel: email` 68건 · `tension: explosive` 66건 · `customer_support` 35건 + 지역 방언 5종 각 33건)과 `data/multiturn/conversations_rare_v8.jsonl` **+40대화**(`m1001`~`m1040`, 124턴, `explosive` 포함 28대화 · `email` 12대화 · 지역 방언·`customer_support` 포함). 기존 파일은 무수정이며 전체 10,240건·33개 데이터 파일이 되었습니다.
- **DPO 리밸런싱 (`scripts/export_dpo.py`)** — v0.7.0의 19,144쌍(97.9% `avoid_example` 편중)을 해소했습니다. 10,240건의 `avoid_examples` **19,224쌍**에, 시트 위반 반례(`wrong_addressing` 1,424 · `taboo_word` 2,361 · `modern_slang` 2,361 · `ending_mismatch` 2,093) **8,239쌍**을 더해 총 **27,463페어**입니다(시트 `sample_line` 400쌍 + 실제 레코드 기반 7,839쌍). 스플릿별 시트 위반 비중은 **train 30.00% (6,822/22,740) · eval_unseen 30.00% (1,417/4,723) · 전체 30.00% (8,239/27,463)**이며, 합성 반례는 `chosen`이 해당 지표에서 깨끗하고 `rejected`가 의도한 위반으로 100% 검출되는지 자동 확인해 채택합니다.
- **DPO 2단계 분리 출력 (`--stage 1|2|balanced|all`)** — `dist/dpo_stage1_translationese.jsonl`(train 15,918, 번역투 `avoid_example` 전용) · `dist/dpo_stage2_sheet_compliance.jsonl`(train 6,822, 시트 위반 4종 전용) · `dist/dpo_train_balanced.jsonl`(22,740) · `dist/dpo_eval_unseen_balanced.jsonl`(4,723). stage1+stage2 = train_balanced입니다.
- **누수 감사 (`scripts/audit_leakage.py`, 표준 라이브러리만)** — 시트 80/20과 SFT train/eval_unseen(또는 `sample_line` + 배정 `chosen` 재구성)에 대해 완전 일치 중복·문자/어절 3·4-gram containment·최고 유사도 Top-5 쌍(Jaccard/SequenceMatcher)을 감사합니다. **실측 결과(은폐 없음)**: 시트 80 vs 20은 완전 중복 0건, char 3-gram 83.64% · char 4-gram 75.75% · 어절 3-gram 42.13% · 어절 4-gram 33.53%의 eval n-gram이 train에 등장하며 최고 유사도는 **0.8512**(`cs093` vs `cs016`, 둘 다 `customer_support` 계열 템플릿)입니다. SFT 재구성(train 8,548 = sample_line 80 + chosen 8,468 / eval 1,792 = sample_line 20 + chosen 1,772)은 완전 중복 0건, char 3-gram 92.14% · char 4-gram 79.92% · 어절 3-gram 20.50% · 어절 4-gram 10.68%, 최고 유사도 **0.9863**(`g1851_witty_deadpan@cs092` vs `s0158_witty_deadpan@cs051`)입니다 — 완전 중복은 없지만 같은 상황 패밀리의 준중복 문장 쌍이 있습니다.
- **2계층 블라인드 평가셋 (`eval/unseen_60_rubric.jsonl` + `eval/RUBRIC.md`)** — `eval_unseen` 20시트 × 3상황 = **정확히 60건**. 각 레코드에 `eval_id`·`sheet_id`·`style`·`worldview`·`situation`·`intent`·`sheet_summary`(system 주입용)·`reference_hint`·`rubric_criteria`(규칙 준수 + 성격 반영도·구어 자연스러움·관계/호흡 일관성·세계관 몰입도 1~5점 앵커)·`disqualifiers`(금기어·금지 호칭·현대 슬랭)를 담았습니다. `RUBRIC.md`에 1차 `eval_sheet.py` 규칙 채점 절차와 2차 LLM-as-a-Judge/인간 블라인드 채점 절차·프롬프트 예시·집계표를 정리했습니다.
- **문서·체크섬·테스트** — README 본문 Track A 파일 수 오기(17개 → 실측 **15개**)를 수정하고 v0.8.0 통계·사용법을 반영했습니다. `data/SHA256SUMS` 35개 파일(3트랙 33 + 시트 2), `tests/test_v08_quality.py` 18건 추가(전체 **153건 PASS**), 기존 테스트의 하드코딩 건수(31→33 파일 · 4,000→4,200 · 1,000→1,040 · 3,188→3,312 · 10,000→10,240)를 갱신했습니다.

### v0.7.0 변경 사항 — 캐릭터 시트 100종 · DPO 변환기 · 자동 채점기

- **캐릭터 시트 스키마·가상 시트 100종(80/20)** — `schema/character_sheet.schema.json`(JSON Schema draft 2020-12)과 `data/sheets/virtual_sheets_train.jsonl` **80종**(`cs001`~`cs080`, 36종 말투 전부 커버) · `data/sheets/virtual_sheets_eval_unseen.jsonl` **20종**(`cs081`~`cs100`, 서로 다른 20개 말투·학습 시트와 겹치지 않는 이름·세계관·관계·금기어 조합). 8개 세계관(현대 일상·판타지·사극·SF·학원·오피스·시장·골목·레트로)에 걸쳐 `addressing_rules`·`taboo_words`(세계관 금기어 + 현대 슬랭)·`allowed_endings`/`forbidden_endings`·`max_sentence_chars`·`sample_line`을 구조화했습니다.
- **검증기 확장 (`scripts/validate.py`)** — `minimum`/`maximum` keyword 지원 추가, `data/sheets/`를 `"sheet"`로 라우팅해 시트 스키마 + `sample_line` 위반 0건(`taboo_words`·`forbidden_terms`·`forbidden_endings`, `allowed_endings`·길이·호칭) + `sheet_id`/`name`/`sample_line`/조합 중복 + `train` 정확히 80(`cs001`~`cs080`) / `eval_unseen` 정확히 20(`cs081`~`cs100`)을 검사합니다. 3트랙 `10000 records across 31 file(s)` 카운트는 그대로 두고 `sheets 100 (train 80 / eval_unseen 20)`을 별도로 표시합니다.
- **시트 주입 SFT (`scripts/export_sft.py --with-sheet`)** — 기존 `--format openai|sharegpt --tracks ...` 하위 호환 100% 유지. `--with-sheet`로 `system` 자리에 구조화 시트(`--sheet-format text|json`)를 고정 주입하고 `--sheet-split train|eval_unseen|all`로 스플릿을 분리합니다. 레코드 id 해시로 같은 말투의 시트에 결정적으로 배정하므로 `train`(8,259 샘플) + `eval_unseen`(1,741 샘플) = 10,000 샘플로 겹치지 않게 나뉩니다.
- **DPO 선호도 페어 변환기 (`scripts/export_dpo.py`)** — 표준 라이브러리만 사용. 10,000건의 모든 `avoid_examples`(18,744개)를 `rejected`로 승격(`avoid_example`)하고, 시트 `sample_line`을 망가뜨린 합성 위반 오답 400개(`wrong_addressing` 100 · `taboo_word` 100 · `modern_slang` 100 · `ending_mismatch` 100)를 더해 총 **19,144 페어**(`dist/dpo_train.jsonl` 15,820 + `dist/dpo_eval_unseen.jsonl` 3,324)를 `{"prompt","chosen","rejected","rejection_type","sheet_id","split"}` 형식으로 출력합니다.
- **자동 채점기 (`scripts/eval_sheet.py`)** — 금기어 검출률(목표 0.0%)·종결어미 일치율·호칭 준수율·문장 길이 분포(평균·중앙값·p95·`max_sentence_chars` 초과율)를 표/JSON(`--json`)으로 채점합니다. `--self-test`: chosen(100종 `sample_line`)은 금기어 0.0% · 종결어미 100.0% · 호칭 100.0% · 길이 초과 0.0%, rejected는 `wrong_addressing` 호칭 준수 0.0% · `taboo_word` 금기어 검출 100.0% · `modern_slang` 슬랭 검출 100.0% · `ending_mismatch` 종결어미 일치 0.0%로 전부 검출하며, `avoid_example` 표본 300건은 99.7%가 위반으로 잡힙니다.
- **테스트·체크섬·문서** — `tests/test_v07_sheets_dpo.py` 27건 추가(전체 135건 PASS), `data/SHA256SUMS` 33개 파일(3트랙 31 + 시트 2), `scripts/stats.py`·`scripts/eval_style.py`·`scripts/build_fewshot.py`는 `data/sheets/`를 3트랙 대상에서 제외하도록 보정했습니다.

### v0.6.0 변경 사항 — 10,000건 확장

- **트랙 A 리라이트 2,800 → 5,000건 (+2,200건, 299개 상황)** — 기존 파일은 그대로 두고 신규 샤드 5개(`data/seed/everyday_ko_batch3.jsonl` 288건, `everyday_ko_batch4.jsonl` 224건, `everyday_ko_batch5.jsonl` 248건, `data/personas/characters_and_dialects_v4.jsonl` 720건, `characters_and_dialects_v5.jsonl` 720건)를 추가했습니다. 신규 시드 상황 42개(`s0124`~`s0165`), 새 페르소나 80개(`p0055`~`p0134`), 기존 그룹 보충 27건으로 36종 말투를 고르게 채웠습니다.
- **트랙 B 순수 생성형 1,800 → 4,000건 (+2,200건)** — `data/generative/native_ko_batch5.jsonl`~`native_ko_batch9.jsonl`(각 440건, `g1801`~`g4000`). 상황 가족 275개 × 8종 말투로 16개 도메인·`tension` 4종·36종 말투를 고르게(110~116건) 배분했습니다.
- **트랙 C 멀티턴 400 → 1,000대화 (+600대화, 총 3,188턴)** — `data/multiturn/conversations_batch3.jsonl`~`conversations_batch5.jsonl`(각 200대화, `m0401`~`m1000`). 2턴 88 · 3턴 312 · 4턴 200대화를 16개 도메인에 배분하고, 캐릭터·사투리 말투가 들어간 대화 42.2%, `style_shift` 98.4%를 담았습니다.
- **검증·테스트·문서·체크섬 갱신** — `python3 scripts/validate.py` → `OK: 10000 records across 31 file(s)`, 단위 테스트 108건 전원 PASS, `scripts/export_hf.py`는 `dist/ko_maltu_db.jsonl`(5,000건)·`dist/native_ko_v1.jsonl`(4,000건)·`dist/conversations_v1.jsonl`(1,000대화)로 내보내며, `data/SHA256SUMS`는 31개 데이터 파일을 모두 포함합니다.

### v0.5.0 변경 사항 — 5,000건 배치 확장

- **트랙 A 리라이트 1,140 → 2,800건 (+1,660건, 177개 상황)** — 기존 파일은 그대로 두고 신규 샤드 3개(`data/seed/everyday_ko_batch1.jsonl` 436건, `data/seed/everyday_ko_batch2.jsonl` 684건, `data/personas/characters_and_dialects_v3.jsonl` 540건)를 추가했습니다. 신규 상황 55개(`s0069`~`s0123`)와 페르소나 30개(`p0025`~`p0054`), 기존 그룹 보충 142건으로 비중이 낮던 `customer_support`(18→61건)·`witty_deadpan`·`formal_deferential`·`historical_gentle`·`casual_shy`를 집중 보강했습니다.
- **트랙 B 순수 생성형 200 → 1,800건 (+1,600건)** — `data/generative/native_ko_batch1.jsonl`~`native_ko_batch4.jsonl`(각 400건, `g0201`~`g1800`). 상황 가족 200개 × 8종 말투로 36종 말투를 고르게(49~55건) 배분하고 `tension` 4종·16개 도메인을 담았습니다. 모든 `text`가 전체 5,000건에서 100% 고유합니다.
- **트랙 C 멀티턴 60 → 400대화 (+340대화, 총 1,276턴)** — `data/multiturn/conversations_batch1.jsonl`·`conversations_batch2.jsonl`(각 170대화, `m0061`~`m0400`). 2턴 60 · 3턴 204 · 4턴 136대화, 16개 도메인 균등 배분, 턴별 `tension` 전이(`low→mid→high→explosive` 등)와 `style_shift` 385/400(96.2%)을 담았습니다.
- **검증·테스트·문서·체크섬 갱신** — `python3 scripts/validate.py` → `OK: 5000 records across 18 file(s)`, 단위 테스트 108건 전원 PASS, `scripts/export_hf.py`는 트랙 B·C의 모든 배치 샤드를 병합해 `dist/native_ko_v1.jsonl`(1,800건)·`dist/conversations_v1.jsonl`(400대화)로 내보냅니다. `data/SHA256SUMS`는 18개 데이터 파일을 모두 포함합니다.

## 도구

### 검증

```bash
python3 scripts/validate.py              # 3트랙 자동 라우팅 검증 · 0 errors면 통계 출력
python3 -m unittest discover -s tests -v # 단위 테스트 179건 (v0.9.0 신규 26건 포함)
```

`validate.py`는 3개 스키마의 `type`, `required`, `enum`, `minLength`, `maxLength`, `pattern`, `items`, `minItems`, `maxItems`, `uniqueItems`, `additionalProperties`를 모두 실제로 검증합니다. 트랙 A는 추가로 중복 `id`·`(group_id, style)`·`text`, `base_text == text`, 그룹 내 `domain`/`category`/`situation`/`base_text` 일관성을 검사합니다(`relationship` 가변성은 의도된 설계로 제외). 트랙 B·C는 중복 `id`·중복 `text`, 번역투 금지어, `verified: true`, 트랙 C의 턴 번호 연속성·화자 A/B 교대까지 검사하며, 트랙을 넘어 `id`·발화 `text`가 겹치지 않는지도 확인합니다. `validate.py`는 폴더 구조를 보고 자동으로 라우팅합니다(`data/generative/`→생성형, `data/multiturn/`→멀티턴, 그 외→리라이트).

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
python3 scripts/stats.py                 # 3트랙 요약·분포·tension·style_shift 비율·채움률·부족 스타일 Top 5
python3 scripts/stats.py --summary       # $GITHUB_STEP_SUMMARY에 append
python3 scripts/stats.py --out stats.md
```

### LoRA SFT 변환기 (`scripts/export_sft.py`)

표준 라이브러리만으로 3트랙을 OpenAI Chat / ShareGPT 형식의 SFT JSONL로 변환합니다.

```bash
python3 scripts/export_sft.py --format openai   --out dist/sft_openai.jsonl
python3 scripts/export_sft.py --format sharegpt --out dist/sft_sharegpt.jsonl
python3 scripts/export_sft.py --format openai --tracks generative,multiturn --out dist/sft_gen_mt.jsonl
python3 scripts/export_sft.py --format openai --out dist/sft_openai.jsonl --show 2   # 샘플 2건 출력
```

- `--tracks` 기본값은 전체 3트랙(`rewrite,generative,multiturn`)이며, 전체 변환 시 **10,640 샘플**(리라이트 5,000 + 생성형 4,600 + 멀티턴 1,040)입니다.
- `--format openai`는 `{"messages": [{"role": "system|user|assistant", "content": "..."}]}`, `--format sharegpt`는 `{"conversations": [{"from": "system|human|gpt", "value": "..."}]}` 형식입니다.
- 트랙 A는 상황·관계·감정·말투 + `base_text` → `text`, 트랙 B는 상황·의도·관계·감정·긴장도·말투 → `text`, 트랙 C는 상황·참여자·턴별 톤 흐름을 system에 넣고 `speaker A`→`user`, `speaker B`→`assistant`로 2~4턴을 그대로 매핑합니다.
- `dist/`는 `.gitignore` 대상입니다.

### 캐릭터 시트 주입 SFT (`scripts/export_sft.py --with-sheet`, v0.7.0)

```bash
python3 scripts/export_sft.py --format openai --with-sheet --sheet-split train \
  --out dist/sft_sheet_train_openai.jsonl          # 8,797 샘플 (시트 cs001~cs080)
python3 scripts/export_sft.py --format openai --with-sheet --sheet-split eval_unseen \
  --out dist/sft_sheet_eval_unseen_openai.jsonl    # 1,843 샘플 (시트 cs081~cs100)
python3 scripts/export_sft.py --format openai --with-sheet --sheet-format json --show 1
```

- `--with-sheet`는 각 레코드의 `style`(멀티턴은 첫 응답자 B의 `style`)과 같은 `style` 시트 중 하나를 레코드 `id` SHA-1 해시로 결정적으로 배정해 `system`에 고정 주입합니다. `train`(80종, 8,797 샘플)과 `eval_unseen`(20종, 1,843 샘플) 출력은 겹치지 않으며 합치면 정확히 10,640 샘플입니다.
- `--sheet-format text`(기본)는 `[캐릭터 시트 csXXX]`로 시작하는 구조화 텍스트, `json`은 시트 JSON을 그대로 `system`에 넣습니다. 멀티턴은 시트 뒤에 원래 컨텍스트(`[상황]`·`[참여자]`·`[턴별 톤]`)를 이어 붙여 문맥을 유지합니다.
- `--sheet-split`은 `--with-sheet`와 함께 쓸 때만 적용되며, 기존 호출(`--format openai --tracks ...`)은 그대로 동작합니다.

### DPO 선호도 페어 변환기 (`scripts/export_dpo.py`, v0.8.0)

```bash
python3 scripts/export_dpo.py --stage all   # 4개 파일: stage1 · stage2 · train_balanced · eval_unseen_balanced
python3 scripts/export_dpo.py               # 기본(balanced): dist/dpo_train_balanced.jsonl + dist/dpo_eval_unseen_balanced.jsonl
python3 scripts/export_dpo.py --stage 1     # dist/dpo_stage1_translationese.jsonl (train 16,576 · 번역투 전용)
python3 scripts/export_dpo.py --stage 2     # dist/dpo_stage2_sheet_compliance.jsonl (train 7,104 · 시트 위반 4종 전용)
python3 scripts/export_dpo.py --sheet-split eval_unseen --out dist/eval_extra.jsonl
python3 scripts/export_dpo.py --sheet-format json --out dist/dpo_all.jsonl --show 2
```

출력 레코드(한 줄에 하나): `{"prompt","chosen","rejected","rejection_type","sheet_id","split"}`

| `rejection_type` | 건수 | 생성 방식 |
| --- | ---: | --- |
| `avoid_example` | 20,024 | 3트랙 10,640건의 모든 `avoid_examples` 항목을 `rejected`로 승격, `chosen`은 정답 발화(멀티턴은 첫 응답자 B 턴) |
| `wrong_addressing` | 1,485 | 시트 `sample_line` 100쌍 + 실제 레코드 기반 1,385쌍: 유효 호칭(`self_term`/`target_term`)을 `forbidden_terms`로 교체(없으면 삽입) |
| `taboo_word` | 2,458 | 시트 `sample_line` 100쌍 + 실제 레코드 기반 2,358쌍: 세계관 금기어(슬랭 제외)를 문장에 삽입 |
| `modern_slang` | 2,457 | 시트 `sample_line` 100쌍 + 실제 레코드 기반 2,357쌍: 현대 슬랭을 문장에 삽입 |
| `ending_mismatch` | 2,182 | 시트 `sample_line` 100쌍 + 실제 레코드 기반 2,082쌍: `allowed_endings` 종결어미를 `forbidden_endings`로 교체 |
| **합계** | **28,606** | **시트 위반 비중 30.00% (8,582/28,606)** · train 23,680(시트 위반 7,104 = 30.00%) · eval_unseen 4,926(1,478 = 30.00%) |

- **리밸런싱 규칙**: 스플릿별 `target = round(avoid × 0.30 / 0.70)`로 시트 위반 반례 목표 수를 정하고, `sheet_id × rejection_type` 버킷을 라운드로빈으로 돌며 시트 100종과 위반 유형 4종에 고르게 배분합니다(결정적). 합성 반례는 `chosen`이 해당 지표에서 깨끗한 레코드만 고르고, `rejected`를 `sheet_lib.analyze_text`로 검사해 의도한 위반이 검출되는 것만 채택합니다.
- **2단계 분리 (`--stage`)**: 기본 `balanced`는 리밸런싱된 `dpo_train_balanced.jsonl` + `dpo_eval_unseen_balanced.jsonl`을 씁니다. `--stage 1`은 번역투 `avoid_example` 전용(`dpo_stage1_translationese.jsonl`, train 스플릿), `--stage 2`는 시트 위반 4종 전용(`dpo_stage2_sheet_compliance.jsonl`, train 스플릿)이며 **stage1 + stage2 = dpo_train_balanced**입니다. `--stage all`은 4개 파일을 모두 씁니다.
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
- `--json PATH`로 전체 리포트를 저장하고, 최고 유사도가 `--threshold`(기본 0.99)를 넘거나 완전 중복이 있으면 경고를 출력하고 종료 코드 2로 끝납니다.

**v0.9.0 실측 감사 결과 (있는 그대로)**

| 범위 | 표본 | 완전 중복 | char 3-gram | char 4-gram | 어절 3-gram | 어절 4-gram | 최고 유사도 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `sheets` (시트 80 vs 20) | 100 시트 | 0 | 83.64% | 75.75% | 42.13% | 33.53% | 0.8512 (`cs093` vs `cs016`) |
| `sft` 재구성 (sample_line + 배정 chosen) | train 8,877 / eval 1,863 | 0 | 91.96% | 79.61% | 20.01% | 10.42% | 0.9863 (`g1851_witty_deadpan@cs092` vs `s0158_witty_deadpan@cs051`) |

- 완전 일치 중복은 0건이지만, 시트는 같은 말투의 템플릿(예: `customer_support` 두 시트, 사극 왕·선비 계열)에서 0.8대, SFT chosen은 같은 상황 패밀리의 병렬/유사 문장(예: “근황 확인하시겠습니까?” vs “근황을 확인하시겠습니까?”)에서 **0.98대의 준중복**이 있습니다. 누수 감사는 이 사실을 숨기지 않고 Top-5와 수치로 리포트합니다.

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

### 치환자·조사 보존 검증기 (`scripts/eval_placeholders.py`, v0.9.0)

표준 라이브러리만으로 `data/generative/placeholder_josa_v9.jsonl`의 치환자·UI 태그·조사 쌍을 검증합니다.

```bash
python3 scripts/eval_placeholders.py                    # 데이터셋 120건 정합성 검사 (누락·변형 0건이면 rc 0)
python3 scripts/eval_placeholders.py --self-test        # 데이터 정합성 + gold 100% + probe 5종 자체 검증
python3 scripts/eval_placeholders.py --predictions preds.jsonl --show-violations 20 --json report.json
```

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
```

`dist/`는 `.gitignore` 대상입니다. `dataset_card/README.md`의 YAML 메타데이터 카드가 `dist/README.md`로 복사되므로, Hugging Face 계정/토큰이 준비되면 `dist/` 폴더를 그대로 데이터셋 저장소로 업로드하면 됩니다.

```python
from datasets import load_dataset
ds = load_dataset("haideloong-cyber/ko-maltu-db")  # 업로드 후
```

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

## 로드맵

- [x] 스키마 · 18종 일상 말투 분류표 · 시드 데이터(40건) · 검증 스크립트
- [x] 일상 확장 시드 데이터 v1 — 일상 상황 30개 추가, 총 35개 상황 · 328건
- [x] GitHub Actions 자동 검증 워크플로(`validate.yml`) 추가
- [x] 캐릭터·페르소나 & 지역 사투리 12종 추가 — 14개 상황 · 168건
- [x] 콘셉트 캐릭터 6종 추가 — 14개 상황 · 84건
- [x] 일상 확장 시드 데이터 v2 — 일상 상황 26개 추가, 260건
- [x] 캐릭터·사투리·콘셉트 v2 — 10개 상황 × 18종 = 180건 (**총 85개 상황 · 1,020건**, 36종 말투)
- [x] **v0.2.0 품질 고도화** — `domain`+정규화 `category` 2단계 분류, `avoid_examples` 필수화, 엄격 검증기·단위 테스트·통계 리포트·Few-shot 빌더·HF 패키징·SHA256SUMS
- [x] **v0.3.0 밸런스·평가 하네스** — `seed/` 부족 말투 5종 보강 + 고객 응대 신규 상황 7개(`s0062`~`s0068`), `relationship` 가변성 규칙 문서화, `scripts/eval_style.py` 경량 평가 하네스·단위 테스트 (**총 92개 상황 · 1,140건**)
- [x] **v0.4.0 3트랙 구축** — 트랙 B 순수 생성형 200건(`data/generative/native_ko_v1.jsonl`), 트랙 C 멀티턴 60대화/192턴(`data/multiturn/conversations_v1.jsonl`), 3트랙 자동 라우팅 검증기·통계·`scripts/export_sft.py` LoRA SFT 변환기·단위 테스트 (**총 9개 파일 · 1,400건**) 
- [x] `seed/` 부족 말투 보강 (`customer_support`, `empathy_care`, `historical_gentle`, `senior_blunt`, `energetic_extrovert`)
- [x] **v0.5.0 5,000건 배치 확장** — 리라이트 2,800건(177개 상황)·생성형 1,800건·멀티턴 400대화/1,276턴 (**총 18개 파일 · 5,000건**)
- [x] **v0.6.0 10,000건 확장** — 리라이트 5,000건(299개 상황)·생성형 4,000건·멀티턴 1,000대화/3,188턴 (**총 31개 파일 · 10,000건**)
- [x] **v0.7.0 캐릭터 시트·DPO·자동 채점기** — 가상 캐릭터 시트 100종(80 train / 20 eval_unseen), `--with-sheet` SFT(8,259 + 1,741), `export_dpo.py` 19,144 페어, `eval_sheet.py` 4대 지표 채점기 (**테스트 135건 · SHA256SUMS 33개 파일**)
- [x] **v0.8.0 실전 학습 전 리스크 정리** — 희소 구간 보강(+200 생성형 `g4001`~`g4200` · +40 멀티턴 `m1001`~`m1040`), DPO 리밸런싱 **27,463페어(시트 위반 30.00%)** + 2단계 분리(`--stage`), `audit_leakage.py` 누수 감사, `eval/unseen_60_rubric.jsonl` 60건 + `RUBRIC.md` (**전체 10,240건 · 33개 데이터 파일 · 테스트 153건 · SHA256SUMS 35개 파일**)
- [x] **v0.9.0 실전 투입력 고도화** — 초단문·리액션 160건(`g4201`~`g4360`) · 치환자·조사 보존 120건(`g4361`~`g4480`) + `eval_placeholders.py` · 모름/거절 120건(`g4481`~`g4600`) · `run_baseline.py` + `BENCHMARK.md`(미실행 TBD) (**전체 10,640건 · 36개 데이터 파일 · 테스트 179건 · SHA256SUMS 38개 파일**)
- [ ] 일상 상황 확장 (현재 리라이트 299개 상황 · 5,000건, 전체 10,640건)
- [ ] 관계별(친한 친구 / 연인 / 직장 상사 / 고객 / 가족) 화용 변화 세트 추가
- [x] 지역 방언(경상·전라·충청·강원·제주) 선택 확장
- [x] LLM Few-shot 프롬프트 빌더 및 Hugging Face 패키징 준비 (`build_fewshot.py`, `export_hf.py`, `dataset_card/`)
- [ ] Hugging Face Datasets 실제 업로드 (HF 계정·토큰 확보 후 `dist/` 업로드)
- [ ] 방언·캐릭터 말투 원어민 검수 후 `reviewed_by_native: true` 반영

## 라이선스

- 데이터(`data/`, 병합본 JSONL/Parquet): [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/) (출처 표기 시 상업적 이용 가능)
- 문서(`README.md`, `CONTRIBUTING.md`, `taxonomy.md`, `dataset_card/` 등 `*.md`): CC-BY-4.0
- 코드 및 스키마(`scripts/`, `schema/`, `tests/`): MIT License
