# 기여 가이드 (`CONTRIBUTING.md`)

`ko-maltu-db`는 실제 사람이 입 밖으로 내뱉거나 카톡으로 보낼 법한 **자연스러운 한국어 말투**를 함께 모으는 저장소입니다.

## 추가하는 방법

0. 새 레코드·캐릭터 시트에는 **`provenance` 필수 필드**를 반드시 채웁니다(v1.0.0).
   - `human`: 사람이 외부 생성 모델 없이 처음부터 직접 작성한 레코드
   - `synthetic_edited`: AI가 초안을 생성한 뒤 파이프라인 검수·수정(스키마 검증, 중복 제거, 번역투·규칙 기반 교정, `avoid_examples` 작성, QA 통과)을 거쳐 채택한 레코드
   - `synthetic_raw`: AI 생성 원문을 수정 없이 그대로 수록한 레코드
   - AI가 만든 문장을 절대 `human`으로 표기하지 마세요. `reviewed_by_native`(원어민·구어 사용자 검수 여부)는 provenance와 별개 필드로 유지됩니다.
   - 현재 저장소의 10,866건(데이터 JSONL 39개) + 캐릭터 시트 100종은 모두 `synthetic_edited`이며 `human`·`synthetic_raw`는 0건입니다.
1. `taxonomy.md`에서 말투 코드(`style`)를 확인합니다.
2. `taxonomy.md`의 도메인 표에서 상위 `domain`(16종 enum)을 고르고, 세부 `category`를 정합니다.
   - `category`는 슬래시(`/`) 없이 공백과 가운뎃점(`·`)만으로 씁니다. 예: `약속 시간 변경`, `계산·결제 확인`
   - 한 `group_id`의 모든 레코드는 `domain`과 `category`가 같아야 합니다.
3. 기존 `group_id`에 빠진 말투를 채우거나, 새 `group_id`(예: `s0062`, `p0025`)로 상황을 추가합니다.
   - `id`는 반드시 `{group_id}_{style}` 형식이어야 합니다. (예: `s0006_casual_friend`)
   - `base_text`는 중립적인 원문, `text`는 해당 말투로 바꾼 문장이며 **둘이 같으면 검증에 실패**합니다.
   - `avoid_examples`는 **필수**입니다. 1개 이상, 중복 없이, 항목당 2자 이상 적습니다.
   - 같은 `group_id` 안에서 `situation`과 `base_text`는 원칙적으로 같아야 합니다.
     예외는 고객 발화와 응대자(`customer_support`) 발화가 짝지어진 5개 그룹(`s0005`, `s0022`, `s0023`, `s0026`, `s0027`)뿐입니다.
   - 같은 `group_id` 안에서 `domain`·`category`는 항상 같아야 합니다.
   - **`relationship`(화자 관계)은 같은 `group_id` 안에서 달라도 됩니다(의도된 설계).**
     `personas/`(`p0001`~`p0024`)처럼 화자 페르소나·아키타입(할머니·상인·택시기사·왕·선비 등) 성격에 따라
     동일 `group_id` 안에서 관계가 달라지는 것은 허용됩니다(예: `p0001`의 `손주`·`시장 단골손님`·`오랜만에 마주친 신하`).
     `seed/`에서도 말투·화자에 따라 관계가 달라질 수 있습니다(예: `s0001`의 `polite_neutral`=`지인`, `casual_friend`=`친한 친구`).
     다만 `domain`·`category`·`situation`·`base_text` 일관성은 계속 엄격히 검증합니다(응대자 예외 5개 그룹 제외).
4. `data/` 아래 `.jsonl` 파일에 한 줄씩 추가한 뒤 검증과 테스트를 돌립니다.
   ```bash
   python3 scripts/validate.py
   python3 -m unittest discover -s tests -v
   ```
5. 데이터를 수정했다면 체크섬을 다시 만들고 확인합니다.
   ```bash
   sha256sum data/seed/*.jsonl data/personas/*.jsonl data/generative/*.jsonl data/multiturn/*.jsonl data/emotion_matrix/*.jsonl data/adversarial/*.jsonl data/sheets/*.jsonl > data/SHA256SUMS
   sha256sum -c data/SHA256SUMS
   ```
6. 검증이 통과하면 Pull Request를 열어 주세요.

## 트랙 B · 순수 생성형 (`data/generative/`) 기여

- 레코드는 `situation`(상황) + `intent`(의도) → `text` 구조입니다. `base_text`와 `group_id`는 두지 않습니다.
- `id`는 `^g[0-9]{4}_[a-z0-9_]+$`(예: `g0201_casual_friend`), `record_type`은 `"generative"`입니다.
- 필수 필드: `domain`, `category`, `situation`, `intent`, `channel`(`spoken`/`chat`/`email`), `relationship`, `emotion`, `tension`(`low`/`mid`/`high`/`explosive`), `style`, `text`, `features`(1~4개), `avoid_examples`, `source`(`“original_seed”`), `verified`(`true`).
- `features`는 `taxonomy.md`의 20종 목록에서 고르고, `text`에는 번역투 금지어(`당신`, `그것`, `하는 것이`, `할 수 있습니다`, `에 대해`, `것입니다` 등)를 넣지 않습니다.
- 중복 `id`·중복 `text` 금지는 물론, 리라이트·멀티턴 트랙의 발화와도 겹치면 안 됩니다.
- 36종 말투를 고르게 배분하고, 16개 도메인을 고루 다룹니다. 특히 기존에 적었던 `customer_support`, `witty_deadpan`, `formal_deferential`, `historical_gentle`, `casual_shy`를 환영합니다.

## 트랙 C · 멀티턴 (`data/multiturn/`) 기여

- `id`는 `^m[0-9]{4}$`(예: `m0061`), `record_type`은 `"multiturn"`입니다.
- `turns`는 2~4개이고, 각 턴의 `turn`은 1부터 연속, `speaker`는 `A`→`B`→`A`→`B` 교대여야 합니다. 각 턴은 `style`, `emotion`, `tension`, `text`를 가집니다.
- `participants`는 역할명 2개, `style_shift`는 대화 중 어미·톤이 바뀌는지 여부(boolean)입니다.
- `low → mid → high → low`(화해), `mid → explosive → low` 같은 긴장 전이와, 턴별 `style` 변화를 자연스럽게 담아 주세요.
- `avoid_examples`는 필수(1개 이상, 중복 금지)이며, 모든 턴 `text`에서 번역투 금지어를 피합니다.

## 캐릭터 시트 (`data/sheets/`, v0.7.0)

- `data/sheets/virtual_sheets_train.jsonl`(학습용, `cs001`~`cs080` 정확히 80종)과 `data/sheets/virtual_sheets_eval_unseen.jsonl`(미학습 평가용, `cs081`~`cs100` 정확히 20종)로 나뉩니다.
- 각 시트는 `schema/character_sheet.schema.json`을 따르며 필수 필드는 `sheet_id`(`^cs[0-9]{3}$`), `split`(`train`/`eval_unseen`), `name`, `style`(36종), `worldview`(현대 일상·판타지·사극·SF·학원·오피스·시장·골목·레트로), `relationship`, `addressing_rules`(`self_term`/`target_term`/`forbidden_terms`), `personality_traits`, `speech_habits`, `taboo_words`(세계관 금기어 + 현대 슬랭), `allowed_endings`, `forbidden_endings`, `max_sentence_chars`, `sample_line`입니다.
- `sample_line`은 해당 시트의 `taboo_words`·`forbidden_terms`·`forbidden_endings`를 0건 위반해야 하고, `allowed_endings`로 끝나며 `max_sentence_chars` 이하이고 유효 호칭(`self_term`/`target_term`)을 1개 이상 사용해야 합니다. `scripts/validate.py`가 자동 검사합니다.
- `eval_unseen` 시트는 학습 시트와 겹치지 않는 이름·세계관·관계·금기어 조합으로 작성하고, `name`·`sample_line`·조합은 100종 전체에서 고유해야 합니다.
- 시트는 3트랙 데이터와 분리해 집계됩니다(`sheets 100 (train 80 / eval_unseen 20)`).

## v0.9.0 실전 투입력 고도화 (초단문 · 치환자 · 모름/거절 · 베이스라인)

- **기존 데이터 33개 파일·시트 2개·워크플로는 수정하지 않습니다.** v0.9.0은 신규 생성형 샤드 3개(`data/generative/short_reactions_v9.jsonl` 160건 · `placeholder_josa_v9.jsonl` 120건 · `in_character_refusal_v9.jsonl` 120건)만 추가합니다(전체 10,640건 / 36개 데이터 파일).
- **초단문·리액션 (`short_reactions_v9.jsonl`)**: 2~15자 초단문·추임새·말끊김·회피 대사. `features`에 `초단문`·`리액션`·`말줄임`·`말끊김`·`회피`를 쓸 수 있도록 `schema/generative.schema.json` enum에 `초단문`·`말끊김`·`회피` 3종을 하위 호환으로 추가했습니다.
- **치환자·조사 보존 (`placeholder_josa_v9.jsonl`)**: 치환자(`{player}`·`{item}`·`{npc}`·`{gold}`·`{place}` 등)와 UI 태그(`<color=red>...</color>`·`<b>...</b>`), 가변 조사 5종 쌍(`은/는`·`이/가`·`을/를`·`과/와`·`으로/로`)을 원형 그대로 표기합니다. `additionalProperties: false`를 지키기 위해 별도 `josa_rule` 필드 대신 `situation` 안에 `(치환자 조사 규칙: … 받침 있으면 '은', 없으면 '는')` 괄호 힌트를 명시합니다. `python3 scripts/eval_placeholders.py --self-test`로 누락·변형·단일 조사 0건을 확인하세요.
- **모름/거절 (`in_character_refusal_v9.jsonl`)**: 현대·세계관 밖 개념이나 금지 화제에 AI식 친절 설명 대신 캐릭터답게 얼버무리거나 거절·화제 전환합니다. `avoid_examples`에 “죄송하지만 저는 AI로서…”, “파이썬은 프로그래밍 언어입니다.”, “도움이 되셨길 바랍니다.” 같은 전형적 AI 회귀 문장을 넣어 DPO 오답으로 재활용합니다.
- **베이스라인 (`eval/run_baseline.py` · `eval/BENCHMARK.md`)**: `python3 eval/run_baseline.py --dry-run`은 PyTorch 없이 구성만 검증합니다. GPU가 없어 결과표는 **미실행(TBD)**이며 추정치를 넣지 않습니다.
- 갱신된 실측: DPO **28,606페어**(`avoid_example` 20,024 + 시트 위반 8,582 = 30.00%), `export_sft --with-sheet` train **8,797** / eval_unseen **1,843**, `data/SHA256SUMS` **38개 파일**, 테스트 **179건**.

## v0.8.0 희소 보강 · 누수 감사 · 블라인드 평가셋

- **기존 데이터 파일은 수정하지 않습니다.** 희소 구간 보강은 신규 샤드 파일(`data/generative/native_ko_rare_v8.jsonl`, `data/multiturn/conversations_rare_v8.jsonl`)로만 추가합니다.
- **DPO 변환 (`scripts/export_dpo.py`, v0.8.0~v0.9.0)**: `--stage 1|2|balanced|all`(기본 `balanced`). `--stage all`은 `dist/dpo_stage1_translationese.jsonl`(train 16,586 · 번역투 전용) · `dist/dpo_stage2_sheet_compliance.jsonl`(train 7,108 · 시트 위반 4종 전용) · `dist/dpo_train_balanced.jsonl`(23,694) · `dist/dpo_eval_unseen_balanced.jsonl`(4,911)을 출력합니다(총 28,605페어). 시트 위반 반례 비중은 30.00%(허용 25~35%)로 리밸런싱됩니다.
- **누수 감사 (`scripts/audit_leakage.py`, v0.8.0)**: `python3 scripts/audit_leakage.py --json audit_report.json` — 시트 80/20과 SFT train/eval_unseen 간 완전 일치 중복·문자/어절 3·4-gram 겹침률·최고 유사도 Top-5를 표준 라이브러리만으로 검사합니다. `--threshold`(기본 0.99) 초과 시 경고 + exit code 2.
- **2계층 블라인드 평가셋 (`eval/unseen_60_rubric.jsonl` + `eval/RUBRIC.md`, v0.8.0)**: `eval_unseen` 20시트 × 3상황 = 60건. 1차 `scripts/eval_sheet.py --predictions preds.jsonl --sheet-split eval_unseen` 규칙 채점 + 2차 LLM-as-a-Judge/인간 블라인드 채점(성격 반영도·구어 자연스러움·관계/호흡 일관성·세계관 몰입도 1~5점, `disqualifiers` 즉시 0점).
- **Track A 파일 수 안내**: `data/seed/` 9개 + `data/personas/` 6개 = **15개 파일**(5,000건)입니다.

## v1.0.0 provenance · 교차 검증 · 실무 도구

- **provenance 태깅 기준 (v1.0.0)**: 4개 스키마(`maltu`·`generative`·`multiturn`·`character_sheet`)에서 `human`/`synthetic_edited`/`synthetic_raw` enum을 필수 필드로 검증합니다. 기존 레코드 일괄 추가는 `python3 scripts/migrate_v1_0_0.py --check`로 확인한 뒤 `python3 scripts/migrate_v1_0_0.py`로 적용합니다(idempotent). `scripts/stats.py`가 provenance 분포를 집계하고, `scripts/export_sft.py --provenance`·`scripts/export_hf.py --provenance`로 부분집합만 내보낼 수 있습니다.
- **`validate.py` 교차 규칙 3종 (v1.0.0)**: ① 같은 문장에서 높임 호칭(`…님`: 선생님·고객님·대표님·사장님·원장님 등)을 부르며 반말 어미로 끝내면 오류입니다. 단 `casual_friend`·`casual_blunt`·`casual_playful`·`chat_short`·`teen_casual`·`senior_warm`·`senior_blunt`·`elder_grandma`·`elder_grandpa`·`boss_oldschool`·`dialect_*` 5종, 즉 페르소나·세대·방언상 의도된 15종은 예외입니다(예: 노년층 고객 “사장님, … 주겠니”, 경상도 사투리 “선생님, … 고맙다”). 친족 호칭 3인칭 언급·따옴표 인용·비호격 용법·단독 감탄사는 호칭 충돌로 보지 않습니다. ② 캐릭터 시트의 `allowed_endings`·`forbidden_endings` 중복·접미사 충돌, `allowed_endings`/`self_term`/`target_term`과 `taboo_words`/`forbidden_terms` 충돌을 막습니다. ③ 시트의 `max_sentence_chars`를 넘는 `sample_line`·시트 제약 텍스트는 오류로 차단합니다.
- **조사·치환자 정밀 검사 (`eval_placeholders.py`, v1.0.0)**: 받침 유무에 따른 한글 명사 뒤 조사 오용(`학생를`→`학생을`, `회사으로`→`회사로`, `물으로`→`물로`), 미치환 잔재(`은(는)`·`이(가)`·`을(를)`·`과(와)`·`(으)로`·`{{...}}`·예상치 못한 `{...}`), 대괄호 UI 태그(`[b]`·`[color=red]`) 불일치를 검사합니다. 데이터 추가 후 `python3 scripts/eval_placeholders.py --scan-all`로 전수 스캔하세요.
- **GPU 없는 외부 예측 채점 (`scripts/eval_predictions.py`, v1.0.0)**: 외부 LLM API 응답·붙여 넣은 JSONL을 `eval/unseen_60_rubric.jsonl`에 맞춰 `eval_sheet.py`+`eval_placeholders.py`로 채점합니다. 형식은 `eval/PREDICTIONS_FORMAT.md` 참고. 스모크 픽스처 `tests/fixtures/eval_predictions_smoke.jsonl`은 합성 검증용이며 실제 모델 점수가 아닙니다.
- **게임 엔진용 프롬프트 프리셋 (`scripts/export_game_prompts.py`, v1.0.0/v1.0.1)**: 캐릭터 시트 + 같은 `style`의 대사 3~5개를 하나의 `system_prompt` JSON/Markdown으로 내보냅니다. 추적 샘플은 `examples/game_prompts_sample.json`입니다(v1.0.1부터 `dist/`에서 이동, `--out` 기본값은 하위 호환 유지).
- **누수 감사 기본 임계치 0.92 (v1.0.0)**: `python3 scripts/audit_leakage.py --threshold 0.92 --json eval/leakage_report_v1.json --md eval/LEAKAGE_REPORT.md`. 임계치 이상 32쌍은 `parallel_style_variation` 7 · `punctuation_only_repetition` 3 · `near_duplicate_template_repetition` 22로 분류됩니다.
- **릴리즈 diff (`scripts/release_diff.py`, v1.0.0)**: `--prev-ref v0.9.0`·`--prev-stats`·`--prev-sha256`과 현재 `data/SHA256SUMS`·통계를 비교해 `eval/archive/release_diff_v1.0.0.md` 같은 Markdown 요약을 만듭니다.
- 데이터를 수정할 때마다 `python3 scripts/validate.py`, `python3 -m unittest discover -s tests -v`, `python3 scripts/eval_placeholders.py --scan-all`, `sha256sum -c data/SHA256SUMS`를 돌리세요.

## v1.0.1 인용·HF configs·인간 검수 골든 시트

- **인용 (`CITATION.cff`)**: 저장소 루트 `CITATION.cff`(CFF 1.2.0) — 저자 `Kim Jaehyeon`(`haideloong-cyber`), `CC-BY-4.0`, version `1.0.1`, GitHub·Hugging Face URL.
- **Hugging Face `configs`**: `dataset_card/README.md` YAML frontmatter의 `configs` 13종이 HF 저장소 루트의 실제 JSONL 파일과 1:1 대응합니다. `default`는 `ko_maltu_db.jsonl` train(5,000)입니다.
- **인간 검수 골든 시트 (`eval/human_golden_candidates_styles_108.csv`·`.md`, 36말투 × 3건 = 108건)**: 후보를 사람이 검수해 CSV의 `approved` 열에 `TRUE`/`1`/`yes`/`승인`을 표시하고, 필요하면 `edited_text`에 수정 대사를 적습니다. **승인 표시 없는 행은 절대 `human`으로 바뀌지 않습니다.**
- **반영 스크립트 (`scripts/apply_human_golden.py`)**: `--dry-run`으로 계획 확인 후 적용. 승인된 행만 `provenance: "human"`·`reviewed_by_native: true`(+선택 `text` 교체)로 바꾸고 `data/SHA256SUMS`를 갱신합니다. 승인 0건은 종료 코드 2로 거부, 오류가 있으면 무수정 종료 코드 1, 멱등입니다. 자세한 절차는 `eval/HUMAN_GOLDEN_GUIDE.md`.
- **60건 평가 레퍼런스**: `eval/unseen_60_reference.csv`·`.md`는 `eval/unseen_60_rubric.jsonl`의 읽기/편집용 레퍼런스이며 평가셋 원본을 대체하지 않습니다.
- **후보 재생성**: `python3 scripts/build_human_golden_candidates.py` (최신 여부는 `--check`).
- 데이터 수정 후에는 기존과 같이 `python3 scripts/validate.py`, `python3 -m unittest discover -s tests -v`, `python3 scripts/eval_placeholders.py --scan-all`, `sha256sum -c data/SHA256SUMS`를 돌리세요.

## v1.1.1 전역 품질 규칙 5종 (리뷰 반영)

- **전역 검증 규칙 (`scripts/validate.py`)**: ① `avoid_examples`의 큰따옴표(`"…"` 또는 `“…”`) 구간 중 4자 이상 부분 문자열이 같은 레코드의 정답 발화(`text`·`response`·턴 `text`)에 들어 있으면 오류(정답 인용 누수 금지), ② `응대를 마무리하겠습니다`·`답해드리는 것으로 조치하겠습니다`·`자세히 설명드리겠습니다`·`구체적인 예시를 안내드리겠습니다`·`~라는 내용으로 … 마무리` 등 메타-래퍼 문구 오류, ③ 받침 조사 검사를 `avoid_examples`·`situation`까지 확대(`밤사이`·`특가`·`연이은`과 방언 종결 어미 `-데이`·`-당가`는 오탐 예외), ④ `dialect_gangwon` 등 비제주 방언 발화에 제주 전용 어미(`수다`·`수꽈`·`우다`·`우꽈` 등)가 섞이면 오류, ⑤ `long_horizon`의 `arc_summary`에 적힌 모든 단계가 `turns[].stage`에 최소 1회 등장해야 합니다.
- **`avoid_examples` 작성 규칙**: 정답 발화를 큰따옴표로 인용하지 말고, 응답 설명 대신 그 상황의 문어체/번역투 대조문을 1~2개 쓰세요. 같은 문자열은 전 데이터에서 최대 2회까지만 반복하는 것을 권장합니다(3회 초과시 오류). `python3 scripts/migrate_v1_1_1.py --check`로 전체 위반 현황을 확인할 수 있습니다.
- **추가 검증**: `python3 scripts/validate.py`(6트랙) · `python3 -m unittest discover -s tests -v` · `python3 scripts/eval_placeholders.py --scan-all` · `sha256sum -c data/SHA256SUMS`.

## v1.2.0 품질 규칙 · 하드 네거티브 · human 회귀셋 (리뷰 반영)

- **`avoid_examples` 골격 반복 금지 (`scripts/validate.py` 규칙 10a)**: `avoid_examples`를 레코드 `category`·따옴표 구간·치환자 슬롯(`{player}` 등)·숫자·고유명사풍 호칭을 placeholder로 마스킹한 **문장 골격**으로 봤을 때, 같은 골격이 **한 파일 안에서 5회를 넘으면 오류**입니다. `{category}에 대한 안내가 필요합니다`처럼 카테고리만 바꿔 반복하는 문장은 쓰지 마세요.
- **2단계 상투어 금지 (규칙 10b)**: `문제로 도움이 필요합니다` · `관련 문의를 접수하였습니다` · `도움이 되셨길 바랍니다`가 `avoid_examples`에 들어가면 오류입니다.
- **미묘한 번역투 하드 네거티브 작성법 (P1-1)**: 오답 예시는 그 레코드의 **실제 발화 의미·의도**를 살려 한 곳만 슬쩍 번역투로 틀어 주세요. 주어 남발(`저는`·`나는`·`당신은`), `~하는 것이 가능하다`, `~되어졌다`, `~에 의해`, 불필요한 복수 `-들`, 딱딱한 명사화(`~을 진행하다`·`~에 관한`·`~을 통해`), `당신의`. 확인사살 금지: 응답 설명 메타-래퍼·상투어·정답 인용·조사 오류는 오류입니다.
- **과장된 사투리 밈 남용 금지 (규칙 10c)**: `~잉`·`~당께요`·`~당께`·`~랑께` 같은 밈 종결은 해당 방언 스타일(`dialect_jeolla`) 밖에서 쓰거나 한 레코드에 2회 이상 쓰면 **하드 오류**입니다. 방언 스타일 안의 사용도 파일당 6건을 넘으면 경고가 뜹니다(자연스러운 `-여`·`-그려`·`-라우`·`-구만` 등을 우선).
- **`email` 채널 인사·맺음말 (규칙 10d, 경고)**: `channel: "email"` 레코드는 `안녕하세요`·`…님` 같은 인사와 `감사합니다`·`부탁드립니다`·`…바랍니다` 같은 맺음말을 갖추는 것을 권장합니다(대표 발화 1건 설계라 하드 오류 아님, 경고로 집계).
- **실제 대사 실패 회귀셋 (P2)**: 게임·소설을 쓰다가 사람이 직접 고친 **"AI가 어색하게 쓴 문장 → 고친 문장"** 쌍은 `data/human_regression/<이름>.jsonl`에 `schema/human_regression.schema.json` 형식으로 넣습니다(`provenance: "human"` 고정, `ai_text != human_text`, `id`는 `hr0001`~). **가짜 `human` 금지** — 실제로 사람이 고친 쌍만. 자세한 절차는 `eval/HUMAN_REGRESSION_GUIDE.md`, 형식 템플릿은 `examples/human_regression_template.jsonl`(데이터 아님). `validate.py`가 `data/human_regression/*.jsonl`을 자동 발견해 검증합니다.
- **마이그레이션**: `scripts/migrate_v1_2_0.py`(`--check`로 변경 예정 확인, idempotent) — v1.1.1 골격 반복 항목을 하드 네거티브로 교체하고 Track E 47레코드·방언 밈 정리를 재현합니다.
- **추가 검증**: `python3 scripts/validate.py`(6트랙 + human 회귀셋) · `python3 -m unittest discover -s tests -v` · `python3 scripts/eval_placeholders.py --scan-all` · `sha256sum -c data/SHA256SUMS`.

## v1.3.2 문서·감사·검수 시트 규칙 (데이터 무변경)

- **문서 위치**: 저장소 첫 안내는 `README.md`(개요·퀵스타트), 버전별 패치노트는 `CHANGELOG.md`, 상세 데이터 레퍼런스는 `docs/DATA_REFERENCE.md`, 상세 도구 사용법은 `docs/TOOLS.md`입니다. 패치노트·구버전 수치를 README에 다시 쌓지 말고 해당 문서에 추가하세요.
- **빠른 검수 시트**: `eval/human_golden_quick30.csv`·`.md` — 핵심 말투 10종 × 3건 = 30건. 108건 시트와 같은 열 구성을 가지므로 `python3 scripts/apply_human_golden.py --input eval/human_golden_quick30.csv --dry-run`으로 승인 가드부터 확인하세요. `approved`가 빈칸인 행은 절대 반영되지 않습니다. 재생성은 `python3 scripts/build_human_golden_quick30.py`(`--check`로 최신 확인).
- **감사 기준선**: `eval/archive/QUALITY_AUDIT_v1.3.2.md`의 `email` 인사·맺음말(204/313 둘 다 없음) · `style_shift` 998/1,040(96.0%) · 텍스트 단위 `polite_warm` 1,075 vs `casual_blunt` 307 수치는 v1.3.2 고정 기준선입니다. 데이터를 고칠 때는 이 수치 변화를 함께 기록하세요.

## v1.3.1 반말·존댓말·사투리 자연스러움 규칙

- **반말 말투 턴의 존댓말 종결 금지 (`scripts/validate.py` 규칙 12a)**: 멀티턴·긴 호흡 `turns`에서 `casual_friend`·`casual_playful`·`casual_blunt` 턴은 반말이어야 합니다. `입니다`·`습니다`·`세요`·`요`·`네요`·`할게요`·`드릴게요`·`감사합니다`·`죄송합니다`·`주세요`·`주십시오` 등 존댓말로 끝나면 **하드 오류**입니다(`ㅋㅋ`·`ㅎㅎ`·`~`·문장부호는 떼고 판정). 동료·이웃·회원·고객·업체처럼 정중한 말이 자연스러운 상대라면 문장을 그대로 두고 턴 `style`을 `polite_warm`·`polite_neutral`·`formal_soft`로 바로잡으세요. relabel 뒤 대화 전체가 한 스타일이 되면 `style_shift:false`로 맞춥니다.
- **사물 존칭 금지 (규칙 12b)**: `확인되셨`·`결제되셨`·`주문되셨`·`예약되셨`·`품절되셨`·`마감되셨`·`접수되셨`처럼 사물에 `되+시`를 붙이면 **하드 오류**입니다. `확인되셨나요?` → `확인하셨나요?`로 씁니다. 번역투 `당신의`/`그녀의`/`그들의`는 비사극 말투에서 쓰지 마세요.
- **방언 인사 충돌 금지 (규칙 12c)**: `dialect_*` 발화에서 `안녕하세요` 뒤에 반말(`잘 부탁한다`·`금방 옮기겠다` 등)이 이어지면 **하드 오류**입니다. 팀장님·부장님·사장님·선생님·선배님·고객·업체에게는 지역 사투리 결을 살린 정중한 말투(`~했어여?`·`~주쇼`·`~하십니꺼?`·`~주이소`·`~하시우`)를 쓰고, 사투리 표지가 하나도 없는 표준어 문장도 피하세요. 과장된 밈 종결(`~당께요`·`~드래요`·제주 어미 교차)은 금지입니다(규칙 9d·10c).
- **마이그레이션**: `scripts/migrate_v1_3_1.py`(`--check`로 변경 예정 확인, idempotent) — 멀티턴 반말/존댓말 정리, dialect 271발화 재작성, 사물 존칭·번역투 수정을 재현합니다.
- **추가 검증**: `python3 scripts/validate.py`(6트랙 + human 회귀셋 + 규칙 12) · `python3 -m unittest discover -s tests -v` · `python3 scripts/eval_placeholders.py --scan-all` · `sha256sum -c data/SHA256SUMS`.

## v1.3.0 AI 회귀 거절문 보존 · 한국어 오타/중복 어절 금지

- **AI 회귀 거절문 보존 (`scripts/validate.py` 규칙 11a)**: `data/generative/in_character_refusal_v9.jsonl`의 모든 레코드는 `avoid_examples`를 2개 이상 유지해야 하고, 각 항목이 AI/어시스턴트 회귀 또는 탈캐릭터(OOC) 대조 표지를 포함하며, 레코드마다 최소 1개는 강한 AI 회귀 표지(`AI`·`인공지능`·`언어 모델`·`어시스턴트`·`챗봇`·`시스템 프롬프트/지침`·`학습 데이터`·`가이드라인`·`챗GPT`·`프로그래밍 언어`)를 가져야 합니다. 자동 보일러플레이트 치환으로 이 대조 신호를 덮어쓰면 **하드 오류**입니다.
- **한국어 활용 오타 금지 (규칙 11b)**: 비-방어(adversarial 제외) 파일의 `text`·`avoid_examples`·`situation`·`intent`·턴 `text`·`response`·`base_text`에 `뵙니`가 있으면 **하드 오류**입니다(`뵈니까`로 씁니다).
- **사고성 인접 중복 어절 금지 (규칙 11c)**: 같은 어절이 바로 두 번 반복되면(`요청 요청`, `거래 거래` 등) **하드 오류**입니다. `대박 대박`·`진짜 진짜`·`잠깐 잠깐`·`뭔데 뭔데`·`간다 간다`·`괜차나 괜차나`·`정말 정말`·`빨리 빨리` 같은 의도적 반복 표현은 허용합니다. 카테고리 이름 자체를 만들 때도 `중고거래 거래 확정`처럼 같은 명사를 겹치지 마세요(`중고거래 확정`).
- **상투어 어미·접두·이중 수동 회피**: `avoid_examples`는 `확인해 주시기 바랍니다.`·`회신해 주시기 바랍니다.` 같은 3단어 어미 프레임을 한 곳에 몰리게 쓰지 말고(전 코퍼스 상한 120회, `migrate_v1_3_0.py` 기준), `지금 제 상태는`·`이번 연락의 목적은`·`현재 필요한 사항은` 접두와 `~되어졌`/`~되어집`/`~안내를 진행하고자`/`진행하고자 합니다`·이중 목적어 `…를 …을 진행` 같은 기계적 상투어를 쓰지 마세요.
- **마이그레이션**: `scripts/migrate_v1_3_0.py`(`--check`로 변경 예정 확인, idempotent) — AI 회귀 거절문 복원, `뵙니`·중복 어절·`g4003` 정리, 상투어/이중 수동 `avoid_examples` 5,662개 항목(4,473레코드) 재작성을 재현합니다. `short_reactions_v9`의 AI 회귀 키워드 4종 불변식은 유지합니다.
- **추가 검증**: `python3 scripts/validate.py`(6트랙 + human 회귀셋 + 규칙 11) · `python3 -m unittest discover -s tests -v` · `python3 scripts/eval_placeholders.py --scan-all` · `sha256sum -c data/SHA256SUMS`.

## v1.2.1 스플라이스 금지 규칙 · 지정 문구 정리

- **기계적 스플라이스 금지 (`scripts/validate.py` v1.2.1 규칙)**: `avoid_examples`에 ① `category` 원문 + `에 대해 말씀드리면`·`에 관한 말씀을 드리면`·`을 통해 말씀드리면`·`를 통해 말씀드리면`·`이 연락을 통해`·`이 메시지를 통해` 같은 기계적 삽입문을 붙이거나, ② `text` 본문 80% 이상을 그대로 두고 앞에 `저는`·`나는`·`당신은`만 덧붙이면 **하드 오류**입니다. 오답 예시는 원문을 복사해 접두·삽입하지 말고, 실제 구문 변환(`~하는 것이 가능하다`·`~되어졌다`·`~에 의해`·`-들`·`~을 진행하다`·`~에 관한`)으로만 자연스럽게 만드세요.
- **`long_horizon` 자기 호출 금지**: 화자 A의 대사가 `participants[0]`(A 자기 이름)로 시작하면 하드 오류입니다. 상대(B) 이름을 불러야 합니다(`lh0003` Turn 1: `도현아, 오늘은 같이…`).
- **마이그레이션**: `scripts/migrate_v1_2_1.py`(`--check`로 변경 예정 확인, idempotent) — v1.2.0 기계적 스플라이스 `avoid_examples` 3,375항목(2,920레코드 · 28개 파일)을 실제 구문 변환·깨끗한 문어체 프레임으로 재작성하고 `…대응이 필요하다고 판단됩니다` 상투어를 제거합니다. `scripts/migrate_v1_2_0.py`의 접두·삽입 버그 3개도 v1.2.1에서 수정했습니다.
- **추가 검증**: `python3 scripts/validate.py`(6트랙 + human 회귀셋) · `python3 -m unittest discover -s tests -v` · `python3 scripts/eval_placeholders.py --scan-all` · `sha256sum -c data/SHA256SUMS`.

## v1.1.0 신규 트랙(D·E·F) · 검수 폼 · Python 래퍼

- **JSONL을 직접 편집하지 않아도 제보 가능**: 어색한 문장을 발견하면 [검수·수정 제보 Issue Form](../../issues/new?template=review-fix.yml) (`.github/ISSUE_TEMPLATE/review-fix.yml`)을 쓰세요. 대상 스타일 선택(36종 + 기타)·선택 레코드 ID·어색한 문장·고친 문장·선택 사유만 채우면 됩니다. 관리자가 확인 후 데이터에 반영합니다.
- **Track D · `long_horizon` (긴 호흡 8~12턴 시나리오)**: `data/multiturn/long_horizon_v11.jsonl` — `id`(`lh0001`~), `sheet_id`, `style`(응답자 B의 시트 말투), `turns`(8~12턴, A/B 교대), 턴별 `emotion`·`tension`·`affection`(0~10 정수)·`stage`(낯섦/탐색/호감/신뢰/의지/돈독함)·`text`, `arc_summary`, `avoid_examples`. 호감도는 대화 전체에서 최소 3개 이상의 다른 값·2 이상의 변화 폭을 가져야 하고, B의 모든 턴이 시트의 금기어·호칭·허용/금지 어미·`max_sentence_chars`를 지켜야 합니다(`schema/long_horizon.schema.json`). 기존 `multiturn` 2~4턴 대화와 분리되어 SFT/HF의 기존 멀티턴 병합 카운트에는 섞지 않습니다.
- **Track E · `emotion_matrix` (감정 변주 매트릭스)**: `data/emotion_matrix/emotion_matrix_v11.jsonl` — `group_id`(`em0001`~) 당 같은 `style`·`intent_code`·`intent`를 5감정(`calm`/`urgent`/`cynical`/`angry`/`playful` ↔ `평온`/`다급`/`냉소`/`분노`/`장난`)으로 각각 1건씩 변주합니다. `id == {group_id}_{emotion}`, 그룹당 정확히 5감정, 감정별 `emotion_ko` 매핑, `(style, intent_code)` 그룹 중복 금지(`schema/emotion_matrix.schema.json`).
- **Track F · `adversarial` (거친 입력 방어 스트레스 테스트)**: `data/adversarial/noise_oof_defense_v11.jsonl` — `attack_type` 5종(`typo`/`slang`/`code_mix`/`out_of_world`/`persona_break`)을 모두 포함해야 하며, `user_input`(거친 입력)·`response`(캐릭터 방어 응답)·`defense_strategy`·`sheet_id`를 담습니다. `response`는 해당 시트의 금기어·호칭·허용/금지 어미·최대 문장 길이를 전부 지켜야 합니다(`schema/adversarial.schema.json`).
- **`avoid_examples` 복붙 금지 (v1.1.0 회귀 게이트)**: 전 데이터에서 동일한 `avoid_examples` 문자열이 **3회를 초과해 반복되면 `validate.py`가 오류**로 막고, `…에 대해 말씀드리는 것입니다.`·`…관련 처리를 요청드리는 것입니다.` 보일러플레이트 접미사도 금지합니다. 반드시 해당 발화만의 어색함·번역투를 1~2개 적으세요(다른 레코드와 똑같은 문장 재사용 금지).
- **페르소나·화자 일관성 규칙**: `persona: "친절한 상담원"`은 `style: customer_support` 레코드에만 허용됩니다. 상담원이 아닌 장면에는 장면에 맞는 페르소나를 쓰세요. 멀티턴에서는 **같은 화자가 방언 스타일과 표준어 스타일을 섞지 마세요**(예: A가 1턴 표준어 → 3턴 경상도 사투리로 바뀌는 것은 오류). 감정·상황과 화자의 발화가 역전되지 않도록(사과하는 응답자인데 `emotion: 화남` 항의 메타데이터가 붙는 등) 확인하세요.
- **Python 래퍼·CLI**: `pyproject.toml` + `ko_maltu/`(표준 라이브러리 전용, 외부 의존성 0). `python3 -m ko_maltu list-styles|sheet <style|sheet_id>|prompt <style|sheet_id> [--emotion calm] [--k 3] [--json]|stats [--json]` 또는 `pip install -e .` 후 `ko-maltu ...`. 데이터 경로는 `KO_MALTU_DATA_DIR`로 지정합니다. API는 `get_sheet`, `list_styles`, `get_fewshot_examples`, `get_taboo_words`, `get_avoid_examples`, `get_prompt_bundle`, `get_stats`입니다.
- **추가 검증**: `python3 scripts/validate.py`(6트랙), `python3 -m unittest discover -s tests -v`, `python3 scripts/eval_placeholders.py --scan-all`, `sha256sum -c data/SHA256SUMS`.

## 절대 넣으면 안 되는 것

- 실명, 전화번호, 이메일, 집 주소 등 개인정보
- 웹소설·드라마·방송·커뮤니티 댓글을 그대로 복사한 문장 (저작권 침해)
- 혐오·차별·과도한 욕설
- 검증하지 않은 LLM 출력 원문 그대로 붙여넣기
- **가짜 `provenance: "human"`** — AI가 생성·수정한 문장을 `human`이나 `data/human_regression/` 회귀쌍으로 적는 것

## 검수 기준

- 소리 내어 읽었을 때 한국인이 실제로 쓸 법한 호흡인가?
- `avoid_examples`에 흔한 AI 번역투 예시를 1개 이상 적었는가? (서로 다른 예시여야 하며, 같은 문자열 4회 이상 반복 금지 · 같은 문장 골격이 한 파일에서 6회 이상 반복 금지 · 2단계 상투어 금지 · v1.2.0 규칙 10)
- 같은 `group_id` 안에서 의도(정보량)가 크게 틀어지지 않았는가?

## `verified`와 `reviewed_by_native`의 의미

- **`verified: true`** — 기여자가 위 검수 기준에 맞춰 **스스로 검수(자가 검수)**했고 검증기를 통과했다는 뜻입니다.
  교차 검수나 원어민 검수를 뜻하지 않습니다.
- **`reviewed_by_native: true`** (선택 필드) — 해당 방언·캐릭터 말투를 **그 권역/성향의 원어민·구사자가 직접 검수**했을 때만 표시합니다.
  필드가 없거나 `false`이면 아직 원어민 검수 기록이 없다는 뜻입니다. 근거 없이 `true`를 붙이지 마세요.
- 원어민 검수를 받은 레코드가 추가되면 PR 설명에 검수자 유형(예: 경상도 출신 화자)을 적어 주세요.

## 스키마·검증 안내

- 스키마: `schema/maltu.schema.json`(트랙 A), `schema/generative.schema.json`(트랙 B), `schema/multiturn.schema.json`(트랙 C), `schema/long_horizon.schema.json`(트랙 D, v1.1.0), `schema/emotion_matrix.schema.json`(트랙 E, v1.1.0), `schema/adversarial.schema.json`(트랙 F, v1.1.0), `schema/character_sheet.schema.json`(v0.7.0 캐릭터 시트) — 공통 JSON Schema draft 2020-12
- v1.2.0 회귀셋 스키마: `schema/human_regression.schema.json` (`data/human_regression/*.jsonl` — 현재 0건, `provenance: "human"` 전용 · `eval/HUMAN_REGRESSION_GUIDE.md`)
- 검증기: `scripts/validate.py` — `data/` 하위 폴더를 보고 6트랙으로 자동 라우팅해 `type`, `required`, `enum`, `minLength`, `maxLength`, `pattern`, `items`, `minItems`, `maxItems`, `uniqueItems`, `additionalProperties`를 모두 검사합니다. 트랙 A는 `id == {group_id}_{style}`, `base_text != text`, 중복 `id`·`(group_id, style)`·`text`, 그룹 내 `domain`/`category` 일관성(및 예외 그룹 제외 `situation`/`base_text` 일관성)을 확인합니다. 트랙 B·C는 중복 `id`·중복 `text`(트랙 C는 턴별), 번역투 금지어, `verified: true`, 턴 번호 연속성·화자 A/B 교대를 검사하고, 트랙을 넘어 `id`·발화 `text`가 겹치지 않는지도 확인합니다. `relationship`(화자 관계)은 페르소나·아키타입·말투에 따라 그룹 안에서 달라지는 것이 허용됩니다.
- 단위 테스트: `tests/test_validate.py`, `tests/test_eval_style.py`, `tests/test_v04_tracks.py`, `tests/test_v07_sheets_dpo.py`, `tests/test_v08_quality.py`, `tests/test_v09_practical.py`, `tests/test_v1_0_0.py`, `tests/test_v1_0_1.py`, `tests/test_v1_1_0.py`, `tests/test_v1_1_1.py`, `tests/test_v1_2_0.py`, `tests/test_v1_2_1.py`, `tests/test_v1_3_0.py`, `tests/test_v1_3_1.py`, `tests/test_v1_3_2.py` (표준 `unittest`, `pytest`에서도 실행 가능 · v1.3.2 기준)
- 통계: `python3 scripts/stats.py` (3트랙 요약·tension 분포·style_shift 비율)
- 경량 평가 하네스: `python3 scripts/eval_style.py --self-test` / `--predictions preds.jsonl` (리라이트 트랙 5,000건 대상 · `avoid_examples` 회피율·스타일 어미 적합도·`base_text` 복사 회피율)
- LoRA SFT 변환: `python3 scripts/export_sft.py --format openai|sharegpt --tracks rewrite,generative,multiturn --out dist/sft_openai.jsonl`
- 시트 주입 SFT (v0.7.0): `python3 scripts/export_sft.py --format openai --with-sheet --sheet-split train|eval_unseen|all --sheet-format text|json --out dist/sft_sheet_train_openai.jsonl`
- DPO 변환 (v0.8.0~v0.9.0): `python3 scripts/export_dpo.py --stage 1|2|balanced|all --sheet-split train|eval_unseen|all` → `dist/dpo_stage1_translationese.jsonl`(16,586) · `dist/dpo_stage2_sheet_compliance.jsonl`(7,108) · `dist/dpo_train_balanced.jsonl`(23,694) · `dist/dpo_eval_unseen_balanced.jsonl`(4,911)
- 치환자·조사 검증 (v0.9.0~v1.0.0): `python3 scripts/eval_placeholders.py --self-test` / `--scan-all` / `--predictions preds.jsonl --json report.json`
- v1.0.0 전체 검증 순서: `python3 scripts/validate.py` → `python3 -m unittest discover -s tests -v` → `python3 scripts/stats.py` → `python3 scripts/eval_placeholders.py --scan-all` → `python3 scripts/audit_leakage.py --threshold 0.92 --json eval/leakage_report_v1.json --md eval/LEAKAGE_REPORT.md` → `python3 scripts/release_diff.py --prev-ref v0.9.0 --to-version v1.0.0 --out eval/archive/release_diff_v1.0.0.md`
- 소형 모델 베이스라인 (v0.9.0, 미실행 TBD): `python3 eval/run_baseline.py --dry-run` / `eval/BENCHMARK.md`
- 누수 감사 (v0.8.0): `python3 scripts/audit_leakage.py --json audit_report.json` (`--threshold` 기본 0.99)
- 시트 자동 채점 (v0.7.0): `python3 scripts/eval_sheet.py --self-test` / `--predictions preds.jsonl --json report.json`
- 2계층 블라인드 평가셋 (v0.8.0): `eval/unseen_60_rubric.jsonl` (60건) + `eval/RUBRIC.md`

## 라이선스 범위

- **데이터(`data/`, 병합본 `dist/ko_maltu_db.*`)** 및 **문서(`*.md`, `dataset_card/`)**: [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/) — 출처(`ko-maltu-db`)를 표기하면 상업적 이용을 포함해 자유롭게 사용·수정·재배포할 수 있습니다.
- **코드·스키마·테스트(`scripts/`, `schema/`, `tests/`)**: MIT License

기여하신 데이터와 문서는 위 라이선스로 배포되는 데 동의하는 것으로 간주합니다.
