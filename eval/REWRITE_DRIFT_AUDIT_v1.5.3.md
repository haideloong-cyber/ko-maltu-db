# ko-maltu-db rewrite 저겹침 풀 드리프트 감사 (v1.5.3)

- 대상: `data/seed/*.jsonl` + `data/personas/*.jsonl` **Track A 리라이트 5,000건**
- 정의: `base_text` ↔ `text` **raw 문자 2-gram(공백·문장부호 포함) Jaccard < 0.12** — v1.5.2 스냅샷에서 **정확히 848건**
  - 정규화 변형(공백 제거·영숫자만·한글만·trigram)은 1,222~2,119건으로 848과 불일치 → raw 2-gram 정의를 이 감사의 기준으로 확정(플랜의 848건과 일치).
  - 다른 정규화는 채택하지 않았다.
- 감사일: 2026-12-29 (v1.5.3 Cycle 2)
- 방법: (1) 848건 전량 육안 판독 + 규칙 보조(질문 `base_text`↔`text` 답변 여부, 1인칭 경험 진술의 경험 주체, `eval_style.style_matches`, 숫자 일치, 화자·청자 방향). (2) 확인된 결함은 `scripts/migrate_v1_5_3.py`의 `TEXT_FIX`로 교정하고 `tests/test_v1_5_3.py`에 회귀 탐지기를 고정. (3) 교정 후 같은 정의로 5,000건을 재스캔.

## 1. 핵심 수치

| 항목 | v1.5.2 | v1.5.3 | 비고 |
| --- | ---: | ---: | --- |
| 저겹침 풀(`Jaccard < 0.12`) | **848** | **833** | 교정 43건 중 16건이 풀을 벗어남(16 leave) · 1건 새로 들어옴(`p0093_dialect_gangwon`) |
| ① 의도된 스타일 변형 | — | **822** (848 − 26) | dry_logical·robot_concise·sports_caster·chuuni·사극·방언 등 말투 변환 자체가 저겹침을 만드는 정상 사례 |
| ② 명백한 의미 이탈/오답 (이번 교정) | **26** | **0** | 풀 내 교정 26건 (화자 경험 주체 역전 17 + 의미 왜곡·부적절 응답 9) |
| 풀 밖 같은 패턴 추가 교정 | — | **16** | `p0091`·`p0093` 그룹의 동일 결함을 풀 경계와 무관하게 전수 교정 |
| rewrite 최종 교정 합계 | — | **43** | `TEXT_FIX` 46건 중 Track E 3건 제외 = 43건 |
| base에 `?` 있고 `text`엔 `?` 없음 | 208 / 327 | — | 육안 판독 결과 모두 질문에 답(시간·장소·동의·의견)하거나 말투 변환으로 정상 — 이탈 0 |
| 숫자 불일치(한글 수사↔아라비아 숫자 차이 외) | 0 | 0 | — |
| `eval_style.style_matches` 통과 | 5,000 / 5,000 | 5,000 / 5,000 | 교정 43건 전부 포함 |

### 1.1 848건 구성 (v1.5.2 기준)

- **말투 분포 상위**: `chuuni_dramatic` 66 · `robot_concise` 66 · `dry_logical` 61 · `witty_deadpan` 60 · `sports_caster` 51 · `formal_deferential` 37 · `historical_king` 36 · `historical_scholar` 32 · `casual_playful` 30 · `developer_slang` 28 · `boss_oldschool` 27 · `office_meme` 27 · `empathy_care` 23 · `elder_grandpa` 21 · `taxi_driver` 21 · `chat_short` 21 · `teen_casual` 20 · `elder_grandma` 20 · `market_merchant` 16 · `dialect_gangwon` … · `polite_neutral` 3 · `customer_support` 1
- **채널**: `chat` 480 · `spoken` 363 · `email` 5
- **Jaccard 분포**: `< 0.05` 231건 · `< 0.12` 848건 (중앙값 0.0645)
- **provenance**: `synthetic_edited` 844 · `human` 4 (`p0085_elder_grandma` · `p0070_office_meme` · `s0158_formal_deferential` · `s0014_senior_warm`) — **human 4건은 정상 변형으로 판정해 무수정**(v1.5.3에서 human 108건 무변경).

## 2. ① 의도된 스타일 변형으로 판정한 것 (822건)

저겹침의 대부분은 **말투 변환 자체가 원문 어휘를 거의 남기지 않기 때문**이다. 예: `dry_logical`(보고서·메모체), `robot_concise`(전보체), `sports_caster`(중계체), `chuuni_dramatic`(중2병), `historical_*`(사극체), `dialect_*`(사투리), `witty_deadpan`(비틀기), `developer_slang`(개발 은어), `office_meme`(직장 밈), `chat_short`(초단문) — 의도와 정보가 보존되고 말투 표지가 살아 있으면 정상으로 유지했다.

- 육안 판독에서 **의도 보존 확인**: 질문에는 답(시간·장소·동의·의견), 감사·사과·위로에는 같은 화행, 숫자·핵심 사실 일치(한글 수사↔아라비아 표기만 다름).
- `eval_style.style_matches`·방언 지역 표지(`test_v1_3_1`)·금기어 교차 검증도 전량 통과.

## 3. ② 명백한 의미 이탈/오답 — 풀 내 26건 교정

### 3.1 화자 경험 주체 역전(청자 경험화) — 풀 내 17건 (+ 풀 밖 같은 패턴 18건: p0091·p0093 그룹 16 + `s0164_senior_warm` 1 + `p0091_elder_grandpa` 재교정분)

`base_text`가 **화자 본인의 경험**(`주말에 본 영화 진짜 재밌었어.` / `새 운동화 샀는데 진짜 편해.`)인데, 리라이트 `text`가 **청자가 겪은 일처럼** 되묻거나 감탄하는 경우다. v1.5.1·v1.5.2가 다룬 '역할 반전'과 같은 뿌리(화자↔청자 방향)지만, 겉으로는 응답처럼 보여 그동안 빠져 있었다.

- **`p0093` 그룹(주말에 본 영화, 18건 중 17건 교정 · `sports_caster`만 중립이라 유지)** — 풀 내 9건 + 풀 밖 8건
  - 풀 내: `boss_oldschool` · `chuuni_dramatic` · `elder_grandma` · `historical_king` · `historical_scholar` · `market_merchant` · `office_meme` · `taxi_driver` · `teen_casual`
  - 풀 밖: `dialect_chungcheong` · `dialect_gangwon` · `dialect_gyeongsang` · `dialect_jeju` · `dialect_jeolla` · `developer_slang` · `elder_grandpa` · `parttime_clerk`
- **`p0091` 그룹(새 운동화, 18건 중 16건 교정 · `chuuni_dramatic`·`sports_caster`만 중립이라 유지)** — 풀 내 8건 + 풀 밖 8건 (풀 내 `p0091_elder_grandpa`는 1차 교정 후에도 `샀구나`가 남아 있어 회귀 스캔에서 재교정)
  - 풀 내: `developer_slang` · `elder_grandma` · `elder_grandpa` · `historical_king` · `market_merchant` · `office_meme` · `parttime_clerk` · `taxi_driver`
  - 풀 밖: `boss_oldschool` · `dialect_chungcheong` · `dialect_gangwon` · `dialect_gyeongsang` · `dialect_jeju` · `dialect_jeolla` · `historical_scholar` · `teen_casual`

  - `p0093_elder_grandma` — `영화를 봤구나. 재밌었으면 좋았지. 다음엔 같이 보자.` → `글쎄, 할머니도 주말에 영화를 봤단다. 참 재밌었지. 다음엔 같이 보자.`
  - `p0093_taxi_driver` — `영화 보러 극장까지 모셔다 드릴까요? 어디서 내리실지 말씀하세요.` → `저도 주말에 영화를 봤는데 재밌었네요. 극장 가실 때 안전하게 모셔다 드릴까요?`
  - `p0091_market_merchant` — `새 운동화요? 발에 딱 맞아 보여요. 오래 신으세요.` → `새 운동화 샀는데 발에 딱 맞아요. 오래 신어야겠어요.`
  - `p0091_dialect_jeju` — `새 운동화 좋수다. 오래 신으십서.` → `새 운동화를 샀수다. 좋수다. 오래 신어야겠수다.`
  - `p0091_elder_grandpa` — `새 신을 샀구나. 발에 맞으니 기분 좋겠구먼.` → `새 신을 샀구먼. 발에 딱 맞으니 기분이 좋네.`
  - `s0164_senior_warm`(풀 밖) — `주말에 드라마를 몰아서 다 봤구나? 재미있었어?` → `주말에 드라마를 몰아서 다 봤네. 꽤 재미있더군.`

### 3.2 의미 왜곡·부적절 응답·문장 오류 — 풀 내 9건

| record_id | 말투 | v1.5.2 | v1.5.3 | 결함 |
| --- | --- | --- | --- | --- |
| `p0085_boss_oldschool` | boss_oldschool | 세상에, 그런 일이. 너무 기죽지 마라. 잘하면 되지. | 세상에, 그런 일이. 너무 기죽지 마라. 더 좋은 사람 만나면 되지. | 이별 위로에 `잘하면 되지`(부적절) |
| `p0082_taxi_driver` | taxi_driver | 케이크 들고 가시는 길이면 안전하게 조심히 가세요. | 생일 케이크를 몰래 준비해 줬다니, 정말 고맙습니다. 마음 잘 받았어요. | 감사 화행 소실·청자 행동 가정 |
| `p0101_developer_slang` | developer_slang | 예약 테이블에 버그가 있는 것 같아요. 확인 부탁드려요. | 예약했는데 자리가 없다니요? 예약 내역 확인 좀 해 주세요. 시스템에 버그가 있는 것 같아요. | '자리 없다' 항의 의미 흐림 |
| `p0080_parttime_clerk` | parttime_clerk | 네, 고생 많으셨어요. 따뜻한 음료 하나 드실래요? | 정말 고생 많으셨어요. 따뜻한 음료 하나 드실래요? | `네,` 응답투(부탁·감사에 대한 응답 아님) |
| `p0090_parttime_clerk` | parttime_clerk | 저는 이번 주말 근무라서 다음엔 같이 가요. 등산화 챙기세요. | 저는 이번 주말 근무라서 다음엔 같이 가요. 가까운 산이 좋겠죠? 등산화 챙기세요. | '어느 산 갈까?' 질문 미응답 |
| `p0082_parttime_clerk` | parttime_clerk | 와, 케이크요? 기특해요. 초는 챙기세요. | 와, 케이크를 준비해 줬어요? 정말 고마워요. 생일 축하해요! | 어색한 `초는 챙기세요`·감사 누락 |
| `p0082_market_merchant` | market_merchant | 케이크를 준비했어요? 기특하네요. 오늘 맛있는 거 많이 드세요. | 케이크를 준비해 줬어요? 기특하네요. 정말 고맙습니다. 오늘 맛있는 거 많이 드세요. | 감사 표현 누락 |
| `p0082_dialect_gangwon` | dialect_gangwon | 기특하구려요. 정말 고맙소. | 기특하구려. 정말 고맙소. | 해요체·하오체 혼용(`구려요`) |
| `p0114_chuuni_dramatic` | chuuni_dramatic | 집에서 어둠의 업무를 하라는 것인가. 좋은 계약이군. | 집에서 어둠의 업무를 하라니, 나쁘지 않은 계약이군. 이번 주 두 번은 내 영역이다. | `하라는 것인가` 방향 부정확·제안 내용 미반영 |

### 3.3 대표 예시 4건 (교정 전 → 후)

1. `p0093_elder_grandma`(synthetic_edited · rewrite · chat) — `영화를 봤구나. 재밌었으면 좋았지. 다음엔 같이 보자.` → `글쎄, 할머니도 주말에 영화를 봤단다. 참 재밌었지. 다음엔 같이 보자.`
2. `p0091_market_merchant`(synthetic_edited · rewrite · chat) — `새 운동화요? 발에 딱 맞아 보여요. 오래 신으세요.` → `새 운동화 샀는데 발에 딱 맞아요. 오래 신어야겠어요.`
3. `p0085_boss_oldschool`(synthetic_edited · rewrite · chat) — `세상에, 그런 일이. 너무 기죽지 마라. 잘하면 되지.` → `세상에, 그런 일이. 너무 기죽지 마라. 더 좋은 사람 만나면 되지.`
4. `p0101_developer_slang`(synthetic_edited · rewrite · spoken) — `예약 테이블에 버그가 있는 것 같아요. 확인 부탁드려요.` → `예약했는데 자리가 없다니요? 예약 내역 확인 좀 해 주세요. 시스템에 버그가 있는 것 같아요.`

## 4. 교정 후 재스캔 (v1.5.3)

- 풀(`Jaccard < 0.12`) **848 → 833건**: 교정으로 16건이 풀을 벗어났고(`p0091`·`p0093`·`p0082`·`p0101` 등 어휘가 원문에 가까워짐), `p0093_dialect_gangwon` 1건이 새로 들어왔다(의도된 사투리 변형, 정상).
- 풀 내 잔여 **명백한 의미 이탈 0건**(육안 재판독 + 회귀 탐지기 `tests/test_v1_5_3.py` 0건).
- 교정 43건 전부 `eval_style.style_matches` 통과 · 데이터 전체 텍스트 유일성 유지 · `base_text` 복사 아님 · 한글 수사↔숫자 일치.
- 회귀 탐지기(정규식 기반, `tests/test_v1_5_3.py`):
  - `is_experience_subject_flip`: `base_text`가 1인칭 경험 진술(`샀는데/본 …/봤어/먹었어/갔어`)인데 `text`가 청자 경험화(`보셨/샀나\?/샀어요\?/샀구나/드셨`)이면 검출 — 알려진 과거 불량 샘플(교정 전 33건 중 대표) 검출, 현재 데이터 0건.
  - `is_dismissive_breakup_comfort`( `헤어졌다며` + `잘하면 되지`) 등 의미 왜곡 표본 검출, 현재 0건.

## 5. 한계

- 저겹침 풀은 **1,000건 규모 이하의 휴리스틱**이다. Jaccard ≥ 0.12 구간에서도 어색한 표현은 있을 수 있어 이번에는 풀 밖 `p0091`·`p0093` 동일 패턴만 추가로 손댔다.
- 의미 보존 판정은 사람(에이전트) 육안 판독에 의존한다. 자동 탐지기는 이번에 확인된 두 패턴만 고정하므로, 다른 유형의 드리프트는 다음 사이클의 표본 감사가 필요하다.
