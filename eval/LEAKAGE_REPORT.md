# ko-maltu-db v1.0.0 Train vs Eval Unseen 누수 감사 리포트

- 임계치(threshold): **0.92** (v1.0.0에서 기본값 0.99 → 0.92 하향)
- 임계치 초과 여부: **True**
- SFT 감사 소스: `reconstructed_from_data (sheet sample_line + assigned chosen texts)`

## 1. 범위별 요약

| 범위 | train | eval | 완전 중복 | char 3-gram | char 4-gram | 어절 3-gram | 어절 4-gram | 최고 유사도 | 임계치 이상 쌍 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `sheets` | 80 | 20 | 0 | 83.64% | 75.75% | 42.13% | 33.53% | 0.8512 | 0 |
| `sft` | 8,877 | 1,863 | 0 | 91.97% | 79.62% | 20.04% | 10.44% | 0.9863 | 35 |

## 2. 임계치 이상 쌍 분류 요약

### `sheets` — 임계치 이상 0쌍

임계치 이상으로 플래그된 쌍이 없습니다.

### `sft` — 임계치 이상 35쌍

| 분류 | 쌍 수 | 설명 |
| --- | ---: | --- |
| `parallel_style_variation` | 9 | 동일 상황 병렬 말투 변이 (의도된 설계) — 같은 group_id의 병렬 레코드가 서로 다른 style(시트 스플릿)로 배정되어 train/eval에 나뉜 경우. 같은 상황을 말투만 바꾼 의도된 쌍이다. |
| `punctuation_only_repetition` | 3 | 문장부호만 다른 동일 문장 (템플릿 반복) — 서로 다른 group·트랙이지만 문장부호만 다르고 어절은 같은 문장. 같은 상황 템플릿에서 나온 반복이다. |
| `near_duplicate_template_repetition` | 23 | 미세 어휘·조사 변형 준중복 (상황 템플릿 반복) — 서로 다른 group·트랙에서 같은 상황 템플릿을 조사·어휘만 살짝 바꿔 쓴 준중복 문장. 완전 중복은 아니다. |

## 3. 검토 메모

- 시트 80 vs 20: 임계치 이상 0쌍(최고 0.8512, `cs093` vs `cs016` — 같은 `customer_support` 템플릿). 0.92 미만이지만 char n-gram 겹침은 템플릿 구조 때문이다.
- SFT 재구성: 완전 중복 0건, 임계치 이상 35쌍. 최고 유사도 0.9863 (`g1851_witty_deadpan@cs092` vs `s0158_witty_deadpan@cs051`).
- 분류 결과: **의도된 동일 상황 병렬 말투 변이 9쌍** vs **단순 템플릿·준중복 반복 26쌍**(문장부호만 다른 동일 문장 3 + 미세 어휘·조사 변형 준중복 23).
- 플래그된 쌍은 모두 완전 중복(exact overlap)이 아니다. v1.0.0에서는 문장을 강제로 삭제·왜곡하지 않고 이 리포트로 투명하게 공개하며, 평가 시에는 이 쌍들의 스플릿 분리 여부를 고려한다.

## 4. 임계치 이상 전체 쌍 목록

### `sft` (35쌍)

| # | 유사도 | 분류 | eval (시트) | train (시트) | eval 텍스트 | train 텍스트 |
| ---: | ---: | --- | --- | --- | --- | --- |
| 1 | 0.9863 | `near_duplicate_template_repetition` | `g1851_witty_deadpan@cs092` | `s0158_witty_deadpan@cs051` | 육아휴직 중인 동료가 거리에 출현했습니다. 근황 확인하시겠습니까? | 육아휴직 중인 동료가 거리에 출현했습니다. 근황을 확인하시겠습니까? |
| 2 | 0.9811 | `near_duplicate_template_repetition` | `g1534_casual_friend@cs084` | `s0122_casual_friend@cs005` | 이번 주말에 처가 다녀오면 어때? 오랜만이잖아. | 이번 주말에 처가에 다녀오면 어때? 오랜만이잖아. |
| 3 | 0.9811 | `near_duplicate_template_repetition` | `g1772_developer_slang@cs100` | `s0085_dry_logical@cs013` | 시금치 한 단 단가와 원산지 확인 부탁드립니다. | 시금치 한 단의 단가와 원산지 확인 부탁드립니다. |
| 4 | 0.9730 | `near_duplicate_template_repetition` | `s0029_formal_deferential@cs083` | `g1325_formal_deferential@cs039` | 초안을 잘 보았습니다. 몇 가지 부분만 보완하시면 더 좋겠습니다. | 초안을 잘 살펴보았습니다. 몇 가지 부분만 보완하시면 더 좋겠습니다. |
| 5 | 0.9706 | `punctuation_only_repetition` | `s0117_casual_friend@cs084` | `g0742_casual_friend@cs074` | 택배 대신 받아줘서 진짜 고마워, 다음에 맛있는 거 사 줄게. | 택배 대신 받아줘서 진짜 고마워! 다음에 맛있는 거 사 줄게. |
| 6 | 0.9667 | `punctuation_only_repetition` | `s0079_energetic_extrovert@cs090` | `g1722_casual_playful@cs006` | 안전결제로 거래할 수 있나요?! 안전하게 사고 싶어요!! | 안전결제로 거래할 수 있나요? 안전하게 사고 싶어요! |
| 7 | 0.9647 | `punctuation_only_repetition` | `g1800_casual_shy@cs087` | `s0088_casual_shy@cs008` | 저기… 환불 계좌를 잘못 적은 것 같아서요… 다시 확인해 주실 수 있을까요? | 저기… 환불 계좌를 잘못 적은 것 같아서요, 다시 확인해 주실 수 있을까요?… |
| 8 | 0.9639 | `near_duplicate_template_repetition` | `g1192_empathy_care@cs091` | `s0097_empathy_care@cs050` | 믿고 샀는데 상태가 너무 달라서 실망했어요. 어떻게 처리해 주실 수 있을까요? | 믿고 샀는데 상태가 달라서 실망했어요. 어떻게 처리해 주실 수 있을까요? |
| 9 | 0.9630 | `parallel_style_variation` | `s0136_casual_blunt@cs086` | `s0136_senior_blunt@cs047` | 사전 정산하면 할인되나요? | 사전 정산하면 할인되나? |
| 10 | 0.9583 | `parallel_style_variation` | `p0020_developer_slang@cs100` | `p0020_parttime_clerk@cs077` | 어르신, 여기 앉으세요. 저는 금방 내려요. | 어르신, 여기 앉으세요! 저는 금방 내려요. |
| 11 | 0.9524 | `near_duplicate_template_repetition` | `s0109_formal_deferential@cs083` | `g1081_polite_neutral@cs001` | 배송 희망 시간대를 저녁으로 지정할 수 있는지 문의드립니다. | 배송 시간대를 저녁으로 지정할 수 있는지 문의드립니다. |
| 12 | 0.9508 | `near_duplicate_template_repetition` | `g1185_historical_gentle@cs094` | `s0097_historical_gentle@cs017` | 거의 새것이라 하셨는데 사용감이 심하오. 어찌 된 일이오? | 새것이라 하셨는데 사용감이 심하오. 어찌 된 일이오? |
| 13 | 0.9500 | `near_duplicate_template_repetition` | `s0047_formal_deferential@cs083` | `g0461_formal_deferential@cs003` | 송구하지만 다음 주에 갚는 조건으로 십만 원을 빌려주실 수 있겠습니까? | 송구하지만 다음 주에 갚겠다는 조건으로 십만 원만 빌려주실 수 있겠습니까? |
| 14 | 0.9455 | `near_duplicate_template_repetition` | `g0895_senior_warm@cs089` | `g0891_dialect_gyeongsang@cs026` | 멀리 이사 간다니 아쉽구나. 몸조심하고 잘 지내라. | 멀리 이사 간다니 아쉽다. 몸조심하고 잘 지내라. |
| 15 | 0.9412 | `near_duplicate_template_repetition` | `s0029_witty_deadpan@cs092` | `g1321_witty_deadpan@cs015` | 초안은 읽었습니다. 몇 군데만 고치면 완벽에 가까워집니다. | 초안은 끝까지 읽었습니다. 몇 군데만 고치면 완벽에 가까워집니다. |
| 16 | 0.9412 | `near_duplicate_template_repetition` | `p0033_dialect_gyeongsang@cs097` | `g2403_dialect_jeolla@cs080` | 늦어서 미안하다. 길이 막혔다. | 늦어서 미안하다. 길이 막혔어. |
| 17 | 0.9400 | `parallel_style_variation` | `s0047_senior_warm@cs089` | `s0047_polite_neutral@cs073` | 미안한데 다음 주에 갚을 테니 10만 원만 빌려줄 수 있겠어? 급하게 쓸 데가 좀 생겨서. | 미안한데, 다음 주에 갚을 테니 10만 원만 빌려줄 수 있어요? 급하게 쓸 데가 생겨서요. |
| 18 | 0.9400 | `near_duplicate_template_repetition` | `g1749_customer_support@cs093` | `s0082_dry_logical@cs049` | 제시 가격의 절반으로 거래 가능한지 확인 부탁드립니다. 상태는 거의 새것이라고 들었습니다. | 제시 가격의 50%로 거래 가능한지 확인 부탁드립니다. 상태는 거의 새것이라고 들었습니다. |
| 19 | 0.9388 | `near_duplicate_template_repetition` | `p0051_dialect_gyeongsang@cs097` | `g1642_casual_friend@cs041` | 이번 주 토요일에 생일 파티 하는데 꼭 와라. | 이번 주 토요일에 생일 파티 하는데 꼭 와! |
| 20 | 0.9383 | `near_duplicate_template_repetition` | `g0353_formal_deferential@cs083` | `g0677_formal_deferential@cs039` | 갑작스러운 일이 생겨 오늘 약속을 취소해야 할 것 같습니다. 죄송합니다. | 갑작스러운 사정이 생겨 오늘 약속을 취소해야 할 것 같습니다. 송구합니다. |
| 21 | 0.9375 | `parallel_style_variation` | `p0034_dialect_gyeongsang@cs097` | `p0034_dialect_jeju@cs066` | 미안하다. 내가 떨어뜨렸다. | 미안하우다. 내가 떨어뜨렸수다. |
| 22 | 0.9362 | `near_duplicate_template_repetition` | `g1934_dialect_gyeongsang@cs097` | `p0026_dialect_gyeongsang@cs026` | 새로 이사 왔나? 반갑다. 잘 지내이소. | 어, 새로 이사 왔나? 반갑다. 잘 지내이소. |
| 23 | 0.9333 | `parallel_style_variation` | `s0135_casual_friend@cs084` | `s0135_senior_blunt@cs047` | 해지했는데 또 돈 빠져나갔어. 환불해 줘. | 해지했는데 돈 빠져나갔어. 환불해 줘라. |
| 24 | 0.9315 | `near_duplicate_template_repetition` | `g0326_energetic_extrovert@cs090` | `s0113_energetic_extrovert@cs012` | 토요일 등산 일곱 시에 만나요!! 일찍 출발해서 꼭대기까지 가요!! | 토요일 등산 몇 시에 만나요?! 일찍 출발해서 꼭대기까지 가요!! |
| 25 | 0.9302 | `near_duplicate_template_repetition` | `s0076_witty_deadpan@cs092` | `g1285_witty_deadpan@cs015` | 이 상자가 부산 바다 구경하러 갑니다. 며칠 만에 도착하는지 알려 주시겠어요? | 이 상자가 부산 바다 구경하러 가네요. 며칠 만에 도착하는지 알려 주시겠어요? |
| 26 | 0.9302 | `parallel_style_variation` | `p0053_dialect_gyeongsang@cs097` | `p0053_dialect_jeju@cs066` | 오늘 저녁 일곱 시에 네 명 예약되나? | 오늘 저녁 일곱 시에 네 명 예약되수꽈? |
| 27 | 0.9286 | `near_duplicate_template_repetition` | `s0016_polite_neutral@cs081` | `g1852_customer_support@cs052` | 안녕하세요, 오랜만이에요. 그동안 잘 지내셨어요? | 안녕하세요, 오랜만에 뵙네요. 그동안 잘 지내셨어요? |
| 28 | 0.9286 | `parallel_style_variation` | `p0023_dialect_gyeongsang@cs097` | `p0023_dialect_jeju@cs066` | 내일 쉬는 날이다! 아이고 좋다. 늦잠 자야겠다. | 내일 쉬는 날이우다! 아이고 좋수다. 늦잠 자겠수다. |
| 29 | 0.9286 | `near_duplicate_template_repetition` | `p0059_dialect_gyeongsang@cs097` | `g1892_elder_grandpa@cs056` | 어, 오랜만이다. 이쪽으로 다니고 있나? 반갑다. | 어, 오랜만이다. 이쪽으로 다니고 있었나? 반갑구먼. |
| 30 | 0.9268 | `near_duplicate_template_repetition` | `s0065_historical_gentle@cs094` | `g1041_historical_gentle@cs053` | 체크인을 조금 일찍 할 수 있겠소? | 체크인 시간을 조금 일찍 할 수 있겠소? |
| 31 | 0.9231 | `near_duplicate_template_repetition` | `s0123_casual_friend@cs084` | `g1619_market_merchant@cs021` | 다음 달 동창 모임 언제가 좋을까? 둘째 주 토요일 어때? | 다음 달 동창 모임 언제가 좋아요? 둘째 주 토요일 어때요? |
| 32 | 0.9231 | `parallel_style_variation` | `p0075_dialect_gyeongsang@cs097` | `p0075_dialect_jeju@cs030` | 미안하다. 일하느라 답장이 늦었다. | 미안수다. 일하느라 답장이 늦었수다. |
| 33 | 0.9231 | `near_duplicate_template_repetition` | `g1837_polite_neutral@cs081` | `g1801_polite_neutral@cs001` | 안녕하세요, 오늘도 일찍 오셨네요. | 안녕하세요, 오늘도 일찍 나오시네요. |
| 34 | 0.9231 | `near_duplicate_template_repetition` | `g0098_historical_gentle@cs094` | `p0040_historical_scholar@cs068` | 점심은 무엇을 먹겠소? 나는 국밥이 땡기는구려. | 저녁은 무엇을 먹겠소? 나는 국밥이 땡기는구려. |
| 35 | 0.9206 | `parallel_style_variation` | `p0006_dialect_gyeongsang@cs097` | `p0006_dialect_gangwon@cs029` | 미안하다. 내가 깜빡하고 시간을 놓쳤다. 많이 기다렸나? | 미안하우. 내가 깜빡하고 시간을 놓쳤어요. 많이 기다렸나? |

## WARNINGS

- sft: max_similarity 0.9863 > threshold 0.92 (35 flagged pair(s))
