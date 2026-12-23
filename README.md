# ko-maltu-db (한국어 사람 말투 병렬 데이터셋)

LLM·챗봇·창작 도구가 **번역투 없는 진짜 한국어 일상 말투**를 참고하고 변환할 수 있도록 만든 오픈소스 병렬 데이터셋입니다.

기존 `SmileStyle`(2022)이 소규모 토이 데이터셋·비상업(CC-BY-NC) 라이선스였던 한계를 넘어, **상황·화자 관계·감정·실제 어미 규칙**까지 구조화하고 누구나 상업적으로도 쓸 수 있도록(데이터 CC-BY-4.0, 코드 MIT) 설계했습니다.

## 특징

- **일상 대화 전반 커버**: 안부·부탁·거절·사과·칭찬·농담·불만·일정 조율·결제/예약·메신저 등 실제 자주 쓰는 상황 중심
- **병렬 구조 (`group_id`)**: 같은 의도의 발화를 여러 말투로 1:1 대응시켜 비교·Few-shot 프롬프팅·LoRA 학습에 바로 활용
- **관계/상황 메타데이터**: 단순 "반말/존댓말"이 아니라 `화자 관계`, `채널(대면/카톡/이메일)`, `감정`, `피해야 할 번역투`까지 기록
- **클린 라이선스**: 무단 크롤링 원문 대신 직접 작성·합성 후 사람 검수를 거친 문장만 수록

## 폴더 구조

```text
ko-maltu-db/
├─ data/
│  └─ seed/
│     └─ sample_parallel.jsonl   # 기본 병렬 시드 데이터 (예시 5개 상황 × 8개 말투 = 40건)
├─ schema/
│  └─ maltu.schema.json          # JSONL 레코드 검증 스키마
├─ scripts/
│  └─ validate.py                # 스키마·중복·통계 검증 스크립트
├─ .github/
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

## 로컬 검증

```bash
python3 scripts/validate.py
```

`data/` 아래 모든 `.jsonl` 파일의 필수 필드, 허용 `style` 코드, ID 중복, 말투별 분포를 검사합니다.

## 로드맵

- [x] 스키마 · 18종 일상 말투 분류표 · 시드 데이터(40건) · 검증 스크립트
- [ ] 일상 상황 100개 × 18개 말투 = 1,800건 1차 데이터 구축
- [ ] 관계별(친한 친구 / 연인 / 직장 상사 / 고객 / 가족) 화용 변화 세트 추가
- [ ] 지역 방언(경상·전라·충청·강원·제주) 선택 확장
- [ ] LLM Few-shot 프롬프트 빌더 및 Hugging Face Datasets 업로드

## 라이선스

- 데이터(`data/`): [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/) (출처 표기 시 상업적 이용 가능)
- 코드 및 스크립트(`scripts/`, `schema/`): MIT License
