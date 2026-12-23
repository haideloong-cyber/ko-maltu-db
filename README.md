# ko-maltu-db (한국어 사람 말투 병렬 데이터셋)

![Validate Dataset](https://github.com/haideloong-cyber/ko-maltu-db/actions/workflows/validate.yml/badge.svg)

LLM·챗봇·창작 도구가 **번역투 없는 진짜 한국어 일상 말투**를 참고하고 변환할 수 있도록 만든 오픈소스 병렬 데이터셋입니다.

기존 `SmileStyle`(2022)이 소규모 토이 데이터셋·비상업(CC-BY-NC) 라이선스였던 한계를 넘어, **상황·화자 관계·감정·실제 어미 규칙**까지 구조화하고 누구나 상업적으로도 쓸 수 있도록(데이터 CC-BY-4.0, 코드 MIT) 설계했습니다.

## 특징

- **일상 대화 전반 커버**: 안부·부탁·거절·사과·칭찬·농담·불만·일정 조율·결제/예약·메신저 등 실제 자주 쓰는 상황 중심
- **병렬 구조 (`group_id`)**: 같은 의도의 발화를 여러 말투로 1:1 대응시켜 비교·Few-shot 프롬프팅·LoRA 학습에 바로 활용
- **관계/상황 메타데이터**: 단순 "반말/존댓말"이 아니라 `화자 관계`, `채널(대면/카톡/이메일)`, `감정`, `피해야 할 번역투`까지 기록
- **클린 라이선스**: 무단 크롤링 원문 대신 직접 작성·합성 후 사람 검수를 거친 문장만 수록

## 데이터 현황

| 파일 | 상황 (`group_id`) | 레코드 | 말투 |
| --- | --- | --- | --- |
| `data/seed/sample_parallel.jsonl` | 5개 (`s0001`~`s0005`) | 40건 | 18종 |
| `data/seed/everyday_ko_v1.jsonl` | 30개 (`s0006`~`s0035`) | 288건 | 18종 |
| `data/personas/characters_and_dialects_v1.jsonl` | 14개 (`p0001`~`p0014`) | 168건 | 12종 (캐릭터·사투리) |
| `data/personas/archetypes_v1.jsonl` | 14개 (`p0001`~`p0014`) | 84건 | 6종 (콘셉트 캐릭터) |
| **합계** | **49개 상황** | **580건** | **36종** |

`everyday_ko_v1.jsonl`은 18개 일상 카테고리를 골고루 다루며, 상황마다 8~11개 말투를 병렬로 담았습니다.

`characters_and_dialects_v1.jsonl`은 안부·흥정·길 안내·날씨·감사·사과·위로·칭찬·거절·재촉·놀람·계산·배웅·실수 넘기기 등 14개 장면마다 12개 캐릭터·사투리 말투를 병렬로 담았습니다. 모든 레코드에는 화자 역할을 나타내는 `persona`, 지역을 나타내는 `region`, 피해야 할 표현을 담은 `avoid_examples`가 포함됩니다.

`archetypes_v1.jsonl`은 같은 14개 장면(`p0001`~`p0014`)마다 콘셉트 캐릭터 6종(조선 왕·조선 선비·중2병·스포츠 중계 캐스터·개발자·직장인 드립)을 병렬로 채운 파일입니다. 기존 `category`, `situation`, `base_text`를 그대로 유지하고, `persona`, `region: "standard"`, `avoid_examples`를 모든 레코드에 포함합니다.

| 카테고리 | 상황 (`group_id`) | 레코드 |
| --- | --- | --- |
| 일정조율·지각/취소 | `s0006`, `s0007` | 18건 |
| 부탁/요청 | `s0008`, `s0009` | 19건 |
| 거절/양보 | `s0010` | 8건 |
| 사과/수습 | `s0011`, `s0012` | 20건 |
| 감사/칭찬 | `s0013`, `s0014` | 20건 |
| 위로/공감 | `s0015` | 11건 |
| 안부/근황 | `s0016`, `s0017` | 18건 |
| 축하/응원 | `s0018`, `s0019` | 19건 |
| 가벼운 농담/수다 | `s0020`, `s0021` | 19건 |
| 불만/컴플레인/환불 | `s0022`, `s0023` | 19건 |
| 의견제시/반론 | `s0024`, `s0025` | 20건 |
| 질문/확인 (가게·예약·배송) | `s0026`, `s0027` | 19건 |
| 직장 협업/보고/피드백 | `s0028`, `s0029` | 19건 |
| 가족·연인 일상 | `s0030`, `s0031` | 19건 |
| 모임·회식/밥 약속 | `s0032` | 10건 |
| 부탁 후 리마인드 | `s0033` | 10건 |
| 오해 풀기 | `s0034` | 10건 |
| 긴급 연락 | `s0035` | 10건 |

## 폴더 구조

```text
ko-maltu-db/
├─ data/
│  ├─ seed/
│  │  ├─ sample_parallel.jsonl   # 기본 예시 데이터 (5개 상황 × 8개 말투 = 40건)
│  │  └─ everyday_ko_v1.jsonl    # 일상 확장 시드 데이터 (30개 상황 × 8~11개 말투 = 288건)
│  └─ personas/
│     ├─ characters_and_dialects_v1.jsonl  # 캐릭터·사투리 (14개 상황 × 12개 말투 = 168건)
│     └─ archetypes_v1.jsonl              # 콘셉트 캐릭터 6종 (14개 상황 × 6개 말투 = 84건)
├─ schema/
│  └─ maltu.schema.json          # JSONL 레코드 검증 스키마
├─ scripts/
│  └─ validate.py                # 스키마·중복·통계 검증 스크립트 (data/ 아래 모든 *.jsonl 검사)
├─ .github/
│  ├─ workflows/
│  │  └─ validate.yml            # push(main)·PR 시 자동 검증 워크플로 (GitHub Actions)
│  └─ ISSUE_TEMPLATE/
│     └─ new-style-sample.yml    # 말투/예문 제보용 이슈 템플릿
├─ taxonomy.md                   # 말투 분류 체계 및 작성 기준
├─ CONTRIBUTING.md               # 기여 및 검수 가이드
└─ LICENSE                       # 코드 MIT / 데이터 CC-BY-4.0
```

## 데이터 포맷 (JSONL)

한 줄에 하나의 JSON 객체가 들어갑니다.

```json
{
  "id": "s0001_polite_warm",
  "group_id": "s0001",
  "category": "일정조율",
  "situation": "약속 시간을 30분 미루자고 상대에게 부탁하는 상황",
  "channel": "chat",
  "relationship": "직장 동료",
  "emotion": "미안함",
  "style": "polite_warm",
  "base_text": "오늘 약속을 30분만 늦출 수 있을까요?",
  "text": "죄송한데 오늘 약속 30분만 미뤄도 될까요? 제가 지금 좀 늦어질 것 같아서요.",
  "avoid_examples": ["오늘 약속을 30분 지연시키는 것이 가능할까요?"],
  "source": "original_seed",
  "verified": true
}
```

캐릭터·사투리 및 콘셉트 캐릭터 레코드에는 선택 필드인 `persona`(예: `"시장 반찬가게 사장님"`)와 `region`(`standard`, `gyeongsang`, `jeolla`, `chungcheong`, `gangwon`, `jeju`)이 추가됩니다. 두 필드는 선택 사항이므로 기존 레코드는 그대로 유효합니다.

## 로컬 검증

```bash
python3 scripts/validate.py
```

`data/` 아래 모든 `.jsonl` 파일의 필수·선택 필드, 허용 `style`/`region` 코드, ID 중복, 말투별 분포를 검사합니다.

## 자동 검증 (GitHub Actions)

`.github/workflows/validate.yml`이 `main` 브랜치 `push`와 모든 `pull_request`에서 실행되어 `python3 scripts/validate.py`로 전체 데이터를 검증합니다. 새 데이터 파일을 추가해도 `data/` 아래에 두기만 하면 자동으로 검사 대상에 포함됩니다.

## 로드맵

- [x] 스키마 · 18종 일상 말투 분류표 · 시드 데이터(40건) · 검증 스크립트
- [x] 일상 확장 시드 데이터 v1 — 일상 상황 30개 추가, 총 35개 상황 · 328건
- [x] GitHub Actions 자동 검증 워크플로(`validate.yml`) 추가
- [x] 캐릭터·페르소나 & 지역 사투리 12종 추가 — 14개 상황 · 168건 (총 49개 상황 · 496건, 30종 말투)
- [x] 콘셉트 캐릭터 6종 추가 — 14개 상황 · 84건 (총 49개 상황 · 580건, 36종 말투)
- [ ] 일상 상황 100개 × 18개 말투 = 1,800건 1차 데이터 구축 (현재 일상 35개 상황 · 328건, 전체 49개 상황 · 580건)
- [ ] 관계별(친한 친구 / 연인 / 직장 상사 / 고객 / 가족) 화용 변화 세트 추가
- [x] 지역 방언(경상·전라·충청·강원·제주) 선택 확장
- [ ] LLM Few-shot 프롬프트 빌더 및 Hugging Face Datasets 업로드

## 라이선스

- 데이터(`data/`): [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/) (출처 표기 시 상업적 이용 가능)
- 코드 및 스크립트(`scripts/`, `schema/`): MIT License
