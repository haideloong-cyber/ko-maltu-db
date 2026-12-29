# ko-maltu-db 품질 감사 리포트 (v1.5.2) — v1.5.1 → v1.5.2 전후 비교

- 대상 데이터: **v1.5.2** = v1.5.1과 같은 스냅샷 규모(**10,866건 · 데이터 JSONL 39개 · 캐릭터 시트 100종**)에서, **v1.5.1 스캔에서 잔여로 남은 역할 반전·질문 이탈 95건을 전수 정밀 교정**하고 **재발 방지 자동 회귀 규칙 4종**을 `tests/test_v1_5_2.py`에 고정한 릴리즈 (`human: 108 / synthetic_edited: 10,758` 유지)
- 감사일: 2026-12-29
- 방법: `v1.5.1`(`git tag v1.5.1`, `9f5089e`)와 `v1.5.2`의 `data/` 41개 SHA256SUMS 대상 파일(39 데이터 + 2 시트)을 표준 라이브러리로 대조. 누수 수치는 `scripts/audit_leakage.py`(임계치 0.92, `reconstructed_from_data`) 실행 결과입니다.
- 변경 규모: `data/` **41개 체크섬 파일 중 13개 파일 변경 · 95레코드(text 95건)**. 레코드 수·파일 수·시트 수·행 추가·삭제·`turns` 변경은 없습니다.

---

## 1. 핵심 요약 (v1.5.1 → v1.5.2)

| 항목 | v1.5.1 | v1.5.2 | 비고 |
| --- | ---: | ---: | --- |
| 전체 레코드 / 데이터 JSONL / 시트 | 10,866건 / 39개 / 100종 | **10,866건 / 39개 / 100종** | 동일 (행 추가·삭제 0) |
| `provenance: human` / `synthetic_edited` | 108 / 10,758 | **108 / 10,758** | 변동 없음 |
| ↳ 검수 108건 중 text 교정 | (v1.5.1까지 누적 8건) | **1건 추가**(`s0083_customer_support`, 누적 9건) | `review_notes`에 사유 기록(`human_kimjaehyeon` 승인 원문 유지 후 화자 방향만 수정) |
| ↳ synthetic_edited 교정 | — | **94건** | seed 74(=`75−human 1`) + generative 10 + personas 10 |
| text 수정 | 978건 | **95건** | seed customer_support 75 · generative 10 · personas 10 |
| Track C·D 턴 text / participants 변경 | — | **0건** | — |
| 사람 검수 골든 회귀 스냅샷 | 108건 `golden_108_v1.5.1.jsonl` | **108건 (동기화 1건: `hg022` s0083)** | 36개 스타일 × 3건, 정규 데이터와 108/108 일치 검증 |
| 검수 시트 `review_notes` 행 | 21행 | **22행** | `s0083_customer_support` v1.5.2 사유 1행 추가 |
| 재발 방지 회귀 규칙 | — | **4종 + 자체검증 샘플 7건** | `tests/test_v1_5_2.py` (`protest_vs_apology` · `cs_reply_in_user_sit` · `ask_vs_offer` · `rewrite_q_to_advice`) |
| `validate.py` 하드 오류 | 0 | **0** | 경고 2줄 동일(방언 밈 당께 8·잉 6 · email 61/311 누락·18 한쪽만·232 both) |
| `eval_placeholders.py --scan-all` 오류 | 0 | **0** | 41개 파일 · 10,966건 · 13,452텍스트 |
| 골드 스타일 적합도 (`eval_style --self-test`) | 100.0% | **100.0%** | 5,000/5,000 |
| 누수 감사 임계치 0.92 이상 쌍 | 7쌍 | **7쌍** | 동일 7쌍(신규 0) · 최고 0.9630 |
| ↳ 임계치 0.95 / 0.90 이상 쌍 | 2 / 18쌍 | **2 / 18쌍** | 동일 18쌍(신규 0) |
| ↳ SFT char3 / char4 / word3 / word4 containment | 92.07 / 79.99 / 21.17 / 11.23% | **92.16 / 80.29 / 21.93 / 11.84%** | 95건 교정으로 어휘 겹침 소폭 상승(§6) |
| DPO 페어 · 시트 위반 | 28,605 · 8,581(30.00%) | **28,605 · 8,581(30.00%)** | `wrong_addressing` 1,504 · `taboo_word` 2,453 · `modern_slang` 2,453 · `ending_mismatch` 2,171 · `avoid_example` 20,024 |
| SFT 샘플 | 10,640 · 시트 주입 8,802/1,838 | **동일** | 95건 교정 반영 재빌드 |
| `data/SHA256SUMS` | 41개 | **41개 (13개 변경 · 28개 동일)** | `sha256sum -c` 41/41 OK |
| `dpo_train_balanced` SHA256 | `0db57664…` | **`5c8baa493191665ce21687814f12696341f6d96554535b2605959c72e138748e`** | 3분할 합산도 동일(`MATCH: True`) |
| 단위 테스트 | 640 PASS | **668 PASS** | 신규 `tests/test_v1_5_2.py` + 기존 테스트 실측치 갱신 |

---

## 2. ① 잔여 역할 반전·질문 이탈 전수 교정 (95 text)

기준은 v1.5.1과 같다: **화자는 상황 속에서 말하는 사람**이어야 한다. v1.5.1 배포 직후 전수 재스캔에서 남은 4개 군(역할 반전 3군 + rewrite 질문→조언 이탈)과, 추가 전수 스캔에서 드러난 비상담 `customer_support` 응대체 7건을 함께 정밀 교정했다.

| 구분 | 대상 | 건수 | 파일 |
| --- | --- | ---: | --- |
| ① `protest_vs_apology` 잔여 | `g3117_market_merchant` · `g3119_parttime_clerk` · `g3155_parttime_clerk` | 3 | `generative/native_ko_batch7.jsonl` 2 · `batch8.jsonl` 1 |
| ② seed `customer_support` 역전 | `data/seed/everyday_ko_*.jsonl`의 `style: customer_support` 80건 중 상황·`base_text`가 고객(화자) 입장인데 응대자 응대체로 뒤집힌 건 | **75** | `seed/everyday_ko_balance_v3` 7 · `batch1` 20 · `batch2` 23 · `batch3` 16 · `batch4` 3 · `v2` 6 |
| ③ `ask_vs_offer` 잔여 | `p0067_elder_grandpa` | 1 | `personas/characters_and_dialects_v4.jsonl` |
| ④ rewrite 질문→조언/딴소리 이탈 | `p0090_market_merchant` · `p0060_market_merchant` · `p0061_taxi_driver` · `p0056_parttime_clerk` · `p0056_boss_oldschool` · `p0090_boss_oldschool` · `p0090_taxi_driver` · `p0094_market_merchant` · `p0055_taxi_driver` | 9 | `personas/characters_and_dialects_v4.jsonl` |
| ⑤ generative `customer_support` 추가 역전 | `g2572` · `g2608` · `g2860` · `g2896` · `g0957` · `g3688` · `g0525` (사진/책 감사·요리 자랑·산책 에피소드·다이어트 다짐·장보기 제안·음식 양보) | 7 | `generative/native_ko_batch1.jsonl` 1(`g0525`) · `batch2.jsonl` 1(`g0957`) · `batch6.jsonl` 2(`g2572`·`g2608`) · `batch7.jsonl` 2(`g2860`·`g2896`) · `batch9.jsonl` 1(`g3688`) |
| **합계** | | **95레코드** | **13개 파일** (seed 6 · generative 6 · personas 1) |

### 2.1 군별 상세

- **① `protest_vs_apology` (3건)** — 항의·환불 요청 상황인데 사장님/직원 사과 말투로 뒤집혀 있던 건.
  - `g3117_market_merchant`: `음식에 이물질이 나오셨어요? 정말 죄송해요. 바로 환불해 드릴게요.` → `아이고, 사장님, 음식에서 이물질이 나왔어요! 이게 뭔데요? 바로 환불해 주세요!`
  - `g3119_parttime_clerk`: `잠시만요, 이물질이요? 정말 죄송해요. 환불 도와드릴게요.` → `잠시만요, 음식에서 이물질이 나왔는데요. 이게 무엇인지 확인해 주시고 바로 환불해 주세요.`
  - `g3155_parttime_clerk`: `아이고, 택배 분실이요? 택배사 앱에서 접수해 보세요. 죄송합니다.` → `아이고, 제 택배가 분실됐어요. 앱에서 접수하라고만 하지 마시고 여기서 바로 조사해 주세요.`
  - **오탐 유지(수정 안 함)**: `g3140_casual_shy`(`송구하지만… 구독이 자동결제돼서요. 환불받을 수 있을까요?` — 고객의 정중한 환불 요청), `p0100_parttime_clerk`(고객의 `죄송해요, 주문한 음식이 다 식어서 왔어요…`), `g4127_customer_support`·`g0118_customer_support`·`g4275_customer_support`(상황 자체가 직원 응대 시점), `s0090`·`s0092`·`s0095`·`s0097`·`s0099`·`s0132`·`s0133`·`s0134`(seed `customer_support`, ②에서 고객 말투로 교정).
- **② seed `customer_support` 역전 (75건)** — `seed/`의 `customer_support` 80건 중 상황·`base_text`가 고객(화자) 입장인데 대사만 응대자 시점(`네, 고객님… 도와드리겠습니다 / 예약 가능합니다 / 환불 처리해 드리겠습니다`)으로 쓰인 건. 이미 응대자 시점이 상황과 맞는 5건(`s0005`·`s0022`·`s0023`·`s0026`·`s0027`)은 유지했다. 75건 모두 **고객(화자) 입장의 정중하고 친절한 요청·문의**로 재작성(예: `s0066` `예약 일정 변경 문의`, `s0067` `현금영수증 발급 문의`, `s0078` `회의실 예약`, `s0132` `음식 이물질`). 그중 사람 검수 1건 `s0083_customer_support`은 §3 참고.
- **③ `ask_vs_offer` (1건)** — `p0067_elder_grandpa`: `강아지 밥은 내가 맡아서 챙겨 주게. 주말에 편히 다녀오게.` → `이번 주말에 여행을 가는데 강아지 밥 좀 챙겨 줄 수 있겠나? 미안하네. 사료는 다 정리해 놓을게.` (같은 그룹 `p0067_elder_grandma`는 v1.5.1에서 이미 교정됨). 전수 재스캔에서 다른 `ask_vs_offer`(부탁 상황에 `내가/제가 해 줄게`)는 0건.
- **④ rewrite 질문→조언/딴소리 이탈 (9건)** — `base_text`가 질문·제안·인사인데 대사가 답을 하지 않고 상대에게 조언하거나 판매·운행 권유로 새던 리라이트. v1.5.1 잔여 스캔의 57개 정규식 후보 + `base_text`↔`text` 저겹침 후보(642건)를 육안 선별해 **진짜 이탈 9건**만 교정하고, 질문에 시간·장소·동의로 답하는 정상 리라이트(예: `p0063_market_merchant` `여덟 시 반에 출발하세요` — 시간을 답하므로 유지)는 그대로 두었다.
  - `p0090_market_merchant`: `등산 가시면 시장에서 과일 좀 사 가세요. 싱싱한 거 골라 드릴게요.` → `주말엔 가까운 산이 좋아요. 저는 북한산 자락이 가깝고 좋던데, 아침 장 보러 오시는 길에 싱싱한 과일도 챙겨 가세요.`
  - `p0060_market_merchant`: `주말에는 길이 막히니까 여덟 시 전에 출발하세요. 문 닫기 전에 다녀오셔야죠.` → `주말에는 길이 막히니까 여덟 시 전에 출발하세요. 아침 일찍 나가시면 덜 막혀요.`
  - `p0061_taxi_driver`: `토요일 저녁은 길이 막히니 조금 일찍 출발하세요.` → `토요일 저녁 좋지요. 길이 막히는 시간이니까 조금 일찍 출발하시는 게 어때요?`
  - `p0056_parttime_clerk`: `네, 안녕하세요! 오늘도 일찍 등교하시네요. 좋은 하루 보내세요.` → `안녕! 오늘도 일찍 왔네요. 좋은 하루 보내요!` (상황=같은 반 친구, 수신자 말투·`등교하시네요` 제거)
  - `p0056_boss_oldschool`: `아침부터 기특하네. 오늘 공부 열심히 해라.` → `오, 오늘도 일찍 왔구나. 아침부터 부지런하네. 어서 들어가자.`
  - `p0090_boss_oldschool`: `등산은 아침 일찍 시작해야 해. 후배들 다 데려가라.` → `주말엔 가까운 산이 좋지. 나는 관악산이 좋더군. 아침 일찍 출발해라.`
  - `p0090_taxi_driver`: `등산 입구까지 모셔다 드릴까요? 이른 시간에 가시면 좋아요.` → `주말엔 가까운 산이 좋아요. 차로 입구까지 모셔다 드릴까요? 이른 시간에 가시면 한적해요.`
  - `p0094_market_merchant`: `장 보러 오세요! 오늘 싱싱한 과일이 많이 들어왔어요.` → `좋아요, 같이 가요. 오늘 싱싱한 과일이 많이 들어왔어요. 한 박스 골라 드릴게요.`
  - `p0055_taxi_driver`: `어이구, 오랜만에 뵙네요. 어디 가시는 길이에요? 태워 드릴까요?` → `어이구, 오랜만에 뵙네요. 저는 요즘도 여전히 택시 운전하고 있어요. 그쪽은 어떻게 지내셨어요?`
- **⑤ generative `customer_support` 추가 역전 (7건)** — 비상담 상황(감사·자랑·에피소드·다짐·제안·양보)인데 상담원 응대체로 뒤집힌 건. `g2608`(`사진 마음에 드셨다니 기쁩니다. 다음에도 찍어 드릴게요.` → `여행에서 찍어 준 사진이 정말 잘 나왔어요. 예쁘게 찍어 주셔서 감사합니다. 다음에 또 부탁드릴게요.`), `g2572`, `g2860`, `g2896`, `g0957`, `g3688`, `g0525`.

### 2.2 사람 검수 108건 중 text 교정 1건 (`s0083_customer_support`, human)

| record_id | 스타일 | v1.5.1 | v1.5.2 |
| --- | --- | --- | --- |
| `s0083_customer_support` | customer_support | 네, 이 제품은 카드에 따라 최대 십이 개월 무이자 할부 가능합니다. 카드사 확인해 드릴게요. | 저기요, 이 제품 무이자 할부 되나요? 최대 몇 개월까지 되는지 확인해 주시면 감사하겠습니다. |

- `eval/human_golden_candidates_styles_108.csv`의 `current_text`·`review_notes`(22행째)에 `v1.5.2 역할 반전 수정: 무이자 할부를 묻는 고객 상황인데 직원 응대 말투('네, 이 제품은… 확인해 드릴게요')로 뒤집혀 있어 고객이 묻는 말투로 교정 (human_kimjaehyeon 승인 원문 유지 후 화자 방향만 수정)` 사유를 기록했고, `data/human_regression/golden_108_v1.5.1.jsonl`의 `hg022` 텍스트·`note`를 동기화했다(`build_human_golden_regression.py --check` OK). `review_status`는 원문 통과(approved) 그대로이며 `edited_text`는 비워 둔다.

### 2.3 대표 예시 4건 (교정 전 → 후)

1. `s0066_customer_support`(synthetic_edited · seed · spoken) — `네, 안녕하세요. 다음 주 예약 확인해 드릴게요. 어떤 날로 변경하고 싶으신지 말씀해 주시면 가능한 시간 안내해 드리겠습니다.` → `안녕하세요, 다음 주로 잡아 둔 상담 예약이 있는데요. 다른 날로 바꿀 수 있을까요? 가능한 날짜를 안내해 주시면 감사하겠습니다.`
2. `g3117_market_merchant`(synthetic_edited · generative · spoken) — `음식에 이물질이 나오셨어요? 정말 죄송해요. 바로 환불해 드릴게요.` → `아이고, 사장님, 음식에서 이물질이 나왔어요! 이게 뭔데요? 바로 환불해 주세요!`
3. `p0067_elder_grandpa`(synthetic_edited · personas · chat) — `강아지 밥은 내가 맡아서 챙겨 주게. 주말에 편히 다녀오게.` → `이번 주말에 여행을 가는데 강아지 밥 좀 챙겨 줄 수 있겠나? 미안하네. 사료는 다 정리해 놓을게.`
4. `p0090_market_merchant`(synthetic_edited · personas · chat) — `등산 가시면 시장에서 과일 좀 사 가세요. 싱싱한 거 골라 드릴게요.` → `주말엔 가까운 산이 좋아요. 저는 북한산 자락이 가깝고 좋던데, 아침 장 보러 오시는 길에 싱싱한 과일도 챙겨 가세요.`

- 재작성 기준: `scripts/migrate_v1_5_2.py`에 `TEXT_FIX` 95건 · `REVIEW_NOTES_V152` 1건을 박아 두었고 `--check` 멱등(`text_fixed=0 records_changed=0 data_files_changed=0 sheet_rows_changed=0 sheet_files_changed=0 golden_changed=False`). 이전 `migrate_v1_4_0`(email_text 2건: `s0127`·`s0138` customer_support) · `migrate_v1_4_3`(style_text 4건: `g3119`·`g3155`·`p0056_parttime_clerk`·`p0056_boss_oldschool`) · `migrate_v1_5_0`(`V152_REVIEW_NOTES` s0083 보존) · `migrate_v1_5_1`(`p0067_elder_grandpa` 재교정 값 동기화)의 교정 표도 v1.5.2 텍스트로 동기화해 구 마이그레이션 전부 `--check` 멱등이다.

---

## 3. ② 재발 방지 자동 회귀 규칙 (`tests/test_v1_5_2.py`)

역할 반전 패턴이 다시 유입되면 단위 테스트가 실패하도록 탐지기 4종을 고정했다. 각 탐지기는 **알려진 과거 불량 샘플(7건)은 반드시 검출**하고 **현재 데이터 10,866건에서는 0건**이어야 통과한다.

| 규칙 | 탐지 내용 | 오탐 제외 |
| --- | --- | --- |
| `protest_vs_apology` | 상황이 항의·클레임·따지·불만인데 대사가 응대자 사과·환불·접수 말투(`드릴게요`·`죄송합니다`·`접수해 보세요`…). 직원 응대 시점(응대·대응·설명·상담원·사과하기 등)과 고객의 정중한 요청(`주실 수`·`부탁드려`·`확인해 주시`…)은 제외 | `g3140_casual_shy` · `p0100_parttime_clerk` · `g4127` · `g0118` · `g4275` 등 유지 |
| `cs_reply_in_user_sit` | `style: customer_support`인데 상황·`intent`·`relationship`이 고객·요청자 시점이고 대사가 `고객님`·`도와드리겠습니다`·`예약 가능합니다`·`안내해 드리겠습니다`·`하셨군요` 같은 응대체·청자 반응 | 위로·격려·논의·상의·축하 상황은 제외 |
| `ask_vs_offer` | 상황이 부탁·요청·빌려 달라인데 대사가 `내가 맡아/해 줄게/해 주게`, `제가 맡아서 챙겨/해 드릴게/도와드리겠` 같은 제공 말투 | 사료는 `제가 챙겨 둘게요`처럼 부탁과 무관한 준비는 제외 |
| `rewrite_q_to_advice` | `base_text`에 `?`가 있고 `text`엔 `?`가 없는데, `~하세요/가세요/채우세요/챙기세요/등교하시네요/어디 가시는 길이에요` 같은 조언·판매·운행 권유로 새고 질문에 대한 답(시간·장소·산·동의)이 없는 리라이트 | 시간·장소·동의로 답하는 정상 리라이트(`p0063_market_merchant` 등)는 제외 |

- 추가로 `TEXT_FIX` 95건 전부가 (a) 현재 데이터와 일치, (b) 옛 텍스트와 다름, (c) `eval_style.style_matches` 통과, (d) `base_text` 복사 아님, (e) 데이터 전체에서 텍스트 유일성을 만족하는지 검증한다.

---

## 4. ③ 검증·파생 산출물

| 도구 | 결과 |
| --- | --- |
| `python3 scripts/validate.py` | `OK: 10866 records across 39 file(s)` · 하드 오류 0 · 경고 2줄(방언 밈 당께 8·잉 6, email 61/311 누락·18 한쪽만·232 both) · `human_golden 108 record(s) · styles 36` |
| `python3 scripts/eval_placeholders.py --scan-all` | 0건 (41개 파일 · 10,966건 · 13,452텍스트) |
| `python3 scripts/eval_style.py --self-test` | 스타일 어미 적합도 100.0% (5,000/5,000) · SELF-TEST PASS |
| `python3 scripts/audit_leakage.py` | 0.92 이상 7쌍 · 최고 0.9630 · 0.95 2쌍 · 0.90 18쌍(동일 7쌍, 신규 0) · char3/char4/word3/word4 = 92.16/80.29/21.93/11.84% |
| `sha256sum -c data/SHA256SUMS` | 41/41 OK (13개 변경 · 28개 동일, `release_diff_v1.5.2`) |
| `python3 scripts/split_jsonl.py --verify …` | `parts=3 … MATCH=True` |

### 4.1 `dist/` 전체 재빌드

- SFT: `sft_openai.jsonl` 10,640 · `sft_sharegpt.jsonl` 10,640 · `sft_sheet_train_openai.jsonl` 8,802 · `sft_sheet_eval_unseen_openai.jsonl` 1,838
- DPO: `dpo_train_balanced.jsonl` **23,694** · `dpo_eval_unseen_balanced.jsonl` **4,911** · `dpo_stage1_translationese.jsonl` 16,586 · `dpo_stage2_sheet_compliance.jsonl` 7,108
  - 유형: `avoid_example` 20,024 · `wrong_addressing` 1,504 · `taboo_word` 2,453 · `modern_slang` 2,453 · `ending_mismatch` 2,171 (합 28,605, 시트 위반 8,581 = 30.00%)
  - `dpo_train_balanced.jsonl` SHA256 `5c8baa493191665ce21687814f12696341f6d96554535b2605959c72e138748e` (36,764,145 B)
  - 3분할: `part1` 8,073행/12,582,055 B · `part2` 7,969행/12,581,648 B · `part3` 7,652행/11,600,442 B, 합산 SHA256 `MATCH: True`
- HF 패키지: `ko_maltu_db.jsonl` 5,000 · `native_ko_v1.jsonl` 4,600 · `conversations_v1.jsonl` 1,040 · `virtual_sheets_train/eval_unseen` · `dist/README.md` · `dist/SHA256SUMS`
- 게임 프롬프트: `dist/game_prompts.json` · `dist/game_prompts_eval_unseen.json` · `examples/game_prompts_sample.json`(data_version `v1.5.2`, prompt_count 12)
- 차트 4종 재생성(`scripts/generate_charts.py`): `quality_trajectory.svg`가 **v1.3.2 → v1.5.2**(테스트 441→668), 나머지 3종 footer v1.5.2.
- 문서 버전 **1.5.2** 통일: `README.md` · `README.en.md` · `CHANGELOG.md` · `CITATION.cff` · `dataset_card/README.md` · `docs/DATA_REFERENCE.md` · `docs/TOOLS.md` · `pyproject.toml` · `ko_maltu/__init__.py` · `examples/quickstart_colab.ipynb` · `examples/game_prompts_sample.json`.
- v1.5.1 감사/diff 3파일은 `eval/archive/`로 이동(`QUALITY_AUDIT_v1.5.1.md`, `release_diff_v1.5.1.md/.json`) + `eval/archive/README.md` 갱신.

---

## 5. 남아 있는 경고·한계 (정직한 기록)

- **n-gram containment 소폭 상승**: 95건 교정으로 SFT char3 92.07→**92.16%**, char4 79.99→**80.29%**, word3 21.17→**21.93%**, word4 11.23→**11.84%**. 임계치 0.92 이상 쌍은 7쌍 그대로(신규 0), 0.90 이상 18쌍 유지.
- **`validate.py` 경고 2줄 동일**: dialect meme(`당께` 8 · `잉` 6)은 의도된 방언 밈 경고, email 인사·맺음말 `both` 232/311 · 한쪽만 18 · 누락 61은 v1.5.1과 같다(s0127 email 끝맺음을 `감사합니다.`로 맞춰 동일 유지).
- **DPO 유형 분포 소폭 변동**: 95건 교정으로 `avoid_example` 20,024 동일 · `wrong_addressing` 1,505→1,504 · `taboo_word` 2,453 동일 · `modern_slang` 2,454→2,453 · `ending_mismatch` 2,169→2,171. 배제 유형 합계·시트 위반 비율(30.00%)·총 페어(28,605)는 동일.
- **human 108건 중 1건 추가 교정**: `s0083_customer_support`의 승인 원문을 화자 방향에 맞게 고쳤다. `current_text`·`review_notes`·골든 스냅샷에 반영했고 `edited_text`는 사람 직접 수정 14건 정의를 유지하려고 비워 두었다(승인 원문 통과 분류 유지).
- **자동 탐지기의 한계**: 회귀 탐지기 4종은 문면 패턴 기반이라, v1.5.1까지의 전량(981건)이 아니라 이번 v1.5.2 표본에서 확인된 패턴을 고정한 것이다. 문면에 드러나지 않는 미묘한 화자 이탈은 잡지 못하므로, `TEXT_FIX` 95건의 개별 텍스트 검증과 육안 선별(57+642 후보)을 함께 남겼다.
- **HF 루트 정리**: 신규/변경 파일 업로드 + 원격 해시 대조로 확인하고, 구버전 문서 삭제는 HF API/웹 제약에 따라 결과 보고에 그대로 남긴다.

---

## 6. 재현 방법

```bash
# 0) 검증(경고 포함)
python3 scripts/validate.py

# 1) 유효성·분포 / 자리표시자 잔재 / 스타일 골드 적합도
python3 scripts/eval_placeholders.py --scan-all
python3 scripts/eval_style.py --self-test

# 2) 누수 감사(리포트 재생성 포함)
python3 scripts/audit_leakage.py --threshold 0.92 --json eval/leakage_report_v1.json --md eval/LEAKAGE_REPORT.md

# 3) 릴리즈 diff / 체크섬 / DPO 분할·병합 일치 검증
python3 scripts/release_diff.py --prev-ref v1.5.1 --to-version v1.5.2 --out eval/release_diff_v1.5.2.md --json eval/release_diff_v1.5.2.json
sha256sum -c data/SHA256SUMS
python3 scripts/split_jsonl.py --verify dist/dpo_train_balanced.jsonl dist/dpo_train_balanced.part*.jsonl

# 4) 골든 회귀 스냅샷·차트 재생성 확인 / 마이그레이션 멱등
python3 scripts/build_human_golden_regression.py --check
python3 scripts/generate_charts.py --check
python3 scripts/migrate_v1_5_2.py --check

# 5) 단위 테스트(신규 tests/test_v1_5_2.py 포함)
python3 -m unittest discover -s tests
```
