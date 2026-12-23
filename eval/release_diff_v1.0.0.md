# ko-maltu-db 릴리즈 diff — v0.9.0 → v1.0.0

- 비교 기준: `git ref v0.9.0`
- 현재 데이터: `data`

## 1. 전체·트랙별 레코드 증감

| 항목 | 이전 | 현재 | 증감 |
| --- | ---: | ---: | ---: |
| **전체 레코드** | 10,640 | 10,640 | 0 |
| Track A · rewrite (리라이트) | 5,000 | 5,000 | 0 |
| Track B · generative (생성형) | 4,600 | 4,600 | 0 |
| Track C · multiturn (대화) | 1,040 | 1,040 | 0 |
| Track C · 멀티턴 턴 | 3,312 | 3,312 | 0 |
| 상황(group_id) 수 | 299 | 299 | 0 |
| 말투(style) 수 | 36 | 36 | 0 |
| 3트랙 데이터 파일 수 | 36 | 36 | 0 |
| 캐릭터 시트 수 | 100 | 100 | 0 |

## 2. 분포 변화 (style / tension / emotion / provenance)

### style 분포 (레코드 + 멀티턴 턴)

- 변화 없음 — 36종 모두 동일 (prev 36종 / cur 36종).

### tension 분포 (생성형 + 멀티턴 턴)

- 변화 없음 — 4종 모두 동일 (prev 4종 / cur 4종).

### emotion 분포 (레코드 + 멀티턴 턴)

- 변화 없음 — 295종 모두 동일 (prev 295종 / cur 295종).

### provenance 분포 (레코드)

- 변경된 항목 2종 (동일 0종)

| 값 | 이전 | 현재 | 증감 |
| --- | ---: | ---: | ---: |
| `(미기재)` | 10,640 | 0 | -10,640 |
| `synthetic_edited` | 0 | 10,640 | +10,640 |

## 3. 파일 변경 (`SHA256SUMS`)

- 이전 38개 → 현재 38개 · 추가 **0** · 삭제 **0** · 변경 **38** · 동일 **0**

### 변경된 파일

- `data/generative/in_character_refusal_v9.jsonl`
- `data/generative/native_ko_batch1.jsonl`
- `data/generative/native_ko_batch2.jsonl`
- `data/generative/native_ko_batch3.jsonl`
- `data/generative/native_ko_batch4.jsonl`
- `data/generative/native_ko_batch5.jsonl`
- `data/generative/native_ko_batch6.jsonl`
- `data/generative/native_ko_batch7.jsonl`
- `data/generative/native_ko_batch8.jsonl`
- `data/generative/native_ko_batch9.jsonl`
- `data/generative/native_ko_rare_v8.jsonl`
- `data/generative/native_ko_v1.jsonl`
- `data/generative/placeholder_josa_v9.jsonl`
- `data/generative/short_reactions_v9.jsonl`
- `data/multiturn/conversations_batch1.jsonl`
- `data/multiturn/conversations_batch2.jsonl`
- `data/multiturn/conversations_batch3.jsonl`
- `data/multiturn/conversations_batch4.jsonl`
- `data/multiturn/conversations_batch5.jsonl`
- `data/multiturn/conversations_rare_v8.jsonl`
- `data/multiturn/conversations_v1.jsonl`
- `data/personas/archetypes_v1.jsonl`
- `data/personas/characters_and_dialects_v1.jsonl`
- `data/personas/characters_and_dialects_v2.jsonl`
- `data/personas/characters_and_dialects_v3.jsonl`
- `data/personas/characters_and_dialects_v4.jsonl`
- `data/personas/characters_and_dialects_v5.jsonl`
- `data/seed/everyday_ko_balance_v3.jsonl`
- `data/seed/everyday_ko_batch1.jsonl`
- `data/seed/everyday_ko_batch2.jsonl`
- `data/seed/everyday_ko_batch3.jsonl`
- `data/seed/everyday_ko_batch4.jsonl`
- `data/seed/everyday_ko_batch5.jsonl`
- `data/seed/everyday_ko_v1.jsonl`
- `data/seed/everyday_ko_v2.jsonl`
- `data/seed/sample_parallel.jsonl`
- `data/sheets/virtual_sheets_eval_unseen.jsonl`
- `data/sheets/virtual_sheets_train.jsonl`

## 4. 메모

- v1.0.0은 8대 개선(누수 임계치 0.92·교차 검증·provenance·Track A 정책·조사 정밀 검사·GPU 없는 예측 채점·게임 프롬프트 프리셋·릴리즈 diff 자동화) 릴리즈입니다.
- 모든 레코드·시트에 provenance=synthetic_edited가 추가되어 38개 데이터 파일의 SHA256이 모두 변경되었고, 레코드 수·분포(style/tension/emotion)는 동일합니다.
