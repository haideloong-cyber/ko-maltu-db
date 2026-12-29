# ko-maltu-db 릴리즈 diff — v1.5.3 → v1.5.4

- 비교 기준: `git ref v1.5.3`
- 현재 데이터: `data`

## 1. 전체·트랙별 레코드 증감

| 항목 | 이전 | 현재 | 증감 |
| --- | ---: | ---: | ---: |
| **전체 레코드** | 10,866 | 10,866 | 0 |
| Track A · rewrite (리라이트) | 5,000 | 5,000 | 0 |
| Track B · generative (생성형) | 4,600 | 4,600 | 0 |
| Track C · multiturn (대화) | 1,040 | 1,040 | 0 |
| Track C · 멀티턴 턴 | 3,312 | 3,312 | 0 |
| Track D · long_horizon (긴 호흡 대화) | 26 | 26 | 0 |
| Track D · 긴 호흡 턴 | 240 | 240 | 0 |
| Track E · emotion_matrix (감정 변주) | 100 | 100 | 0 |
| Track F · adversarial (거친 입력 방어) | 100 | 100 | 0 |
| 상황(group_id) 수 | 299 | 299 | 0 |
| 말투(style) 수 | 36 | 36 | 0 |
| 3트랙 데이터 파일 수 | 39 | 39 | 0 |
| 캐릭터 시트 수 | 100 | 100 | 0 |

## 2. 분포 변화 (style / tension / emotion / provenance)

### style 분포 (레코드 + 멀티턴 턴)

- 변화 없음 — 36종 모두 동일 (prev 36종 / cur 36종).

### tension 분포 (생성형 + 멀티턴 턴)

- 변화 없음 — 4종 모두 동일 (prev 4종 / cur 4종).

### emotion 분포 (레코드 + 멀티턴 턴)

- 변경된 항목 2종 (동일 332종)

| 값 | 이전 | 현재 | 증감 |
| --- | ---: | ---: | ---: |
| `수긍` | 69 | 68 | -1 |
| `공유` | 7 | 8 | +1 |

### provenance 분포 (레코드)

- 변화 없음 — 2종 모두 동일 (prev 2종 / cur 2종).

## 3. 파일 변경 (`SHA256SUMS`)

- 이전 41개 → 현재 41개 · 추가 **0** · 삭제 **0** · 변경 **38** · 동일 **3**

### 변경된 파일

- `data/adversarial/noise_oof_defense_v11.jsonl`
- `data/emotion_matrix/emotion_matrix_v11.jsonl`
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
