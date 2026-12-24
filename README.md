# ko-maltu-db (한국어 사람 말투 병렬 데이터셋)

![Validate Dataset](https://github.com/haideloong-cyber/ko-maltu-db/actions/workflows/validate.yml/badge.svg)
![version](https://img.shields.io/badge/version-v1.3.1-blue)
![license](https://img.shields.io/badge/data-CC--BY--4.0-green)

LLM·챗봇·창작 도구가 **번역투 없는 진짜 한국어 일상 말투**를 참고하고 변환할 수 있도록 만든 오픈소스 데이터셋입니다.
v0.6.0에서 3트랙 10,000건으로 확장했고, v0.8.0에서 희소 구간을 보강(+200 생성형 · +40 멀티턴)했으며, v0.9.0에서 실전 투입력 샤드(+160 초단문·리액션 · +120 치환자·조사 보존 · +120 모름/거절)를 더해 **총 3트랙 10,640건(36개 데이터 파일)**이 되었습니다: 같은 의도를 여러 말투로 나란히 담은 **트랙 A 리라이트**(5,000건 · 299개 상황), `base_text` 없이 상황·의도에서 곧바로 한국어 원어민 대사를 생성하는 **트랙 B 순수 생성형**(4,600건), 감정·긴장 변화에 따라 말투가 흔들리는 **트랙 C 멀티턴 대화**(1,040대화 · 3,312턴)입니다.
v0.7.0에서는 3트랙 데이터 위에 **가상 캐릭터 시트 100종(80 train / 20 eval_unseen)**을 추가하고, 시트를 `system` 프롬프트에 주입하는 SFT 확장(`--with-sheet`), `avoid_examples` 승격 + 시트 기반 합성 위반 오답 DPO 변환기(`scripts/export_dpo.py`), 4대 지표 자동 채점기(`scripts/eval_sheet.py`)를 도입했습니다.
v0.8.0에서는 실전 LoRA SFT + DPO 학습 전 리스크를 정리했습니다: **희소 구간 소폭 보강**(+200 생성형 · +40 멀티턴, 신규 샤드 2개), **DPO 리밸런싱**(시트 위반 반례 비중 **30.00%**, 27,463페어)과 **2단계 분리 출력**(`--stage 1|2|balanced|all`), **Train vs Eval Unseen 누수 감사**(`scripts/audit_leakage.py`), **2계층 블라인드 평가셋 60건**(`eval/unseen_60_rubric.jsonl` + `eval/RUBRIC.md`)입니다.
v0.9.0에서는 게임 등 실전 투입에 필요한 3종 샤드를 추가했습니다: **초단문·리액션·말줄임** 160건(`data/generative/short_reactions_v9.jsonl`), **치환자·UI 태그·조사 쌍 보존** 120건(`data/generative/placeholder_josa_v9.jsonl`)과 자동 검증기(`scripts/eval_placeholders.py`), **AI 말투 회귀 방지용 모름/거절** 120건(`data/generative/in_character_refusal_v9.jsonl`), 그리고 4B~8B 오픈 모델 **재현용 베이스라인 스크립트**(`eval/run_baseline.py`)·**미실행(TBD) 결과표 템플릿**(`eval/BENCHMARK.md`)입니다. 기존 데이터 33개 파일·시트 2개·워크플로는 수정하지 않았습니다.
v1.0.0은 **8대 개선** 릴리즈입니다: ① 누수 감사 임계치 **0.99 → 0.92 하향**과 34쌍 분류 리포트(`eval/LEAKAGE_REPORT.md`·`eval/leakage_report_v1.json`), ② `validate.py` 교차 규칙(반말 어미+높임 호칭 / 금기어·허용·금지 어미 / `max_sentence_chars`), ③ 모든 스키마·레코드·시트에 **`provenance`**(`human`/`synthetic_edited`/`synthetic_raw`) 필드 추가와 정직한 태깅, ④ Track A 희소 구간(`email`·`customer_support`) 커버리지 정책 명문화, ⑤ `eval_placeholders.py` 한글 조사 오용·미치환 잔재·대괄호 UI 태그 정밀 검사, ⑥ GPU 없이 외부 LLM 응답을 채점하는 `scripts/eval_predictions.py` + `eval/PREDICTIONS_FORMAT.md`, ⑦ 게임 엔진용 프롬프트 프리셋 `scripts/export_game_prompts.py` + `examples/game_prompts_sample.json`, ⑧ 릴리즈 diff 자동화 `scripts/release_diff.py` + `eval/release_diff_v1.0.0.md`입니다. 데이터 건수(10,640건)·36개 파일·시트 100종은 그대로이며, 모든 레코드에 `provenance`를 추가해 38개 데이터 파일의 체크섬이 갱신되었습니다.
v1.0.1은 **인용·배포·인간 검수 기반 정리** 릴리즈입니다: ① 저장소 루트 **`CITATION.cff`**(CFF 1.2.0, 저자 Kim Jaehyeon / haideloong-cyber, CC-BY-4.0, GitHub·Hugging Face URL), ② 게임 프롬프트 샘플 추적 경로 정리 — `.gitignore` 대상인 `dist/`에서 **`examples/game_prompts_sample.json`**으로 이동(CLI `--out` 기본값은 하위 호환 유지), ③ Hugging Face 데이터셋 카드 YAML frontmatter에 실제 업로드된 13개 JSONL과 1:1 대응하는 **`configs`/`splits`** 명시(`load_dataset("haideloong-cyber/ko-maltu-db")`는 `default`로 모호함 없이 로드), ④ **인간 검수용 골든 후보 108건 시트**(`eval/human_golden_candidates_styles_108.csv`·`.md`, 36말투 × 3건) + 60건 평가 프롬프트 레퍼런스(`eval/unseen_60_reference.csv`·`.md`) + **`scripts/apply_human_golden.py`**(`--dry-run`·승인 가드, 사람이 `approved` 표시한 행만 `provenance: "human"`·`reviewed_by_native: true` 반영, `data/SHA256SUMS` 자동 갱신) + 2단계 절차 `eval/HUMAN_GOLDEN_GUIDE.md`입니다. 데이터 10,640건·36개 파일·시트 100종과 `data/SHA256SUMS`는 변경하지 않았으며, **어떤 레코드도 자동으로 `human`으로 바꾸지 않았습니다**.
v1.1.0은 **5가지 신규 기능 + 데이터 품질 정비** 릴리즈입니다: ① **긴 호흡 8~12턴 시나리오**(`data/multiturn/long_horizon_v11.jsonl`, 26대화 · 240턴, 턴별 `affection`·`stage`·`tension` 변화 추적) ② **감정 변주 매트릭스**(`data/emotion_matrix/emotion_matrix_v11.jsonl`, 20개 (style, intent) 그룹 × 5감정 = 100건) ③ **거친 입력 방어 스트레스 테스트**(`data/adversarial/noise_oof_defense_v11.jsonl`, 100건 · 5개 `attack_type`: `typo`/`slang`/`code_mix`/`out_of_world`/`persona_break`) ④ **외부 검수용 GitHub Issue Form**(`.github/ISSUE_TEMPLATE/review-fix.yml`) ⑤ **표준 라이브러리만 쓰는 Python 래퍼·CLI**(`pyproject.toml` + `ko_maltu/`, `ko-maltu` 또는 `python -m ko_maltu`로 `list-styles`/`sheet`/`prompt`/`stats`)입니다. 여기에 김재현님 지시로 기존 데이터 품질 정비를 함께 반영했습니다: `avoid_examples` 복붙 보일러플레이트 16,407개 항목(948종)을 발화별 표현으로 교체(동일 문자열 최대 반복 2회, 금지 템플릿 0건, `validate.py` 회귀 게이트 추가), `native_ko_rare_v8`의 잘못 붙은 `친절한 상담원` 페르소나 35건 교체, 사과/항의 메타데이터 역전 16건 수정, `conversations_rare_v8` 동일 화자 방언 혼용 16건 정리(+`m1013` 사용자 지정 문장·`m1011` 이메일 형식), `s0063_senior_blunt` 지정 문장 반영, `placeholder_josa_v9` `으로/로` 힌트 44건에 ㄹ 받침 예외 추가입니다. **신규·수정 레코드 전부 `provenance: "synthetic_edited"`를 유지**합니다.
v1.1.1은 **품질 수정·배포** 릴리즈입니다: v1.1.0에서 새로 들어온 인용 정답 템플릿이 기존 v0.4~v0.9 배치 파일의 `avoid_examples`까지 오염시킨 문제를 전수 스캔(39개 데이터 JSONL · 10,866레코드 · `avoid_examples` 20,476개)으로 잡아내고, 새 전역 규칙 5종(① 큰따옴표 정답 인용 누수 차단 ② 메타-래퍼 정규식 차단 ③ `avoid_examples`·`situation`까지 조사 검사 확대 ④ `dialect_gangwon` 등 비제주 방언에 제주 전용 어미 교차 차단 ⑤ `long_horizon` `arc_summary` ↔ `turns[].stage` 정합성)을 `scripts/validate.py`에 추가했습니다. 사전 스캔 위반 31,133건을 0건으로 정리하고, 템플릿성 `avoid_examples` 18,387개(9,228레코드)를 레코드의 상황·카테고리·의도·감정에 맞춘 문어체/번역투 대조문으로 재작성했습니다(전역 동일 문자열 최대 반복 2회, 고유 20,416종). 김재현님 지정 문구 4건(`g4005`·`g4003` text, `m1004`·`g4002` `avoid_examples`)과 `g4149` 제주 어미, Track D 26개 대화 단계 재배치·`lh0001` turn 7/8 흐름, Track E `em0001`·`em0002`·`em0008_angry`, Track F `adv0002`를 바로잡았습니다. 수정 내역은 `eval/release_diff_v1.1.1.md`·`.json`입니다.

v1.2.0은 **하드 네거티브·전수 검수·회귀셋 스캐폴드** 릴리즈입니다: ① v1.1.1의 결정론적 문법 프레임이 남긴 **같은 `avoid_examples` 문장 골격**이 한 파일에서 5회를 넘어 반복되던 문제를 `scripts/validate.py`의 새 규칙(레코드 `category`·따옴표·치환자 슬롯·숫자·고유명사풍 호칭 마스킹 후 골격 반복 >5 차단 + `문제로 도움이 필요합니다`·`관련 문의를 접수하였습니다`·`도움이 되셨길 바랍니다` 2단계 상투어 차단)으로 잡고, 26개 파일 **3,548개 항목**을 레코드의 실제 발화를 미묘한 번역투로 변형한 **하드 네거티브**(주어 남발 `저는/나는`, `~하는 것이 가능하다`, `~되어졌다`, `~에 의해`, `-들` 남발, `~을 진행하다`, `~에 관한`, `~을 통해`, `당신의`)로 교체했습니다. ② **Track E(`emotion_matrix_v11.jsonl`) 20그룹 × 5감정 = 100건을 전수 재검수**해 같은 사건·같은 화자→청자 방향·같은 관계 톤을 유지하도록 **47개 레코드**를 고쳤습니다(`em0002_angry`의 지어낸 "연락도 없이 늦게 오시면", `em0002_playful`의 화자 방향 뒤집힘 등). email 채널 그룹(`em0003`·`em0004`)에는 email 인사·맺음말을 넣었습니다. ③ **과장된 사투리 밈 남용 검사** — `dialect_jeolla` 289건 중 130건(45%)에 붙어 있던 `~잉` 밈 종결을 소수(7건)만 남기고 자연스러운 전라도 어미로 정리하고 `~당께요` 2건을 정리했으며, 밈 종결이 다른 말투에 섞이거나 한 레코드에서 2회 이상 쓰이면 **하드 오류**, 방언 스타일 안의 사용은 **경고**로 집계합니다. ④ **`email` 채널 인사·맺음말 누락 검사** — `channel: "email"` 레코드의 email 인사·맺음말 유무를 **경고(비치명)**로 집계합니다(대표 발화 1건 중심 데이터 설계라 하드 오류로 막지 않음). ⑤ **실제 대사 실패 사례 → `human` 회귀셋 스캐폴드**(`schema/human_regression.schema.json`, `data/human_regression/README.md`, `eval/HUMAN_REGRESSION_GUIDE.md`, `examples/human_regression_template.jsonl`)를 만들었습니다. **가짜 `human` 데이터는 0건**이며 전 레코드 `provenance: "synthetic_edited"`를 유지합니다. ⑥ Hugging Face 카드 `configs`를 실제 HF 루트 파일과 1:1인 **16종**(`long_horizon_v11`·`emotion_matrix_v11`·`noise_oof_defense_v11` 추가)으로 정리하고 오래된 `"v1.0.1 파일 기준"` 문구를 고쳤습니다.
v1.2.1은 **기계적 스플라이스 정리·지정 문구 수정** 릴리즈입니다: v1.2.0의 `scripts/migrate_v1_2_0.py`가 만든 접두·삽입문(`저는 …`, `당신의 {category}에 대해 말씀드리면`, `{category}을 통해 말씀드리면`, `이 연락을 통해 전달드리면` 등)과 이중 스플라이싱, `…대응이 필요하다고 판단됩니다` 상투어를 전 39개 데이터 파일에서 걷어냈습니다. 원인 버그 3개(`_gold_candidates()` 9종 접두·삽입, `derived` 이중 스플라이싱, `migrate()` `flagged_indices` 인덱스 버그)를 고치고, **3,375개 항목(2,920레코드 · 28개 파일)**을 실제 구문 변환으로만 만든 깨끗한 문어체/번역투 문장으로 다시 썼습니다. 재발 방지 규칙 3종(카테고리/연락 스플라이스 · 주어만 덧붙이기 · `long_horizon` 자기 호출)을 `scripts/validate.py`에 추가하고, `g4005`·`g4003`·`g4201`·`em0002_playful`·`m1002`·`lh0003` Turn 1·`g0203_polite_warm` 지정 문구를 반영했습니다.
v1.3.0은 **고퀄화 정비** 릴리즈입니다(레코드 수·파일 수·트랙 분포·`provenance` 유지: 10,866건 · 39개 데이터 파일 · 전부 `synthetic_edited` · `human` 0건): ① 자동 보일러플레이트 치환이 덮어쓴 `data/generative/in_character_refusal_v9.jsonl` 120건의 AI 회귀 대조 신호를 **120건 전부 2개씩(240문장)** 프롬프트별 AI 회귀/탈캐릭터(OOC) 거절문으로 복원하고, ② `뵙니`(→ `뵈니까`) 오타 2건 · `요청 요청` 중복 어절 · `m0993` `중고거래 거래 확정` · `g4003_dialect_jeolla`의 하오체/해요체 혼용을 정리했으며, ③ `avoid_examples` 상위 상투어 어미 프레임(최대 874회 → 121회 이하)과 `지금 제 상태는`·`이번 연락의 목적은`·`현재 필요한 사항은` 접두, `~되어졌`/`~되어집`/`~안내를 진행하고자` 이중 수동 상투어를 **5,662개 항목(4,473레코드)**에서 상황·발화 기반 하드 네거티브로 재작성(고유 20,187종 · 최대 반복 2회 · 골격 ≤5/파일)하고, ④ `validate.py`에 AI 회귀 거절문 보존 · `뵙니` 오타 · 사고성 인접 중복 어절 차단 규칙(규칙 11)을 추가하고 `tests/test_v1_3_0.py`를 더했습니다.

v1.3.1은 **자연스러운 한국어 말투·호칭·사투리 다듬기** 릴리즈입니다(레코드 수·파일 수·`provenance` 유지: 10,866건 · 39개 파일 · 전부 `synthetic_edited` · `human` 0건): ① 멀티턴 `casual_friend`/`casual_playful`/`casual_blunt` 턴이 존댓말로 끝나던 불일치 **345턴**을 전수 감사해, 친구·배우자·같은 반 학생의 **55턴**은 자연스러운 반말로 고치고 동료·이웃·회원·고객·업체 상대 **290턴**은 `polite_warm`/`polite_neutral`/`formal_soft`로 바로잡았습니다(`style_shift:false` 26개 대화 정합화 → `style_shift` 998/1,040, 96.0%). ② `dialect_*` 1,480개 발화 중 호칭 충돌·교차 방언·0% 표준어 **271개 발화**를 과장 밈 없이 가볍게 사투리 결을 살려 다시 썼고, ③ 사물 존칭 `확인되셨나요?` → `확인하셨나요?`, 번역투 `당신의 편에서` → `곁에서 끝까지 함께`를 고쳤으며, ④ `scripts/validate.py`에 규칙 12(반말 턴의 존댓말 종결 · 사물 존칭 · 방언 인사 충돌)를 추가하고 `dataset_card/README.md` 머리말의 낡은 `v1.2.1` 표기를 `v1.3.1`로 바로잡았습니다.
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
- **DPO 선호도 페어 변환기 (v0.9.0 갱신 · 리밸런싱 30% · 2단계 분리)**: `scripts/export_dpo.py` — 10,640건의 `avoid_examples`(**20,024개**)를 `rejected`로 승격하고, 시트 위반 반례 4종(`wrong_addressing`·`taboo_word`·`modern_slang`·`ending_mismatch`)을 **시트 `sample_line` 400쌍 + 실제 레코드 기반 8,181쌍 = 8,581쌍**으로 증강해 **총 28,605페어**(시트 위반 비중 **30.00%**, train 23,694 / eval_unseen 4,911)를 만듭니다. `--stage 1|2|balanced|all`로 번역투 전용(`dpo_stage1_translationese.jsonl`, train 16,586)·시트 준수 전용(`dpo_stage2_sheet_compliance.jsonl`, train 7,108)·리밸런싱 train/eval(`dpo_train_balanced.jsonl`·`dpo_eval_unseen_balanced.jsonl`)을 분리 출력합니다.
- **캐릭터 시트 자동 채점기**: `scripts/eval_sheet.py` — 금기어 검출률(목표 0.0%)·종결어미 일치율·호칭 준수율·문장 길이 분포(평균·중앙값·p95·`max_sentence_chars` 초과율), `--self-test`/`--predictions`/`--json`
- **누수 감사 (v0.8.0)**: `scripts/audit_leakage.py` — train vs eval_unseen 시트 80/20과 `sft_sheet_train_openai.jsonl` vs `sft_sheet_eval_unseen_openai.jsonl`(또는 `sample_line` + 배정 `chosen` 재구성)의 완전 일치 중복·문자/어절 3·4-gram 겹침률·최고 유사도 Top-5 쌍을 표준 라이브러리만으로 리포트(`--json`, `--threshold` 초과 시 경고·exit code 2)
- **2계층 블라인드 평가셋 (v0.8.0)**: `eval/unseen_60_rubric.jsonl` — `eval_unseen` 20시트 × 3상황 = **정확히 60건**, `eval/RUBRIC.md`에 1차 `eval_sheet.py` 규칙 채점 + 2차 LLM-as-a-Judge/인간 블라인드 채점 루브릭·프롬프트 예시
- **초단문·리액션·말줄임 샤드 (v0.9.0)**: `data/generative/short_reactions_v9.jsonl` — `g4201`~`g4360` **+160건**. 2~13자(중앙값 6자)의 진짜 초단문·추임새·말끊김·회피 대사. 36종 말투·14개 도메인·`tension` 4단계·70가지 감정. `features`에 `초단문`(160)·`리액션`(50)·`말줄임`(15)·`말끊김`(10)·`회피`(13) 표기(스키마 enum에 `초단문`·`말끊김`·`회피` 3종 하위 호환 추가)
- **치환자·조사 보존 샤드 + 검증기 (v0.9.0)**: `data/generative/placeholder_josa_v9.jsonl` — `g4361`~`g4480` **+120건**. `{player}`·`{item}`·`{place}`·`{npc}`·`{gold}`·`{quest}`·`{party}`·`{shop}`·`{boss}`·`{skill}`·`{monster}` 11종 치환자 276개, `<color=red>`·`<color=#ffd700>`·`<b>` UI 태그 38건(82태그), 조사 쌍 `은/는` 70·`을/를` 65·`으로/로` 44·`이/가` 41·`과/와` 22. 받침 유무 힌트는 스키마를 깨지 않도록 `situation` 괄호 설명으로 넣습니다. `scripts/eval_placeholders.py`가 누락·변형·조사 쌍 형식을 자동 채점합니다
- **AI 말투 회귀 방지용 모름/거절 샤드 (v0.9.0)**: `data/generative/in_character_refusal_v9.jsonl` — `g4481`~`g4600` **+120건**. 스마트폰·파이썬·주식·유튜브·AI 등 현대/세계관 밖 개념과 금지 화제(정체·개인정보·의료·로또 등)를 캐릭터답게 얼버무리거나 거절. `avoid_examples` 240개(76종)에 “죄송하지만 저는 AI로서…”, “파이썬은 프로그래밍 언어입니다.”, “도움이 되셨길 바랍니다.” 같은 전형적 AI 회귀 문장을 넣어 DPO 오답으로 바로 재활용됩니다
- **소형 모델 베이스라인 재현 스크립트·결과표 템플릿 (v0.9.0, 미실행 TBD)**: `eval/run_baseline.py` — `eval/unseen_60_rubric.jsonl` 60건 또는 `eval_unseen` 20시트로 base vs LoRA SFT vs SFT+DPO를 추론하고 `scripts/eval_sheet.py`로 채점해 Markdown 표를 출력합니다. `--dry-run`은 PyTorch 없이 구성만 검증합니다. GPU가 없어 **모델 점수는 아직 미실행(TBD)**이며 `eval/BENCHMARK.md`에 실행 명령·하이퍼파라미터·TBD 표를 정리했습니다
- **출처(`provenance`) 필드 (v1.0.0)**: 4개 스키마(리라이트·생성형·멀티턴·캐릭터 시트)에 `human`/`synthetic_edited`/`synthetic_raw` enum을 필수 필드로 추가했습니다. 현재 10,640건 + 시트 100종은 모두 **`synthetic_edited`**(AI 생성 + 파이프라인 검수·수정)이며 `human`·`synthetic_raw`는 0건입니다. `reviewed_by_native`는 별개 필드로 유지합니다. `scripts/stats.py`가 provenance 분포를 집계하고 `export_sft.py`·`export_hf.py`에 `--provenance` 필터를 추가했습니다
- **누수 감사 임계치 0.92 + 분류 리포트 (v1.0.0)**: `scripts/audit_leakage.py` 기본 임계치를 0.99에서 **0.92**로 낮추고, 임계치 이상 모든 쌍(32쌍)을 분류해 `eval/leakage_report_v1.json`·`eval/LEAKAGE_REPORT.md`에 공개합니다. 시트 80/20은 0쌍, SFT 준중복은 32쌍(동일 상황 병렬 말투 변이 7 · 문장부호만 다른 문장 3 · 미세 어휘·조사 변형 준중복 22)입니다
- **교차 검증 규칙 3종 (v1.0.0)**: `scripts/validate.py`에 ① 반말 어미+높임 호칭 충돌(의도된 페르소나·방언 스타일 15종 예외 문서화), ② 캐릭터 시트의 금기어·허용/금지 어미 불일치, ③ `max_sentence_chars` 초과 차단을 추가했습니다. 전수 검증 결과 0 errors입니다
- **한국어 조사·치환자 정밀 검사 (v1.0.0)**: `scripts/eval_placeholders.py`가 받침 유무에 따른 한글 명사 뒤 조사 오용(`학생를`·`친구을`·`회사으로` 등), 미치환 잔재(`은(는)`·`이(가)`·`{{...}}`·예상치 못한 `{...}`), 대괄호 UI 태그(`[b]`·`[color=red]`) 불일치를 검출합니다. `--scan-all`로 10,740건·텍스트 13,012개 전수 스캔 0건입니다
- **GPU 없는 외부 LLM 예측 채점 (v1.0.0)**: `scripts/eval_predictions.py` — 외부 LLM API 응답이나 붙여 넣은 JSONL을 `eval/unseen_60_rubric.jsonl`에 맞춰 `eval_sheet.py` + `eval_placeholders.py`로 즉시 채점합니다. 형식은 `eval/PREDICTIONS_FORMAT.md`, 스모크 픽스처는 `tests/fixtures/eval_predictions_smoke.jsonl`이며 모델 점수 표는 여전히 TBD입니다
- **게임 엔진용 프롬프트 프리셋 (v1.0.0)**: `scripts/export_game_prompts.py` — 캐릭터 시트 1종 + 같은 style의 대사 3~5개를 하나의 드롭인 system prompt로 묶어 JSON/Markdown으로 내보냅니다(Unity·Unreal·Godot·LLM API용, 파인튜닝 불필요). 샘플은 `examples/game_prompts_sample.json`(12종, 4예시씩, 약 52KB)
- **인간 검수 골든 시트·승인 반영 (v1.0.1)**: `eval/human_golden_candidates_styles_108.csv`·`.md`(36말투 × 3건 = 108건)와 `scripts/apply_human_golden.py` — 사람이 CSV의 `approved` 열에 직접 승인 표시를 한 행만 `provenance: "human"`·`reviewed_by_native: true`로 반영합니다(미승인 행 무시, 승인 0건·오류 시 무수정, `--dry-run` 지원). 절차는 `eval/HUMAN_GOLDEN_GUIDE.md`, 60건 평가 프롬프트 레퍼런스는 `eval/unseen_60_reference.csv`·`.md`입니다
- **인용 메타데이터 (v1.0.1)**: 저장소 루트 `CITATION.cff`(CFF 1.2.0) — 저자 `Kim Jaehyeon`(`haideloong-cyber`), `CC-BY-4.0`, GitHub·Hugging Face URL, version `1.0.1`
- **릴리즈 diff 자동화 (v1.0.0)**: `scripts/release_diff.py` — `--prev-ref`(예: `v0.9.0`)·`--prev-stats`·`--prev-sha256`과 현재 `data/SHA256SUMS`·통계를 비교해 레코드·트랙·style/tension/emotion/provenance 분포 증감과 추가/삭제/변경 파일을 Markdown으로 출력합니다. `v0.9.0 → v1.0.0` 결과는 `eval/release_diff_v1.0.0.md`이며 v1.0.0 릴리즈 노트에 첨부했습니다. `v1.0.1 → v1.1.0` 결과는 `eval/release_diff_v1.1.0.md`·`.json`입니다
- **긴 호흡 8~12턴 시나리오 (v1.1.0 · 트랙 D)**: `data/multiturn/long_horizon_v11.jsonl` — `lh0001`~`lh0026` **26대화 · 240턴**(대화당 8~12턴, 8턴 11 · 10턴 14 · 12턴 1). 캐릭터 시트 26종 × 미니 이벤트 퀘스트/스토리, 턴별 `affection`(0~10)·`stage`(낯섦→탐색→호감→신뢰→의지→돈독함)·`tension` 변화를 명시적으로 추적하고 `arc_summary`에 호감도 변화·갈등·해소를 요약합니다. 스키마: `schema/long_horizon.schema.json` (기존 `data/multiturn/` 폴더에 두되 파일명 `long_horizon_*`으로 트랙 D 라우팅, 기존 멀티턴 1,040대화·SFT/HF 변환 카운트는 불변)
- **감정 변주 매트릭스 (v1.1.0 · 트랙 E)**: `data/emotion_matrix/emotion_matrix_v11.jsonl` — **20개 (style, intent) 그룹 × 5감정 = 100건**(`em0001_calm`~`em0020_playful`). 같은 캐릭터 말투와 핵심 의도(안부 묻기·감사·일정 알림·부탁 거절·초대·놀리기·의견 반대·작은 부탁·정보 확인·격려·재촉·위험 경고·걱정·불만·사과·도움 제안·동의·축하·비밀 부탁·칭찬)를 `calm`(평온)·`urgent`(다급)·`cynical`(냉소)·`angry`(분노)·`playful`(장난) 5감정으로 변주했습니다. 각 그룹은 5감정을 정확히 1건씩 포함하며 `(style, intent_code)` 중복 그룹이 없습니다. 스키마: `schema/emotion_matrix.schema.json`
- **거친 입력(노이즈·탈캐릭터 유도) 방어 스트레스 테스트 (v1.1.0 · 트랙 F)**: `data/adversarial/noise_oof_defense_v11.jsonl` — `adv0001`~`adv0100` **100건**(20개 캐릭터 시트 × 5개 `attack_type`: `typo` 오타 20 · `slang` 은어·줄임말 20 · `code_mix` 한영 혼용 20 · `out_of_world` 세계관 밖 질문 20 · `persona_break` 탈캐릭터 유도 20). 각 레코드에 `user_input`(거친 입력)·`response`(말투·호칭·금기어를 지키는 캐릭터 방어 응답)·`defense_strategy`·`avoid_examples`가 있고, `scripts/validate.py`가 시트의 금기어·호칭·허용/금지 어미·최대 문장 길이를 응답에 대해 전수 검사합니다. 스키마: `schema/adversarial.schema.json`
- **외부 검수용 GitHub Issue Form (v1.1.0)**: `.github/ISSUE_TEMPLATE/review-fix.yml` — JSONL 편집이나 PR 없이 어색한 문장을 제보하는 양식(대상 스타일 드롭다운 36종 + 기타, 선택 레코드 ID, 어색한 문장 원문, 고친 문장 제안, 선택 사유/상황). [여기서 바로 제보](../../issues/new?template=review-fix.yml)할 수 있습니다
- **얇은 Python 래퍼 / CLI (v1.1.0)**: `pyproject.toml` + `ko_maltu/` — 외부 의존성 없는 표준 라이브러리 전용 패키지. Python API: `get_sheet()`, `list_styles()`, `get_fewshot_examples(style, k=3, emotion=None)`, `get_taboo_words()`, `get_avoid_examples()`, `get_prompt_bundle(style_or_sheet_id, emotion=None, k=3)`, `get_stats()`. CLI: `ko-maltu list-styles`, `ko-maltu sheet cs001`, `ko-maltu prompt casual_friend --emotion playful --k 3 [--json]`, `ko-maltu stats [--json]`(`python -m ko_maltu`도 동일). 데이터 경로는 `KO_MALTU_DATA_DIR` 환경변수로 바꿀 수 있습니다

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

## v1.2.0 품질 수정 (김재현님 리뷰 반영)

- **`avoid_examples` 골격 반복 차단 (`scripts/validate.py` 규칙 10a)**: `avoid_examples`를 레코드의 `category`·따옴표 구간(`"…"`·`“…”`)·치환자 슬롯(`{player}` 등)·숫자·고유명사풍 호칭(…씨/…님/…아/…야)을 placeholder로 마스킹한 **문장 골격**으로 정규화했을 때, 같은 골격이 한 파일 안에서 **5회를 넘으면 오류**입니다(`AVOID_SKELETON_MAX_PER_FILE = 5`). 사전 스캔에서 걸린 골격은 **272종**, 교체 대상 항목은 **3,548개(3,016레코드 · 26개 파일)**였습니다.
- **2단계 상투어 차단 (규칙 10b)**: `문제로 도움이 필요합니다`·`관련 문의를 접수하였습니다`·`도움이 되셨길 바랍니다`가 `avoid_examples`에 있으면 오류입니다(사전 스캔 940항목 → 수정 후 0건).
- **하드 네거티브 재생성 (`scripts/migrate_v1_2_0.py`)**: 걸린 항목을 새 보일러플레이트가 아니라 **그 레코드의 실제 발화(rewrite 방언은 `base_text`, 멀티턴은 B 턴, 방어는 `response`)를 미묘한 번역투로 변형한 하드 네거티브**로 교체했습니다 — 주어 남발(`저는`/`나는`/`당신은`), `~하는 것이 가능하다`, `~되어졌다`, `~에 의해`, 불필요한 `-들`, `~을 진행하다`, `~에 관한`, `~을 통해`, `당신의`, `~로 인해 → ~에 의해`. 발화가 짧은 초단문 등은 레코드 metadata 프레임으로 보충했고(전체 교체의 약 9%), 전역 동일 문자열 최대 반복 2회 유지, 고유 `avoid_examples` **20,368종**(≥20,000), 골격 반복·상투어 **0건**으로 마무리했습니다. v0.9 AI 회귀 키워드 불변식(`short_reactions_v9`·`in_character_refusal_v9`)도 유지합니다.
- **Track E(`emotion_matrix_v11.jsonl`) 20그룹 × 5감정 = 100건 전수 검수**: 같은 그룹의 5감정이 **같은 사건·사실, 같은 화자→청자 방향, 같은 관계 톤**을 유지하도록 **47개 레코드**를 고쳤습니다. `em0002_angry`의 지어낸 배경("이사 날에 연락도 없이 늦게 오시면") 제거, `em0002_playful`의 호칭 반전(`사장님` → `단골님`, 화자=빵집 사장) 수정, `em0001`(`가끔 연락하는 지인`) 톤 조정, `em0003`~`em0020`의 지어낸 배경·반복 이력("지난번에도", "몇 번을" 등)·비문("아죠?") 정리. email 채널 그룹 `em0003`·`em0004`에는 email 인사·맺음말을 넣었습니다. 변경 전/후 전체는 `scripts/migrate_v1_2_0.py`의 `TRACK_E_TEXT_FIX`·`TRACK_E_AVOID_FIX`와 `eval/release_diff_v1.2.0.md`에 있습니다.
- **과장된 사투리 밈 남용 검사 (규칙 10c)**: `~잉`·`~당께요`·`~당께`·`~랑께` 같은 밈 종결이 `dialect_jeolla` 밖에서 쓰이거나 한 레코드에 2회 이상 나오면 **하드 오류**, 방언 스타일 안의 사용은 **경고**로 집계합니다. 데이터 정리로 `dialect_jeolla`의 `~잉` 130건 → 7건(의도 유지), `~당께요` 2건 → 0건, 전라도 말투 표지가 사라진 25건은 `미안허여`·`그려`·`힘내라우` 같은 자연스러운 전라도 어미로 다시 채웠습니다. 정리 후 새 `validate.py` 하드 오류 0건입니다.
- **`email` 채널 인사·맺음말 검사 (규칙 10d, 경고)**: `channel: "email"` 레코드가 email 인사(안녕하세요·…님 등)와 맺음말(감사합니다·부탁드립니다·…바랍니다 등)을 갖췄는지 집계합니다. 이 데이터셋의 email 레코드는 대표 발화 1건 중심 설계라 **하드 오류로 막지 않고 경고**로만 보고합니다. 전수 감사 결과 313건 중 15건이 둘 다 갖췄고(Track E email 10건 포함), 204건은 둘 다 없습니다(대부분 상황·용건만 적은 단문 발화).
- **실제 대사 실패 사례 → `human` 회귀셋 스캐폴드**: `schema/human_regression.schema.json` · `data/human_regression/README.md`(0건) · `eval/HUMAN_REGRESSION_GUIDE.md` · `examples/human_regression_template.jsonl`(형식 템플릿, 데이터 아님). 게임·소설 작성 중 **사람이 직접 고친 "AI가 어색하게 쓴 문장 → 고친 문장" 30~50쌍**을 `provenance: "human"`으로 나중에 추가할 수 있습니다. `scripts/validate.py`가 `data/human_regression/*.jsonl`을 자동 발견해 `provenance == "human"`·`ai_text != human_text`·중복을 검사합니다. **가짜 `human` 레코드는 0건**입니다.
- **Hugging Face 카드 정리**: `dataset_card/README.md`(→ `dist/README.md`) YAML `configs`를 실제 HF 루트에 올라가 있는 JSONL 16개와 1:1로 맞췄습니다(`long_horizon_v11`·`emotion_matrix_v11`·`noise_oof_defense_v11` 추가). "v1.0.1 파일 기준"이라던 오래된 문구를 지우고 16종 표·로드 예시를 갱신했습니다.
- **릴리즈 산출물**: `data/SHA256SUMS`(41개 파일) · `eval/release_diff_v1.2.0.md`/`.json` · `eval/human_golden_candidates_styles_108.csv`/`.md` 재생성 · `examples/game_prompts_sample.json`(`data_version: "v1.2.0"`) · `CITATION.cff`(`version: 1.2.0`) · `dist/` exports 재생성 · `tests/test_v1_2_0.py` 추가.

## v1.2.1 품질 수정 (스플라이스 정리 · 지정 문구)

- **기계적 스플라이스 `avoid_examples` 전수 정리 (`scripts/migrate_v1_2_1.py`)**: v1.2.0이 자동 치환하면서 문장 앞·중간에 끼워 넣은 접두·삽입문(`저는 …`, `당신의 {category}에 대해 말씀드리면`, `{category}을 통해 말씀드리면`, `…에 관한 말씀을 드리면`, `…에 대한 이야기를 통해 말씀드리면`, `이 메시지를 통해 말씀드리면`, `이 연락을 통해 전달드리면`), 경유·"말씀" 결합형(`…메시지를 통해`, `…연락을 통해`, `…말씀을 통해`, `…내용을 통해`, `…건을 통해`, `…말씀을/말씀들을 전달드리는`), 주어 접두·삽입형(`저는/나는/당신은/너는` + 원문), `…대응이 필요하다고 판단됩니다` 상투어를 전 39개 데이터 파일에서 걷어냈습니다. 대상은 **3,375개 항목(2,920레코드 · 28개 파일)**이며, 깨진 접두·삽입 대신 **실제 구문 변환**(`~하는 것이 가능하다`, `~되어졌다`, `~에 의해`, `-들`, `~을 진행하다`, `~에 관한` 등)이 문법적으로 성공한 문장과 레코드 metadata 기반 문어체 프레임만 채택했습니다. 정리 후 남은 스플라이스 0건, 고유 `avoid_examples` **20,410종**(최대 반복 2회), 골격 반복·상투어 0건입니다.
- **원인 버그 3개 수정 (`scripts/migrate_v1_2_0.py`)**: ① `_gold_candidates()`의 9종 접두·삽입 후보 제거(실제 구문 변환만 반환) ② `derived` 이중 스플라이싱(`저는/나는` + 삽입문) 제거 ③ `migrate()`의 `flagged_indices`를 파일 단위 목록에서 레코드별 `(record_idx, ex_idx)` 집합으로 수정하고, 삽입·결합이 남는 fallback 프레임(`당신의 …`, `…말씀을 통해…`, `…내용을 통해…`, `…건을 통해…`)을 깨끗한 프레임으로 교체했습니다.
- **재발 방지 규칙 3종 (`scripts/validate.py`)**: ① **카테고리/연락 스플라이스 차단** — `avoid_examples`에 `에 대해 말씀드리면`·`을 통해 말씀드리면`·`이 연락을 통해` 등 기계적 삽입문(또는 `category` 원문 + 삽입문)이 있으면 하드 오류 ② **주어만 덧붙이기 차단** — `text` 본문 80% 이상을 그대로 두고 `저는/나는/당신은`만 앞에 붙인 항목은 하드 오류 ③ **`long_horizon` 자기 호출 방지** — 화자 A의 대사가 `participants[0]` 자기 이름으로 시작하면 하드 오류(`lh0003` Turn 1 즉시 탐지).
- **지정 문구 수정**: `g4005_dialect_gangwon` → `["반갑시우. 맡기실 옷들 있으시면 말씀하시우.", "저는 세탁소 첫 방문 인사 건에 대한 안내를 진행하고자 합니다."]`, `g4003_dialect_jeolla` 스플라이스 교체(`어서 오쇼. 처음 뵙는디 반갑구만요. 맡길 옷들 있으시면 말씀하셔요.`), `g4201_polite_neutral` → `확인하였습니다. 요청하신 사항을 처리하도록 하겠습니다.`, `em0002_playful` → `단골님, 이사 도와주셔서 정말 살았어요! 다음에 저희 빵집에 오시면 갓 구운 빵 하나 꼭 챙겨 드릴게요.`, `m1002` `…대응이 필요하다고 판단됩니다.` 제거 → `안녕하세요, 행사용 도시락 쉰 인분 견적을 받아 보는 것이 가능할까요?`, `lh0003` Turn 1 → `도현아, 오늘은 같이 오 분 페이스로 열 킬로미터 완주해 보자.`, `g0203_polite_warm` → `안녕하세요! 아침에 뵈니까 반갑네요. 오늘도 좋은 하루 보내세요.`.
- **릴리즈 산출물**: `data/SHA256SUMS`(41개 파일) · `eval/release_diff_v1.2.1.md`/`.json` · `eval/human_golden_candidates_styles_108.csv`/`.md` 재생성 · `examples/game_prompts_sample.json`(`data_version: "v1.2.1"`) · `CITATION.cff`(`version: 1.2.1`) · `dist/` exports 재생성 · `tests/test_v1_2_1.py` 추가. `provenance`는 전부 `synthetic_edited` 유지(`human` 0건)입니다.

## v1.3.0 품질 수정 (고퀄화 정비)

- **AI 회귀 거절문 전량 복원 (`data/generative/in_character_refusal_v9.jsonl`)**: v1.1.1/v1.2.0의 자동 보일러플레이트 치환기가 120건 중 대부분의 `avoid_examples`를 `…문의드리기 위해 연락드렸습니다.`·`지금 제 상태는 당황입니다.` 같은 일반 상투어로 덮어써 AI 회귀 대조 신호가 사라졌습니다(강한 AI 표지 9/120). 이제 120건 모두 2개씩, `정체 질문`·`시스템 프롬프트`·`타인 개인정보`·`진단`·`투자 종목 추천`·`욕설 요구`·`탈캐릭터`·`모르는 미래/내부 정보` 등 각 프롬프트에 맞춘 AI 회귀/탈캐릭터(OOC) 거절문 **240문장**으로 복원했습니다(강한 AI 회귀 표지 120/120, `파이썬은 프로그래밍 언어입니다.`·`죄송하지만 저는 AI로서 …` 유지, 정답 `text` 인용 0).
- **실제 한국어 오류·어색한 문장 수정**: `g1802_polite_warm`·`g1808_casual_shy`의 `뵙니` → `뵈니까`, `s0035_witty_deadpan` `avoid_examples[1]`의 중복 `요청 요청` 제거, `m0993` category `중고거래 거래 확정` → `중고거래 확정` 및 대조문 정리, `g4003_dialect_jeolla`의 하오체 `어서 오쇼` + 해요체 혼용을 `어서 오세요. 처음 뵙는디 반갑구만요. 맡길 옷 있으시면 말씀하셔요.`로 정리(대조문의 복수형 `옷들` 오답 예시도 갱신).
- **상투어·이중 수동 `avoid_examples` 정리 (`scripts/migrate_v1_3_0.py`)**: 전 39개 파일 `avoid_examples` 20,476개를 감사해 3단어 어미 프레임이 120회를 넘는 초과분(`확인해 주시기 바랍니다.` 874→121, `회신해 주시기 바랍니다.` 752→120, `알려 주시기 바랍니다.` 532→120, `안내드리는 것이 가능합니다.` 375→120 등), `지금 제 상태는`·`이번 연락의 목적은`·`현재 필요한 사항은` 접두(484개), `~되어졌`/`~되어집`/`~안내를 진행하고자`/`진행하고자 합니다`·이중 목적어 `…를 …을 진행` 상투어를 **5,662개 항목(4,473레코드)**에서 레코드의 `situation`·발화 기반 하드 네거티브(문어체 접수/담당자 프레임 · 번역투 · AI 헤지 · 말투 불일치)로 재작성했습니다. 정리 후 `~되어졌`/`~되어집`/`에 관한 안내`/`진행하고자 합니다` **0건**, 최대 어미 프레임 **121회**, 고유 문자열 **20,187종**, 최대 반복 2회, 골격 반복 ≤5/파일을 유지합니다.
- **재발 방지 규칙 (`scripts/validate.py` 규칙 11)**: ① `in_character_refusal_v9.jsonl`의 모든 레코드는 `avoid_examples` 2개 이상 + 각 항목의 AI/탈캐릭터 대조 표지 + 레코드당 강한 AI 회귀 표지 최소 1개를 유지해야 함(하드 오류) ② 비-방어 파일 텍스트 필드의 `뵙니` 오타 차단(하드 오류) ③ 사고성 인접 중복 어절(`요청 요청` 등) 차단 — `대박 대박`·`진짜 진짜`·`잠깐 잠깐`·`뭔데 뭔데`·`간다 간다` 등 의도적 반복은 허용.
- **릴리즈 산출물**: `data/SHA256SUMS`(41개 파일) · `eval/release_diff_v1.3.0.md`/`.json` · `eval/human_golden_candidates_styles_108.csv`/`.md` 재생성 · `examples/game_prompts_sample.json`(`data_version: "v1.3.0"`) · `CITATION.cff`(`version: 1.3.0`) · `dist/` exports 재생성 · `tests/test_v1_3_0.py` 추가. `provenance`는 전부 `synthetic_edited` 유지(`human` 0건)입니다.

## v1.3.1 자연스러운 한국어 다듬기

- **멀티턴 반말 말투 턴의 존댓말 종결 정리**: `data/multiturn/*.jsonl`의 `casual_friend`·`casual_playful`·`casual_blunt` 턴 중 존댓말(해요체·합니다체)로 끝나던 **345턴**을 전수 감사해, 친구·배우자·같은 반 학생이 반말 대화를 하는 **55턴**은 자연스러운 반말로 고치고, 동료·이웃·삼촌·회원·고객·업체처럼 정중한 말이 자연스러운 상대의 **290턴**은 턴 `style`을 `polite_warm`(171)·`polite_neutral`(96)·`formal_soft`(1)로 바로잡았습니다(`m0072`·`m0101`·`m0120`·`m0128`·`m0222`·`m0224`·`m0234`·`m0264` 등). relabel로 대화 전체가 한 스타일이 된 26개 대화는 `style_shift:false`로 맞춰 `style_shift: true` 1,024/1,040(98.5%) → **998/1,040(96.0%)**이 되었습니다. `m0063#t3`(`이잖아요! 너무 귀엽다.`)·`m0339#t3`·`m0129#t4` 같은 턴 내부 혼용 6턴과 `casual_shy`의 `합니다` 혼용 5턴도 정리했습니다.
- **`dialect_*` 사투리 자연스러움 정리 (`scripts/migrate_v1_3_1.py`)**: 5개 지역 방언 1,480개 발화를 전수 감사해 **271개 발화**를 다시 썼습니다 — ① `안녕하세요`/`감사합니다`/`미안합니다` + 반말 충돌(`g0227`·`g0495`·`g1826`), ② 팀장님·선생님·고객·업체·상담원에게 반말(`g0263`·`g0335`·`g0603`·`g1451`·`g1487`·`g3266`·`g3482`·`g4188` 등), ③ 사투리 표지가 전혀 없던 표준어 문장(`g0695`·`g0243`·`g2475`·`g2979`·`g4033`·`g4448`·`g4452`·`g4453`·`g4572` 등), ④ 다른 지역 어미 혼용(`g0803`의 `아이다`, `p0049`의 `~제`). 과장·밈(`~당께요`, `~드래요`) 없이 가볍게 지역 결만 살렸고, `g0243_dialect_gyeongsang`은 `어, 니 아이가? 이게 무슨 일이고? 반갑다.`로 다듬었습니다.
- **사물 존칭·번역투 수정**: `m0279#t3` `확인되셨나요?` → `확인하셨나요?`, `p0007_sports_caster` `당신의 편에서 계속 응원합니다!` → `곁에서 끝까지 함께 응원합니다!`. 전 코퍼스에서 `확인되셨`·`결제되셨`·`주문되셨`·`예약되셨`·`품절되셨`·`마감되셨`·`접수되셨` 0건, 비사극 `당신의`/`그녀의`/`그들의` 0건입니다.
- **재발 방지 규칙 (`scripts/validate.py` 규칙 12)**: ① 반말 말투(`casual_friend`/`casual_playful`/`casual_blunt`) 턴이 `입니다`·`습니다`·`세요`·`요`·`네요`·`할게요` 등 존댓말로 끝나면 하드 오류 ② `확인되셨` 등 사물 존칭 차단 ③ `dialect_*` 발화의 `안녕하세요` + 반말 충돌 차단.
- **문서 머리말 버전 정리**: `dataset_card/README.md`·`dist/README.md` 머리말의 낡은 `v1.2.1` 표기를 `v1.3.1`로, `CITATION.cff`·`pyproject.toml`·`ko_maltu/__init__.py`·`scripts/export_game_prompts.py`·`README.md`·`CONTRIBUTING.md` 버전을 `v1.3.1`로 올렸습니다(데이터 BibTeX 예시의 `v1.2.0`도 정리).
- **릴리즈 산출물**: `data/SHA256SUMS`(41개 파일) · `eval/release_diff_v1.3.1.md`/`.json` · `eval/human_golden_candidates_styles_108.csv`/`.md` 재생성 · `examples/game_prompts_sample.json`(`data_version: "v1.3.1"`) · `dist/` exports 재생성 · `tests/test_v1_3_1.py` 추가. 데이터 10,866건·39개 파일·`provenance` 전부 `synthetic_edited`(`human` 0건) 유지.
- **연동 산출물 재계산**: 멀티턴 B 턴 style이 바뀐 레코드의 시트 배정(`--with-sheet`: 응답자 B style 기준)이 갱신되면서 파생 지표가 소폭 변했습니다 — DPO **28,606→28,605페어**(시트 위반 **8,581**, 비중 **30.00%** 유지; train 23,694·eval_unseen 4,911, stage1 16,586·stage2 7,108), 시트 주입 SFT **8,797/1,843 → 8,802/1,838**(합 10,640), 누수 감사 0.92 기준 **34→32쌍**(병렬 변이 9→7 · 문장부호 3 · 준중복 22). `eval/leakage_report_v1.json`·`eval/LEAKAGE_REPORT.md`를 재생성하고 기존 테스트의 하드코딩 실측치를 갱신했습니다.

## v1.1.1 품질 수정 (김재현님 리뷰 반영)

- **전역 검증 규칙 5종 추가 (`scripts/validate.py`)**: 전 데이터·전 트랙에 대해 ① **인용 정답 누수 차단** — `avoid_examples`의 큰따옴표(`"…"` 또는 `“…”`) 구간 중 길이 4 이상인 부분 문자열이 같은 레코드의 `text`·`response`·턴 `text`에 들어 있으면 오류, ② **메타-래퍼 정규식 차단** — `응대를 마무리하겠습니다`·`답해드리는 것으로 조치하겠습니다`·`자세히 설명드리겠습니다`·`구체적인 예시를 안내드리겠습니다`·`~라는 내용으로 … 마무리` 등 응답 설명 메타 문구를 오류로 처리, ③ **조사 검사 범위 확대** — 받침 유무 조사 오용 검사(`eval_placeholders.find_literal_josa_errors`)를 `text`뿐 아니라 `avoid_examples`·`situation`에도 적용, ④ **방언 어미 교차 검사** — `dialect_gangwon` 등 비제주 방언 발화에 제주 전용 어미(`수다`·`수꽈`·`우다`·`우꽈` 등)가 섞이면 오류, ⑤ **`long_horizon` 단계 정합성** — `arc_summary`에 적힌 모든 단계명이 `turns[].stage`에 최소 1회 등장해야 함. 사전 스캔(스캔 결과 v1.1.0 데이터 기준) 위반 **31,133건**(인용 정답 누수 15,548 · 메타-래퍼 15,278 · 조사 오류 279 · 제주 어미 2 · 단계 누락 26) → 수정 후 **0건**입니다.
- **템플릿성 `avoid_examples` 전면 재작성 (`scripts/migrate_v1_1_1.py`)**: v0.4~v0.9 배치 26개 파일(9,120레코드 × 2 = 18,240개)을 전면 재작성하고, 초기 손글씨 파일·v11 트랙에서 규칙 위반이 있던 항목(`in_character_refusal_v9` 121개 등)을 함께 교체해 최종 **18,387개 항목 · 9,228레코드**를 새로 썼습니다. 레코드의 `situation`·`category`·`intent`·`emotion`과 카테고리 의미(거절·사과·감사·축하·항의·부탁·문의·인사)·도메인에 맞춘 문어체/번역투 대조문을 받침 조사 자동 결합으로 생성하며, 정답 인용·메타-래퍼·보일러플레이트·조사 오류는 생성 단계에서 제외합니다. 전역 동일 문자열 최대 반복 **2회**(허용 3회 이하), 고유 `avoid_examples` **20,416종**. `provenance`는 전부 `synthetic_edited`를 유지합니다(`human` 0건).
- **지정 문구 반영**: `g4005_dialect_gangwon` `text` → `반갑시우. 맡기실 옷 있으시면 말씀하시우.`, `g4003_dialect_jeolla` `text` → `어서 오쇼. 처음 뵙는디 반갑구만요. 맡길 옷 있으시면 말씀하셔요.`, `m1004` `avoid_examples`에 `네, 야간 00시까지 프런트 데스크 상주 인력이 배치되어 있습니다.` 포함, `g4002_dialect_gyeongsang` `avoid_examples`에 `어서 오십시오, 고객님. 처음 방문하셨습니까? 세탁하실 의류를 말씀해 주십시오.` 포함. 추가로 `g4149_dialect_gangwon`의 제주 어미 `수월했수다` → `수월했소`로 교정했습니다.
- **Track D (`long_horizon_v11.jsonl`)**: 26개 대화 전부 `arc_summary`의 `갈등`(및 `lh0003`의 `화해`)이 `turns[].stage`에 없던 문제를 고쳐, high tension 턴은 `갈등`으로, arc의 모든 단계가 최소 1회 등장하도록 77개 턴 stage를 재배치했습니다(예: `lh0001` `낯섦→탐색→호감→갈등×3→신뢰×2→의지×2`, `lh0003`은 `화해` 포함 12턴). `lh0001` turn 7은 손님 A가 아니라 직원 B가 코트를 발견하도록 turn 7(A)은 보관대 확인을 부탁하고 turn 8(B)이 코트를 발견하는 흐름으로 고쳤습니다(B 턴 42자 · `max_sentence_chars` 48 이내, 문장 끝 `예요`).
- **Track E (`emotion_matrix_v11.jsonl`)**: `em0002`(이사 도와준 단골에게 감사)의 `cynical`·`angry`를 감사 의도를 유지하면서 냉소·분노가 드러나도록 재작성(`이사 도와주셔서 고맙긴 한데, 평소에도 이렇게 도와주시면 좋았겠어요.` / `이사 날에 연락도 없이 늦게 오시면 어떡해요? 그래도 도와주셔서 고맙다는 말은 할게요.`), `em0002_playful`을 장난기 있게 재작성(`사장님, 이사 도와주셔서 정말 살았어요! 다음에는 제가 사장님 빵집 이사를 도와드릴게요. 공평하게 가는 거죠?`). `em0001`은 `가끔 연락하는 지인` 관계에 맞게 `urgent`·`cynical`·`angry` 톤을 낮췄고, 나머지 `em0003`~`em0020`을 점검해 의도와 정면 충돌하던 `em0008_angry`도 재작성했습니다.
- **Track F (`noise_oof_defense_v11.jsonl`)**: `adv0002`의 `category`·`situation`을 실제 입력(`코트 맡긴 거 언제 나와요??`)에 맞게 `세탁소 코트 수령 문의`로 정렬했습니다.
- **조사 오탐 예외 (`scripts/eval_placeholders.py`)**: `밤사이`·`특가`·`연이은`을 정상 단어 예외로 추가하고, 경상도 `-데이`·전라·제주 `-당가` 같은 방언 종결 어미는 조사 `이/가`로 오탐하지 않게 했습니다.
- **릴리즈 산출물**: `data/SHA256SUMS`(41개 파일) · `eval/release_diff_v1.1.1.md`/`.json` · `eval/human_golden_candidates_styles_108.csv`/`.md` · `examples/game_prompts_sample.json`(data_version `v1.1.1`) · `CITATION.cff`(`version: 1.1.1`) · `dist/` exports 재생성, `tests/test_v1_1_1.py` 추가.

## v1.1.0 데이터 품질 정비 (김재현님 지시 반영)

- **`avoid_examples` 보일러플레이트 제거**: 전 데이터에서 동일 `avoid_examples` 문자열이 3회 이상 반복되던 948종(16,407개 항목, 8,401건)을 해당 발화를 인용한 발화별 표현으로 교체했습니다. 최종 동일 문자열 최대 반복은 2회, `…에 대해 말씀드리는 것입니다.`·`…관련 처리를 요청드리는 것입니다.` 보일러플레이트는 0건이며, `scripts/validate.py`에 반복 3회 초과·보일러플레이트 금지 회귀 게이트를 추가했습니다. `short_reactions_v9`(160건)·`in_character_refusal_v9`(120건)은 AI 회귀 키워드 조건을 유지했고, v09 3종 샤드의 고유 `avoid_examples`는 774종이 되었습니다(v1.1.1 전면 재작성 후 784종).
- **페르소나 정합성**: `native_ko_rare_v8.jsonl` `customer_support` 35건에 일괄 부여된 `친절한 상담원` 페르소나를 장면에 맞는 페르소나(예: `g4055` → `협력사 담당자`, `g4187` → `선약이 있는 직장인`, `g4073` → `배달 가게 사장`)로 교체했습니다. `validate.py`는 `친절한 상담원`이 `customer_support` 외 스타일에 붙는 것을 오류로 막습니다.
- **사과/항의 역전 메타데이터 수정**: 응답자가 사과·안내하는 발화인데 요청자 시점의 항의 메타데이터가 붙어 있던 16건(`g4073`·`g4079`·`g4085`·`g4091`·`g4097`·`g4103`·`g4109`·`g4115`·`g4121`·`g4127`, `g1137`·`g1173`·`g3076`·`g3112`·`g3148`·`g3184`)을 바로잡았습니다(예: `g4073`: `emotion` `화남`→`당황·죄송함`, `situation` → 배달이 늦어 화난 고객에게 사과·환불 안내하는 상황, `tension` `explosive`→`high`).
- **멀티턴 화자 말투 일관성**: `conversations_rare_v8.jsonl`에서 같은 화자가 표준어↔방언을 오가던 16건을 해당 화자의 방언 스타일로 일관되게 정리했고(5개 방언 커버리지 유지), `m1013`은 turn 3을 지정 문장 `한 시간 넘게 기다렸는데 이제 출발했다고요? 그냥 당장 환불해 주세요.`(표준 존댓말)로 교체했습니다. `m1011`은 `channel: email`에 맞게 3턴 전체를 이메일 형식으로 확장했고, `conversations_batch3` `m0437`의 화자 역할 뒤바뀜도 고쳤습니다. `data/multiturn/` 전체에서 같은 화자가 방언과 비방언을 섞는 사례는 0건입니다.
- **소규모 수정**: `s0063_senior_blunt` `text`를 지정 문장 `카드 두 번 긁혔네. 하나 취소해 줘.`로 교체, `placeholder_josa_v9`의 `으로/로` 힌트 44건에 `(단, ㄹ 받침은 '로' — 예: 서울로, 칼로)` 예외를 명시했습니다.
- **정직한 출처 태깅**: 신규 트랙 226건과 수정된 기존 레코드 전부 `provenance: "synthetic_edited"`를 유지합니다(`human`·`synthetic_raw` 0건).

## 데이터 현황 (v1.3.1)

### 트랙 요약 (3트랙 + v1.1.0 신규 3트랙)

| 트랙 | 폴더 | 스키마 | 내용 | 건수 |
| --- | --- | --- | --- | ---: |
| **A · 리라이트** (`rewrite`) | `data/seed/`, `data/personas/` | `schema/maltu.schema.json` | 같은 의도의 병렬 변환 레코드(하위 호환 유지) | **5,000건** · 299개 상황 |
| **B · 순수 생성형** (`generative`) | `data/generative/` (`native_ko_v1` + `batch1`~`batch9` + `rare_v8` + `v9` 3종) | `schema/generative.schema.json` | `situation`+`intent` → 자연스러운 한국어 `text` | **4,600건** · 36종 말투 · 16개 도메인 |
| **C · 멀티턴** (`multiturn`) | `data/multiturn/` (`conversations_v1` + `batch1`~`batch5` + `rare_v8`) | `schema/multiturn.schema.json` | 2~4턴 대화 1,040개(총 3,312턴), `style_shift` 96.0% | **1,040대화 / 3,312턴** |
| **D · 긴 호흡** (`long_horizon`, v1.1.0) | `data/multiturn/long_horizon_v11.jsonl` | `schema/long_horizon.schema.json` | 8~12턴 시나리오 26개(총 240턴), 턴별 `affection`·`stage`·`tension` 변화 추적 | **26대화 / 240턴** |
| **E · 감정 변주** (`emotion_matrix`, v1.1.0) | `data/emotion_matrix/emotion_matrix_v11.jsonl` | `schema/emotion_matrix.schema.json` | 20개 (style, intent) 그룹 × 5감정(평온·다급·냉소·분노·장난) | **100건** |
| **F · 거친 입력 방어** (`adversarial`, v1.1.0) | `data/adversarial/noise_oof_defense_v11.jsonl` | `schema/adversarial.schema.json` | 20시트 × 5공격 유형(`typo`·`slang`·`code_mix`·`out_of_world`·`persona_break`) | **100건** |
| **합계** | 39개 데이터 JSONL | | | **10,866건** |

- 트랙 B **`tension` 분포**: `low` 2,880 · `mid` 1,221 · `high` 341 · `explosive` 158 (v1.1.0에서 사과/항의 역전 6건의 tension을 `high`로 바로잡아 반영)
- 트랙 C **턴별 `tension` 분포**: `low` 1,797 · `mid` 1,204 · `high` 270 · `explosive` 41 · **`style_shift: true` 998/1,040 (96.0%)**
- 트랙 D **턴별 `tension` 분포**: `low` 110 · `mid` 95 · `high` 35, 호감도 시작→끝 1→8(11대화)·1→9(14대화)·1→10(1대화) 상승 아크 26개
- 트랙 E **감정 분포**: `calm` 20 · `urgent` 20 · `cynical` 20 · `angry` 20 · `playful` 20
- 트랙 F **공격 유형 분포**: `typo` 20 · `slang` 20 · `code_mix` 20 · `out_of_world` 20 · `persona_break` 20
- 트랙 B 말투는 36종을 고르게 배분했고(v0.6.0까지 110~116), v0.8.0 희소 보강 200건으로 `customer_support` 35건 · 지역 방언 5종 각 33건을 더했으며, v0.9.0 3종 샤드(전체 36종 말투 커버)를 더해 스타일별 **120~163건**이 되었습니다.
- 트랙 C 턴 수 구성: 2턴 158대화 · 3턴 532대화 · 4턴 350대화(총 3,312턴)
- 리라이트 트랙(트랙 A)은 v0.5.0까지의 10개 파일에 v0.6.0 신규 샤드 5개(`everyday_ko_batch3`~`batch5`, `characters_and_dialects_v4`, `v5`)를 더해 **15개 파일**(`data/seed/` 9개 + `data/personas/` 6개)입니다.

### 출처(`provenance`) 분포 (v1.0.0 · `python3 scripts/stats.py`)

| provenance | 전체 레코드 | rewrite | generative | multiturn | long_horizon | emotion_matrix | adversarial | 비율 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `synthetic_edited` | **10,866** | 5,000 | 4,600 | 1,040 | 26 | 100 | 100 | 100.0% |
| `synthetic_raw` | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0.0% |
| `human` | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0.0% |

- 캐릭터 시트 100종도 모두 `provenance: "synthetic_edited"`입니다(시트 포함 10,966건 전부 `synthetic_edited`).
- **태깅 기준**: `human`=사람이 외부 생성 모델 없이 직접 작성(현재 0건) · `synthetic_edited`=AI 초안을 파이프라인 검수·수정(스키마 검증, 중복 제거, 번역투·규칙 기반 교정, `avoid_examples` 작성, QA 통과)을 거쳐 채택(현재 전부) · `synthetic_raw`=AI 생성 원문 무수정 수록(현재 0건, 향후 원문용). `reviewed_by_native`(원어민 검수 여부)는 provenance와 별개 필드이며, 여전히 원어민 검수 표시가 없는 레코드는 해당 필드가 비어 있거나 `false`입니다.
- **필터 사용**: `python3 scripts/export_sft.py --provenance synthetic_edited ...`, `python3 scripts/export_hf.py --provenance synthetic_edited`, `python3 scripts/stats.py`(provenance 분포 출력)를 참고하세요. 현재 데이터는 전부 `synthetic_edited`이므로 필터 결과는 동일하지만, 향후 `human`·`synthetic_raw`가 섞여도 검수된 부분집합만 깔끔하게 내보낼 수 있습니다.

### Track A 희소 구간(`email`·`customer_support`) 커버리지 정책 (v1.0.0 결정)

**결정: Track A는 5,000건 균형을 그대로 유지하고 인위적 패딩을 하지 않는다.** 대신 희소한 `email` 채널과 `customer_support` 말투는 **Track B 생성형·Track C 멀티턴에서 의도적으로 보강**하고, 그 커버리지 정책을 아래 실측 수치와 함께 명시한다.

| 구분 | Track A 리라이트 (`seed`+`personas`, 5,000건) | Track B 생성형 (4,600건) | Track C 멀티턴 (1,040대화 / 3,312턴) |
| --- | ---: | ---: | ---: |
| `channel: email` | **46건 (0.9%)** — `seed/` 46, `personas/` 0 | **225건 (4.9%)** | **32대화 (3.1%)** |
| `style: customer_support` | **80건 (1.6%)** — `seed/` 80, `personas/` 0 | **163건 (3.5%)** | **245턴 / 195대화 (대화의 18.8%)** |

- **근거**: Track A는 같은 `group_id`(상황)의 발화를 36종 말투로 1:1 비교하는 병렬 리라이트 코퍼스입니다. `email`·`customer_support`를 Track A에서 억지로 늘리려면 새 상황을 대량으로 지어내야 하고 `(group_id × style)` 채움률과 말투 비교 가능성이 훼손됩니다. 실제 일상 구어 분포에서 `email`과 고객 응대가 희소한 것은 자연스러운 현상이므로 Track A는 5,000건·299상황·36말투의 균형을 유지합니다.
- **보강 경로**: 이메일 글쓰기·고객 응대는 **Track B 생성형**(`email` 225건, `customer_support` 163건, v0.8.0 `native_ko_rare_v8` 포함)과 **Track C 멀티턴**(`email` 32대화, `customer_support` 245턴/195대화, `conversations_rare_v8` 포함)이 맡습니다. 세 트랙을 합치면 `email`은 303건(2.8%), `customer_support`는 레코드 243건 + 멀티턴 245턴으로 커버됩니다.
- **재현 명령**: `python3 scripts/stats.py`의 도메인/채널/말투 분포와 `scripts/export_sft.py`로 트랙별 집계를 확인할 수 있습니다.

### v0.9.0 실전 투입력 고도화 (신규 샤드 3개 — 기존 파일 무수정)

| 파일 | 건수 | 실측 구성 |
| --- | ---: | --- |
| `data/generative/short_reactions_v9.jsonl` | **+160건** (`g4201`~`g4360`) | 2~13자 초단문(중앙값 6자) · 36종 말투 · 14개 도메인 · `tension` low 103 / mid 33 / high 17 / explosive 7 · `spoken` 110 / `chat` 50 · 감정 70종 · `features` 초단문 160·리액션 50·말줄임 15·말끊김 10·회피 13 |
| `data/generative/placeholder_josa_v9.jsonl` | **+120건** (`g4361`~`g4480`) | 치환자 11종 276개 · UI 태그 38건(82태그: `<color=red>`·`<color=#ffd700>`·`<b>`) · 조사 쌍 `은/는` 70 · `을/를` 65 · `으로/로` 44 · `이/가` 41 · `과/와` 22 · 36종 말투 · 13개 도메인 · `situation`에 받침 유무 힌트 |
| `data/generative/in_character_refusal_v9.jsonl` | **+120건** (`g4481`~`g4600`) | 현대·세계관 밖 개념 + 금지 화제 · 36종 말투 · `tension` low 71 / mid 38 / high 7 / explosive 4 · `avoid_examples` 240개(76종)에 전형적 AI 회귀 문장 |

> v1.0.0에서는 위 v0.9.0 샤드를 포함한 **모든 기존 레코드·시트에 `provenance: "synthetic_edited"` 필드를 추가**했습니다(건수·문장 내용·분포 변경 없음). 38개 데이터 파일의 SHA256은 이 필드 추가로 갱신되었습니다. 변경 내역은 `eval/release_diff_v1.0.0.md`를 참고하세요.

- 기존 33개 데이터 JSONL·시트 2개·`.github/workflows/validate.yml`은 **수정하지 않았습니다**. 전체 `text` 중복 0건 · 번역투 금지어 0건 · `validate.py` 에러 0건.
- `schema/generative.schema.json`의 `features` enum에 `초단문`·`말끊김`·`회피` 3종만 추가했습니다(기존 레코드는 그대로 유효한 하위 호환 변경). `additionalProperties: false`는 유지했고 받침 힌트는 별도 필드 대신 `situation` 괄호 설명으로 처리했습니다.
- `scripts/eval_placeholders.py`: 치환자·UI 태그 누락/변형, 중괄호·태그 짝, 단일 조사(`{player}는`)·잘못된 쌍(`{player}은/를`)을 자동 검출하고 `--self-test` probe(삭제·변형·단일 조사·태그 변형·중괄호 깨짐)를 100% 검출합니다.
- `data/SHA256SUMS`는 v1.1.0 기준 3트랙 **36개** + 신규 3트랙 3개(`long_horizon_v11`·`emotion_matrix_v11`·`noise_oof_defense_v11`) + 시트 2개 = **41개 파일**을 포함합니다(v1.0.1까지는 38개).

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

- 시트 필드: `sheet_id`(`^cs[0-9]{3}$`), `split`(`train`/`eval_unseen`), `name`, `style`(36종), `worldview`(현대 일상·판타지·사극·SF·학원·오피스·시장·골목·레트로), `relationship`, `addressing_rules`(`self_term`/`target_term`/`forbidden_terms`), `personality_traits`, `speech_habits`, `taboo_words`(세계관 금기어 + 현대 슬랭), `allowed_endings`, `forbidden_endings`, `max_sentence_chars`, `sample_line`, `provenance`(v1.0.0 필수, 100종 모두 `synthetic_edited`).
- `scripts/validate.py`가 모든 시트의 스키마를 검증하고, 각 `sample_line`이 해당 시트의 `taboo_words`·`forbidden_terms`·`forbidden_endings` 0건 위반인지, `allowed_endings`로 끝나고 `max_sentence_chars`·호칭 규칙을 지키는지 자동 검사합니다.
- 시트는 3트랙 데이터와 분리해 집계합니다: `OK: 10640 records across 36 file(s)` + `sheets 100 (train 80 / eval_unseen 20) across 2 file(s)`.
- `data/SHA256SUMS`는 v1.1.0 기준 데이터 39개 파일 + 시트 2개 파일 = **41개 파일**을 포함합니다.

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
├─ CITATION.cff                 # CFF 1.2.0 인용 메타데이터 (저자·라이선스·HF URL·version 1.2.0)
├─ examples/
│  ├─ game_prompts_sample.json  # v1.0.1 게임 프롬프트 샘플 프리셋 12종 × 4예시 (이전 dist/에서 이동)
│  └─ human_regression_template.jsonl  # v1.2.0 실제 대사 실패 회귀쌍 형식 템플릿 (데이터 아님 · data/ 밖)
├─ data/
│  ├─ SHA256SUMS                 # 데이터 파일 41개(3트랙 36 + v1.1.0 신규 3트랙 3 + 시트 2) 체크섬 (sha256sum -c data/SHA256SUMS)
│  ├─ human_regression/
│  │  ├─ README.md               # v1.2.0 실제 대사 실패 회귀쌍 형식·등록 안내 (현재 0건 · 가짜 human 금지)
│  │  └─ .gitkeep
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
│  ├─ character_sheet.schema.json # v0.7.0 캐릭터 시트 스키마
│  ├─ long_horizon.schema.json   # v1.1.0 트랙 D 긴 호흡 8~12턴 시나리오 스키마
│  ├─ emotion_matrix.schema.json # v1.1.0 트랙 E 감정 변주 매트릭스 스키마
│  ├─ adversarial.schema.json    # v1.1.0 트랙 F 거친 입력 방어 스트레스 테스트 스키마
│  └─ human_regression.schema.json # v1.2.0 실제 대사 실패 회귀쌍 스키마 (provenance: human 전용)
├─ scripts/
│  ├─ validate.py                # 3트랙 자동 라우팅 엄격 검증(스키마·패턴·enum·중복·번역투 금지어·턴 연속성)
│  ├─ eval_style.py              # 경량 평가 하네스 (리라이트 트랙 5,000건 대상 · self-test/predictions)
│  ├─ stats.py                   # 3트랙 마크다운 통계 리포트(--summary로 GITHUB_STEP_SUMMARY 지원)
│  ├─ export_sft.py              # LoRA SFT 변환기 (openai/sharegpt · 트랙 선택 · --with-sheet 시트 주입)
│  ├─ export_dpo.py              # v0.8.0 DPO 선호도 페어 변환기 (리밸런싱 30% · --stage 1|2|balanced|all)
│  ├─ eval_sheet.py              # v0.7.0 캐릭터 시트 자동 채점기 (4대 지표 · --self-test/--predictions/--json)
│  ├─ audit_leakage.py           # v0.8.0~v1.0.0 누수 감사 (기본 임계치 0.92 · flagged_pairs 분류 · --json/--md)
│  ├─ eval_placeholders.py       # v0.9.0~v1.0.0 치환자·태그·조사 정밀 검증기 (한글 조사 오·잔재·대괄호 태그 · --self-test/--scan-all)
│  ├─ eval_predictions.py        # v1.0.0 GPU 없는 외부 LLM 예측 채점 어댑터 (eval_sheet + eval_placeholders)
│  ├─ export_game_prompts.py     # v1.0.0 게임 엔진용 프롬프트 프리셋 (시트 + 대사 3~5예시 → system prompt JSON/MD)
│  ├─ release_diff.py            # v1.0.0 릴리즈 diff 자동화 (--prev-ref/--prev-stats/--prev-sha256 → Markdown)
│  ├─ build_human_golden_candidates.py # v1.0.1 인간 검수용 골든 후보 108건 시트 + 60건 평가 레퍼런스 생성 (--check)
│  ├─ apply_human_golden.py      # v1.0.1 승인된 행만 provenance: human · reviewed_by_native: true 반영 (--dry-run · 승인 가드)
│  ├─ migrate_v1_0_0.py          # v1.0.0 provenance 필드 마이그레이션 (idempotent · --check)
│  ├─ migrate_v1_1_1.py          # v1.1.1 avoid_examples 재작성·Track D/E/F 정합성 마이그레이션 (idempotent · --check)
│  ├─ migrate_v1_2_0.py          # v1.2.0 avoid_examples 골격 반복 하드 네거티브 재생성·Track E 47건 검수·방언 밈 정리 (idempotent · --check · v1.2.1 버그 3개 수정)
│  ├─ migrate_v1_2_1.py          # v1.2.1 기계적 스플라이스 avoid_examples 정리·상투어 제거·지정 문구 수정 (idempotent · --check)
│  ├─ migrate_v1_3_0.py          # v1.3.0 AI 회귀 거절문 복원·한국어 오류 수정·상투어/이중 수동 avoid_examples 정리 (idempotent · --check)
│  ├─ migrate_v1_3_1.py          # v1.3.1 멀티턴 반말/존댓말 정리·dialect 자연스러움·사물 존칭/번역투 수정 (idempotent · --check)
│  ├─ sheet_lib.py               # v0.7.0 캐릭터 시트 공용 라이브러리 (로드·렌더·배정·위반 분석)
│  ├─ build_fewshot.py           # avoid_examples negative anchor 포함 Few-shot 프롬프트 빌더
│  ├─ export_hf.py               # 리라이트 병합 dist/ko_maltu_db.jsonl + 생성형·멀티턴 병합본 + SHA256SUMS (--provenance)
│  └─ migrate_v0_2_0.py          # v0.1.0 → v0.2.0 데이터 마이그레이션(domain·category·6건 수정)
├─ tests/
│  ├─ test_validate.py           # 검증기·3트랙 라우팅 단위 테스트
│  ├─ test_eval_style.py         # 평가 하네스 단위 테스트 (24건)
│  ├─ test_v04_tracks.py         # v0.4.0 생성형·멀티턴 스키마 + export_sft·stats 단위 테스트
│  ├─ test_v07_sheets_dpo.py     # v0.7.0 시트 80/20·--with-sheet SFT·export_dpo·eval_sheet 단위 테스트
│  ├─ test_v08_quality.py        # v0.8.0 희소 보강·DPO 리밸런싱·2단계 분리·누수 감사·60건 루브릭·SHA·문서 검증
│  ├─ test_v09_practical.py      # v0.9.0 초단문·치환자·모름거절 샤드·eval_placeholders·run_baseline·BENCHMARK·문서·SHA 검증
│  ├─ test_v1_0_0.py             # v1.0.0 8대 개선 단위 테스트 (provenance·교차 규칙·조사 정밀 검사·eval_predictions·게임 프롬프트·release_diff·문서/SHA)
│  ├─ test_v1_0_1.py             # v1.0.1 단위 테스트 (CITATION.cff·examples 샘플·HF YAML configs·apply_human_golden 가드·골든 시트 검증)
│  ├─ test_v1_1_0.py             # v1.1.0 단위 테스트 (Track D/E/F · Issue Form · ko_maltu 래퍼 · 문서/SHA)
│  ├─ test_v1_1_1.py             # v1.1.1 단위 테스트 (전역 규칙 5종 · 데이터 수정 회귀 · 릴리즈 산출물)
│  ├─ test_v1_2_0.py             # v1.2.0 단위 테스트 (골격·상투어·방언 밈·email 경고 규칙 · Track E 검수 · human 회귀셋 스캐폴드 · 문서/SHA)
│  ├─ test_v1_2_1.py             # v1.2.1 단위 테스트 (스플라이스 정리 · 지정 문구 · 방지 규칙 3종 · 문서/SHA)
│  ├─ test_v1_3_0.py             # v1.3.0 단위 테스트 (AI 회귀 거절문 복원 · 한국어 오류 · 상투어/이중 수동 정리 · 규칙 11)
│  ├─ test_v1_3_1.py             # v1.3.1 단위 테스트 (반말 턴 존댓말 종결 0 · dialect 호칭/제로 사투리 · 사물 존칭 0 · 규칙 12 · 문서 머리말)
│  └─ fixtures/eval_predictions_smoke.jsonl  # v1.0.0 eval_predictions 채점기 스모크 픽스처(합성 6건, 실제 모델 점수 아님)
├─ eval/
│  ├─ unseen_60_rubric.jsonl     # v0.8.0 2계층 블라인드 평가셋 (eval_unseen 20시트 × 3상황 = 60건)
│  ├─ RUBRIC.md                  # v0.8.0 1차 규칙 채점 + 2차 LLM/인간 블라인드 루브릭 절차 및 프롬프트 예시
│  ├─ run_baseline.py            # v0.9.0 4B~8B 오픈 모델 base vs SFT vs SFT+DPO 재현용 실행 스크립트 (--dry-run 무설치 OK)
│  ├─ BENCHMARK.md               # v0.9.0~v1.0.0 소형 모델 베이스라인 실행법·하이퍼파라미터·GPU 없는 외부 응답 채점·TBD 결과표 템플릿
│  ├─ PREDICTIONS_FORMAT.md      # v1.0.0 외부 LLM 예측 JSONL/JSON 형식·허용 필드·스모크 픽스처 안내
│  ├─ LEAKAGE_REPORT.md          # v1.0.0 임계치 0.92 누수 감사 분류 리포트 (32쌍 전체 목록·분류)
│  ├─ leakage_report_v1.json     # v1.0.0 누수 감사 원본 JSON (flagged_pairs·classification_summary)
│  ├─ release_diff_v1.0.0.md     # v1.0.0 v0.9.0 → v1.0.0 릴리즈 diff (Release 노트 첨부)
│  ├─ release_diff_v1.0.0.json   # v1.0.0 릴리즈 diff 원본 JSON
│  ├─ human_golden_candidates_styles_108.csv # v1.0.1 인간 검수 편집용 시트 (36말투 × 3건 = 108건 · approved/edited_text)
│  ├─ human_golden_candidates_styles_108.md  # v1.0.1 같은 108건 읽기용 미리보기
│  ├─ unseen_60_reference.csv    # v1.0.1 unseen_60_rubric.jsonl 60건 평가 프롬프트 편집용 레퍼런스
│  ├─ unseen_60_reference.md     # v1.0.1 같은 60건 읽기용 레퍼런스
│  ├─ HUMAN_GOLDEN_GUIDE.md      # v1.0.1 인간 검수→provenance: human 반영 2단계 가이드
│  ├─ HUMAN_REGRESSION_GUIDE.md  # v1.2.0 실제 대사 실패 사례 → human 회귀셋(hr0001~) 수집·검증 가이드
│  ├─ release_diff_v1.0.1.md    # v1.0.1 v1.0.0 → v1.0.1 릴리즈 diff (Release 노트 첨부)
│  ├─ release_diff_v1.1.0.md/.json # v1.1.0 v1.0.1 → v1.1.0 릴리즈 diff
│  ├─ release_diff_v1.1.1.md/.json # v1.1.1 v1.1.0 → v1.1.1 릴리즈 diff
│  ├─ release_diff_v1.2.0.md/.json # v1.2.0 v1.1.1 → v1.2.0 릴리즈 diff
│  ├─ release_diff_v1.2.1.md/.json # v1.2.1 v1.2.0 → v1.2.1 릴리즈 diff
│  ├─ release_diff_v1.3.0.md/.json # v1.3.0 v1.2.1 → v1.3.0 릴리즈 diff
│  └─ LEAKAGE_REPORT.md / leakage_report_v1.json # (v1.2.0 데이터 기준 재생성)
├─ dataset_card/
│  └─ README.md                  # Hugging Face Datasets YAML 메타데이터 카드 (v1.2.0: configs 16종 = HF 루트 JSONL 16개 1:1)
├─ .github/
│  ├─ workflows/validate.yml     # push(main)·PR 시 자동 검증 워크플로 (GitHub Actions)
│  └─ ISSUE_TEMPLATE/new-style-sample.yml
├─ taxonomy.md                   # 말투·도메인 분류 체계 및 작성 기준
├─ CONTRIBUTING.md               # 기여 및 검수 가이드
├─ .gitignore                    # dist/ 등 빌드 산출물 무시 (추적 샘플은 examples/)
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
  "verified": true,
  "provenance": "synthetic_edited"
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
  "verified": true,
  "provenance": "synthetic_edited"
}
```

- 필수 필드: `id`(`^g[0-9]{4}_[a-z0-9_]+$`), `record_type`(`"generative"`), `domain`(16종), `category`, `situation`, `intent`, `channel`(`spoken`/`chat`/`email`), `relationship`, `emotion`, `tension`(`low`/`mid`/`high`/`explosive`), `style`(36종), `text`, `features`(1~4개), `avoid_examples`(1개 이상, 중복 금지), `source`(`"original_seed"`), `verified`(`true`), `provenance`(`human`/`synthetic_edited`/`synthetic_raw`)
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
  "verified": true,
  "provenance": "synthetic_edited"
}
```

- 필수 필드: `id`(`^m[0-9]{4}$`), `record_type`(`"multiturn"`), `domain`, `category`, `situation`, `channel`, `participants`(역할명 2개), `style_shift`(boolean), `turns`(2~4개), `avoid_examples`, `source`(`"original_seed"`), `verified`(`true`), `provenance`(`human`/`synthetic_edited`/`synthetic_raw`)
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
| `provenance` | 필수(v1.0.0) | 출처 구분 enum: `human`(사람 직접 작성) / `synthetic_edited`(AI 생성 + 검수·수정) / `synthetic_raw`(AI 원문 무수정). `reviewed_by_native`와 별개 |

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

### v1.0.1 변경 사항 — 인용·배포·인간 검수 기반 정리

- **`CITATION.cff` (CFF 1.2.0)** — 저장소 루트에 기계 판독용 인용 메타데이터를 추가했습니다. 저자 `Kim Jaehyeon`(`haideloong-cyber`), 라이선스 `CC-BY-4.0`, repository `https://github.com/haideloong-cyber/ko-maltu-db`, Hugging Face URL `https://huggingface.co/datasets/haideloong-cyber/ko-maltu-db`(`identifiers`), version `1.0.1`, release date `2026-12-23`입니다.
- **게임 프롬프트 샘플 경로 정리** — `.gitignore` 대상인 `dist/game_prompts_sample.json`을 추적 경로 **`examples/game_prompts_sample.json`**으로 옮기고 문서·스크립트·테스트 참조를 모두 맞췄습니다. `scripts/export_game_prompts.py`의 `--out` 기본값(`dist/game_prompts.json`)과 CLI 플래그는 하위 호환을 위해 그대로 두었고, 샘플 `data_version`만 `v1.0.1`로 갱신했습니다.
- **Hugging Face `configs` 13종** — `dataset_card/README.md`(→ `dist/README.md`) YAML frontmatter에 실제 Hugging Face 저장소 루트에 올라가 있는 13개 JSONL과 1:1로 맞는 `configs`/`splits`를 명시했습니다: `default`(`ko_maltu_db.jsonl`, train 5,000) · `generative`(`native_ko_v1.jsonl`, 4,600) · `multiturn`(`conversations_v1.jsonl`, 1,040) · `character_sheets_train`(`virtual_sheets_train.jsonl`, 80) · `character_sheets_eval_unseen`(`virtual_sheets_eval_unseen.jsonl`, 20) · `sft_openai` · `sft_sharegpt` · `sft_sheet_train_openai`(8,797) · `sft_sheet_eval_unseen_openai`(1,843) · `dpo_stage1_translationese`(16,576) · `dpo_stage2_sheet_compliance`(7,104) · `dpo_eval_unseen_balanced`(4,926) · `unseen_60_rubric`(60). 첫 `default` config가 단일 `ko_maltu_db.jsonl` train이라 `load_dataset("haideloong-cyber/ko-maltu-db")`가 모호함 없이 로드됩니다.
- **인간 검수 골든 후보 108건 + 반영 스크립트** — `eval/human_golden_candidates_styles_108.csv`·`.md`(36개 `style` × 3건: rewrite 1 + generative 2, 채널·도메인·페르소나·지역·상황 다양성 확보, 전 말투 최소 2채널), `eval/unseen_60_reference.csv`·`.md`(평가 60문항 레퍼런스), `scripts/build_human_golden_candidates.py`(결정적 재생성·`--check`), `scripts/apply_human_golden.py`(`--dry-run`, `approved`가 명시적으로 참인 행만 처리, 승인 0건 exit 2 무수정, 오류 시 exit 1 무수정, `edited_text`로 대사 수정, `reviewed_by_native: true`, `data/SHA256SUMS` 자동 갱신, 멱등), `eval/HUMAN_GOLDEN_GUIDE.md`(2단계 절차)를 추가했습니다. **데이터 레코드는 하나도 자동으로 `human`으로 바꾸지 않았습니다** — v1.0.1 시점 `human` 0건 유지.
- **검증·테스트** — `tests/test_v1_0_1.py`가 `CITATION.cff`, `examples/game_prompts_sample.json` 재생성 일치, HF YAML `configs` 13종과 live 파일 목록 일치, 골든 시트 108건(말투별 3건·원본 id 존재·전부 `synthetic_edited`·`approved` 빈칸), `apply_human_golden.py`의 dry-run/승인 가드/반영을 검증합니다. `data/`·`data/SHA256SUMS`(38개 파일)는 변경하지 않았습니다.

### v1.0.0 변경 사항 — 8대 개선 (데이터·검증 우선 4 + 실무 활용·자동화 4)

- **① 누수 감사 임계치 0.99 → 0.92 하향 + 분류 리포트** — `scripts/audit_leakage.py` 기본 `--threshold`를 **0.92**로 낮추고(0.90~0.95 CLI 지정 가능), 임계치 이상인 모든 eval 문서의 최고 유사도 쌍을 `flagged_pairs`로 수집해 3범주로 분류합니다. `python3 scripts/audit_leakage.py --threshold 0.92 --json eval/leakage_report_v1.json --md eval/LEAKAGE_REPORT.md` 실행 결과(기본 실행은 경고와 함께 종료 코드 2):
  - `sheets` (80 vs 20): 임계치 이상 **0쌍** (최고 0.8512 — `cs093` vs `cs016`, 같은 `customer_support` 템플릿)
  - `sft` 재구성 (train 8,882 / eval 1,858): 완전 중복 0건, 임계치 이상 **32쌍**. 분류: **동일 상황 병렬 말투 변이(의도된 설계) 7쌍** · **문장부호만 다른 동일 문장 3쌍** · **미세 어휘·조사 변형 준중복(상황 템플릿 반복) 22쌍**
  - 최고 유사도 **0.9863** (`g1851_witty_deadpan@cs092` vs `s0158_witty_deadpan@cs051`): “근황 **확인**하시겠습니까?” vs “근황을 **확인**하시겠습니까?” — 다른 상황·트랙에서 같은 상황 템플릿을 조사만 바꾼 준중복 쌍입니다. 0.98대 상위 쌍(0.9811×2, 0.9730, 0.9706 등)도 모두 같은 성격입니다. 자세한 34쌍 전체 목록과 분류는 `eval/LEAKAGE_REPORT.md`·`eval/leakage_report_v1.json`에 있습니다.
- **② `validate.py` 교차 규칙 3종** — ① **반말 어미 + 높임 호칭 충돌**: 같은 문장에서 `…님` 높임 호칭(예: 선생님·고객님·대표님·사장님·원장님)을 부르면서 문장 끝이 반말 어미인 경우 오류. 한국어 화용상 의도된 **페르소나·세대·방언 스타일 15종**(`casual_friend`·`casual_blunt`·`casual_playful`·`chat_short`·`teen_casual`·`senior_warm`·`senior_blunt`·`elder_grandma`·`elder_grandpa`·`boss_oldschool`·`dialect_*` 5종)은 예외로 두고, 나머지 21종 존대/격식 스타일에서만 금지합니다. 친족 호칭(`부모님`·`장모님` 등)의 3인칭 언급, 따옴표 인용문, 문장 중간 비호격 용법, 단독 감탄사(`네, 고객님`)는 제외합니다. 전수 검사 시 예외 스타일에서 확인된 의도적 변이는 데이터 13문장 + 시트 `sample_line` 4문장 = 17문장(예: `senior_warm` “사장님, 이 텀블러 좀 반짝하게 씻겨 주겠니” 5건, `casual_friend` “형님, 반값에 안 되겠어” 등)이며, 검사 대상 21종 스타일에서는 **0 errors**입니다. ② **금기어·허용/금지 어미 불일치**: 시트의 `allowed_endings`와 `forbidden_endings` 중복·접미사 충돌, `allowed_endings`·`self_term`·`target_term`과 `taboo_words`·`forbidden_terms` 충돌을 검사합니다(현재 100종 0 errors). ③ **`max_sentence_chars` 초과 차단**: 시트가 `max_sentence_chars`를 정의하면 `sample_line`과 시트 제약을 받는 텍스트(향후 `sheet_id` 참조 레코드 포함, `validate_record_against_sheet`)의 길이가 이를 넘을 때 오류로 막습니다. 전 데이터셋 `validate.py` 결과 **OK: 10640 records across 36 file(s)**, 시트 100종 별도 표시, 에러 0건입니다.
- **③ 출처(`provenance`) 태그 분리** — `schema/maltu.schema.json`·`generative.schema.json`·`multiturn.schema.json`·`character_sheet.schema.json`에 필수 필드 `provenance` enum(`human`, `synthetic_edited`, `synthetic_raw`)을 추가하고, 기존 **10,640건 + 시트 100종 = 10,740건 전부를 정직하게 `synthetic_edited`**로 태깅했습니다(`scripts/migrate_v1_0_0.py`, idempotent). `human`=사람 직접 작성(0건), `synthetic_raw`=AI 원문 무수정(0건)이며, `reviewed_by_native`(원어민 검수 여부)는 별개 필드로 유지합니다. `scripts/stats.py`가 provenance 분포를 출력하고 `scripts/export_sft.py --provenance`·`scripts/export_hf.py --provenance` 필터를 지원합니다.
- **④ Track A 희소 구간 결정** — `email`·`customer_support`는 Track A(`seed/` 46건·80건, `personas/` 0건), Track B(`email` 225건·`customer_support` 163건), Track C(`email` 32대화·`customer_support` 245턴/195대화)에 분포합니다. **Track A는 5,000건·299상황·36말투 균형을 유지하고 인위적 패딩을 하지 않으며**, 희소 채널·말투는 Track B·C에서 의도적으로 보강한다는 정책을 위 “Track A 희소 구간 커버리지 정책” 절에 실측 수치와 함께 명시했습니다.
- **⑤ 한국어 조사·치환자 정밀 검사** — `scripts/eval_placeholders.py`에 ⑴ 받침 유무에 따른 한글 명사(또는 샘플 명사로 치환한 형태) 뒤 조사 오용 검출(`학생를`·`친구을`·`회사으로`·`물으로`·`선생님가`·`학생는` 등 6/6 검출, 정상 8/8 오탐 0), ⑵ 미치환 잔재(`은(는)`·`이(가)`·`을(를)`·`과(와)`·`(으)로`·`{{...}}`·예상치 못한 `{token}`) 검출, ⑶ 대괄호 UI 태그(`[b]`·`[color=red]` 등)와 꺾쇠 태그의 열림/닫힘·불일치 검출을 추가했습니다. `--scan-all`로 `data/` 38개 파일·10,740건(텍스트 필드 13,012개: 3트랙 `text`/`turns[].text` + 시트 `sample_line`)을 전수 스캔한 결과 **오류 0건**입니다.
- **⑥ GPU 없는 평가 어댑터** — `scripts/eval_predictions.py`가 외부 LLM API 응답이나 손으로 붙여 넣은 JSONL/JSON을 `eval/unseen_60_rubric.jsonl`(60문항)에 맞춰 `eval_sheet.py` Tier 1 규칙 채점 + `eval_placeholders.py` 치환자·UI 태그·조사 정합성 검사를 GPU·로컬 모델 없이 즉시 수행합니다. 허용 형식(`id`/`eval_id`/`rubric_id` + `response`/`text`/`pred`/`output`/`content`, `sheet_id`+`task_index`, 메타데이터)은 `eval/PREDICTIONS_FORMAT.md`에 정리했고, `tests/fixtures/eval_predictions_smoke.jsonl` 6건(정상 3 · 금기어+금지 어미 1 · 허용 어미 불일치 1 · 닫힌 태그 오류 1)으로 통과/실패 채점을 검증합니다(기대: 매칭 6/6 · Tier1 위반률 33.3% · 정합성 83.3% · 결합 통과율 50.0%). `eval/BENCHMARK.md`의 모델별 점수 표는 여전히 **TBD(미실행)**이며 가짜 점수는 넣지 않았습니다.
- **⑦ 게임 엔진용 프롬프트 프리셋** — `scripts/export_game_prompts.py`가 캐릭터 시트 1종 + 같은 `style`의 실제 대사 3~5개(기본 4개, rewrite 우선·서로 다른 상황)를 하나의 드롭인 `system_prompt` JSON/Markdown으로 묶습니다. Unity·Unreal·Godot·LLM API에 파인튜닝 없이 바로 붙여넣을 수 있습니다. 샘플 `examples/game_prompts_sample.json`(v1.0.1부터 추적 경로; 이전 `dist/game_prompts_sample.json`)은 train/eval_unseen 12시트 × 4예시 = 12개 프리셋, 약 52KB입니다.
- **⑧ 릴리즈 diff 자동화** — `scripts/release_diff.py`가 `--prev-ref`(예: `v0.9.0`)·`--prev-stats`·`--prev-sha256`/`--prev-data-dir`와 현재 `data/SHA256SUMS`·통계를 비교해 전체·트랙별 증감, style/tension/emotion/provenance 분포 변화, 추가/삭제/변경 파일을 Markdown/JSON으로 출력합니다. `v0.9.0 → v1.0.0` 실행 결과는 `eval/release_diff_v1.0.0.md`·`eval/release_diff_v1.0.0.json`입니다: 전체 10,640건(증감 0), provenance `(미기재)` 10,640 → `synthetic_edited` 10,640, 38개 파일 전부 변경(provenance 필드 추가). 이 리포트를 v1.0.0 GitHub Release 노트에 첨부했습니다.
- **검증·테스트** — `tests/test_v1_0_0.py` 36건 추가(전체 **215건 PASS**), `validate.py` 에러 0건, `eval_placeholders.py --scan-all` 0건, `data/SHA256SUMS` 38개 파일 재생성·검증 완료.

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
python3 scripts/validate.py              # 6트랙 자동 라우팅 검증 · 0 errors면 통계 출력 (v1.2.0 경고는 비치명)
python3 -m unittest discover -s tests -v # 단위 테스트 전체 (v1.3.1 tests/test_v1_3_1.py 포함)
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

- `--tracks` 기본값은 전체 3트랙(`rewrite,generative,multiturn`)이며, 전체 변환 시 **10,640 샘플**(리라이트 5,000 + 생성형 4,600 + 멀티턴 1,040)입니다.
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
| `avoid_example` | 20,024 | 3트랙 10,640건의 모든 `avoid_examples` 항목을 `rejected`로 승격, `chosen`은 정답 발화(멀티턴은 첫 응답자 B 턴) |
| `wrong_addressing` | 1,486 | 시트 `sample_line` 100쌍 + 실제 레코드 기반 1,386쌍: 유효 호칭(`self_term`/`target_term`)을 `forbidden_terms`로 교체(없으면 삽입) |
| `taboo_word` | 2,457 | 시트 `sample_line` 100쌍 + 실제 레코드 기반 2,357쌍: 세계관 금기어(슬랭 제외)를 문장에 삽입 |
| `modern_slang` | 2,457 | 시트 `sample_line` 100쌍 + 실제 레코드 기반 2,357쌍: 현대 슬랭을 문장에 삽입 |
| `ending_mismatch` | 2,181 | 시트 `sample_line` 100쌍 + 실제 레코드 기반 2,081쌍: `allowed_endings` 종결어미를 `forbidden_endings`로 교체 |
| **합계** | **28,605** | **시트 위반 비중 30.00% (8,581/28,605)** · train 23,694(시트 위반 7,108 = 30.00%) · eval_unseen 4,911(1,473 = 29.99%) |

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
- `--json PATH`로 전체 리포트를, `--md PATH`로 사람이 읽는 분류 리포트를 저장하고, 최고 유사도가 `--threshold`(v1.0.0 기본 **0.92**)를 넘거나 완전 중복이 있으면 경고를 출력하고 종료 코드 2로 끝납니다.
- v1.0.0부터 `flagged_pairs`(임계치 이상 모든 쌍, 분류 태그 포함)와 `classification_summary`를 리포트에 담습니다. 기본 0.92 실행은 SFT 준중복 34쌍 때문에 경고·exit code 2로 끝나는 것이 정상이며, 이는 감사가 낮춘 임계치에서 실제로 작동한다는 뜻입니다.

**v1.0.0 실측 감사 결과 (임계치 0.92, 있는 그대로 — `eval/LEAKAGE_REPORT.md`)**

| 범위 | 표본 | 완전 중복 | char 3-gram | char 4-gram | 어절 3-gram | 어절 4-gram | 최고 유사도 | 0.92 이상 쌍 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `sheets` (시트 80 vs 20) | 100 시트 | 0 | 83.64% | 75.75% | 42.13% | 33.53% | 0.8512 (`cs093` vs `cs016`) | 0 |
| `sft` 재구성 (sample_line + 배정 chosen) | train 8,882 / eval 1,858 | 0 | 92.00% | 79.66% | 20.04% | 10.43% | 0.9863 (`g1851_witty_deadpan@cs092` vs `s0158_witty_deadpan@cs051`) | **32** |

- 32쌍 분류: `parallel_style_variation` **7쌍**(같은 `group_id` 병렬 레코드가 서로 다른 style의 시트 스플릿으로 나뉜 의도된 말투 변이 — 예: `s0136_casual_blunt` vs `s0136_senior_blunt`, `p0034_dialect_gyeongsang` vs `p0034_dialect_jeju`), `punctuation_only_repetition` **3쌍**(문장부호만 다른 동일 문장), `near_duplicate_template_repetition` **22쌍**(다른 상황·트랙에서 조사·어휘만 살짝 바꾼 상황 템플릿 반복 — 예: 0.9863 “근황 확인/근황을 확인”). 완전 중복은 0건이며, 문장을 삭제·왜곡하지 않고 `eval/LEAKAGE_REPORT.md`·`eval/leakage_report_v1.json`에 전수 공개합니다.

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
python3 scripts/eval_placeholders.py --scan-all --json scan_report.json  # data/ 10,740건·텍스트 13,012개 전수 스캔
python3 scripts/eval_placeholders.py --predictions preds.jsonl --show-violations 20 --json report.json
```

- v1.0.0 추가 검사: ⑴ 받침 유무에 따른 한글 명사 뒤 조사 오용(`학생를`·`친구을`·`회사으로`·`물으로`·`선생님가`·`학생는` 검출, `학생을`·`친구를`·`회사로`·`물로`·`선생님이`·`사과는`·`아이가`·`진로를` 오탐 0) — `'는'` 뒤받침 불일치는 관형사형(`먹는`)과 구분이 어려워 기본 명사 목록 + 호출자 `known_nouns`에 한해 경고합니다. ⑵ 미치환 잔재(`은(는)`·`이(가)`·`을(를)`·`과(와)`·`(으)로`·`{{...}}`·`allow_placeholders=False`일 때 `{token}`) 검출. ⑶ 대괄호 UI 태그(`[b]`·`[color=red]`)와 꺾쇠 태그의 열림/닫힘·불일치 검출.
- `--scan-all` 전수 스캔 결과: 파일 38개 · 레코드 10,740건(3트랙 10,640 + 시트 100) · 텍스트 필드 13,012개 · **오류 0건**.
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
- 추적 샘플 `examples/game_prompts_sample.json`: 12시트(train/eval_unseen 혼합) × 4예시, 약 52KB(`prompt_count: 12`, `data_version: v1.0.1`). `dist/`는 `.gitignore` 대상이므로 샘플은 `examples/`에 둡니다. `--out` 기본값은 하위 호환을 위해 `dist/game_prompts.json`을 유지합니다.

### 릴리즈 diff 자동화 (`scripts/release_diff.py`, v1.0.0)

```bash
python3 scripts/release_diff.py --prev-ref v0.9.0 --to-version v1.0.0 \\
  --out eval/release_diff_v1.0.0.md --json eval/release_diff_v1.0.0.json
python3 scripts/release_diff.py --prev-stats prev_stats.json --prev-sha256 prev_SHA256SUMS
python3 scripts/stats.py --json stats_snapshot.json --version v1.0.0   # 스냅샷 저장
```

- 비교: 전체 레코드·트랙별(A 리라이트 / B 생성형 / C 멀티턴 대화·턴) 증감, 상황·말투·파일·시트 수, style/tension/emotion/provenance 분포 변화(변경 항목만 표), `data/SHA256SUMS` 기준 추가/삭제/변경/동일 파일.
- `v0.9.0 → v1.0.0` 결과(`eval/release_diff_v1.0.0.md`): 전체 10,640 → 10,640(0), 모든 분포 동일, provenance만 `(미기재)` 10,640 → `synthetic_edited` 10,640, 38개 파일 전부 변경(추가·삭제 0). 이 Markdown을 v1.0.0 GitHub Release 노트에 첨부합니다.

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

- **HF `configs` 16종 (v1.2.0 갱신)**: `default` · `generative` · `multiturn` · `long_horizon_v11`(26대화 · 240턴) · `emotion_matrix_v11`(100) · `noise_oof_defense_v11`(100) · `character_sheets_train` · `character_sheets_eval_unseen` · `sft_openai` · `sft_sharegpt` · `sft_sheet_train_openai` · `sft_sheet_eval_unseen_openai` · `dpo_stage1_translationese` · `dpo_stage2_sheet_compliance` · `dpo_eval_unseen_balanced` · `unseen_60_rubric`. 실제 HF 저장소 루트에 올라가 있는 JSONL 16개와 1:1입니다. 전체 표와 행 수는 `dataset_card/README.md`(→ `dist/README.md`)에 있습니다.

### 인간 검수 골든 시트 & `provenance: human` 반영 (v1.0.1)

```bash
# 1) 사람이 eval/human_golden_candidates_styles_108.csv 의 approved / edited_text 를 채운 뒤
python3 scripts/apply_human_golden.py --input eval/human_golden_candidates_styles_108.csv --dry-run
python3 scripts/apply_human_golden.py --input eval/human_golden_candidates_styles_108.csv
python3 scripts/validate.py && python3 -m unittest discover -s tests
```

- `eval/human_golden_candidates_styles_108.csv`·`.md`: 36개 말투 × 3건 = **108건** 검수 후보(rewrite 1 + generative 2, 채널·도메인·페르소나·지역·상황 다양성 확보). CSV의 `approved` 열은 비어 있으며, 사람이 직접 `TRUE`/`1`/`yes`/`승인`을 표시한 행만 반영됩니다.
- `scripts/apply_human_golden.py`: 승인된 레코드만 `provenance: "human"`·`reviewed_by_native: true`로 바꾸고(선택 `edited_text`로 `text` 교체) `data/SHA256SUMS`를 갱신합니다. 승인 0건이면 종료 코드 2로 거부, 오류가 있으면 무수정 종료 코드 1, `--dry-run`은 계획만 출력합니다. 멱등이며 미승인 행은 건드리지 않습니다.
- `eval/unseen_60_reference.csv`·`.md`: `eval/unseen_60_rubric.jsonl` 60문항 평가 프롬프트 레퍼런스.
- 전체 절차·주의 사항은 **`eval/HUMAN_GOLDEN_GUIDE.md`**를 참고하세요. 후보 재생성은 `python3 scripts/build_human_golden_candidates.py`(`--check`로 최신 확인)입니다.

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
- [x] **v1.0.0 8대 개선** — 누수 임계치 0.92 + 34쌍 분류 리포트 · `validate.py` 교차 규칙 3종 · `provenance` 필드(10,740건 전부 `synthetic_edited`) + `--provenance` 필터 · Track A 희소 구간 정책 · `eval_placeholders.py` 조사·잔재·태그 정밀 검사(전수 0건) · GPU 없는 `eval_predictions.py` + `PREDICTIONS_FORMAT.md` · 게임 프롬프트 `export_game_prompts.py` + `examples/game_prompts_sample.json` · `release_diff.py` + `eval/release_diff_v1.0.0.md` (**전체 10,640건 · 36개 데이터 파일 · 시트 100종 · SHA256SUMS 38개 파일**) 
- [x] **v1.0.1 인용·배포·인간 검수 기반 정리** — `CITATION.cff`(CFF 1.2.0) · 게임 프롬프트 샘플 추적 경로 `examples/game_prompts_sample.json` · HF 카드 `configs` 13종(ko_maltu_db 5,000 · native_ko_v1 4,600 · conversations_v1 1,040 · 시트 80/20 · SFT 4종 · DPO 3종 · unseen_60) · 인간 검수 골든 후보 108건(`eval/human_golden_candidates_styles_108.csv`·`.md`) + 60건 평가 레퍼런스 + `scripts/apply_human_golden.py`(승인 가드·`--dry-run`) + `eval/HUMAN_GOLDEN_GUIDE.md` (**데이터 10,640건·36개 파일·시트 100종·SHA256SUMS 38개 파일 유지, `human` 0건 유지**)
- [x] **v1.1.0 긴 호흡·감정 변주·거친 입력 방어·검수 폼·Python 래퍼** — 긴 호흡 8~12턴 시나리오 26대화/240턴(`long_horizon_v11.jsonl`) · 감정 변주 매트릭스 20그룹×5감정=100건(`emotion_matrix_v11.jsonl`) · 거친 입력 방어 100건(`noise_oof_defense_v11.jsonl`) · GitHub Issue Form `.github/ISSUE_TEMPLATE/review-fix.yml` · `pyproject.toml` + `ko_maltu/`(stdlib-only, `ko-maltu`/`python -m ko_maltu`: `list-styles`·`sheet`·`prompt`·`stats`) · `avoid_examples` 복붙 보일러플레이트 16,407항목 교체(최대 반복 2회) · `친절한 상담원` 페르소나 35건·사과/항의 역전 16건·방언 혼용 16건·`m1011`·`m1013`·`s0063`·`placeholder_josa` ㄹ 받침 힌트 44건 정비 · `eval/release_diff_v1.1.0.md`·`.json` (**전체 10,866건 · 데이터 39개 파일 · 시트 100종 · SHA256SUMS 41개 파일 · 테스트 264건 PASS, 전부 `synthetic_edited`**)
- [x] **v1.1.1 품질 수정·배포** — `validate.py` 전역 규칙 5종(인용 정답 누수·메타-래퍼·조사 범위 확대·방언 어미 교차·`long_horizon` 단계 정합성) 추가 · 사전 스캔 위반 31,133건 → 0건 · 템플릿성 `avoid_examples` 18,387개(9,228레코드) 문어체/번역투 대조문 재작성(고유 20,416종, 최대 반복 2회) · 지정 문구 4건(`g4005`·`g4003`·`m1004`·`g4002`) + `g4149` 제주 어미 + Track D 26개 대화 단계 재배치·`lh0001` turn 7/8 + Track E `em0001`·`em0002`·`em0008_angry` + Track F `adv0002` + `밤사이` 조사 오탐 예외 · `scripts/migrate_v1_1_1.py` · `eval/release_diff_v1.1.1.md`/`.json` · `tests/test_v1_1_1.py` (**전체 10,866건 · 데이터 39개 파일 · 시트 100종 · SHA256SUMS 41개 파일 · 테스트 299건 PASS, 전부 `synthetic_edited`**)
- [x] **v1.2.0 하드 네거티브·Track E 전수 검수·회귀셋 스캐폴드** — `avoid_examples` 골격 반복(>5/파일)·2단계 상투어 차단 규칙 + 3,548항목 하드 네거티브 재생성 · Track E 20그룹×5감정 100건 검수(47레코드 수정) · 방언 밈(`~잉` 등) 남용 정리·검사 · email 채널 인사/맺음말 경고 · `schema/human_regression.schema.json` + `eval/HUMAN_REGRESSION_GUIDE.md`(human 0건 유지) · HF `configs` 16종
- [x] **v1.2.1 스플라이스 정리·지정 문구 수정** — v1.2.0 기계적 스플라이스 avoid_examples 3,375항목(2,920레코드 · 28파일) 정리 · `migrate_v1_2_0.py` 버그 3개 수정 · `validate.py` 방지 규칙 3종(카테고리/연락 스플라이스 · 주어만 덧붙이기 · long_horizon 자기 호출) · `g4005`·`g4003`·`g4201`·`em0002_playful`·`m1002`·`lh0003` Turn 1·`g0203_polite_warm` 지정 문구 (**전체 10,866건 · 데이터 39개 파일 · SHA256SUMS 41개 파일 · 전부 `synthetic_edited`**)
- [x] **v1.3.1 자연스러운 한국어 다듬기** — 멀티턴 `casual_*` 존댓말 종결 345턴 정리(반말 55 · polite relabel 290 · `style_shift:false` 26) · `dialect_*` 271발화 재작성(호칭 충돌·제로 사투리·교차 방언) · `확인되셨`→`확인하셨` · `당신의 편에서`→`곁에서` · `validate.py` 규칙 12 · `dataset_card` 머리말 `v1.3.1` · `tests/test_v1_3_1.py` (**전체 10,866건 · 데이터 39개 파일 · SHA256SUMS 41개 파일 · 전부 `synthetic_edited`**)
- [x] **v1.3.0 고퀄화 정비** — `in_character_refusal_v9` AI 회귀 대조문 120건 전량 복원(240문장) · `뵙니`/`요청 요청`/`중고거래 거래 확정`/`g4003` 정리 · 상투어 어미·접두·`~되어졌` avoid_examples 5,662개 항목 재작성(최대 어미 874→121, 고유 20,187종) · `validate.py` 규칙 11(AI 회귀 보존·`뵙니`·중복 어절) · `tests/test_v1_3_0.py` (**전체 10,866건 · 데이터 39개 파일 · SHA256SUMS 41개 파일 · 전부 `synthetic_edited`**)
- [ ] 일상 상황 확장 (현재 리라이트 299개 상황 · 5,000건, 전체 10,866건)
- [ ] 관계별(친한 친구 / 연인 / 직장 상사 / 고객 / 가족) 화용 변화 세트 추가
- [x] 지역 방언(경상·전라·충청·강원·제주) 선택 확장
- [x] LLM Few-shot 프롬프트 빌더 및 Hugging Face 패키징 준비 (`build_fewshot.py`, `export_hf.py`, `dataset_card/`)
- [ ] Hugging Face Datasets 실제 업로드 (HF 계정·토큰 확보 후 `dist/` 업로드)
- [ ] 방언·캐릭터 말투 원어민 검수 후 `reviewed_by_native: true` 반영

## 라이선스

- 데이터(`data/`, 병합본 JSONL/Parquet): [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/) (출처 표기 시 상업적 이용 가능)
- 문서(`README.md`, `CONTRIBUTING.md`, `taxonomy.md`, `dataset_card/` 등 `*.md`): CC-BY-4.0
- 코드 및 스키마(`scripts/`, `schema/`, `tests/`): MIT License

인용 메타데이터는 저장소 루트 [`CITATION.cff`](CITATION.cff)(CFF 1.2.0)에 있습니다. `dataset_card/README.md`의 BibTeX 예시와 Hugging Face URL을 함께 참고하세요.
