# ko-maltu-db 릴리즈 diff — v1.0.1 → v1.1.0

- 비교 기준: `git ref v1.0.1`
- 현재 데이터: `data`

## 1. 전체·트랙별 레코드 증감

| 항목 | 이전 | 현재 | 증감 |
| --- | ---: | ---: | ---: |
| **전체 레코드** | 10,640 | 10,866 | +226 |
| Track A · rewrite (리라이트) | 5,000 | 5,000 | 0 |
| Track B · generative (생성형) | 4,600 | 4,600 | 0 |
| Track C · multiturn (대화) | 1,040 | 1,040 | 0 |
| Track C · 멀티턴 턴 | 3,312 | 3,312 | 0 |
| Track D · long_horizon (긴 호흡 대화) | 0 | 26 | +26 |
| Track D · 긴 호흡 턴 | 0 | 240 | +240 |
| Track E · emotion_matrix (감정 변주) | 0 | 100 | +100 |
| Track F · adversarial (거친 입력 방어) | 0 | 100 | +100 |
| 상황(group_id) 수 | 299 | 299 | 0 |
| 말투(style) 수 | 36 | 36 | 0 |
| 3트랙 데이터 파일 수 | 36 | 39 | +3 |
| 캐릭터 시트 수 | 100 | 100 | 0 |

## 2. 분포 변화 (style / tension / emotion / provenance)

### style 분포 (레코드 + 멀티턴 턴)

- 변경된 항목 32종 (동일 4종)

| 값 | 이전 | 현재 | 증감 |
| --- | ---: | ---: | ---: |
| `casual_friend` | 879 | 905 | +26 |
| `polite_warm` | 864 | 882 | +18 |
| `polite_neutral` | 772 | 843 | +71 |
| `customer_support` | 488 | 503 | +15 |
| `casual_playful` | 478 | 498 | +20 |
| `casual_shy` | 447 | 456 | +9 |
| `casual_blunt` | 367 | 369 | +2 |
| `empathy_care` | 345 | 360 | +15 |
| `senior_warm` | 333 | 348 | +15 |
| `energetic_extrovert` | 331 | 346 | +15 |
| `formal_deferential` | 327 | 341 | +14 |
| `boss_oldschool` | 318 | 333 | +15 |
| `chat_short` | 309 | 327 | +18 |
| `elder_grandma` | 308 | 322 | +14 |
| `teen_casual` | 302 | 315 | +13 |
| `market_merchant` | 300 | 305 | +5 |
| `formal_soft` | 295 | 304 | +9 |
| `developer_slang` | 291 | 306 | +15 |
| `dialect_gyeongsang` | 294 | 303 | +9 |
| `historical_gentle` | 291 | 306 | +15 |
| `witty_deadpan` | 296 | 301 | +5 |
| `dialect_chungcheong` | 296 | 300 | +4 |
| `dialect_jeolla` | 293 | 302 | +9 |
| `dialect_jeju` | 291 | 301 | +10 |
| `dialect_gangwon` | 292 | 296 | +4 |
| `dry_logical` | 279 | 299 | +20 |
| `senior_blunt` | 279 | 289 | +10 |
| `elder_grandpa` | 270 | 279 | +9 |
| `taxi_driver` | 261 | 270 | +9 |
| `robot_concise` | 257 | 271 | +14 |
| `historical_king` | 256 | 265 | +9 |
| `historical_scholar` | 258 | 262 | +4 |

### tension 분포 (생성형 + 멀티턴 턴)

- 변경된 항목 4종 (동일 0종)

| 값 | 이전 | 현재 | 증감 |
| --- | ---: | ---: | ---: |
| `low` | 4,677 | 4,787 | +110 |
| `mid` | 2,425 | 2,520 | +95 |
| `high` | 600 | 646 | +46 |
| `explosive` | 210 | 199 | -11 |

### emotion 분포 (레코드 + 멀티턴 턴)

- 변경된 항목 96종 (동일 237종)

| 값 | 이전 | 현재 | 증감 |
| --- | ---: | ---: | ---: |
| `조심스러움` | 819 | 823 | +4 |
| `정중함` | 430 | 431 | +1 |
| `고마움` | 377 | 378 | +1 |
| `설렘` | 334 | 336 | +2 |
| `걱정` | 239 | 259 | +20 |
| `공감` | 244 | 245 | +1 |
| `감사` | 204 | 210 | +6 |
| `기대` | 185 | 186 | +1 |
| `안내` | 173 | 177 | +4 |
| `위로` | 164 | 167 | +3 |
| `언짢음` | 165 | 162 | -3 |
| `화남` | 156 | 150 | -6 |
| `죄송함` | 111 | 122 | +11 |
| `확인` | 95 | 99 | +4 |
| `황당함` | 97 | 93 | -4 |
| `격려` | 91 | 95 | +4 |
| `난처함` | 85 | 86 | +1 |
| `짜증` | 84 | 83 | -1 |
| `기쁨` | 70 | 76 | +6 |
| `당황` | 63 | 74 | +11 |
| `고민` | 64 | 65 | +1 |
| `다짐` | 56 | 64 | +8 |
| `답답함` | 60 | 59 | -1 |
| `안도` | 47 | 62 | +15 |
| `조언` | 35 | 38 | +3 |
| `응원` | 34 | 35 | +1 |
| `지침` | 31 | 33 | +2 |
| `감탄` | 30 | 31 | +1 |
| `서운함` | 29 | 31 | +2 |
| `놀람` | 24 | 28 | +4 |
| `뿌듯함` | 20 | 23 | +3 |
| `다정` | 17 | 22 | +5 |
| `의욕` | 16 | 18 | +2 |
| `긴장` | 13 | 19 | +6 |
| `궁금` | 13 | 14 | +1 |
| `설명` | 10 | 16 | +6 |
| `칭찬` | 10 | 13 | +3 |
| `보고` | 10 | 12 | +2 |
| `결정` | 10 | 11 | +1 |
| `angry` | 0 | 20 | +20 |
| `calm` | 0 | 20 | +20 |
| `cynical` | 0 | 20 | +20 |
| `playful` | 0 | 20 | +20 |
| `urgent` | 0 | 20 | +20 |
| `지시` | 8 | 10 | +2 |
| `분노` | 8 | 9 | +1 |
| `대안` | 7 | 9 | +2 |
| `권유` | 7 | 8 | +1 |
| `뿌듯` | 3 | 11 | +8 |
| `웃음` | 5 | 8 | +3 |
| `마무리` | 3 | 7 | +4 |
| `불안` | 1 | 8 | +7 |
| `슬픔` | 3 | 4 | +1 |
| `자신감` | 2 | 5 | +3 |
| `조심` | 0 | 7 | +7 |
| `점검` | 0 | 6 | +6 |
| `지적` | 2 | 4 | +2 |
| `한숨` | 2 | 4 | +2 |
| `호기심` | 2 | 4 | +2 |
| `다급` | 0 | 5 | +5 |
| `좌절` | 2 | 3 | +1 |
| `집중` | 1 | 4 | +3 |
| `해결` | 2 | 3 | +1 |
| `분석` | 0 | 4 | +4 |
| `의문` | 0 | 4 | +4 |
| `차분` | 0 | 4 | +4 |
| `괜찮음` | 1 | 2 | +1 |
| `난감` | 0 | 3 | +3 |
| `당황·죄송함` | 0 | 3 | +3 |
| `안심` | 1 | 2 | +1 |
| `죄송` | 1 | 2 | +1 |
| `다독임` | 0 | 2 | +2 |
| `투정` | 0 | 2 | +2 |
| `기억` | 0 | 1 | +1 |
| `달램` | 0 | 1 | +1 |
| `답답` | 0 | 1 | +1 |
| `대응` | 0 | 1 | +1 |
| `독촉` | 0 | 1 | +1 |
| `미안` | 0 | 1 | +1 |
| `생각` | 0 | 1 | +1 |
| `설득` | 0 | 1 | +1 |
| `성취` | 0 | 1 | +1 |
| `심각` | 0 | 1 | +1 |
| `완료` | 0 | 1 | +1 |
| `응대` | 0 | 1 | +1 |
| `의아` | 0 | 1 | +1 |
| `일정` | 0 | 1 | +1 |
| `졸림` | 0 | 1 | +1 |
| `즐거움` | 0 | 1 | +1 |
| `지루함` | 0 | 1 | +1 |
| `체념` | 0 | 1 | +1 |
| `침착` | 0 | 1 | +1 |
| `호통` | 0 | 1 | +1 |
| `화이팅` | 0 | 1 | +1 |
| `확인 요청` | 0 | 1 | +1 |
| `힘냄` | 0 | 1 | +1 |

### provenance 분포 (레코드)

- 변경된 항목 1종 (동일 0종)

| 값 | 이전 | 현재 | 증감 |
| --- | ---: | ---: | ---: |
| `synthetic_edited` | 10,640 | 10,866 | +226 |

## 3. 파일 변경 (`SHA256SUMS`)

- 이전 38개 → 현재 41개 · 추가 **3** · 삭제 **0** · 변경 **29** · 동일 **9**

### 추가된 파일

- `data/adversarial/noise_oof_defense_v11.jsonl`
- `data/emotion_matrix/emotion_matrix_v11.jsonl`
- `data/multiturn/long_horizon_v11.jsonl`

### 변경된 파일

- `data/generative/in_character_refusal_v9.jsonl`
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
- `data/generative/placeholder_josa_v9.jsonl`
- `data/generative/short_reactions_v9.jsonl`
- `data/multiturn/conversations_batch1.jsonl`
- `data/multiturn/conversations_batch2.jsonl`
- `data/multiturn/conversations_batch3.jsonl`
- `data/multiturn/conversations_batch5.jsonl`
- `data/multiturn/conversations_rare_v8.jsonl`
- `data/personas/archetypes_v1.jsonl`
- `data/personas/characters_and_dialects_v1.jsonl`
- `data/personas/characters_and_dialects_v3.jsonl`
- `data/personas/characters_and_dialects_v4.jsonl`
- `data/personas/characters_and_dialects_v5.jsonl`
- `data/seed/everyday_ko_balance_v3.jsonl`
- `data/seed/everyday_ko_batch1.jsonl`
- `data/seed/everyday_ko_batch2.jsonl`
- `data/seed/everyday_ko_batch3.jsonl`
- `data/seed/everyday_ko_batch4.jsonl`
- `data/seed/everyday_ko_batch5.jsonl`
