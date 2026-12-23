---
license: cc-by-4.0
language:
  - ko
pretty_name: ko-maltu-db (한국어 사람 말투 병렬 데이터셋)
size_categories:
  - 1K<n<10K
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
configs:
  - config_name: default
    data_files:
      - split: train
        path: ko_maltu_db.jsonl
---

# ko-maltu-db

**한국어 사람 말투 병렬 데이터셋** — 같은 의도의 발화를 여러 말투(`style`)·관계·채널로 나란히 담은 데이터셋입니다.
LLM·챗봇·창작 도구가 번역투 없는 자연스러운 한국어 말투 변환을 학습하거나 Few-shot으로 참고할 수 있도록 만들었습니다.

> GitHub 저장소: [haideloong-cyber/ko-maltu-db](https://github.com/haideloong-cyber/ko-maltu-db) · 버전 `v0.3.0`

## 데이터 요약

| 항목 | 값 |
| --- | ---: |
| 레코드 | 1,140건 |
| 상황 (`group_id`) | 92개 (`s0001`~`s0068`, `p0001`~`p0024`) |
| 말투 (`style`) | 36종 |
| 도메인 (`domain`) | 16종 |
| JSONL 원본 파일 | 7개 (`data/seed/` 4개, `data/personas/` 3개) |

## 사용법

```python
from datasets import load_dataset

ds = load_dataset("haideloong-cyber/ko-maltu-db")   # 업로드 후 (default config, train split)
print(ds["train"][0])
```

로컬 JSONL을 바로 읽을 때:

```python
from datasets import load_dataset

ds = load_dataset("json", data_files="ko_maltu_db.jsonl")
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

## 필드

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

## 도메인 (`domain`) 분포

| domain | 설명 | 레코드 |
| --- | --- | ---: |
| `daily` | 일상·잡담 | 156 |
| `request` | 부탁·요청 | 131 |
| `gratitude` | 감사·칭찬·축하 | 108 |
| `apology` | 사과·화해 | 87 |
| `service` | 서비스 이용 | 80 |
| `greeting` | 인사·안부 | 78 |
| `schedule` | 일정·약속 | 73 |
| `commerce` | 거래·결제 | 67 |
| `comfort` | 위로·공감 | 66 |
| `social` | 모임·초대·공지 | 54 |
| `refusal` | 거절·양보 | 53 |
| `work` | 직장·업무 | 47 |
| `family_romance` | 가족·연인 | 42 |
| `inquiry` | 문의·확인 | 37 |
| `opinion` | 의견·피드백 | 32 |
| `complaint` | 불만·환불 | 29 |

## 말투 (`style`) 구성

- **일상 말투 18종**: `polite_neutral`, `polite_warm`, `formal_deferential`, `formal_soft`, `casual_friend`, `casual_playful`, `casual_blunt`, `casual_shy`, `chat_short`, `senior_warm`, `senior_blunt`, `energetic_extrovert`, `dry_logical`, `empathy_care`, `witty_deadpan`, `customer_support`, `historical_gentle`, `robot_concise`
- **캐릭터·지역 사투리 12종**: `elder_grandma`, `elder_grandpa`, `market_merchant`, `taxi_driver`, `parttime_clerk`, `boss_oldschool`, `teen_casual`, `dialect_gyeongsang`, `dialect_jeolla`, `dialect_chungcheong`, `dialect_gangwon`, `dialect_jeju`
- **콘셉트 캐릭터 6종**: `historical_king`, `historical_scholar`, `chuuni_dramatic`, `sports_caster`, `developer_slang`, `office_meme`

상세한 말투별 종결어미·작성 원칙은 GitHub 저장소의 `taxonomy.md`를 참고하세요.

## 채움률

| 스플릿 | 상황 | 말투 종류 | (group_id × style) 채움률 |
| --- | ---: | ---: | ---: |
| `seed/` (일상) | 68 | 18 | 708 / 1,224 = 57.8% |
| `personas/` (캐릭터·사투리) | 24 | 18 | 432 / 432 = 100.0% |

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
  author  = {haideloong-cyber and ko-maltu-db contributors},
  title   = {ko-maltu-db: Korean Everyday Speech Style Parallel Dataset},
  year    = {2026},
  version = {v0.3.0},
  license = {CC-BY-4.0},
  url     = {https://github.com/haideloong-cyber/ko-maltu-db}
}
```
