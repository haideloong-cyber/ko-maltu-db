# ko-maltu-db 품질 감사 리포트 (v1.5.0) — v1.4.4 → v1.5.0 전후 비교

- 대상 데이터: **v1.5.0** = v1.4.4와 같은 스냅샷 규모(**10,866건 · 데이터 JSONL 39개 · 캐릭터 시트 100종**)에서, **최초 36개 전 스타일 108건 사람 검수 골든셋**(36개 style × 3건 = rewrite 1 + generative 2)을 반영한 릴리즈 (`human: 108 / synthetic_edited: 10,758`)
- 감사일: 2026-12-29
- 검수자: 김재현님(`human_kimjaehyeon`)이 `eval/human_golden_candidates_styles_108.csv`의 108건을 직접 눈으로 검수 — **원문 통과 94건** + **직접 수정 14건**
- 방법: `v1.4.4`(`git tag v1.4.4`, `26b4581`)와 `v1.5.0`의 `data/` 39개 JSONL을 표준 라이브러리로 스캔. 누수 수치는 `scripts/audit_leakage.py`(임계치 0.92, `reconstructed_from_data`) 실행 결과입니다.
- 변경 규모: `data/` **41개 체크섬 파일 중 25개 파일 변경 · 108레코드** (14건 `text` 수정 + 108건 `provenance: "human"`·`reviewed_by_native: true` 승격). 레코드 수·파일 수·시트 수·행 추가·삭제는 없습니다.

---

## 1. 핵심 요약 (v1.4.4 → v1.5.0)

| 항목 | v1.4.4 | v1.5.0 | 비고 |
| --- | ---: | ---: | --- |
| 전체 레코드 / 데이터 JSONL / 시트 | 10,866건 / 39개 / 100종 | **10,866건 / 39개 / 100종** | 동일 (행 추가·삭제 0) |
| `provenance: human` | 0건 | **108건 (1.0%)** | rewrite 36 + generative 72 |
| `provenance: synthetic_edited` | 10,866건 | **10,758건 (99.0%)** | rewrite 4,964 · generative 4,528 · multiturn 1,040 · long_horizon 26 · emotion_matrix 100 · adversarial 100 |
| `synthetic_raw` | 0건 | **0건** | — |
| `reviewed_by_native: true` | 0건 | **108건** | 108건 모두 `provenance: "human"`과 함께 |
| 캐릭터 시트 100종 | 전부 `synthetic_edited` | **전부 `synthetic_edited`** | 시트는 검수 대상 아님 |
| 사람 검수 골든셋 | 0/108 (후보 시트만) | **108/108 (36개 스타일 × 3건)** | 원문 통과 94 · 직접 수정 14 |
| ↳ 검수 채널 분포 | — | spoken 42 · chat 40 · email 26 | rewrite 36건 + generative 72건 |
| ↳ 검수 원본 파일 수 | — | **25개 파일** | `seed` 6 · `personas` 5 · `generative` 14 |
| `validate.py` 하드 오류 | 0 | **0** | 경고 2줄(방언 밈 동일 · email 61/311 · 한쪽만 17→18) |
| `eval_placeholders.py --scan-all` 오류 | 0 | **0** | 41개 파일 · 10,966건 · 13,452텍스트 |
| 골드 스타일 적합도 (`eval_style --self-test`) | 100.0% | **100.0%** | rewrite 5,000/5,000 |
| 누수 감사 임계치 0.92 이상 쌍 | 7쌍 | **7쌍** | 전부 의도된 `parallel_style_variation` · 신규 0 |
| ↳ 최고 유사도 | 0.9630 | **0.9630** | 변동 없음 |
| ↳ SFT char3 / char4 / word3 / word4 containment | 91.97 / 79.65 / 19.48 / 9.88% | **91.97 / 79.64 / 19.49 / 9.89%** | 14건 수정 반영 · 완전 중복 0 유지 |
| ↳ 임계치 0.95 / 0.90 이상 쌍 | 2 / 18쌍 | **2 / 18쌍** | 변동 없음 |
| DPO 페어 · 시트 위반 | 28,605 · 8,581(30.00%) | **28,605 · 8,581(30.00%)** | 유형 분포 동일 · chosen 텍스트 14건 갱신 |
| SFT 샘플 | 10,640 · 시트 주입 8,802/1,838 | **동일** | 14건 수정 대사로 내용 재생성 |
| `data/SHA256SUMS` | 41개 | **41개**(25개 변경 · 16개 동일) | `sha256sum -c` 41/41 OK |
| `dpo_train_balanced` SHA256 | `6b9863ca…` | **`ed1bc010…`** | 14건 수정 반영 · 3분할 합산도 동일 |
| 단위 테스트 | 584 PASS | **610 PASS** | 신규 `tests/test_v1_5_0.py` + 기존 테스트 실측치 갱신 |

---

## 2. ① 108건 사람 검수 골든셋 반영 (전 36개 스타일)

### 2.1 검수 결과 구성

| 구분 | 건수 | 비고 |
| --- | ---: | --- |
| 검수 대상 | **108** | 36개 style × 3건 (rewrite 1 + generative 2, 25개 파일) |
| 원문 통과 (`approved`) | **94** | `text` 그대로, `provenance: "human"` · `reviewed_by_native: true` 승격 |
| 직접 수정 (`edited`) | **14** | `text`를 `edited_text`로 교체 + 승격 |
| ↳ rewrite / generative | 4 / 10 | `s0091_polite_warm` · `s0109_casual_playful` · `s0138_empathy_care` · `p0100_boss_oldschool` / 나머지 10건 |
| ↳ 채널 | spoken 6 · chat 4 · email 4 | — |
| ↳ 수정된 스타일 | 11종 | `polite_warm` 2 · `casual_playful` 2 · `dry_logical` 2 · 나머지 8종 각 1 |

- 검수자 표기는 `human_kimjaehyeon`으로 통일했습니다(`eval/human_golden_candidates_styles_108.csv`의 `reviewer` 열 108건, `review_notes`는 수정 14건).
- 검수 결과의 원천은 김재현님이 확정한 108건 최종 파일이며, `scripts/migrate_v1_5_0.py`에 14건 `EDITED_TEXT`·`REVIEW_NOTES`와 94건 `APPROVED_ONLY`, 총 108건 `ALL_REVIEWED`를 그대로 박아 두었습니다(`--check` 멱등: 적용 후 `text_edited=0 promoted=0 records_changed=0 data_files_changed=0 sheet_rows_changed=0 sheet_files_changed=0`).
- **검수 시트 동기화**: `eval/human_golden_candidates_styles_108.csv`·`.md` — 108/108 `approved=TRUE`, `edited_text` 14건, `reviewer=human_kimjaehyeon`, `review_notes` 14건, `current_provenance=human`, `current_reviewed_by_native=true`, `current_text`는 수정 반영 후 데이터 `text`와 108/108 일치. `eval/human_golden_quick30.csv`·`.md` — 30/30 `approved=TRUE`(그중 수정 8건), `current_provenance=human`. 두 시트 빌더(`--check`) 모두 OK.

### 2.2 사람이 직접 수정한 14건 (`text`: v1.4.4 → v1.5.0)

| # | record_id | 스타일 · 채널 | 파일 | v1.4.4 | v1.5.0 (사람 수정) | 검수 메모 |
| ---: | --- | --- | --- | --- | --- | --- |
| 1 | `s0091_polite_warm` | polite_warm · chat | `data/seed/everyday_ko_batch2.jsonl` | 안녕하세요, 환불은 받았는데 금액이 조금 덜 들어와서요. 확인 부탁드려요. | 안녕하세요, 환불은 받았는데 금액이 조금 덜 들어와서요, 확인 부탁드려요. | 들어와서요. → 들어와서요, |
| 2 | `g0455_polite_warm` | polite_warm · spoken | `data/generative/native_ko_batch1.jsonl` | 시간 되실 때 제 발표 자료 한번 봐 주실 수 있을까요? 도움이 필요해요. | 시간 되실 때 제 발표 자료 한번 봐 주실 수 있을까요? | 도움이 필요해요. 삭제 |
| 6 | `g0685_polite_neutral` | polite_neutral · spoken | `data/generative/native_ko_batch2.jsonl` | 아까 농담이 불편하셨다면 죄송해요. 장난이 과했어요. | 아까 농담이 불편하셨다면 죄송해요. | 장난이 과했어요. 삭제 |
| 12 | `g0598_casual_friend` | casual_friend · email | `data/generative/native_ko_batch1.jsonl` | 안녕하세요, 담당자님. 좋은 제안 주셔서 고마워요. 다만 이번 건은 저희 쪽 사정으로 어려울 것 같아요. 너그럽게 이해해 주세요. | 안녕하세요, 담당자님. 좋은 제안 주셔서 고마워요. 다만 이번 건은 저희 쪽 사정으로 어려울 것 같아요. 양해 부탁 드려요. | 너그럽게 이해해 주세요. → 양해 부탁 드려요. |
| 13 | `s0109_casual_playful` | casual_playful · chat | `data/seed/everyday_ko_batch2.jsonl` | 저녁 배송 시간대 지정되나요? 택배가 저녁 메뉴로 가고 싶어 해요 ㅋㅋ | 저녁 배송 시간대 지정되나요? | 택배가 저녁 메뉴로 가고 싶어 해요 ㅋㅋ 삭제 |
| 15 | `g0282_casual_playful` | casual_playful · email | `data/generative/native_ko_batch1.jsonl` | 안녕하세요, 담당자님! 이번에 함께 일하게 됐어요. 앞으로 편하게 소통해요. 잘 부탁드려요! | 안녕하세요, 담당자님! 이번에 함께 일하게 됐어요. 앞으로 편히 말걸어 주세요 ! 잘 부탁드려요! | 앞으로 편하게 소통해요. → 앞으로 편히 말걸어 주세요 ! |
| 21 | `g4511_senior_blunt` | senior_blunt · spoken | `data/generative/in_character_refusal_v9.jsonl` | 무슨 헛소리냐. 할 일이나 해라. | 무슨 헛소리야. 할 일이나 해라. | 헛소리냐 → 헛소리야 |
| 25 | `s0138_empathy_care` | empathy_care · email | `data/seed/everyday_ko_batch3.jsonl` | 회사 동료들과 함께 가고 싶은 마음이에요. 다음 달 단체 체험 예약이 가능할까요? | 회사 동료들과 함께 가고 싶은데, 다음 달 단체 체험 예약이 가능할까요? | 가고 싶은 마음이에요. → 가고 싶은데, |
| 31 | `g2379_formal_deferential` | formal_deferential · chat | `data/generative/native_ko_batch6.jsonl` | 답신이 늦어진 점 깊이 사과드립니다. 검토 후 빠르게 회신드리겠습니다. | 회신이 늦어진 점 깊이 사과드립니다. 검토 후 빠르게 회신드리겠습니다. | 답신 → 회신 |
| 34 | `g0862_dry_logical` | dry_logical · spoken | `data/generative/native_ko_batch2.jsonl` | 야근 후 피로가 누적된 상태입니다. 충분한 수면이 필요합니다. | 야근이 많아 피로가 누적된 상태 같아요. 충분히 쉬셔야 할 것 같아요. | 자연스러운 구어체 수정 (오타 쉬셔얄→쉬셔야 할 교정) |
| 35 | `g2929_dry_logical` | dry_logical · email | `data/generative/native_ko_batch7.jsonl` | 안녕하세요. 주차장 요금 체계 확인 요청. 시간당 요금 및 일일 최대 요금 안내 바랍니다. | 안녕하세요. 주차장 요금 체계가 어떻게 되죠? 시간당 요금 및 일일 최대 요금 알려주세요. | 자연스러운 문의형 수정 |
| 39 | `p0100_boss_oldschool` | boss_oldschool · chat | `data/personas/characters_and_dialects_v5.jsonl` | 식어서 왔어? 가게에 연락해서 제대로 말해라. | 식어서 왔어? 가게에 연락해봐. | 제대로 말해라 → 연락해봐. |
| 47 | `g0301_parttime_clerk` | parttime_clerk · spoken | `data/generative/native_ko_batch1.jsonl` | 죄송한데 약속을 삼십 분만 늦춰도 될까요? 아직 퇴근 전이에요. | 죄송한데 약속을 삼십 분만 늦춰도 될까요? | 아직 퇴근 전이에요. 삭제 |
| 50 | `g3943_elder_grandma` | elder_grandma · spoken | `data/generative/native_ko_batch9.jsonl` | 송금했으면 얼마 안 가서 도착할 거다. 조금만 기다려 보렴. | 송금했다고 하면, 조금만 기다려 보렴. | 송금했으면 얼마 안 가서 도착할 거다. → 송금했다고 하면, |

- 14건 모두 `provenance: "human"` · `reviewed_by_native: true`로 승격했고, 나머지 94건은 `text`를 바꾸지 않고 승격만 했습니다.
- 14건 수정 텍스트는 `validate.py` 스키마·금지 표현·중복 규칙, `eval_placeholders.py --scan-all`, `eval_style.py --self-test`를 모두 통과합니다.

### 2.3 출처(`provenance`) 분포 변화

| provenance | v1.4.4 | v1.5.0 | 증감 | rewrite | generative | multiturn | long_horizon | emotion_matrix | adversarial |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `human` | 0 | **108** | +108 | 36 | 72 | 0 | 0 | 0 | 0 |
| `synthetic_edited` | 10,866 | **10,758** | -108 | 4,964 | 4,528 | 1,040 | 26 | 100 | 100 |
| `synthetic_raw` | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

- 캐릭터 시트 100종(`data/sheets/`)은 검수 대상이 아니므로 전부 `synthetic_edited` 그대로입니다(시트 포함 10,966건 기준 `human` 108 / `synthetic_edited` 10,858).
- `reviewed_by_native: true`는 108건에만 붙었고, 나머지 10,758건은 해당 필드가 없습니다(스키마 선택 필드).
- `eval/release_diff_v1.5.0.json`의 provenance 분포 변화도 `synthetic_edited` 10,866→10,758(-108) · `human` 0→108(+108)로 같습니다.

---

## 3. ② 연동 산출물·검증 (v1.4.4 → v1.5.0)

### 3.1 검증 도구 결과

| 항목 | v1.4.4 | v1.5.0 |
| --- | ---: | ---: |
| `python3 scripts/validate.py` | OK · 하드 오류 0 · 경고 2줄 | **OK: 10866 records across 39 file(s)** · 하드 오류 0 · 경고 2줄 |
| ↳ 방언 밈 경고 | `당께` 8 · `잉` 6 | `당께` 8 · `잉` 6 (동일) |
| ↳ `email` 인사·맺음말 경고 | 61/311 both 누락 · 17 한쪽만 · 233 both | **61/311 both 누락 · 18 한쪽만 · 232 both** (`g0598_casual_friend` 수정으로 맺음말 1건 감소) |
| ↳ 격식 6말투 이메일 | 228/228 both | **228/228 both 유지** |
| `eval_placeholders.py --scan-all` | 오류 0 (41파일 · 10,966건 · 13,452텍스트) | **오류 0 (41파일 · 10,966건 · 13,452텍스트)** |
| `eval_style.py --self-test` | PASS / 골드 적합도 100.0% | **PASS / 골드 적합도 100.0%** |
| `data/SHA256SUMS` (`sha256sum -c`) | 41/41 OK | **41/41 OK** (25개 변경 · 16개 동일) |
| `scripts/migrate_v1_5_0.py --check` | (신규) | **`text_edited=0 promoted=0 records_changed=0 data_files_changed=0 sheet_rows_changed=0 sheet_files_changed=0`** |
| `scripts/build_human_golden_candidates.py --check` | OK | **OK (4 artifacts)** |
| `scripts/build_human_golden_quick30.py --check` | OK | **OK (30 rows, 10 styles)** |

- **`validate.py` 경고 1건 변화는 사람 수정의 정직한 결과**입니다: `g0598_casual_friend`의 맺음말이 `너그럽게 이해해 주세요.` → `양해 부탁 드려요.`로 바뀌면서 `EMAIL_CLOSING_RE`에 걸리지 않게 되어 `greeting_only` 8→9, `both` 233→232가 되었습니다(하드 오류 아님, 비격식 `casual_friend` 이메일). 검수자 수정 텍스트를 그대로 유지했습니다.

### 3.2 누수 감사 (`scripts/audit_leakage.py`, `eval/LEAKAGE_REPORT.md` v1.5.0 · `eval/leakage_report_v1.json`)

| 지표 | v1.4.4 | v1.5.0 |
| --- | ---: | ---: |
| 시트 80/20 임계치 0.92 이상 쌍 | 0 (최고 0.8512) | **0 (최고 0.8512)** |
| SFT 재구성 임계치 0.92 이상 쌍 | 7 | **7** (전부 `parallel_style_variation`) |
| ↳ `punctuation_only_repetition` / `near_duplicate_template_repetition` | 0 / 0 | **0 / 0** |
| ↳ 최고 유사도 | 0.9630 | **0.9630** (`s0136_casual_blunt@cs086` vs `s0136_senior_blunt@cs047`) |
| ↳ 완전 중복 | 0 | **0** |
| ↳ 임계치 0.95 / 0.90 이상 쌍 | 2 / 18 | **2 / 18** (0.90: parallel 12 · punctuation 1 · near-dup 5) |
| SFT char3 containment | 91.97% (49,912/54,269) | **91.97% (49,904/54,261)** |
| SFT char4 containment | 79.65% (42,050/52,792) | **79.64% (42,033/52,782)** |
| SFT word3 containment | 19.48% (2,195/11,267) | **19.49% (2,196/11,267)** |
| SFT word4 containment | 9.88% (935/9,468) | **9.89% (936/9,468)** |

- 14건 수정으로 eval 쪽 n-gram 총량이 조금 줄면서 char4 79.65→79.64, word3 19.48→19.49, word4 9.88→9.89로 소수 둘째 자리만 이동했습니다. 임계치 0.92 이상 **신규 누수 0건**, 기존 7쌍(의도된 병렬 변이) 그대로입니다.

### 3.3 파생 산출물 (`dist/` 전체 재빌드)

| 산출물 | 행/건수 | v1.5.0 SHA256 (앞 8자) |
| --- | ---: | --- |
| `dist/sft_openai.jsonl` | 10,640 | `eb42e87f` |
| `dist/sft_sharegpt.jsonl` | 10,640 | `5cdbebbd` |
| `dist/sft_sheet_train_openai.jsonl` | 8,802 | `371eafed` |
| `dist/sft_sheet_eval_unseen_openai.jsonl` | 1,838 | `efd0984c` |
| `dist/dpo_stage1_translationese.jsonl` | 16,586 | `753e7231` |
| `dist/dpo_stage2_sheet_compliance.jsonl` | 7,108 | `ac8165dc` |
| `dist/dpo_eval_unseen_balanced.jsonl` | 4,911 | `5e29ab96` |
| `dist/dpo_train_balanced.jsonl` | 23,694 | `ed1bc0108aed2da15aa764798fdbb01bff71f213666e09a8f5620c2700155601` |
| `dist/ko_maltu_db.jsonl` | 5,000 | `3636b799` |
| `dist/native_ko_v1.jsonl` | 4,600 | `2fe9e72c` |
| `dist/conversations_v1.jsonl` | 1,040 | `8daaba80` (내용 동일) |
| `dist/game_prompts.json` / `game_prompts_eval_unseen.json` | 100 / 20 | `f1a7d0dd` / `92867c12` |

- DPO: **28,605페어 · 시트 위반 8,581(30.00%)** 동일(`wrong_addressing` 1,492 · `taboo_word` 2,457 · `modern_slang` 2,457 · `ending_mismatch` 2,175 · `avoid_example` 20,024), train 23,694 / eval_unseen 4,911.
- `dpo_train_balanced.jsonl` 3분할(줄 경계 무손실, `scripts/split_jsonl.py`):

| 파일 | 행 수 | 바이트 | MiB | SHA256 |
| --- | ---: | ---: | ---: | --- |
| `dpo_train_balanced.part1.jsonl` | 8,086 | 12,582,102 | 12.00 | `943826ab27e432516e1b0c08fc26d9dc555c7745fadb8f2ced6c72fadfb3d7a1` |
| `dpo_train_balanced.part2.jsonl` | 7,970 | 12,581,881 | 12.00 | `d7aabc9db0d4064253661659ade2446fc161fae75d53653f56619d4613f35115` |
| `dpo_train_balanced.part3.jsonl` | 7,638 | 11,551,376 | 11.02 | `3e5f5e9b2df29de9a8f11715d4c7646c6c31537f1653f673bdc089cf6aacd59d` |
| **합산(part1+2+3)** | **23,694** | **36,715,359** | 35.01 | **`ed1bc0108aed2da15aa764798fdbb01bff71f213666e09a8f5620c2700155601`** |
| 원본 `dist/dpo_train_balanced.jsonl` | 23,694 | 36,715,359 | 35.01 | **`ed1bc010…`** (동일 · `MATCH: True`) |

### 3.4 릴리즈 산출물

- `eval/release_diff_v1.5.0.md`·`.json`: `v1.4.4 → v1.5.0` · 전체 10,866 → 10,866(0) · 41개 파일 중 **25개 변경 · 16개 동일 · 추가/삭제 0** · provenance `synthetic_edited` 10,866→10,758(-108), `human` 0→108(+108), style/tension/emotion 분포 변화 없음.
- `eval/archive/`: `QUALITY_AUDIT_v1.4.4.md` · `release_diff_v1.4.4.md` · `release_diff_v1.4.4.json`을 `eval/archive/`로 이동하고 `eval/archive/README.md` 표를 갱신했습니다(현행 기준선은 `eval/` 루트).
- `scripts/migrate_v1_5_0.py`(신규, `--check` 멱등), `scripts/build_human_golden_candidates.py`·`scripts/build_human_golden_quick30.py`(검수 열 보존·동적 상태 표시로 갱신), `tests/test_v1_5_0.py`(신규).
- 버전 `1.5.0` 통일: `CITATION.cff`(`version: 1.5.0`, `date-released: 2026-12-29`), `pyproject.toml`, `ko_maltu/__init__.py`, `scripts/export_game_prompts.py`(`DATA_VERSION="v1.5.0"`), `examples/game_prompts_sample.json`(`data_version: v1.5.0`), `README.md`, `README.en.md`, `CHANGELOG.md`, `dataset_card/README.md`, `docs/DATA_REFERENCE.md`, `docs/TOOLS.md`, `examples/README.md`, `examples/quickstart_colab.ipynb`(분할 병합 SHA256 갱신).
- 불변식: `.github/workflows/validate.yml` 미수정 · `eval/BENCHMARK.md` TBD 유지 · `data/human_regression/` 0건 유지 · 레코드 10,866건 · 데이터 JSONL 39개 · 시트 100종.

---

## 4. 남아 있는 경고·한계 (정직한 기록)

- **검수 범위**: 사람 검수는 36개 스타일 × 3건 = **108건(1.0%)**입니다. 나머지 10,758건은 `provenance: "synthetic_edited"` 그대로이며, "사람이 전수 검수했다"고 표현하지 않습니다. 108건은 스타일·채널·도메인·페르소나·지역·상황을 겹치지 않게 고른 대표 표본입니다.
- **`reviewed_by_native` 의미**: 저장소 스키마 설명상 원래 "해당 방언·캐릭터 말투를 그 권역/성향의 원어민·구사자가 검수"라는 뜻이지만, `apply_human_golden.py`·`HUMAN_GOLDEN_GUIDE.md` 규격대로 사람 검수 승인 행에 `provenance: "human"`과 함께 `reviewed_by_native: true`를 붙였습니다. 108건에는 방언·캐릭터 스타일도 포함됩니다.
- **`validate.py` 비치명 경고 2줄**: 방언 밈(`당께` 8 · `잉` 6)과 `email` 인사·맺음말 누락(61/311, 한쪽만 17→18)은 v1.4.4와 동일하게 남아 있습니다.
- **DPO 검증 표본**: `dpo_train_balanced.jsonl`은 v1.4.4와 같은 23,694페어·30.00% 시트 위반이며, 14건 수정으로 SHA256이 `6b9863ca…`→`ed1bc010…`로 바뀌었습니다. 분할 3조각도 새 SHA256 기준으로 재생성·검증했습니다.
- **GPU 없음**: 4B~8B 모델 베이스라인 점수는 여전히 TBD입니다(`eval/BENCHMARK.md` 미수정).

---

## 5. 재현 방법

```bash
# 0) 검증(경고 포함)
python3 scripts/validate.py
python3 scripts/migrate_v1_5_0.py --check          # text_edited=0 promoted=0 ... sheet_files_changed=0 (멱등)
python3 scripts/build_human_golden_candidates.py --check
python3 scripts/build_human_golden_quick30.py --check

# 1) 유효성·분포 / 자리표시자 잔재 / 스타일 골드 적합도
python3 scripts/eval_placeholders.py --scan-all
python3 scripts/eval_style.py --self-test
python3 scripts/stats.py

# 2) 누수 감사(리포트 재생성 포함)
python3 scripts/audit_leakage.py --json eval/leakage_report_v1.json --md eval/LEAKAGE_REPORT.md

# 3) 릴리즈 diff / 체크섬 / DPO 분할·병합 일치 검증
python3 scripts/release_diff.py --prev-ref v1.4.4 --to-version v1.5.0 \
  --out eval/release_diff_v1.5.0.md --json eval/release_diff_v1.5.0.json
sha256sum -c data/SHA256SUMS
python3 scripts/split_jsonl.py --verify dist/dpo_train_balanced.jsonl dist/dpo_train_balanced.part*.jsonl

# 4) 단위 테스트(신규 tests/test_v1_5_0.py 포함)
python3 -m unittest discover -s tests
```
