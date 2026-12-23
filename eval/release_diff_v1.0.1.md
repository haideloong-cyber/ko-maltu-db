# ko-maltu-db 릴리즈 diff — v1.0.0 → v1.0.1

- 비교 기준: `git ref v1.0.0`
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

- 변화 없음 — 1종 모두 동일 (prev 1종 / cur 1종).

## 3. 파일 변경 (`SHA256SUMS`)

- 이전 38개 → 현재 38개 · 추가 **0** · 삭제 **0** · 변경 **0** · 동일 **38**

SHA256SUMS 기준 변경된 파일이 없습니다.

## 4. 메모

- v1.0.1: CITATION.cff, examples/game_prompts_sample.json, HF configs 13종, human golden review sheet + apply script. 데이터 파일 변경 없음(0).
