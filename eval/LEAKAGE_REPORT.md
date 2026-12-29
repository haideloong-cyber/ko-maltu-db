# ko-maltu-db v1.6.0 Train vs Eval Unseen 누수 감사 리포트

- 임계치(threshold): **0.92** (기본값 0.99 → 0.92 하향, v1.0.0)
- 임계치 초과 여부: **True**
- SFT 감사 소스: `reconstructed_from_data (sheet sample_line + assigned chosen texts)`

## 1. 범위별 요약

| 범위 | train | eval | 완전 중복 | char 3-gram | char 4-gram | 어절 3-gram | 어절 4-gram | 최고 유사도 | 임계치 이상 쌍 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `sheets` | 80 | 20 | 0 | 83.64% | 75.75% | 42.13% | 33.53% | 0.8512 | 0 |
| `sft` | 8,882 | 1,858 | 0 | 92.22% | 80.48% | 22.31% | 12.03% | 0.9630 | 7 |

## 2. 임계치 이상 쌍 분류 요약

### `sheets` — 임계치 이상 0쌍

임계치 이상으로 플래그된 쌍이 없습니다.

### `sft` — 임계치 이상 7쌍

| 분류 | 쌍 수 | 설명 |
| --- | ---: | --- |
| `parallel_style_variation` | 7 | 동일 상황 병렬 말투 변이 (의도된 설계) — 같은 group_id의 병렬 레코드가 서로 다른 style(시트 스플릿)로 배정되어 train/eval에 나뉜 경우. 같은 상황을 말투만 바꾼 의도된 쌍이다. |
| `punctuation_only_repetition` | 0 | 문장부호만 다른 동일 문장 (템플릿 반복) — 서로 다른 group·트랙이지만 문장부호만 다르고 어절은 같은 문장. 같은 상황 템플릿에서 나온 반복이다. |
| `near_duplicate_template_repetition` | 0 | 미세 어휘·조사 변형 준중복 (상황 템플릿 반복) — 서로 다른 group·트랙에서 같은 상황 템플릿을 조사·어휘만 살짝 바꿔 쓴 준중복 문장. 완전 중복은 아니다. |

## 3. 검토 메모

- 시트 80 vs 20: 임계치 이상 0쌍(최고 0.8512, `cs093` vs `cs016` — 같은 `customer_support` 템플릿). 0.92 미만이지만 char n-gram 겹침은 템플릿 구조 때문이다.
- SFT 재구성: 완전 중복 0건, 임계치 이상 7쌍. 최고 유사도 0.9630 (`s0136_casual_blunt@cs086` vs `s0136_senior_blunt@cs047`).
- 분류 결과: **의도된 동일 상황 병렬 말투 변이 7쌍** vs **단순 템플릿·준중복 반복 0쌍**(문장부호만 다른 동일 문장 0 + 미세 어휘·조사 변형 준중복 0).
- 플래그된 쌍은 모두 완전 중복(exact overlap)이 아니다. 의도된 동일 상황 병렬 말투 변이는 그대로 공개하고, v1.4.2에서 다른 트랙의 템플릿 준중복 23쌍(문장부호만 다른 동일 문장 3 + 미세 어휘·조사 변형 준중복 20)은 어휘 변주가 아니라 실제 상황 디테일이 담긴 다른 표현으로 재작성해 임계치 0.92 아래로 낮췄다(이전 30쌍 → 7쌍). 평가 시에는 남은 병렬 변이 쌍의 스플릿 분리 여부를 고려한다.
- v1.5.1 역할 반전 수정(978건 text 교정, Track C participants 3건) 이후에도 같은 7쌍(최고 0.9630)·0.95 2쌍·0.90 18쌍을 유지한다(신규 임계치 이상 쌍 0). 재작성 과정에서 새로 생긴 0.90 이상 근접 쌍은 표현을 다양화해 다시 0.90 미만으로 낮췄다. v1.5.2 잔여 역할 반전·질문 이탈 95건 교정 이후에도 같은 7쌍(최고 0.9630)을 유지했고, v1.5.3 Cycle 2 감사(avoid_examples 중복 268건 청소·Track D/E/F 정밀 감사·rewrite 저겹침 이탈 42건 교정·Track E 3건·Track D 2대화·Track F 5건) 이후에도 같은 7쌍(최고 0.9630)·0.95 2쌍·0.90 18쌍(신규 0)이며, SFT char3/char4/word3/word4 containment는 92.15/80.27/21.92/11.84%였다. v1.5.4 Cycle 3 감사(경험 주체·역할 반전 rewrite 11·generative 44·Track F 1건 교정, p0026 base_text 18건, Track C 2대화, avoid 머리말 분산 2,448건·저품질 10건 교체) 이후에도 같은 7쌍(최고 0.9630)·0.95 2쌍·0.90 18쌍(신규 0)이며, SFT char3/char4/word3/word4 containment는 92.20/80.35/22.04/11.91%였다. v1.5.5 Cycle 4 감사(생성형 응대자 화법 150건 교정·avoid_examples 반복 가족 452건 교체·'주말' 시작 785건 변주·Track C 2대화 턴 시작어 분산·human g3943 1건 교정) 이후에도 같은 7쌍(최고 0.9630)·0.95 2쌍·0.90 18쌍(신규 0)이며, SFT char3/char4/word3/word4 containment는 92.22/80.45/22.26/11.99%였다. v1.5.6 Cycle 5 감사(직업 페르소나 템플릿 누수 45건 교정 · avoid_examples 0.9+ 근접쌍 189건 교체·첫 어절/첫 글자 2,295건 분산 · human p0120 1건 교정) 이후에도 같은 7쌍(최고 0.9630)·0.95 2쌍·0.90 18쌍(신규 0)이며, SFT char3/char4/word3/word4 containment는 92.22/80.48/22.31/12.03%였다. v1.5.7 Cycle 6 감사(avoid_examples 0.9+ 근접쌍 63건 교체 · 선두 어절 다음/해당/배달 변주 · 첫 글자 이/아/오 분산(자연 변주+담화 표지)·DPO hard-negative 의미군 호환 슬롯화·첫 글자 분산 — text 교정 0) 이후에도 같은 7쌍(최고 0.9630)·0.95 2쌍·0.90 18쌍(신규 0)이며, SFT char3/char4/word3/word4 containment는 92.22/80.48/22.31/12.03%였다. v1.5.8 Cycle 7 감사(avoid_examples 0.9+ 근접쌍 23건 교체·14자 끝말 재분산 1,453항목·DPO corruptor 첫 글자 분산 — text 교정 0) 이후에도 같은 7쌍(최고 0.9630)·0.95 2쌍·0.90 18쌍(신규 0)이며, SFT char3/char4/word3/word4 containment는 92.22/80.48/22.31/12.03%였다. v1.5.9 Cycle 8 감사(avoid_examples 14자 끝말 캡 50→40 여유 확보·선두 어절/첫 글자 변주 — text 교정 0) 이후에도 같은 7쌍(최고 0.9630)·0.95 2쌍·0.90 18쌍(신규 0)이며, SFT char3/char4/word3/word4 containment는 92.22/80.48/22.31/12.03%였다. v1.6.0 Cycle 9 감사(avoid_examples 무거운 선두·첫 글자 변주 2,389항목 · taboo_word 상황 인지 fallback 확대(장면 4/5·문장 확장) · DPO rejected 첫 글자/첫 어절 분산 — text 교정 0) 이후에도 같은 7쌍(최고 0.9630)·0.95 2쌍·0.90 18쌍(신규 0)이며, SFT char3/char4/word3/word4 containment는 92.22/80.48/22.31/12.03%다.

## 4. 임계치 이상 전체 쌍 목록

### `sft` (7쌍)

| # | 유사도 | 분류 | eval (시트) | train (시트) | eval 텍스트 | train 텍스트 |
| ---: | ---: | --- | --- | --- | --- | --- |
| 1 | 0.9630 | `parallel_style_variation` | `s0136_casual_blunt@cs086` | `s0136_senior_blunt@cs047` | 사전 정산하면 할인되나요? | 사전 정산하면 할인되나? |
| 2 | 0.9583 | `parallel_style_variation` | `p0020_developer_slang@cs100` | `p0020_parttime_clerk@cs077` | 어르신, 여기 앉으세요. 저는 금방 내려요. | 어르신, 여기 앉으세요! 저는 금방 내려요. |
| 3 | 0.9400 | `parallel_style_variation` | `s0047_senior_warm@cs089` | `s0047_polite_neutral@cs073` | 미안한데 다음 주에 갚을 테니 10만 원만 빌려줄 수 있겠어? 급하게 쓸 데가 좀 생겨서. | 미안한데, 다음 주에 갚을 테니 10만 원만 빌려줄 수 있어요? 급하게 쓸 데가 생겨서요. |
| 4 | 0.9333 | `parallel_style_variation` | `s0135_casual_friend@cs084` | `s0135_senior_blunt@cs047` | 해지했는데 또 돈 빠져나갔어. 환불해 줘. | 해지했는데 돈 빠져나갔어. 환불해 줘라. |
| 5 | 0.9302 | `parallel_style_variation` | `p0053_dialect_gyeongsang@cs097` | `p0053_dialect_jeju@cs066` | 오늘 저녁 일곱 시에 네 명 예약되나? | 오늘 저녁 일곱 시에 네 명 예약되수꽈? |
| 6 | 0.9286 | `parallel_style_variation` | `p0023_dialect_gyeongsang@cs097` | `p0023_dialect_jeju@cs066` | 내일 쉬는 날이다! 아이고 좋다. 늦잠 자야겠다. | 내일 쉬는 날이우다! 아이고 좋수다. 늦잠 자겠수다. |
| 7 | 0.9206 | `parallel_style_variation` | `p0006_dialect_gyeongsang@cs097` | `p0006_dialect_gangwon@cs029` | 미안하다. 내가 깜빡하고 시간을 놓쳤다. 많이 기다렸나? | 미안하우. 내가 깜빡하고 시간을 놓쳤어요. 많이 기다렸나? |

## WARNINGS

- sft: max_similarity 0.9630 > threshold 0.92 (7 flagged pair(s))
