# 실제 대사 실패 사례 → `human` 회귀셋 모으기 가이드 (v1.2.0)

`ko-maltu-db`는 지금까지 **AI가 생성·수정하고 파이프라인 검수를 거친 합성 데이터**(`provenance: "synthetic_edited"`)만 담고 있습니다. v1.2.0에서 만든 **회귀셋 스캐폴드**는, 게임·소설·대화 작성에 이 데이터셋을 실제로 써 보다가 **사람이 직접 고친 "AI가 어색하게 쓴 문장 → 내가 고친 문장" 쌍**을 모아 두는 자리입니다.

- 스키마: `schema/human_regression.schema.json`
- 폴더: `data/human_regression/` (`README.md` 참고 — 회귀쌍 0건, v1.5.1부터 검수 108건 골든 스냅샷 `golden_108_v1.5.1.jsonl`(record_type `human_golden`, 별도 스키마)이 같은 폴더에 있음)
- 형식 템플릿(데이터 아님): `examples/human_regression_template.jsonl`
- 검증: `python3 scripts/validate.py` (자동 발견·검사) / `python3 scripts/stats.py` (건수 표시)

> ⚠️ **가짜 `human` 금지** — AI가 만든 문장을 다듬어 붙인 것이 아니라, **사람이 실제로 어색해서 고친 쌍**만 넣습니다. `provenance`는 `"human"` 고정이며, 검증기가 다른 값을 거부합니다. 승인·반영 절차는 이 문서가 아니라 `eval/HUMAN_GOLDEN_GUIDE.md`(기존 108건 골든 시트 승인)와 별개입니다.

## 왜 모으나

지금까지의 `avoid_examples`·하드 네거티브는 **합성 문장**입니다. 실제로 게임 대사를 쓰다 보면 합성으로는 안 잡히는 구멍이 나옵니다. 예: 호칭·조사·말투가 섞인 문장, 세계관에 맞지 않는 말, 지나친 번역투, 실제 플레이어 반응을 못 살린 대사 등. 이런 **실제 실패 사례 30~50건**이 모이면:

1. `avoid_examples`·DPO 하드 네거티브로 승격해 같은 실수를 줄일 근거가 됩니다.
2. `scripts/validate.py`에 새 교차 규칙을 넣을 때 **회귀 테스트 케이스**로 쓰입니다.
3. `reason` 분포를 보면 어떤 유형(`translationese`·`unnatural_ending`·`wrong_honorific`·`dialect_mismatch`·`placeholder_josa`·`word_choice`·`other`)을 먼저 손볼지 우선순위가 보입니다.

## 언제 기록하나

- 게임 대사·툴팁·스토리 텍스트를 쓰다가 **"이건 사람이 안 쓸 문장이다"** 하고 직접 고쳤을 때
- 소설·시나리오 윤문 중에 AI 초안을 고쳤을 때
- 챗봇·고객 응대 문안을 실제로 다듬었을 때
- **한 번의 수정 = 한 쌍** (`ai_text` → `human_text`). 굳이 길게 쓰지 말고, 고치기 전 문장과 고친 뒤 문장을 그대로 적습니다.

## 수집 규칙 (30~50건 목표)

| 항목 | 규칙 |
| --- | --- |
| `id` | `hr0001`부터 차례대로 (`^hr[0-9]{4}$`). 파일을 넘어 고유. |
| `record_type` | `"human_regression"` 고정 |
| `style` | 어색함이 나온 말투 36종 중 하나 (`casual_friend`, `historical_gentle`, `dialect_jeolla` …) |
| `domain` | 도메인 16종 중 하나 (`greeting`, `work`, `social` …) |
| `channel` | `spoken` / `chat` / `email` / `comment` |
| `situation` | 어떤 장면의 대사였는지 한두 문장 (4~300자). **필수** — 나중에 같은 장면을 다시 검증할 수 있게. |
| `ai_text` | AI(또는 초안)가 어색하게 쓴 원래 문장. **고치기 전 원문 그대로.** |
| `human_text` | 사람이 직접 고친 최종 문장. `ai_text`와 달라야 하며, 최소 한 곳은 실제로 달라져야 함. |
| `reason` | `translationese`(번역투) · `unnatural_ending`(어미·문장 끝 어색) · `wrong_honorific`(호칭·높임 어긋) · `dialect_mismatch`(방언·표준어 섞임) · `placeholder_josa`(치환자·조사) · `word_choice`(단어 선택) · `other` |
| `note` | 선택. 왜 고쳤는지, 어떤 규칙으로 막을지 메모. |
| `source` | `game_writing` / `novel_writing` / `chat` / `email` / `other` |
| `provenance` | **`"human"`** 고정 (사람이 직접 고친 쌍) |
| `reviewed_by_native` | 선택. 해당 말투·방언 구사자가 확인했을 때만 `true` |
| `verified` | `true` 고정 |

### 좋은 예 / 피할 예

- 👍 **한 번에 한 쌍**: `ai_text` = 고치기 전, `human_text` = 고친 뒤. 두 문장 모두 실제로 쓰인 것.
- 👍 `reason`은 하나만 골라도 됩니다. 여러 이유면 가장 큰 이유를 적고 `note`에 나머지를 적습니다.
- 🚫 AI에게 "이 문장 고쳐 줘" 하고 받은 결과를 그대로 `human`으로 넣지 마세요 (그건 AI 수정 = 합성).
- 🚫 실명·연락처·주소 등 개인정보, 외부 저작물을 그대로 옮긴 문장, 욕설·혐오 표현이 들어간 쌍은 넣지 마세요.
- 🚫 형식이 궁금해서 실제로 쓰지 않은 문장을 채워 넣지 마세요. 형식은 `examples/human_regression_template.jsonl`로 확인합니다.

## 파일 만들기

`data/human_regression/` 아래에 JSONL 파일을 하나 만듭니다(UTF-8, 한 줄에 JSON 1개).

```bash
# 예: data/human_regression/game_writing_v1.jsonl
{"id":"hr0001","record_type":"human_regression","style":"casual_friend","domain":"schedule","channel":"chat","situation":"친구와 주말 약속을 잡는 장면","ai_text":"나는 주말에 너와 만나는 것이 가능하다.","human_text":"주말에 만날래?","reason":"translationese","note":"주어·번역투 제거","source":"game_writing","provenance":"human","verified":true}
```

형식 템플릿은 `examples/human_regression_template.jsonl`에 있습니다(데이터셋에 포함되지 않음).

## 검증

```bash
python3 scripts/validate.py        # data/human_regression/*.jsonl 자동 발견·검사
python3 scripts/stats.py           # human_regression 건수 별도 표시
python3 -m unittest discover -s tests
```

`scripts/validate.py`는 이 폴더의 레코드 중 `record_type: "human_regression"`인 쌍에 대해 아래를 **하드 오류**로 막습니다(`record_type: "human_golden"` 골든 스냅샷은 `schema/human_golden_regression.schema.json`으로 별도 검증 + 정규 데이터 108건 `text`·`style`·`channel`·`domain`·`situation` 일치 교차 검증).

- 스키마 위반(필수 필드·enum·길이·패턴)
- `provenance`가 `"human"`이 아닌 경우
- `ai_text == human_text` (고친 것이 없음)
- `id` 중복, 같은 `(ai_text, human_text)` 쌍 중복
- `verified`가 `true`가 아닌 경우

이 폴더의 파일 수·건수는 본 데이터 10,866건·39개 파일 카운트와 분리해 셉니다.

## 모은 뒤

1. 30~50건이 쌓이면 쌍을 `reason`별로 세어 어떤 유형이 많은지 봅니다.
2. 많은 유형부터 `avoid_examples` 하드 네거티브·검증 규칙·테스트에 반영합니다.
3. 반영한 뒤에도 `human_regression` 쌍은 **지우지 않고** 회귀 테스트로 남겨 둡니다.

> 이 회귀셋은 `eval/HUMAN_GOLDEN_GUIDE.md`의 **골든 후보 108건 승인 시트**(기존 레코드의 `provenance`를 사람 승인으로 바꾸는 절차)와는 별개입니다. 회귀쌍은 **새 레코드(고치기 전/후 쌍)**이고, 골든 시트는 **기존 레코드 승인**입니다.
