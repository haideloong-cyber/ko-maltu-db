# ko-maltu-db v1.0.0 — 외부 LLM 예측 형식 (`PREDICTIONS_FORMAT.md`)

`scripts/eval_predictions.py`는 **GPU 없이** 외부 LLM API 응답이나 손으로 붙여 넣은 예측을
`eval/unseen_60_rubric.jsonl`(60문항, `eval_id`: `rub_cs081_01`~`rub_cs100_03`)에 맞춰 바로 채점합니다.

## 1. 가장 단순한 형식 (JSONL, 한 줄에 하나)

`id`(또는 `eval_id`)와 `response`(또는 `text`)가 필수입니다.

```jsonl
{"id":"rub_cs081_01","response":"환자분, 예약 시간은 오후 세 시예요. 신분증을 보여 주실 수 있을까요?"}
{"eval_id":"rub_cs082_01","text":"학생, 이거 막 튀긴 거예요. 따뜻할 때 하나 먹고 갈래요?"}
```

### 허용 필드

| 위치 | 키 | 설명 |
| --- | --- | --- |
| 식별자 | `id`, `eval_id`, `rubric_id` | `eval/unseen_60_rubric.jsonl`의 `eval_id`와 정확히 일치 |
| 식별자 대체 | `sheet_id` + `task_index`(1~3) | 예: `{"sheet_id":"cs086","task_index":1,...}` → `rub_cs086_01` |
| 응답 | `response`, `text`, `pred`, `output`, `completion`, `content` | 문자열. 일부 API 응답 dict(`{"content": ...}`, OpenAI `choices[0].message.content`, Gemini `candidates[0].content.parts[].text`)도 추출 |
| 메타데이터(선택) | `metadata` 객체, `model`, `model_id`, `temperature`, `top_p`, `max_tokens`, `timestamp`, `sample_id`, `run` 등 | 채점에는 쓰지 않고 리포트의 model 표시·JSON에 보존 |

- 응답 문자열이 비어 있으면 로드 오류로 종료합니다(`response`/`text` 중 하나는 반드시 있어야 함).
- 같은 `id`가 두 번 나오면 `duplicates`에 기록하고 둘 다 채점합니다. `--strict`를 주면 미매칭·중복이 있을 때 종료 코드 1입니다.
- 확장자가 `.jsonl`이면 한 줄씩 JSON을 읽고, `.json`(또는 배열로 시작하는 파일)은 다음을 지원합니다:
  - JSON 배열: `[{"id": "...", "response": "..."}, ...]`
  - 래퍼 객체: `{"predictions": [...]}`, `{"results": [...]}`, `{"responses": [...]}`, `{"items": [...]}`, `{"data": [...]}`
  - 단일 객체: `{"id": "...", "response": "..."}`

## 2. 외부 API 응답을 예측 파일로 바꾸는 예 (GPU 불필요)

60문항의 `eval_id`·`sheet_summary`·`situation`·`intent`·`reference_hint`를 읽어 원하는 API에 보내고,
응답을 `{"id": "<eval_id>", "response": "<API 응답 텍스트>", "model": "<모델 이름>"}`로 저장하면 됩니다.
예(표준 라이브러리 urllib만 사용, 실제 키는 환경변수로):

```python
import json, urllib.request
rows = [json.loads(l) for l in open("eval/unseen_60_rubric.jsonl", encoding="utf-8") if l.strip()]
out = open("my_model_predictions.jsonl", "w", encoding="utf-8")
for r in rows:
    prompt = r["sheet_summary"] + "\n\n[상황] " + r["situation"] + "\n[의도] " + r["intent"]
    # 여기서 원하는 LLM API를 호출해 response_text를 얻습니다.
    # response_text = call_your_api(prompt)
    out.write(json.dumps({"id": r["eval_id"], "response": response_text, "model": "your-model-name"}, ensure_ascii=False) + "\n")
out.close()
```

> 이 저장소에는 GPU가 없고 외부 LLM API 키도 없으므로 **실제 모델 점수는 만들어 넣지 않았습니다.**
> `eval/BENCHMARK.md`의 모델별 표는 실행 전까지 **TBD**로 유지됩니다.

## 3. 채점 실행

```bash
python3 scripts/eval_predictions.py \
  --predictions my_model_predictions.jsonl \
  --json my_model_report.json \
  --out my_model_report.md \
  --show-violations 20
```

- `--rubric`: 기본 `eval/unseen_60_rubric.jsonl`
- `--data-dir`: 캐릭터 시트(`data/sheets/`)가 있는 디렉터리 (기본 `data/`)
- `--strict`: 미매칭·중복 id가 있으면 종료 코드 1

채점 내용:
1. **캐릭터 시트 1차 규칙** (`scripts/eval_sheet.py`의 `evaluate_items`를 그대로 호출)
   — 금기어·슬랭 검출률, 종결어미 일치율, 호칭 준수율, `max_sentence_chars` 초과율, 전체 위반률
2. **치환자·UI 태그·조사 정합성** (`scripts/eval_placeholders.py`)
   — 깨진 괄호/태그, 미치환 잔재(`은(는)`·`{{...}}`·`{...}`), 한글 명사 뒤 조사 오용 검사
3. **결합 통과율** — 1·2를 모두 통과한 항목 비율 + style별 통과율

2차 정성 채점(성격 반영도·구어 자연스러움·관계/호흡·세계관 몰입도)은 `eval/RUBRIC.md`의
블라인드 LLM-as-a-Judge/인간 심사 절차를 따릅니다.

## 4. 스모크 테스트 픽스처 (실제 모델 점수 아님)

`tests/fixtures/eval_predictions_smoke.jsonl`은 채점기가 통과·실패를 정확히 가르는지 확인하는
**합성 픽스처**입니다(6건: 정상 3건, 금기어+금지 어미 1건, 허용 어미 불일치 1건, 닫히지 않은 `<b>` 태그 1건).
`model` 메타데이터도 `"smoke-fixture (synthetic test, not a real benchmark score)"`로 표시되어 있습니다.

```bash
python3 scripts/eval_predictions.py --predictions tests/fixtures/eval_predictions_smoke.jsonl --show-violations 10
```

기대 결과: 매칭 6/6 · Tier 1 전체 위반률 33.3%(2/6) · 정합성 통과 83.3%(5/6) · 결합 통과율 50.0%(3/6).
