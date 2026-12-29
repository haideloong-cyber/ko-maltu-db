# 인간 검수용 골든 후보 시트 & `provenance: human` 반영 가이드 (v1.0.1)

> **v1.5.0 검수 완료**: 36개 전 스타일 × 3건 = **108건**을 김재현님(`human_kimjaehyeon`)이 직접 검수해 원문 통과 94건 + 직접 수정 14건을 확정했고, 108건 전부를 `provenance: "human"` · `reviewed_by_native: true`로 반영했습니다(`scripts/migrate_v1_5_0.py`). `eval/human_golden_candidates_styles_108.csv`는 108/108 `approved=TRUE`(수정 14건), `eval/human_golden_quick30.csv`는 30/30 `approved=TRUE`(수정 8건, `current_provenance: human`)이며, 나머지 10,758건(캐릭터 시트 100종 포함)은 `provenance: "synthetic_edited"`를 유지합니다(`human: 108 / synthetic_edited: 10,758`). **v1.5.1 추가**: 이 108건은 `data/human_regression/golden_108_v1.5.1.jsonl`(hg001~hg108, `record_type: "human_golden"`, `schema/human_golden_regression.schema.json`) 골든 회귀 스냅샷으로 정식 편입했고, 역할 반전 교정 8건(`g3113_historical_gentle`·`g2184_boss_oldschool`·`p0068_dialect_jeju`·`p0068_elder_grandpa`·`p0100_boss_oldschool`·`p0100_historical_scholar`·`p0105_historical_king`·`p0120_taxi_driver`)은 `review_notes`에 사유를 기록했습니다(`scripts/migrate_v1_5_1.py`). **v1.5.2 추가**: 잔여 역할 반전 교정 1건(`s0083_customer_support`)은 `review_notes`(22행째)에 사유를 기록하고 `data/human_regression/golden_108_v1.5.1.jsonl` `hg022` 텍스트·`note`를 동기화했습니다(`scripts/migrate_v1_5_2.py`). 아래 2단계 절차는 새 레코드·새 후보를 검수할 때 그대로 씁니다.

`ko-maltu-db`의 레코드와 캐릭터 시트는 **AI가 생성하고 파이프라인 검수·수정을 거쳐 채택한 합성 데이터**(`provenance: "synthetic_edited"`)로 정직하게 태깅되어 있으며, 사람이 직접 검수·승인한 행만 `provenance: "human"`이 됩니다.
이 문서(`eval/HUMAN_GOLDEN_GUIDE.md`)는 시트와 스크립트를 이용하는 **2단계 절차**를 설명합니다. 이 시트와 스크립트는 **사람이 실제로 눈으로 검수하고 승인한 레코드만** `provenance: "human"`으로 바꿀 수 있게 돕는 2단계 도구입니다.

> ⚠️ **절대 자동으로 `human`을 찍지 않습니다.** `approved` 열에 사람이 직접 승인 표시를 한 행만 반영됩니다.
> `reviewed_by_native: true`도 같은 승인 행에만 붙습니다. 검수한 적 없는 레코드를 승인 표시하지 마세요.

## 준비된 파일

| 파일 | 내용 |
| --- | --- |
| `eval/human_golden_candidates_styles_108.csv` | **편집용 검수 시트** — 36개 `style` × 3건 = **108건** (말투별 rewrite 1 + generative 2). Excel/Google Sheets/Numbers에서 열어 `edited_text`·`approved`를 채웁니다(UTF-8 BOM 포함). |
| `eval/human_golden_candidates_styles_108.md` | 같은 108건의 **읽기용 미리보기** (말투별 3건, 원문·대사·피해야 할 표현). |
| `eval/unseen_60_reference.csv` / `.md` | `eval/unseen_60_rubric.jsonl` **60개 평가 프롬프트**의 깔끔한 레퍼런스 내보내기(평가셋 수정용이 아님). |
| `scripts/build_human_golden_candidates.py` | 위 4개 파일을 결정적으로 다시 생성(`--check`로 최신 여부 확인). |
| `scripts/apply_human_golden.py` | 사람이 승인한 행만 `data/` 원본에 반영하고 `data/SHA256SUMS`를 갱신. |

### 후보 선정 규칙 (108건)

- 36개 말투에서 각 3건: **rewrite 1건 + generative 2건** (`data/seed/`·`data/personas/`·`data/generative/`).
- 채널(`spoken`/`chat`/`email`)·도메인·페르소나·지역·상황(`group_id`)이 서로 겹치지 않도록 해시 기반 결정적 그리디 선택.
  모든 말투가 최소 2개 채널을 포함하며, rewrite가 generative에 없는 채널을 갖고 있으면 그 채널을 우선합니다.
- 멀티턴(`data/multiturn/`)은 턴 구조라 이 단일 발화 검수 시트에서는 제외합니다.

### CSV 열 설명

| 열 | 설명 |
| --- | --- |
| `record_id` | `data/` 원본 레코드의 고유 `id` (**수정 금지**) |
| `track`, `source_file` | `rewrite` / `generative`, 원본 파일 상대 경로 |
| `style`, `domain`, `category`, `channel` | 말투·도메인·카테고리·채널 |
| `relationship`, `emotion`, `persona`, `region` | 화자 관계·감정·페르소나·지역 |
| `situation`, `base_text` | 상황 설명, rewrite 원문(있으면) |
| `current_text` | 현재 수록된 대사 |
| `avoid_examples` | 피해야 할 번역투·부자연스러운 표현 (` \| ` 구분) |
| `current_provenance`, `current_reviewed_by_native` | 현재 값(후보는 모두 `synthetic_edited`) |
| **`approved`** | **사람이 검수·승인한 경우에만 `TRUE`/`1`/`yes`/`승인` 입력.** 빈칸·`FALSE`·`0`·`no`는 미승인. |
| **`edited_text`** | 선택. 대사를 고쳐야 하면 수정본 전체를 입력(비우면 `current_text` 그대로 승인). |
| `reviewer`, `review_notes` | 선택. 검수자·메모. |

## 2단계 워크플로

### 1단계 — 사람이 검수·편집

1. `eval/human_golden_candidates_styles_108.csv`를 표 계산 프로그램에서 엽니다.
2. `situation`·`current_text`·`avoid_examples`를 읽고 자연스러운 한국어 말투인지 확인합니다.
   - 고칠 점이 있으면 **`edited_text`에 수정한 대사 전체**를 적습니다(해당 말투의 어미·호칭·톤에 맞게).
   - 그대로 채택해도 된다고 판단하면 `edited_text`는 비웁니다.
3. 실제로 검수한 행에만 **`approved`에 `TRUE`** (또는 `1`/`yes`/`승인`)를 적습니다.
   - 검수하지 않은 행은 **빈칸 그대로** 둡니다. 승인하지 않은 행은 스크립트가 절대 건드리지 않습니다.
4. 선택적으로 `reviewer`(이름/핸들)와 `review_notes`를 남기고, **CSV(UTF-8)로 저장**합니다.

### 2단계 — 스크립트로 반영

```bash
# 1) 먼저 dry-run: 무엇이 바뀔지 확인 (파일 쓰지 않음)
python3 scripts/apply_human_golden.py --input eval/human_golden_candidates_styles_108.csv --dry-run

# 2) 승인된 행만 실제 반영 + data/SHA256SUMS 자동 갱신
python3 scripts/apply_human_golden.py --input eval/human_golden_candidates_styles_108.csv

# 3) 검증
python3 scripts/validate.py
python3 -m unittest discover -s tests -v
python3 scripts/eval_placeholders.py --scan-all
python3 scripts/stats.py | grep -i provenance   # human 건수 확인
git diff --stat
```

- 반영 내용: 승인된 레코드의 `text`를 `edited_text`로 교체(값이 있을 때만), `provenance: "human"`, `reviewed_by_native: true`.
- `edited_text` 규칙: 앞뒤 공백 제거 후 2자 이상이어야 하며, rewrite 레코드는 `base_text`와 달라야 합니다(검증기가 `base_text != text`를 요구).
- `data/SHA256SUMS`는 변경된 데이터 파일의 해시만 자동으로 다시 계산합니다(`--no-update-sha256`으로 비활성화 가능).
- 되돌리기: `git checkout -- data/` 후 다시 검수합니다(또는 `git diff`로 확인 후 해당 줄만 수정).

### JSONL 입력 예시

CSV 대신 JSONL을 쓸 수도 있습니다. 한 줄에 한 레코드, 승인은 불리언 `true`나 문자열 `"TRUE"`만 인정됩니다.

```json
{"record_id": "s0062_polite_neutral", "approved": true, "edited_text": "", "reviewer": "김재현"}
{"record_id": "g2184_boss_oldschool", "approved": "TRUE", "edited_text": "거, 택배는 내가 맡아 볼 테니 너는 일이나 봐라.", "review_notes": "어미 자연스러움"}
```

```bash
python3 scripts/apply_human_golden.py --input reviewed.jsonl --dry-run
python3 scripts/apply_human_golden.py --input reviewed.jsonl
```

## 안전장치

- **승인 0건이면 거부**: `approved`가 명시적으로 참인 행이 하나도 없으면 아무 파일도 쓰지 않고 종료 코드 `2`로 끝납니다.
- **오류가 있으면 아무것도 쓰지 않음**: 없는 `record_id`, 중복 승인, 2자 미만 `edited_text`, `base_text`와 같은 rewrite 수정안, 최상위 `text`가 없는 레코드(멀티턴 등)가 하나라도 있으면 종료 코드 `1`로 끝나고 파일은 그대로입니다.
- **미승인 행 무시**: `approved`가 빈칸·`FALSE`·`0`·`no`인 행은 `edited_text`를 적었더라도 절대 반영하지 않습니다.
- **멱등**: 이미 `human` + `reviewed_by_native: true`이고 수정안이 없는 레코드는 `already human`으로 표시하고 파일을 다시 쓰지 않습니다.
- **원본 서식 보존**: 변경된 줄만 `ensure_ascii=False` compact JSON으로 다시 쓰고, 변경하지 않은 줄은 원문 그대로 둡니다.

## 60건 평가 프롬프트 레퍼런스

`eval/unseen_60_reference.csv` / `eval/unseen_60_reference.md`는 `eval/unseen_60_rubric.jsonl` 60건(시트 20종 × 3상황)의
`eval_id`·`sheet_id`·`style`·`situation`·`intent`·`disqualifiers`·`reference_hint`·`sheet_summary`를 읽고 나누기 쉽게 정리한 것입니다.
평가셋 자체를 바꾸려면 원본 `eval/unseen_60_rubric.jsonl`과 `eval/RUBRIC.md`·`scripts/eval_sheet.py`를 함께 봅니다.
