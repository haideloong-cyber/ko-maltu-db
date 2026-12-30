---
license: cc-by-4.0
language:
  - ko
pretty_name: ko-maltu-db (한국어 사람 말투 병렬 데이터셋)
size_categories:
  - 10K<n<100K
task_categories:
  - text-generation
  - text-classification
tags:
  - korean
  - style-transfer
  - parallel-corpus
  - speech-style
  - politeness
  - dialect
  - llm
  - multiturn
  - sft
configs:
  - config_name: default
    data_files:
      - split: train
        path: ko_maltu_db.jsonl
  - config_name: generative
    data_files:
      - split: train
        path: native_ko_v1.jsonl
  - config_name: multiturn
    data_files:
      - split: train
        path: conversations_v1.jsonl
  - config_name: long_horizon_v11
    data_files:
      - split: train
        path: long_horizon_v11.jsonl
  - config_name: emotion_matrix_v11
    data_files:
      - split: train
        path: emotion_matrix_v11.jsonl
  - config_name: noise_oof_defense_v11
    data_files:
      - split: train
        path: noise_oof_defense_v11.jsonl
  - config_name: character_sheets_train
    data_files:
      - split: train
        path: virtual_sheets_train.jsonl
  - config_name: character_sheets_eval_unseen
    data_files:
      - split: eval_unseen
        path: virtual_sheets_eval_unseen.jsonl
  - config_name: sft_openai
    data_files:
      - split: train
        path: sft_openai.jsonl
  - config_name: sft_sharegpt
    data_files:
      - split: train
        path: sft_sharegpt.jsonl
  - config_name: sft_sheet_train_openai
    data_files:
      - split: train
        path: sft_sheet_train_openai.jsonl
  - config_name: sft_sheet_eval_unseen_openai
    data_files:
      - split: eval_unseen
        path: sft_sheet_eval_unseen_openai.jsonl
  - config_name: dpo_stage1_translationese
    data_files:
      - split: train
        path: dpo_stage1_translationese.jsonl
  - config_name: dpo_stage2_sheet_compliance
    data_files:
      - split: train
        path: dpo_stage2_sheet_compliance.jsonl
  - config_name: dpo_eval_unseen_balanced
    data_files:
      - split: eval_unseen
        path: dpo_eval_unseen_balanced.jsonl
  - config_name: unseen_60_rubric
    data_files:
      - split: eval
        path: unseen_60_rubric.jsonl
---

# ko-maltu-db

**한국어** | [English](https://huggingface.co/datasets/haideloong-cyber/ko-maltu-db/blob/main/README.en.md)

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/haideloong-cyber/ko-maltu-db/blob/main/examples/quickstart_colab.ipynb)
[GitHub 저장소](https://github.com/haideloong-cyber/ko-maltu-db) · [examples/README.md](https://github.com/haideloong-cyber/ko-maltu-db/blob/main/examples/README.md) — Colab 노트북 · 게임·LLM 연동 예제

**한국어 사람 말투 데이터셋 (v1.6.1, 3트랙 + v1.1.0 신규 3트랙 · 10,866건 + 캐릭터 시트 100종)** — 리라이트 병렬 데이터 5,000건(299개 상황)에 더해, `base_text` 없이 상황·의도에서 바로 자연스러운 한국어 대사를 생성하는 생성형 4,600건과, 감정·긴장 변화에 따라 말투가 흔들리는 멀티턴 대화 1,040개(3,312턴)를 담았습니다. v0.7.0에서는 **가상 캐릭터 시트 100종(80 train / 20 eval_unseen)**과 시트 주입 SFT(`--with-sheet`)·DPO 변환기(`export_dpo.py`)·자동 채점기(`eval_sheet.py`)를 추가했습니다. v0.8.0에서는 희소 구간 보강(+200 생성형 · +40 멀티턴), **DPO 리밸런싱(시트 위반 30.00%)과 2단계 분리(`--stage`)**, **누수 감사(`scripts/audit_leakage.py`)**, **2계층 블라인드 평가셋 60건(`eval/unseen_60_rubric.jsonl` + `eval/RUBRIC.md`)**을 추가했습니다. v0.9.0에서는 **초단문·리액션 160건(`short_reactions_v9`)**, **치환자·조사 보존 120건(`placeholder_josa_v9`) + `eval_placeholders.py`**, **모름/거절 120건(`in_character_refusal_v9`)**, **4B~8B 재현용 `eval/run_baseline.py` + 미실행(TBD) `eval/BENCHMARK.md`**를 추가했습니다. v1.0.0에서는 모든 스키마·레코드·시트에 **`provenance`**(`human`/`synthetic_edited`/`synthetic_raw`) 필드를 추가하고 전 데이터를 정직하게 `synthetic_edited`로 태깅했습니다. 누수 감사 기본 임계치 0.92 하향(`eval/LEAKAGE_REPORT.md`), `validate.py` 교차 규칙 3종, Track A 희소 구간(`email`·`customer_support`) 정책 명문화, `eval_placeholders.py` 조사·잔재·대괄호 태그 정밀 검사(`--scan-all` 0건), GPU 없는 `scripts/eval_predictions.py` + `eval/PREDICTIONS_FORMAT.md`, 게임 프롬프트 프리셋 `scripts/export_game_prompts.py`, 릴리즈 diff `scripts/release_diff.py`를 추가했습니다(데이터 10,640건·36개 파일·시트 100종 유지). v1.0.1에서는 **`CITATION.cff`(CFF 1.2.0)**, 게임 프롬프트 샘플의 추적 경로 `examples/game_prompts_sample.json`, Hugging Face 카드의 13개 `configs`(리라이트·생성형·멀티턴·시트·SFT·DPO·평가셋) 명시, **인간 검수용 골든 후보 108건 시트 + `scripts/apply_human_golden.py`**를 추가했습니다. `provenance: human`은 사람이 직접 검수·승인한 레코드에만 반영되며, v1.0.1 시점에는 자동으로 바꾼 레코드가 없습니다. v1.1.0에서는 **긴 호흡 8~12턴 시나리오 26대화·240턴(`long_horizon_v11.jsonl`, 턴별 `affection`·`stage`·`tension` 추적)**, **감정 변주 매트릭스 20그룹×5감정=100건(`emotion_matrix_v11.jsonl`)**, **거친 입력 방어 스트레스 테스트 100건(`noise_oof_defense_v11.jsonl`, `typo`·`slang`·`code_mix`·`out_of_world`·`persona_break`)**, **GitHub Issue Form `.github/ISSUE_TEMPLATE/review-fix.yml`**, **표준 라이브러리 전용 Python 래퍼·CLI(`pyproject.toml` + `ko_maltu/`)**를 추가했습니다. 같은 릴리즈에서 `avoid_examples` 복붙 보일러플레이트 16,407항목 교체(최대 반복 2회), `친절한 상담원` 페르소나 35건·사과/항의 역전 16건·방언 혼용 16건 정비, `m1011`·`m1013`·`s0063`·`placeholder_josa` ㄹ 받침 힌트 44건을 바로잡았으며, 신규·수정 레코드 전부 `provenance: "synthetic_edited"`를 유지합니다. v1.1.1에서는 전역 검증 규칙 5종(인용 정답 누수·메타-래퍼·조사 범위 확대·방언 어미 교차·`long_horizon` 단계 정합성)을 `scripts/validate.py`에 추가하고 템플릿성 `avoid_examples` 18,387개(9,228레코드)를 문어체/번역투 대조문으로 재작성했으며(스캔 위반 31,133건 → 0건), Track D 26개 대화 단계 및 `lh0001` turn 7/8·Track E `em0001`/`em0002`/`em0008`·Track F `adv0002`를 바로잡았습니다. v1.2.0에서는 `avoid_examples` 골격 반복(>5/파일)·2단계 상투어 차단 규칙과 3,548개 항목의 미묘한 번역투 하드 네거티브 재생성, Track E 20그룹×5감정 100건 전수 재검수(47레코드 수정), 과장된 사투리 밈(`~잉`·`~당께요` 등) 남용 정리·검사, `email` 채널 인사·맺음말 경고, 실제 대사 실패 사례 `human` 회귀셋 스캐폴드(`data/human_regression/`, 현재 0건), HF `configs` 16종 정리를 반영했습니다(모든 10,866레코드는 `synthetic_edited` 유지, `human` 0건). v1.2.1에서는 v1.2.0이 자동 치환하며 문장 앞·중간에 끼워 넣은 기계적 스플라이스(`저는 …`, `당신의 {category}에 대해 말씀드리면`, `…을 통해 말씀드리면`, `이 연락을 통해 전달드리면` 등)와 `…대응이 필요하다고 판단됩니다` 상투어 3,375항목(2,920레코드 · 28개 파일)을 실제 구문 변환 기반의 깨끗한 문어체/번역투 문장으로 정리하고, `scripts/validate.py`에 재발 방지 규칙 3종(카테고리/연락 스플라이스 · 주어만 덧붙이기 · `long_horizon` 자기 호출)을 추가했습니다. v1.3.0은 고퀄화 정비 릴리즈로, 자동 치환이 덮어쓴 `in_character_refusal_v9.jsonl` 120건의 AI 회귀 대조문을 240문장으로 전량 복원하고 `뵙니`·`요청 요청`·`중고거래 거래 확정`·`g4003_dialect_jeolla`를 정리했으며, 상투어 어미·접두·이중 수동 `avoid_examples` 5,662개 항목(4,473레코드)을 상황 기반 하드 네거티브로 재작성(최대 어미 874→121, 고유 20,187종)하고 `validate.py` 규칙 11(AI 회귀 보존·`뵙니`·중복 어절)을 추가했습니다.
 v1.3.1에서는 멀티턴 `casual_friend`/`casual_playful`/`casual_blunt` 턴이 존댓말로 끝나던 불일치 345턴을 정리해 친구·배우자·같은 반 학생의 55턴은 반말로, 동료·이웃·회원·고객·업체 상대 290턴은 `polite_warm`/`polite_neutral`/`formal_soft`로 바로잡았고(단일 스타일이 된 26개 대화 `style_shift:false` → 998/1,040, 96.0%), `dialect_*` 271개 발화의 호칭 충돌·교차 방언·0% 표준어를 가볍게 사투리 결을 살려 다시 썼으며, 사물 존칭 `확인되셨나요?` → `확인하셨나요?`, 번역투 `당신의 편에서` → `곁에서 끝까지 함께`를 고치고 `validate.py` 규칙 12를 추가했습니다. v1.3.2는 문서·감사·검수 시트 정비 릴리즈로, README를 퀵스타트 중심으로 다이어트하고 v0.1.0~v1.3.1 패치노트를 `CHANGELOG.md`로 분리했으며, `eval/archive/QUALITY_AUDIT_v1.3.2.md` 감사 리포트(`email` 313건 중 204건 인사·맺음말 둘 다 없음 · `style_shift` 998/1,040 96.0% · 텍스트 단위 `polite_warm` 1,075 vs `casual_blunt` 307)와 핵심 말투 10종×3건 인간 검수 시트 `eval/human_golden_quick30.csv`·`.md`를 추가했습니다(데이터 10,866건·39개 파일·전부 `synthetic_edited` 유지, `human` 0건).
v1.4.0은 v1.3.2 감사 리포트(`eval/archive/QUALITY_AUDIT_v1.3.2.md`) 기반 품질 개선 릴리즈로, 격식 6말투 이메일 224건 전부에 상황·관계에 맞는 인사·맺음말을 정비했습니다(둘 다 없음 137→0건 · 한쪽만 80→0건 · 격식 이메일 224/224 `both`). `style_shift`를 "대화 안 턴 `style`이 2종 이상이면 `true`"로 정의를 통일해 불일치 13대화를 바로잡았고(1,011/1,040, 97.2%), 비격식 메신저 발화 10건은 `chat`, 전화 문의 상황 8건은 `spoken`으로 `channel`을 정리했습니다(`email` 313→295건).
LLM·챗봇·창작 도구가 번역투 없는 자연스러운 한국어 말투를 학습하거나 Few-shot으로 참고할 수 있도록 만들었습니다.

v1.4.1은 v1.4.0 심층 감사에서 확인된 결함 1~4번을 일괄 정비한 릴리즈입니다. `spoken` 채널에 메신저 자모(`ㅋㅋ/ㅎㅎ/ㅠㅠ/ㅜㅜ`, lone `ㅠ`·`ㅇㅋ` 포함 196레코드)가 있던 발화를 정리해 Track F 등 메시지 상황 68건은 `chat`으로 통일하고 196레코드는 레코드별 구두 표현(웃음·숨·감탄·자연스러운 종결)으로 재작성했으며(`validate.py` 규칙 14), Track F `situation` 명사 중복 39건을 재작성하고 45건을 `chat`으로 통일했습니다. `situation`↔`channel` 불일치 47건(메일 16→`email` · 전화 31→`spoken`)을 정리하고, `avoid_examples` 상위 5개 끝맺음(597/301/299/279/276→117/102/102/106/105)과 120건 초과 14개 프레임을 120건 이하로 분산했습니다(고유 20,189종 · 최대 121회).

v1.4.2는 v1.4.1 이후 남아 있던 어색한 구어·채널·누수 결함을 레코드 단위로 다듬은 릴리즈입니다. `spoken` 발화에 남아 있던 쉼표 웃음 꼬리(`, 하하.`·`, 후후.`·`, 호호.`·`, 히히.`·`, 허허.`) 113건(단일 87 + 멀티턴 26턴)을 문맥에 맞게 다시 써 0건으로 정리하고, 잔여 `situation`↔`channel` 불일치 38건(단톡방·채팅 14→`chat` · 엘리베이터·전화·식당 대면 24→`spoken`)을 바로잡았으며, 비격식 `email` 4건(`g0282`·`g0598`·`s0127_senior_blunt`·`s0138_senior_blunt`)을 메일 문맥에 맞게 고쳤습니다. `train`↔`eval_unseen` 템플릿 준중복 23쌍은 실제 상황 디테일이 담긴 표현으로 재작성해 누수 임계치(0.92) 이상 쌍이 30→7쌍(의도된 병렬 변이 7, 최고 유사도 0.9863→0.9630)이 되었습니다.

v1.4.3은 v1.4.2 감사에서 남은 스타일 첫 단어 쏠림·`avoid_examples` 끝말 쏠림·잔여 `spoken` 웃음/물결표를 정비한 릴리즈입니다. `sports_caster` `자,`(216→`아,` 20) · `casual_shy` `저기…`(213→57)와 끝말 `?…`/`요…`(194→38) · `parttime_clerk` `아,`(121→10) · `elder_grandma` `아이고,`(118→30) · `boss_oldschool` `거,`(98→9)로 첫 단어를 분산하고, `avoid_examples` 14자 끝말 프레임을 전역 ≤60건·파일 내 ≤10건으로 낮췄으며(최대 121→60), `spoken` 웃음 꼬리 7건·물결표 27건을 정리했습니다. 자세한 내용은 `CHANGELOG.md` · `eval/archive/QUALITY_AUDIT_v1.4.3.md`.

v1.4.4는 작은 정리 2건과 Hugging Face 패키징을 담은 릴리즈입니다. 방언 `dialect_*` 레코드 중 `region`이 빠져 있던 13건(`adversarial` 10 · `long_horizon` 3)을 기존 권역 값으로 채워 누락 0건으로 맞췄고, `formal_deferential` 끝맺음 `'탁드립니다.'` 쏠림은 117/341(34.3%)에서 45/341(13.2%)로 낮췄으며(72발화의 끝 문장만 문맥에 맞게 다양화), HF 업로더 한도에 막혀 빠져 있던 `dpo_train_balanced.jsonl`은 줄 경계 무손실 3분할(`dpo_train_balanced.part1~3.jsonl`, 합산 SHA256 일치)로 올렸습니다. 자세한 내용은 `CHANGELOG.md` · `eval/archive/QUALITY_AUDIT_v1.4.4.md`.

v1.5.0은 **최초 36개 전 스타일 108건 사람 검수 골든셋**을 담은 릴리즈입니다. 김재현님(`human_kimjaehyeon`)이 36개 말투 × 3건 = 108건을 직접 검수해 원문 통과 94건 + 직접 수정 14건을 확정했고, 108건 전부를 `provenance: "human"`·`reviewed_by_native: true`로 승격했습니다(`human: 108 / synthetic_edited: 10,758`). 레코드 10,866건·JSONL 39개·캐릭터 시트 100종은 그대로이며, SFT·DPO·HF(`dpo_train_balanced.part1~3.jsonl` 포함)·게임 프롬프트를 다시 빌드했습니다. 자세한 내용은 `CHANGELOG.md` · `eval/QUALITY_AUDIT_v1.5.0.md`.

v1.5.4는 **Cycle 3 감사 릴리즈**입니다: ① 경험 주체 역전 일반화 탐지기(`scripts/audit_v1_5_4.py`)로 rewrite 5,000 + generative 4,600 전수 스캔 → rewrite 11건·generative 44건·Track F 1건(`text`/`response` 56건) + `p0026` 그룹 `base_text` 18건 교정, ② `avoid_examples` 0.9+ 유사 766쌍 진단 → 저품질 10건 교체·머리말 2,448건 분산 → 750쌍(20,476/20,476 고유 유지), DPO `rejected` 첫 어절 top-1 `저는` 3.04% → `오늘` 1.87%, 시트 위반 hard-negative 4종 비문(`있어습니다`·`주세해라`·`자네녁` 등)을 문법 성립형으로 재생성, ③ Track C 3,312턴 전수 감사(m0088 고객↔상담원 대사 교차 · m0935 방향 교정)·Track F 재판독(adv0090 스타일 보강). 레코드 10,866건·JSONL 39개·시트 100종·`human: 108 / synthetic_edited: 10,758` 그대로, human 108건 `text` 무수정입니다. `dpo_train_balanced.jsonl` SHA256은 `db2c5264…`(3분할 8,096/7,978/7,620행 MATCH: True), 누수 0.92 이상 7쌍 유지(최고 0.9630 · char3/char4/word3/word4 92.20/80.35/22.04/11.91%).

v1.5.5는 **Cycle 4 감사 릴리즈**입니다: ① 생성형 응대자 화법 잔여 68건/43그룹을 전수 판독해 **150건**(`migrate_v1_5_5.py::GEN_TEXT_FIX`, human `g3943` 1건 포함)을 화자 입장으로 교정 → 정제 탐지기 `scripts/audit_v1_5_5.py` 기준 **0건/0그룹**, ② DPO `ending_mismatch` `max_sentence_chars` 초과 **319→0** · `modern_slang` 감탄구 접두 · `taboo_word` 슬롯 보호 · `avoid_examples` 0.9+ 반복 가족 **750→280쌍**(deul 356→126) → `rejected` 첫 글자 `주` 4.48%→**1.58%**(top-1 `이` 3.07%) · 첫 어절 top-1 1.61%, ③ Track C 1,040대화/3,312턴 전수 — 턴 시작어 3회 이상 반복 2대화(`m0952`·`m0660`) 교정 → 0, Track F `out_of_world`·`persona_break` 40건 재판독(변경 0). 레코드 10,866건·JSONL 39개·시트 100종·`human: 108 / synthetic_edited: 10,758` 그대로(human `g3943` 1건 `text` 교정·검수 시트·골든 `hg047` 동기화), `dpo_train_balanced.jsonl` SHA256 `560a99e5…`(3분할 8,087/7,970/7,637행 MATCH: True), 누수 0.92 이상 7쌍 유지(최고 0.9630 · char3/char4/word3/word4 92.22/80.45/22.26/11.99%).

v1.5.6은 **Cycle 5 감사 릴리즈**입니다: ① 직업 페르소나 템플릿 누수 **45건**(`taxi_driver` 34 · `market_merchant` 10 · `parttime_clerk` 1, human `p0120_taxi_driver` 포함)을 전수 교정 → `scripts/audit_v1_5_6.py` 직업 템플릿 누수 스캔 **0건**, ② DPO `taboo_word` 고정 fallback(`요즘 {금기어} 얘기가 많다.` 155 · `과인이 이리 말하노라.` 153 · `그렇게 하오/하거라.` 39) → **0 · 0 · 7**쌍(문맥 문장 변형), `modern_slang` 명사 fallback 158→**6**, `wrong_addressing` 호칭 이중 접두 4→**0**, ③ `avoid_examples` 0.9+ **280→90쌍**(deul 42 · jinhaeng 27 · dangsin 6 · other 15, 20,476/20,476 고유 유지)·첫 토큰 2,295항목 분산 → `avoid` 첫 글자 top-1 `친` 3.85%→**3.41%**, 첫 어절 top-1 `지금` 1.83%→**1.52%**, DPO `rejected` 고유 첫 어절 2,204→**2,377**. 레코드 10,866건·JSONL 39개·시트 100종·`human: 108 / synthetic_edited: 10,758` 그대로(human `p0120` 1건 `text` 교정·검수 시트·골든 `hg100` 동기화), `dpo_train_balanced.jsonl` SHA256 `f5106a20…`(3분할 8,075/7,961/7,658행 MATCH: True), 누수 0.92 이상 7쌍 유지(최고 0.9630 · char3/char4/word3/word4 92.22/80.48/22.31/12.03%).

v1.6.1은 **데이터 무변경 쇼케이스 · 스킬 번들 릴리즈**입니다: 36개 말투 Before → After 쇼케이스(GIF · 갤러리 PNG · `docs/SHOWCASE.md`)와 100개 캐릭터 시트를 Claude · ChatGPT · Cursor에 바로 얹는 원클릭 스킬 ZIP(`ko-maltu-db-skills-v1.6.1.zip`, 100장 프롬프트 카드 + 36말투 규칙 + `index.json`). 레코드 10,866건·JSONL 39개·시트 100종·`human: 108 / synthetic_edited: 10,758`·SFT/DPO/HF 무변경입니다.

v1.6.0은 **Cycle 9 감사 릴리즈**입니다: ① DPO `rejected` 첫 글자 top-1 **`어` 574(2.42%)→`저` 424(1.79%)** · 첫 어절 top-1 **`내일` 220(0.93%)→`제가` 184(0.78%)** — `_HEAVY_FIRST_CHARS` +{어,주,다,내,우} · `_ENDING_PREPEND_EXTRAS_160`(고유 첫 글자 425→**438** · 고유 첫 어절 2,506→**2,552**), ② `taboo_word` **상황 인지 fallback 697(35.6%)→1,396쌍(71.2%)** — 장면 지점 2/5→**4/5** · 15장면 문장 252→**619종**(장면별 31~58종) · fallback 문장 761→**1,130종** · 최대 반복 13→**6** · 적격 시트 78/78 · `마법`·`드래곤` 풀 123→**135종** · `과인` 44+30종, ③ `avoid_examples` 첫 어절 top-1 **`약속` 163(0.80%)→`업무` 127(0.62%)** · 첫 글자 top-1 **`지`·`회` 342(1.67%)→`이` 279(1.36%)** · 고유 첫 어절 2,176→**2,232** · 고유 첫 글자 409→**421**(+12) · `OPENING_RULES_160` 54규칙, ④ `avoid_examples` 20,476/20,476 고유 · 0.9+ 3쌍(최고 0.987) · 14자 끝말 최대 36 유지 · 레코드 10,866건·JSONL 39개·시트 100종·`human: 108 / synthetic_edited: 10,758` 그대로 · SFT/DPO/HF 재빌드(SHA256 `f4a5effb…`).
v1.5.9은 **Cycle 8 감사 릴리즈**입니다: ① 14자 끝말 전역 상한 **50→40 여유(실측 최대 36)** — 40 초과 126종(변주 없던 41종에 `EXTRA_TAIL_VARIANTS_159` 214변주 추가)을 재분산, 45 이상 14종→0, 끝말 4,985→**5,195종**, 파일 내 10 유지, `avoid_examples` 20,476/20,476 고유·0.9+ 3쌍 유지(최고 0.987), ② `avoid_examples` 첫 어절 top-1 `그` 230(1.12%)→**`약속` 163(0.80%)** · 첫 글자 top-1 `배` 444(2.17%)→**`지`·`회` 342(1.67%)** · 고유 첫 어절 2,134→**2,176**(`OPENING_RULES_159` 129규칙), ③ `taboo_word` **상황 인지 fallback** 15장면×18문장(빵집·카페·세탁소·택배·병원·편의점·시장·회사·식당·운동·학교·사극·판타지·SF·동네; 697쌍·353문장·78/80 train 시트) · fallback 문장 395→**761종** · 최대 반복 15→**13** · `마법`·`드래곤` 풀 93→**123종** + `wrong_addressing` 호명 접두 **`당신` 158→134 · `귀하` 144→103**(18종), ④ DPO 28,605페어(시트 위반 8,581 = 30.00%) · `dpo_train_balanced.jsonl` SHA256 `9fa81ad2…`(36,876,015 B · 3분할 8,070/7,957/7,667행) · 누수 7쌍(최고 0.9630)·containment 92.22/80.48/22.31/12.03% 유지.
v1.5.8은 **Cycle 7 감사 릴리즈**입니다: ① DPO `rejected` 첫 어절 top-1 `안녕하세요,` 380(1.60%)→**`내일` 220(0.93%)** · 첫 글자 top-1 `그` 648(2.73%)→**`어` 574(2.42%)** · 고유 첫 어절 2,397→**2,419** · 고유 첫 글자 **423** (`_HEAVY_FIRST_CHARS`에 `안`·`그` 편입 → `ending_mismatch` 앞 배치 323→484 · `modern_slang` 접두 738→873 · `taboo_word` 첫 글자 다른 쌍 419→584), ② `taboo_word` 문맥 fallback 문장 **99→395종** · 최대 반복 **79→15** · `과인이 이리 말하노라.` **1→0쌍**, ③ `avoid_examples` 0.9+ **26→3쌍**(v1.2.1 고정 `g4003`·`g4005` + AI 회귀 보존 `g4597`, 23쌍 교체 · 20,476/20,476 고유 유지 · 최고 0.987) · 14자 끝말 전역 최대 반복 **60→50**(98종 변주 · 파일 내 10 유지). 레코드 10,866건·JSONL 39개·시트 100종·`human: 108 / synthetic_edited: 10,758` 그대로(human 108건 `text` 무수정), `dpo_train_balanced.jsonl` SHA256 `34bf0dd6…`(3분할 8,073/7,959/7,662행 MATCH: True), 누수 0.92 이상 7쌍 유지(최고 0.9630 · char3/char4/word3/word4 92.22/80.48/22.31/12.03%).

v1.5.7은 **Cycle 6 감사 릴리즈**입니다: ① `avoid_examples` 0.9+ 유사 **90→26쌍**(deul 11 · jinhaeng 9 · other 6, 63쌍 교체, 20,476/20,476 고유 유지 · `g4003`·`g4005` 유지 · 최고 0.987)과 선두 어절·첫 글자 분산 (`다음` 311→99 · `해당` 246→74 · `배달` 244→171, `이/아/오` 시작 첫 글자 자연 변주 816항목 + 담화 표지 187항목 → `avoid` 첫 글자 top-1 `이` 3.41%→**`배` 2.18%**, 첫 어절 top-1 `다음` 1.52%→**`그` 1.12%**, 고유 첫 어절 2,090→**2,138**), ② DPO `taboo_word` 의미군 호환 슬롯화 — **명사 치환 1,764→43쌍**(호환 슬롯: 사물 42 · 금전 1) · 문맥 fallback **705→1,998쌍** · 비호환 의미군 치환 0 · `그렇게 하오/하거라.` **7→0쌍**, ③ DPO `rejected` 첫 글자 `이` 쏠림 회복 — `이` 1,022(4.31%)→**`그` 648(2.73%)** · 고유 첫 글자 411→**423** · 고유 첫 어절 2,377→**2,397**. 레코드 10,866건·JSONL 39개·시트 100종·`human: 108 / synthetic_edited: 10,758` 그대로(human 108건 `text` 무수정), `dpo_train_balanced.jsonl` SHA256 `00546e02…`(3분할 8,072/7,958/7,664행 MATCH: True), 누수 0.92 이상 7쌍 유지(최고 0.9630 · char3/char4/word3/word4 92.22/80.48/22.31/12.03%).

v1.5.2는 v1.5.1 스캔에서 잔여로 남은 **역할 반전·질문 이탈 95건을 전수 정밀 교정**하고 **재발 방지 자동 회귀 규칙 4종**을 `tests/test_v1_5_2.py`에 고정한 릴리즈입니다. `protest_vs_apology` 3건(`g3117`·`g3119`·`g3155`), 상황은 고객 시점인데 대사만 응대자 말투로 뒤집힌 seed `customer_support` 75건, `ask_vs_offer` 1건(`p0067_elder_grandpa`), 질문에 답하지 않고 조언·판매 권유로 새던 rewrite 9건, 비상담 상황의 generative `customer_support` 응대체 7건을 화자 입장으로 바로잡았습니다(human 1건 `s0083_customer_support` 사유 기록·골든 `hg022` 동기화). 레코드 10,866건·JSONL 39개·캐릭터 시트 100종·`human: 108 / synthetic_edited: 10,758`은 그대로이며 SFT·DPO·HF·게임 프롬프트를 재빌드했습니다(`dpo_train_balanced` SHA256 `5c8baa49…`). 자세한 내용은 `CHANGELOG.md` · `eval/QUALITY_AUDIT_v1.5.2.md`.

> GitHub 저장소: [haideloong-cyber/ko-maltu-db](https://github.com/haideloong-cyber/ko-maltu-db) · 버전 `v1.6.1` · 인용 `CITATION.cff`

## 쇼케이스 — 36개 말투 Before → After (v1.6.1)

![36가지 말투 Before → After](https://raw.githubusercontent.com/haideloong-cyber/ko-maltu-db/main/docs/assets/style_before_after_showcase.gif)

사람 검수(human) 108건 골든셋에서 36개 말투 대표 1건씩 원문 그대로: [docs/SHOWCASE.md](https://github.com/haideloong-cyber/ko-maltu-db/blob/main/docs/SHOWCASE.md) · 전체 포스터 [docs/assets/style_gallery_36.png](https://raw.githubusercontent.com/haideloong-cyber/ko-maltu-db/main/docs/assets/style_gallery_36.png)

**100시트 원클릭 스킬 ZIP (Claude · ChatGPT · Cursor)**: [`ko-maltu-db-skills-v1.6.1.zip`](https://github.com/haideloong-cyber/ko-maltu-db/releases/download/v1.6.1/ko-maltu-db-skills-v1.6.1.zip) — 캐릭터 시트 100종 프롬프트 카드 + 36말투 규칙 + `index.json`(100시트 × 36말투).

## 데이터 요약

| 트랙 | config | 파일 | 건수 |
| --- | --- | --- | ---: |
| A · 리라이트 (`rewrite`) | `default` | `ko_maltu_db.jsonl` (원본 `data/seed/` 9 + `data/personas/` 6) | **5,000건** · 299개 상황 |
| B · 순수 생성형 (`generative`) | `generative` | `native_ko_v1.jsonl` | **4,600건** · 36종 말투 · 16개 도메인 (v0.8.0 `native_ko_rare_v8` +200건 · v0.9.0 3종 샤드 +400건 포함) |
| C · 멀티턴 (`multiturn`) | `multiturn` | `conversations_v1.jsonl` | **1,040대화 / 3,312턴** (2~4턴, v0.8.0 `conversations_rare_v8` +40대화 포함) |
| D · 긴 호흡 (`long_horizon`, v1.1.0) | (GitHub `data/multiturn/long_horizon_v11.jsonl`) | `long_horizon_v11.jsonl` | **26대화 / 240턴** (8~12턴, `affection`·`stage`·`tension` 추적) |
| E · 감정 변주 (`emotion_matrix`, v1.1.0) | (GitHub `data/emotion_matrix/emotion_matrix_v11.jsonl`) | `emotion_matrix_v11.jsonl` | **100건** (20개 (style, intent) 그룹 × 5감정) |
| F · 거친 입력 방어 (`adversarial`, v1.1.0) | (GitHub `data/adversarial/noise_oof_defense_v11.jsonl`) | `noise_oof_defense_v11.jsonl` | **100건** (20시트 × 5공격 유형) |
| **합계** | | 데이터 JSONL 39개 + 시트 2개 | **10,866건** (+ 시트 100종) |
| 캐릭터 시트 (`character_sheets_train` / `character_sheets_eval_unseen`) | `character_sheets_*` | `virtual_sheets_train.jsonl`(80종) · `virtual_sheets_eval_unseen.jsonl`(20종) | **100종** (80 train / 20 eval_unseen) |

- 도메인(`domain`) 16종 · 말투(`style`) 36종 공통
- 멀티턴 `style_shift`: 1,011/1,040 (97.2%) · `tension` 4단계(`low`/`mid`/`high`/`explosive`)
- 모든 레코드는 JSONL 원문이며, 리라이트 병합본 `ko_maltu_db.jsonl`은 5,000건입니다. `native_ko_v1.jsonl`은 트랙 B 샤드(`native_ko_v1` + `batch1`~`9` + `rare_v8` + `short_reactions_v9` + `placeholder_josa_v9` + `in_character_refusal_v9`, 4,600건)를, `conversations_v1.jsonl`은 트랙 C 샤드(`conversations_v1` + `batch1`~`5` + `rare_v8`, 1,040대화)를 병합한 것입니다.
- `configs`의 `default`는 리라이트 병합본, `generative`·`multiturn`은 각 트랙 병합본, `character_sheets_train`·`character_sheets_eval_unseen`은 v0.7.0 캐릭터 시트입니다.

### Hugging Face `configs` 16종 (v1.2.0)

> v1.1.0 신규 3트랙(`long_horizon_v11`·`emotion_matrix_v11`·`noise_oof_defense_v11`, 226건)까지 포함한 **16개 `configs`**가 현재 Hugging Face 저장소 루트에 실제로 올라가 있는 JSONL 16개와 1:1입니다(v1.2.0 카드 갱신). v1.4.4에서 추가한 `dpo_train_balanced.part1~3.jsonl`은 `dpo_train_balanced.jsonl`을 병합해 쓰는 분할 조각이라 `configs`에는 넣지 않았습니다.

Hugging Face 저장소 루트에 실제로 올라가 있는 JSONL 파일과 1:1로 맞춘 `configs`입니다. `load_dataset("haideloong-cyber/ko-maltu-db")`는 첫 번째 `default` config(`ko_maltu_db.jsonl`, `train`)로 모호함 없이 로드됩니다.

| config_name | 파일 | split | 행 수(대략) | 내용 |
| --- | --- | --- | ---: | --- |
| `default` | `ko_maltu_db.jsonl` | `train` | 5,000 | 트랙 A 리라이트 병합본 |
| `generative` | `native_ko_v1.jsonl` | `train` | 4,600 | 트랙 B 생성형 병합본 |
| `multiturn` | `conversations_v1.jsonl` | `train` | 1,040 | 트랙 C 멀티턴 대화 병합본 |
| `long_horizon_v11` | `long_horizon_v11.jsonl` | `train` | 26 | 트랙 D 긴 호흡 8~12턴 시나리오 (240턴) |
| `emotion_matrix_v11` | `emotion_matrix_v11.jsonl` | `train` | 100 | 트랙 E 감정 변주 매트릭스 (20그룹 × 5감정) |
| `noise_oof_defense_v11` | `noise_oof_defense_v11.jsonl` | `train` | 100 | 트랙 F 거친 입력 방어 (20시트 × 5공격 유형) |
| `character_sheets_train` | `virtual_sheets_train.jsonl` | `train` | 80 | 캐릭터 시트 train |
| `character_sheets_eval_unseen` | `virtual_sheets_eval_unseen.jsonl` | `eval_unseen` | 20 | 캐릭터 시트 eval_unseen |
| `sft_openai` | `sft_openai.jsonl` | `train` | 10,640 | SFT(OpenAI messages) |
| `sft_sharegpt` | `sft_sharegpt.jsonl` | `train` | 10,640 | SFT(ShareGPT) |
| `sft_sheet_train_openai` | `sft_sheet_train_openai.jsonl` | `train` | 8,802 | 시트 주입 SFT train |
| `sft_sheet_eval_unseen_openai` | `sft_sheet_eval_unseen_openai.jsonl` | `eval_unseen` | 1,838 | 시트 주입 SFT eval_unseen |
| `dpo_stage1_translationese` | `dpo_stage1_translationese.jsonl` | `train` | 16,586 | DPO 1단계(번역투 반례) |
| `dpo_stage2_sheet_compliance` | `dpo_stage2_sheet_compliance.jsonl` | `train` | 7,108 | DPO 2단계(시트 위반 반례) |
| `dpo_eval_unseen_balanced` | `dpo_eval_unseen_balanced.jsonl` | `eval_unseen` | 4,911 | DPO eval_unseen 균형 |
| `unseen_60_rubric` | `unseen_60_rubric.jsonl` | `eval` | 60 | 2계층 블라인드 평가 60문항 |

```python
from datasets import load_dataset

ds = load_dataset("haideloong-cyber/ko-maltu-db")                                # default · ko_maltu_db.jsonl (train)
gen = load_dataset("haideloong-cyber/ko-maltu-db", "generative")               # native_ko_v1.jsonl (train)
sft = load_dataset("haideloong-cyber/ko-maltu-db", "sft_openai")               # sft_openai.jsonl (train)
rub = load_dataset("haideloong-cyber/ko-maltu-db", "unseen_60_rubric")          # unseen_60_rubric.jsonl (eval)
```

### 인간 검수 골든 시트 (v1.0.1)

- `eval/human_golden_candidates_styles_108.csv` · `.md` — 36개 말투 × 3건 = **108건** 검수 시트. v1.5.0에서 108/108 검수 완료(`approved=TRUE`, 원문 통과 94 · 직접 수정 14, `reviewer=human_kimjaehyeon`, `current_provenance=human`)라 108건 전부가 `provenance: "human"`·`reviewed_by_native: true`입니다.
- 자세한 2단계 절차는 저장소의 `eval/HUMAN_GOLDEN_GUIDE.md`를 참고하세요. v1.5.0 시점 `human` 108건(1.0%) / `synthetic_edited` 10,758건(99.0%)이며, 캐릭터 시트 100종은 전부 `synthetic_edited`입니다.
- (v1.2.0) 실제 게임·소설 작성 중 사람이 직접 고친 "AI가 어색하게 쓴 문장 → 고친 문장" 쌍은 `data/human_regression/`에 `schema/human_regression.schema.json` 형식(`provenance: "human"` 고정)으로 추가합니다 — 현재 0건, 절차는 `eval/HUMAN_REGRESSION_GUIDE.md`.
- (v1.2.0) HF `configs`는 `long_horizon_v11`·`emotion_matrix_v11`·`noise_oof_defense_v11`을 포함한 **16종**입니다.
- (v1.3.2 · v1.5.0 검수 완료) 빠른 검수용 `eval/human_golden_quick30.csv`·`.md` — 실전 핵심 말투 10종 × 3건 = **30건**. 전체 108건 시트와 같은 열 구성을 가지며, v1.5.0에서 30/30 `approved=TRUE`(직접 수정 8건) · `current_provenance: human`으로 갱신되었습니다. 감사 리포트는 `eval/archive/QUALITY_AUDIT_v1.4.2.md`·`eval/archive/QUALITY_AUDIT_v1.4.1.md`·`eval/archive/QUALITY_AUDIT_v1.4.0.md`·`eval/archive/QUALITY_AUDIT_v1.3.2.md`, 상세 데이터 레퍼런스는 `docs/DATA_REFERENCE.md`·`docs/TOOLS.md`, 전체 버전 기록은 `CHANGELOG.md`.

### 캐릭터 시트 100종 (v0.7.0 · 80 train / 20 eval_unseen)

| 스플릿 | 파일 | 시트 | 내용 |
| --- | --- | ---: | --- |
| `train` | `virtual_sheets_train.jsonl` | **80종** (`cs001`~`cs080`) | 36종 말투 전부 커버(말투별 2~3종) · 8개 세계관 |
| `eval_unseen` | `virtual_sheets_eval_unseen.jsonl` | **20종** (`cs081`~`cs100`) | 학습 시트와 겹치지 않는 20개 말투·이름·세계관·관계·금기어 조합 |

- 필수 필드: `sheet_id`(`^cs[0-9]{3}$`), `split`(`train`/`eval_unseen`), `name`, `style`(36종), `worldview`(현대 일상·판타지·사극·SF·학원·오피스·시장·골목·레트로), `relationship`, `addressing_rules`(`self_term`/`target_term`/`forbidden_terms`), `personality_traits`, `speech_habits`, `taboo_words`(세계관 금기어 + 현대 슬랭), `allowed_endings`, `forbidden_endings`, `max_sentence_chars`, `sample_line`, `provenance`(v1.0.0 필수, 100종 전부 `synthetic_edited`)
- `scripts/validate.py`가 시트 스키마와 `sample_line`의 `taboo_words`·`forbidden_terms`·`forbidden_endings` 0건 위반, `allowed_endings`/`max_sentence_chars`/호칭 규칙 준수를 검증합니다. 시트는 데이터 10,866건 카운트와 분리해 `sheets 100 (train 80 / eval_unseen 20)`으로 표시합니다.

## 사용법

```python
from datasets import load_dataset

ds = load_dataset("haideloong-cyber/ko-maltu-db")   # 업로드 후 (default config, train split)
print(ds["train"][0])
```

로컬 JSONL을 바로 읽을 때:

```python
from datasets import load_dataset

ds = load_dataset("json", data_files="ko_maltu_db.jsonl")   # 트랙 A 리라이트 5,000건
gen = load_dataset("json", data_files="native_ko_v1.jsonl") # 트랙 B 생성형 4,600건
mt = load_dataset("json", data_files="conversations_v1.jsonl") # 트랙 C 멀티턴 1,040대화
df = ds["train"].to_pandas()   # pandas가 있으면 표로
```

python 표준 라이브러리만으로:

```python
import json
records = [json.loads(line) for line in open("ko_maltu_db.jsonl", encoding="utf-8")]
```

### 말투별 Few-shot 예시로 쓰기

```python
sub = [r for r in records if r["style"] == "casual_friend" and r["domain"] == "schedule"]
for r in sub[:3]:
    print("원문:", r["base_text"])
    print("변환:", r["text"])
    print("피해야 할 표현:", r["avoid_examples"])
```

`avoid_examples`는 해당 레코드에서 피해야 할 기계적 번역투·부자연스러운 표현으로,
Few-shot 프롬프트의 **negative anchor**로 활용할 수 있습니다.

## 필드 (트랙 A · 리라이트)

| 필드 | 타입 | 필수 | 설명 |
| --- | --- | --- | --- |
| `id` | string | ✅ | `{group_id}_{style}` 형식의 고유 ID |
| `group_id` | string | ✅ | 병렬 상황 그룹 ID (`s`=일상, `p`=캐릭터·페르소나) |
| `domain` | string | ✅ | 상위 도메인 16종 enum |
| `category` | string | ✅ | 정규화된 세부 카테고리(공백·`·`만 사용) |
| `situation` | string | ✅ | 상황 설명 |
| `channel` | string | ✅ | `spoken` / `chat` / `email` / `comment` |
| `relationship` | string | ✅ | 화자 관계(같은 `group_id` 안에서 페르소나·말투에 따라 달라질 수 있음) |
| `emotion` | string | ✅ | 감정 |
| `style` | string | ✅ | 말투 코드 36종 enum |
| `base_text` | string | ✅ | 중립적인 원문(변환 전) |
| `text` | string | ✅ | 해당 말투로 바꾼 문장(`base_text`와 달라야 함) |
| `avoid_examples` | list\<string\> | ✅ | 피해야 할 표현 1개 이상(중복 금지, 항목당 2자 이상) |
| `persona` | string | 선택 | 화자 역할(페르소나 레코드) |
| `region` | string | 선택 | `standard` / `gyeongsang` / `jeolla` / `chungcheong` / `gangwon` / `jeju` |
| `reviewed_by_native` | bool | 선택 | 방언·캐릭터 말투의 원어민·구사자 검수 여부(없으면 미검수 기록 없음) |
| `source` | string | ✅ | `original_seed` / `community_pr` / `llm_draft_human_reviewed` |
| `verified` | bool | ✅ | 기여자 자가 검수(검수 기준 대조) 완료 여부 |
| `provenance` | string | ✅(v1.0.0) | `human` / `synthetic_edited` / `synthetic_raw` — 현재 `human` 108(36개 전 스타일 × 3건) · `synthetic_edited` 10,758 |

## 필드 (트랙 B · 순수 생성형)

| 필드 | 타입 | 필수 | 설명 |
| --- | --- | --- | --- |
| `id` | string | ✅ | `g0001_casual_friend` 형식 (`^g[0-9]{4}_[a-z0-9_]+$`) |
| `record_type` | string | ✅ | `"generative"` |
| `domain` / `category` | string | ✅ | 16종 도메인 enum, 정규화된 카테고리 |
| `situation` | string | ✅ | 상황 설명 |
| `intent` | string | ✅ | 화자가 이루려는 의도 |
| `channel` | string | ✅ | `spoken` / `chat` / `email` |
| `relationship` / `emotion` | string | ✅ | 화자 관계, 감정 |
| `tension` | string | ✅ | `low` / `mid` / `high` / `explosive` |
| `style` | string | ✅ | 말투 코드 36종 enum |
| `text` | string | ✅ | 번역투 없는 한국어 원어민 대사 |
| `features` | list\<string\> | ✅ | 드러난 한국어 구어 특징 1~4개 |
| `avoid_examples` | list\<string\> | ✅ | 피해야 할 번역투·부자연스러운 표현 1개 이상 |
| `persona` / `region` / `reviewed_by_native` | — | 선택 | 화자 역할, 권역, 원어민 검수 여부 |
| `source` | string | ✅ | `"original_seed"` |
| `verified` | bool | ✅ | `true` |
| `provenance` | string | ✅(v1.0.0) | `human` / `synthetic_edited` / `synthetic_raw` — 현재 `human` 108(36개 전 스타일 × 3건) · `synthetic_edited` 10,758 |

## 필드 (트랙 C · 멀티턴)

| 필드 | 타입 | 필수 | 설명 |
| --- | --- | --- | --- |
| `id` | string | ✅ | `m0001`~`m1040` (`^m[0-9]{4}$`) |
| `record_type` | string | ✅ | `"multiturn"` |
| `domain` / `category` | string | ✅ | 16종 도메인 enum, 정규화된 카테고리 |
| `situation` | string | ✅ | 대화 상황 설명 |
| `channel` | string | ✅ | `spoken` / `chat` / `email` |
| `participants` | list\<string\> | ✅ | 발화자 A·B의 역할명 2개 |
| `style_shift` | bool | ✅ | 대화 안 턴 `style`이 2종 이상이면 `true`, 모든 턴이 같은 `style`이면 `false`(화자별 말투 차이 포함) |
| `turns` | list\<object\> | ✅ | 2~4턴. 각 턴: `turn`(1부터 연속), `speaker`(`A`/`B` 교대), `style`, `emotion`, `tension`, `text` |
| `avoid_examples` | list\<string\> | ✅ | 대화에서 피해야 할 번역투/어미 깨짐 예시 1개 이상 |
| `source` / `verified` | string / bool | ✅ | `"original_seed"` / `true` |
| `provenance` | string | ✅(v1.0.0) | `human` / `synthetic_edited` / `synthetic_raw` — 현재 `human` 108(36개 전 스타일 × 3건) · `synthetic_edited` 10,758 |

## SFT 변환 (`scripts/export_sft.py`)

```bash
# GitHub 저장소에서 실행 (표준 라이브러리만 필요)
python3 scripts/export_sft.py --format openai   --out dist/sft_openai.jsonl
python3 scripts/export_sft.py --format sharegpt --out dist/sft_sharegpt.jsonl
```

- 트랙 A는 `situation`·관계·감정·말투·`base_text` → `text`, 트랙 B는 `situation`·`intent`·관계·감정·`tension`·말투 → `text`, 트랙 C는 대화 전체를 `user`(A)/`assistant`(B) 메시지로 변환합니다.
- 전체 3트랙 변환 시 10,640 샘플(리라이트 5,000 + 생성형 4,600 + 멀티턴 1,040)입니다.
- **v0.7.0 시트 주입 (`--with-sheet`)**: `python3 scripts/export_sft.py --format openai --with-sheet --sheet-split train --out dist/sft_sheet_train_openai.jsonl` (8,802 샘플) · `--sheet-split eval_unseen` (1,838 샘플) · `--sheet-format text|json`. `system` 자리에 레코드의 `style`과 같은 말투의 캐릭터 시트를 고정 주입합니다.

## DPO 변환 (`scripts/export_dpo.py`, v0.9.0 갱신)

```bash
python3 scripts/export_dpo.py --stage all
# dist/dpo_stage1_translationese.jsonl (train 16,586 · 번역투 avoid_example 전용)
# dist/dpo_stage2_sheet_compliance.jsonl (train 7,108 · 시트 위반 4종 전용)
# dist/dpo_train_balanced.jsonl (23,694) + dist/dpo_eval_unseen_balanced.jsonl (4,911) = 28,605 페어
python3 scripts/export_dpo.py   # 기본(balanced): dist/dpo_train_balanced.jsonl + dist/dpo_eval_unseen_balanced.jsonl
```

- 레코드 형식: `{"prompt","chosen","rejected","rejection_type","sheet_id","split"}`
- `rejection_type`: `avoid_example` 20,024(10,640건의 모든 `avoid_examples`) · `wrong_addressing` 1,448 · `taboo_word` 2,480 · `modern_slang` 2,481 · `ending_mismatch` 2,172 (v1.6.0 기준 · train 16,586/1,191/2,053/2,054/1,810 · eval_unseen 3,438/257/427/427/362)
- **리밸런싱**: 시트 규칙 위반 반례가 전체의 **30.00%**(train 30.00% · eval_unseen 30.00%)가 되도록 시트 `sample_line` 400쌍 + 실제 레코드 기반 8,181쌍(총 8,581쌍)을 결정적으로 선별합니다. stage1 + stage2 = train_balanced입니다.
- `--stage 1|2|balanced|all`(기본 `balanced`), `--sheet-split train|eval_unseen|all`, `--sheet-format text|json`, `--target-share`(기본 0.30), `--out PATH` 지원
- **Hugging Face 분할 파일 (v1.4.4 도입 · v1.6.0 갱신)**: 웹 업로더 한도로 35.0 MiB `dpo_train_balanced.jsonl`(23,694페어)은 루트에 단일 파일로 올리지 않고, 줄 경계에서 무손실 3분할한 `dpo_train_balanced.part1.jsonl`(8,068행 · 12.00 MiB) · `part2.jsonl`(7,956행 · 12.00 MiB) · `part3.jsonl`(7,670행 · 11.18 MiB)로 올려 둡니다. 내려받은 뒤 `cat dpo_train_balanced.part*.jsonl > dpo_train_balanced.jsonl` 한 줄로 합치면 원본 `dist/dpo_train_balanced.jsonl`과 바이트 단위로 같습니다(합산 SHA256 `f4a5effbf3ccfdec704caec9ae7144962d84d7afb2af062ee5364f8b3fe2e291`).

## 누수 감사 & 60건 블라인드 평가 (v0.8.0~v0.9.0)

```bash
python3 scripts/audit_leakage.py --json audit_report.json
python3 scripts/audit_leakage.py --threshold 0.95   # 기준 초과 시 경고 + exit code 2
```

- `scripts/audit_leakage.py`: 시트 80/20과 SFT train/eval_unseen(`sample_line` + 배정 `chosen` 재구성 또는 `--sft-train/--sft-eval`) 간 완전 일치 중복·문자/어절 3·4-gram 겹침률·최고 유사도 Top-5를 감사합니다.
- 기본 임계치 **0.92**: 시트 80/20은 0쌍(최고 0.8512), SFT 재구성(train 8,882 / eval 1,858)은 완전 중복 0건·최고 **0.9630**·임계치 이상 **7쌍**(v1.6.0 유지, 0.90 기준 18쌍 · char3/char4/word3/word4 92.22/80.48/22.31/12.03%)(전부 의도된 동일 상황 병렬 말투 변이 7 · 문장부호만 다른 문장 0 · 미세 어휘·조사 변형 준중복 0 — v1.4.2에서 템플릿 준중복 23쌍을 실제 상황 디테일로 재작성해 30→7쌍). 전체 목록·분류는 `eval/LEAKAGE_REPORT.md`·`eval/leakage_report_v1.json`에 공개합니다.

## 시각화 차트 4종 (`docs/assets/`, 순수 SVG · v1.6.1)

![36개 말투 분포](https://raw.githubusercontent.com/haideloong-cyber/ko-maltu-db/main/docs/assets/style_distribution.svg)

![트랙 × 채널 매트릭스](https://raw.githubusercontent.com/haideloong-cyber/ko-maltu-db/main/docs/assets/channel_track_matrix.svg)

![provenance 구성](docs/assets/provenance_coverage.svg)

![v1.3.2 → v1.6.1 품질 추이](https://raw.githubusercontent.com/haideloong-cyber/ko-maltu-db/main/docs/assets/quality_trajectory.svg)

`scripts/generate_charts.py`(표준 라이브러리만, `--check` 지원)로 생성합니다. 같은 파일이 GitHub 저장소 `docs/assets/`에도 있습니다.

## v1.6.0 Cycle 9 감사 — DPO rejected 첫 글자/첫 어절 분산 · taboo_word 상황 인지 fallback 71.2%(문장 619종) · avoid 잔여 고정 접두·첫 글자 분산

- **DPO `rejected` 첫 글자/첫 어절 분산**: 첫 글자 top-1 **`어` 574(2.42%)→`저` 424(1.79%)** · 첫 어절 top-1 **`내일` 220(0.93%)→`제가` 184(0.78%)** · 고유 첫 글자 425→**438** · 고유 첫 어절 2,506→**2,552**. `_HEAVY_FIRST_CHARS` = `{이,오,아,안,그}`→**`{이,오,아,안,그,어,주,다,내,우}`** · `_ENDING_PREPEND_EXTRAS_160`(prepend 문장 `한 번 더`·`제가`·`내용을`·`꼭`·`재차` 변형) · `ending_mismatch` prepend 484→**693** · `modern_slang` 접두 873→**1,081** · `taboo_word` 첫 글자 다른 쌍 583→**821** · `wrong_addressing` 호명 접두 466→**607**(18종, `당신` 166 · `귀하` 127).
- **taboo_word 상황 인지 fallback 확대**: 장면 지점 해시 2/5→**4/5** · 15장면 문장 18→**31~58종(619종)** · `마법`·`드래곤` 풀 123→**135종** · `과인` 접미 44·접두 30종 · 상황 인지 **1,396쌍(71.2%)/807문장/78 of 78 적격 시트**(시장 206 · 판타지 176 · 회사 174 · SF 142 · 학교 127 · 동네 112 · 사극 105 · 운동 94 · 식당 83 · 세탁소 43 · 편의점 41 · 카페 40 · 빵집 38 · 택배 15) · fallback 문장 761→**1,130종** · 최대 반복 13→**6**.
- **avoid_examples 잔여 고정 접두·첫 글자 분산**: 첫 어절 top-1 **`약속` 163(0.80%)→`업무` 127(0.62%)**(상위 `문의하신` 108 · `팀` 108 · `금일` 108 · `혹시` 107) · 첫 글자 top-1 **`지`·`회` 342(1.67%)→`이` 279(1.36%)**(`저` 275 · `아` 273 · `예` 262 · `가` 261) · 고유 첫 어절 2,176→**2,232** · 고유 첫 글자 409→**421**(신규 12자) · `OPENING_RULES_160` 54규칙. `avoid_examples` 20,476/20,476 고유 · 0.9+ 3쌍(최고 0.987) · 14자 끝말 최대 36(끝말 5,196종) 유지.
- **검증**: 전체 **940개 테스트 PASS** · `validate.py` 하드 오류 0 · `data/SHA256SUMS` 41/41 OK · DPO **28,605페어 · 시트 위반 8,581(30.00%)** · `dpo_train_balanced.jsonl` SHA256 `f4a5effbf3ccfdec704caec9ae7144962d84d7afb2af062ee5364f8b3fe2e291`(36,888,906 B).


## v1.5.9 Cycle 8 감사 — 14자 끝말 상한 40 여유(최대 36) · avoid 첫 어절/첫 글자 분산 · taboo_word 상황 인지 fallback · 호명 다양화

- **14자 끝말 상한 50→40 여유**: 전역 최대 반복 **50→36**(40 초과 0종 · 유지 목표 36 · 45 이상 14종→0 · 끝말 4,985→**5,195종** · 파일 내 10 유지). 126개 끝말을 `migrate_v1_5_9.py`(`TAIL_VARIANTS` 승계 + `EXTRA_TAIL_VARIANTS_159` 42종 214변주)로 재분산. `avoid_examples` 20,476/20,476 고유 · 0.9+ 3쌍(`g4003`·`g4005`·`g4597`, 최고 0.987) 유지.
- **avoid 첫 어절/첫 글자 분산**: 첫 어절 top-1 **`그` 230(1.12%)→`약속` 163(0.80%)**(상위 `감정은` 161 · `우리` 159 · `쉬는` 155 · `병원` 147) · 첫 글자 top-1 **`배` 444(2.17%)→`지`·`회` 342(1.67%)**(`주` 329 · `부` 311 · `중` 296) · 고유 첫 어절 2,134→**2,176** · 고유 첫 글자 409. `그` 230→63 · `새` 185→62 · `배달` 168→5, `배` 444→48 · `시` 392→73 · `그` 388→147 · `내` 384→258 · `새` 369→156.
- **taboo_word 상황 인지 fallback**: `detect_taboo_scene` 15장면 × 18문장(252종)을 해시 2/5 쌍에서 먼저 사용 → 상황 인지 **697쌍/353문장/78시트**(시장 106 · 판타지 95 · SF 80 · 회사 77 · 사극 57 · 학교 55 · 동네 55 · 식당 43 · 운동 38 · 카페 25 · 편의점 22 · 빵집 19 · 세탁소 17 · 택배 8), fallback 문장 395→**761종** · 최대 반복 15→**13** · `마법`·`드래곤` 풀 93→**123종**.
- **wrong_addressing 호명 다양화**: `_pick_wrong_vocative_159` — 호명 접두 466쌍 **`당신` 158→134 · `귀하` 144→103**(고객님 34→56 · 그대 32→39 · 자네 28→33 · 18종) · 전체 `당신` 417→332 · `귀하` 366→258.
- **연동 산출물**: SFT 10,640(시트 주입 8,802/1,838) · DPO 28,605페어 · 시트 위반 8,581(30.00%)(train 16,586 / 1,191 / 2,052 / 2,052 / 1,813) · `dpo_train_balanced.part1~3.jsonl` 합산 SHA256 `9fa81ad2…` 일치(8,070/7,957/7,667행 · 36,876,015 B · MATCH: True) · 시트 위반 4종 `rejected_over_max` 0 · `chosen_over_max` 0 · 위반 미검출 0.

## v1.5.8 Cycle 7 감사 — taboo_word 문맥 fallback 395종 분산 · DPO rejected 첫 어절/첫 글자 회복 · avoid 0.9+ 3쌍 · 14자 끝말 캡 여유(≤50)

- **DPO `rejected` 첫 어절/첫 글자 회복**: `안녕하세요,` 380(1.60%)→**`내일` 220(0.93%)** · `안녕하세요,`로 시작하는 rejected 380→37쌍 · 첫 글자 top-1 `그` 648(2.73%)→**`어` 574(2.42%)** (그 551 · 내 486 · 주 476 · 다 463) · 고유 첫 어절 2,397→**2,419** · 고유 첫 글자 423. `_HEAVY_FIRST_CHARS` `{이,오,아}`→`{이,오,아,안,그}` — `ending_mismatch` 앞 배치 323→484 · `modern_slang` 접두 738→873 · `taboo_word` 첫 글자 다른 쌍 419→584 · `wrong_addressing` 앞 호명 472쌍.
- **`taboo_word` 문맥 fallback 문장 99→395종**: `_TABOO_CLAUSE_TEMPLATES` 마법 8→93 · 드래곤 8→93 · 스마트폰 8→40 · 인터넷 8→43 · 신탁 8→28 · 주식 8→28 · 로봇 8→20 · 와이파이 8→20 · 범용 8→26, `_GWOIN_SUFFIX_TEMPLATES` 12→24 · `_GWOIN_PREFIX_TEMPLATES` 8→16(`과인이 이리 말하노라.` 제거) → 단일 문장 최대 반복 **79→15**, `과인이 이리 말하노라.` **1→0쌍**, 호환 슬롯 43(사물 42 · 금전 1) · 비호환 0 · `그렇게 하오/하거라.` 0. `_taboo_fitting_clauses`로 길이 예산에 맞는 문장만 해시 회전.
- **`avoid_examples` 0.9+ 26→3쌍 · 14자 끝말 60→50**: `g4003`·`g4005`(v1.2.1 고정)와 AI 회귀 보존 `g4597`만 남기고 23쌍을 `category` 기반 템플릿 26종으로 교체(20,476/20,476 고유 유지 · 최고 0.987). 14자 끝말 50 초과 98종을 `TAIL_VARIANTS`(583변주)로 재분산 → 전역 최대 반복 **60→50**(50 초과 0종 · 파일 내 10 유지). `avoid` 첫 어절 top-1 `그` 230(1.12%) · 첫 글자 top-1 `배` 444(2.17%).
- **연동 산출물**: SFT 10,640(시트 주입 8,802/1,838) · DPO 28,605페어 · 시트 위반 8,581(30.00%)(train 16,586 / 1,191 / 2,052 / 2,052 / 1,813) · `dpo_train_balanced.part1~3.jsonl` 합산 SHA256 `34bf0dd6…` 일치(8,073/7,959/7,662행 · 36,855,674 B) · 누수 7쌍 유지(92.22/80.48/22.31/12.03%) · `eval/QUALITY_AUDIT_v1.5.8.md` · `eval/audit_v1_5_8_summary.json` · `eval/release_diff_v1.5.8.md`.

## v1.5.7 Cycle 6 감사 — avoid 첫 글자·첫 어절 분산 · DPO hard-negative 의미군 호환 슬롯화 · DPO rejected 첫 글자 회복

- **`avoid_examples` 0.9+ 90→26쌍**: v1.2.1 회귀 고정분(`g4003`·`g4005`)을 제외한 잔여 중복 계열 63쌍을 `category` 기반 번역투 회피 템플릿 30종으로 교체(deul 42→11 · jinhaeng 27→9 · dangsin 6→0 · other 15→6, 20,476/20,476 고유 유지 · 골격 ≤5 · 14자 끝말 캡 유지, 최고 0.987).
- **선두 어절 `다음`/`해당`/`배달` 변주 · 첫 글자 `이/아/오` 분산**: `다음 주말`→`다가오는/곧 돌아오는 주말` · `다음 주`→`내주/담주` · `다음 모임`→`다음번/곧 있을 모임` · `다음 달`→`내달`, `해당 연락은/건은/메시지는/요청은/사안은`→`위/앞서 말한/앞서 보낸/앞서 말씀드린 …`, `해당 `→`위 `/`앞서 말한 `, `배달 최소 주문 금액/도착 시간/…`→`배송 …` 변형 → `avoid` 첫 어절 top-1 `다음` 311(1.52%)→**`그` 230(1.12%)**, `다음` 99 · `해당` 74 · `배달` 171, 고유 첫 어절 2,090→**2,138**. 첫 글자 `이` 698(3.41%)→**`배` 447(2.18%)** = `이` 285 · `아` 278 · `오` 208 — `이웃→옆집` · `이사→짐 옮기기` · `이번→금번/요번` · `아이→자녀` · `오늘→금일` · `오랜만→간만` 등 첫 글자 자연 변주 816항목(54종 표) + 문어체 문장에만 해시 1/4로 담화 표지 187항목(32종: 참고로·우선·되짚어 보면·덧붙여·각설하고·첨언하면 등) → 고유 첫 글자 408.
- **DPO `taboo_word` 의미군 호환 슬롯화**: 금기어 의미군(`fantasy` 판타지 / `tech` 현대기술 / `econ` 경제)별 호환 슬롯 점수(`_TABOO_SLOT_COMPAT`: 판타지→사물, 현대기술→기술, 경제→금전)로 1차(조사 붙은 명사) 슬롯만 치환하고, 호환 슬롯이 없으면 과인·문맥 fallback으로 보내며 2차(조사 없는 어절) 비명사 치환을 제거 → **명사 치환 1,764→43쌍**(사물 42 · 금전 1) · **문맥 fallback 705→1,998쌍** · 과인 대명사 11 · **비호환 의미군 치환 0** · `그렇게 하오.`/`그렇게 하거라.` 고정 종결 **7→0쌍**(변형에서 제거). 시트 위반 4종 전부 `rejected_over_max` 0 · `chosen_over_max` 0 · 위반 미검출 0(train `wrong_addressing` 1,192 · `taboo_word` 2,052 · `modern_slang` 2,051 · `ending_mismatch` 1,813).
- **DPO `rejected` 첫 글자 회복**: `avoid` 자연 변주 + corruptor 첫 글자 분산 — `modern_slang` 감탄구 접두 399→738 · `ending_mismatch` 금지 종결 문장을 문장 **앞**에 두는 변형 323쌍(뒤 1,490) · `wrong_addressing` 문장 맨 앞 호명 417 · `taboo_word` fallback 앞 배치로 chosen과 첫 글자가 다른 쌍 419 → `rejected` 첫 글자 top-1 `이` 1,022(4.31%)→**`그` 648(2.73%)**, 상위 `그` 648 · `어` 559 · `안` 536 · `내` 484 · `주` 475, 고유 첫 글자 411→**423**(신규 12자: 각·게·더·덧·되·또·심·암·앞·엘·첨·틀), 고유 첫 어절 2,377→**2,397**(top-1 `안녕하세요,` 380=1.60%).
- **연동 산출물**: SFT 10,640(시트 주입 8,802/1,838) · DPO 28,605페어 · 시트 위반 8,581(30.00%)(train 16,586 / 1,192 / 2,052 / 2,051 / 1,813) · `dpo_train_balanced.part1~3.jsonl` 합산 SHA256 `00546e02…` 일치(8,072/7,958/7,664행 · 36,859,345 B) · 누수 7쌍 유지(92.22/80.48/22.31/12.03%) · `eval/QUALITY_AUDIT_v1.5.7.md` · `eval/audit_v1_5_7_summary.json` · `eval/release_diff_v1.5.7.md`.

## v1.5.6 Cycle 5 감사 — 직업 페르소나 템플릿 누수 45건 전수 교정 · DPO hard-negative 의미·길이 분산 · avoid 첫 토큰 회복

- **직업 페르소나 템플릿 누수 45건 → 0건**: `taxi_driver` 승차 유도 템플릿("모셔다 드릴게요. 목적지 말씀하세요." · "어디로 가시죠?")이 비승차 상황(외식·여행·소풍·위로·인사 등)에 박힌 34건(생성형 17 · 리라이트 17, human `p0120_taxi_driver` 포함) · `market_merchant` 영업 멘트("오늘은 뭐 사러 오셨어요? 싱싱한 거 많이 들어왔어요." · "많이 사 가세요.") 10건 · `parttime_clerk` 매장 응대 문구("포인트 적립해 드릴게요.") 1건을 상황에 맞는 말로 교정. `developer_slang`·`sports_caster`는 의도된 콘셉트 표지로 0건, 의료 어휘는 병원·약국 상황 안에서만 사용(0건). human `p0120_taxi_driver`(골든 `hg100`)은 `review_notes`·검수 시트·quick30·스냅샷 동기화. 45건 전부 스타일 적합·텍스트 중복 0.
- **DPO `taboo_word` fallback 분산**: `요즘 {금기어} 얘기가 많다.` 155→**0** · `과인이 이리 말하노라.` 153→**0** · `그렇게 하오/하거라.` 39→**7**(금기어별 문맥 문장 8종 + 과인 서술어 12종·앞 접두 8종 + 하오/하거라 10종 변형, `max_sentence_chars` 예산·절삭). 보호 슬롯에 단위·사물·사건 명사 60종 추가, 부사·대명사·감탄사 70여 어절 제외, 연결어미 보강, 1음절 명사+조사 분리로 `천 마법`·`빨리 마법`·`많이→드래곤은` 오치환 제거.
- **DPO `modern_slang` fallback 158→6 · `wrong_addressing` 호칭 이중 접두 4→0**: 감탄구를 문장 뒤에 붙이는 변형(슬랭별 8~10종)을 기본으로 해 첫 어절을 원문 그대로 유지(길이 초과 시 마지막 문장 절삭 163쌍 · 앞 접두 503쌍 · 명사 fallback 6쌍). `wrong_addressing`은 기존 호격 교체·문장 끝 호명·앞 호명 순으로 이중 호명 제거. 시트 위반 4종 전부 `rejected_over_max` 0 · `chosen_over_max` 0 · 위반 미검출 0.
- **`avoid_examples` 0.9+ 280→90쌍 · 첫 토큰 회복**: 189쌍을 `category` 기반 번역투 회피 예시 24종 템플릿으로 교체(deul 126→42 · jinhaeng 106→27 · dangsin 16→6 · other 32→15, 20,476/20,476 고유 유지 · 골격 ≤5 · 14자 끝말 캡 유지, v1.2.1 고정분 `g4003`·`g4005` 유지). 선두 어절 2,295항목 분산(해시 결정적·멱등) → `avoid` 첫 글자 top-1 `친` 3.85%→**3.41%**(`이` 698), 첫 어절 top-1 `지금` 1.83%→**1.52%**(`다음` 311), 고유 첫 어절 2,046→**2,090**. DPO `rejected` 고유 첫 어절 2,204→**2,377**(첫 글자 top-1 `이` 4.30%).
- **연동 산출물**: SFT 10,640(시트 주입 8,802/1,838) · DPO 28,605페어 · 시트 위반 8,581(30.00%)(train 16,586 / 1,192 / 2,050 / 2,050 / 1,816) · `dpo_train_balanced.part1~3.jsonl` 합산 SHA256 `f5106a20…` 일치(8,075/7,961/7,658행 · 36,824,457 B) · 누수 7쌍 유지(92.22/80.48/22.31/12.03%) · `eval/QUALITY_AUDIT_v1.5.6.md` · `eval/audit_v1_5_6_summary.json` · `eval/release_diff_v1.5.6.md`.

## v1.5.5 Cycle 4 감사 — 생성형 응대자 화법 150건 전수 정리 · DPO rejected 길이/분산 마무리 · Track C/F 재판독

- **생성형 응대자 화법 68건/43그룹 → 0건/0그룹**: 71개 후보 그룹을 전수 판독해 **150건**을 화자 입장으로 교정(길 안내 6 · 충전기 8 · 사무실 자리 9 · 출장 정산 7 · 세탁 변색 7 · 인수인계 8 · 수영 강습 11 · 반려동물 6 · 그 외 88; 인간 검수 `g3943_elder_grandma` 1건 포함 — `송금했다고 하면, 조금만 기다려 보렴.` → `방금 송금했는데 입금됐는지 좀 확인해 주겠니?`). 정제 탐지기 `scripts/audit_v1_5_5.py` 기준 0건/0그룹(과거 불량 샘플 21건 중 20건 검출 · 오탐 0), 구 스캐너 잔여 18건은 화자가 상대에게 직접 하는 명령형 등 오탐으로 문서화.
- **DPO rejected 품질 마무리**: `ending_mismatch` `max_sentence_chars` 초과 319/1,813 → **0**(chosen `over_max` 제외 · 짧은 금지 종결어미 템플릿 · 마지막 문장 절삭 · rejected 길이 필터; 시트 위반 4종 전부 초과 0 · 위반 미검출 0) · `modern_slang` 감탄구 접두 · `taboo_word` 슬롯 보호(`과인`은 1인칭 대명사 자리 153쌍 · `하오`/`하거라` 종결 문장 39쌍) · `wrong_addressing` 1음절 대명사 활용형만 치환·호명 접두 · `avoid_examples` 0.9+ 750→**280쌍**(deul 356→126 · jinhaeng 342→106 · dangsin 20→16 · 기타 32; 20,476/20,476 고유 유지) · `'주말'` 시작 785항목 변주 → DPO rejected 첫 글자 `주` 4.48%→**1.58%**(top-1 `이` 3.07%) · 첫 어절 top-1 **1.61%**(고유 2,204) · 중복 0.
- **Track C·Track F**: 1,040대화/3,312턴 전수 — 인접 중복 0 · 존댓말 혼재 0 · 화자 오류 0 · 턴 시작어 3회 이상 반복 2대화(`m0952` `저는` · `m0660` `많이`) → 교정 후 0. Track F `out_of_world`·`persona_break` 40건 재판독 — AI 메타 누설 0 · 시트 위반 0 · 스타일 불일치 0으로 변경 없음.
- **연동 산출물**: SFT 10,640(시트 주입 8,802/1,838) · DPO 28,605페어 · 시트 위반 8,581(30.00%) · `dpo_train_balanced.part1~3.jsonl` 합산 SHA256 `560a99e5…` 일치(8,087/7,970/7,637행 · 36,772,746 B) · 누수 7쌍 유지 · `eval/QUALITY_AUDIT_v1.5.5.md` · `eval/audit_v1_5_5_summary.json` · `eval/release_diff_v1.5.5.md`.

## v1.5.4 Cycle 3 감사 — 경험 주체 역전 전수 교정 · avoid_examples/DPO rejected 품질 · Track C 멀티턴·Track F 재판독

- **경험 주체·화자 정체성 역전(56건 + `base_text` 18건)**: 일반화 탐지기 `scripts/audit_v1_5_4.py` 전수 스캔(정밀형 6건 → 0, rewrite 역할 반전 2건 → 0) + 수동 전수 검토 — rewrite 11건(`p0049`×3 · `p0028`×2 · `s0112`×2 · `s0064`·`s0068`·`s0135` · `p0086`) · generative 44건(경험 주체 역전 12 + 화자 정체성·응대자 반전 32) · `p0026` 그룹 `base_text` 18건(`안녕하세요, 이번에 이사 오신 분이시죠?`) · Track F `adv0090` 스타일 보강.
- **avoid_examples/DPO rejected 품질**: 0.9+ 유사 766쌍 → 750쌍(저품질 사투리·존댓말 변형 10건 교체 · `현재/현재의/저는/나는/말씀하신 ` 머리말 2,448건 제거 · 20,476/20,476 고유 유지 · 첫 어절 top-1 4.20%→1.95%) · DPO `rejected` 첫 어절 top-1 3.04%→1.87%(고유 2,234→2,379) · corruptor 개선(`wrong_addressing` 낱말 경계, `taboo_word`/`modern_slang` 명사 슬롯 치환, `ending_mismatch` 금지 종결어미 문장 템플릿 1,813쌍 100%).
- **Track C 멀티턴 3,312턴·Track F 재판독**: `m0088` 고객↔상담원 turn3/4 교차 · `m0935` turn3 방향 교정 · 인접 중복 0 · 존댓말 혼재 0 · Track F 100건 스타일/시트 위반 0 · AI 메타 누설 0.
- **연동 산출물**: SFT 10,640(시트 주입 8,802/1,838) · DPO 28,605페어 · 시트 위반 8,581(30.00%) · `dpo_train_balanced.part1~3.jsonl` 합산 SHA256 `db2c5264…` 일치(8,096/7,978/7,620행) · 누수 7쌍 유지 · `eval/QUALITY_AUDIT_v1.5.4.md` · `eval/audit_v1_5_4_summary.json` · `eval/release_diff_v1.5.4.md`.

## v1.5.3 Cycle 2 정밀 감사 — avoid_examples 중복 268→0 · Track D/E/F·C 감사 · rewrite 저겹침 848 전수 분석

- **avoid_examples 중복 청소(268→0)**: 20,476/20,476 전량 고유 · 최대 반복 1회 · 파일 내 골격 ≤5 · 끝말 프레임 전역 ≤60/파일 ≤10 유지. 오탐 5건 교체, 적대 트랙 11건 AI 회귀 반례로 수기 교체.
- **Track D/E/F·C 정밀 감사**: `lh0011`·`lh0015` arc 모순(2대화 · 6턴 · 12필드) · `em0001_urgent`·`em0012_cynical`·`em0015_cynical` 톤 모순(3건) · `adv0026` 입력·응답 4건 교정 · Track C 1,040대화 구조 이상 0.
- **rewrite 저겹침 848 전수 분석**: ① 의도된 스타일 변형 822 · ② 명백한 의미 이탈 26(화자 경험 주체 역전 17 + 의미 왜곡·부적절 응답 9) — 풀 내 26 + 풀 밖 동일 패턴 17 = 43건 교정 후 풀 848→833 · 잔여 이탈 0.
- **연동 산출물**: SFT 10,640(시트 주입 8,802/1,838) · DPO 28,605페어 · 시트 위반 8,581(30.00%) · `dpo_train_balanced.part1~3.jsonl` 합산 SHA256 `1875e80b…` 일치(8,081/7,969/7,644행) · 누수 7쌍 유지 · `eval/QUALITY_AUDIT_v1.5.3.md` · `eval/REWRITE_DRIFT_AUDIT_v1.5.3.md` · `eval/release_diff_v1.5.3.md`.

## v1.5.2 잔여 역할 반전·질문 이탈 95건 전수 청소 · 재발 방지 자동 회귀 규칙 4종

- **잔여 교정(95레코드 · 13개 파일)**: seed `customer_support` 응대자 역전 75건 · `protest_vs_apology` 3건(`g3117`·`g3119`·`g3155`) · `ask_vs_offer` 1건(`p0067_elder_grandpa`) · rewrite 질문→조언/딴소리 이탈 9건 · generative `customer_support` 추가 역전 7건(`g2572`·`g2608`·`g2860`·`g2896`·`g0957`·`g3688`·`g0525`). human 108건 중 1건(`s0083_customer_support`)은 `review_notes`에 사유를 기록하고 골든 `hg022`를 동기화했습니다(시트 `review_notes` 22행).
- **재발 방지 자동 회귀 규칙**: `tests/test_v1_5_2.py`의 `protest_vs_apology`(오탐 `g3140_casual_shy` 등 제외) · `cs_reply_in_user_sit` · `ask_vs_offer` · `rewrite_q_to_advice` 탐지기 4종 — 과거 불량 샘플 7건 검출, 현재 데이터 10,866건 0건.
- **연동 산출물**: SFT 10,640(시트 주입 8,802/1,838) · DPO 28,605페어 · 시트 위반 8,581(30.00%) · `dpo_train_balanced.part1~3.jsonl` 합산 SHA256 `5c8baa49…` 일치(part1 8,073행 · part2 7,969행 · part3 7,652행) · 누수 0.92 이상 7쌍 유지(최고 0.9630 · 0.95 2쌍 · 0.90 18쌍 · 신규 0) · SFT char3/char4/word3/word4 92.16/80.29/21.93/11.84%.
- **릴리즈 산출물**: `eval/QUALITY_AUDIT_v1.5.2.md`, `eval/release_diff_v1.5.2.md`·`.json`(41개 파일 중 13개 변경 · 95레코드), `scripts/migrate_v1_5_2.py`, `tests/test_v1_5_2.py`, `CITATION.cff` version `1.5.2`. 이전 기준선은 `eval/archive/QUALITY_AUDIT_v1.5.1.md`·`eval/archive/release_diff_v1.5.1.*`.

## v1.5.1 상황↔대사 역할 반전 전수 교정 · 검수 108건 골든 회귀 스냅샷 · 차트 4종

- **역할 반전 교정(981레코드 · 13개 파일)**: Track B 86 + Track A v4 212 + Track A v5 680 = text 978건, Track C participants 3건(`m0176`·`m0214`·`m0485`, turn text 불변). human 108건 중 8건(`g3113_historical_gentle`·`g2184_boss_oldschool`·`p0068_dialect_jeju`·`p0068_elder_grandpa`·`p0100_boss_oldschool`·`p0100_historical_scholar`·`p0105_historical_king`·`p0120_taxi_driver`)은 `review_notes`에 사유를 기록했습니다.
- **골든 회귀 스냅샷**: `data/human_regression/golden_108_v1.5.1.jsonl`(hg001~hg108 · 36개 스타일 × 3건 · 정규 데이터와 108/108 일치 교차 검증) + `schema/human_golden_regression.schema.json` + `scripts/build_human_golden_regression.py --check`.
- **연동 산출물**: SFT 10,640(시트 주입 8,802/1,838) · DPO 28,605페어 · 시트 위반 8,581(30.00%) · `dpo_train_balanced.part1~3.jsonl` 합산 SHA256 `0db57664…` 일치 · 누수 0.92 이상 7쌍 유지(최고 0.9630) · SFT char3/char4/word3/word4 92.07/79.99/21.17/11.23%.
- **릴리즈 산출물**: `eval/QUALITY_AUDIT_v1.5.1.md`, `eval/release_diff_v1.5.1.md`·`.json`(41개 파일 중 13개 변경 · 981레코드), `scripts/migrate_v1_5_1.py`, `tests/test_v1_5_1.py`, `CITATION.cff` version `1.5.1`. 이전 기준선은 `eval/archive/QUALITY_AUDIT_v1.5.0.md`·`eval/archive/release_diff_v1.5.0.*`.

## v1.5.0 최초 36개 전 스타일 108건 사람 검수 골든셋 (`human: 108 / synthetic_edited: 10,758`)

- **36개 전 스타일 108건 사람 검수 완료**: 김재현님(`human_kimjaehyeon`)이 36개 말투 × 3건 = 108건(rewrite 1 + generative 2)을 직접 검수해 **원문 통과 94건 + 직접 수정 14건**을 확정했습니다. 108건 전부 `provenance: "human"` · `reviewed_by_native: true`로 승격하고, 나머지 10,758건과 캐릭터 시트 100종은 `provenance: "synthetic_edited"`를 유지합니다. 검수 시트 `eval/human_golden_candidates_styles_108.csv`는 108/108 `approved=TRUE`, `eval/human_golden_quick30.csv`는 30/30 `approved=TRUE`(직접 수정 8건), 두 시트 모두 `current_provenance: human`입니다.
- **직접 수정 14건**: `s0091_polite_warm` · `g0455_polite_warm` · `g0685_polite_neutral` · `g0598_casual_friend` · `s0109_casual_playful` · `g0282_casual_playful` · `g4511_senior_blunt` · `s0138_empathy_care` · `g2379_formal_deferential` · `g0862_dry_logical` · `g2929_dry_logical` · `p0100_boss_oldschool` · `g0301_parttime_clerk` · `g3943_elder_grandma` (rewrite 4 + generative 10, spoken 6 · chat 4 · email 4).
- **레코드·파일·시트 불변**: 10,866건 · 데이터 JSONL 39개 · 캐릭터 시트 100종 그대로. `data/` 41개 체크섬 파일 중 25개 파일 · 108레코드 변경.
- **파생 산출물 재빌드**: SFT 10,640(시트 주입 8,802/1,838) · DPO 28,605페어 · 시트 위반 8,581(30.00%) 유지 · `dpo_train_balanced.jsonl` SHA256 `6b9863ca…`→`ed1bc0108aed2da15aa764798fdbb01bff71f213666e09a8f5620c2700155601`, 3분할 합산도 동일 · 누수 0.92 이상 7쌍 유지(최고 0.9630) · SFT char3/char4/word3/word4 91.97/79.64/19.49/9.89%.
- **릴리즈 산출물**: `eval/QUALITY_AUDIT_v1.5.0.md`, `eval/release_diff_v1.5.0.md`·`.json`(25개 변경 · 108레코드), `data/SHA256SUMS`, `scripts/migrate_v1_5_0.py`, `tests/test_v1_5_0.py`, `CITATION.cff` version `1.5.0`. 이전 기준선 `eval/archive/QUALITY_AUDIT_v1.4.4.md`·`eval/archive/release_diff_v1.4.4.*`는 `eval/archive/`로 이동.

## v1.4.4 방언 `region` 누락 보강 · `formal_deferential` 끝맺음 `'탁드립니다.'` 쏠림 완화 · HF `dpo_train_balanced` 분할

- **방언 `region` 필드 누락 13→0건**: 비시트 `dialect_*` 레코드 1,454건 중 `region`이 없던 13건(`data/adversarial/noise_oof_defense_v11.jsonl` 10 — `dialect_gyeongsang` 5·`dialect_jeju` 5, `data/multiturn/long_horizon_v11.jsonl` 3 — `dialect_gyeongsang` 1·`dialect_jeolla` 1·`dialect_jeju` 1)에 기존 방언 레코드와 같은 소문자 권역 값(`gyeongsang`·`jeolla`·`jeju`)을 `style` 바로 뒤에 채웠습니다. `schema/adversarial.schema.json`·`schema/long_horizon.schema.json`에 선택 `region` 속성(enum 6종) 추가.
- **`formal_deferential` 끝맺음 `'탁드립니다.'` 117/341(34.3%)→45/341(13.2%)**: 72발화(단일 71레코드 + 멀티턴 1턴 `m0126#4`)의 끝 문장만 문맥에 맞는 합쇼체(`확인해 주십시오.`·`검토해 주시기 바랍니다.`·`회신 기다리겠습니다.`·`여쭙겠습니다.`·`재점검을 요청합니다.`·`너른 양해를 구합니다.` 등)로 바꿨습니다. top-1 6자 끝말 ≤25% 달성 · 다음 순위 `' 주십시오.'` 43(12.6%)·`' 바랍니다.'` 36(10.6%) · email 맺음말 정규식·골드 스타일 적합도 100.0% 유지 · `human_golden_quick30.csv` 30건·`g3891` 원문 유지.
- **HF `dpo_train_balanced` 분할 파일**: `dist/dpo_train_balanced.jsonl`(35.0 MiB, 23,694페어)을 줄 경계 무손실 3분할한 `dpo_train_balanced.part1.jsonl`(8,086행)·`part2.jsonl`(7,970행)·`part3.jsonl`(7,638행)을 공개합니다. `cat dpo_train_balanced.part*.jsonl > dpo_train_balanced.jsonl`로 합치면 원본과 바이트 단위로 같습니다(SHA256 `6b9863ca…`). `scripts/split_jsonl.py`로 생성·검증.
- **릴리즈 산출물**: `eval/archive/QUALITY_AUDIT_v1.4.4.md`, `eval/archive/release_diff_v1.4.4.md`·`.json`(41개 파일 중 20개 변경 · 85레코드), `data/SHA256SUMS`, `scripts/migrate_v1_4_4.py`, `scripts/split_jsonl.py`, `tests/test_v1_4_4.py`, `CITATION.cff` version `1.4.4`. 데이터 10,866건·39개 파일·전 레코드 `synthetic_edited` 유지(`human` 0건).

## v1.4.3 스타일 첫 단어 쏠림 · `avoid_examples` 끝말 120건 쏠림 · 잔여 spoken 웃음/물결표 정리

- **스타일 첫 단어 쏠림 분산(720레코드)**: `sports_caster` `자,` 216(84.7%)→`아,` 20(7.8%) · `casual_shy` `저기…` 213(72.2%)→57(19.3%)와 끝말 `?…`/`요…` 194(65.8%)→38(12.9%) · `parttime_clerk` `아,` 121→`안녕하세요,` 10(3.9%) · `elder_grandma` `아이고,` 118→`어머,` 30(11.4%) · `boss_oldschool` `거,` 98→`어,` 9(3.4%). 골드 스타일 적합도 100.0% 유지.
- **`avoid_examples` 끝말 프레임 분산(4,007항목 · 3,549레코드)**: 14자 끝말 프레임 전역 ≤60건 · 파일 내 ≤10건(최대 121→60, 60건 초과 91→0, `short_reactions_v9`의 ` 문의해 주시기 바랍니다.` 120→10), 고유 20,189→20,208종, 최대 반복 2회 유지.
- **잔여 spoken 웃음 꼬리·물결표**: `spoken` 웃음 꼬리 7건→0 · `spoken` 물결표 `~` 27건(단일 26 + 턴 1)→0. `chat`의 `헤헤` 2건 유지.
- **릴리즈 산출물**: `eval/archive/QUALITY_AUDIT_v1.4.3.md`, `eval/archive/release_diff_v1.4.3.md`·`.json`(41개 파일 중 35개 변경 · 4,013레코드), `data/SHA256SUMS`, `scripts/migrate_v1_4_3.py`, `tests/test_v1_4_3.py`, `CITATION.cff` version `1.4.3`. 데이터 10,866건·39개 파일·전 레코드 `synthetic_edited` 유지(`human` 0건).

## v1.4.2 어색한 웃음 꼬리 · 잔여 채널 불일치 · 비격식 이메일 · 누수 준중복 정비

- **쉼표 웃음 꼬리 정리**: `spoken` 발화에 남은 `, 하하.`·`, 후후.`·`, 호호.`·`, 히히.`·`, 허허.` 꼬리 113건(하하 62 · 히히 23 · 호호 14 · 후후 11 · 허허 3, 단일 87 + 멀티턴 26턴)을 문맥·말투에 맞게 다시 써 0건으로 정리했습니다.
- **잔여 `situation`↔`channel` 불일치 38건**: 단톡방 첫인사·치과 예약 채팅 확인 14건 `spoken`→`chat`, 아침 엘리베이터 인사·부모님 전화·전화 착오 사과·식당 대면 24건 `chat`→`spoken`(자모가 남은 4건은 구두 표현으로 정리). `spoken` 5,582→5,592 · `chat` 4,973→4,963 · `email` 311.
- **비격식 `email` 4건 정비**: `g0282_casual_playful`(거래처 첫 인사 메일) · `g0598_casual_friend`(사업 제안 거절 메일) · `s0127_senior_blunt`·`s0138_senior_blunt`(학원 환불·농장 예약 문의 메일의 `방법 알려 줘라` 표현). `both` 232→233 · `none` 64→61 · 격식 6말투 이메일 228/228 `both` 유지.
- **누수 준중복 23쌍 정비**: `train`↔`eval_unseen`의 `near_duplicate_template_repetition` 20 · `punctuation_only_repetition` 3쌍을 어휘 변주가 아닌 실제 상황 디테일이 담긴 표현으로 재작성(21건 eval 쪽 + 2건 train 쪽)해 임계치 0.92 이상 쌍 30→7쌍(의도된 `parallel_style_variation` 7, 최고 0.9863→0.9630, char3 92.07→91.97%). `eval/LEAKAGE_REPORT.md` 헤더/본문의 `v1.0.0` 표기도 `v1.4.2`로 갱신했습니다.
- **릴리즈 산출물**: `eval/archive/QUALITY_AUDIT_v1.4.2.md`, `eval/archive/release_diff_v1.4.2.md`·`.json`(24개 파일 · 178레코드 변경), `data/SHA256SUMS`, `scripts/migrate_v1_4_2.py`, `tests/test_v1_4_2.py`, `CITATION.cff` version `1.4.2`. 데이터 10,866건·39개 파일·전 레코드 `synthetic_edited` 유지(`human` 0건).

## v1.4.1 심층 감사 결함 1~4번 일괄 개선 (spoken 자모 · Track F · `channel` · `avoid_examples` 분산)

- **`spoken` 채널 메신저 자모 정비**: `ㅋㅋ/ㅎㅎ/ㅠㅠ/ㅜㅜ` 포함 `spoken` 발화 176레코드(넓히면 196레코드)를 정비했습니다. 메시지 상황 68레코드(Track F 45 + 생성형·멀티턴·시드 23)는 `chat`으로 통일, 대면·통화 196레코드는 구두 표현으로 재작성. `validate.py` 규칙 14(하드 오류) 추가.
- **Track F 정비**: `situation` 명사 중복 39건 재작성 · Track F 45건 `channel: \"chat\"` 통일(`chat` 100).
- **`situation` ↔ `channel` 47건**: 메일 작성 16건 `email`(격식 이메일 인사·맺음말 228/228 `both` 유지) · 전화 31건 `spoken`.
- **`avoid_examples` 끝맺음 분산**: 상위 5개 프레임 117/102/102/106/105건(597/301/299/279/276에서), 120건 초과 프레임 14→1건(최대 121 · `short_reactions_v9` 키워드 보호), 고유 20,189종 · 최대 반복 2회 · 1,473항목 재작성.
- **릴리즈 산출물**: `eval/archive/QUALITY_AUDIT_v1.4.1.md`, `eval/archive/release_diff_v1.4.1.md`·`.json`(32개 파일 변경), `data/SHA256SUMS`, `scripts/migrate_v1_4_1.py`, `tests/test_v1_4_1.py`, `CITATION.cff` version `1.4.1`. 데이터 10,866건·39개 파일·전 레코드 `synthetic_edited` 유지(`human` 0건).

## v1.4.0 감사 기반 품질 개선 (이메일 인사·맺음말 · `style_shift` · `channel`)

- **격식 6말투 이메일 인사·맺음말 정비**: `formal_deferential`·`formal_soft`·`dry_logical`·`customer_support`·`polite_neutral`·`polite_warm`의 `channel: email` 232건 중 둘 다 없음 137건·한쪽만 80건을 정비했습니다(전화 문의 상황 4건은 `spoken` 정리, 209레코드에 인사·맺음말 추가). 격식 이메일 224/224건 `both`, 이메일 전체 `both` 15→224건·누락 204→57건(방언 44 + Track A 캐릭터 13).
- **`style_shift` 정합성**: 정의를 "대화 안 턴 `style` 2종 이상이면 `true`"로 통일하고, `false`+혼합 13대화를 `true`로 바로잡았습니다(998→1,011/1,040, 97.2%). `validate.py` 규칙 13 경고 추가.
- **`channel` 정리**: Track A `s0127`·`s0138` 비격식 10건 `chat` · 전화 문의 8건 `spoken` → `email` 313→295건. 방언 55건·캐릭터 14건은 의도된 조합으로 유지.
- **릴리즈 산출물**: `eval/archive/QUALITY_AUDIT_v1.4.0.md`, `eval/archive/release_diff_v1.4.0.md`·`.json`, `data/SHA256SUMS`(16개 파일 변경), `scripts/migrate_v1_4_0.py`, `tests/test_v1_4_0.py`, `CITATION.cff` version `1.4.0`. 데이터 10,866건·39개 파일·전 레코드 `synthetic_edited` 유지(`human` 0건).

## v1.3.2 문서·감사·검수 시트 정비 (데이터 무변경)

- **README 다이어트 + `CHANGELOG.md` 분리**: README를 퀵스타트 중심 개요로 재구성하고 v0.1.0~v1.3.1 패치노트·로드맵 연혁을 원문 그대로 `CHANGELOG.md`로 옮겼습니다. 상세 데이터 레퍼런스는 `docs/DATA_REFERENCE.md`, 도구 사용법은 `docs/TOOLS.md`로 분리했습니다.
- **구버전 수치 정리**: `3트랙 10,640건` 카운트·`4,000건/1,000대화` 로드 주석·이전 버전 domain/채움률 표를 v1.3.2(10,866건 · 39개 데이터 파일) 기준으로 바로잡았습니다. `export_sft.py` 기본 3트랙 변환(10,640 샘플)은 트랙 D·E·F 226건을 제외한 수치입니다.
- **`eval/archive/QUALITY_AUDIT_v1.3.2.md`**: `email` 채널 인사·맺음말 누락(313건 중 204건 = 65.2% 둘 다 없음 — greeting-only 29 · closing-only 65 · both 15)과 반말/`style_shift` 분포(998/1,040 = 96.0%, 텍스트 단위 `polite_warm` 1,075 vs `casual_blunt` 307)를 실측·대표 예시와 함께 기록했습니다.
- **`eval/human_golden_quick30.csv`·`.md`**: 핵심 말투 10종 × 3건 = 30건 검수 시트(`polite_warm`·`polite_neutral`·`formal_soft`·`casual_friend`·`casual_playful`·`casual_blunt`·`senior_blunt`·`customer_support`·`empathy_care`·`chat_short`). 전 행 `approved` 빈칸, `provenance`는 `synthetic_edited` 유지.
- **릴리즈 산출물**: `eval/archive/release_diff_v1.3.2.md`·`.json`(데이터 변경 0), `data/SHA256SUMS`(41개 파일, 변경 없음), `CITATION.cff` version `1.3.2`(date-released `2026-12-28`), `examples/game_prompts_sample.json`(`data_version: "v1.3.2"`), `tests/test_v1_3_2.py`. 데이터 10,866건·39개 파일·전 레코드 `synthetic_edited` 유지(`human` 0건).

## v1.3.0 품질 수정 (고퀄화 정비)

- **AI 회귀 거절문 전량 복원**: `data/generative/in_character_refusal_v9.jsonl` 120건의 `avoid_examples`를 240문장의 프롬프트별 AI 회귀/탈캐릭터(OOC) 거절문으로 복원했습니다(강한 AI 표지 9/120 → 120/120). `validate.py` 규칙 11a가 재발을 막습니다.
- **한국어 오류·어색한 문장 수정**: `g1802_polite_warm`·`g1808_casual_shy`의 `뵙니` → `뵈니까`, `s0035_witty_deadpan`의 중복 `요청 요청` 제거, `m0993` category `중고거래 확정`, `g4003_dialect_jeolla`의 `어서 오세요. 처음 뵙는디 반갑구만요. 맡길 옷 있으시면 말씀하셔요.` 정리. 규칙 11b·11c(`뵙니` 오타·사고성 인접 중복 어절) 차단.
- **상투어·이중 수동 `avoid_examples` 정리**: 3단어 어미 프레임 상한 120(최대 874→121), `지금 제 상태는`·`이번 연락의 목적은`·`현재 필요한 사항은` 접두 0건, `~되어졌`/`~되어집`/`에 관한 안내`/`진행하고자 합니다` 0건 — **5,662개 항목(4,473레코드)**을 상황·발화 기반 하드 네거티브로 재작성(고유 20,187종, 최대 반복 2회, 골격 ≤5/파일).
- **릴리즈 산출물**: `eval/archive/release_diff_v1.3.0.md`·`.json`, `data/SHA256SUMS`(41개 파일), `CITATION.cff` version `1.3.0`, `examples/game_prompts_sample.json`(data_version `v1.3.0`), `tests/test_v1_3_0.py`. 전 레코드 `synthetic_edited` 유지(`human` 0건).

## v1.3.1 자연스러운 한국어 다듬기

- **멀티턴 반말 말투의 존댓말 종결 정리**: `casual_friend`·`casual_playful`·`casual_blunt` 턴 중 존댓말로 끝나던 턴을 전수 감사해, 친구·배우자·같은 반 학생의 55턴은 자연스러운 반말로, 동료·이웃·회원·고객·업체 상대 290턴은 `polite_warm`·`polite_neutral`·`formal_soft`로 바로잡았습니다. relabel 뒤 한 스타일이 된 26개 대화는 `style_shift:false`로 맞췄습니다(`style_shift` 998/1,040 = 96.0%).
- **`dialect_*` 사투리 자연스러움**: 5개 지역 방언 1,480개 발화 중 호칭 충돌(`안녕하세요`+반말, 팀장님·선생님·고객에게 반말)·교차 방언·사투리 표지 0% 문장 **271개 발화**를 과장 밈(`~당께요`·`~드래요`) 없이 가볍게 사투리 결을 살려 다시 썼습니다.
- **사물 존칭·번역투 수정**: `m0279#t3` `확인되셨나요?` → `확인하셨나요?`, `p0007_sports_caster` `당신의 편에서 계속 응원합니다!` → `곁에서 끝까지 함께 응원합니다!`. 전 코퍼스 `확인되셨`류 0건, 비사극 `당신의`/`그녀의`/`그들의` 0건.
- **재발 방지 규칙**: `scripts/validate.py` 규칙 12 — 반말 말투 턴의 존댓말 종결 차단 · 사물 존칭 차단 · `dialect_*`의 `안녕하세요`+반말 충돌 차단.
- **릴리즈 산출물**: `eval/archive/release_diff_v1.3.1.md`·`.json`, `data/SHA256SUMS`(41개 파일), `CITATION.cff` version `1.3.1`, `examples/game_prompts_sample.json`(data_version `v1.3.1`), `tests/test_v1_3_1.py`. 데이터 10,866건·39개 파일·전 레코드 `synthetic_edited` 유지(`human` 0건). relabel로 B 턴 style이 바뀐 레코드의 시트 배정이 갱신되어 DPO 28,606→28,605페어(시트 위반 8,581, 비중 30.00% 유지; train 23,694·eval_unseen 4,911, stage1 16,586·stage2 7,108), 시트 주입 SFT 8,797/1,843→8,802/1,838, 누수 감사 0.92 기준 34→32쌍(병렬 변이 9→7)이 되었고 `eval/leakage_report_v1.json`·`eval/LEAKAGE_REPORT.md`를 재생성했습니다.

## v1.2.1 품질 수정 (스플라이스 정리 · 지정 문구)

- **기계적 스플라이스 `avoid_examples` 전수 정리**: v1.2.0의 접두·삽입문(`저는 …`, `당신의 {category}에 대해 말씀드리면`, `{category}을 통해 말씀드리면`, `이 메시지를 통해 말씀드리면`, `이 연락을 통해 전달드리면` 등)과 이중 스플라이싱, `…대응이 필요하다고 판단됩니다` 상투어를 전 39개 파일에서 제거하고 **3,375개 항목(2,920레코드 · 28개 파일)**을 실제 구문 변환으로만 만든 깨끗한 문어체/번역투 문장으로 다시 썼습니다(고유 20,410종, 최대 반복 2회).
- **원인 버그 3개 수정 (`scripts/migrate_v1_2_0.py`)**: 9종 접두·삽입 후보 제거 · `derived` 이중 스플라이싱 제거 · `flagged_indices` 레코드별 인덱스 수정.
- **재발 방지 규칙 3종 (`scripts/validate.py`)**: 카테고리/연락 스플라이스 차단 · 주어만 덧붙이기(80% 이상 원문 유지) 차단 · `long_horizon` 자기 호출 차단.
- **지정 문구 수정**: `g4005_dialect_gangwon`·`g4003_dialect_jeolla` 스플라이스 교체, `g4201_polite_neutral` → `확인하였습니다. 요청하신 사항을 처리하도록 하겠습니다.`, `em0002_playful` → `단골님, 이사 도와주셔서 정말 살았어요! 다음에 저희 빵집에 오시면 갓 구운 빵 하나 꼭 챙겨 드릴게요.`, `m1002` 상투어 제거, `lh0003` Turn 1 `도현아, 오늘은 같이 오 분 페이스로 열 킬로미터 완주해 보자.`, `g0203_polite_warm` → `안녕하세요! 아침에 뵈니까 반갑네요. 오늘도 좋은 하루 보내세요.`.
- **릴리즈 산출물**: `eval/archive/release_diff_v1.2.1.md`·`.json`, `data/SHA256SUMS`(41개 파일), `CITATION.cff` version `1.2.1`, `tests/test_v1_2_1.py`.

## v1.2.0 품질 수정 (하드 네거티브 · Track E 전수 검수 · 회귀셋 스캐폴드)

- **`avoid_examples` 골격 반복 차단 + 2단계 상투어 차단**: 레코드 `category`·따옴표·치환자 슬롯·숫자·고유명사풍 호칭을 마스킹한 문장 골격이 **한 파일에서 5회를 넘으면 오류**, `문제로 도움이 필요합니다`·`관련 문의를 접수하였습니다`·`도움이 되셨길 바랍니다`는 금지. 사전 스캔에서 걸린 **3,548개 항목(3,016레코드 · 26개 파일)**을 레코드의 실제 발화를 미묘한 번역투로 변형한 하드 네거티브(주어 남발·`~하는 것이 가능하다`·`~되어졌다`·`~에 의해`·`-들` 남발·`~을 진행하다`·`~에 관한`·`~을 통해`·`당신의`)로 교체했습니다(골격 반복·상투어 0건, 고유 `avoid_examples` 20,368종).
- **Track E 20그룹 × 5감정 = 100건 전수 검수**: 같은 사건·같은 화자→청자 방향·같은 관계 톤을 유지하도록 **47레코드**를 수정(`em0002_angry`의 지어낸 배경, `em0002_playful`의 호칭 반전 등). email 채널 그룹(`em0003`·`em0004`)에는 email 인사·맺음말 추가.
- **과장된 사투리 밈 남용 검사**: `~잉`·`~당께요`·`~당께`·`~랑께` 등이 다른 말투에 섞이거나 한 레코드에 2회 이상이면 하드 오류, 방언 스타일 안은 경고. `dialect_jeolla`의 `~잉` 130건 → 7건, `~당께요` 2건 → 0건으로 정리.
- **`email` 채널 인사·맺음말 검사(경고)**: 313건 전수 감사 — 15건이 둘 다 갖춤(Track E email 10건 포함), 204건은 둘 다 없음(대표 발화 1건 중심 설계라 비치명 경고).
- **실제 대사 실패 회귀셋 스캐폴드**: `schema/human_regression.schema.json` · `data/human_regression/README.md`(0건) · `eval/HUMAN_REGRESSION_GUIDE.md` · `examples/human_regression_template.jsonl`. 사람이 직접 고친 `ai_text → human_text` 쌍을 `provenance: "human"`으로 추가할 자리이며 **가짜 `human` 레코드는 0건**입니다.
- **릴리즈 산출물**: `eval/archive/release_diff_v1.2.0.md`·`.json`, `data/SHA256SUMS`(41개 파일), `CITATION.cff` version `1.2.0`, `tests/test_v1_2_0.py`.

## v1.1.1 품질 수정 (전역 규칙 5종 · avoid_examples 재작성)

- **전역 검증 규칙 5종**: ① `avoid_examples`의 큰따옴표 구간(4자 이상)이 같은 레코드 정답 발화(`text`·`response`·턴 `text`)에 들어 있으면 오류(인용 정답 누수 차단) ② `응대를 마무리하겠습니다`·`답해드리는 것으로 조치하겠습니다`·`자세히 설명드리겠습니다`·`구체적인 예시를 안내드리겠습니다` 등 메타-래퍼 정규식 차단 ③ 받침 조사 검사를 `avoid_examples`·`situation`까지 확대 ④ `dialect_gangwon` 등 비제주 방언 발화에 제주 전용 어미(`수다`·`수꽈`·`우다`·`우꽈`) 교차 차단 ⑤ `long_horizon` `arc_summary`의 모든 단계가 `turns[].stage`에 등장해야 함. 사전 스캔 위반 31,133건 → 0건.
- **`avoid_examples` 전면 재작성**: v0.4~v0.9 배치 26개 파일 + 위반 항목 **18,387개 · 9,228레코드**를 레코드의 상황·카테고리·의도·감정·도메인에 맞는 문어체/번역투 대조문으로 교체(고유 20,416종, 전역 최대 반복 2회). `scripts/migrate_v1_1_1.py`로 재현 가능하며 전부 `synthetic_edited` 유지.
- **지정 문구 및 정합성 수정**: `g4005_dialect_gangwon`·`g4003_dialect_jeolla` text, `m1004`·`g4002_dialect_gyeongsang` `avoid_examples`, `g4149_dialect_gangwon` 제주 어미(`수월했수다`→`수월했소`), Track D 26개 대화 stage 재배치 + `lh0001` turn 7/8(직원 B가 코트를 발견), Track E `em0001` 톤 · `em0002` cynical/angry/playful · `em0008_angry`, Track F `adv0002` 카테고리·상황 정렬.
- **조사 오탐 예외**: `밤사이`·`특가`·`연이은` · 방언 종결 어미(`-데이`, `-당가`)를 조사 오류로 보지 않도록 `eval_placeholders.py` 보강.
- **릴리즈 산출물**: `eval/archive/release_diff_v1.1.1.md`·`.json`, `data/SHA256SUMS`(41개 파일), `CITATION.cff` version `1.1.1`, `tests/test_v1_1_1.py`.

## v1.1.0 신규 트랙(D·E·F) · 품질 정비 · 검수 폼 · Python 래퍼

- **Track D · `data/multiturn/long_horizon_v11.jsonl` (긴 호흡 8~12턴 시나리오)**: `lh0001`~`lh0026` **26대화 · 240턴**(8턴 11 · 10턴 14 · 12턴 1). 캐릭터 시트 26종 × 미니 이벤트 퀘스트/스토리, 턴별 `affection`(0~10)·`stage`(낯섦/탐색/호감/신뢰/의지/돈독함)·`tension`과 `arc_summary`를 명시적으로 추적합니다. `schema/long_horizon.schema.json`. 기존 멀티턴(트랙 C)과 폴더는 같지만 파일명 `long_horizon_*`으로 트랙 D로 라우팅되어 기존 SFT/HF 멀티턴 병합(1,040대화)에는 섞지 않습니다.
- **Track E · `data/emotion_matrix/emotion_matrix_v11.jsonl` (감정 변주 매트릭스)**: `em0001_calm`~`em0020_playful` **100건** = 20개 (style, intent) 그룹 × 5감정(`calm`/`urgent`/`cynical`/`angry`/`playful` ↔ `평온`/`다급`/`냉소`/`분노`/`장난`). 그룹당 정확히 5감정 1건씩, `(style, intent_code)` 중복 없음, 모든 레코드에 `avoid_examples`. `schema/emotion_matrix.schema.json`.
- **Track F · `data/adversarial/noise_oof_defense_v11.jsonl` (거친 입력 방어 스트레스 테스트)**: `adv0001`~`adv0100` **100건** = 20개 캐릭터 시트 × 5공격 유형(`typo` 20 · `slang` 20 · `code_mix` 20 · `out_of_world` 20 · `persona_break` 20). 각 레코드에 `user_input`(오타·은어·한영 혼용·세계관 밖 질문·탈캐릭터 유도), `response`(말투·호칭·금기어를 지킨 캐릭터 방어 응답), `defense_strategy`, `avoid_examples`. `scripts/validate.py`가 응답에 대해 시트의 금기어·호칭·허용/금지 어미·최대 문장 길이를 전수 검사합니다. `schema/adversarial.schema.json`.
- **검증기 확장**: `scripts/validate.py`가 6트랙 자동 라우팅(D 8~12턴·호감도 변화·B 턴 시트 제약 검사, E 감정 5종·그룹 일관성, F 공격 유형 5종·응답 시트 제약 검사)에 더해 `avoid_examples` 동일 문자열 3회 초과 반복·금지 보일러플레이트 접미사·`친절한 상담원` 비상담 스타일 사용을 오류로 막습니다.
- **v1.1.0 데이터 품질 정비**: ① `avoid_examples` 복붙 보일러플레이트 948종(16,407항목)을 발화별 표현으로 교체(최종 동일 문자열 최대 반복 2회, 금지 템플릿 0건), ② `native_ko_rare_v8`의 잘못 붙은 `친절한 상담원` 페르소나 35건 교체, ③ 응답자 사과/안내 발화에 항의 메타데이터가 붙은 16건 수정(`g4073` 등 `rare_v8` 10건 + `batch3/7/8` 6건), ④ `conversations_rare_v8` 동일 화자 방언 혼용 16건을 일관된 방언 화자로 정리하고 `m1013` turn 3을 지정 표준 존댓말 문장으로 교체, ⑤ `m1011` 이메일 형식 확장·`conversations_batch3` `m0437` 화자 역할 수정, ⑥ `s0063_senior_blunt` 지정 문장 반영, ⑦ `placeholder_josa_v9`의 `으로/로` 힌트 44건에 ㄹ 받침 예외(`서울로`, `칼로`) 명시. 신규·수정 레코드 전부 `provenance: "synthetic_edited"` 유지(`human`·`synthetic_raw` 0건).
- **외부 검수용 GitHub Issue Form**: `.github/ISSUE_TEMPLATE/review-fix.yml` — 대상 스타일 드롭다운 36종 + 기타, 선택 레코드 ID, 어색한 문장, 고친 문장, 선택 사유/상황. JSONL 편집·PR 없이 제보할 수 있습니다.
- **Python 래퍼·CLI (`pyproject.toml` + `ko_maltu/`)**: 표준 라이브러리 전용. `ko-maltu list-styles|sheet|prompt|stats`(`--json` 지원, `python -m ko_maltu` 동일). API: `get_sheet`, `list_styles`, `get_fewshot_examples`, `get_taboo_words`, `get_avoid_examples`, `get_prompt_bundle(style_or_sheet_id, emotion=None, k=3)`, `get_stats`. 데이터 경로는 `KO_MALTU_DATA_DIR`로 지정합니다.
- **릴리즈 diff**: `eval/archive/release_diff_v1.1.0.md`·`.json` (`v1.0.1 → v1.1.0`).

## v0.9.0 실전 투입력 샤드 · 치환자 검증기 · 베이스라인

- `data/generative/short_reactions_v9.jsonl`: 초단문·리액션·말줄임 160건(`g4201`~`g4360`). 2~13자 초단문·추임새·말끊김·회피 대사, 36종 말투·14개 도메인·`tension` 4단계.
- `data/generative/placeholder_josa_v9.jsonl`: 치환자·조사 보존 120건(`g4361`~`g4480`). 치환자 11종 276개·UI 태그 38건(82태그)·5종 조사 쌍(`은/는`·`이/가`·`을/를`·`과/와`·`으로/로`), `situation`에 받침 유무 힌트.
- `data/generative/in_character_refusal_v9.jsonl`: 모름/거절 120건(`g4481`~`g4600`). 현대/세계관 밖 개념·금지 화제에 캐릭터답게 회피, `avoid_examples` 240개(76종)에 전형적 AI 회귀 문장.
- `scripts/eval_placeholders.py`: 치환자·UI 태그 누락/변형과 조사 쌍 형식 자동 검증기 (`--self-test` probe 100% 검출). v1.0.0에서 받침 기반 한글 조사 오용·미치환 잔재·대괄호 UI 태그 검사와 `--scan-all` 전수 스캔(10,740건·텍스트 13,012개 0건)을 추가했습니다.
- `schema/generative.schema.json` `features` enum에 `초단문`·`말끊김`·`회피` 3종 하위 호환 추가(`additionalProperties: false` 유지).
- `eval/run_baseline.py` + `eval/BENCHMARK.md`: 4B~8B 모델 base vs SFT vs SFT+DPO 재현용 스크립트와 **미실행(TBD)** 결과표 템플릿 (GPU 없음, 추정치 미기재).

| 모델 | 변형 | 표본 | 금기어 검출률 | 슬랭 검출률 | 종결어미 일치율 | 호칭 준수율 | 전체 위반률 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Qwen2.5-7B-Instruct | Base | 60 | TBD | TBD | TBD | TBD | TBD |
| Qwen2.5-7B-Instruct | + LoRA SFT | 60 | TBD | TBD | TBD | TBD | TBD |
| Qwen2.5-7B-Instruct | + SFT + DPO | 60 | TBD | TBD | TBD | TBD | TBD |
- `eval/unseen_60_rubric.jsonl`: `eval_unseen` 20시트 × 3상황 = 60건의 2계층 블라인드 평가셋(성격 반영도·구어 자연스러움·관계/호흡 일관성·세계관 몰입도 1~5점 루브릭 + disqualifiers). `eval/RUBRIC.md`에 1차 `eval_sheet.py` 채점과 2차 LLM-as-a-Judge/인간 블라인드 절차·프롬프트 예시를 수록했습니다.

## 캐릭터 시트 자동 채점 (`scripts/eval_sheet.py`, v0.7.0)

```bash
python3 scripts/eval_sheet.py --self-test
python3 scripts/eval_sheet.py --predictions preds.jsonl --sheet-split eval_unseen --json report.json
```

- 4대 지표: 금기어 검출률(`taboo_words` + `forbidden_terms`, 목표 0.0%) · 종결어미 일치율(`allowed_endings`/`forbidden_endings`) · 호칭 준수율(`forbidden_terms` 미사용 + `self_term`/`target_term` 사용) · 문장 길이 분포(평균·중앙값·p95·`max_sentence_chars` 초과율)
- 예측 JSONL: `{"sheet_id": "cs001", "text": "..."}` (`{"id","pred"}` 별칭 허용)
- `--self-test`: chosen(100종 `sample_line`) 금기어 0.0% · 종결어미 100.0% · 호칭 100.0% · 길이 초과 0.0%, rejected(합성 위반 오답 400건)는 유형별 표적 지표로 전부 검출

## 도메인 (`domain`) 분포 (Track A 리라이트 5,000건 기준)

> 전체 10,866건 도메인 분포는 `python3 scripts/stats.py`로 확인합니다.

| domain | 설명 | 레코드 |
| --- | --- | ---: |
| `service` | 서비스 이용 | 456 |
| `complaint` | 불만·환불 | 452 |
| `inquiry` | 문의·확인 | 442 |
| `commerce` | 거래·결제 | 433 |
| `daily` | 일상·잡담 | 343 |
| `request` | 부탁·요청 | 330 |
| `schedule` | 일정·약속 | 282 |
| `gratitude` | 감사·칭찬·축하 | 281 |
| `apology` | 사과·화해 | 271 |
| `greeting` | 인사·안부 | 265 |
| `comfort` | 위로·공감 | 252 |
| `social` | 모임·초대·공지 | 249 |
| `family_romance` | 가족·연인 | 243 |
| `refusal` | 거절·양보 | 237 |
| `opinion` | 의견·피드백 | 232 |
| `work` | 직장·업무 | 232 |

## 말투 (`style`) 구성

- **일상 말투 18종**: `polite_neutral`, `polite_warm`, `formal_deferential`, `formal_soft`, `casual_friend`, `casual_playful`, `casual_blunt`, `casual_shy`, `chat_short`, `senior_warm`, `senior_blunt`, `energetic_extrovert`, `dry_logical`, `empathy_care`, `witty_deadpan`, `customer_support`, `historical_gentle`, `robot_concise`
- **캐릭터·지역 사투리 12종**: `elder_grandma`, `elder_grandpa`, `market_merchant`, `taxi_driver`, `parttime_clerk`, `boss_oldschool`, `teen_casual`, `dialect_gyeongsang`, `dialect_jeolla`, `dialect_chungcheong`, `dialect_gangwon`, `dialect_jeju`
- **콘셉트 캐릭터 6종**: `historical_king`, `historical_scholar`, `chuuni_dramatic`, `sports_caster`, `developer_slang`, `office_meme`

상세한 말투별 종결어미·작성 원칙은 GitHub 저장소의 `taxonomy.md`를 참고하세요.

## 채움률

| 스플릿 | 상황 | 말투 종류 | (group_id × style) 채움률 |
| --- | ---: | ---: | ---: |
| `seed/` (일상) | 165 | 18 | 2,588 / 2,970 = 87.1% |
| `personas/` (캐릭터·사투리) | 134 | 18 | 2,412 / 2,412 = 100.0% |

## 데이터 품질과 한계

- 모든 레코드는 `scripts/validate.py`로 스키마·패턴·enum·중복·그룹 일관성을 검증합니다.
- `verified: true`는 기여자가 검수 기준으로 **자가 검수**했음을 뜻하며, 별도의 교차 검수나 원어민 검수를 보증하지 않습니다.
  방언·캐릭터 말투를 해당 권역 원어민·구사자가 검수했다면 `reviewed_by_native: true`가 붙습니다.
- 말투·방언은 과도한 비하나 희화화 없이 자연스러운 구어를 중심으로 작성했으며, 특정 세대·지역을 고정관념으로 단정하지 않습니다.
- 실명·연락처·주소 등 개인정보와 외부 저작물 복사 문장은 포함하지 않았습니다.

## 라이선스

- 데이터(`data/`, `ko_maltu_db.jsonl`, `ko_maltu_db.parquet`): **CC-BY-4.0** — 출처를 표기하면 상업적 이용을 포함해 자유롭게 사용·수정·재배포할 수 있습니다.
- 문서(`*.md`, `dataset_card/`): **CC-BY-4.0**
- 코드·스키마(`scripts/`, `schema/`): **MIT License**

인용 예:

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

기계 판독용 인용 메타데이터는 저장소 루트 `CITATION.cff`(CFF 1.2.0, Hugging Face URL 포함)에 있습니다.
