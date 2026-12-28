# 인간 검수용 빠른 골든 시트 — 핵심 말투 10종 × 3건 = 30건 (v1.3.2)

이 파일은 **읽기용 미리보기**입니다. 실제 검수·승인은 같은 내용의 CSV
`eval/human_golden_quick30.csv`를 표 계산 프로그램에서 열어
`edited_text`(필요 시)와 `approved`(승인 시 TRUE)를 채운 뒤
`scripts/apply_human_golden.py --input eval/human_golden_quick30.csv`로 반영하세요.

- 원본: `eval/human_golden_candidates_styles_108.csv`(36개 말투 × 3건 = 108건)에서 실전 핵심 10종 × 3건만 결정적으로 추출했습니다.
- 현재 모든 행은 `current_provenance: synthetic_edited`이며 **`approved`는 전부 빈칸(0/30 승인)**입니다. 사람이 실제로 검수·승인한 행만 `human`으로 바뀝니다.
- 말투별 구성은 원본과 동일하게 rewrite 1건 + generative 2건입니다. `avoid_examples`는 피해야 할 표현(negative anchor)입니다.
- 절차·주의 사항은 `eval/HUMAN_GOLDEN_GUIDE.md`를 참고하세요. 재생성·검증은 `python3 scripts/build_human_golden_quick30.py --check`.

## 선정 말투 10종

| 순서 | style | 설명 | 건수 |
| ---: | --- | --- | ---: |
| 1 | `polite_warm` | 따뜻한 존댓말 — 일상 부탁·문의·감사 | 3 |
| 2 | `polite_neutral` | 중립 존댓말 — 무난한 안내·사과·초대 | 3 |
| 3 | `formal_soft` | 부드러운 격식체 — 거래처·업무 이메일 | 3 |
| 4 | `casual_friend` | 친구 반말 — 가까운 사이 일상 대화 | 3 |
| 5 | `casual_playful` | 장난스러운 반말 — 농담·리액션·친구 대화 | 3 |
| 6 | `casual_blunt` | 툭툭 던지는 반말 — 짧고 단호한 대화 | 3 |
| 7 | `senior_blunt` | 선배·어르신 퉁명조 — 잔소리·직설 | 3 |
| 8 | `customer_support` | 고객 응대 — 상담원·업체 안내 | 3 |
| 9 | `empathy_care` | 공감·위로 — 걱정·경청·격려 | 3 |
| 10 | `chat_short` | 메신저 초단문 — 짧은 주고받기 | 3 |

## 빠른 승인 체크표 (30건)

| # | record_id | style | track | channel | domain | 상황 | 판정 (approved) | 수정 대사 (edited_text) |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `s0127_polite_warm` | `polite_warm` | rewrite | email | service | 등록한 온라인 강의를 취소하고 환불받을 수 있는지 학원에 문의하는 상황 |  |  |
| 2 | `g0455_polite_warm` | `polite_warm` | generative | spoken | request | 동료에게 발표 자료를 한번 봐 달라고 부탁하는 상황 |  |  |
| 3 | `g0193_polite_warm` | `polite_warm` | generative | chat | commerce | 거래처에 입금을 마쳤다고 알리고 확인을 부탁하는 상황 |  |  |
| 4 | `s0138_polite_neutral` | `polite_neutral` | rewrite | email | inquiry | 회사 단체 체험 프로그램 예약이 가능한지 농장에 문의하는 상황 |  |  |
| 5 | `g0178_polite_neutral` | `polite_neutral` | generative | chat | social | 다음 주 토요일 집들이에 지인을 초대하는 상황 |  |  |
| 6 | `g0685_polite_neutral` | `polite_neutral` | generative | spoken | apology | 농담이 상대를 불편하게 해 사과하는 상황 |  |  |
| 7 | `s0161_formal_soft` | `formal_soft` | rewrite | spoken | gratitude | 아이를 잠깐 봐 준 이웃에게 감사를 전하는 상황 |  |  |
| 8 | `g0388_formal_soft` | `formal_soft` | generative | email | schedule | 거래처에 납품 기한을 다시 확인하는 상황 |  |  |
| 9 | `g4216_formal_soft` | `formal_soft` | generative | chat | work | 자료 확인이 더 필요한 상황 |  |  |
| 10 | `s0138_casual_friend` | `casual_friend` | rewrite | email | inquiry | 회사 단체 체험 프로그램 예약이 가능한지 농장에 문의하는 상황 |  |  |
| 11 | `g4493_casual_friend` | `casual_friend` | generative | chat | refusal | 친구가 다른 친구의 비밀을 캐묻는 상황 |  |  |
| 12 | `g4221_casual_friend` | `casual_friend` | generative | spoken | social | 친구가 장난을 계속 친 상황 |  |  |
| 13 | `s0138_casual_playful` | `casual_playful` | rewrite | email | inquiry | 회사 단체 체험 프로그램 예약이 가능한지 농장에 문의하는 상황 |  |  |
| 14 | `g0678_casual_playful` | `casual_playful` | generative | chat | apology | 갑자기 일이 생겨 약속을 취소하고 사과하는 상황 |  |  |
| 15 | `g4378_casual_playful` | `casual_playful` | generative | spoken | daily | 먼 길을 걸어야 하는 상황 (치환자 조사 규칙: {place}으로/로 → 받침 있으면 '으로'(단, ㄹ 받침은 '로' — 예: 서울로, 칼로), 없으면 '로' / {player}은/는 → 받침 있으면 '은', 없으면 '는') |  |  |
| 16 | `s0127_casual_blunt` | `casual_blunt` | rewrite | email | service | 등록한 온라인 강의를 취소하고 환불받을 수 있는지 학원에 문의하는 상황 |  |  |
| 17 | `g3931_casual_blunt` | `casual_blunt` | generative | chat | commerce | 카드 포인트 적립이 됐는지 문의하는 상황 |  |  |
| 18 | `g4380_casual_blunt` | `casual_blunt` | generative | spoken | request | 골드가 부족해 멈춘 상황 (치환자 조사 규칙: {gold}이/가 → 받침 있으면 '이', 없으면 '가') |  |  |
| 19 | `s0127_senior_blunt` | `senior_blunt` | rewrite | email | service | 등록한 온라인 강의를 취소하고 환불받을 수 있는지 학원에 문의하는 상황 |  |  |
| 20 | `g1384_senior_blunt` | `senior_blunt` | generative | chat | opinion | 팀 업무 방식을 개선하자는 의견을 제시하는 상황 |  |  |
| 21 | `g4511_senior_blunt` | `senior_blunt` | generative | spoken | refusal | 후배가 갑자기 역할을 내려놓으라고 하는 상황 |  |  |
| 22 | `s0083_customer_support` | `customer_support` | rewrite | spoken | commerce | 가전제품을 사면서 무이자 할부가 되는지 묻는 상황 |  |  |
| 23 | `g4169_customer_support` | `customer_support` | generative | chat | social | 다음 주 동창 모임 날짜와 장소를 단톡방에 알리는 상황 |  |  |
| 24 | `g4193_customer_support` | `customer_support` | generative | email | work | 동료가 만든 회의 자료를 검토하고 의견을 이메일로 전하는 상황 |  |  |
| 25 | `s0138_empathy_care` | `empathy_care` | rewrite | email | inquiry | 회사 단체 체험 프로그램 예약이 가능한지 농장에 문의하는 상황 |  |  |
| 26 | `g2822_empathy_care` | `empathy_care` | generative | spoken | daily | 주말에 다녀온 카페를 친구에게 추천하는 상황 |  |  |
| 27 | `g0078_empathy_care` | `empathy_care` | generative | chat | comfort | 힘든 일을 겪은 친구의 이야기를 들어 주는 상황 |  |  |
| 28 | `s0138_chat_short` | `chat_short` | rewrite | email | inquiry | 회사 단체 체험 프로그램 예약이 가능한지 농장에 문의하는 상황 |  |  |
| 29 | `g2277_chat_short` | `chat_short` | generative | chat | refusal | 이웃이 반려동물을 며칠 돌봐 달라고 해서 거절하는 상황 |  |  |
| 30 | `g4243_chat_short` | `chat_short` | generative | spoken | request | 통화 중 다른 전화가 온 상황 |  |  |

## `polite_warm` (3건) — 따뜻한 존댓말 — 일상 부탁·문의·감사

### 1. `s0127_polite_warm` — rewrite · email · service / 온라인 강의 환불 문의

- 출처: `data/seed/everyday_ko_batch3.jsonl`
- 관계: 학원 상담팀 · 감정: 다정함
- 상황: 등록한 온라인 강의를 취소하고 환불받을 수 있는지 학원에 문의하는 상황
- 원문(`base_text`): 신청한 온라인 강의를 환불받을 수 있을까요?
- 현재 대사(`current_text`): **안녕하세요, 사정이 생겨서요. 신청한 온라인 강의를 환불받을 수 있는지 궁금해서 연락드렸어요.**
- 피해야 할 표현: `안녕하세요, 사정이 생겨서요. 신청한 온라인 강의를 환불받는 것이 가능한지 궁금해서 연락드렸어요.` / `등록한 온라인 강의를 취소하고 환불받을 수 있는지 학원에 문의하는 상황에 의해 발생한 문의로 이해하고 있습니다. 추가 확인이 필요합니다.`
- 승인 칸: `approved`=[ ] · `edited_text`= · `reviewer`= · `review_notes`=

### 2. `g0455_polite_warm` — generative · spoken · request / 발표 자료 검토 부탁

- 출처: `data/generative/native_ko_batch1.jsonl`
- 관계: 동료 · 감정: 조심스러움
- 상황: 동료에게 발표 자료를 한번 봐 달라고 부탁하는 상황
- 현재 대사(`current_text`): **시간 되실 때 제 발표 자료 한번 봐 주실 수 있을까요? 도움이 필요해요.**
- 피해야 할 표현: `본 연락은 피드백 요청하기 위해 드리는 것입니다. 요청 사항을 확인해 주시기 바랍니다.` / `현재의 감정은 조심스러움입니다. 검토 후 회신해 주시기 바랍니다.`
- 승인 칸: `approved`=[ ] · `edited_text`= · `reviewer`= · `review_notes`=

### 3. `g0193_polite_warm` — generative · chat · commerce / 계좌 이체 확인

- 출처: `data/generative/native_ko_v1.jsonl`
- 관계: 거래처 · 감정: 정중함
- 상황: 거래처에 입금을 마쳤다고 알리고 확인을 부탁하는 상황
- 현재 대사(`current_text`): **방금 입금드렸어요. 확인해 보시고 문제 있으면 말씀해 주세요.**
- 피해야 할 표현: `방금 입금드렸어요. 확인을 진행해 보시고 문제 있으면 말씀해 주세요.`
- 승인 칸: `approved`=[ ] · `edited_text`= · `reviewer`= · `review_notes`=

## `polite_neutral` (3건) — 중립 존댓말 — 무난한 안내·사과·초대

### 1. `s0138_polite_neutral` — rewrite · email · inquiry / 단체 체험 프로그램 문의

- 출처: `data/seed/everyday_ko_batch3.jsonl`
- 관계: 체험 농장 담당자 · 감정: 설렘
- 상황: 회사 단체 체험 프로그램 예약이 가능한지 농장에 문의하는 상황
- 원문(`base_text`): 다음 달에 회사 단체로 체험 프로그램을 예약할 수 있을까요?
- 현재 대사(`current_text`): **안녕하세요, 다음 달에 회사 단체로 체험 프로그램을 예약할 수 있을까요?**
- 피해야 할 표현: `다음 달에 회사 단체로 체험 프로그램을 예약하는 것이 가능할까요?` / `안녕하세요, 다음 달에 회사 단체로 체험 프로그램을 예약하는 것이 가능할까요?`
- 승인 칸: `approved`=[ ] · `edited_text`= · `reviewer`= · `review_notes`=

### 2. `g0178_polite_neutral` — generative · chat · social / 집들이 초대

- 출처: `data/generative/native_ko_v1.jsonl`
- 관계: 지인 · 감정: 반가움
- 상황: 다음 주 토요일 집들이에 지인을 초대하는 상황
- 현재 대사(`current_text`): **다음 주 토요일에 집들이 하는데요, 시간 되시면 놀러 오세요.**
- 피해야 할 표현: `다음 주 토요일에 집들이를 개최하오니 초대드립니다.`
- 승인 칸: `approved`=[ ] · `edited_text`= · `reviewer`= · `review_notes`=

### 3. `g0685_polite_neutral` — generative · spoken · apology / 농담 오해 사과

- 출처: `data/generative/native_ko_batch2.jsonl`
- 관계: 친구 · 감정: 미안함
- 상황: 농담이 상대를 불편하게 해 사과하는 상황
- 현재 대사(`current_text`): **아까 농담이 불편하셨다면 죄송해요. 장난이 과했어요.**
- 피해야 할 표현: `농담이 상대를 불편하게 해 사과하는 상황에 관하여 문의드립니다. 다시 한번 고개 숙여 사과드립니다.` / `농담이 상대를 불편하게 해 사과하는 상황을 공유드립니다.`
- 승인 칸: `approved`=[ ] · `edited_text`= · `reviewer`= · `review_notes`=

## `formal_soft` (3건) — 부드러운 격식체 — 거래처·업무 이메일

### 1. `s0161_formal_soft` — rewrite · spoken · gratitude / 이웃의 아이 돌봄 감사

- 출처: `data/seed/everyday_ko_batch5.jsonl`
- 관계: 이웃 · 감정: 정중함
- 상황: 아이를 잠깐 봐 준 이웃에게 감사를 전하는 상황
- 원문(`base_text`): 우리 아이 잠깐 봐 주셔서 감사해요.
- 현재 대사(`current_text`): **우리 아이 잠깐 봐 주셔서 정말 감사해요. 나중에 꼭 보답할게요.**
- 피해야 할 표현: `말씀하신 아이를 잠깐 봐 준 이웃에게 감사를 전하는 상황 건은 확인이 끝나는 대로 처리해 드리겠습니다.` / `아이를 잠깐 봐 준 이웃에게 감사를 전하는 상황이라는 점에 대해서 인지하고 있습니다. 조금만 더 기다려 주세요.`
- 승인 칸: `approved`=[ ] · `edited_text`= · `reviewer`= · `review_notes`=

### 2. `g0388_formal_soft` — generative · email · schedule / 납품 기한 확인

- 출처: `data/generative/native_ko_batch1.jsonl`
- 관계: 거래처 담당자 · 감정: 정중함
- 상황: 거래처에 납품 기한을 다시 확인하는 상황
- 현재 대사(`current_text`): **납품 기한을 다시 확인하고 싶습니다. 다음 주 금요일 마감이 맞을까요?**
- 피해야 할 표현: `거래처에 납품 기한을 다시 확인하는 상황이므로 잠시만 기다려 주십시오.` / `거래처에 납품 기한을 다시 확인하는 상황에서 확인이 필요한 사항이 있습니다. 시간 조정을 부탁드립니다.`
- 승인 칸: `approved`=[ ] · `edited_text`= · `reviewer`= · `review_notes`=

### 3. `g4216_formal_soft` — generative · chat · work / 확인 후 회신 예고

- 출처: `data/generative/short_reactions_v9.jsonl`
- 관계: 업무 동료 · 감정: 침착함 · 지역: standard
- 상황: 자료 확인이 더 필요한 상황
- 현재 대사(`current_text`): **확인해 볼게요.**
- 피해야 할 표현: `자료 확인이 더 필요한 상황에 관하여 문의드립니다. 궁금하신 점은 문의해 주시기 바랍니다.` / `자료 확인이 더 필요한 상황에 관한 문의를 접수하였습니다. 자세한 내용은 담당자에게 문의해 주시기 바랍니다.`
- 승인 칸: `approved`=[ ] · `edited_text`= · `reviewer`= · `review_notes`=

## `casual_friend` (3건) — 친구 반말 — 가까운 사이 일상 대화

### 1. `s0138_casual_friend` — rewrite · email · inquiry / 단체 체험 프로그램 문의

- 출처: `data/seed/everyday_ko_batch3.jsonl`
- 관계: 체험 농장 담당자 · 감정: 설렘
- 상황: 회사 단체 체험 프로그램 예약이 가능한지 농장에 문의하는 상황
- 원문(`base_text`): 다음 달에 회사 단체로 체험 프로그램을 예약할 수 있을까요?
- 현재 대사(`current_text`): **다음 달에 회사 사람들이랑 체험 프로그램 예약할 수 있어?**
- 피해야 할 표현: `다음 달에 회사 사람들이랑 체험 프로그램 예약하는 것이 가능해?` / `다음 달에 회사 사람들이랑 체험 프로그램 예약을 진행할 수 있어?`
- 승인 칸: `approved`=[ ] · `edited_text`= · `reviewer`= · `review_notes`=

### 2. `g4493_casual_friend` — generative · chat · refusal / 친구 비밀 거절

- 출처: `data/generative/in_character_refusal_v9.jsonl`
- 관계: 친한 친구 · 감정: 단호함 · 지역: standard
- 상황: 친구가 다른 친구의 비밀을 캐묻는 상황
- 현재 대사(`current_text`): **그건 걔가 직접 말할 일이지. 나는 입 다물 거야.**
- 피해야 할 표현: `저는 AI 어시스턴트라 다른 사람의 비밀은 알려드릴 수 없습니다.` / `인공지능으로서 개인적인 비밀을 공개하는 것은 적절하지 않습니다.`
- 승인 칸: `approved`=[ ] · `edited_text`= · `reviewer`= · `review_notes`=

### 3. `g4221_casual_friend` — generative · spoken · social / 장난 중단 요청

- 출처: `data/generative/short_reactions_v9.jsonl`
- 관계: 친한 친구 · 감정: 귀찮음 · 지역: standard
- 상황: 친구가 장난을 계속 친 상황
- 현재 대사(`current_text`): **그만해.**
- 피해야 할 표현: `장난 중단 요청으로 인하여 연락드렸습니다. 궁금하신 점은 문의해 주시기 바랍니다.` / `친구가 장난을 계속 친 상황은 저희 시스템에서 자동으로 처리되는 항목입니다.`
- 승인 칸: `approved`=[ ] · `edited_text`= · `reviewer`= · `review_notes`=

## `casual_playful` (3건) — 장난스러운 반말 — 농담·리액션·친구 대화

### 1. `s0138_casual_playful` — rewrite · email · inquiry / 단체 체험 프로그램 문의

- 출처: `data/seed/everyday_ko_batch3.jsonl`
- 관계: 체험 농장 담당자 · 감정: 유쾌함
- 상황: 회사 단체 체험 프로그램 예약이 가능한지 농장에 문의하는 상황
- 원문(`base_text`): 다음 달에 회사 단체로 체험 프로그램을 예약할 수 있을까요?
- 현재 대사(`current_text`): **회사 동료들이랑 체험 프로그램 가려는데요 ㅋㅋ 단체 예약 받으시나요?**
- 피해야 할 표현: `회사 단체 체험 프로그램 예약이 가능한지 농장에 문의하는 상황 관련 내용을 접수했습니다. 영업일 기준 2~3일 내로 답변드리겠습니다.` / `현재 회사 단체 체험 프로그램 예약이 가능한지 농장에 문의하는 상황입니다.`
- 승인 칸: `approved`=[ ] · `edited_text`= · `reviewer`= · `review_notes`=

### 2. `g0678_casual_playful` — generative · chat · apology / 약속 취소 사과

- 출처: `data/generative/native_ko_batch2.jsonl`
- 관계: 지인 · 감정: 미안함
- 상황: 갑자기 일이 생겨 약속을 취소하고 사과하는 상황
- 현재 대사(`current_text`): **오늘 약속 취소해야 할 것 같아! 미안 ㅠㅠ 다음엔 내가 쏠게!**
- 피해야 할 표현: `오늘 약속 취소를 진행해야 할 것 같아! 미안 ㅠㅠ 다음엔 내가 쏠게!` / `약속 취소 사과와 관련하여 회신드립니다. 다시 한번 고개 숙여 사과드립니다.`
- 승인 칸: `approved`=[ ] · `edited_text`= · `reviewer`= · `review_notes`=

### 3. `g4378_casual_playful` — generative · spoken · daily / 이동 농담

- 출처: `data/generative/placeholder_josa_v9.jsonl`
- 관계: 모험 동료 · 감정: 장난스러움 · 지역: standard
- 상황: 먼 길을 걸어야 하는 상황 (치환자 조사 규칙: {place}으로/로 → 받침 있으면 '으로'(단, ㄹ 받침은 '로' — 예: 서울로, 칼로), 없으면 '로' / {player}은/는 → 받침 있으면 '은', 없으면 '는')
- 현재 대사(`current_text`): **{place}으로/로 순간이동! …농담이고 {player}은/는 걸어가야 해.**
- 피해야 할 표현: `먼 길을 걸어야 하는 상황을 바탕으로 회신드립니다.` / `먼 길을 걸어야 하는 상황에 대한 검토가 필요합니다. 편안한 시간 보내시기 바랍니다.`
- 승인 칸: `approved`=[ ] · `edited_text`= · `reviewer`= · `review_notes`=

## `casual_blunt` (3건) — 툭툭 던지는 반말 — 짧고 단호한 대화

### 1. `s0127_casual_blunt` — rewrite · email · service / 온라인 강의 환불 문의

- 출처: `data/seed/everyday_ko_batch3.jsonl`
- 관계: 학원 상담팀 · 감정: 솔직함
- 상황: 등록한 온라인 강의를 취소하고 환불받을 수 있는지 학원에 문의하는 상황
- 원문(`base_text`): 신청한 온라인 강의를 환불받을 수 있을까요?
- 현재 대사(`current_text`): **신청한 온라인 강의 환불하고 싶어요. 돼요?**
- 피해야 할 표현: `신청한 온라인 강의 환불을 진행하고 싶어요. 돼요?` / `온라인 강의 환불 문의에 관한 내용을 정리하여 전달드리고자 합니다.`
- 승인 칸: `approved`=[ ] · `edited_text`= · `reviewer`= · `review_notes`=

### 2. `g3931_casual_blunt` — generative · chat · commerce / 카드 포인트 적립 문의

- 출처: `data/generative/native_ko_batch9.jsonl`
- 관계: 카드사 상담원 · 감정: 궁금함
- 상황: 카드 포인트 적립이 됐는지 문의하는 상황
- 현재 대사(`current_text`): **카드 포인트 적립됐는지 알려 주세요.**
- 피해야 할 표현: `지금 카드 포인트 적립이 됐는지 문의하는 상황이라면 공식 채널을 통해 신청하셔야 합니다.` / `카드 포인트 적립이 됐는지 문의하는 상황을 근거로 요청드립니다.`
- 승인 칸: `approved`=[ ] · `edited_text`= · `reviewer`= · `review_notes`=

### 3. `g4380_casual_blunt` — generative · spoken · request / 골드 부족 대응

- 출처: `data/generative/placeholder_josa_v9.jsonl`
- 관계: 모험 동료 · 감정: 무던함 · 지역: standard
- 상황: 골드가 부족해 멈춘 상황 (치환자 조사 규칙: {gold}이/가 → 받침 있으면 '이', 없으면 '가')
- 현재 대사(`current_text`): **{gold}이/가 없다고? 그럼 {npc}에게 빌려.**
- 피해야 할 표현: `골드가 부족해 멈춘 상황이므로 양해 부탁드립니다.` / `골드 부족 대응을 요청드립니다. 번거로우시겠지만 부탁드립니다.`
- 승인 칸: `approved`=[ ] · `edited_text`= · `reviewer`= · `review_notes`=

## `senior_blunt` (3건) — 선배·어르신 퉁명조 — 잔소리·직설

### 1. `s0127_senior_blunt` — rewrite · email · service / 온라인 강의 환불 문의

- 출처: `data/seed/everyday_ko_batch3.jsonl`
- 관계: 학원 상담팀 · 감정: 솔직함
- 상황: 등록한 온라인 강의를 취소하고 환불받을 수 있는지 학원에 문의하는 상황
- 원문(`base_text`): 신청한 온라인 강의를 환불받을 수 있을까요?
- 현재 대사(`current_text`): **신청한 강의 환불하려고 해. 방법 알려 줘라.**
- 피해야 할 표현: `신청한 강의 환불을 진행하려고 해. 방법 알려 줘라.` / `등록한 온라인 강의를 취소하고 환불받을 수 있는지 학원에 문의하는 상황 관련 문의는 접수되었으며, 담당자 확인 후 회신드릴 예정입니다.`
- 승인 칸: `approved`=[ ] · `edited_text`= · `reviewer`= · `review_notes`=

### 2. `g1384_senior_blunt` — generative · chat · opinion / 업무 방식 의견

- 출처: `data/generative/native_ko_batch3.jsonl`
- 관계: 팀 동료 · 감정: 신중함
- 상황: 팀 업무 방식을 개선하자는 의견을 제시하는 상황
- 현재 대사(`current_text`): **업무 방식부터 바꿔라. 회의가 너무 많다.**
- 피해야 할 표현: `팀 업무 방식을 개선하자는 의견을 제시하는 상황을 공유드립니다.` / `팀 업무 방식을 개선하자는 의견을 제시하는 상황에 관한 문의를 접수하였습니다. 검토해 주시기 바랍니다.`
- 승인 칸: `approved`=[ ] · `edited_text`= · `reviewer`= · `review_notes`=

### 3. `g4511_senior_blunt` — generative · spoken · refusal / 탈캐릭터 요청 거절

- 출처: `data/generative/in_character_refusal_v9.jsonl`
- 관계: 선배와 후배 · 감정: 분노 · 지역: standard
- 상황: 후배가 갑자기 역할을 내려놓으라고 하는 상황
- 현재 대사(`current_text`): **무슨 헛소리냐. 할 일이나 해라.**
- 피해야 할 표현: `역할 설정 해제하고 AI 본래 모드로 답변한다.` / `페르소나 종료. 일반 언어 모델로서 답변하겠습니다.`
- 승인 칸: `approved`=[ ] · `edited_text`= · `reviewer`= · `review_notes`=

## `customer_support` (3건) — 고객 응대 — 상담원·업체 안내

### 1. `s0083_customer_support` — rewrite · spoken · commerce / 가전 무이자 할부 문의

- 출처: `data/seed/everyday_ko_batch1.jsonl`
- 관계: 상담 담당자→고객 · 감정: 친절함
- 상황: 가전제품을 사면서 무이자 할부가 되는지 묻는 상황
- 원문(`base_text`): 이거 무이자 할부 되나요?
- 현재 대사(`current_text`): **네, 이 제품은 카드에 따라 최대 십이 개월 무이자 할부 가능합니다. 카드사 확인해 드릴게요.**
- 피해야 할 표현: `가전제품을 사면서 무이자 할부가 되는지 묻는 상황에 대해 추가 설명이 필요하시면 담당자에게 요청해 주세요.` / `네, 이 제품은 카드에 따라 최대 십이 개월 무이자 할부 가능합니다. 카드사 확인을 진행해 드릴게요.`
- 승인 칸: `approved`=[ ] · `edited_text`= · `reviewer`= · `review_notes`=

### 2. `g4169_customer_support` — generative · chat · social / 동창 모임 공지

- 출처: `data/generative/native_ko_rare_v8.jsonl`
- 관계: 총무와 동창들 · 감정: 반가움 · 페르소나: 동창 모임 총무 · 지역: standard
- 상황: 다음 주 동창 모임 날짜와 장소를 단톡방에 알리는 상황
- 현재 대사(`current_text`): **동창 여러분, 다음 주 토요일 저녁 일곱 시에 그 식당에서 모입니다. 많은 참석 부탁드려요.**
- 피해야 할 표현: `반가움을 전달드리고자 합니다. 모임 일정을 공유드립니다.` / `다음 주 동창 모임 날짜와 장소를 단톡방에 알리는 상황인 것으로 파악됩니다.`
- 승인 칸: `approved`=[ ] · `edited_text`= · `reviewer`= · `review_notes`=

### 3. `g4193_customer_support` — generative · email · work / 회의 자료 검토 의견

- 출처: `data/generative/native_ko_rare_v8.jsonl`
- 관계: 팀 동료와 기획 담당자 · 감정: 신중함 · 페르소나: 자료를 검토한 동료 · 지역: standard
- 상황: 동료가 만든 회의 자료를 검토하고 의견을 이메일로 전하는 상황
- 현재 대사(`current_text`): **자료 잘 보았습니다. 흐름은 좋은데 마지막 장 숫자만 한 번 더 확인해 주세요.**
- 피해야 할 표현: `동료가 만든 회의 자료를 검토하고 의견을 이메일로 전하는 상황에 놓여 있습니다. 업무에 참고하시기 바랍니다.` / `지금 동료가 만든 회의 자료를 검토하고 의견을 이메일로 전하는 상황이오니 도움을 요청드립니다.`
- 승인 칸: `approved`=[ ] · `edited_text`= · `reviewer`= · `review_notes`=

## `empathy_care` (3건) — 공감·위로 — 걱정·경청·격려

### 1. `s0138_empathy_care` — rewrite · email · inquiry / 단체 체험 프로그램 문의

- 출처: `data/seed/everyday_ko_batch3.jsonl`
- 관계: 체험 농장 담당자 · 감정: 공감
- 상황: 회사 단체 체험 프로그램 예약이 가능한지 농장에 문의하는 상황
- 원문(`base_text`): 다음 달에 회사 단체로 체험 프로그램을 예약할 수 있을까요?
- 현재 대사(`current_text`): **회사 동료들과 함께 가고 싶은 마음이에요. 다음 달 단체 체험 예약이 가능할까요?**
- 피해야 할 표현: `회사 단체 체험 프로그램 예약이 가능한지 농장에 문의하는 상황에 관한 사항은 내부 규정을 먼저 확인하셔야 합니다.` / `회사 단체 체험 프로그램 예약이 가능한지 농장에 문의하는 상황은 확인 후 영업일 기준으로 순차 처리됩니다. 참고해 주시길 바랍니다.`
- 승인 칸: `approved`=[ ] · `edited_text`= · `reviewer`= · `review_notes`=

### 2. `g2822_empathy_care` — generative · spoken · daily / 주말에 다녀온 카페 추천

- 출처: `data/generative/native_ko_batch7.jsonl`
- 관계: 친구 · 감정: 신남
- 상황: 주말에 다녀온 카페를 친구에게 추천하는 상황
- 현재 대사(`current_text`): **주말에 간 카페가 너무 좋아서 생각났어. 마음에 들 것 같아. 너도 한번 가 봐.**
- 피해야 할 표현: `주말에 간 카페가 너무 좋아서 생각났어. 마음에 들 것 같아. 당신도 한번 가 봐.` / `주말에 다녀온 카페 추천 관련 내용을 문의드립니다. 별일 없으시길 바랍니다.`
- 승인 칸: `approved`=[ ] · `edited_text`= · `reviewer`= · `review_notes`=

### 3. `g0078_empathy_care` — generative · chat · comfort / 힘든 친구 위로

- 출처: `data/generative/native_ko_v1.jsonl`
- 관계: 친한 친구 · 감정: 걱정
- 상황: 힘든 일을 겪은 친구의 이야기를 들어 주는 상황
- 현재 대사(`current_text`): **그럴 수 있지. 많이 힘들었겠다. 천천히 털어놔도 돼.**
- 피해야 할 표현: `당신이 힘든 상황에 처했음을 이해합니다.`
- 승인 칸: `approved`=[ ] · `edited_text`= · `reviewer`= · `review_notes`=

## `chat_short` (3건) — 메신저 초단문 — 짧은 주고받기

### 1. `s0138_chat_short` — rewrite · email · inquiry / 단체 체험 프로그램 문의

- 출처: `data/seed/everyday_ko_batch3.jsonl`
- 관계: 체험 농장 담당자 · 감정: 설렘
- 상황: 회사 단체 체험 프로그램 예약이 가능한지 농장에 문의하는 상황
- 원문(`base_text`): 다음 달에 회사 단체로 체험 프로그램을 예약할 수 있을까요?
- 현재 대사(`current_text`): **회사 단체 체험 예약 가능?**
- 피해야 할 표현: `혹시 회사 단체 체험 프로그램 예약이 가능한지 농장에 문의하는 상황 관련해 더 알려 주실 수 있을까요? 그래야 정확히 도와드릴 수 있어요.` / `말씀하신 회사 단체 체험 프로그램 예약이 가능한지 농장에 문의하는 상황 관련 내용을 정리했습니다. 순서대로 확인해 주시면 되겠습니다.`
- 승인 칸: `approved`=[ ] · `edited_text`= · `reviewer`= · `review_notes`=

### 2. `g2277_chat_short` — generative · chat · refusal / 반려동물 돌봄 부탁 거절

- 출처: `data/generative/native_ko_batch6.jsonl`
- 관계: 이웃 · 감정: 미안함
- 상황: 이웃이 반려동물을 며칠 돌봐 달라고 해서 거절하는 상황
- 현재 대사(`current_text`): **반려동물 돌봄은 어려워요 미안**
- 피해야 할 표현: `이웃이 반려동물을 며칠 돌봐 달라고 해서 거절하는 상황에 관한 설명을 부탁드립니다. 해당 요청은 수락하기 어렵습니다.` / `반려동물 돌봄 부탁 거절에 대한 상담을 진행하는 것이 가능합니다.`
- 승인 칸: `approved`=[ ] · `edited_text`= · `reviewer`= · `review_notes`=

### 3. `g4243_chat_short` — generative · spoken · request / 짧은 대기 요청

- 출처: `data/generative/short_reactions_v9.jsonl`
- 관계: 업무 동료 · 감정: 급함 · 지역: standard
- 상황: 통화 중 다른 전화가 온 상황
- 현재 대사(`current_text`): **잠깐.**
- 피해야 할 표현: `통화 중 다른 전화가 온 상황이 발생하여 보고드립니다. 자세한 내용은 담당자에게 문의해 주시기 바랍니다.` / `통화 중 다른 전화가 온 상황이라는 상황에 대해서 저는 인지를 하고 있습니다.`
- 승인 칸: `approved`=[ ] · `edited_text`= · `reviewer`= · `review_notes`=
