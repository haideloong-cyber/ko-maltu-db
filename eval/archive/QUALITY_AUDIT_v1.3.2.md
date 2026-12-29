# ko-maltu-db 품질 감사 리포트 (v1.3.2)

> **v1.4.0 반영**: 이 감사의 권장 조치(격식 6말투 `email` 인사·맺음말, `style_shift` 13대화, `channel` 정리)는 `v1.4.0`에서 반영되었습니다. 전후 비교는 [`eval/QUALITY_AUDIT_v1.4.0.md`](QUALITY_AUDIT_v1.4.0.md)를 참고하세요. 이 문서는 v1.3.2 시점의 기준선으로 그대로 보존합니다.

- 대상 데이터: **v1.3.2** = v1.3.1과 동일한 데이터 스냅샷(**10,866건 · 데이터 JSONL 39개 · 캐릭터 시트 100종 · 전부 `provenance: "synthetic_edited"` · `human` 0건**)
- 감사일: 2026-12-28
- 방법: `data/` 39개 JSONL 전체를 표준 라이브러리로 스캔. `email` 인사·맺음말 판정은 `scripts/validate.py`의 `email_channel_status()`(규칙 10d, `EMAIL_GREETING_RE`/`EMAIL_CLOSING_RE`)를 그대로 사용했고, `style` 분포는 텍스트 발화 1건마다 붙은 `style` 표기를 모두 센 **텍스트 단위(style 슬롯)** 기준입니다.
- 이 리포트는 **감사·기록 문서**이며 이번 릴리즈에서 데이터 원문은 한 글자도 바꾸지 않았습니다. 아래 v1.4.0 권장 조치는 자동 일괄 치환을 금지하고 사람 검수를 전제로 합니다.

---

## 1. 핵심 요약

| 항목 | 실측 | 비고 |
| --- | ---: | --- |
| 전체 레코드 | **10,866건** | 데이터 JSONL 39개 · `synthetic_edited` 100% |
| `channel: "email"` 레코드 | **313건** (2.9%) | 트랙 B 225 · 트랙 A 46 · 트랙 C 32대화 · 트랙 E 10 |
| ↳ 인사·맺음말 **둘 다 없음** | **204건 (65.2%)** | v1.2.0 기록(204/313)과 동일 |
| ↳ 인사만 있음 | 29건 (9.3%) | |
| ↳ 맺음말만 있음 | 65건 (20.8%) | |
| ↳ **둘 다 있음** | **15건 (4.8%)** | 트랙 E 10 · 트랙 C 4 · 트랙 B 1 |
| ↳ 격식 말투(6종)인데 둘 다 없음 | **137건** / 233건 (58.8%) | `formal_deferential`·`formal_soft`·`dry_logical`·`customer_support`·`polite_neutral`·`polite_warm` |
| 멀티턴 대화 (트랙 C) | **1,040대화 / 3,312턴** | |
| ↳ `style_shift: true` | **998/1,040 (96.0%)** | 턴 `style`이 2종 이상인 대화 = 998건과 정확히 일치 |
| ↳ `style_shift: false` | 42건 (4.0%) | 29건은 단일 스타일, **13건은 턴 `style`이 2종 이상** |
| 텍스트 단위 `style` 슬롯 합계 | **13,352개** | 트랙 A/B/E/F 단일 레코드 9,800 + 트랙 C 턴 3,312 + 트랙 D 턴 240 |
| ↳ `polite_warm` | **1,075 (8.1%)** | 최다 |
| ↳ `casual_blunt` | **307 (2.3%)** | `polite_warm`의 약 3.5분의 1 |

---

## 2. `email` 채널 인사·맺음말 감사

### 2.1 트랙별 현황

| 트랙 | email 레코드 | both | greeting_only | closing_only | none |
| --- | ---: | ---: | ---: | ---: | ---: |
| B · 생성형 (`generative`) | **225** (71.9%) | 1 | 13 | 57 | **154** |
| A · 리라이트 (`rewrite`) | **46** (14.7%) | 0 | 6 | 5 | **35** |
| C · 멀티턴 (`multiturn`) | **32** 대화 (10.2%) | 4 | 10 | 3 | **15** |
| E · 감정 변주 (`emotion_matrix`) | **10** (3.2%) | **10** | 0 | 0 | 0 |
| **합계** | **313** | **15** | **29** | **65** | **204** |

- `email` 레코드는 **대표 발화 1건 중심 설계**입니다. 204건의 둘 다 없음은 "이메일 전체 본문이 아니다"라는 설계와 "이메일 형식이 아니다"라는 품질 결함이 섞여 있으므로, v1.2.0부터 `validate.py`가 하드 오류 대신 **경고(비치명)**로 집계합니다.
- 트랙 E(`em0003`·`em0004`)는 v1.2.0 전수 검수 때 email 인사·맺음말을 넣어 10건 전부 `both`입니다. 트랙 C는 대화 전체가 이메일로 이어지는 경우 `both`, 대표 발화·후속 답장만 있으면 `none`·`greeting_only`가 됩니다.

### 2.2 파일별 누락 TOP 10 (`none` 건수 순)

| 파일 | email 건수 | 둘 다 없음 | 누락률 |
| --- | ---: | ---: | ---: |
| `data/generative/native_ko_rare_v8.jsonl` | 68 | **48** | 70.6% |
| `data/seed/everyday_ko_batch3.jsonl` | 36 | **28** | 77.8% |
| `data/generative/native_ko_batch8.jsonl` | 36 | **25** | 69.4% |
| `data/generative/native_ko_batch3.jsonl` | 34 | **21** | 61.8% |
| `data/generative/native_ko_batch7.jsonl` | 18 | **15** | 83.3% |
| `data/generative/native_ko_batch9.jsonl` | 15 | **14** | 93.3% |
| `data/generative/native_ko_batch4.jsonl` | 16 | **12** | 75.0% |
| `data/generative/native_ko_v1.jsonl` | 14 | 8 | 57.1% |
| `data/multiturn/conversations_batch2.jsonl` | 11 | 8 | 72.7% |
| `data/generative/native_ko_batch1.jsonl` | 12 | 6 | 50.0% |

- `data/generative/native_ko_rare_v8.jsonl`(email 보강 샤드, 68건)이 단일 파일 최다 누락(48건)입니다. v0.8.0 희소 보강 당시 "email 채널"을 늘렸지만 인사·맺음말은 넣지 않은 레코드가 많았습니다.
- 나머지 email 파일: `everyday_ko_v1` 7(5 none) · `sample_parallel` 3(2) · `conversations_batch1` 9(3) · `conversations_rare_v8` 12(4) · `generative/native_ko_batch5` 12(5) · `emotion_matrix_v11` 10(0).

### 2.3 도메인별 현황

| domain | email | 둘 다 없음 | 누락률 |
| --- | ---: | ---: | ---: |
| `inquiry` | 61 | 42 | 68.9% |
| `service` | 55 | 35 | 63.6% |
| `work` | 48 | 29 | 60.4% |
| `schedule` | 42 | 18 | 42.9% |
| `commerce` | 30 | 21 | 70.0% |
| `complaint` | 25 | 22 | **88.0%** |
| `opinion` | 22 | 22 | **100.0%** |
| `request` | 11 | 6 | 54.5% |
| `refusal` | 8 | 3 | 37.5% |
| `apology` | 5 | 4 | 80.0% |
| `gratitude` | 4 | 2 | 50.0% |
| `greeting` | 2 | 0 | 0.0% |

- `opinion`은 email 22건 전부, `complaint`는 25건 중 22건이 인사·맺음말 없이 본문 발화만 있습니다.

### 2.4 대표 사례

| 상태 | 레코드 | 트랙 · 도메인 · style | 발화 |
| --- | --- | --- | --- |
| none | `g1001_formal_deferential` | generative · inquiry · `formal_deferential` | "이번 주 토요일 저녁에 네 명 예약이 가능한지 문의드립니다." |
| none | `g1145_formal_deferential` | generative · complaint · `formal_deferential` | "유리 제품이 깨진 채로 도착했습니다. 교환을 요청드립니다." |
| none | `m0114` | multiturn · schedule · `formal_deferential` | "다음 주 화요일 오전 열 시에 전화 회의를 진행하겠습니다. …" (대화 4턴 전체에 인사·맺음말 없음) |
| greeting_only | `m0192` | multiturn · gratitude · `formal_deferential` | "선생님, 그동안 가르쳐 주셔서 진심으로 감사드립니다. …" |
| closing_only | `m0123` | multiturn · schedule · `formal_deferential` | "보고서 마감을 금요일 오후로 맞출 수 있을지 문의드립니다. … 공유 부탁드립니다." |
| both | `g0005_formal_deferential` | generative · greeting · `formal_deferential` | "안녕하십니까. 이번에 협업을 맡게 된 담당자입니다. 잘 부탁드립니다." |
| both | `em0003_calm` | emotion_matrix · work · `formal_deferential` | "안녕하십니까. 오늘 오후 다섯 시까지 보고서 초안을 제출해 주십시오. 감사합니다." |

- `none` 204건의 평균 길이는 약 38.8자로, 상황·용건만 적은 짧은 대표 발화가 다수입니다.
- 정중한 이메일 프레임이 자연스러운 격식 6개 말투(233건) 중 **137건(58.8%)**이 둘 다 없습니다. 이 중 122건은 최상위 `style` 기준 단일 레코드(=`validate.py` 경고의 `122 formal-style`과 동일)이고, 나머지 15건은 트랙 C 멀티턴(턴 `style` 기준)입니다.

---

## 3. 반말·`style_shift` 감사

### 3.1 `style_shift` 집계 (트랙 C 1,040대화)

| 구분 | 대화 수 | 비고 |
| --- | ---: | --- |
| `style_shift: true` | **998 (96.0%)** | 전부 턴 `style` 2종 이상(일관) |
| `style_shift: false` | 42 (4.0%) | 29건 단일 스타일 · **13건 턴 `style` 2종 이상** |
| ↳ 파일별 `true/false` | | `conversations_v1` 43/17 · `batch1` 162/8 · `batch2` 163/7 · `batch3` 197/3 · `batch4` 200/0 · `batch5` 193/7 · `rare_v8` 40/0 |

- v1.3.1에서 `casual_*` 턴의 존댓말 종결 345턴을 정리(반말 55 · polite relabel 290)하고 단일 스타일이 된 26개 대화를 `style_shift:false`로 맞춘 결과가 **998/1,040 (96.0%)**입니다.
- **발견 1 — `style_shift:false`인데 턴 `style`이 2종 이상인 대화 13건**: `m0004`(`elder_grandma`↔`teen_casual`) · `m0008`(`taxi_driver`↔`polite_neutral`) · `m0010`(`casual_playful`↔`casual_blunt`) · `m0015`(`casual_playful`/`witty_deadpan`/`casual_friend`) · `m0019` · `m0024`(`historical_scholar`↔`historical_gentle`) · `m0029`(`casual_friend`↔`chat_short`) · `m0031`(`polite_neutral`/`parttime_clerk`/`polite_warm`) · `m0036`(`senior_warm`↔`polite_neutral`) · `m0044` · `m0054`(`elder_grandma`↔`casual_friend`) · `m0057`(`energetic_extrovert`↔`casual_playful`) · `m0059`(`senior_warm`↔`market_merchant`). 화자 A/B가 서로 다른 스타일이지만 "한 화자 안에서 말투가 흔들리는지" 기준으로 `false`로 둔 것으로 보이며, `style_shift` 필드의 정의가 문서마다 엄밀하게 통일돼 있지 않습니다.
- 반대로 `style_shift:true`인데 단일 스타일인 대화는 **0건**입니다.

### 3.2 텍스트 단위 `style` 분포 (13,352 슬롯)

| style | 전체 | 비율 | 트랙 A/B/E/F 단일 레코드 | 트랙 C 턴 | 트랙 D 턴 |
| --- | ---: | ---: | ---: | ---: | ---: |
| `polite_warm` | **1,075** | 8.1% | 291 | **770** | 14 |
| `polite_neutral` | 939 | 7.0% | 289 | 585 | 65 |
| `casual_friend` | 728 | 5.5% | 289 | 422 | 17 |
| `customer_support` | 503 | 3.8% | 253 | 245 | 5 |
| `casual_shy` | 456 | 3.4% | 295 | 157 | 4 |
| `casual_playful` | 447 | 3.3% | 273 | 164 | 10 |
| `casual_blunt` | **307** | 2.3% | 262 | **45** | 0 |
| `formal_soft` | 305 | 2.3% | 265 | 36 | 4 |

(그 외 28종은 3.0% 이하 — 전체 표는 `python3 scripts/stats.py`·`docs/DATA_REFERENCE.md` 참고)

- **발견 2 — 멀티턴에서 `casual_*` 반말 비중이 크게 줄었습니다**: v1.3.1 relabel 290턴이 대부분 `polite_warm`·`polite_neutral`로 간 결과 트랙 C 턴 기준 `polite_warm` 770 vs `casual_blunt` 45입니다. 전체 `polite_warm` 1,075 중 **770(71.6%)이 트랙 C 턴**입니다.
- 트랙 C 1,040대화 중 `casual_friend`/`casual_playful`/`casual_blunt` 턴을 하나라도 포함한 대화는 **353대화(33.9%)**, `casual_shy`까지 포함하면 **415대화(39.9%)**, `polite_warm`/`polite_neutral` 턴을 포함한 대화는 **767대화(73.8%)**입니다.
- 트랙 C 응답자(B) 턴 style 상위: `customer_support` 240 · `polite_warm` 203 · `casual_friend` 145 · `parttime_clerk` 140 · `casual_playful` 110 · `polite_neutral` 87 · `casual_shy` 62 · `senior_warm` 58 · `boss_oldschool` 47 · `casual_blunt` 32.
- 단일 레코드 트랙(A/B/E/F 9,800건)에서는 `polite_warm` 291 vs `casual_blunt` 262로 균형이 잡혀 있어, 편중은 **Track C 멀티턴**에 집중돼 있습니다.
- v1.3.1 정리 이후 `casual_friend`·`casual_playful`·`casual_blunt` 턴의 존댓말 종결은 `validate.py` 규칙 12 기준 **0 errors**입니다(간이 어미 휴리스틱에서도 casual_friend 1건을 제외하면 0건이며, 그 1건은 규칙 12를 통과한 예외적 표현).

---

## 4. v1.4.0 권장 조치 (데이터 대량 자동 치환 금지)

1. **[P1] `email` 인사·맺음말 — 먼저 격식 6말투 137건만 사람 검수로 손보기**: 313건을 일괄 치환하지 않습니다. `formal_deferential`·`formal_soft`·`dry_logical`·`customer_support`·`polite_neutral`·`polite_warm`의 `none` 137건(특히 `native_ko_rare_v8.jsonl` 48건, `everyday_ko_batch3.jsonl` 28건)을 우선 대상으로, 레코드의 `situation`·`intent`에 맞는 1줄 인사(예: "안녕하세요, 담당자님.")와 맺음말(예: "확인 부탁드립니다. 감사합니다.")을 **사람이 직접 검수한 표에 한해** 추가합니다. `complaint`·`opinion`은 이메일 본문 성격이 다르므로 도메인별 문구를 달리합니다.
2. **[P1] `style_shift:false` + 혼합 스타일 13건 정합화**: `style_shift` 정의를 "같은 화자의 말투 변화"로 표준화하는지, "대화 안의 스타일 변화(화자 포함)"로 하는지 먼저 문서로 확정하고, 13건(`m0004`·`m0008`·`m0010`·`m0015`·`m0019`·`m0024`·`m0029`·`m0031`·`m0036`·`m0044`·`m0054`·`m0057`·`m0059`)을 명확한 쪽으로 재라벨하거나 `style_shift` 정의를 주석으로 못 박습니다. `validate.py`에는 "false인데 2종 이상"을 하드 오류로 하지 말고 경고로 추가하는 것을 검토합니다.
3. **[P2] 멀티턴 반말 말투 비중 보강**: Track C에서 `casual_blunt` 45턴 vs `polite_warm` 770턴 편중을 해소하도록, v1.4.0에서 새 멀티턴 샤드를 만들 때 친구·가족·동료 반말 상황(특히 `casual_blunt`·`casual_playful`)을 의도적으로 배분합니다. 기존 1,040대화의 style을 자동으로 되돌리지 않습니다.
4. **[P2] `email` 멀티턴 32대화의 인사·맺음말 정책 명시**: 15건이 `none`인 이메일 대화(`m0114`·`m0177`·`m0254`·`m0286`·`m0289`·`m0323` 등)은 "이메일 스레드의 대표 턴"인지 "이메일 전문"인지 구분이 필요합니다. `dataset_card/README.md`·`validate.py` 주석에 기준을 적고, 전문을 표방하는 대화만 인사·맺음말을 채웁니다.
5. **[P2] 회귀 방지**: v1.3.2 감사 수치를 `eval/QUALITY_AUDIT_v1.3.2.md`에 고정 기준선으로 남겨 두고, v1.4.0의 `release_diff`에서 `email` both/none 건수와 `style_shift` 비율 변화를 함께 비교합니다.

---

## 5. 재현 방법

```bash
# 전체 검증(경고 포함) — email 인사·맺음말 경고는 validate.py 규칙 10d
python3 scripts/validate.py

# 프로파일 없이 같은 수치 확인: 유효성·분포
python3 scripts/stats.py
python3 scripts/eval_placeholders.py --scan-all

# 이 리포트의 email/style 집계는 data/ 39개 JSONL을 직접 읽어
# scripts/validate.py 의 email_channel_status() 와 rec["style"]/turns[].style 로 계산했습니다.
```
