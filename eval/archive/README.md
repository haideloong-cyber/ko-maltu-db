# eval/archive — 과거 버전 감사 리포트 · 릴리즈 diff 아카이브

`eval/` 루트를 읽기 쉽게 유지하려고 **과거 버전** 산출물만 이 폴더로 모았습니다(데이터 변경 없음, 문서 정리 커밋).
현재 기준선 파일은 `eval/` 루트에 그대로 있습니다.

- 최신 감사 리포트: [`eval/QUALITY_AUDIT_v1.6.0.md`](../QUALITY_AUDIT_v1.6.0.md) (+ [`eval/audit_v1_6_0_summary.json`](../audit_v1_6_0_summary.json) 스캔 요약)
- 최신 릴리즈 diff: [`eval/release_diff_v1.6.0.md`](../release_diff_v1.6.0.md) · [`eval/release_diff_v1.6.0.json`](../release_diff_v1.6.0.json)
- 핵심 문서: [`eval/BENCHMARK.md`](../BENCHMARK.md) · [`eval/RUBRIC.md`](../RUBRIC.md) · [`eval/LEAKAGE_REPORT.md`](../LEAKAGE_REPORT.md) · [`eval/HUMAN_GOLDEN_GUIDE.md`](../HUMAN_GOLDEN_GUIDE.md) · [`eval/HUMAN_REGRESSION_GUIDE.md`](../HUMAN_REGRESSION_GUIDE.md) · [`eval/PREDICTIONS_FORMAT.md`](../PREDICTIONS_FORMAT.md)

## 품질 감사 리포트 (`QUALITY_AUDIT_v*.md`)

| 파일 | 비교 범위 |
| --- | --- |
| [`QUALITY_AUDIT_v1.3.2.md`](QUALITY_AUDIT_v1.3.2.md) | v1.3.2 첫 감사 기준선 (`email` 인사·맺음말 · `style_shift` · 텍스트 단위 스타일 분포) |
| [`QUALITY_AUDIT_v1.4.0.md`](QUALITY_AUDIT_v1.4.0.md) | v1.3.2 → v1.4.0 |
| [`QUALITY_AUDIT_v1.4.1.md`](QUALITY_AUDIT_v1.4.1.md) | v1.4.0 → v1.4.1 |
| [`QUALITY_AUDIT_v1.4.2.md`](QUALITY_AUDIT_v1.4.2.md) | v1.4.1 → v1.4.2 |
| [`QUALITY_AUDIT_v1.4.3.md`](QUALITY_AUDIT_v1.4.3.md) | v1.4.2 → v1.4.3 |
| [`QUALITY_AUDIT_v1.4.4.md`](QUALITY_AUDIT_v1.4.4.md) | v1.4.3 → v1.4.4 |
| [`QUALITY_AUDIT_v1.5.0.md`](QUALITY_AUDIT_v1.5.0.md) | v1.4.4 → v1.5.0 (최초 36개 전 스타일 108건 사람 검수 골든셋) |
| [`QUALITY_AUDIT_v1.5.1.md`](QUALITY_AUDIT_v1.5.1.md) | v1.5.0 → v1.5.1 (역할 반전 981레코드 전수 교정 · 골든 회귀 스냅샷 · 차트 4종) |
| [`QUALITY_AUDIT_v1.5.2.md`](QUALITY_AUDIT_v1.5.2.md) | v1.5.1 → v1.5.2 (잔여 역할 반전·질문 이탈 95건 전수 교정 · 회귀 규칙 4종) |
| [`QUALITY_AUDIT_v1.5.3.md`](QUALITY_AUDIT_v1.5.3.md) | v1.5.2 → v1.5.3 (Cycle 2 정밀 감사: avoid 중복 268→0 · Track D/E/F·C 감사 · rewrite 저겹침 848 전수 분석) |
| [`REWRITE_DRIFT_AUDIT_v1.5.3.md`](REWRITE_DRIFT_AUDIT_v1.5.3.md) | v1.5.3 rewrite 저겹침 848 전수 드리프트 분석 |
| [`QUALITY_AUDIT_v1.5.4.md`](QUALITY_AUDIT_v1.5.4.md) | v1.5.3 → v1.5.4 (Cycle 3 감사: 경험 주체·역할 반전 56건 교정 · avoid/DPO rejected 품질 · Track C/F 재판독) |
| [`QUALITY_AUDIT_v1.5.5.md`](QUALITY_AUDIT_v1.5.5.md) | v1.5.4 → v1.5.5 (Cycle 4 감사: 생성형 응대자 화법 150건 교정(68→0) · DPO ending_mismatch 초과 319→0 · avoid 반복 가족 750→280쌍 · Track C/F 재판독) |
| [`QUALITY_AUDIT_v1.5.6.md`](QUALITY_AUDIT_v1.5.6.md) | v1.5.5 → v1.5.6 (Cycle 5 감사: 직업 페르소나 템플릿 누수 45건 교정 · DPO hard-negative 의미·길이 분산 · avoid 0.9+ 280→90쌍 · 첫 토큰 회복) |
| [`QUALITY_AUDIT_v1.5.7.md`](QUALITY_AUDIT_v1.5.7.md) | v1.5.6 → v1.5.7 (Cycle 6 감사: avoid 0.9+ 90→26쌍 · 선두 어절·첫 글자 분산 · DPO taboo_word 의미군 호환 슬롯화 · DPO rejected 첫 글자 회복) |
| [`QUALITY_AUDIT_v1.5.8.md`](QUALITY_AUDIT_v1.5.8.md) | v1.5.7 → v1.5.8 (Cycle 7 감사: taboo_word 문맥 fallback 395종 분산 · DPO rejected 첫 어절/첫 글자 회복 · avoid 0.9+ 3쌍 · 14자 끝말 캡 여유(≤50)) |
| [`QUALITY_AUDIT_v1.5.9.md`](QUALITY_AUDIT_v1.5.9.md) | v1.5.8 → v1.5.9 (Cycle 8 감사: 14자 끝말 캡 40 여유(최대 36) · avoid 첫 어절/첫 글자 분산 · taboo_word 상황 인지 fallback · 호명 다양화) |

## 릴리즈 diff (`release_diff_v*.*`)

`scripts/release_diff.py`가 생성한 버전 간 데이터 diff(41개 데이터 파일 기준, Markdown 요약 + JSON 원본)입니다.

| 버전 | 비교 범위 | 파일 |
| --- | --- | --- |
| v1.0.0 | v0.9.0 → v1.0.0 | [`release_diff_v1.0.0.md`](release_diff_v1.0.0.md) · [`.json`](release_diff_v1.0.0.json) |
| v1.0.1 | v1.0.0 → v1.0.1 | [`release_diff_v1.0.1.md`](release_diff_v1.0.1.md) · [`.json`](release_diff_v1.0.1.json) |
| v1.1.0 | v1.0.1 → v1.1.0 | [`release_diff_v1.1.0.md`](release_diff_v1.1.0.md) · [`.json`](release_diff_v1.1.0.json) |
| v1.1.1 | v1.1.0 → v1.1.1 | [`release_diff_v1.1.1.md`](release_diff_v1.1.1.md) · [`.json`](release_diff_v1.1.1.json) |
| v1.2.0 | v1.1.1 → v1.2.0 | [`release_diff_v1.2.0.md`](release_diff_v1.2.0.md) · [`.json`](release_diff_v1.2.0.json) |
| v1.2.1 | v1.2.0 → v1.2.1 | [`release_diff_v1.2.1.md`](release_diff_v1.2.1.md) · [`.json`](release_diff_v1.2.1.json) |
| v1.3.0 | v1.2.1 → v1.3.0 | [`release_diff_v1.3.0.md`](release_diff_v1.3.0.md) · [`.json`](release_diff_v1.3.0.json) |
| v1.3.1 | v1.3.0 → v1.3.1 | [`release_diff_v1.3.1.md`](release_diff_v1.3.1.md) · [`.json`](release_diff_v1.3.1.json) |
| v1.3.2 | v1.3.1 → v1.3.2 | [`release_diff_v1.3.2.md`](release_diff_v1.3.2.md) · [`.json`](release_diff_v1.3.2.json) |
| v1.4.0 | v1.3.2 → v1.4.0 | [`release_diff_v1.4.0.md`](release_diff_v1.4.0.md) · [`.json`](release_diff_v1.4.0.json) |
| v1.4.1 | v1.4.0 → v1.4.1 | [`release_diff_v1.4.1.md`](release_diff_v1.4.1.md) · [`.json`](release_diff_v1.4.1.json) |
| v1.4.2 | v1.4.1 → v1.4.2 | [`release_diff_v1.4.2.md`](release_diff_v1.4.2.md) · [`.json`](release_diff_v1.4.2.json) |
| v1.4.3 | v1.4.2 → v1.4.3 | [`release_diff_v1.4.3.md`](release_diff_v1.4.3.md) · [`.json`](release_diff_v1.4.3.json) |
| v1.4.4 | v1.4.3 → v1.4.4 | [`release_diff_v1.4.4.md`](release_diff_v1.4.4.md) · [`.json`](release_diff_v1.4.4.json) |
| v1.5.0 | v1.4.4 → v1.5.0 | [`release_diff_v1.5.0.md`](release_diff_v1.5.0.md) · [`.json`](release_diff_v1.5.0.json) |
| v1.5.1 | v1.5.0 → v1.5.1 | [`release_diff_v1.5.1.md`](release_diff_v1.5.1.md) · [`.json`](release_diff_v1.5.1.json) |
| v1.5.2 | v1.5.1 → v1.5.2 | [`release_diff_v1.5.2.md`](release_diff_v1.5.2.md) · [`.json`](release_diff_v1.5.2.json) |
| v1.5.3 | v1.5.2 → v1.5.3 | [`release_diff_v1.5.3.md`](release_diff_v1.5.3.md) · [`.json`](release_diff_v1.5.3.json) |
| v1.5.4 | v1.5.3 → v1.5.4 | [`release_diff_v1.5.4.md`](release_diff_v1.5.4.md) · [`.json`](release_diff_v1.5.4.json) |
| v1.5.5 | v1.5.4 → v1.5.5 | [`release_diff_v1.5.5.md`](release_diff_v1.5.5.md) · [`.json`](release_diff_v1.5.5.json) |
| v1.5.6 | v1.5.5 → v1.5.6 | [`release_diff_v1.5.6.md`](release_diff_v1.5.6.md) · [`.json`](release_diff_v1.5.6.json) |
| v1.5.7 | v1.5.6 → v1.5.7 | [`release_diff_v1.5.7.md`](release_diff_v1.5.7.md) · [`.json`](release_diff_v1.5.7.json) |
| v1.5.8 | v1.5.7 → v1.5.8 | [`release_diff_v1.5.8.md`](release_diff_v1.5.8.md) · [`.json`](release_diff_v1.5.8.json) |
| v1.5.9 | v1.5.8 → v1.5.9 | [`release_diff_v1.5.9.md`](release_diff_v1.5.9.md) · [`.json`](release_diff_v1.5.9.json) |

> 아카이브된 문서 안의 경로 표기는 이동 전 위치(`eval/QUALITY_AUDIT_v*.md`, `eval/release_diff_v*.*`)를 그대로 둔
> 역사 기록입니다. 현재 위치는 이 파일이 있는 `eval/archive/`이며, 바깥의 현행 문서·테스트·스크립트 참조는
> 모두 `eval/archive/...`로 갱신되어 있습니다. 전체 버전 연혁은 [`CHANGELOG.md`](../../CHANGELOG.md)를 보세요.
