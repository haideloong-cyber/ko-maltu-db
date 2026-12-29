# ko-maltu-db 품질 감사 리포트 (v1.5.1) — v1.5.0 → v1.5.1 전후 비교

- 대상 데이터: **v1.5.1** = v1.5.0과 같은 스냅샷 규모(**10,866건 · 데이터 JSONL 39개 · 캐릭터 시트 100종**)에서, **상황 ↔ 대사 역할 반전(화자·상대 뒤바뀜)을 전수 교정**하고 **사람 검수 108건 골든 회귀 스냅샷·시각화 차트 4종·HF 정리**를 더한 릴리즈 (`human: 108 / synthetic_edited: 10,758` 유지)
- 감사일: 2026-12-29
- 방법: `v1.5.0`(`git tag v1.5.0`, `89aed53`)와 `v1.5.1`의 `data/` 39개 JSONL을 표준 라이브러리로 스캔. 누수 수치는 `scripts/audit_leakage.py`(임계치 0.92, `reconstructed_from_data`) 실행 결과입니다.
- 변경 규모: `data/` **41개 체크섬 파일 중 13개 파일 변경 · 981레코드**(text 978건 + Track C participants 3건). 레코드 수·파일 수·시트 수·행 추가·삭제·턴 text 변경은 없습니다.

---

## 1. 핵심 요약 (v1.5.0 → v1.5.1)

| 항목 | v1.5.0 | v1.5.1 | 비고 |
| --- | ---: | ---: | --- |
| 전체 레코드 / 데이터 JSONL / 시트 | 10,866건 / 39개 / 100종 | **10,866건 / 39개 / 100종** | 동일 (행 추가·삭제 0) |
| `provenance: human` / `synthetic_edited` | 108 / 10,758 | **108 / 10,758** | 변동 없음 |
| ↳ 검수 108건 중 text 교정 | — | **8건** (human) | `review_notes`에 사유 기록(`human_kimjaehyeon` 승인 원문 유지 후 화자 방향만 수정) |
| ↳ synthetic_edited 교정 | — | **970건** (text 970 + participants 3 중 3건은 multiturn) | Track A 892(rewrite) + Track B 86(generative) − human 8 = 970 |
| text 수정 | — | **978건** (rewrite 892 + generative 86) | Track B 86 · Track A v4 212 · Track A v5 680 |
| Track C participants 교정 | — | **3건** | `m0176` · `m0214` · `m0485` (turn text 불변) |
| Track C·D 턴 text 변경 | — | **0건** | — |
| 사람 검수 골든 회귀 스냅샷 | 없음 (후보 CSV만) | **108건** `data/human_regression/golden_108_v1.5.1.jsonl` | 36개 스타일 × 3건, 정규 데이터와 108/108 일치 검증 |
| 시각화 차트 | 없음 | **4종** (`docs/assets/*.svg`) | 순수 SVG(표준 라이브러리), README 3곳 삽입 |
| `validate.py` 하드 오류 | 0 | **0** | 경고 2줄 동일(방언 밈 당께 8·잉 6 · email 61/311 누락·18 한쪽만·232 both) |
| `eval_placeholders.py --scan-all` 오류 | 0 | **0** | 41개 파일 · 10,966건 · 13,452텍스트(`human_regression` 폴더는 중복 스캔 제외) |
| 골드 스타일 적합도 (`eval_style --self-test`) | 100.0% | **100.0%** | 5,000/5,000 |
| 방언 지역 표지 (`test_v1_3_1` 마커) | 0건 누락 | **0건 누락** | 재작성 13건에 지역 표지 보강 |
| 누수 감사 임계치 0.92 이상 쌍 | 7쌍 | **7쌍** | 동일 7쌍(신규 0) · 최고 0.9630 |
| ↳ 임계치 0.95 / 0.90 이상 쌍 | 2 / 18쌍 | **2 / 18쌍** | 동일 18쌍(신규 0) |
| ↳ SFT char3 / char4 / word3 / word4 containment | 91.97 / 79.64 / 19.49 / 9.89% | **92.07 / 79.99 / 21.17 / 11.23%** | 재작성 978건으로 어휘 겹침 소폭 상승(§6) |
| DPO 페어 · 시트 위반 | 28,605 · 8,581(30.00%) | **28,605 · 8,581(30.00%)** | `wrong_addressing` 1,505 · `taboo_word` 2,453 · `modern_slang` 2,454 · `ending_mismatch` 2,169 · `avoid_example` 20,024 |
| SFT 샘플 | 10,640 · 시트 주입 8,802/1,838 | **동일** | 978건 교정 반영 재빌드 |
| `data/SHA256SUMS` | 41개 | **41개 (13개 변경 · 28개 동일)** | `sha256sum -c` 41/41 OK |
| `dpo_train_balanced` SHA256 | `ed1bc010…` | **`0db576649aa09ecc8c0ec621fc08d132606a5d7953a173190760123501639166`** | 3분할 합산도 동일(`MATCH: True`) |
| 단위 테스트 | 610 PASS | **640 PASS** | 신규 `tests/test_v1_5_1.py` + 기존 테스트 실측치 갱신 |

---

## 2. ① 상황 ↔ 대사 역할 반전 전수 교정 (978 text + 3 participants)

기준: **화자는 상황 속에서 말하는 사람**이어야 한다. 예를 들어 "배달 음식이 식어서 항의하는 상황"이면 대사는 고객의 항의여야지, 가게·상대를 조언하는 말이면 역할이 뒤바뀐 것이다. 반대로 화자의 의견·평·제안(예: "이번 주말엔 산이 좋다")은 정상으로 보고 그대로 두었다.

| 구분 | 대상 | 건수 |
| --- | --- | ---: |
| Track B 생성형 | `data/generative/`(86건) | 86 (human 2 포함) |
| Track A v4 | `data/personas/characters_and_dialects_v4.jsonl` | 212 (human 2 포함) |
| Track A v5 | `data/personas/characters_and_dialects_v5.jsonl` | 680 (human 4 포함) |
| Track C 멀티턴 participants | `m0176` · `m0214` · `m0485` | 3 (turn text 불변) |
| **합계** | 13개 파일 | **981레코드** (text 978 + participants 3) |

- **Track C participants 3건**: `m0176` `["아들","어머니"]→["어머니","아들"]` · `m0214` `["선배","후배"]→["후배","선배"]` · `m0485` `["손님 A","은행 직원 B"]→["은행 직원 A","손님 B"]` — 대화 발화(turns)는 그대로 두고 참여자 라벨의 화자 순서만 바로잡았다.
- **유지(정상) 레코드**: 첫 문장이 이미 화자의 의견·평·제안이거나 다른 말투로 재작성할 이유가 없는 레코드는 건드리지 않았다(Track A v5 40그룹 720건 중 40건 유지: `p0111` 16건 · `p0117` 7건 · `p0120_dialect_chungcheong` 1건 · `p0133` 8건 · `p0125`/`p0126`/`p0128`/`p0129`/`p0104`/`p0121`의 chuuni 등 8건).
- **human 108건 중 교정 8건**(모두 `review_notes`에 사유 기록, reviewer `human_kimjaehyeon`):

| record_id | 스타일 | v1.5.0 | v1.5.1 |
| --- | --- | --- | --- |
| `g3113_historical_gentle` | historical_gentle | 음식에 이물질이 나왔소? 대단히 송구하오. 즉시 환불해 드리겠소. | 주모, 음식에 이물질이 나왔소. 이게 무슨 일이오? 당장 환불해 주시오. |
| `g2184_boss_oldschool` | boss_oldschool | 야, 택배는 내가 맡아 볼 테니 너는 일 봐라. | 야, 나 지금 시간이 없어서 그런데, 이 택배 좀 대신 부쳐 줘라. |
| `p0068_dialect_jeju` | dialect_jeju | 결재 받으야 되수꽈? 제가 말씀드리겠수다. | 부장님, 급한 서류인데 결재 좀 해 주십서. 부탁하우다. |
| `p0068_elder_grandpa` | elder_grandpa | (v1.5.0 승인 원문) | 화자 방향만 교정 — 상세 문구는 `data/personas/characters_and_dialects_v4.jsonl` |
| `p0100_boss_oldschool` | boss_oldschool | 식어서 왔어? 가게에 연락해봐. | 음식이 다 식어서 왔어? 이건 좀 아니지. 가게에 연락해라. |
| `p0100_historical_scholar` | historical_scholar | (v1.5.0 승인 원문) | 화자 방향만 교정 |
| `p0105_historical_king` | historical_king | 미용실 예약이라니, 금요일로 잡도록 하거라. | 이번 주 금요일에 펌 예약이 가능하겠느냐? 과인이 묻노라. |
| `p0120_taxi_driver` | taxi_driver | 식당까지 모셔다 드릴까요? 목적지가 어디세요? | 이번 주말에 온 가족이 외식하는 거 어때요? 식당까지 모셔다 드릴게요. 목적지가 어디세요? |

- **대표 예시 4건**(교정 전 → 후):
  1. `g3113_historical_gentle`(human · generative) — `음식에 이물질이 나왔소? 대단히 송구하오. 즉시 환불해 드리겠소.` → `주모, 음식에 이물질이 나왔소. 이게 무슨 일이오? 당장 환불해 주시오.`
  2. `p0100_boss_oldschool`(human · rewrite) — `식어서 왔어? 가게에 연락해봐.` → `음식이 다 식어서 왔어? 이건 좀 아니지. 가게에 연락해라.`
  3. `p0064_taxi_driver`(synthetic_edited · rewrite) — `늦으시면 택시 타고 오세요. 안전하게 모시고 싶네요.` → `미안해요, 길이 막혀서 십 분쯤 늦을 것 같아요. 천천히 나와 주세요.`
  4. `m0214`(멀티턴 participants) — `["선배","후배"]` → `["후배","선배"]` (발화 4턴은 불변)
- 교정 과정에서 새로 생긴 0.90 이상 근접 쌍(4건)은 표현을 다양화해 다시 0.90 미만으로 낮췄다(`p0067` 계열 · `p0100` · `p0101` · `p0110` 등).
- 재작성 기준: `scripts/migrate_v1_5_1.py`에 `TEXT_FIX` 978건 · `PARTICIPANTS_FIX` 3건 · `REVIEW_NOTES_V151` 8건을 박아 두었고 `--check` 멱등(`text_fixed=0 participants_fixed=0 records_changed=0 data_files_changed=0 sheet_rows_changed=0 sheet_files_changed=0`). 이전 `migrate_v1_2_0`·`v1_3_1`·`v1_4_0`~`v1_5_0`의 교정 표도 v1.5.1 텍스트로 동기화해 구 마이그레이션 `--check`도 멱등이다.

---

## 3. ② 사람 검수 108건 골든 회귀 스냅샷 편입

- 파일: `data/human_regression/golden_108_v1.5.1.jsonl` (108줄 · hg001~hg108)
- 스키마: `schema/human_golden_regression.schema.json` (`record_type: "human_golden"`, `source_record_id`, `text`, `review_status`, `reviewer`, `verified: true`)
- 빌더: `scripts/build_human_golden_regression.py` (`--check` OK) — `eval/human_golden_candidates_styles_108.csv`와 정규 데이터를 대조해 결정적으로 생성
- 구성: 36개 필수 스타일 × 3건 = **108건** (rewrite 36 + generative 72 · 승인 94 + 직접 수정 14 · spoken 42 · chat 40 · email 26), `provenance: human` · `reviewed_by_native: true`, `note` 21건(원 검수 메모 14 + v1.5.1 역할 반전 사유 7 추가분, 기존 `p0100_boss_oldschool` 메모는 v1.5.1 사유로 대체)
- 검증: `scripts/validate.py`가 `data/human_regression/` 레코드의 `record_type`으로 분기해 스키마·`provenance`·`reviewed_by_native`·`verified`를 검사하고, **`source_record_id`의 정규 데이터 `text`·`style`·`channel`·`domain`·`situation`과 정확히 일치**하는지 교차 검증한다(108/108 일치). 기존 `human_regression` 쌍(`record_type: "human_regression"`)은 0건 유지.
- 기존 가드 테스트 11개(`test_v1_2_0`·`v1_2_1`·`v1_3_0`·`v1_3_1`·`v1_3_2`·`v1_4_0`~`v1_4_4`·`v1_5_0`)의 `human_regression/*.jsonl == []` 단언을 `["golden_108_v1.5.1.jsonl"]`로 갱신했다.
- `scripts/eval_placeholders.py --scan-all`은 `human_regression` 폴더를 중복 스캔 대상에서 제외한다(정규 데이터의 치환자 레코드 120건 `{token}`이 골든 스냅샷에도 있으므로).
- `scripts/stats.py`는 `human_golden 회귀 스냅샷: 108건 · human_regression 쌍: 0건`을 별도 줄로 표시한다(10,866건 본 데이터 카운트와 분리).

---

## 4. ③ 시각화 차트 4종 (`docs/assets/`)

| 파일 | 내용 |
| --- | --- |
| `docs/assets/style_distribution.svg` | 36개 말투 분포 — 레코드 text 9,800 + 멀티턴·긴호흡 턴 3,552 = 13,352 발화 기준, 순위·건수 |
| `docs/assets/channel_track_matrix.svg` | 트랙(A·B·C 턴·E·F) × 채널(spoken/chat/email) 히트맵 + 합계 |
| `docs/assets/provenance_coverage.svg` | `human` 108(36/36 스타일, 1.0%) vs `synthetic_edited` 10,758(99.0%) 구성 |
| `docs/assets/quality_trajectory.svg` | v1.3.2 → v1.5.1 품질 추이: 테스트 수 441→640 · 웃음 꼬리 113→0 · 누수 0.92 이상 30→7 · 방언 region 누락 13→0 · human 0→108 |

- 생성: `scripts/generate_charts.py` — 외부 패키지 없이 표준 라이브러리로 `data/`를 읽어 순수 SVG를 결정적으로 생성(`--check` OK). matplotlib 등 의존성 0.
- 삽입: `README.md`(한국어) · `README.en.md`(영어) · `dataset_card/README.md`(HF 카드) — 같은 상대 경로 `docs/assets/*.svg` (GitHub·HF 저장소 루트에 같은 파일을 올려 두면 양쪽 모두 렌더).

---

## 5. ④ 연동 산출물·HF 정리

### 5.1 검증·파생 산출물

| 도구 | 결과 |
| --- | --- |
| `python3 scripts/validate.py` | `OK: 10866 records across 39 file(s)` · 하드 오류 0 · 경고 2줄(방언 밈 당께 8·잉 6, email 61/311 누락·18 한쪽만·232 both) · `human_golden 108 record(s) · styles 36` |
| `python3 scripts/eval_placeholders.py --scan-all` | 0건 (41개 파일 · 10,966건 · 13,452텍스트) |
| `python3 scripts/eval_style.py --self-test` | 스타일 어미 적합도 100.0% (5,000/5,000) · SELF-TEST PASS |
| `python3 scripts/audit_leakage.py` | 0.92 이상 7쌍 · 최고 0.9630 · 0.95 2쌍 · 0.90 18쌍 · char3/char4/word3/word4 = 92.07/79.99/21.17/11.23% |
| `sha256sum -c data/SHA256SUMS` | 41/41 OK |
| `python3 scripts/split_jsonl.py --verify …` | `parts=3 … MATCH=True` |

### 5.2 `dist/` 전체 재빌드

- SFT: `sft_openai.jsonl` 10,640 · `sft_sharegpt.jsonl` 10,640 · `sft_sheet_train_openai.jsonl` 8,802 · `sft_sheet_eval_unseen_openai.jsonl` 1,838
- DPO: `dpo_train_balanced.jsonl` **23,694** · `dpo_eval_unseen_balanced.jsonl` **4,911** · `dpo_stage1_translationese.jsonl` 16,586 · `dpo_stage2_sheet_compliance.jsonl` 7,108
  - 유형: `avoid_example` 20,024 · `wrong_addressing` 1,505 · `taboo_word` 2,453 · `modern_slang` 2,454 · `ending_mismatch` 2,169 (합 28,605, 시트 위반 8,581 = 30.00%)
  - `dpo_train_balanced.jsonl` SHA256 `0db576649aa09ecc8c0ec621fc08d132606a5d7953a173190760123501639166` (36,747,934 B)
  - 3분할: `part1` 8,076행/12,582,539 B · `part2` 7,969행/12,581,714 B · `part3` 7,649행/11,583,681 B, 합산 SHA256 `MATCH: True`
- HF 패키지: `ko_maltu_db.jsonl` 5,000(2c4aa461…) · `native_ko_v1.jsonl` 4,600(8fa3313b…) · `conversations_v1.jsonl` 1,040(1195c713…) · `virtual_sheets_train/eval_unseen` · `dist/README.md` · `dist/SHA256SUMS`
- 게임 프롬프트: `dist/game_prompts.json` · `dist/game_prompts_eval_unseen.json` · `examples/game_prompts_sample.json`(data_version `v1.5.1`, prompt_count 12)

### 5.3 HF 정리

- `eval/human_golden_candidates_styles_108.csv`·`.md` 업로드(루트)
- 루트 구버전 정리: `QUALITY_AUDIT_v1.3.2.md`~`QUALITY_AUDIT_v1.4.4.md` 6개, `release_diff_v1.0.0.md`~`release_diff_v1.4.4.md`/`.json` 13개 파일을 HF 루트에서 삭제하고, 최신 `QUALITY_AUDIT_v1.5.1.md` · `release_diff_v1.5.1.md` · `docs/assets/*.svg` 4종을 추가

---

## 6. 남아 있는 경고·한계 (정직한 기록)

- **n-gram containment 소폭 상승**: 978건 재작성을 반영해 SFT char3 91.97→**92.07%**, char4 79.64→**79.99%**, word3 19.49→**21.17%**, word4 9.89→**11.23%**. 임계치 0.92 이상 쌍은 7쌍 그대로(신규 0)이고 완전 중복 0건이지만, 재작성 문장이 상황 어휘를 더 자연스럽게 공유하면서 containment가 올랐다. v1.3.x에서 줄인 템플릿 준중복(0쌍)은 유지된다.
- **`validate.py` 경고 2줄 동일**: dialect meme(`당께` 8 · `잉` 6)은 의도된 방언 밈 경고, email 인사·맺음말 `both` 232/311 · 한쪽만 18 · 누락 61은 v1.5.0과 같다.
- **DPO 유형 분포 변동**: 재작성 문장에 호칭·어미·금기어 치환이 가능한 위치가 바뀌어 `wrong_addressing` 1,492→1,505 · `taboo_word` 2,457→2,453 · `ending_mismatch` 2,175→2,169 · `modern_slang` 2,457→2,454. 시트 위반 총계 8,581(30.00%)와 train/eval 비율은 유지.
- **human 108건 중 8건 교정**: 원 검수 승인 원문을 화자 방향에 맞게 고쳤다. `eval/human_golden_candidates_styles_108.csv`의 `current_text`·`review_notes`에 반영했고 `edited_text`는 사람이 직접 편집한 14건의 기록(이 중 재교정 1건은 최종 text로 동기화).
- **HF 루트 정리 범위**: HF 파일 목록 API/웹 UI에서 삭제 가능한 구버전 문서만 정리했다. 삭제 권한 오류·부분 실패가 있으면 결과 보고에 그대로 남긴다.
- 차트는 matplotlib 없이 순수 SVG로 만들었다(의존성 0). HF 카드에서 상대 경로 SVG 미리보기가 보이지 않으면 GitHub Raw URL로 대체한다.

---

## 7. 재현 방법

```bash
# 0) 검증(경고 포함)
python3 scripts/validate.py

# 1) 유효성·분포 / 자리표시자 잔재 / 스타일 골드 적합도
python3 scripts/eval_placeholders.py --scan-all
python3 scripts/eval_style.py --self-test

# 2) 누수 감사(리포트 재생성 포함)
python3 scripts/audit_leakage.py --threshold 0.92 --json eval/leakage_report_v1.json --md eval/LEAKAGE_REPORT.md

# 3) 릴리즈 diff / 체크섬 / DPO 분할·병합 일치 검증
python3 scripts/release_diff.py --prev-ref v1.5.0 --to-version v1.5.1 --out eval/release_diff_v1.5.1.md --json eval/release_diff_v1.5.1.json
sha256sum -c data/SHA256SUMS
python3 scripts/split_jsonl.py --verify dist/dpo_train_balanced.jsonl dist/dpo_train_balanced.part*.jsonl

# 4) 골든 회귀 스냅샷·차트 재생성 확인 / 마이그레이션 멱등
python3 scripts/build_human_golden_regression.py --check
python3 scripts/generate_charts.py --check
python3 scripts/migrate_v1_5_1.py --check

# 5) 단위 테스트(신규 tests/test_v1_5_1.py 포함)
python3 -m unittest discover -s tests
```
