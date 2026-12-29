# `data/human_regression/` — 실제 대사 실패 사례 회귀셋 (v1.2.0)

**이 폴더는 실제로 사람이 고친 문장 쌍이 생겼을 때만 채웁니다. 회귀쌍(`record_type: "human_regression"`)은 현재 0건입니다.** v1.5.1부터 사람 검수 108건(36개 스타일 × 3건)의 골든 회귀 스냅샷 `golden_108_v1.5.1.jsonl`(`record_type: "human_golden"`, `schema/human_golden_regression.schema.json`, `scripts/build_human_golden_regression.py`)이 같은 폴더에 함께 있습니다 — 정규 데이터 `text`·`style`·`channel`·`domain`·`situation`과 108/108 일치를 `scripts/validate.py`가 교차 검증합니다.

게임·소설·대화 작성에 `ko-maltu-db`를 쓰다가 **"AI가 어색하게 쓴 문장 → 내가 직접 고친 문장"** 쌍이 30~50개쯤 모이면, 이 폴더에 JSONL 한 파일(`pairs.jsonl` 또는 `game_v1.jsonl` 등)로 떨어뜨려 주세요. `scripts/validate.py`가 자동으로 찾아 스키마와 규칙을 검사합니다.

> ⚠️ **가짜 `provenance: "human"` 금지** — AI가 생성·수정한 문장을 `human`으로 넣지 마세요. 이 폴더의 레코드는 사람이 실제로 작성한 쌍에만 씁니다. 형식만 확인하고 싶다면 `examples/human_regression_template.jsonl`을 보세요(데이터셋에는 포함되지 않습니다).

## 레코드 형식

스키마: `schema/human_regression.schema.json` (JSON Schema draft 2020-12)

한 줄에 하나씩, 아래 필드가 모두 필요합니다.

| 필드 | 필수 | 설명 |
| --- | --- | --- |
| `id` | ✅ | `hr0001` 형식의 고유 ID (`^hr[0-9]{4}$`) |
| `record_type` | ✅ | `"human_regression"` 고정 |
| `style` | ✅ | 어색함이 나온 말투(36종 enum) |
| `domain` | ✅ | 도메인 16종 enum |
| `channel` | ✅ | `spoken` / `chat` / `email` / `comment` |
| `situation` | ✅ | 어떤 장면의 대사였는지 (4~300자) |
| `ai_text` | ✅ | AI(또는 초안)가 어색하게 쓴 원래 문장 |
| `human_text` | ✅ | 사람이 직접 고친 최종 문장 (`ai_text`와 달라야 함) |
| `reason` | ✅ | `translationese` / `unnatural_ending` / `wrong_honorific` / `dialect_mismatch` / `placeholder_josa` / `word_choice` / `other` |
| `note` | – | 더 자세한 메모 (선택) |
| `source` | ✅ | `game_writing` / `novel_writing` / `chat` / `email` / `other` |
| `provenance` | ✅ | `"human"` 고정 — 사람이 직접 쓴 쌍 |
| `reviewed_by_native` | – | 해당 말투·방언 구사자가 확인했을 때만 `true` |
| `verified` | ✅ | `true` 고정 |

### 예시 (형식만 참고용)

```json
{"id":"hr0001","record_type":"human_regression","style":"casual_friend","domain":"schedule","channel":"chat","situation":"친구와 주말 약속을 잡는 장면","ai_text":"나는 주말에 너와 만나는 것이 가능하다.","human_text":"주말에 만날래?","reason":"translationese","note":"주어·번역투 제거","source":"game_writing","provenance":"human","verified":true}
```

`reason`별로 어떤 고침이 많이 나오는지가 DPO 하드 네거티브·검증 규칙 보강의 근거가 됩니다.

## 등록·검증 방법

1. 위 형식으로 `data/human_regression/<파일이름>.jsonl`을 만듭니다. (UTF-8, 한 줄에 JSON 1개)
2. `python3 scripts/validate.py` — `data/human_regression/*.jsonl`은 다른 39개 데이터 파일과 분리해 검증합니다.
   - 스키마, `provenance == "human"`, `ai_text != human_text`, 중복 `id`·중복 `(ai_text, human_text)` 쌍을 검사합니다.
   - 이 폴더의 파일 수·레코드는 10,866건(39개 파일) 카운트에 섞이지 않습니다.
3. `python3 scripts/stats.py` 출력에도 `human_regression` 건수가 별도로 표시됩니다.
4. 자세한 안내·운영 원칙은 `eval/HUMAN_REGRESSION_GUIDE.md`를 보세요.

## 규칙 요약

- `provenance`는 **반드시 `"human"`** — 사람이 직접 작성·수정한 쌍만.
- `ai_text`와 `human_text`는 달라야 합니다.
- `id`는 파일을 넘어 고유해야 합니다 (`hr0001`, `hr0002`, …).
- 실제 개인정보(실명·연락처 등)나 외부 저작물을 그대로 옮긴 문장은 넣지 마세요.
- 파일은 라이선스 CC-BY-4.0(데이터)·MIT(스키마·스크립트)로 배포됩니다.
