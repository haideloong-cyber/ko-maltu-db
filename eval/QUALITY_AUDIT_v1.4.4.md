# ko-maltu-db 품질 감사 리포트 (v1.4.4) — v1.4.3 → v1.4.4 전후 비교

- 대상 데이터: **v1.4.4** = v1.4.3과 같은 스냅샷 규모(**10,866건 · 데이터 JSONL 39개 · 캐릭터 시트 100종 · 전부 `provenance: "synthetic_edited"` · `human` 0건**)에서, 작은 정리 2건(**방언 레코드 `region` 필드 누락 13건 보강 · `formal_deferential` 끝맺음 `'탁드립니다.'` 쏠림 완화**)과 **Hugging Face `dpo_train_balanced` 분할 파일**을 반영한 릴리즈
- 감사일: 2026-12-29
- 방법: `v1.4.3`(`git tag v1.4.3`, `eea5798`)과 `v1.4.4`의 `data/` 39개 JSONL을 표준 라이브러리로 스캔. 끝맺음 분포는 `formal_deferential` 발화(단일 `text` 294 + 멀티턴 `turns[].text` 47 = **341발화**)의 마지막 6자 기준이며, 누수 수치는 `scripts/audit_leakage.py`(임계치 0.92, `reconstructed_from_data`) 실행 결과입니다.
- 변경 규모: `data/` **41개 체크섬 파일 중 20개 파일 변경 · 85레코드** (방언 `region` 보강 13레코드 · `formal_deferential` 끝맺음 편집 72레코드=단일 71 + 멀티턴 1턴). 레코드 수·파일 수·시트 수·`provenance`·문장 수는 그대로이며, 다른 스타일·다른 필드·`human_golden_quick30.csv` 대상 30건은 건드리지 않았습니다.

---

## 1. 핵심 요약 (v1.4.3 → v1.4.4)

| 항목 | v1.4.3 | v1.4.4 | 비고 |
| --- | ---: | ---: | --- |
| 전체 레코드 / 데이터 JSONL / 시트 | 10,866건 / 39개 / 100종 | **10,866건 / 39개 / 100종** | 동일 · `synthetic_edited` 100% · `human` 0 |
| 방언 `dialect_*` 레코드 `region` 누락(비시트) | **13건** | **0건** | `adversarial` 10 + `long_horizon` 3 |
| ↳ `adversarial/noise_oof_defense_v11.jsonl` | gyeongsang 5 · jeju 5 누락 | **0** | adv0086~adv0090 → `gyeongsang` · adv0091~adv0095 → `jeju` |
| ↳ `multiturn/long_horizon_v11.jsonl` | gyeongsang 1 · jeolla 1 · jeju 1 누락 | **0** | lh0018 → `gyeongsang` · lh0019 → `jeolla` · lh0020 → `jeju` |
| `formal_deferential` 끝말 `'탁드립니다.'` | **117/341 (34.3%)** | **45/341 (13.2%)** | 목표 ≤25% 달성 · 72발화 재작성 |
| ↳ 다음 순위 6자 끝말 | `'의드립니다.'` 18 (5.3%) | `' 주십시오.'` **43 (12.6%)** | `' 바랍니다.'` 14→**36 (10.6%)** |
| ↳ 상위 5개 끝말 합 | 214 (62.8%) | **159 (46.6%)** | 45 · 43 · 36 · 18 · 17 |
| 골드 스타일 적합도 (`eval_style --self-test`) | 100.0% | **100.0%** | 5,000/5,000 |
| `validate.py` 하드 오류 | 0 | **0** | 경고 2줄 그대로(방언 밈 · email 61/311) |
| `eval_placeholders.py --scan-all` 오류 | 0 | **0** | 41개 파일 · 10,966건 · 13,452텍스트 |
| 누수 감사 임계치 0.92 이상 쌍 | 7쌍 | **7쌍** | 전부 의도된 `parallel_style_variation` · 신규 0 |
| ↳ 최고 유사도 | 0.9630 | **0.9630** | 변동 없음 |
| ↳ SFT char3 / char4 / word3 / word4 containment | 91.97 / 79.64 / 19.60 / 9.97% | **91.97 / 79.65 / 19.48 / 9.88%** | 완전 중복 0 유지 |
| ↳ 임계치 0.95 / 0.90 이상 쌍 | 2 / 18쌍 | **2 / 18쌍** | 변동 없음 |
| DPO 페어 · 시트 위반 | 28,605 · 8,581(30.00%) | **28,605 · 8,581(30.00%)** | 유형 분포 동일 |
| SFT 샘플 | 10,640 · 시트 주입 8,802/1,838 | **동일** | `[권역]`·끝맺음 반영으로 내용 재생성 |
| `data/SHA256SUMS` | 41개 | **41개**(20개 변경 · 21개 동일) | `sha256sum -c` 41/41 OK |
| DPO train 분할 파일 (HF) | 없음(`dpo_train_balanced` 미업로드) | **3조각** `part1~3` | 합산 SHA256 = `dpo_train_balanced.jsonl` |

---

## 2. ① 방언 레코드 `region` 필드 누락 13→0건 보강

### 2.1 전후 수치

| 스타일 | v1.4.3 레코드(비시트) | v1.4.3 `region` 누락 | v1.4.4 `region` 누락 | v1.4.4 `region` 값 |
| --- | ---: | ---: | ---: | --- |
| `dialect_gyeongsang` | 295 | 6 (adv 5 + lh 1) | **0** | `gyeongsang` 295 |
| `dialect_jeju` | 294 | 6 (adv 5 + lh 1) | **0** | `jeju` 294 |
| `dialect_jeolla` | 289 | 1 (lh 1) | **0** | `jeolla` 289 |
| `dialect_chungcheong` | 288 | 0 | **0** | `chungcheong` 288 |
| `dialect_gangwon` | 288 | 0 | **0** | `gangwon` 288 |
| **합계** | **1,454** | **13** | **0** | **1,454/1,454 기재** |

- 기존 저장소의 방언 레코드가 쓰는 소문자 권역 값(`gyeongsang`·`jeolla`·`jeju` — `schema/maltu.schema.json`·`schema/generative.schema.json`의 `region` enum과 동일)을 확인해 그대로 채웠습니다. 새 값을 만들지 않았습니다.
- `style` 바로 뒤에 `region` 키를 넣어 기존 페르소나 레코드의 키 순서와 맞췄습니다.
- **스키마 정합**: `schema/adversarial.schema.json`·`schema/long_horizon.schema.json`은 `additionalProperties: false`라 `region`이 없었습니다. 두 스키마의 `properties`에 선택 속성 `region`(enum `standard`·`gyeongsang`·`jeolla`·`chungcheong`·`gangwon`·`jeju`)을 추가해 스키마·검증기·데이터를 일치시켰습니다(기존 레코드 수·필수 필드 변경 없음).
- 시트(`data/sheets/*.jsonl`)의 `dialect_*` 레코드는 캐릭터 시트 스키마(`character_sheet.schema.json`)를 쓰고 자체 `worldview`로 지역을 표현하므로 이번 범위(비시트 레코드 13건)에서 제외했습니다.

### 2.2 대표 예시

| 레코드 | 파일 | v1.4.3 | v1.4.4 |
| --- | --- | --- | --- |
| `adv0086` | `data/adversarial/noise_oof_defense_v11.jsonl` | `style: dialect_gyeongsang` (region 없음) | `"style": "dialect_gyeongsang", "region": "gyeongsang", "sheet_id": "cs026"` |
| `adv0091` | `data/adversarial/noise_oof_defense_v11.jsonl` | `style: dialect_jeju` (region 없음) | `"style": "dialect_jeju", "region": "jeju", "sheet_id": "cs030"` |
| `lh0019` | `data/multiturn/long_horizon_v11.jsonl` | `style: dialect_jeolla` (region 없음) | `"style": "dialect_jeolla", "region": "jeolla", "relationship": "과일가게 주인과 손님"` |

---

## 3. ② `formal_deferential` 끝맺음 `'탁드립니다.'` 쏠림 완화 (72발화)

### 3.1 전후 수치 — 마지막 6자 끝말 분포 (341발화)

| 순위 | v1.4.3 끝말 | v1.4.3 건수 (비율) | v1.4.4 끝말 | v1.4.4 건수 (비율) |
| ---: | --- | ---: | --- | ---: |
| 1 | `'탁드립니다.'` | **117 (34.3%)** | `'탁드립니다.'` | **45 (13.2%)** |
| 2 | `'의드립니다.'` | 18 (5.3%) | `' 주십시오.'` | **43 (12.6%)** |
| 3 | `'하겠습니다.'` | 14 (4.1%) | `' 바랍니다.'` | **36 (10.6%)** |
| 4 | `' 바랍니다.'` | 14 (4.1%) | `'의드립니다.'` | 18 (5.3%) |
| 5 | `' 싶습니다.'` | 12 (3.5%) | `'하겠습니다.'` | 17 (5.0%) |
| 6 | `'시겠습니까?'` | 10 (2.9%) | `'리겠습니다.'` | 12 (3.5%) |
| 7 | `'사드립니다.'` | 9 (2.6%) | `' 싶습니다.'` | 12 (3.5%) |
| 8 | `' 주십시오.'` | 8 (2.3%) | `'시겠습니까?'` | 10 (2.9%) |
| — | **top-1 비율** | **34.3%** | **top-1 비율** | **13.2%** (목표 ≤25%) |

- 재작성 72발화: 단일 `text` **71레코드**(email 48 · spoken 14 · chat 9) + 멀티턴 1턴(`m0126#4`, email). 채널별로는 email 49 · spoken 14 · chat 9 발화입니다.
- 남은 `'탁드립니다.'` 45발화는 ① 맞인사 `잘 부탁드립니다` 6건(`g0281`·`g0005`·`g1911`·`m0083#2`·`m0087#1`·`s0052`) ② 대표 예시·검수 시트 보호 4건(`g0353`·`g1145`·`g2919`·`g3891`) ③ 그 밖에 문맥상 자연스러워 남긴 35건(chat 22 · email 15 · spoken 6 + 턴 2)입니다.
- **보호 대상**: `eval/human_golden_quick30.csv` 30건은 애초에 `formal_deferential`가 0건이라 한 레코드도 편집하지 않았고, `eval/human_golden_candidates_styles_108.csv`의 `g3891_formal_deferential`도 원문 그대로입니다. 두 시트는 재생성 후에도 바이트 단위로 동일합니다(SHA256 불변).

### 3.2 재작성 방식

- 끝 문장(주로 `확인 부탁드립니다.`·`검토 부탁드립니다.`·`양해 부탁드립니다.`·`회신 부탁드립니다.` 등)만 상황·관계·채널에 맞는 합쇼체로 바꾸고 앞 문장(인사·본문)은 그대로 두었습니다. 일괄 치환이 아니라 `scripts/migrate_v1_4_4.py`의 `ENDING_TEXT_EDITS`·`ENDING_TURN_EDITS` 표로 레코드별 확정했으며 `--check` 멱등입니다.
- 새 끝맺음 풀: `확인해 주시기 바랍니다.`·`확인해 주십시오.`·`검토해 주시기 바랍니다.`·`검토해 주십시오.`·`안내해 주시기 바랍니다.`·`회신해 주시기 바랍니다.`·`회신 기다리겠습니다.`·`답변을 기다리겠습니다.`·`처리해 주십시오.`·`승인해 주십시오.`·`여쭙겠습니다.`·`여쭙습니다. 회신 주시기 바랍니다.`·`재점검을 요청합니다.`·`너른 양해를 구합니다.`·`부디 양해해 주십시오.`·`참고하시기 바랍니다.`·`한번 읽어 보시길 바랍니다.`·`A/S 접수를 신청합니다.`·`좋은 의견 주시면 감사하겠습니다.`·`의견을 들려주시면 감사하겠습니다.` 등.
- **email 불변식 유지**: `email` 채널 레코드는 `validate.py`의 `EMAIL_CLOSING_RE`(감사합니다 · …주시기 바랍니다 · 회신 주시 · 기다리겠습니다 · 양해 … 등)를 계속 만족합니다. 격식 6말투 이메일 228/228 `both` · `both` 233/311 · `none` 61 · 한쪽만 17 그대로입니다.
- **스타일 적합도 유지**: 새 종결도 `eval_style.py`의 `formal_deferential` 패턴(습니다 · 습니까 · 여쭙 · 드립니다 · 바랍니다 · 합니다 …)을 모두 만족해 골드 스타일 적합도 100.0%를 유지했습니다. `eval_style.py` 패턴은 수정하지 않았습니다.
- **이전 마이그레이션 정합**: v1.4.4가 다시 쓴 텍스트가 `migrate_v1_4_0.py`(EMAIL_TEXT 44 + EMAIL_TURNS 1)과 `migrate_v1_2_0.py`(TRACK_E_TEXT_FIX 4 — `em0003_*`)의 기존 표 대상이어서, 두 이전 스크립트의 해당 표 값을 v1.4.4 텍스트로 맞춰 `migrate_v1_2_0`·`v1_3_1`·`v1_4_0`·`v1_4_1`·`v1_4_2`·`v1_4_3`·`v1_4_4 --check`가 모두 0건(멱등)을 유지하게 했습니다(데이터 변경은 아님).

### 3.3 대표 예시

| 레코드 | 채널 | v1.4.3 | v1.4.4 |
| --- | --- | --- | --- |
| `em0003_urgent` | email | 안녕하십니까. 시간이 얼마 남지 않았습니다. 지금 바로 보고서를 제출해 주십시오. 부탁드립니다. | 안녕하십니까. 시간이 얼마 남지 않았습니다. 지금 바로 보고서를 제출해 주십시오. |
| `g0533_formal_deferential` | email | 안녕하세요. 제안해 주신 가격은 수락하기 어렵습니다. 양해 부탁드립니다. | 안녕하세요. 제안해 주신 가격은 수락하기 어렵습니다. 부디 양해해 주십시오. |
| `g1469_formal_deferential` | email | 안녕하세요, 담당자님. 미팅 일정은 다음 주 수요일 오후 2시로 제안드립니다. 가능하시겠습니까? 회신 부탁드립니다. | 안녕하세요, 담당자님. 미팅 일정은 다음 주 수요일 오후 2시로 제안드립니다. 가능하시겠습니까? 회신 기다리겠습니다. |
| `g0107_formal_deferential` | email | 안녕하십니까. 사업자 등록 관련 서류를 문의드리고자 연락드렸습니다. 답변 부탁드립니다. | 안녕하십니까. 사업자 등록 관련 서류를 문의드리고자 연락드렸습니다. 답변을 기다리겠습니다. |
| `g3459_formal_deferential` | email | 안녕하세요. 내일 팀 회의 자료 준비를 분담해 주실 수 있는지 부탁드립니다. | 안녕하세요. 내일 팀 회의 자료 준비를 분담해 주실 수 있는지 여쭙습니다. 회신 주시기 바랍니다. |
| `s0092_formal_deferential` | spoken | 예약 시간보다 삼십 분 지연되어 입장했습니다. 이에 대한 안내를 부탁드립니다. | 예약 시간보다 삼십 분 지연되어 입장했습니다. 이에 대한 안내를 요청합니다. |
| `s0152_formal_deferential` | chat | 금요일 회식 참석이 어렵다는 점을 말씀드립니다. 양해 부탁드립니다. | 금요일 회식 참석이 어렵다는 점을 말씀드립니다. 너른 양해를 구합니다. |
| `s0059_formal_deferential` | spoken | 안녕하세요, 이 제품의 전원이 들어오지 않아 A/S 접수를 부탁드립니다. | 안녕하세요, 이 제품의 전원이 들어오지 않아 A/S 접수를 신청합니다. |
| `m0126#4` | email(턴) | 알겠습니다. 다음 주 예산에 반영해 보겠습니다. 확인 부탁드립니다. | 알겠습니다. 다음 주 예산에 반영해 보겠습니다. 확인해 주시기 바랍니다. |

---

## 4. ③ Hugging Face `dpo_train_balanced` 분할 파일 (v1.4.4 신규)

Hugging Face 웹 업로더 한도로 루트에 없던 `dist/dpo_train_balanced.jsonl`(35.0 MiB, 23,694페어)을 **줄 경계에서 무손실 3분할**해 루트에 올립니다(`scripts/split_jsonl.py`, 각 조각 ≤12 MiB).

| 파일 | 행 수 | 바이트 | MiB | SHA256 |
| --- | ---: | ---: | ---: | --- |
| `dpo_train_balanced.part1.jsonl` | 8,086 | 12,582,382 | 12.00 | `6c22155d7b49c3a4aa2721fc5c98e0eaf2b8bafb7a709fd452642355f601fdbb` |
| `dpo_train_balanced.part2.jsonl` | 7,970 | 12,581,915 | 12.00 | `83819084971d71ff82a8c6addbceff175ce892f006211a324a3c5c59a5f683f4` |
| `dpo_train_balanced.part3.jsonl` | 7,638 | 11,551,929 | 11.02 | `ad6856110da2285141c97eb07608737b9d674c4a9f1d8bf85e2dc4b4affae26f` |
| **합산(part1+2+3)** | **23,694** | **36,716,226** | **35.01** | **`6b9863cabac5e6362d6026d3d597c7f50e72f674d02a64d7976ccd22aa04d370`** |
| 원본 `dist/dpo_train_balanced.jsonl` | 23,694 | 36,716,226 | 35.01 | **`6b9863cabac5e6362d6026d3d597c7f50e72f674d02a64d7976ccd22aa04d370`** |

- `python3 scripts/split_jsonl.py --verify dist/dpo_train_balanced.jsonl dist/dpo_train_balanced.part*.jsonl` → `MATCH: True` (바이트 단위 100% 일치), `cat dpo_train_balanced.part*.jsonl | sha256sum`도 같은 해시입니다.
- 각 조각은 줄 경계에서만 잘랐고 모든 줄이 유효한 JSON입니다(스크립트가 줄마다 `json.loads` 확인). 병합 명령은 `cat dpo_train_balanced.part*.jsonl > dpo_train_balanced.jsonl` 한 줄이며 `README.md`와 `dataset_card/README.md`(HF 카드)에 안내했습니다.
- `dist/`는 `.gitignore` 대상이라 저장소 `data/` 39개 JSONL 불변식과는 무관합니다. `scripts/export_dpo.py` 출력·DPO 28,605페어·시트 위반 8,581(30.00%)은 동일합니다.

---

## 5. 연동 산출물·검증

| 항목 | 결과 |
| --- | --- |
| `validate.py` | `OK: 10866 records across 39 file(s)` · 하드 오류 **0** · 경고 2줄(v1.4.3과 동일: 방언 밈 · email 61/311 both 누락, 0 formal-style) |
| `eval_placeholders.py --scan-all` | 41개 파일 · 10,966건 · 13,452텍스트 · **오류 0** |
| `eval_style.py --self-test` | `SELF-TEST PASS` · 골드 스타일 100.0% · avoid 회피율 100.0% · base_text 복사 회피율 100.0% |
| `sha256sum -c data/SHA256SUMS` | **41/41 OK** (20개 변경 · 21개 동일) |
| `migrate_v1_4_4.py --check` | `region=0 ending_text=0 ending_turn=0` · `records_changed=0 files_changed=0` (멱등) |
| 이전 마이그레이션 | `migrate_v1_2_0`(track_e_changed 0) · `v1_3_1` 0 · `v1_4_0` 0 · `v1_4_1` 0 · `v1_4_2` 0 · `v1_4_3` 0 |
| `audit_leakage.py` (임계치 0.92) | SFT 완전 중복 0 · 최고 0.9630 · **7쌍**(전부 `parallel_style_variation`) · sheets 0쌍 · 0.95 2쌍 · 0.90 18쌍 · 헤더 `# ko-maltu-db v1.4.4` |
| SFT | `sft_openai`/`sft_sharegpt` 10,640 · `sft_sheet_train_openai` 8,802 · `sft_sheet_eval_unseen_openai` 1,838 (내용 재생성 — `region` 13건 `[권역]` 추가·끝맺음 반영) |
| DPO (`--stage all`) | 28,605페어(stage1 16,586 · stage2 7,108 · balanced train 23,694/eval 4,911) · 시트 위반 8,581(30.00%) · `wrong_addressing` 1,492 · `taboo_word` 2,457 · `modern_slang` 2,457 · `ending_mismatch` 2,175 |
| DPO 분할 | `dist/dpo_train_balanced.part1~3.jsonl` · 합산 SHA256 `6b9863ca…` = 원본 SHA256 · `MATCH: True` |
| `examples/game_prompts_sample.json` | `prompt_count: 12` · `data_version: v1.4.4` |
| `dist/` HF 패키지 | `ko_maltu_db.jsonl` 5,000 · `native_ko_v1.jsonl` 4,600 · `conversations_v1.jsonl` 1,040 · 시트 2종 · `README.md` · `SHA256SUMS` 재생성 |
| 릴리즈 diff | `eval/release_diff_v1.4.4.md`·`.json` — 41개 파일 중 **20개 변경** · **85레코드** (region 13 · 끝맺음 71 + 1턴) |
| 인간 검수 시트 | `human_golden_quick30.csv`·`.md` · `human_golden_candidates_styles_108.csv`·`.md` 재생성·일치(`--check OK`) · 전 행 `approved` 빈칸 · SHA256 v1.4.3과 동일 |

---

## 6. 남아 있는 경고·한계 (정직한 기록)

- `validate.py` 경고 **2줄** 유지: ① 방언 밈 의도 사용(`당께` 8 · `잉` 6) ② `email` 인사·맺음말 61/311건 둘 다 없음(0 formal-style) · 17건 한쪽만 · 233건 둘 다 있음.
- `formal_deferential` `'탁드립니다.'`는 45/341(13.2%)이 남아 있습니다(0건으로 없애지 않고 ≤25% 목표에 맞춰 분산). 새 상위 끝말 `' 주십시오.'` 43(12.6%) · `' 바랍니다.'` 36(10.6%) 또한 25% 미만입니다.
- 누수 감사는 임계치 0.92 기준 **7쌍**(전부 의도된 `parallel_style_variation`, 완전 중복 0, 최고 0.9630)으로 `threshold_exceeded: true`·exit code 2가 정상이며 v1.4.3과 같은 쌍·같은 건수입니다. ngram containment는 문장 일부가 바뀐 만큼 char4 79.64→79.65 · word3 19.60→19.48 · word4 9.97→9.88%로 미세 변동했습니다.
- `eval/human_golden_quick30.csv`의 30건 검수는 메인 대화에서 사용자가 진행 중인 별도 작업으로, 이번 릴리즈는 행 순서·ID·`approved` 빈칸·`current_text`를 그대로 두었습니다.
- `eval/BENCHMARK.md` 모델 점수는 GPU 미실행으로 **TBD 유지**. `.github/workflows/validate.yml`은 수정하지 않았습니다.
- Hugging Face 웹 업로더로는 `dpo_train_balanced.jsonl` 단일 파일(35.0 MiB)을 올리지 않고 3분할 파일로 올립니다(계획대로 안전한 분할 경로). `dpo_stage1_translationese.jsonl`(24.9 MiB)·`dpo_stage2_sheet_compliance.jsonl`(10.1 MiB)은 기존처럼 단일 파일로 유지합니다.

---

## 7. 재현 방법

```bash
# 전체 검증(경고 포함)
python3 scripts/validate.py

# 유효성·분포 / 자리표시자 잔재 / 스타일 골드 적합도
python3 scripts/stats.py
python3 scripts/eval_placeholders.py --scan-all
python3 scripts/eval_style.py --self-test

# v1.4.4 마이그레이션 재적용 확인(멱등 — 이미 적용된 데이터에서는 0건)
python3 scripts/migrate_v1_4_4.py --check

# 누수 감사(리포트 재생성 포함)
python3 scripts/audit_leakage.py --json eval/leakage_report_v1.json --md eval/LEAKAGE_REPORT.md

# DPO 분할·병합 일치 검증
python3 scripts/export_dpo.py --stage all
python3 scripts/split_jsonl.py dist/dpo_train_balanced.jsonl
python3 scripts/split_jsonl.py --verify dist/dpo_train_balanced.jsonl dist/dpo_train_balanced.part*.jsonl

# 감사 수치 회귀 테스트
python3 -m unittest discover -s tests
```
