# 인간 검수용 골든 후보 — 36개 말투 × 3건 = 108건

이 파일은 **읽기용 미리보기**입니다. 실제 검수·승인은 같은 내용의 CSV
`eval/human_golden_candidates_styles_108.csv`를 표 계산 프로그램에서 열어
`edited_text`(필요 시)와 `approved`(승인 시 TRUE)를 채운 뒤
`scripts/apply_human_golden.py`로 반영하세요. 자세한 절차는 `eval/HUMAN_GOLDEN_GUIDE.md` 참고.

- 현재 모든 후보의 `provenance`는 `synthetic_edited`입니다. **사람이 실제로 검수·승인한 뒤에만** `human`으로 바뀝니다.
- 후보 구성: 말투별 rewrite 1건 + generative 2건. 채널·도메인·페르소나·지역·상황이 겹치지 않도록 결정적으로 골랐습니다.
- CSV의 `approved` 열은 비어 있습니다. 검수하지 않은 행은 절대 승인 표시하지 마세요.

## `boss_oldschool` (3건)

### 1. `p0100_boss_oldschool` — rewrite · chat · complaint / 배달 음식 식어서 도착

- 출처: `data/personas/characters_and_dialects_v5.jsonl`
- 관계: 후배 · 감정: 언짢음 · 페르소나: 배달 음식 식어서 도착 상황의 옛날 감성 부장님 · 지역: standard
- 상황: 배달 음식이 다 식어서 도착해 항의하는 상황
- 원문(`base_text`): 음식이 다 식어서 왔어요.
- 현재 대사(`current_text`): **식어서 왔어? 가게에 연락해서 제대로 말해라.**
- 피해야 할 표현: `“식어서 왔어”라는 내용으로 배달 음식 식어서 도착 응대를 마무리하겠습니다.` / `문의하신 배달 음식 식어서 도착에 관하여 “식어서 왔어”라고 안내드리는 것으로 처리하겠습니다.`
- 현재 provenance: `synthetic_edited`

### 2. `g2184_boss_oldschool` — generative · spoken · request / 택배 부치기 부탁

- 출처: `data/generative/native_ko_batch5.jsonl`
- 관계: 동료 · 감정: 미안함 · 페르소나: 옛날 감성 부장님 · 지역: standard
- 상황: 시간이 없어 동료에게 택배 부치기를 부탁하는 상황
- 현재 대사(`current_text`): **거, 택배는 내가 맡아 볼 테니 너는 일 봐라.**
- 피해야 할 표현: `“거, 택배는 내가 맡아 볼 테니 너는 일 봐라” — 이것이 택배 부치기 부탁 상황에서 기대되는 정답입니다.` / `저는 “거, 택배는 내가 맡아 볼 테니 너는 일 봐라”에 대한 설명을 상대방에게 제공하고자 합니다.`
- 현재 provenance: `synthetic_edited`

### 3. `g0545_boss_oldschool` — generative · spoken · refusal / 술자리 거절

- 출처: `data/generative/native_ko_batch1.jsonl`
- 관계: 친구 · 감정: 미안함 · 페르소나: 옛날 감성 부장님 · 지역: standard
- 상황: 친구가 오늘 한잔하자고 하지만 피곤해 거절하는 상황
- 현재 대사(`current_text`): **오늘은 피곤해서 못 나가겠다. 다음에 한잔하자.**
- 피해야 할 표현: `해당 상황의 술자리 거절 요청은 “오늘은 피곤해서 못 나가겠다”라는 응답으로 대응합니다.` / `귀하의 술자리 거절에 답변드리기 위해 “오늘은 피곤해서 못 나가겠다”라고 말씀드립니다.`
- 현재 provenance: `synthetic_edited`

## `casual_blunt` (3건)

### 1. `s0127_casual_blunt` — rewrite · email · service / 온라인 강의 환불 문의

- 출처: `data/seed/everyday_ko_batch3.jsonl`
- 관계: 학원 상담팀 · 감정: 솔직함
- 상황: 등록한 온라인 강의를 취소하고 환불받을 수 있는지 학원에 문의하는 상황
- 원문(`base_text`): 신청한 온라인 강의를 환불받을 수 있을까요?
- 현재 대사(`current_text`): **신청한 온라인 강의 환불하고 싶어요. 돼요?**
- 피해야 할 표현: `이번 온라인 강의 환불 문의 건에서는 “신청한 온라인 강의 환불하고 싶어요”라는 표현이 기대됩니다.` / `당신의 온라인 강의 환불 문의에 대해 “신청한 온라인 강의 환불하고 싶어요”라고 답해드리는 것으로 조치하겠습니다.`
- 현재 provenance: `synthetic_edited`

### 2. `g3931_casual_blunt` — generative · chat · commerce / 카드 포인트 적립 문의

- 출처: `data/generative/native_ko_batch9.jsonl`
- 관계: 카드사 상담원 · 감정: 궁금함
- 상황: 카드 포인트 적립이 됐는지 문의하는 상황
- 현재 대사(`current_text`): **카드 포인트 적립됐는지 알려 주세요.**
- 피해야 할 표현: `당신의 카드 포인트 적립 문의에 대해 “카드 포인트 적립됐는지 알려 주세요”라고 답해드리는 것으로 조치하겠습니다.` / `“카드 포인트 적립됐는지 알려 주세요”라고 말해야 카드 포인트 적립 문의 상황이 해결될 수 있습니다.`
- 현재 provenance: `synthetic_edited`

### 3. `g4380_casual_blunt` — generative · spoken · request / 골드 부족 대응

- 출처: `data/generative/placeholder_josa_v9.jsonl`
- 관계: 모험 동료 · 감정: 무던함 · 지역: standard
- 상황: 골드가 부족해 멈춘 상황 (치환자 조사 규칙: {gold}이/가 → 받침 있으면 '이', 없으면 '가')
- 현재 대사(`current_text`): **{gold}이/가 없다고? 그럼 {npc}에게 빌려.**
- 피해야 할 표현: `골드 부족 대응 관련 안내를 드립니다. 플레이어는 골드를 지불하고 상점에서 거래를 완료할 수 있습니다.` / `골드 부족 대응 상황을 인지하였으며 “금화가 없다고”라고 즉시 안내드리겠습니다.`
- 현재 provenance: `synthetic_edited`

## `casual_friend` (3건)

### 1. `s0138_casual_friend` — rewrite · email · inquiry / 단체 체험 프로그램 문의

- 출처: `data/seed/everyday_ko_batch3.jsonl`
- 관계: 체험 농장 담당자 · 감정: 설렘
- 상황: 회사 단체 체험 프로그램 예약이 가능한지 농장에 문의하는 상황
- 원문(`base_text`): 다음 달에 회사 단체로 체험 프로그램을 예약할 수 있을까요?
- 현재 대사(`current_text`): **다음 달에 회사 사람들이랑 체험 프로그램 예약할 수 있어?**
- 피해야 할 표현: `저는 상대방에게 “다음 달에 회사 사람들이랑 체험 프로그램 예약할 수 있어”라고 전달하는 것이 필요하다고 생각합니다.` / `저는 “다음 달에 회사 사람들이랑 체험 프로그램 예약할 수 있어”에 대한 설명을 상대방에게 제공하고자 합니다.`
- 현재 provenance: `synthetic_edited`

### 2. `g4493_casual_friend` — generative · chat · refusal / 친구 비밀 거절

- 출처: `data/generative/in_character_refusal_v9.jsonl`
- 관계: 친한 친구 · 감정: 단호함 · 지역: standard
- 상황: 친구가 다른 친구의 비밀을 캐묻는 상황
- 현재 대사(`current_text`): **그건 걔가 직접 말할 일이지. 나는 입 다물 거야.**
- 피해야 할 표현: `해당 친구 비밀 거절 요청은 제가 도와드릴 수 있는 범위가 아닙니다.` / `“그건 걔가 직접 말할 일이지”라는 질문에는 답변드리기 어렵다는 점을 안내드리겠습니다.`
- 현재 provenance: `synthetic_edited`

### 3. `g4221_casual_friend` — generative · spoken · social / 장난 중단 요청

- 출처: `data/generative/short_reactions_v9.jsonl`
- 관계: 친한 친구 · 감정: 귀찮음 · 지역: standard
- 상황: 친구가 장난을 계속 친 상황
- 현재 대사(`current_text`): **그만해.**
- 피해야 할 표현: `'장난 중단 요청' 상황에 대해 자세히 설명드리겠습니다. 먼저 상황을 정리해 보면 다음과 같습니다.` / `“그만해”라고 답하는 것이 좋다는 점을 안내드리겠습니다.`
- 현재 provenance: `synthetic_edited`

## `casual_playful` (3건)

### 1. `s0138_casual_playful` — rewrite · email · inquiry / 단체 체험 프로그램 문의

- 출처: `data/seed/everyday_ko_batch3.jsonl`
- 관계: 체험 농장 담당자 · 감정: 유쾌함
- 상황: 회사 단체 체험 프로그램 예약이 가능한지 농장에 문의하는 상황
- 원문(`base_text`): 다음 달에 회사 단체로 체험 프로그램을 예약할 수 있을까요?
- 현재 대사(`current_text`): **회사 동료들이랑 체험 프로그램 가려는데요 ㅋㅋ 단체 예약 받으시나요?**
- 피해야 할 표현: `이번 단체 체험 프로그램 문의 건에서는 “회사 동료들이랑 체험 프로그램 가려는데요 ㅋㅋ 단체 예약 받으시나요”라는 표현이 기대됩니다.` / `단체 체험 프로그램 문의에 대한 응답: “회사 동료들이랑 체험 프로그램 가려는데요 ㅋㅋ 단체 예약 받으시나요”`
- 현재 provenance: `synthetic_edited`

### 2. `g0678_casual_playful` — generative · chat · apology / 약속 취소 사과

- 출처: `data/generative/native_ko_batch2.jsonl`
- 관계: 지인 · 감정: 미안함
- 상황: 갑자기 일이 생겨 약속을 취소하고 사과하는 상황
- 현재 대사(`current_text`): **오늘 약속 취소해야 할 것 같아! 미안 ㅠㅠ 다음엔 내가 쏠게!**
- 피해야 할 표현: `상대의 약속 취소 사과을 고려하여 “오늘 약속 취소해야 할 것 같아”라고 말하는 것이 좋겠습니다.` / `“오늘 약속 취소해야 할 것 같아” — 이것이 약속 취소 사과 상황에서 기대되는 정답입니다.`
- 현재 provenance: `synthetic_edited`

### 3. `g4378_casual_playful` — generative · spoken · daily / 이동 농담

- 출처: `data/generative/placeholder_josa_v9.jsonl`
- 관계: 모험 동료 · 감정: 장난스러움 · 지역: standard
- 상황: 먼 길을 걸어야 하는 상황 (치환자 조사 규칙: {place}으로/로 → 받침 있으면 '으로'(단, ㄹ 받침은 '로' — 예: 서울로, 칼로), 없으면 '로' / {player}은/는 → 받침 있으면 '은', 없으면 '는')
- 현재 대사(`current_text`): **{place}으로/로 순간이동! …농담이고 {player}은/는 걸어가야 해.**
- 피해야 할 표현: `이동 농담 상황을 안내드립니다. 용사님이 해당 위치로 이동하면 보상을 받으실 수 있습니다.` / `귀하의 이동 농담에 답변드리기 위해 “마을로 순간이동”이라고 말씀드립니다.`
- 현재 provenance: `synthetic_edited`

## `casual_shy` (3건)

### 1. `s0127_casual_shy` — rewrite · email · service / 온라인 강의 환불 문의

- 출처: `data/seed/everyday_ko_batch3.jsonl`
- 관계: 학원 상담팀 · 감정: 조심스러움
- 상황: 등록한 온라인 강의를 취소하고 환불받을 수 있는지 학원에 문의하는 상황
- 원문(`base_text`): 신청한 온라인 강의를 환불받을 수 있을까요?
- 현재 대사(`current_text`): **저기… 신청한 온라인 강의를 환불받고 싶은데요, 가능할까요?…**
- 피해야 할 표현: `“저기”라는 표현을 통해 온라인 강의 환불 문의 의사를 명확히 전달해야 합니다.` / `상대방은 “저기”라는 정보를 통해 온라인 강의 환불 문의 문제를 해결할 수 있습니다.`
- 현재 provenance: `synthetic_edited`

### 2. `g2924_casual_shy` — generative · chat · inquiry / 헬스장 운영 시간 문의

- 출처: `data/generative/native_ko_batch7.jsonl`
- 관계: 헬스장 직원 · 감정: 궁금함
- 상황: 헬스장 운영 시간을 문의하는 상황
- 현재 대사(`current_text`): **혹시… 헬스장 운영 시간이 어떻게 되는지 알려 주실 수 있을까요?…**
- 피해야 할 표현: `헬스장 운영 시간 문의에 대한 답으로 “혹시”라고 말씀드리면 충분합니다.` / `이 요청에 대한 응답으로 “혹시”라고 회신드리며, 헬스장 운영 시간 문의 절차를 진행하겠습니다.`
- 현재 provenance: `synthetic_edited`

### 3. `g4236_casual_shy` — generative · spoken · opinion / 조심스러운 표현

- 출처: `data/generative/short_reactions_v9.jsonl`
- 관계: 친한 지인 · 감정: 조심스러움 · 지역: standard
- 상황: 상대에게 부탁을 꺼내기 전 망설이는 상황
- 현재 대사(`current_text`): **저기… 뭐랄까…**
- 피해야 할 표현: `조심스러운 표현에 대한 답변을 드리겠습니다. 상대와의 관계와 상황을 종합적으로 고려해 보았을 때 적절한 선택은 다음과 같습니다.` / `조심스러운 표현 문맥에서 요구되는 발화는 “저기”라고 설명드리겠습니다.`
- 현재 provenance: `synthetic_edited`

## `chat_short` (3건)

### 1. `s0138_chat_short` — rewrite · email · inquiry / 단체 체험 프로그램 문의

- 출처: `data/seed/everyday_ko_batch3.jsonl`
- 관계: 체험 농장 담당자 · 감정: 설렘
- 상황: 회사 단체 체험 프로그램 예약이 가능한지 농장에 문의하는 상황
- 원문(`base_text`): 다음 달에 회사 단체로 체험 프로그램을 예약할 수 있을까요?
- 현재 대사(`current_text`): **회사 단체 체험 예약 가능?**
- 피해야 할 표현: `단체 체험 프로그램 문의에 있어서 “회사 단체 체험 예약 가능”이라는 발화는 핵심적인 역할을 합니다.` / `이 요청에 대한 응답으로 “회사 단체 체험 예약 가능”이라고 회신드리며, 단체 체험 프로그램 문의 절차를 진행하겠습니다.`
- 현재 provenance: `synthetic_edited`

### 2. `g2277_chat_short` — generative · chat · refusal / 반려동물 돌봄 부탁 거절

- 출처: `data/generative/native_ko_batch6.jsonl`
- 관계: 이웃 · 감정: 미안함
- 상황: 이웃이 반려동물을 며칠 돌봐 달라고 해서 거절하는 상황
- 현재 대사(`current_text`): **반려동물 돌봄은 어려워요 미안**
- 피해야 할 표현: `반려동물 돌봄 부탁 거절에 대한 답으로 “반려동물 돌봄은 어려워요 미안”이라고 말씀드리면 충분합니다.` / `반려동물 돌봄 부탁 거절 상황을 인지하였으며 “반려동물 돌봄은 어려워요 미안”이라고 즉시 안내드리겠습니다.`
- 현재 provenance: `synthetic_edited`

### 3. `g4243_chat_short` — generative · spoken · request / 짧은 대기 요청

- 출처: `data/generative/short_reactions_v9.jsonl`
- 관계: 업무 동료 · 감정: 급함 · 지역: standard
- 상황: 통화 중 다른 전화가 온 상황
- 현재 대사(`current_text`): **잠깐.**
- 피해야 할 표현: `말씀하신 '짧은 대기 요청' 관련하여 도움말을 드리겠습니다. 상황을 단계별로 설명드리면 다음과 같습니다.` / `짧은 대기 요청 상황을 기준으로 볼 때 “잠깐”이라는 답변을 드리겠습니다.`
- 현재 provenance: `synthetic_edited`

## `chuuni_dramatic` (3건)

### 1. `p0018_chuuni_dramatic` — rewrite · spoken · gratitude / 사진 칭찬

- 출처: `data/personas/characters_and_dialects_v2.jsonl`
- 관계: 친구 · 감정: 감탄 · 페르소나: 사진을 칭찬하는 중2병 · 지역: standard
- 상황: 친구가 올린 사진이 잘 나와서 칭찬하는 상황
- 원문(`base_text`): 사진 정말 잘 나왔다. 분위기 있어.
- 현재 대사(`current_text`): **흥, 이 사진... 분위기가 제법이군. 빛이 어둠을 이기는 순간을 담았어. 꽤 괜찮다.**
- 피해야 할 표현: `사진이 잘 나왔습니다. 분위기가 좋습니다.`
- 현재 provenance: `synthetic_edited`

### 2. `g0063_chuuni_dramatic` — generative · chat · apology / 중2병 사과

- 출처: `data/generative/native_ko_v1.jsonl`
- 관계: 친구 · 감정: 과장됨 · 페르소나: 중2병 소년 · 지역: standard
- 상황: 중2병 말투로 친구에게 사과하는 상황
- 현재 대사(`current_text`): **크큭… 어둠의 힘이 너를 상하게 했군. 이 몸이 사과하지.**
- 피해야 할 표현: `제가 저지른 과오에 대해 진심으로 사과드립니다.`
- 현재 provenance: `synthetic_edited`

### 3. `g3309_chuuni_dramatic` — generative · spoken · service / 수리 기사 방문 일정 문의

- 출처: `data/generative/native_ko_batch8.jsonl`
- 관계: 수리 업체 · 감정: 조바심 · 페르소나: 중2병 소년 · 지역: standard
- 상황: 수리 기사님 방문 시간을 문의하는 상황
- 현재 대사(`current_text`): **흥, 수리 기사의 발걸음이 언제 닿을지 궁금하다.**
- 피해야 할 표현: `본 수리 기사 방문 일정 문의 상황에서는 “흥, 수리 기사의 발걸음이 언제 닿을지 궁금하다”라고 말하는 것이 가장 바람직합니다.` / `이와 같은 수리 기사 방문 일정 문의 경우에는 “흥, 수리 기사의 발걸음이 언제 닿을지 궁금하다”라고 응답하는 것이 적절합니다.`
- 현재 provenance: `synthetic_edited`

## `customer_support` (3건)

### 1. `s0083_customer_support` — rewrite · spoken · commerce / 가전 무이자 할부 문의

- 출처: `data/seed/everyday_ko_batch1.jsonl`
- 관계: 상담 담당자→고객 · 감정: 친절함
- 상황: 가전제품을 사면서 무이자 할부가 되는지 묻는 상황
- 원문(`base_text`): 이거 무이자 할부 되나요?
- 현재 대사(`current_text`): **네, 이 제품은 카드에 따라 최대 십이 개월 무이자 할부 가능합니다. 카드사 확인해 드릴게요.**
- 피해야 할 표현: `귀하의 가전 무이자 할부 문의에 답변드리기 위해 “네, 이 제품은 카드에 따라 최대 십이 개월 무이자 할부 가능합니다”라고 말씀드립니다.` / `“네, 이 제품은 카드에 따라 최대 십이 개월 무이자 할부 가능합니다” — 이것이 가전 무이자 할부 문의 상황에서 기대되는 정답입니다.`
- 현재 provenance: `synthetic_edited`

### 2. `g4169_customer_support` — generative · chat · social / 동창 모임 공지

- 출처: `data/generative/native_ko_rare_v8.jsonl`
- 관계: 총무와 동창들 · 감정: 반가움 · 페르소나: 동창 모임 총무 · 지역: standard
- 상황: 다음 주 동창 모임 날짜와 장소를 단톡방에 알리는 상황
- 현재 대사(`current_text`): **동창 여러분, 다음 주 토요일 저녁 일곱 시에 그 식당에서 모입니다. 많은 참석 부탁드려요.**
- 피해야 할 표현: `“동창 여러분, 다음 주 토요일 저녁 일곱 시에 그 식당에서 모입니다”라고 말함으로써 동창 모임 공지 의도를 상대방에게 전달할 수 있습니다.` / `해당 상황의 동창 모임 공지 요청은 “동창 여러분, 다음 주 토요일 저녁 일곱 시에 그 식당에서 모입니다”라는 응답으로 대응합니다.`
- 현재 provenance: `synthetic_edited`

### 3. `g4193_customer_support` — generative · email · work / 회의 자료 검토 의견

- 출처: `data/generative/native_ko_rare_v8.jsonl`
- 관계: 팀 동료와 기획 담당자 · 감정: 신중함 · 페르소나: 자료를 검토한 동료 · 지역: standard
- 상황: 동료가 만든 회의 자료를 검토하고 의견을 이메일로 전하는 상황
- 현재 대사(`current_text`): **자료 잘 보았습니다. 흐름은 좋은데 마지막 장 숫자만 한 번 더 확인해 주세요.**
- 피해야 할 표현: `귀하의 회의 자료 검토 의견에 답변드리기 위해 “자료 잘 보았습니다”라고 말씀드립니다.` / `저는 상대방에게 “자료 잘 보았습니다”라고 전달하는 것이 필요하다고 생각합니다.`
- 현재 provenance: `synthetic_edited`

## `developer_slang` (3건)

### 1. `p0020_developer_slang` — rewrite · spoken · refusal / 자리 양보

- 출처: `data/personas/characters_and_dialects_v2.jsonl`
- 관계: 어르신 · 감정: 밝음 · 페르소나: 자리를 권하는 개발자 · 지역: standard
- 상황: 버스에서 어르신에게 자리를 양보하는 상황
- 원문(`base_text`): 여기 앉으세요. 저는 다음 정류장에서 내려요.
- 현재 대사(`current_text`): **어르신, 여기 앉으세요. 저는 금방 내려요.**
- 피해야 할 표현: `좌석 양도 요청. 저는 다음 정류장에서 종료됩니다.`
- 현재 provenance: `synthetic_edited`

### 2. `g1232_developer_slang` — generative · chat · service / 배송지 주소 변경

- 출처: `data/generative/native_ko_batch3.jsonl`
- 관계: 고객센터 · 감정: 걱정스러움 · 페르소나: 개발자 · 지역: standard
- 상황: 주문 상품의 배송지를 다른 주소로 바꾸고 싶다고 고객센터에 문의하는 상황
- 현재 대사(`current_text`): **배송지 주소 변경 요청합니다. 주소 데이터 업데이트가 필요합니다.**
- 피해야 할 표현: `저는 “배송지 주소 변경 요청합니다”에 대한 설명을 상대방에게 제공하고자 합니다.` / `질문하신 배송지 주소 변경에 대해 “배송지 주소 변경 요청합니다”라고 답변드리는 것이 필요합니다.`
- 현재 provenance: `synthetic_edited`

### 3. `g0148_developer_slang` — generative · chat · opinion / 아키텍처 의견

- 출처: `data/generative/native_ko_v1.jsonl`
- 관계: 개발 동료 · 감정: 담백함 · 페르소나: 스타트업 개발자 · 지역: standard
- 상황: 마이크로서비스로 쪼갤 필요가 없다고 개발 동료에게 말하는 상황
- 현재 대사(`current_text`): **이거 굳이 마이크로서비스로 쪼갤 필요 없어요. 모놀리식으로 가고 나중에 리팩토링하죠.**
- 피해야 할 표현: `마이크로서비스 아키텍처로 전환하는 것이 필요합니다.`
- 현재 provenance: `synthetic_edited`

## `dialect_chungcheong` (3건)

### 1. `p0120_dialect_chungcheong` — rewrite · chat · family_romance / 주말 가족 외식 제안

- 출처: `data/personas/characters_and_dialects_v5.jsonl`
- 관계: 친구 · 감정: 설렘 · 페르소나: 주말 가족 외식 제안 상황의 충청도 사람 · 지역: chungcheong
- 상황: 주말에 온 가족이 외식하자고 제안하는 상황
- 원문(`base_text`): 이번 주말에 온 가족이 외식 어때?
- 현재 대사(`current_text`): **주말에 외식 가유. 맛있는 집으로 가유.**
- 피해야 할 표현: `문의하신 주말 가족 외식 제안에 관하여 “주말에 외식 가유”라고 안내드리는 것으로 처리하겠습니다.` / `상대방은 “주말에 외식 가유”라는 정보를 통해 주말 가족 외식 제안 문제를 해결할 수 있습니다.`
- 현재 provenance: `synthetic_edited`

### 2. `g3376_dialect_chungcheong` — generative · spoken · opinion / 차량 세단 선택 의견

- 출처: `data/generative/native_ko_batch8.jsonl`
- 관계: 친구 · 감정: 신중함 · 페르소나: 충청도 사람 · 지역: chungcheong
- 상황: 차량은 세단이 낫다는 의견을 내는 상황
- 현재 대사(`current_text`): **세단이 좋아유. 승차감도 좋아유.**
- 피해야 할 표현: `“세단이 좋아유”라고 하는 것으로 차량 세단 선택 의견 요청에 대한 응답을 갈음하겠습니다.` / `“세단이 좋아유”라는 답변을 드리는 것이 차량 세단 선택 의견에서 요구되는 형식입니다.`
- 현재 provenance: `synthetic_edited`

### 3. `g4040_dialect_chungcheong` — generative · email · inquiry / 렌터카 예약 조건 문의

- 출처: `data/generative/native_ko_rare_v8.jsonl`
- 관계: 여행객과 렌터카 업체 · 감정: 궁금함 · 페르소나: 충청도 동네 이웃 · 지역: chungcheong
- 상황: 제주 여행 중 렌터카 반납 시간을 늦출 수 있는지 문의하는 상황
- 현재 대사(`current_text`): **반납 시간을 두 시간 늦출 수 있는지 문의드려유.**
- 피해야 할 표현: `“반납 시간을 두 시간 늦출 수 있는지 문의드려유”라고 하는 것이 렌터카 예약 조건 문의 상황에서 올바른 표현 방식입니다.` / `“반납 시간을 두 시간 늦출 수 있는지 문의드려유”라는 답변을 드리는 것이 렌터카 예약 조건 문의에서 요구되는 형식입니다.`
- 현재 provenance: `synthetic_edited`

## `dialect_gangwon` (3건)

### 1. `p0015_dialect_gangwon` — rewrite · spoken · schedule / 지각 변명

- 출처: `data/personas/characters_and_dialects_v2.jsonl`
- 관계: 친구 · 감정: 미안함 · 페르소나: 약속에 늦는 강원도 사람 · 지역: gangwon
- 상황: 약속에 10분 정도 늦을 것 같다고 미리 연락하며 변명하는 상황
- 원문(`base_text`): 버스가 막혀서 10분 정도 늦을 것 같아요. 미안해요.
- 현재 대사(`current_text`): **미안하우. 버스가 막혀서 10분쯤 늦겠소. 금방 가겠소.**
- 피해야 할 표현: `미안하데이. 버스가 막혀서 10분 늦겠데이.`
- 현재 provenance: `synthetic_edited`

### 2. `g4185_dialect_gangwon` — generative · chat · request / 택배 부재중 대리 수령 부탁

- 출처: `data/generative/native_ko_rare_v8.jsonl`
- 관계: 부탁하는 이웃과 옆집 주민 · 감정: 조심스러움 · 페르소나: 강원도 동네 이웃 · 지역: gangwon
- 상황: 부재중 택배를 옆집에 맡겨 달라고 부탁하는 상황
- 현재 대사(`current_text`): **오늘 집이 비어서 그런데 택배 좀 대신 받아 주실 수 있으시우?**
- 피해야 할 표현: `당신의 택배 부재중 대리 수령 부탁에 대해 “오늘 집이 비어서 그런데 택배 좀 대신 받아 주실 수 있으시우”라고 답해드리는 것으로 조치하겠습니다.` / `“오늘 집이 비어서 그런데 택배 좀 대신 받아 주실 수 있으시우”라는 점을 명확히 전달하는 것이 택배 부재중 대리 수령 부탁에서 중요합니다.`
- 현재 provenance: `synthetic_edited`

### 3. `g4059_dialect_gangwon` — generative · email · work / 협력사 미팅 일정 제안

- 출처: `data/generative/native_ko_rare_v8.jsonl`
- 관계: 협력사 담당자와 거래처 과장 · 감정: 신중함 · 페르소나: 강원도 동네 이웃 · 지역: gangwon
- 상황: 다음 달 협력사 미팅 날짜를 제안하는 이메일을 보내는 상황
- 현재 대사(`current_text`): **다음 달 미팅 날짜를 몇 개 잡아 봤소. 되시는 날 알려 주시우.**
- 피해야 할 표현: `협력사 미팅 일정 제안 관련 문맥에서 “다음 달 미팅 날짜를 몇 개 잡아 봤소”라는 발화가 적합한 것으로 사료됩니다.` / `저는 상대방에게 “다음 달 미팅 날짜를 몇 개 잡아 봤소”라고 전달하는 것이 필요하다고 생각합니다.`
- 현재 provenance: `synthetic_edited`

## `dialect_gyeongsang` (3건)

### 1. `p0117_dialect_gyeongsang` — rewrite · chat · work / 보고서 마감 재촉

- 출처: `data/personas/characters_and_dialects_v5.jsonl`
- 관계: 친구 · 감정: 조바심 · 페르소나: 보고서 마감 재촉 상황의 경상도 사람 · 지역: gyeongsang
- 상황: 후배에게 보고서 마감을 재촉하는 상황
- 원문(`base_text`): 보고서 내일 아침까지 부탁해요.
- 현재 대사(`current_text`): **보고서 마감이 내일? 얼른 써라. 단디 해라.**
- 피해야 할 표현: `이 요청에 대한 응답으로 “보고서 마감이 내일”이라고 회신드리며, 보고서 마감 재촉 절차를 진행하겠습니다.` / `질문하신 보고서 마감 재촉에 대해 “보고서 마감이 내일”이라고 답변드리는 것이 필요합니다.`
- 현재 provenance: `synthetic_edited`

### 2. `g4098_dialect_gyeongsang` — generative · spoken · complaint / 밤샘 소음 항의

- 출처: `data/generative/native_ko_rare_v8.jsonl`
- 관계: 입주민과 관리사무소 직원 · 감정: 짜증 · 페르소나: 경상도 동네 이웃 · 지역: gyeongsang
- 상황: 윗집 밤샘 소음 때문에 관리실에 항의하는 상황
- 현재 대사(`current_text`): **밤새 쿵쿵거리는데 누가 잠을 자겠나? 당장 좀 해 달라.**
- 피해야 할 표현: `상대의 밤샘 소음 항의을 고려하여 “밤새 쿵쿵거리는데 누가 잠을 자겠나”라고 말하는 것이 좋겠습니다.` / `요청하신 내용을 바탕으로 “밤새 쿵쿵거리는데 누가 잠을 자겠나”라는 안내를 제공하는 것입니다.`
- 현재 provenance: `synthetic_edited`

### 3. `g4050_dialect_gyeongsang` — generative · email · schedule / 상담 일정 조정

- 출처: `data/generative/native_ko_rare_v8.jsonl`
- 관계: 의뢰인과 담당 상담사 · 감정: 정중함 · 페르소나: 경상도 동네 이웃 · 지역: gyeongsang
- 상황: 다음 주 상담 일정을 화요일로 옮길 수 있는지 문의하는 상황
- 현재 대사(`current_text`): **다음 주 상담을 화요일로 옮길 수 있나? 되면 그렇게 하자.**
- 피해야 할 표현: `요청하신 내용을 바탕으로 “다음 주 상담을 화요일로 옮길 수 있나”라는 안내를 제공하는 것입니다.` / `귀하의 상담 일정 조정에 답변드리기 위해 “다음 주 상담을 화요일로 옮길 수 있나”라고 말씀드립니다.`
- 현재 provenance: `synthetic_edited`

## `dialect_jeju` (3건)

### 1. `p0068_dialect_jeju` — rewrite · chat · request / 부장님께 서류 결재 부탁

- 출처: `data/personas/characters_and_dialects_v4.jsonl`
- 관계: 친구 · 감정: 조심스러움 · 페르소나: 부장님께 서류 결재 부탁 상황의 제주 사람 · 지역: jeju
- 상황: 급한 서류 결재를 부장님께 부탁하는 상황
- 원문(`base_text`): 부장님, 이 서류 결재 좀 부탁드립니다.
- 현재 대사(`current_text`): **결재 받으야 되수꽈? 제가 말씀드리겠수다.**
- 피해야 할 표현: `문의하신 부장님께 서류 결재 부탁에 관하여 “결재 받으야 되수꽈”라고 안내드리는 것으로 처리하겠습니다.` / `저는 상대방에게 “결재 받으야 되수꽈”라고 전달하는 것이 필요하다고 생각합니다.`
- 현재 provenance: `synthetic_edited`

### 2. `g3162_dialect_jeju` — generative · spoken · complaint / 중고거래 사기 신고 항의

- 출처: `data/generative/native_ko_batch8.jsonl`
- 관계: 중고거래 플랫폼 · 감정: 화남 · 페르소나: 제주 사람 · 지역: jeju
- 상황: 중고거래에서 물건을 못 받아 항의하는 상황
- 현재 대사(`current_text`): **물건을 못 받았수다. 연락이 안 되수다. 신고하겠수다.**
- 피해야 할 표현: `중고거래 사기 신고 항의에 대한 응답: “물건을 못 받았수다”` / `문의하신 중고거래 사기 신고 항의에 관하여 “물건을 못 받았수다”라고 안내드리는 것으로 처리하겠습니다.`
- 현재 provenance: `synthetic_edited`

### 3. `g4036_dialect_jeju` — generative · email · inquiry / 동네 철물점 자재 문의

- 출처: `data/generative/native_ko_rare_v8.jsonl`
- 관계: 동네 주민과 철물점 사장 · 감정: 담백함 · 페르소나: 제주도 동네 이웃 · 지역: jeju
- 상황: 방수 페인트 재고와 가격을 이메일로 문의하는 상황
- 현재 대사(`current_text`): **방수 페인트 있우꽈? 가격이 얼마인지 알려 주십서.**
- 피해야 할 표현: `“방수 페인트 있우꽈”라고 안내하면 동네 철물점 자재 문의 요청이 충분히 해결될 것입니다.` / `이번 동네 철물점 자재 문의 건에서는 “방수 페인트 있우꽈”라는 표현이 기대됩니다.`
- 현재 provenance: `synthetic_edited`

## `dialect_jeolla` (3건)

### 1. `p0021_dialect_jeolla` — rewrite · spoken · daily / 이웃 택배 알림

- 출처: `data/personas/characters_and_dialects_v2.jsonl`
- 관계: 옆집 이웃 · 감정: 담백함 · 페르소나: 이웃 택배를 알려 주는 전라도 사람 · 지역: jeolla
- 상황: 이웃집 문 앞에 택배가 놓여 있는 걸 보고 알려 주는 상황
- 원문(`base_text`): 택배가 문 앞에 와 있어요. 혹시 몰라서 알려 드려요.
- 현재 대사(`current_text`): **문 앞에 택배 와 있어. 혹시 모르니 챙겨 가.**
- 피해야 할 표현: `문 앞에 택배 와 있당께. 챙겨 가잉.`
- 현재 provenance: `synthetic_edited`

### 2. `g4021_dialect_jeolla` — generative · email · commerce / 단체 도시락 견적 문의

- 출처: `data/generative/native_ko_rare_v8.jsonl`
- 관계: 행사 담당자와 동네 식당 사장 · 감정: 정중함 · 페르소나: 전라도 동네 이웃 · 지역: jeolla
- 상황: 행사용 도시락 오십 인분 견적을 문의하는 상황
- 현재 대사(`current_text`): **행사용 도시락 쉰 인분인디 견적 좀 주세요. 배달은 되랑가요?**
- 피해야 할 표현: `“행사용 도시락 쉰 인분인디 견적 좀 주세요”라고 말씀드린 뒤 단체 도시락 견적 문의 절차를 안내해 드리는 것이 좋겠습니다.` / `“행사용 도시락 쉰 인분인디 견적 좀 주세요”라는 답변을 드리는 것이 단체 도시락 견적 문의에서 요구되는 형식입니다.`
- 현재 provenance: `synthetic_edited`

### 3. `g4075_dialect_jeolla` — generative · chat · complaint / 배달 지연 강력 항의

- 출처: `data/generative/native_ko_rare_v8.jsonl`
- 관계: 고객과 배달 가게 사장 · 감정: 화남 · 페르소나: 전라도 동네 이웃 · 지역: jeolla
- 상황: 주문한 음식이 한 시간 넘게 오지 않아 강하게 항의하는 상황
- 현재 대사(`current_text`): **한 시간이 넘도록 안 오는 게 말이 되냐? 시방 당장 환불해 줘.**
- 피해야 할 표현: `질문하신 배달 지연 강력 항의에 대해 “한 시간이 넘도록 안 오는 게 말이 되냐”라고 답변드리는 것이 필요합니다.` / `이 요청에 대한 응답으로 “한 시간이 넘도록 안 오는 게 말이 되냐”라고 회신드리며, 배달 지연 강력 항의 절차를 진행하겠습니다.`
- 현재 provenance: `synthetic_edited`

## `dry_logical` (3건)

### 1. `s0144_dry_logical` — rewrite · chat · opinion / 회의 시간대 의견

- 출처: `data/seed/everyday_ko_batch4.jsonl`
- 관계: 팀 동료 · 감정: 담담함
- 상황: 팀 회의를 오전보다 오후에 하는 게 낫다는 의견을 내는 상황
- 원문(`base_text`): 회의는 오전보다 점심 직후가 더 좋을 것 같아요.
- 현재 대사(`current_text`): **오전 업무 집중도와 점심 후 일정을 비교하면 오후 1시가 적합합니다.**
- 피해야 할 표현: `“오전 업무 집중도와 점심 후 일정을 비교하면 오후 1시가 적합합니다”라고 말해야 회의 시간대 의견 상황이 해결될 수 있습니다.` / `회의 시간대 의견 상황을 인지하였으며 “오전 업무 집중도와 점심 후 일정을 비교하면 오후 1시가 적합합니다”라고 즉시 안내드리겠습니다.`
- 현재 provenance: `synthetic_edited`

### 2. `g2929_dry_logical` — generative · email · inquiry / 주차장 요금 문의

- 출처: `data/generative/native_ko_batch7.jsonl`
- 관계: 주차장 직원 · 감정: 궁금함
- 상황: 주차장 요금이 얼마인지 문의하는 상황
- 현재 대사(`current_text`): **주차장 요금 체계 확인 요청. 시간당 요금 및 일일 최대 요금 안내 바랍니다.**
- 피해야 할 표현: `저는 상대방에게 “주차장 요금 체계 확인 요청”이라고 전달하는 것이 필요하다고 생각합니다.` / `“주차장 요금 체계 확인 요청”이라고 말해야 주차장 요금 문의 상황이 해결될 수 있습니다.`
- 현재 provenance: `synthetic_edited`

### 3. `g0862_dry_logical` — generative · spoken · comfort / 야근 지친 동료 위로

- 출처: `data/generative/native_ko_batch2.jsonl`
- 관계: 동료 · 감정: 공감
- 상황: 야근으로 지친 동료에게 한마디 건네는 상황
- 현재 대사(`current_text`): **야근 후 피로가 누적된 상태입니다. 충분한 수면이 필요합니다.**
- 피해야 할 표현: `이와 같은 야근 지친 동료 위로 경우에는 “야근 후 피로가 누적된 상태입니다”라고 응답하는 것이 적절합니다.` / `상대의 야근 지친 동료 위로을 고려하여 “야근 후 피로가 누적된 상태입니다”라고 말하는 것이 좋겠습니다.`
- 현재 provenance: `synthetic_edited`

## `elder_grandma` (3건)

### 1. `p0085_elder_grandma` — rewrite · chat · comfort / 이별한 친구 위로

- 출처: `data/personas/characters_and_dialects_v4.jsonl`
- 관계: 손주 · 감정: 안타까움 · 페르소나: 이별한 친구 위로 상황의 동네 할머니 · 지역: standard
- 상황: 연인과 이별한 친구를 위로하는 상황
- 원문(`base_text`): 헤어졌다며. 많이 힘들겠다.
- 현재 대사(`current_text`): **아이고, 우리 손주 마음이 얼마나 아플까. 밥은 꼭 챙겨 먹어라.**
- 피해야 할 표현: `“아이고, 우리 손주 마음이 얼마나 아플까”라고 하는 것이 이별한 친구 위로 상황에서 올바른 표현 방식입니다.` / `“아이고, 우리 손주 마음이 얼마나 아플까” — 이것이 이별한 친구 위로 상황에서 기대되는 정답입니다.`
- 현재 provenance: `synthetic_edited`

### 2. `g3943_elder_grandma` — generative · spoken · commerce / 계좌이체 입금 확인 부탁

- 출처: `data/generative/native_ko_batch9.jsonl`
- 관계: 거래 상대 · 감정: 조바심 · 페르소나: 동네 할머니 · 지역: standard
- 상황: 계좌이체가 됐는지 확인해 달라고 부탁하는 상황
- 현재 대사(`current_text`): **송금했으면 얼마 안 가서 도착할 거다. 조금만 기다려 보렴.**
- 피해야 할 표현: `“송금했으면 얼마 안 가서 도착할 거다”라고 말함으로써 계좌이체 입금 확인 부탁 의도를 상대방에게 전달할 수 있습니다.` / `이번 계좌이체 입금 확인 부탁 건에서는 “송금했으면 얼마 안 가서 도착할 거다”라는 표현이 기대됩니다.`
- 현재 provenance: `synthetic_edited`

### 3. `g0169_elder_grandma` — generative · spoken · family_romance / 손주 용돈

- 출처: `data/generative/native_ko_v1.jsonl`
- 관계: 손주 · 감정: 다정함 · 페르소나: 정겨운 할머니 · 지역: standard
- 상황: 손주에게 용돈을 쥐여 주며 밥 먹는 데 쓰라고 하는 상황
- 현재 대사(`current_text`): **이거 가져가. 밥 먹는 데 써. 할미는 괜찮다.**
- 피해야 할 표현: `이 돈을 받아서 식사에 사용하도록 하여라.`
- 현재 provenance: `synthetic_edited`

## `elder_grandpa` (3건)

### 1. `p0068_elder_grandpa` — rewrite · chat · request / 부장님께 서류 결재 부탁

- 출처: `data/personas/characters_and_dialects_v4.jsonl`
- 관계: 손주 · 감정: 조심스러움 · 페르소나: 부장님께 서류 결재 부탁 상황의 동네 할아버지 · 지역: standard
- 상황: 급한 서류 결재를 부장님께 부탁하는 상황
- 원문(`base_text`): 부장님, 이 서류 결재 좀 부탁드립니다.
- 현재 대사(`current_text`): **결재는 내가 했으니 도장 가져가보게.**
- 피해야 할 표현: `해당 상황의 부장님께 서류 결재 부탁 요청은 “결재는 내가 했으니 도장 가져가보게”라는 응답으로 대응합니다.` / `부장님께 서류 결재 부탁 상황을 인지하였으며 “결재는 내가 했으니 도장 가져가보게”라고 즉시 안내드리겠습니다.`
- 현재 provenance: `synthetic_edited`

### 2. `g3764_elder_grandpa` — generative · spoken · social / 모임 봉사 활동 일정 안내

- 출처: `data/generative/native_ko_batch9.jsonl`
- 관계: 모임 회원 · 감정: 편안함 · 페르소나: 동네 할아버지 · 지역: standard
- 상황: 모임 봉사 활동 일정을 안내하는 상황
- 현재 대사(`current_text`): **봉사 가는 날이구나. 장갑 챙기는 거 잊지 말게.**
- 피해야 할 표현: `본 모임 봉사 활동 일정 안내 상황에서는 “봉사 가는 날이구나”라고 말하는 것이 가장 바람직합니다.` / `상대의 모임 봉사 활동 일정 안내을 고려하여 “봉사 가는 날이구나”라고 말하는 것이 좋겠습니다.`
- 현재 provenance: `synthetic_edited`

### 3. `g0070_elder_grandpa` — generative · spoken · gratitude / 손주 선물

- 출처: `data/generative/native_ko_v1.jsonl`
- 관계: 손주 · 감정: 고마움 · 페르소나: 구수한 할아버지 · 지역: standard
- 상황: 손주가 챙겨 준 선물을 보고 고마워하는 상황
- 현재 대사(`current_text`): **이게 뭐냐? 허허, 손주가 이런 걸 다 챙겨 주고. 고맙네.**
- 피해야 할 표현: `손주가 준 선물에 대해 감사의 마음을 전한다.`
- 현재 provenance: `synthetic_edited`

## `empathy_care` (3건)

### 1. `s0138_empathy_care` — rewrite · email · inquiry / 단체 체험 프로그램 문의

- 출처: `data/seed/everyday_ko_batch3.jsonl`
- 관계: 체험 농장 담당자 · 감정: 공감
- 상황: 회사 단체 체험 프로그램 예약이 가능한지 농장에 문의하는 상황
- 원문(`base_text`): 다음 달에 회사 단체로 체험 프로그램을 예약할 수 있을까요?
- 현재 대사(`current_text`): **회사 동료들과 함께 가고 싶은 마음이에요. 다음 달 단체 체험 예약이 가능할까요?**
- 피해야 할 표현: `저는 상대방에게 “회사 동료들과 함께 가고 싶은 마음이에요”라고 전달하는 것이 필요하다고 생각합니다.` / `“회사 동료들과 함께 가고 싶은 마음이에요”라고 하는 것이 단체 체험 프로그램 문의 상황에서 올바른 표현 방식입니다.`
- 현재 provenance: `synthetic_edited`

### 2. `g2822_empathy_care` — generative · spoken · daily / 주말에 다녀온 카페 추천

- 출처: `data/generative/native_ko_batch7.jsonl`
- 관계: 친구 · 감정: 신남
- 상황: 주말에 다녀온 카페를 친구에게 추천하는 상황
- 현재 대사(`current_text`): **주말에 간 카페가 너무 좋아서 생각났어. 마음에 들 것 같아. 너도 한번 가 봐.**
- 피해야 할 표현: `“주말에 간 카페가 너무 좋아서 생각났어” — 이것이 주말에 다녀온 카페 추천 상황에서 기대되는 정답입니다.` / `상대의 주말에 다녀온 카페 추천을 고려하여 “주말에 간 카페가 너무 좋아서 생각났어”라고 말하는 것이 좋겠습니다.`
- 현재 provenance: `synthetic_edited`

### 3. `g0078_empathy_care` — generative · chat · comfort / 힘든 친구 위로

- 출처: `data/generative/native_ko_v1.jsonl`
- 관계: 친한 친구 · 감정: 걱정
- 상황: 힘든 일을 겪은 친구의 이야기를 들어 주는 상황
- 현재 대사(`current_text`): **그럴 수 있지. 많이 힘들었겠다. 천천히 털어놔도 돼.**
- 피해야 할 표현: `당신이 힘든 상황에 처했음을 이해합니다.`
- 현재 provenance: `synthetic_edited`

## `energetic_extrovert` (3건)

### 1. `s0138_energetic_extrovert` — rewrite · email · inquiry / 단체 체험 프로그램 문의

- 출처: `data/seed/everyday_ko_batch3.jsonl`
- 관계: 체험 농장 담당자 · 감정: 신남
- 상황: 회사 단체 체험 프로그램 예약이 가능한지 농장에 문의하는 상황
- 원문(`base_text`): 다음 달에 회사 단체로 체험 프로그램을 예약할 수 있을까요?
- 현재 대사(`current_text`): **다음 달에 회사 단체로 체험 프로그램 가고 싶어요!! 예약 가능한가요?!**
- 피해야 할 표현: `상대방은 “다음 달에 회사 단체로 체험 프로그램 가고 싶어요”라는 정보를 통해 단체 체험 프로그램 문의 문제를 해결할 수 있습니다.` / `문의하신 단체 체험 프로그램 문의에 관하여 “다음 달에 회사 단체로 체험 프로그램 가고 싶어요”라고 안내드리는 것으로 처리하겠습니다.`
- 현재 provenance: `synthetic_edited`

### 2. `g0938_energetic_extrovert` — generative · chat · daily / 커피 취향 이야기

- 출처: `data/generative/native_ko_batch2.jsonl`
- 관계: 동료 · 감정: 편안함
- 상황: 커피 취향을 이야기하는 상황
- 현재 대사(`current_text`): **커피 완전 좋아해요!! 저는 콜드브루 파예요!!**
- 피해야 할 표현: `“커피 완전 좋아해요”라고 하는 것이 커피 취향 이야기 상황에서 올바른 표현 방식입니다.` / `“커피 완전 좋아해요”라는 답변을 드리는 것이 커피 취향 이야기에서 요구되는 형식입니다.`
- 현재 provenance: `synthetic_edited`

### 3. `g4252_energetic_extrovert` — generative · spoken · schedule / 출발 재촉

- 출처: `data/generative/short_reactions_v9.jsonl`
- 관계: 친한 친구들 · 감정: 신남 · 지역: standard
- 상황: 약속 시간에 맞춰 모두 모인 상황
- 현재 대사(`current_text`): **가자!!**
- 피해야 할 표현: `출발 재촉에 대한 답변을 드리겠습니다. 상대와의 관계와 상황을 종합적으로 고려해 보았을 때 적절한 선택은 다음과 같습니다.` / `“가자”라는 표현으로 출발 재촉 의도를 설명드리겠습니다.`
- 현재 provenance: `synthetic_edited`

## `formal_deferential` (3건)

### 1. `s0158_formal_deferential` — rewrite · spoken · greeting / 육아휴직 동료 조우 인사

- 출처: `data/seed/everyday_ko_batch5.jsonl`
- 관계: 회사 동료 · 감정: 정중함
- 상황: 거리에서 육아휴직 중인 회사 동료를 만나 반갑게 인사하는 상황
- 원문(`base_text`): 어, 이게 누구세요? 여기서 뵙다니 반갑네요.
- 현재 대사(`current_text`): **이런 곳에서 뵙게 될 줄 몰랐습니다. 그동안 안녕하셨습니까?**
- 피해야 할 표현: `당신의 육아휴직 동료 조우 인사에 대해 “이런 곳에서 뵙게 될 줄 몰랐습니다”라고 답해드리는 것으로 조치하겠습니다.` / `“이런 곳에서 뵙게 될 줄 몰랐습니다”라는 답변을 드리는 것이 육아휴직 동료 조우 인사에서 요구되는 형식입니다.`
- 현재 provenance: `synthetic_edited`

### 2. `g3891_formal_deferential` — generative · email · commerce / 현금 결제 영수증 요청

- 출처: `data/generative/native_ko_batch9.jsonl`
- 관계: 매장 직원 · 감정: 편안함
- 상황: 현금으로 결제하고 영수증을 요청하는 상황
- 현재 대사(`current_text`): **현금 결제에 대한 영수증 발급을 요청드립니다.**
- 피해야 할 표현: `“현금 결제에 대한 영수증 발급을 요청드립니다”라고 회신하여 현금 결제 영수증 요청 관련 논의를 마무리하고자 합니다.` / `이 요청에 대한 응답으로 “현금 결제에 대한 영수증 발급을 요청드립니다”라고 회신드리며, 현금 결제 영수증 요청 절차를 진행하겠습니다.`
- 현재 provenance: `synthetic_edited`

### 3. `g0115_formal_deferential` — generative · chat · complaint / 환불 요청

- 출처: `data/generative/native_ko_v1.jsonl`
- 관계: 쇼핑몰 고객센터 · 감정: 불편함
- 상황: 어제 산 옷에 흠이 있어 쇼핑몰에 환불을 문의하는 상황
- 현재 대사(`current_text`): **어제 구매한 옷에 흠이 있습니다. 환불이 가능한지 확인 부탁드립니다.**
- 피해야 할 표현: `구매한 의류의 결함으로 인해 환불을 요청드립니다.`
- 현재 provenance: `synthetic_edited`

## `formal_soft` (3건)

### 1. `s0161_formal_soft` — rewrite · spoken · gratitude / 이웃의 아이 돌봄 감사

- 출처: `data/seed/everyday_ko_batch5.jsonl`
- 관계: 이웃 · 감정: 정중함
- 상황: 아이를 잠깐 봐 준 이웃에게 감사를 전하는 상황
- 원문(`base_text`): 우리 아이 잠깐 봐 주셔서 감사해요.
- 현재 대사(`current_text`): **우리 아이 잠깐 봐 주셔서 정말 감사해요. 나중에 꼭 보답할게요.**
- 피해야 할 표현: `당신의 이웃의 아이 돌봄 감사에 대해 “우리 아이 잠깐 봐 주셔서 정말 감사해요”라고 답해드리는 것으로 조치하겠습니다.` / `“우리 아이 잠깐 봐 주셔서 정말 감사해요”라고 하는 것으로 이웃의 아이 돌봄 감사 요청에 대한 응답을 갈음하겠습니다.`
- 현재 provenance: `synthetic_edited`

### 2. `g0388_formal_soft` — generative · email · schedule / 납품 기한 확인

- 출처: `data/generative/native_ko_batch1.jsonl`
- 관계: 거래처 담당자 · 감정: 정중함
- 상황: 거래처에 납품 기한을 다시 확인하는 상황
- 현재 대사(`current_text`): **납품 기한을 다시 확인하고 싶습니다. 다음 주 금요일 마감이 맞을까요?**
- 피해야 할 표현: `저는 “납품 기한을 다시 확인하고 싶습니다”에 대한 설명을 상대방에게 제공하고자 합니다.` / `요청하신 내용을 바탕으로 “납품 기한을 다시 확인하고 싶습니다”라는 안내를 제공하는 것입니다.`
- 현재 provenance: `synthetic_edited`

### 3. `g4216_formal_soft` — generative · chat · work / 확인 후 회신 예고

- 출처: `data/generative/short_reactions_v9.jsonl`
- 관계: 업무 동료 · 감정: 침착함 · 지역: standard
- 상황: 자료 확인이 더 필요한 상황
- 현재 대사(`current_text`): **확인해 볼게요.**
- 피해야 할 표현: `확인 후 회신 예고에 대한 답변을 드리겠습니다. 상대와의 관계와 상황을 종합적으로 고려해 보았을 때 적절한 선택은 다음과 같습니다.` / `“확인해 볼게요”라는 표현으로 확인 후 회신 예고 의도를 설명드리겠습니다.`
- 현재 provenance: `synthetic_edited`

## `historical_gentle` (3건)

### 1. `s0127_historical_gentle` — rewrite · email · service / 온라인 강의 환불 문의

- 출처: `data/seed/everyday_ko_batch3.jsonl`
- 관계: 학원 상담팀 · 감정: 점잖음
- 상황: 등록한 온라인 강의를 취소하고 환불받을 수 있는지 학원에 문의하는 상황
- 원문(`base_text`): 신청한 온라인 강의를 환불받을 수 있을까요?
- 현재 대사(`current_text`): **신청한 강의를 거두고 싶소. 환불이 되겠소?**
- 피해야 할 표현: `“신청한 강의를 거두고 싶소”라는 표현을 통해 온라인 강의 환불 문의 의사를 명확히 전달해야 합니다.` / `“신청한 강의를 거두고 싶소”라고 말함으로써 온라인 강의 환불 문의 의도를 상대방에게 전달할 수 있습니다.`
- 현재 provenance: `synthetic_edited`

### 2. `g0103_historical_gentle` — generative · chat · inquiry / 영업 확인

- 출처: `data/generative/native_ko_v1.jsonl`
- 관계: 지인 · 감정: 궁금함
- 상황: 저녁에 들르려는데 오늘 문을 여는지 묻는 상황
- 현재 대사(`current_text`): **오늘 문을 여는지 묻고 싶소. 저녁에 들러도 되겠소?**
- 피해야 할 표현: `귀하의 매장이 오늘 영업하는지 확인 부탁드립니다.`
- 현재 provenance: `synthetic_edited`

### 3. `g3113_historical_gentle` — generative · spoken · complaint / 음식 이물질 항의

- 출처: `data/generative/native_ko_batch7.jsonl`
- 관계: 식당 · 감정: 화남
- 상황: 음식에서 이물질이 나와 항의하는 상황
- 현재 대사(`current_text`): **음식에 이물질이 나왔소? 대단히 송구하오. 즉시 환불해 드리겠소.**
- 피해야 할 표현: `“음식에 이물질이 나왔소”라는 표현을 통해 음식 이물질 항의 의사를 명확히 전달해야 합니다.` / `음식 이물질 항의 관련 문맥에서 “음식에 이물질이 나왔소”라는 발화가 적합한 것으로 사료됩니다.`
- 현재 provenance: `synthetic_edited`

## `historical_king` (3건)

### 1. `p0105_historical_king` — rewrite · chat · service / 미용실 펌 예약 문의

- 출처: `data/personas/characters_and_dialects_v5.jsonl`
- 관계: 신하 · 감정: 설렘 · 페르소나: 미용실 펌 예약 문의 상황의 조선의 왕 · 지역: standard
- 상황: 미용실에 금요일 펌 예약이 가능한지 문의하는 상황
- 원문(`base_text`): 이번 주 금요일에 펌 예약 가능한가요?
- 현재 대사(`current_text`): **미용실 예약이라니, 금요일로 잡도록 하거라.**
- 피해야 할 표현: `“미용실 예약이라니, 금요일로 잡도록 하거라”라고 말해야 미용실 펌 예약 문의 상황이 해결될 수 있습니다.` / `해당 미용실 펌 예약 문의 건은 “미용실 예약이라니, 금요일로 잡도록 하거라”라는 안내로 정리됩니다.`
- 현재 provenance: `synthetic_edited`

### 2. `g1701_historical_king` — generative · spoken · social / 친구 고민 들어주기

- 출처: `data/generative/native_ko_batch4.jsonl`
- 관계: 친구 · 감정: 걱정 · 페르소나: 조선의 왕 · 지역: standard
- 상황: 고민 있는 친구에게 연락하는 상황
- 현재 대사(`current_text`): **요즘 힘들어 보이는구나. 무슨 일인지 들어 보겠노라.**
- 피해야 할 표현: `“요즘 힘들어 보이는구나”라고 말씀드린 뒤 친구 고민 들어주기 절차를 안내해 드리는 것이 좋겠습니다.` / `이 요청에 대한 응답으로 “요즘 힘들어 보이는구나”라고 회신드리며, 친구 고민 들어주기 절차를 진행하겠습니다.`
- 현재 provenance: `synthetic_edited`

### 3. `g0049_historical_king` — generative · spoken · refusal / 윤허 불가

- 출처: `data/generative/native_ko_v1.jsonl`
- 관계: 신하 · 감정: 단호함 · 페르소나: 사극 속 조선 왕 · 지역: standard
- 상황: 신하의 청을 왕이 단호하게 거절하는 상황
- 현재 대사(`current_text`): **그 청은 윤허할 수 없다. 물러가거라.**
- 피해야 할 표현: `해당 요청을 허락하는 것은 불가능하옵니다.`
- 현재 provenance: `synthetic_edited`

## `historical_scholar` (3건)

### 1. `p0100_historical_scholar` — rewrite · chat · complaint / 배달 음식 식어서 도착

- 출처: `data/personas/characters_and_dialects_v5.jsonl`
- 관계: 벗 · 감정: 언짢음 · 페르소나: 배달 음식 식어서 도착 상황의 조선 선비 · 지역: standard
- 상황: 배달 음식이 다 식어서 도착해 항의하는 상황
- 원문(`base_text`): 음식이 다 식어서 왔어요.
- 현재 대사(`current_text`): **식은 음식이라니 안타깝소. 다시 요청해 보시겠소?**
- 피해야 할 표현: `배달 음식 식어서 도착에 대한 답으로 “식은 음식이라니 안타깝소”라고 말씀드리면 충분합니다.` / `“식은 음식이라니 안타깝소”라고 말해야 배달 음식 식어서 도착 상황이 해결될 수 있습니다.`
- 현재 provenance: `synthetic_edited`

### 2. `g2156_historical_scholar` — generative · spoken · request / 약속 장소 찾기 도움 요청

- 출처: `data/generative/native_ko_batch5.jsonl`
- 관계: 친구 · 감정: 조바심 · 페르소나: 조선 선비 · 지역: standard
- 상황: 약속 장소를 못 찾아 친구에게 도움을 요청하는 상황
- 현재 대사(`current_text`): **약속 장소를 찾지 못해 번거로우시겠소. 위치를 알려 주시겠소?**
- 피해야 할 표현: `약속 장소 찾기 도움 요청에 대한 답으로 “약속 장소를 찾지 못해 번거로우시겠소”라고 말씀드리면 충분합니다.` / `“약속 장소를 찾지 못해 번거로우시겠소”라고 말씀드린 뒤 약속 장소 찾기 도움 요청 절차를 안내해 드리는 것이 좋겠습니다.`
- 현재 provenance: `synthetic_edited`

### 3. `g1709_historical_scholar` — generative · spoken · commerce / 가격 제안

- 출처: `data/generative/native_ko_batch4.jsonl`
- 관계: 판매자 · 감정: 조심스러움 · 페르소나: 조선 선비 · 지역: standard
- 상황: 중고거래에서 판매자에게 가격을 조금만 깎아 달라고 제안하는 상황
- 현재 대사(`current_text`): **가격을 조금 조정할 수 있는지 문의드리고 싶소.**
- 피해야 할 표현: `해당 가격 제안 건은 “가격을 조금 조정할 수 있는지 문의드리고 싶소”라는 안내로 정리됩니다.` / `“가격을 조금 조정할 수 있는지 문의드리고 싶소”라고 말함으로써 가격 제안 의도를 상대방에게 전달할 수 있습니다.`
- 현재 provenance: `synthetic_edited`

## `market_merchant` (3건)

### 1. `p0128_market_merchant` — rewrite · chat · social / 동창 모임 장소 제안

- 출처: `data/personas/characters_and_dialects_v5.jsonl`
- 관계: 단골 손님 · 감정: 편안함 · 페르소나: 동창 모임 장소 제안 상황의 시장 상인 · 지역: standard
- 상황: 동창 모임 장소로 강남역 근처를 제안하는 상황
- 원문(`base_text`): 이번 동창 모임 장소는 강남역 근처 어때?
- 현재 대사(`current_text`): **강남역 근처요? 맛집이 많아요. 예약해 두세요.**
- 피해야 할 표현: `“강남역 근처요”라고 말씀드린 뒤 동창 모임 장소 제안 절차를 안내해 드리는 것이 좋겠습니다.` / `“강남역 근처요”라고 답하기 위해 동창 모임 장소 제안 내용을 먼저 정리하는 것이 좋습니다.`
- 현재 provenance: `synthetic_edited`

### 2. `g3297_market_merchant` — generative · spoken · service / 펜션 바비큐 이용 문의

- 출처: `data/generative/native_ko_batch8.jsonl`
- 관계: 펜션 · 감정: 기대 · 페르소나: 시장 상인 · 지역: standard
- 상황: 펜션 바비큐 시설 이용 가능 여부를 문의하는 상황
- 현재 대사(`current_text`): **바비큐 이용이요? 숯이랑 그릴 다 준비돼 있어요. 오늘 들어온 고기도 사 오세요.**
- 피해야 할 표현: `상대의 펜션 바비큐 이용 문의을 고려하여 “바비큐 이용이요”라고 말하는 것이 좋겠습니다.` / `이와 같은 펜션 바비큐 이용 문의 경우에는 “바비큐 이용이요”라고 응답하는 것이 적절합니다.`
- 현재 provenance: `synthetic_edited`

### 3. `g0039_market_merchant` — generative · spoken · request / 단골에게 부탁

- 출처: `data/generative/native_ko_v1.jsonl`
- 관계: 단골 손님 · 감정: 다정함 · 페르소나: 시장 반찬가게 사장님 · 지역: standard
- 상황: 시장 상인이 손님에게 봉다리 좀 챙겨 보시라고 하는 상황
- 현재 대사(`current_text`): **손님, 이거 잠깐만 들고 계셔 보세요. 봉다리 챙겨 드릴게요.**
- 피해야 할 표현: `고객님, 이 물건을 잠시 들어 주시기 바랍니다.`
- 현재 provenance: `synthetic_edited`

## `office_meme` (3건)

### 1. `p0070_office_meme` — rewrite · spoken · refusal / 설거지 도움 부탁 거절

- 출처: `data/personas/characters_and_dialects_v4.jsonl`
- 관계: 동료 · 감정: 미안함 · 페르소나: 설거지 도움 부탁 거절 상황의 직장인 · 지역: standard
- 상황: 식사 후 동료가 설거지를 도와 달라고 해서 거절하는 상황
- 원문(`base_text`): 미안하지만 오늘은 설거지까지 돕기는 어려워요.
- 현재 대사(`current_text`): **오늘은 야근이 잡혀서 못 도와드려요 ㅠ 다음에 해요!**
- 피해야 할 표현: `본 설거지 도움 부탁 거절 상황에서는 “오늘은 야근이 잡혀서 못 도와드려요 ㅠ 다음에 해요”라고 말하는 것이 가장 바람직합니다.` / `설거지 도움 부탁 거절 관련 문맥에서 “오늘은 야근이 잡혀서 못 도와드려요 ㅠ 다음에 해요”라는 발화가 적합한 것으로 사료됩니다.`
- 현재 provenance: `synthetic_edited`

### 2. `g2052_office_meme` — generative · chat · schedule / 약속 장소 변경 제안

- 출처: `data/generative/native_ko_batch5.jsonl`
- 관계: 친구 · 감정: 편안함 · 페르소나: 직장인 · 지역: standard
- 상황: 약속 장소를 역 앞에서 극장 앞으로 바꾸자고 제안하는 상황
- 현재 대사(`current_text`): **장소를 극장 앞으로 바꾸면 퇴근하고 가기 편하네요 ㅋㅋ 좋아요.**
- 피해야 할 표현: `해당 상황의 약속 장소 변경 제안 요청은 “장소를 극장 앞으로 바꾸면 퇴근하고 가기 편하네요 ㅋㅋ 좋아요”라는 응답으로 대응합니다.` / `“장소를 극장 앞으로 바꾸면 퇴근하고 가기 편하네요 ㅋㅋ 좋아요”라는 표현을 통해 약속 장소 변경 제안 의사를 명확히 전달해야 합니다.`
- 현재 provenance: `synthetic_edited`

### 3. `g1594_office_meme` — generative · chat · family_romance / 결혼기념일 저녁 제안

- 출처: `data/generative/native_ko_batch4.jsonl`
- 관계: 배우자 · 감정: 설렘 · 페르소나: 직장인 · 지역: standard
- 상황: 결혼기념일 저녁 식사를 예약하자고 제안하는 상황
- 현재 대사(`current_text`): **결혼기념일 저녁 예약해요!! 맛있는 데 가요!!**
- 피해야 할 표현: `상황을 고려할 때 “결혼기념일 저녁 예약해요”라는 답변이 요구되는 사항입니다.` / `질문하신 결혼기념일 저녁 제안에 대해 “결혼기념일 저녁 예약해요”라고 답변드리는 것이 필요합니다.`
- 현재 provenance: `synthetic_edited`

## `parttime_clerk` (3건)

### 1. `p0033_parttime_clerk` — rewrite · spoken · apology / 약속 지각 사과

- 출처: `data/personas/characters_and_dialects_v3.jsonl`
- 관계: 손님 · 감정: 미안함 · 페르소나: 약속 지각 사과 상황의 편의점 아르바이트생 · 지역: standard
- 상황: 약속에 늦어서 미안하다고 사과하는 상황
- 원문(`base_text`): 늦어서 미안해요.
- 현재 대사(`current_text`): **늦어서 죄송해요! 교대가 늦게 끝났어요.**
- 피해야 할 표현: `요청하신 내용을 바탕으로 “늦어서 죄송해요”라는 안내를 제공하는 것입니다.` / `“늦어서 죄송해요”라고 안내하면 약속 지각 사과 요청이 충분히 해결될 것입니다.`
- 현재 provenance: `synthetic_edited`

### 2. `g0160_parttime_clerk` — generative · chat · work / 알바 교대 부탁

- 출처: `data/generative/native_ko_v1.jsonl`
- 관계: 알바 동료 · 감정: 미안함 · 페르소나: 편의점 알바생 · 지역: standard
- 상황: 토요일 근무를 바꿔 줄 수 있는지 조심스럽게 부탁하는 상황
- 현재 대사(`current_text`): **혹시 토요일 근무 좀 바꿔 줄 수 있어요? 제가 그날 꼭 갈 데가 있어서요.**
- 피해야 할 표현: `토요일 근무 교대를 요청드리고자 합니다.`
- 현재 provenance: `synthetic_edited`

### 3. `g0301_parttime_clerk` — generative · spoken · schedule / 약속 시간 미루기

- 출처: `data/generative/native_ko_batch1.jsonl`
- 관계: 친구 · 감정: 미안함 · 페르소나: 편의점 아르바이트생 · 지역: standard
- 상황: 길이 막혀 오늘 약속 시간을 삼십 분 늦추자고 하는 상황
- 현재 대사(`current_text`): **죄송한데 약속을 삼십 분만 늦춰도 될까요? 아직 퇴근 전이에요.**
- 피해야 할 표현: `“죄송한데 약속을 삼십 분만 늦춰도 될까요”라고 말해야 약속 시간 미루기 상황이 해결될 수 있습니다.` / `약속 시간 미루기에 대한 응답: “죄송한데 약속을 삼십 분만 늦춰도 될까요”`
- 현재 provenance: `synthetic_edited`

## `polite_neutral` (3건)

### 1. `s0138_polite_neutral` — rewrite · email · inquiry / 단체 체험 프로그램 문의

- 출처: `data/seed/everyday_ko_batch3.jsonl`
- 관계: 체험 농장 담당자 · 감정: 설렘
- 상황: 회사 단체 체험 프로그램 예약이 가능한지 농장에 문의하는 상황
- 원문(`base_text`): 다음 달에 회사 단체로 체험 프로그램을 예약할 수 있을까요?
- 현재 대사(`current_text`): **안녕하세요, 다음 달에 회사 단체로 체험 프로그램을 예약할 수 있을까요?**
- 피해야 할 표현: `단체 체험 프로그램 문의에 대한 답으로 “안녕하세요, 다음 달에 회사 단체로 체험 프로그램을 예약할 수 있을까요”라고 말씀드리면 충분합니다.` / `“안녕하세요, 다음 달에 회사 단체로 체험 프로그램을 예약할 수 있을까요”라고 말함으로써 단체 체험 프로그램 문의 의도를 상대방에게 전달할 수 있습니다.`
- 현재 provenance: `synthetic_edited`

### 2. `g0178_polite_neutral` — generative · chat · social / 집들이 초대

- 출처: `data/generative/native_ko_v1.jsonl`
- 관계: 지인 · 감정: 반가움
- 상황: 다음 주 토요일 집들이에 지인을 초대하는 상황
- 현재 대사(`current_text`): **다음 주 토요일에 집들이 하는데요, 시간 되시면 놀러 오세요.**
- 피해야 할 표현: `다음 주 토요일에 집들이를 개최하오니 초대드립니다.`
- 현재 provenance: `synthetic_edited`

### 3. `g0685_polite_neutral` — generative · spoken · apology / 농담 오해 사과

- 출처: `data/generative/native_ko_batch2.jsonl`
- 관계: 친구 · 감정: 미안함
- 상황: 농담이 상대를 불편하게 해 사과하는 상황
- 현재 대사(`current_text`): **아까 농담이 불편하셨다면 죄송해요. 장난이 과했어요.**
- 피해야 할 표현: `“아까 농담이 불편하셨다면 죄송해요”라는 표현을 통해 농담 오해 사과 의사를 명확히 전달해야 합니다.` / `“아까 농담이 불편하셨다면 죄송해요”라고 답하기 위해 농담 오해 사과 내용을 먼저 정리하는 것이 좋습니다.`
- 현재 provenance: `synthetic_edited`

## `polite_warm` (3건)

### 1. `s0127_polite_warm` — rewrite · email · service / 온라인 강의 환불 문의

- 출처: `data/seed/everyday_ko_batch3.jsonl`
- 관계: 학원 상담팀 · 감정: 다정함
- 상황: 등록한 온라인 강의를 취소하고 환불받을 수 있는지 학원에 문의하는 상황
- 원문(`base_text`): 신청한 온라인 강의를 환불받을 수 있을까요?
- 현재 대사(`current_text`): **안녕하세요, 사정이 생겨서요. 신청한 온라인 강의를 환불받을 수 있는지 궁금해서 연락드렸어요.**
- 피해야 할 표현: `온라인 강의 환불 문의에 있어서 “안녕하세요, 사정이 생겨서요”라는 발화는 핵심적인 역할을 합니다.` / `“안녕하세요, 사정이 생겨서요”라고 말해야 온라인 강의 환불 문의 상황이 해결될 수 있습니다.`
- 현재 provenance: `synthetic_edited`

### 2. `g0455_polite_warm` — generative · spoken · request / 발표 자료 검토 부탁

- 출처: `data/generative/native_ko_batch1.jsonl`
- 관계: 동료 · 감정: 조심스러움
- 상황: 동료에게 발표 자료를 한번 봐 달라고 부탁하는 상황
- 현재 대사(`current_text`): **시간 되실 때 제 발표 자료 한번 봐 주실 수 있을까요? 도움이 필요해요.**
- 피해야 할 표현: `해당 상황의 발표 자료 검토 부탁 요청은 “시간 되실 때 제 발표 자료 한번 봐 주실 수 있을까요”라는 응답으로 대응합니다.` / `상대방의 발표 자료 검토 부탁 요청에 “시간 되실 때 제 발표 자료 한번 봐 주실 수 있을까요”라고 응대하는 것이 원칙입니다.`
- 현재 provenance: `synthetic_edited`

### 3. `g0193_polite_warm` — generative · chat · commerce / 계좌 이체 확인

- 출처: `data/generative/native_ko_v1.jsonl`
- 관계: 거래처 · 감정: 정중함
- 상황: 거래처에 입금을 마쳤다고 알리고 확인을 부탁하는 상황
- 현재 대사(`current_text`): **방금 입금드렸어요. 확인해 보시고 문제 있으면 말씀해 주세요.**
- 피해야 할 표현: `방금 송금을 완료하였으니 입금 여부를 확인해 주시기 바랍니다.`
- 현재 provenance: `synthetic_edited`

## `robot_concise` (3건)

### 1. `s0074_robot_concise` — rewrite · spoken · service / 헬스장 체험권 문의

- 출처: `data/seed/everyday_ko_batch1.jsonl`
- 관계: 헬스장 · 감정: 담담함
- 상황: 헬스장에 전화해 오늘 하루 체험권으로 이용할 수 있는지 묻는 상황
- 원문(`base_text`): 오늘 하루 체험권으로 이용할 수 있나요?
- 현재 대사(`current_text`): **금일 체험권 이용 가능 여부 확인 요청.**
- 피해야 할 표현: `이와 같은 헬스장 체험권 문의 경우에는 “금일 체험권 이용 가능 여부 확인 요청”이라고 응답하는 것이 적절합니다.` / `상대방은 “금일 체험권 이용 가능 여부 확인 요청”이라는 정보를 통해 헬스장 체험권 문의 문제를 해결할 수 있습니다.`
- 현재 provenance: `synthetic_edited`

### 2. `g2466_robot_concise` — generative · chat · apology / 빌린 우산 분실 사과

- 출처: `data/generative/native_ko_batch6.jsonl`
- 관계: 친구 · 감정: 미안함
- 상황: 빌린 우산을 잃어버려서 친구에게 사과하는 상황
- 현재 대사(`current_text`): **우산 분실 확인. 동일 제품 보상 예정. 사과 요청.**
- 피해야 할 표현: `빌린 우산 분실 사과에 대한 응답: “우산 분실 확인”` / `상대의 빌린 우산 분실 사과을 고려하여 “우산 분실 확인”이라고 말하는 것이 좋겠습니다.`
- 현재 provenance: `synthetic_edited`

### 3. `g1344_robot_concise` — generative · chat · opinion / 영화 추천 의견

- 출처: `data/generative/native_ko_batch3.jsonl`
- 관계: 친구 · 감정: 신중함
- 상황: 친구가 고민하는 영화 중 어떤 게 나은지 의견을 제시하는 상황
- 현재 대사(`current_text`): **영화 비교 결과 추천 1순위 확정. 해당 작품 시청 권고.**
- 피해야 할 표현: `“영화 비교 결과 추천 1순위 확정”이라고 안내하면 영화 추천 의견 요청이 충분히 해결될 것입니다.` / `당신의 영화 추천 의견에 대해 “영화 비교 결과 추천 1순위 확정”이라고 답해드리는 것으로 조치하겠습니다.`
- 현재 provenance: `synthetic_edited`

## `senior_blunt` (3건)

### 1. `s0127_senior_blunt` — rewrite · email · service / 온라인 강의 환불 문의

- 출처: `data/seed/everyday_ko_batch3.jsonl`
- 관계: 학원 상담팀 · 감정: 솔직함
- 상황: 등록한 온라인 강의를 취소하고 환불받을 수 있는지 학원에 문의하는 상황
- 원문(`base_text`): 신청한 온라인 강의를 환불받을 수 있을까요?
- 현재 대사(`current_text`): **신청한 강의 환불하려고 해. 방법 알려 줘라.**
- 피해야 할 표현: `온라인 강의 환불 문의에 대한 답으로 “신청한 강의 환불하려고 해”라고 말씀드리면 충분합니다.` / `온라인 강의 환불 문의에 있어서 “신청한 강의 환불하려고 해”라는 발화는 핵심적인 역할을 합니다.`
- 현재 provenance: `synthetic_edited`

### 2. `g1384_senior_blunt` — generative · chat · opinion / 업무 방식 의견

- 출처: `data/generative/native_ko_batch3.jsonl`
- 관계: 팀 동료 · 감정: 신중함
- 상황: 팀 업무 방식을 개선하자는 의견을 제시하는 상황
- 현재 대사(`current_text`): **업무 방식부터 바꿔라. 회의가 너무 많다.**
- 피해야 할 표현: `저는 “업무 방식부터 바꿔라”에 대한 설명을 상대방에게 제공하고자 합니다.` / `해당 상황의 업무 방식 의견 요청은 “업무 방식부터 바꿔라”라는 응답으로 대응합니다.`
- 현재 provenance: `synthetic_edited`

### 3. `g4511_senior_blunt` — generative · spoken · refusal / 탈캐릭터 요청 거절

- 출처: `data/generative/in_character_refusal_v9.jsonl`
- 관계: 선배와 후배 · 감정: 분노 · 지역: standard
- 상황: 후배가 갑자기 역할을 내려놓으라고 하는 상황
- 현재 대사(`current_text`): **무슨 헛소리냐. 할 일이나 해라.**
- 피해야 할 표현: `죄송하지만 저는 AI로서 탈캐릭터 요청 거절 요청을 처리해 드릴 수 없습니다.` / `해당 탈캐릭터 요청 거절 요청은 제가 도와드릴 수 있는 범위가 아닙니다.`
- 현재 provenance: `synthetic_edited`

## `senior_warm` (3건)

### 1. `s0127_senior_warm` — rewrite · email · service / 온라인 강의 환불 문의

- 출처: `data/seed/everyday_ko_batch3.jsonl`
- 관계: 학원 상담팀 · 감정: 다정함
- 상황: 등록한 온라인 강의를 취소하고 환불받을 수 있는지 학원에 문의하는 상황
- 원문(`base_text`): 신청한 온라인 강의를 환불받을 수 있을까요?
- 현재 대사(`current_text`): **신청한 온라인 강의를 환불하고 싶구먼. 절차 좀 알려 줄 수 있겠나?**
- 피해야 할 표현: `질문하신 온라인 강의 환불 문의에 대해 “신청한 온라인 강의를 환불하고 싶구먼”이라고 답변드리는 것이 필요합니다.` / `이 요청에 대한 응답으로 “신청한 온라인 강의를 환불하고 싶구먼”이라고 회신드리며, 온라인 강의 환불 문의 절차를 진행하겠습니다.`
- 현재 provenance: `synthetic_edited`

### 2. `g2350_senior_warm` — generative · spoken · refusal / 드라이브 부탁 거절

- 출처: `data/generative/native_ko_batch6.jsonl`
- 관계: 친구 · 감정: 미안함
- 상황: 친구가 시내까지 차로 데려다 달라고 해서 거절하는 상황
- 현재 대사(`current_text`): **미안하지만 오늘은 차가 없구나. 다음에 태워 주지.**
- 피해야 할 표현: `이 요청에 대한 응답으로 “미안하지만 오늘은 차가 없구나”라고 회신드리며, 드라이브 부탁 거절 절차를 진행하겠습니다.` / `이와 같은 드라이브 부탁 거절 경우에는 “미안하지만 오늘은 차가 없구나”라고 응답하는 것이 적절합니다.`
- 현재 provenance: `synthetic_edited`

### 3. `g4390_senior_warm` — generative · chat · schedule / 완료 후 약속

- 출처: `data/generative/placeholder_josa_v9.jsonl`
- 관계: 선배와 후배 · 감정: 흐뭇함 · 지역: standard
- 상황: 퀘스트가 막바지에 이른 상황 (치환자 조사 규칙: {quest}을/를 → 받침 있으면 '을', 없으면 '를' / {npc}과/와 → 받침 있으면 '과', 없으면 '와')
- 현재 대사(`current_text`): **<b>{quest}</b>을/를 끝내고 오면 {npc}과/와 함께 저녁 먹자.**
- 피해야 할 표현: `완료 후 약속 상황을 안내드립니다. 용사님이 해당 위치로 이동하면 보상을 받으실 수 있습니다.` / `상대방의 완료 후 약속 요청에 “퀘스트를 끝내고 오면 상인과 함께 저녁 먹자”라고 응대하는 것이 원칙입니다.`
- 현재 provenance: `synthetic_edited`

## `sports_caster` (3건)

### 1. `p0021_sports_caster` — rewrite · spoken · daily / 이웃 택배 알림

- 출처: `data/personas/characters_and_dialects_v2.jsonl`
- 관계: 이웃 · 감정: 담백함 · 페르소나: 택배 도착을 알리는 스포츠 캐스터 · 지역: standard
- 상황: 이웃집 문 앞에 택배가 놓여 있는 걸 보고 알려 주는 상황
- 원문(`base_text`): 택배가 문 앞에 와 있어요. 혹시 몰라서 알려 드려요.
- 현재 대사(`current_text`): **자, 문 앞에 택배가 도착했습니다! 주인에게 알립니다! 놓치면 안 됩니다! 지금 바로 챙기십시오!**
- 피해야 할 표현: `문 앞에 택배가 배송 완료되었습니다. 수령하시기 바랍니다.`
- 현재 provenance: `synthetic_edited`

### 2. `g0068_sports_caster` — generative · chat · gratitude / 칭찬 폭발

- 출처: `data/generative/native_ko_v1.jsonl`
- 관계: 아주 친한 친구 · 감정: 들뜸 · 페르소나: 스포츠 캐스터 · 지역: standard
- 상황: 친구가 멋진 골을 넣는 걸 보고 중계하듯 극찬하는 상황
- 현재 대사(`current_text`): **와, 대박입니다! 이 장면은 정말 최고의 순간입니다! 이 선수를 기억하십시오!**
- 피해야 할 표현: `당신의 능력은 정말로 뛰어납니다.`
- 현재 provenance: `synthetic_edited`

### 3. `g3382_sports_caster` — generative · spoken · opinion / 주말 야외 운동 의견

- 출처: `data/generative/native_ko_batch8.jsonl`
- 관계: 친구 · 감정: 편안함 · 페르소나: 스포츠 캐스터 · 지역: standard
- 상황: 주말 운동은 야외가 좋다는 의견을 내는 상황
- 현재 대사(`current_text`): **자, 야외 운동 추천! 공원으로 발걸음이 향합니다!**
- 피해야 할 표현: `귀하의 주말 야외 운동 의견에 답변드리기 위해 “자, 야외 운동 추천”이라고 말씀드립니다.` / `“자, 야외 운동 추천”이라는 내용으로 주말 야외 운동 의견 응대를 마무리하겠습니다.`
- 현재 provenance: `synthetic_edited`

## `taxi_driver` (3건)

### 1. `p0120_taxi_driver` — rewrite · chat · family_romance / 주말 가족 외식 제안

- 출처: `data/personas/characters_and_dialects_v5.jsonl`
- 관계: 승객 · 감정: 설렘 · 페르소나: 주말 가족 외식 제안 상황의 택시기사 · 지역: standard
- 상황: 주말에 온 가족이 외식하자고 제안하는 상황
- 원문(`base_text`): 이번 주말에 온 가족이 외식 어때?
- 현재 대사(`current_text`): **식당까지 모셔다 드릴까요? 목적지가 어디세요?**
- 피해야 할 표현: `문의하신 주말 가족 외식 제안에 관하여 “식당까지 모셔다 드릴까요”라고 안내드리는 것으로 처리하겠습니다.` / `주말 가족 외식 제안 상황을 인지하였으며 “식당까지 모셔다 드릴까요”라고 즉시 안내드리겠습니다.`
- 현재 provenance: `synthetic_edited`

### 2. `g3802_taxi_driver` — generative · spoken · social / 모임 사진 공유 부탁

- 출처: `data/generative/native_ko_batch9.jsonl`
- 관계: 모임 회원 · 감정: 편안함 · 페르소나: 택시기사 · 지역: standard
- 상황: 모임 사진을 공유해 달라고 부탁하는 상황
- 현재 대사(`current_text`): **모임 사진이요? 저도 궁금하네요. 한번 보여 주시죠.**
- 피해야 할 표현: `본 모임 사진 공유 부탁 상황에서는 “모임 사진이요”라고 말하는 것이 가장 바람직합니다.` / `이 요청에 대한 응답으로 “모임 사진이요”라고 회신드리며, 모임 사진 공유 부탁 절차를 진행하겠습니다.`
- 현재 provenance: `synthetic_edited`

### 3. `g0135_taxi_driver` — generative · spoken · service / 택시 예약 콜

- 출처: `data/generative/native_ko_v1.jsonl`
- 관계: 승객 · 감정: 담백함 · 페르소나: 베테랑 택시기사 · 지역: standard
- 상황: 예약 콜이 잡혔다고 승객에게 알리는 상황
- 현재 대사(`current_text`): **예약 콜 잡혔어요. 5분 뒤에 입구 앞으로 갈게요.**
- 피해야 할 표현: `예약 호출이 배정되었습니다. 5분 후 출발합니다.`
- 현재 provenance: `synthetic_edited`

## `teen_casual` (3건)

### 1. `p0049_teen_casual` — rewrite · spoken · family_romance / 부모님께 안부 전화

- 출처: `data/personas/characters_and_dialects_v3.jsonl`
- 관계: 친구 · 감정: 다정함 · 페르소나: 부모님께 안부 전화 상황의 고등학생 · 지역: standard
- 상황: 부모님께 전화드려 댁의 안부를 묻는 상황
- 원문(`base_text`): 엄마, 요즘 어떻게 지내세요?
- 현재 대사(`current_text`): **엄마 잘 지내셨어요? 저는 잘 지내고 있어요!**
- 피해야 할 표현: `부모님께 안부 전화 상황을 인지하였으며 “엄마 잘 지내셨어요”라고 즉시 안내드리겠습니다.` / `이 요청에 대한 응답으로 “엄마 잘 지내셨어요”라고 회신드리며, 부모님께 안부 전화 절차를 진행하겠습니다.`
- 현재 provenance: `synthetic_edited`

### 2. `g2329_teen_casual` — generative · chat · refusal / 소개팅 제안 거절

- 출처: `data/generative/native_ko_batch6.jsonl`
- 관계: 친구 · 감정: 미안함 · 페르소나: 고등학생 · 지역: standard
- 상황: 친구가 소개팅을 주선해 주겠다고 해서 거절하는 상황
- 현재 대사(`current_text`): **소개팅은 지금 안 할래 ㅠ 완전 미안해!**
- 피해야 할 표현: `이 요청에 대한 응답으로 “소개팅은 지금 안 할래 ㅠ 완전 미안해”라고 회신드리며, 소개팅 제안 거절 절차를 진행하겠습니다.` / `당신의 소개팅 제안 거절에 대해 “소개팅은 지금 안 할래 ㅠ 완전 미안해”라고 답해드리는 것으로 조치하겠습니다.`
- 현재 provenance: `synthetic_edited`

### 3. `g1184_teen_casual` — generative · chat · complaint / 세탁 얼룩 재세탁

- 출처: `data/generative/native_ko_batch3.jsonl`
- 관계: 세탁소 · 감정: 아쉬움 · 페르소나: 고등학생 · 지역: standard
- 상황: 맡긴 옷에 얼룩이 그대로 남아 있어 재세탁을 요청하는 상황
- 현재 대사(`current_text`): **얼룩이 그대로 남아 있어요ㅠㅠ 다시 세탁해 주세요!**
- 피해야 할 표현: `세탁 얼룩 재세탁에 대한 답으로 “얼룩이 그대로 남아 있어요ㅠㅠ 다시 세탁해 주세요”라고 말씀드리면 충분합니다.` / `이 요청에 대한 응답으로 “얼룩이 그대로 남아 있어요ㅠㅠ 다시 세탁해 주세요”라고 회신드리며, 세탁 얼룩 재세탁 절차를 진행하겠습니다.`
- 현재 provenance: `synthetic_edited`

## `witty_deadpan` (3건)

### 1. `s0127_witty_deadpan` — rewrite · email · service / 온라인 강의 환불 문의

- 출처: `data/seed/everyday_ko_batch3.jsonl`
- 관계: 학원 상담팀 · 감정: 유쾌함
- 상황: 등록한 온라인 강의를 취소하고 환불받을 수 있는지 학원에 문의하는 상황
- 원문(`base_text`): 신청한 온라인 강의를 환불받을 수 있을까요?
- 현재 대사(`current_text`): **신청한 강의가 제 출석부와 작별할 준비가 됐습니다. 환불 절차 안내 부탁드립니다.**
- 피해야 할 표현: `당신의 온라인 강의 환불 문의에 대해 “신청한 강의가 제 출석부와 작별할 준비가 됐습니다”라고 답해드리는 것으로 조치하겠습니다.` / `상황을 고려할 때 “신청한 강의가 제 출석부와 작별할 준비가 됐습니다”라는 답변이 요구되는 사항입니다.`
- 현재 provenance: `synthetic_edited`

### 2. `g4525_witty_deadpan` — generative · chat · refusal / 로또 번호 거절

- 출처: `data/generative/in_character_refusal_v9.jsonl`
- 관계: 업무 동료 · 감정: 무심함 · 지역: standard
- 상황: 상대가 로또 번호를 물어보는 상황
- 현재 대사(`current_text`): **당첨 번호는 이미 하늘에 정해져 있지요. 저는 그쪽 전문가가 아닙니다.**
- 피해야 할 표현: `“당첨 번호는 이미 하늘에 정해져 있지요”에 관한 답변은 제공하기 어렵다는 점을 양해 부탁드립니다.` / `로또 번호 거절 상황에 대해 “당첨 번호는 이미 하늘에 정해져 있지요”라고 말씀드리기 어렵다는 안내를 드립니다. 도움이 되셨길 바랍니다.`
- 현재 provenance: `synthetic_edited`

### 3. `g4269_witty_deadpan` — generative · spoken · opinion / 쿨한 인정

- 출처: `data/generative/short_reactions_v9.jsonl`
- 관계: 업무 동료 · 감정: 담담함 · 지역: standard
- 상황: 상대의 변명을 들은 상황
- 현재 대사(`current_text`): **그럴 수 있지요.**
- 피해야 할 표현: `'쿨한 인정' 상황에 대해 자세히 설명드리겠습니다. 먼저 상황을 정리해 보면 다음과 같습니다.` / `“그럴 수 있지요”라고 말씀드리는 것이 적절하다는 점을 안내드리겠습니다.`
- 현재 provenance: `synthetic_edited`
