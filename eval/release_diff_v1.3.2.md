# ko-maltu-db 릴리즈 diff — v1.3.1 → v1.3.2

- 비교 기준: `git ref v1.3.1`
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

- 이전 41개 → 현재 41개 · 추가 **0** · 삭제 **0** · 변경 **0** · 동일 **41**

SHA256SUMS 기준 변경된 파일이 없습니다.

## 4. 메모

- v1.3.2는 문서·감사·검수 시트 정비 릴리즈입니다(데이터 원문·수·체크섬 무변경).
- 추가: CHANGELOG.md, docs/DATA_REFERENCE.md, docs/TOOLS.md, eval/QUALITY_AUDIT_v1.3.2.md, eval/human_golden_quick30.csv/.md, scripts/build_human_golden_quick30.py, tests/test_v1_3_2.py
