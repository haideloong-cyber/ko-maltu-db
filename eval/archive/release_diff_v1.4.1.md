# ko-maltu-db 릴리즈 diff — v1.4.0 → v1.4.1

- 비교 기준: `git ref 3aa8d5b`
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

- 변화 없음 — 333종 모두 동일 (prev 333종 / cur 333종).

### provenance 분포 (레코드)

- 변화 없음 — 1종 모두 동일 (prev 1종 / cur 1종).

## 3. 파일 변경 (`SHA256SUMS`)

- 이전 41개 → 현재 41개 · 추가 **0** · 삭제 **0** · 변경 **32** · 동일 **9**

### 변경된 파일

- `data/adversarial/noise_oof_defense_v11.jsonl`
- `data/emotion_matrix/emotion_matrix_v11.jsonl`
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
- `data/multiturn/conversations_batch1.jsonl`
- `data/multiturn/conversations_batch2.jsonl`
- `data/multiturn/conversations_batch3.jsonl`
- `data/multiturn/conversations_batch4.jsonl`
- `data/multiturn/conversations_batch5.jsonl`
- `data/multiturn/conversations_rare_v8.jsonl`
- `data/multiturn/conversations_v1.jsonl`
- `data/multiturn/long_horizon_v11.jsonl`
- `data/personas/archetypes_v1.jsonl`
- `data/personas/characters_and_dialects_v2.jsonl`
- `data/personas/characters_and_dialects_v3.jsonl`
- `data/personas/characters_and_dialects_v4.jsonl`
- `data/personas/characters_and_dialects_v5.jsonl`
- `data/seed/everyday_ko_batch1.jsonl`
- `data/seed/everyday_ko_batch2.jsonl`
- `data/seed/everyday_ko_batch3.jsonl`
- `data/seed/everyday_ko_batch4.jsonl`
- `data/seed/everyday_ko_batch5.jsonl`
- `data/seed/everyday_ko_v1.jsonl`
- `data/seed/everyday_ko_v2.jsonl`

## 4. 메모

- v1.4.1: v1.4.0 심층 감사 결함 1~4번 일괄 개선 — spoken 채널 메신저 자모 196레코드 정리(Track F·채팅 상황 68건 chat 통일, 196건 구두 표현 재작성), Track F situation 명사 중복 39건 재작성, situation↔channel 불일치 47건 정리(메일 16→email · 전화 31→spoken), avoid_examples 상위 5개 끝맺음 597/301/299/279/276→117/102/102/106/105 및 120건 초과 프레임 분산(최대 121), validate 규칙 14 추가. 레코드 수·provenance 유지.
