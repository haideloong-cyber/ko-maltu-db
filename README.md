# ko-maltu-db (한국어 사람 말투 병렬 데이터셋)

![Validate Dataset](https://github.com/haideloong-cyber/ko-maltu-db/actions/workflows/validate.yml/badge.svg)
![version](https://img.shields.io/badge/version-v0.2.0-blue)
![license](https://img.shields.io/badge/data-CC--BY--4.0-green)

LLM·챗봇·창작 도구가 **번역투 없는 진짜 한국어 일상 말투**를 참고하고 변환할 수 있도록 만든 오픈소스 병렬 데이터셋입니다.

기존 `SmileStyle`(2022)이 소규모 토이 데이터셋·비상업(CC-BY-NC) 라이선스였던 한계를 넘어, **상황·화자 관계·감정·실제 어미 규칙**까지 구조화하고 누구나 상업적으로도 쓸 수 있도록(데이터·문서 CC-BY-4.0, 코드 MIT) 설계했습니다.

## 특징

- **일상 대화 전반 커버**: 안부·부탁·거절·사과·칭찬·농담·불만·일정 조율·결제/예약·메신저 등 실제 자주 쓰는 상황 중심
- **병렬 구조 (`group_id`)**: 같은 의도의 발화를 여러 말투로 1:1 대응시켜 비교·Few-shot 프롬프팅·LoRA 학습에 바로 활용
- **2단계 분류 체계**: 16개 상위 `domain` enum + 정규화된 `category`(구분자 혼용 제거)
- **관계/상황 메타데이터**: `화자 관계`, `채널(대면/카톡/이메일)`, `감정`, `페르소나·지역`, `피해야 할 번역투(avoid_examples, 필수)`
- **Few-shot 도구 내장**: `avoid_examples`를 negative anchor로 포함한 프롬프트 생성기(`scripts/build_fewshot.py`)와 Hugging Face 패키징(`scripts/export_hf.py`)
- **클린 라이선스**: 무단 크롤링 원문 대신 직접 작성·합성 후 검수를 거친 문장만 수록

## 데이터 현황 (v0.2.0)

| 파일 | 상황 (`group_id`) | 레코드 | 말투 |
| --- | --- | --- | --- |
| `data/seed/sample_parallel.jsonl` | 5개 (`s0001`~`s0005`) | 40건 | 18종 |
| `data/seed/everyday_ko_v1.jsonl` | 30개 (`s0006`~`s0035`) | 288건 | 18종 |
| `data/seed/everyday_ko_v2.jsonl` | 26개 (`s0036`~`s0061`) | 260건 | 18종 |
| `data/personas/characters_and_dialects_v1.jsonl` | 14개 (`p0001`~`p0014`) | 168건 | 12종 (캐릭터·사투리) |
| `data/personas/archetypes_v1.jsonl` | 14개 (`p0001`~`p0014`) | 84건 | 6종 (콘셉트 캐릭터) |
| `data/personas/characters_and_dialects_v2.jsonl` | 10개 (`p0015`~`p0024`) | 180건 | 18종 (캐릭터·사투리 12종 + 콘셉트 6종) |
| **합계** | **85개 상황** | **1,020건** | **36종** |

### domain 분포 (`python3 scripts/stats.py` 출력과 동일)

| domain | 설명 | 레코드 | 비율 |
| --- | --- | ---: | ---: |
| `daily` | 일상·잡담 | 155 | 15.2% |
| `request` | 부탁·요청 | 125 | 12.3% |
| `gratitude` | 감사·칭찬·축하 | 101 | 9.9% |
| `apology` | 사과·화해 | 84 | 8.2% |
| `greeting` | 인사·안부 | 74 | 7.3% |
| `comfort` | 위로·공감 | 65 | 6.4% |
| `commerce` | 거래·결제 | 56 | 5.5% |
| `schedule` | 일정·약속 | 54 | 5.3% |
| `refusal` | 거절·양보 | 52 | 5.1% |
| `social` | 모임·초대·공지 | 50 | 4.9% |
| `service` | 서비스 이용 | 50 | 4.9% |
| `work` | 직장·업무 | 40 | 3.9% |
| `family_romance` | 가족·연인 | 39 | 3.8% |
| `opinion` | 의견·피드백 | 29 | 2.8% |
| `inquiry` | 문의·확인 | 27 | 2.6% |
| `complaint` | 불만·환불 | 19 | 1.9% |

### 채널·지역 분포

| channel | 레코드 | 비율 | | region | 레코드 | 비율 |
| --- | ---: | ---: | --- | --- | ---: | ---: |
| `spoken` | 560 | 54.9% | | (미기재) | 588 | 57.6% |
| `chat` | 450 | 44.1% | | `standard` | 312 | 30.6% |
| `email` | 10 | 1.0% | | `gyeongsang` | 24 | 2.4% |
| | | | | `jeolla` | 24 | 2.4% |
| | | | | `chungcheong` | 24 | 2.4% |
| | | | | `gangwon` | 24 | 2.4% |
| | | | | `jeju` | 24 | 2.4% |

### 스플릿별 (group_id × style) 채움률

| 스플릿 | 상황 | 말투 | 채워진 칸 | 전체 칸 | 채움률 | 레코드 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `seed/` | 61 | 18 | 588 | 1,098 | 53.6% | 588 |
| `personas/` | 24 | 18 | 432 | 432 | 100.0% | 432 |

**부족한 스타일 Top 5 (`seed/`, 상황 대비 커버율)**

| style | 커버한 상황 | 커버율 | 레코드 |
| --- | ---: | ---: | ---: |
| `customer_support` | 11/61 | 18.0% | 11 |
| `empathy_care` | 20/61 | 32.8% | 20 |
| `historical_gentle` | 20/61 | 32.8% | 20 |
| `senior_blunt` | 22/61 | 36.1% | 22 |
| `energetic_extrovert` | 25/61 | 41.0% | 25 |

`personas/`는 24개 상황 × 18종 말투가 모두 100% 채워져 있습니다. 전체 카테고리·말투별 상세 통계는 `python3 scripts/stats.py`로 확인합니다.

### 파일별 설명

- `sample_parallel.jsonl`: 기본 예시 5개 상황 × 8개 말투 = 40건
- `everyday_ko_v1.jsonl`: 일상 30개 상황(`s0006`~`s0035`) × 8~11개 말투 = 288건
- `everyday_ko_v2.jsonl`: 겹치지 않는 일상 장면 26개(`s0036`~`s0061`) × 10개 말투 = 260건 — 택배 오배송 문의, 병원 예약·증상, 카페 주문 변경, 층간소음·주차 양해, 중고거래 가격 제안·직거래, 회식 장소·메뉴 조율, 연차 신청, 업무 인수인계·마감 연장, 돈 빌리기·더치페이, 선물 추천, 사진 부탁, 소개팅·모임 첫인사, 운동 다짐, 발표 전 긴장, 연인 서운함, 부모님 안부·용돈, 집들이 초대, 여행 일정, A/S 접수, 구독 해지 문의, 단톡방 공지 등
- `characters_and_dialects_v1.jsonl`: 14개 장면(`p0001`~`p0014`) × 12개 캐릭터·사투리 말투 = 168건. `persona`, `region`, `avoid_examples` 포함
- `archetypes_v1.jsonl`: 같은 14개 장면 × 콘셉트 캐릭터 6종 = 84건
- `characters_and_dialects_v2.jsonl`: 신규 10개 장면(`p0015`~`p0024`) × 18종(캐릭터·사투리 12 + 콘셉트 6) = 180건

## 폴더 구조

```text
ko-maltu-db/
├─ data/
│  ├─ SHA256SUMS                 # 데이터 파일 6개 체크섬 (sha256sum -c data/SHA256SUMS)
│  ├─ seed/
│  │  ├─ sample_parallel.jsonl   # 기본 예시 데이터 (5개 상황 × 8개 말투 = 40건)
│  │  ├─ everyday_ko_v1.jsonl    # 일상 확장 시드 데이터 (30개 상황 × 8~11개 말투 = 288건)
│  │  └─ everyday_ko_v2.jsonl    # 일상 확장 시드 데이터 v2 (26개 상황 × 10개 말투 = 260건)
│  └─ personas/
│     ├─ characters_and_dialects_v1.jsonl  # 캐릭터·사투리 (14개 상황 × 12개 말투 = 168건)
│     ├─ archetypes_v1.jsonl              # 콘셉트 캐릭터 6종 (14개 상황 × 6개 말투 = 84건)
│     └─ characters_and_dialects_v2.jsonl  # 캐릭터·사투리 12종 + 콘셉트 6종 (10개 상황 × 18개 말투 = 180건)
├─ schema/
│  └─ maltu.schema.json          # JSONL 레코드 검증 스키마 (v0.2.0)
├─ scripts/
│  ├─ validate.py                # 스키마·패턴·enum·중복·그룹 일관성 엄격 검증
│  ├─ stats.py                   # 마크다운 통계 리포트(--summary로 GITHUB_STEP_SUMMARY 지원)
│  ├─ build_fewshot.py           # avoid_examples negative anchor 포함 Few-shot 프롬프트 빌더
│  ├─ export_hf.py               # data/ 전체를 dist/ko_maltu_db.jsonl(+Parquet)로 병합
│  └─ migrate_v0_2_0.py          # v0.1.0 → v0.2.0 데이터 마이그레이션(domain·category·6건 수정)
├─ tests/
│  └─ test_validate.py           # 표준 unittest 검증기 단위 테스트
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

한 줄에 하나의 JSON 객체가 들어갑니다.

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

## 도구

### 검증

```bash
python3 scripts/validate.py              # 0 errors면 통계 출력, GITHUB_STEP_SUMMARY 있으면 마크다운 append
python3 -m unittest discover -s tests -v # 검증기 단위 테스트 31건
```

`validate.py`는 `schema/maltu.schema.json`의 `type`, `required`, `enum`, `minLength`, `maxLength`, `pattern`, `items`, `minItems`, `maxItems`, `uniqueItems`, `additionalProperties`를 모두 실제로 검증합니다. 추가로 중복 `id`·`(group_id, style)`·`text`, `base_text == text`, 그룹 내 `domain`/`category`/`situation`/`base_text` 일관성을 검사합니다.

### 통계 리포트

```bash
python3 scripts/stats.py                 # 전체 요약·domain/category/channel/region 분포·채움률·부족한 스타일 Top 5
python3 scripts/stats.py --summary       # $GITHUB_STEP_SUMMARY에 append
python3 scripts/stats.py --out stats.md
```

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
python3 scripts/export_hf.py             # dist/ko_maltu_db.jsonl (+ pyarrow 있으면 .parquet), dist/README.md, dist/SHA256SUMS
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

`.github/workflows/validate.yml`이 `main` 브랜치 `push`와 모든 `pull_request`에서 실행되어 `python3 scripts/validate.py`로 전체 데이터를 검증합니다. 새 데이터 파일을 추가해도 `data/` 아래에 두기만 하면 자동으로 검사 대상에 포함됩니다.

> **워크플로 업데이트 제안** — 현재 저장소 토큰의 `workflows` 쓰기 권한이 없어 `validate.yml`은 수정하지 않았습니다. 저장소 관리자가 아래처럼 업데이트하면 Node.js 20 deprecation을 없애고(2026-09-16 Node 20 지원 종료) 검증 요약과 통계를 Actions Summary에 남길 수 있습니다.
>
> ```yaml
> name: Validate Dataset
>
> on:
>   push:
>     branches: [main]
>   pull_request:
>
> jobs:
>   validate:
>     runs-on: ubuntu-latest
>     steps:
>       - name: Checkout repository
>         uses: actions/checkout@v5        # node24 (최신 v6도 가능)
>
>       - name: Set up Python 3.12
>         uses: actions/setup-python@v6     # node24
>         with:
>           python-version: "3.12"
>
>       - name: Validate all JSONL records under data/
>         run: python3 scripts/validate.py   # GITHUB_STEP_SUMMARY에 요약 markdown 자동 append
>
>       - name: Run validator unit tests
>         run: python3 -m unittest discover -s tests -v
>
>       - name: Append dataset stats to job summary
>         run: python3 scripts/stats.py --summary
> ```

## 로드맵

- [x] 스키마 · 18종 일상 말투 분류표 · 시드 데이터(40건) · 검증 스크립트
- [x] 일상 확장 시드 데이터 v1 — 일상 상황 30개 추가, 총 35개 상황 · 328건
- [x] GitHub Actions 자동 검증 워크플로(`validate.yml`) 추가
- [x] 캐릭터·페르소나 & 지역 사투리 12종 추가 — 14개 상황 · 168건
- [x] 콘셉트 캐릭터 6종 추가 — 14개 상황 · 84건
- [x] 일상 확장 시드 데이터 v2 — 일상 상황 26개 추가, 260건
- [x] 캐릭터·사투리·콘셉트 v2 — 10개 상황 × 18종 = 180건 (**총 85개 상황 · 1,020건**, 36종 말투)
- [x] **v0.2.0 품질 고도화** — `domain`+정규화 `category` 2단계 분류, `avoid_examples` 필수화, 엄격 검증기·단위 테스트·통계 리포트·Few-shot 빌더·HF 패키징·SHA256SUMS
- [ ] 일상 상황 100개 × 18개 말투 = 1,800건 1차 데이터 구축 (현재 일상 61개 상황 · 588건, 전체 85개 상황 · 1,020건)
- [ ] `seed/` 부족 말투 보강 (`customer_support`, `empathy_care`, `historical_gentle`, `senior_blunt`, `energetic_extrovert`)
- [ ] 관계별(친한 친구 / 연인 / 직장 상사 / 고객 / 가족) 화용 변화 세트 추가
- [x] 지역 방언(경상·전라·충청·강원·제주) 선택 확장
- [x] LLM Few-shot 프롬프트 빌더 및 Hugging Face 패키징 준비 (`build_fewshot.py`, `export_hf.py`, `dataset_card/`)
- [ ] Hugging Face Datasets 실제 업로드 (HF 계정·토큰 확보 후 `dist/` 업로드)
- [ ] 방언·캐릭터 말투 원어민 검수 후 `reviewed_by_native: true` 반영

## 라이선스

- 데이터(`data/`, 병합본 JSONL/Parquet): [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/) (출처 표기 시 상업적 이용 가능)
- 문서(`README.md`, `CONTRIBUTING.md`, `taxonomy.md`, `dataset_card/` 등 `*.md`): CC-BY-4.0
- 코드 및 스키마(`scripts/`, `schema/`, `tests/`): MIT License
