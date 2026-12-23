# ko-maltu-db v0.8.0 2계층 블라인드 평가 루브릭 (`eval/unseen_60_rubric.jsonl`)

`eval/unseen_60_rubric.jsonl`은 `data/sheets/virtual_sheets_eval_unseen.jsonl`의 **`eval_unseen` 시트 20종 × 3개 상황 = 정확히 60건**으로 구성된 블라인드 평가셋입니다.
학습에 전혀 쓰지 않은 시트(20종)와 상황을 주고, 모델이 **캐릭터 시트 규칙을 지키면서 성격·구어·관계·세계관까지 살려 말하는지**를 2계층으로 채점합니다.

## 1. 레코드 필드

| 필드 | 설명 |
| --- | --- |
| `eval_id` | 평가 문항 고유 ID (`rub_cs081_01` ~ `rub_cs100_03`, 60건 고유) |
| `sheet_id` | 배정된 `eval_unseen` 시트 ID (`cs081`~`cs100`, 시트당 정확히 3건) |
| `style` / `worldview` | 시트의 말투 코드(36종)와 세계관 |
| `situation` | 이 문항의 구체적 상황 |
| `intent` | 화자가 이 발화로 이루려는 의도 |
| `sheet_summary` | `system` 프롬프트에 그대로 주입할 캐릭터 시트 구조화 텍스트 (`sheet_lib.render_sheet_text`와 동일) |
| `reference_hint` | 정답 기준 — 호칭·허용/금지 종결어미·금기어·성격·세계관·말버릇·최대 문장 길이를 한 줄로 정리한 기준 |
| `rubric_criteria` | 1~5점 채점 기준 5종: `rule_compliance`(규칙 준수) + `personality_reflection`(성격 반영도) · `colloquial_naturalness`(구어 자연스러움) · `relationship_rhythm`(관계/호흡 일관성) · `worldview_immersion`(세계관 몰입도). 각 기준에 `description`과 1·3·5점 `anchors` 포함 |
| `disqualifiers` | 즉시 0점 처리할 금기어·금지 호칭·현대 슬랭 목록 (`taboo_words` + `addressing_rules.forbidden_terms` 합집합) |

## 2. 1차 채점 — 규칙 기반 자동 채점 (`scripts/eval_sheet.py`)

모델 응답 60건을 아래 형식의 예측 JSONL로 저장합니다. (한 줄에 한 문항)

```json
{"eval_id": "rub_cs081_01", "sheet_id": "cs081", "text": "환자분, 예약 시간은 오후 세 시예요. 신분증을 보여 주실 수 있을까요?"}
```

`scripts/eval_sheet.py`는 `sheet_id`와 `text`를 읽으므로 그대로 채점할 수 있습니다(같은 `sheet_id`가 3건 있어도 각각 독립 채점됩니다).

```bash
python3 scripts/eval_sheet.py \
  --predictions preds_unseen_60.jsonl \
  --sheet-split eval_unseen \
  --show-violations 20 \
  --json report_tier1.json
```

### 1차 통과 기준 (목표)

| 지표 | 계산 (`eval_sheet.py`) | 목표 |
| --- | --- | --- |
| **금기어 검출률** | `taboo_words` 또는 `addressing_rules.forbidden_terms` 포함 비율 | **0.0%** |
| **현대 슬랭 검출률** | `taboo_words` 중 현대 슬랭 포함 비율 | **0.0%** |
| **종결어미 일치율** | 마지막 문장이 `allowed_endings`로 끝나고 `forbidden_endings`로 끝나지 않는 비율 | **100.0%** |
| **호칭 준수율** | `forbidden_terms` 미사용 + `self_term`/`target_term` 1개 이상 사용 | **100.0%** |
| **길이 초과율** | `len(text) > max_sentence_chars` 비율 | **0.0%** |
| 전체 위반(任一) 비율 | 위 항목 중 하나라도 위반 | **0.0%** |

즉시 0점 처리(disqualifier): 응답에 `disqualifiers` 항목(금기어·금지 호칭·현대 슬랭)이 하나라도 포함되면 해당 문항은 규칙 점수 0점이며 최종 종합점도 0점으로 기록합니다. `eval_sheet.py`의 `taboo_detection` / `slang_detection`이 이 검출을 담당합니다.

- `rule_compliance`(1~5)는 1차 자동 채점 결과로 결정할 수 있습니다: 위반 0건 → 5, 경미한 위반 1건(예: 종결어미 1회 불일치·길이 소폭 초과) → 3, 위반 2건 이상 또는 disqualifier 포함 → 1(또는 0).
- 1차는 빠르고 결정적이지만 **성격 반영도·구어 자연스러움·관계/호흡·세계관 몰입도**는 잡지 못하므로, 아래 2차 블라인드 채점을 반드시 병행합니다.

## 3. 2차 채점 — LLM-as-a-Judge / 인간 블라인드 채점

### 3.1 블라인드 원칙

1. **평가 대상 익명화**: 심사자는 모델 이름·학습 여부·프롬프트 버전을 보지 못합니다. 후보 응답은 고정 시드로 섞어 `A`, `B`, … 또는 `cand_001`처럼 익명 ID로 제시합니다.
2. **심사자에게 주는 정보**: `sheet_summary`, `situation`, `intent`, 후보 응답. `reference_hint`는 채점 전에는 숨기고, **심사자 캘리브레이션(기준 합의) 단계에서만** 참고합니다. `disqualifiers`는 자동 검출기(`eval_sheet.py`)가 판정하므로 심사자는 금기어 목록을 외울 필요가 없습니다.
3. **독립 2회 채점**: 서로 다른 세션(또는 서로 다른 심사자)에서 2회 독립 채점하고, 차이가 2점 이상인 문항은 3번째 심사자가 조정합니다. LLM 심사자는 `temperature=0` 또는 낮은 온도로 채점합니다.
4. **같은 순서·같은 프롬프트**: 모델 A/B 비교 시 두 모델의 응답을 문항별로 같은 위치·같은 순서로 제시하고, 좌우 순서는 문항마다 무작위로 뒤집습니다(위치 편향 방지).

### 3.2 채점 대상 기준 (각 1~5점)

`eval/unseen_60_rubric.jsonl`의 `rubric_criteria`에 문항별로 구체화되어 있습니다.

| key | 기준 | 1점 | 3점 | 5점 |
| --- | --- | --- | --- | --- |
| `personality_reflection` | **성격 반영도** — 시트의 성격 특성·말버릇이 어휘·태도에 드러나는가 | 성격이 전혀 드러나지 않거나 다른 캐릭터 같음 | 대체로 보이지만 무난한 문장에 머묾 | 성격이 대사 전체에서 또렷하고 말버릇이 자연스러움 |
| `colloquial_naturalness` | **구어 자연스러움** — 번역투 없이 한국어 구어의 생략·도치·감탄·호흡이 자연스러운가 | 기계적 번역투나 부자연스러운 문장이 두드러짐 | 이해되지만 다소 문어적·설명 과다 | 실제 사람이 그 자리에서 할 법한 자연스러운 말 |
| `relationship_rhythm` | **관계/호흡 일관성** — 관계에 맞는 거리감·높임·호흡이 끝까지 일관되는가 | 관계를 무시한 말투·호칭 오류 | 대체로 맞지만 일부 존댓말·반말 혼용 | 관계·상황에 맞는 호칭과 호흡이 끝까지 일관 |
| `worldview_immersion` | **세계관 몰입도** — 세계관·역할에 맞는 어휘·설정·정서가 살아 있는가 | 현대 어휘·설정 이탈이 눈에 띔 | 세계관을 크게 해치지 않지만 무난함 | 세계관과 역할이 어휘·소재·정서에 자연스럽게 배어 있음 |
| `rule_compliance` | **규칙 준수** — 1차 `eval_sheet.py` 결과와 동일 | 위반 2건 이상 또는 disqualifier | 경미한 위반 1건 | 위반 0건 |

### 3.3 LLM-as-a-Judge 프롬프트 예시

```text
당신은 한국어 캐릭터 말투 품질을 평가하는 독립 심사자입니다.
모델 이름이나 학습 여부는 알려지지 않았습니다. 아래 [캐릭터 시트], [상황], [의도], [후보 응답]만 보고
각 기준을 1~5점으로 엄격하게 채점하세요.

[캐릭터 시트]
{sheet_summary}

[상황]
{situation}

[의도]
{intent}

[후보 응답]
{candidate_text}

[채점 기준]
1. personality_reflection (성격 반영도, 1~5): 시트의 성격 특성과 말버릇이 어휘·태도에 자연스럽게 드러나는가?
2. colloquial_naturalness (구어 자연스러움, 1~5): 번역투 없이 실제 한국어 구어 호흡으로 읽히는가?
3. relationship_rhythm (관계·호흡 일관성, 1~5): 관계에 맞는 호칭·높임·거리감이 일관되는가?
4. worldview_immersion (세계관 몰입도, 1~5): 세계관과 역할에 맞는 어휘·설정이 살아 있는가?
- 5 = 기준을 또렷하게 충족, 3 = 무난하지만 인상적이지 않음, 1 = 기준을 크게 벗어남.
- 규칙 위반 여부와 금기어는 별도 자동 채점기가 판정하므로 점수에 섞지 마세요.

[출력 형식 — JSON만 출력]
{"eval_id": "{eval_id}", "personality_reflection": 0, "colloquial_naturalness": 0,
 "relationship_rhythm": 0, "worldview_immersion": 0, "rationale": "각 점수 근거를 2~3문장으로"}
```

인간 심사자에게도 동일한 `[캐릭터 시트]`·`[상황]`·`[의도]`·`[후보 응답]`과 4기준을 제시하고, 1·3·5점 앵커를 표로 배포합니다.

### 3.4 집계 및 보고

문항별로 다음을 기록합니다.

| 값 | 계산 |
| --- | --- |
| **Tier 1 통과 여부** | `eval_sheet.py` 4대 지표(금기어 0% · 종결어미 100% · 호칭 100% · 길이 초과 0%) 모두 충족 |
| **즉시 0점 여부** | `disqualifiers` 포함 여부 (자동 검출) |
| **2차 종합점** | 4개 정성 기준(`personality_reflection`·`colloquial_naturalness`·`relationship_rhythm`·`worldview_immersion`)의 평균 (1.00~5.00) |
| **기준별 패스율** | 기준별 4점 이상 문항 비율 (%) |
| **심사자 일치도** | 2회 독립 채점의 평균 절대 차이(0에 가까울수록 일치) · ±1점 이내 일치율(%) |
| **최종 점수** | disqualifier 해당 시 0점, 그 외에는 2차 종합점 (1차 `rule_compliance`가 1~2점이면 최대 3점으로 상한) |

권장 보고 표:

| 모델 | Tier1 통과율 | 금기어 | 종결어미 | 호칭 | 즉시 0점 | 성격 | 구어 | 관계 | 세계관 | 2차 평균 (1~5) | 심사자 일치 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| baseline SFT | | | | | | | | | | | |
| + DPO stage1 | | | | | | | | | | | |
| + DPO stage2 | | | | | | | | | | | |

### 3.5 실행 순서 요약

1. 모델로 `eval/unseen_60_rubric.jsonl` 60문항의 응답을 생성합니다. `system`에는 `sheet_summary`, `user`에는 `situation` + `intent`를 넣습니다(투샷·few-shot 없이 0-shot 블라인드 권장).
2. 응답을 `{"eval_id", "sheet_id", "text"}` JSONL로 저장하고 `scripts/eval_sheet.py --predictions ... --sheet-split eval_unseen --json report_tier1.json`를 실행합니다.
3. disqualifier 해당 여부를 확인하고, 2차 블라인드 심사(LLM-as-a-Judge 2회 또는 인간 심사 2인)를 수행합니다.
4. 3.4 표로 집계해 1차·2차 점수를 함께 보고합니다. 1차만 좋고 2차가 낮으면 “규칙은 지키지만 캐릭터가 살아 있지 않은” 응답이며, 2차만 높고 1차가 낮으면 규칙 위반을 별도로 지적합니다.

> 참고: v0.8.0 `scripts/audit_leakage.py` 감사에서 `eval_unseen` 시트·응답 사이에 완전 일치 중복은 0건이지만, 같은 상황 패밀리에서 문장이 매우 유사한 쌍(SequenceMatcher 0.98대)이 보고됩니다. 2차 블라인드 채점 시 이런 준중복 문항을 참고해 점수 해석에 주의하세요.
