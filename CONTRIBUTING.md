# 기여 가이드 (`CONTRIBUTING.md`)

`ko-maltu-db`는 실제 사람이 입 밖으로 내뱉거나 카톡으로 보낼 법한 **자연스러운 한국어 말투**를 함께 모으는 저장소입니다.

## 추가하는 방법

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
   sha256sum data/seed/*.jsonl data/personas/*.jsonl > data/SHA256SUMS
   sha256sum -c data/SHA256SUMS
   ```
6. 검증이 통과하면 Pull Request를 열어 주세요.

## 절대 넣으면 안 되는 것

- 실명, 전화번호, 이메일, 집 주소 등 개인정보
- 웹소설·드라마·방송·커뮤니티 댓글을 그대로 복사한 문장 (저작권 침해)
- 혐오·차별·과도한 욕설
- 검증하지 않은 LLM 출력 원문 그대로 붙여넣기

## 검수 기준

- 소리 내어 읽었을 때 한국인이 실제로 쓸 법한 호흡인가?
- `avoid_examples`에 흔한 AI 번역투 예시를 1개 이상 적었는가? (서로 다른 예시여야 함)
- 같은 `group_id` 안에서 의도(정보량)가 크게 틀어지지 않았는가?

## `verified`와 `reviewed_by_native`의 의미

- **`verified: true`** — 기여자가 위 검수 기준에 맞춰 **스스로 검수(자가 검수)**했고 검증기를 통과했다는 뜻입니다.
  교차 검수나 원어민 검수를 뜻하지 않습니다.
- **`reviewed_by_native: true`** (선택 필드) — 해당 방언·캐릭터 말투를 **그 권역/성향의 원어민·구사자가 직접 검수**했을 때만 표시합니다.
  필드가 없거나 `false`이면 아직 원어민 검수 기록이 없다는 뜻입니다. 근거 없이 `true`를 붙이지 마세요.
- 원어민 검수를 받은 레코드가 추가되면 PR 설명에 검수자 유형(예: 경상도 출신 화자)을 적어 주세요.

## 스키마·검증 안내

- 스키마: `schema/maltu.schema.json` (JSON Schema draft 2020-12)
- 검증기: `scripts/validate.py` — `type`, `required`, `enum`, `minLength`, `maxLength`, `pattern`, `items`, `minItems`, `maxItems`, `uniqueItems`, `additionalProperties`를 모두 검사하고, `id == {group_id}_{style}`, `base_text != text`, 중복 `id`·`(group_id, style)`·`text`, 그룹 내 `domain`/`category` 일관성(및 예외 그룹 제외 `situation`/`base_text` 일관성)을 확인합니다. `relationship`(화자 관계)은 페르소나·아키타입·말투에 따라 그룹 안에서 달라지는 것이 허용됩니다.
- 단위 테스트: `tests/test_validate.py`, `tests/test_eval_style.py` (표준 `unittest`, `pytest`에서도 실행 가능)
- 통계: `python3 scripts/stats.py`
- 경량 평가 하네스: `python3 scripts/eval_style.py --self-test` / `--predictions preds.jsonl` (`avoid_examples` 회피율·스타일 어미 적합도·`base_text` 복사 회피율)

## 라이선스 범위

- **데이터(`data/`, 병합본 `dist/ko_maltu_db.*`)** 및 **문서(`*.md`, `dataset_card/`)**: [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/) — 출처(`ko-maltu-db`)를 표기하면 상업적 이용을 포함해 자유롭게 사용·수정·재배포할 수 있습니다.
- **코드·스키마·테스트(`scripts/`, `schema/`, `tests/`)**: MIT License

기여하신 데이터와 문서는 위 라이선스로 배포되는 데 동의하는 것으로 간주합니다.
