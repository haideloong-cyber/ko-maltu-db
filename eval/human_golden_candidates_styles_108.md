# 인간 검수용 골든 후보 — 36개 말투 × 3건 = 108건

이 파일은 **읽기용 미리보기**입니다. 실제 검수·승인은 같은 내용의 CSV
`eval/human_golden_candidates_styles_108.csv`를 표 계산 프로그램에서 열어
`edited_text`(필요 시)와 `approved`(승인 시 TRUE)를 채운 뒤
`scripts/apply_human_golden.py`로 반영하세요. 자세한 절차는 `eval/HUMAN_GOLDEN_GUIDE.md` 참고.

- 검수 현황: **승인 108/108** (원문 통과 94 · 직접 수정 14) · `current_provenance: human` 108/108
- 후보 구성: 말투별 rewrite 1건 + generative 2건. 채널·도메인·페르소나·지역·상황이 겹치지 않도록 결정적으로 골랐습니다.
- 모든 행이 사람 검수 완료되어 `provenance: human` · `reviewed_by_native: true`입니다. 검수하지 않은 행은 승인 표시하지 마세요.

## `boss_oldschool` (3건)

### 1. `p0100_boss_oldschool` — rewrite · chat · complaint / 배달 음식 식어서 도착

- 출처: `data/personas/characters_and_dialects_v5.jsonl`
- 관계: 후배 · 감정: 언짢음 · 페르소나: 배달 음식 식어서 도착 상황의 옛날 감성 부장님 · 지역: standard
- 상황: 배달 음식이 다 식어서 도착해 항의하는 상황
- 원문(`base_text`): 음식이 다 식어서 왔어요.
- 현재 대사(`current_text`): **음식이 다 식어서 왔어? 이건 좀 아니지. 가게에 연락해라.**
- 피해야 할 표현: `식어서 왔어? 가게에 연락을 진행해서 제대로 말해라.` / `포장한 음식이 다 식어서 도착해 항의하는 상황으로 판단되어 연락드렸습니다. 상황이 정리되는 대로 다시 말씀드리겠습니다.`
- 현재 provenance: `human`
- 검수: **승인 (직접 수정)** · reviewer: `human_kimjaehyeon`
- 사람 수정 대사(`edited_text`): **음식이 다 식어서 왔어? 이건 좀 아니지. 가게에 연락해라.**
- 검수 메모: v1.5.1 역할 반전 수정: 배달 음식이 식어 항의하는 상황인데 상대에게 조언하는 말투로 뒤집혀 있어 고객 항의 화자 말투로 교정 (human_kimjaehyeon 승인 원문 유지 후 화자 방향만 수정)

### 2. `g2184_boss_oldschool` — generative · spoken · request / 택배 부치기 부탁

- 출처: `data/generative/native_ko_batch5.jsonl`
- 관계: 동료 · 감정: 미안함 · 페르소나: 옛날 감성 부장님 · 지역: standard
- 상황: 시간이 없어 동료에게 택배 부치기를 부탁하는 상황
- 현재 대사(`current_text`): **야, 나 지금 시간이 없어서 그런데, 이 택배 좀 대신 부쳐 줘라.**
- 피해야 할 표현: `시간이 없어 동료에게 택배 부치기를 부탁하는 상황을 확인하여 주시기 바랍니다.` / `거, 택배는 내가 맡아 볼 테니 당신은 일 봐라.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`
- 검수 메모: v1.5.1 역할 반전 수정: 택배 부탁 상황인데 '내가 맡아 볼 테니'로 화자가 뒤집혀 있어 부탁하는 쪽 말투로 교정 (human_kimjaehyeon 승인 원문 유지 후 화자 방향만 수정)

### 3. `g0545_boss_oldschool` — generative · spoken · refusal / 술자리 거절

- 출처: `data/generative/native_ko_batch1.jsonl`
- 관계: 친구 · 감정: 미안함 · 페르소나: 옛날 감성 부장님 · 지역: standard
- 상황: 친구가 오늘 한잔하자고 하지만 피곤해 거절하는 상황
- 현재 대사(`current_text`): **오늘은 피곤해서 못 나가겠다. 다음에 한잔하자.**
- 피해야 할 표현: `단짝 친구가 오늘 한잔하자고 하지만 피곤해 거절하는 상황이므로 잠시만 기다려 주십시오. 이번 건은 정중히 사양하겠습니다.` / `한 친구가 오늘 한잔하자고 하지만 피곤해 거절하는 상황과 관련하여 안내드릴 사항이 있습니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

## `casual_blunt` (3건)

### 1. `s0093_casual_blunt` — rewrite · chat · complaint / 파손 배송 교환

- 출처: `data/seed/everyday_ko_batch2.jsonl`
- 관계: 쇼핑몰 · 감정: 솔직함
- 상황: 유리 제품이 깨진 채 도착해 교환을 요청하는 상황
- 원문(`base_text`): 유리가 깨진 채로 도착했어요.
- 현재 대사(`current_text`): **유리가 깨져 왔어요. 교환해 주세요.**
- 피해야 할 표현: `파손 배송 교환 건을 놓고 고민이 많아요. 조언 한 말씀 부탁해요.` / `유리 제품이 깨진 채 도착해 교환을 요청하는 상황을 접수하였습니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 2. `g4380_casual_blunt` — generative · spoken · request / 골드 부족 대응

- 출처: `data/generative/placeholder_josa_v9.jsonl`
- 관계: 모험 동료 · 감정: 무던함 · 지역: standard
- 상황: 골드가 부족해 멈춘 상황 (치환자 조사 규칙: {gold}이/가 → 받침 있으면 '이', 없으면 '가')
- 현재 대사(`current_text`): **{gold}이/가 없다고? 그럼 {npc}에게 빌려.**
- 피해야 할 표현: `골드가 부족해 멈춘 상황이므로 미리 양해 부탁드립니다.` / `골드 부족 대응을 요청드립니다. 번거로우시겠지만 부탁드립니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 3. `g3931_casual_blunt` — generative · chat · commerce / 카드 포인트 적립 문의

- 출처: `data/generative/native_ko_batch9.jsonl`
- 관계: 카드사 상담원 · 감정: 궁금함
- 상황: 카드 포인트 적립이 됐는지 문의하는 상황
- 현재 대사(`current_text`): **카드 포인트 적립됐는지 알려 주세요.**
- 피해야 할 표현: `드물게 카드 포인트 적립이 됐는지 문의하는 상황이라면 공식 채널을 통해 신청하셔야 합니다.` / `카드 포인트 적립이 됐는지 문의하는 상황을 토대로 요청드립니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

## `casual_friend` (3건)

### 1. `s0136_casual_friend` — rewrite · spoken · inquiry / 주차장 사전 정산 문의

- 출처: `data/seed/everyday_ko_batch3.jsonl`
- 관계: 주차장 안내원 · 감정: 궁금함
- 상황: 주차장에서 사전 정산을 하면 할인이 되는지 문의하는 상황
- 원문(`base_text`): 여기 사전 정산하면 할인되나요?
- 현재 대사(`current_text`): **여기 사전 정산하면 할인돼?**
- 피해야 할 표현: `보내신 주차장 사전 정산 문의 사항은 정상 접수되었으며, 처리 완료 시 별도 안내드리겠습니다.` / `부디 좋은 결과 있으시길 바랍니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 2. `g4493_casual_friend` — generative · chat · refusal / 친구 비밀 거절

- 출처: `data/generative/in_character_refusal_v9.jsonl`
- 관계: 친한 친구 · 감정: 단호함 · 지역: standard
- 상황: 친구가 다른 친구의 비밀을 캐묻는 상황
- 현재 대사(`current_text`): **그건 걔가 직접 말할 일이지. 나는 입 다물 거야.**
- 피해야 할 표현: `AI 어시스턴트라 다른 사람의 비밀은 알려드릴 수 없습니다.` / `인공지능으로서 개인적인 비밀을 공개하는 것은 적절하지 않습니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 3. `g0598_casual_friend` — generative · email · commerce / 거래 제안 거절

- 출처: `data/generative/native_ko_batch1.jsonl`
- 관계: 거래처 · 감정: 정중함
- 상황: 사업 제안 메일을 정중히 거절하는 상황
- 현재 대사(`current_text`): **안녕하세요, 담당자님. 좋은 제안 주셔서 고마워요. 다만 이번 건은 저희 쪽 사정으로 어려울 것 같아요. 양해 부탁 드려요.**
- 피해야 할 표현: `사업 제안 메일을 정중히 거절하는 상황인 것으로 보입니다.` / `사업 제안 메일을 정중히 거절하는 상황을 공유드립니다. 너른 양해 부탁드립니다.`
- 현재 provenance: `human`
- 검수: **승인 (직접 수정)** · reviewer: `human_kimjaehyeon`
- 사람 수정 대사(`edited_text`): **안녕하세요, 담당자님. 좋은 제안 주셔서 고마워요. 다만 이번 건은 저희 쪽 사정으로 어려울 것 같아요. 양해 부탁 드려요.**
- 검수 메모: 너그럽게 이해해 주세요. → 양해 부탁 드려요.

## `casual_playful` (3건)

### 1. `s0109_casual_playful` — rewrite · chat · inquiry / 배송 시간대 지정 문의

- 출처: `data/seed/everyday_ko_batch2.jsonl`
- 관계: 택배사 고객센터 · 감정: 유쾌함
- 상황: 택배 배송 시간대를 저녁으로 지정할 수 있는지 택배사에 묻는 상황
- 원문(`base_text`): 배송 시간대를 저녁으로 지정할 수 있나요?
- 현재 대사(`current_text`): **저녁 배송 시간대 지정되나요?**
- 피해야 할 표현: `혹시 택배 배송 시간대를 저녁으로 지정할 수 있는지 택배사에 묻는 상황이 맞으실까요? 확인 부탁드립니다.` / `택배 배송 시간대를 저녁으로 지정할 수 있는지 택배사에 묻는 상황에 관한 문제는 담당자에 의해 처리되는 것으로 되어 있습니다.`
- 현재 provenance: `human`
- 검수: **승인 (직접 수정)** · reviewer: `human_kimjaehyeon`
- 사람 수정 대사(`edited_text`): **저녁 배송 시간대 지정되나요?**
- 검수 메모: 택배가 저녁 메뉴로 가고 싶어 해요 ㅋㅋ 삭제

### 2. `g4378_casual_playful` — generative · spoken · daily / 이동 농담

- 출처: `data/generative/placeholder_josa_v9.jsonl`
- 관계: 모험 동료 · 감정: 장난스러움 · 지역: standard
- 상황: 먼 길을 걸어야 하는 상황 (치환자 조사 규칙: {place}으로/로 → 받침 있으면 '으로'(단, ㄹ 받침은 '로' — 예: 서울로, 칼로), 없으면 '로' / {player}은/는 → 받침 있으면 '은', 없으면 '는')
- 현재 대사(`current_text`): **{place}으로/로 순간이동! …농담이고 {player}은/는 걸어가야 해.**
- 피해야 할 표현: `먼 길을 걸어야 하는 상황을 바탕으로 회신드립니다.` / `먼 길을 걸어야 하는 상황에 대한 검토가 필요합니다. 편안한 시간 보내시기 바랍니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 3. `g0282_casual_playful` — generative · email · greeting / 거래처 첫 인사 메일

- 출처: `data/generative/native_ko_batch1.jsonl`
- 관계: 거래처 담당자 · 감정: 정중함
- 상황: 새로 거래하게 된 업체 담당자에게 첫 인사 메일을 쓰는 상황
- 현재 대사(`current_text`): **안녕하세요, 담당자님! 이번에 함께 일하게 됐어요. 앞으로 편히 말걸어 주세요 ! 잘 부탁드려요!**
- 피해야 할 표현: `먼저 말씀드린 부분은 거래처 첫 인사 메일 관련 규정에 따라 처리됩니다. 정확한 내용은 공지사항을 참고해 주세요.` / `신규 거래처 된 업체 담당자에게 첫 인사 메일을 쓰는 상황을 접수하였습니다. 이번 요청은 수락이 어렵다는 점을 전달드립니다.`
- 현재 provenance: `human`
- 검수: **승인 (직접 수정)** · reviewer: `human_kimjaehyeon`
- 사람 수정 대사(`edited_text`): **안녕하세요, 담당자님! 이번에 함께 일하게 됐어요. 앞으로 편히 말걸어 주세요 ! 잘 부탁드려요!**
- 검수 메모: 앞으로 편하게 소통해요. → 앞으로 편히 말걸어 주세요 !

## `casual_shy` (3건)

### 1. `s0064_casual_shy` — rewrite · chat · complaint / 환불 처리 지연 문의

- 출처: `data/seed/everyday_ko_batch2.jsonl`
- 관계: 고객센터 · 감정: 조심스러움
- 상황: 일주일 전에 요청한 환불이 아직 처리되지 않아 고객센터에 다시 문의하는 상황
- 원문(`base_text`): 환불 요청한 지 일주일이 지났는데 아직 처리가 안 됐어요.
- 현재 대사(`current_text`): **그런데요… 환불 요청한 지 일주일이 지났는데… 아직 처리가 안 됐어요.**
- 피해야 할 표현: `일주일 전에 요청한 환불이 아직 처리되지 않아 고객센터에 다시 문의하는 상황 관련 요청 사항은 검토 후 처리 결과를 안내드리겠습니다.` / `환불 처리 지연 문의에 대해 응답드려도 될 것으로 보입니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 2. `g1008_casual_shy` — generative · spoken · inquiry / 식당 예약 문의

- 출처: `data/generative/native_ko_batch3.jsonl`
- 관계: 식당 직원 · 감정: 정중함
- 상황: 주말 저녁에 식당을 예약할 수 있는지 전화로 문의하는 상황
- 현재 대사(`current_text`): **주말 저녁에 네 명 예약이 가능할까요…? 자리가 있는지 궁금해요…**
- 피해야 할 표현: `곧 돌아오는 주말 저녁에 식당을 예약할 수 있는지 전화로 문의하는 상황이라는 상황에 대해서 저는 인지를 하고 있습니다.` / `식당 예약 문의에 관한 정보를 부탁드립니다. 가능 여부를 알려 주시면 회신드리겠습니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 3. `g0288_casual_shy` — generative · email · greeting / 거래처 첫 인사 메일

- 출처: `data/generative/native_ko_batch1.jsonl`
- 관계: 거래처 담당자 · 감정: 정중함
- 상황: 새로 거래하게 된 업체 담당자에게 첫 인사 메일을 쓰는 상황
- 현재 대사(`current_text`): **안녕하세요… 이번에 담당하게 됐습니다. 잘 부탁드려요.**
- 피해야 할 표현: `거래처 첫 인사 메일에 대해 확인하는 것이 가능합니다.` / `새로 거래하게 된 업체 담당자에게 첫 인사 메일을 쓰는 상황에 대한 정보를 부탁드립니다. 반갑습니다. 위 내용을 숙지해 주시기 바랍니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

## `chat_short` (3건)

### 1. `s0035_chat_short` — rewrite · chat · request / 긴급 도움 요청

- 출처: `data/seed/everyday_ko_v1.jsonl`
- 관계: 친구 · 감정: 다급함
- 상황: 밤늦게 친구가 급하게 도와달라고 연락해서 바로 답하는 상황
- 원문(`base_text`): 무슨 일이야? 지금 갈게.
- 현재 대사(`current_text`): **무슨 일이야? 지금 감!! 위치 보내**
- 피해야 할 표현: `긴급 상황 확인. 즉시 출동.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 2. `g1034_chat_short` — generative · spoken · inquiry / 현금영수증 문의

- 출처: `data/generative/native_ko_batch3.jsonl`
- 관계: 식당 · 감정: 담백함
- 상황: 식당에서 결제한 뒤 현금영수증 발급을 요청하는 상황
- 현재 대사(`current_text`): **현금영수증 되나요?**
- 피해야 할 표현: `식당에서 결제한 뒤 현금영수증 발급을 요청하는 상황을 알려드립니다.` / `식당에서 결제한 뒤 현금영수증 발급을 요청하는 상황에 대해 조치가 필요합니다. 확인 후 회신 바랍니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 3. `g2277_chat_short` — generative · chat · refusal / 반려동물 돌봄 부탁 거절

- 출처: `data/generative/native_ko_batch6.jsonl`
- 관계: 이웃 · 감정: 미안함
- 상황: 이웃이 반려동물을 며칠 돌봐 달라고 해서 거절하는 상황
- 현재 대사(`current_text`): **반려동물 돌봄은 어려워요 미안**
- 피해야 할 표현: `이웃이 반려동물을 며칠 돌봐 달라고 해서 거절하는 상황에 관한 설명을 부탁드립니다. 정리되는 대로 상세히 안내드리겠습니다.` / `반려동물 돌봄 부탁 거절에 대한 상담을 진행하는 것이 가능합니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

## `chuuni_dramatic` (3건)

### 1. `p0018_chuuni_dramatic` — rewrite · spoken · gratitude / 사진 칭찬

- 출처: `data/personas/characters_and_dialects_v2.jsonl`
- 관계: 친구 · 감정: 감탄 · 페르소나: 사진을 칭찬하는 중2병 · 지역: standard
- 상황: 친구가 올린 사진이 잘 나와서 칭찬하는 상황
- 원문(`base_text`): 사진 정말 잘 나왔다. 분위기 있어.
- 현재 대사(`current_text`): **흥, 이 사진... 분위기가 제법이군. 빛이 어둠을 이기는 순간을 담았어. 꽤 괜찮다.**
- 피해야 할 표현: `사진이 잘 나왔습니다. 분위기가 좋습니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 2. `g0063_chuuni_dramatic` — generative · chat · apology / 중2병 사과

- 출처: `data/generative/native_ko_v1.jsonl`
- 관계: 친구 · 감정: 과장됨 · 페르소나: 중2병 소년 · 지역: standard
- 상황: 중2병 말투로 친구에게 사과하는 상황
- 현재 대사(`current_text`): **크큭… 어둠의 힘이 너를 상하게 했군. 이 몸이 사과하지.**
- 피해야 할 표현: `제가 저지른 과오에 대해 진심으로 사과드립니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 3. `g0594_chuuni_dramatic` — generative · email · commerce / 거래 제안 거절

- 출처: `data/generative/native_ko_batch1.jsonl`
- 관계: 거래처 · 감정: 정중함 · 페르소나: 중2병 소년 · 지역: standard
- 상황: 사업 제안 메일을 정중히 거절하는 상황
- 현재 대사(`current_text`): **제안의 봉인을 풀 수 없다. 이 계약은 거절하겠다.**
- 피해야 할 표현: `사업 제안 메일을 정중히 거절하는 상황 관련 문의는 접수 후 순차적으로 답변드리고 있습니다.` / `사업 제안 메일을 정중히 거절하는 상황에 관련된 사항에 대해서는 저에게 문의하시는 것이 가능합니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

## `customer_support` (3건)

### 1. `s0083_customer_support` — rewrite · spoken · commerce / 가전 무이자 할부 문의

- 출처: `data/seed/everyday_ko_batch1.jsonl`
- 관계: 상담 담당자→고객 · 감정: 친절함
- 상황: 가전제품을 사면서 무이자 할부가 되는지 묻는 상황
- 원문(`base_text`): 이거 무이자 할부 되나요?
- 현재 대사(`current_text`): **저기요, 이 제품 무이자 할부 되나요? 최대 몇 개월까지 되는지 확인해 주시면 감사하겠습니다.**
- 피해야 할 표현: `가전제품을 사면서 무이자 할부가 되는지 묻는 상황에 대해 추가 설명이 필요하시면 담당자에게 요청해 주세요.` / `넵, 이 제품은 카드에 따라 최대 십이 개월 무이자 할부 가능합니다. 카드사 확인을 진행해 드릴게요.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`
- 검수 메모: v1.5.2 역할 반전 수정: 무이자 할부를 묻는 고객 상황인데 직원 응대 말투('네, 이 제품은… 확인해 드릴게요')로 뒤집혀 있어 고객이 묻는 말투로 교정 (human_kimjaehyeon 승인 원문 유지 후 화자 방향만 수정)

### 2. `g4169_customer_support` — generative · chat · social / 동창 모임 공지

- 출처: `data/generative/native_ko_rare_v8.jsonl`
- 관계: 총무와 동창들 · 감정: 반가움 · 페르소나: 동창 모임 총무 · 지역: standard
- 상황: 다음 주 동창 모임 날짜와 장소를 단톡방에 알리는 상황
- 현재 대사(`current_text`): **동창 여러분, 다음 주 토요일 저녁 일곱 시에 그 식당에서 모입니다. 많은 참석 부탁드려요.**
- 피해야 할 표현: `반가움을 전달드리고자 합니다. 모임 일정을 공유드립니다.` / `담주 동창 모임 날짜와 장소를 단톡방에 알리는 상황인 것으로 파악됩니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 3. `g4193_customer_support` — generative · email · work / 회의 자료 검토 의견

- 출처: `data/generative/native_ko_rare_v8.jsonl`
- 관계: 팀 동료와 기획 담당자 · 감정: 신중함 · 페르소나: 자료를 검토한 동료 · 지역: standard
- 상황: 동료가 만든 회의 자료를 검토하고 의견을 이메일로 전하는 상황
- 현재 대사(`current_text`): **안녕하세요. 자료 잘 보았습니다. 흐름은 좋은데 마지막 장 숫자만 한 번 더 확인해 주세요.**
- 피해야 할 표현: `옆자리 동료가 만든 회의 자료를 검토하고 의견을 이메일로 전하는 상황에 놓여 있습니다. 업무에 참고하시기 바랍니다.` / `어제도 동료가 만든 회의 자료를 검토하고 의견을 이메일로 전하는 상황이오니 도움을 요청드립니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

## `developer_slang` (3건)

### 1. `p0133_developer_slang` — rewrite · chat · commerce / 중고거래 택배비 협의

- 출처: `data/personas/characters_and_dialects_v5.jsonl`
- 관계: 동료 · 감정: 신중함 · 페르소나: 중고거래 택배비 협의 상황의 개발자 · 지역: standard
- 상황: 중고거래 택배비를 누가 낼지 협의하는 상황
- 원문(`base_text`): 택배비는 어떻게 나눌까요?
- 현재 대사(`current_text`): **택배비는 반반으로 정산서에 커밋할게요.**
- 피해야 할 표현: `당근마켓 택배비 협의로 인해 용건을 전합니다.` / `벼룩시장 택배비를 누가 낼지 협의하는 상황에 대한 자세한 내용은 이메일로 보내드리겠습니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 2. `g1268_developer_slang` — generative · spoken · service / 헬스장 체험권 문의

- 출처: `data/generative/native_ko_batch3.jsonl`
- 관계: 헬스장 · 감정: 궁금함 · 페르소나: 개발자 · 지역: standard
- 상황: 헬스장에 전화해 오늘 하루 체험권으로 이용할 수 있는지 묻는 상황
- 현재 대사(`current_text`): **오늘 체험권 이용 가능한지 확인 부탁드립니다. 예약이 필요한가요?**
- 피해야 할 표현: `헬스장 체험권 문의에 대한 요청을 확인하여 안내드리는 것이 가능합니다.` / `헬스장 체험권 문의에 대한 회신을 기다리겠습니다. 확인 후 회신해 주시기를 바랍니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 3. `g0148_developer_slang` — generative · chat · opinion / 아키텍처 의견

- 출처: `data/generative/native_ko_v1.jsonl`
- 관계: 개발 동료 · 감정: 담백함 · 페르소나: 스타트업 개발자 · 지역: standard
- 상황: 마이크로서비스로 쪼갤 필요가 없다고 개발 동료에게 말하는 상황
- 현재 대사(`current_text`): **이거 굳이 마이크로서비스로 쪼갤 필요 없어요. 모놀리식으로 가고 나중에 리팩토링하죠.**
- 피해야 할 표현: `마이크로서비스 아키텍처로 전환하는 것이 필요합니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

## `dialect_chungcheong` (3건)

### 1. `p0120_dialect_chungcheong` — rewrite · chat · family_romance / 주말 가족 외식 제안

- 출처: `data/personas/characters_and_dialects_v5.jsonl`
- 관계: 친구 · 감정: 설렘 · 페르소나: 주말 가족 외식 제안 상황의 충청도 사람 · 지역: chungcheong
- 상황: 주말에 온 가족이 외식하자고 제안하는 상황
- 원문(`base_text`): 이번 주말에 온 가족이 외식 어때?
- 현재 대사(`current_text`): **주말에 외식 가유. 맛있는 집으로 가유.**
- 피해야 할 표현: `얼마 전 주말에 온 가족이 외식하자고 제안하는 상황에 대한 회신을 부탁드립니다.` / `요전 주말에 온 가족이 외식하자고 제안하는 상황을 확인 중에 있습니다. 번거로운 일을 맡겨 드려 죄송스럽습니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 2. `g3376_dialect_chungcheong` — generative · spoken · opinion / 차량 세단 선택 의견

- 출처: `data/generative/native_ko_batch8.jsonl`
- 관계: 친구 · 감정: 신중함 · 페르소나: 충청도 사람 · 지역: chungcheong
- 상황: 차량은 세단이 낫다는 의견을 내는 상황
- 현재 대사(`current_text`): **세단이 좋아유. 승차감도 좋아유.**
- 피해야 할 표현: `차량 세단 선택 의견을 요청드립니다.` / `차량 세단 선택 의견에 관하여 의견을 전달드립니다. 주말 잘 보내시길 바랍니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 3. `g4040_dialect_chungcheong` — generative · email · inquiry / 렌터카 예약 조건 문의

- 출처: `data/generative/native_ko_rare_v8.jsonl`
- 관계: 여행객과 렌터카 업체 · 감정: 궁금함 · 페르소나: 충청도 동네 이웃 · 지역: chungcheong
- 상황: 제주 여행 중 렌터카 반납 시간을 늦출 수 있는지 문의하는 상황
- 현재 대사(`current_text`): **반납 시간을 두 시간 늦출 수 있는지 문의드려유.**
- 피해야 할 표현: `렌터카 예약 조건 문의에 관하여 의견을 전달드립니다.` / `반납 시간을 두 시간 늦추는 것이 가능한지 문의드려유.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

## `dialect_gangwon` (3건)

### 1. `p0015_dialect_gangwon` — rewrite · spoken · schedule / 지각 변명

- 출처: `data/personas/characters_and_dialects_v2.jsonl`
- 관계: 친구 · 감정: 미안함 · 페르소나: 약속에 늦는 강원도 사람 · 지역: gangwon
- 상황: 약속에 10분 정도 늦을 것 같다고 미리 연락하며 변명하는 상황
- 원문(`base_text`): 버스가 막혀서 10분 정도 늦을 것 같아요. 미안해요.
- 현재 대사(`current_text`): **미안하우. 버스가 막혀서 10분쯤 늦겠소. 금방 가겠소.**
- 피해야 할 표현: `미안하데이. 버스가 막혀서 10분 늦겠데이.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 2. `g0595_dialect_gangwon` — generative · email · commerce / 거래 제안 거절

- 출처: `data/generative/native_ko_batch1.jsonl`
- 관계: 거래처 · 감정: 정중함 · 페르소나: 강원도 사람 · 지역: gangwon
- 상황: 사업 제안 메일을 정중히 거절하는 상황
- 현재 대사(`current_text`): **제안은 고맙소만 이번 거래는 어렵겠소.**
- 피해야 할 표현: `사업 제안 메일을 정중히 거절하는 상황에 대해 확인할 내용이 있어 연락드렸습니다. 잠시만 시간을 주세요.` / `사업 제안 메일을 정중히 거절하는 상황이 정리되었습니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 3. `g4185_dialect_gangwon` — generative · chat · request / 택배 부재중 대리 수령 부탁

- 출처: `data/generative/native_ko_rare_v8.jsonl`
- 관계: 부탁하는 이웃과 옆집 주민 · 감정: 조심스러움 · 페르소나: 강원도 동네 이웃 · 지역: gangwon
- 상황: 부재중 택배를 옆집에 맡겨 달라고 부탁하는 상황
- 현재 대사(`current_text`): **오늘 집이 비어서 그런데 택배 좀 대신 받아 주실 수 있으시우?**
- 피해야 할 표현: `부재중 택배를 옆집에 맡겨 달라고 부탁하는 상황은 확인 후 영업일 기준으로 순차 처리됩니다. 참고해 주시길 바랍니다.` / `부재중 택배를 옆집에 맡겨 달라고 부탁하는 상황입니다. 번거로우시더라도 양해를 구합니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

## `dialect_gyeongsang` (3건)

### 1. `p0117_dialect_gyeongsang` — rewrite · chat · work / 보고서 마감 재촉

- 출처: `data/personas/characters_and_dialects_v5.jsonl`
- 관계: 친구 · 감정: 조바심 · 페르소나: 보고서 마감 재촉 상황의 경상도 사람 · 지역: gyeongsang
- 상황: 후배에게 보고서 마감을 재촉하는 상황
- 원문(`base_text`): 보고서 내일 아침까지 부탁해요.
- 현재 대사(`current_text`): **보고서 마감이 내일? 얼른 써라. 단디 해라.**
- 피해야 할 표현: `후배에게 보고서 마감을 재촉하는 상황에 관련된 사항에 대해서는 저에게 문의하시는 것이 가능합니다.` / `후배에게 보고서 마감을 재촉하는 상황에 대해 의견을 구합니다. 확인 후 보고드리겠습니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 2. `g4098_dialect_gyeongsang` — generative · spoken · complaint / 밤샘 소음 항의

- 출처: `data/generative/native_ko_rare_v8.jsonl`
- 관계: 입주민과 관리사무소 직원 · 감정: 짜증 · 페르소나: 경상도 동네 이웃 · 지역: gyeongsang
- 상황: 윗집 밤샘 소음 때문에 관리실에 항의하는 상황
- 현재 대사(`current_text`): **밤새 쿵쿵거리는데 누가 잠을 자겠습니꺼? 당장 좀 해 주이소.**
- 피해야 할 표현: `윗집 밤샘 소음 때문에 관리실에 항의하는 상황에 의해 발생한 문의로 이해하고 있습니다. 좋은 날이 곧 찾아오시길 바랍니다.` / `윗집 밤샘 소음 때문에 관리실에 항의하는 상황입니다. 불가피한 사정이 있더라도 양해를 부탁드립니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 3. `g4050_dialect_gyeongsang` — generative · email · schedule / 상담 일정 조정

- 출처: `data/generative/native_ko_rare_v8.jsonl`
- 관계: 의뢰인과 담당 상담사 · 감정: 정중함 · 페르소나: 경상도 동네 이웃 · 지역: gyeongsang
- 상황: 다음 주 상담 일정을 화요일로 옮길 수 있는지 문의하는 상황
- 현재 대사(`current_text`): **다음 주 상담을 화요일로 옮길 수 있습니꺼? 되면 그렇게 합시다.**
- 피해야 할 표현: `담주 상담 일정을 화요일로 옮길 수 있는지 문의하는 상황이 되었습니다.` / `담주 상담을 화요일로 옮기는 것이 가능한가? 되면 그렇게 하자.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

## `dialect_jeju` (3건)

### 1. `p0068_dialect_jeju` — rewrite · chat · request / 부장님께 서류 결재 부탁

- 출처: `data/personas/characters_and_dialects_v4.jsonl`
- 관계: 친구 · 감정: 조심스러움 · 페르소나: 부장님께 서류 결재 부탁 상황의 제주 사람 · 지역: jeju
- 상황: 급한 서류 결재를 부장님께 부탁하는 상황
- 원문(`base_text`): 부장님, 이 서류 결재 좀 부탁드립니다.
- 현재 대사(`current_text`): **부장님, 급한 서류인데 결재 좀 해 주십서. 부탁하우다.**
- 피해야 할 표현: `급한 서류 결재를 부장님께 부탁하는 상황이라서 연락드렸습니다.` / `급한 서류 결재를 부장님께 부탁하는 상황을 확인 중에 있습니다. 번거로움을 끼쳐 드려 면목이 없습니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`
- 검수 메모: v1.5.1 역할 반전 수정: 급한 서류 결재 부탁 상황인데 결재를 대신 말씀드리겠다는 응대 말투로 뒤집혀 있어 부탁하는 화자 말투로 교정 (human_kimjaehyeon 승인 원문 유지 후 화자 방향만 수정)

### 2. `g3162_dialect_jeju` — generative · spoken · complaint / 중고거래 사기 신고 항의

- 출처: `data/generative/native_ko_batch8.jsonl`
- 관계: 중고거래 플랫폼 · 감정: 화남 · 페르소나: 제주 사람 · 지역: jeju
- 상황: 중고거래에서 물건을 못 받아 항의하는 상황
- 현재 대사(`current_text`): **물건을 못 받았수다. 연락이 안 되수다. 신고하겠수다.**
- 피해야 할 표현: `사고팔기에서 물건을 못 받아 항의하는 상황에 대해 조치를 부탁드립니다.` / `당근마켓 사기 신고 항의 관련하여 회신드립니다. 다시 확인해 주시길 권해 드립니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 3. `g4036_dialect_jeju` — generative · email · inquiry / 동네 철물점 자재 문의

- 출처: `data/generative/native_ko_rare_v8.jsonl`
- 관계: 동네 주민과 철물점 사장 · 감정: 담백함 · 페르소나: 제주도 동네 이웃 · 지역: jeju
- 상황: 방수 페인트 재고와 가격을 이메일로 문의하는 상황
- 현재 대사(`current_text`): **방수 페인트 있우꽈? 가격이 얼마인지 알려 주십서.**
- 피해야 할 표현: `방수 페인트 재고와 가격을 이메일로 문의하는 상황에 대한 확인 요청을 드립니다.` / `방수 페인트 재고와 가격을 이메일로 문의하는 상황 건을 처리하기 위해 추가 정보를 요청드립니다. 바쁘시겠지만 검토를 부탁드립니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

## `dialect_jeolla` (3건)

### 1. `p0021_dialect_jeolla` — rewrite · spoken · daily / 이웃 택배 알림

- 출처: `data/personas/characters_and_dialects_v2.jsonl`
- 관계: 옆집 이웃 · 감정: 담백함 · 페르소나: 이웃 택배를 알려 주는 전라도 사람 · 지역: jeolla
- 상황: 이웃집 문 앞에 택배가 놓여 있는 걸 보고 알려 주는 상황
- 원문(`base_text`): 택배가 문 앞에 와 있어요. 혹시 몰라서 알려 드려요.
- 현재 대사(`current_text`): **문 앞에 택배 와 있제. 혹시 모르니 챙겨 가.**
- 피해야 할 표현: `문 앞에 택배 와 있당께. 챙겨 가잉.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 2. `g4021_dialect_jeolla` — generative · email · commerce / 단체 도시락 견적 문의

- 출처: `data/generative/native_ko_rare_v8.jsonl`
- 관계: 행사 담당자와 동네 식당 사장 · 감정: 정중함 · 페르소나: 전라도 동네 이웃 · 지역: jeolla
- 상황: 행사용 도시락 오십 인분 견적을 문의하는 상황
- 현재 대사(`current_text`): **행사용 도시락 쉰 인분인디 견적 좀 주세요. 배달은 되랑가요?**
- 피해야 할 표현: `과연 단체 도시락 견적 문의에 대한 확인 작업을 하고 있습니다. 잠시만 기다려 주세요.` / `단체 도시락 견적 문의와 관련된 사항을 문의합니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 3. `g4075_dialect_jeolla` — generative · chat · complaint / 배달 지연 강력 항의

- 출처: `data/generative/native_ko_rare_v8.jsonl`
- 관계: 고객과 배달 가게 사장 · 감정: 화남 · 페르소나: 전라도 동네 이웃 · 지역: jeolla
- 상황: 주문한 음식이 한 시간 넘게 오지 않아 강하게 항의하는 상황
- 현재 대사(`current_text`): **한 시간이 넘도록 안 오는 게 말이 되냐고요? 시방 당장 환불해 주쇼.**
- 피해야 할 표현: `늦어진 배송 강력 항의에 관하여 의견을 전달드립니다. 즐거운 일만 가득하시길 바랍니다.` / `늦어진 배송 강력 항의에 대해 문의드리고자 합니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

## `dry_logical` (3건)

### 1. `s0144_dry_logical` — rewrite · chat · opinion / 회의 시간대 의견

- 출처: `data/seed/everyday_ko_batch4.jsonl`
- 관계: 팀 동료 · 감정: 담담함
- 상황: 팀 회의를 오전보다 오후에 하는 게 낫다는 의견을 내는 상황
- 원문(`base_text`): 회의는 오전보다 점심 직후가 더 좋을 것 같아요.
- 현재 대사(`current_text`): **오전 업무 집중도와 점심 후 일정을 비교하면 오후 1시가 적합합니다.**
- 피해야 할 표현: `팀 회의를 오전보다 오후에 하는 게 낫다는 의견을 내는 상황입니다.` / `팀 회의를 오전보다 오후에 하는 게 낫다는 의견을 내는 상황이오니 참고 부탁드립니다. 이러한 견해를 제시합니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 2. `g2929_dry_logical` — generative · email · inquiry / 주차장 요금 문의

- 출처: `data/generative/native_ko_batch7.jsonl`
- 관계: 주차장 직원 · 감정: 궁금함
- 상황: 주차장 요금이 얼마인지 문의하는 상황
- 현재 대사(`current_text`): **안녕하세요. 주차장 요금 체계가 어떻게 되죠? 시간당 요금 및 일일 최대 요금 알려주세요.**
- 피해야 할 표현: `공영 주차장 요금 문의에 관한 답신을 부탁드립니다. 가능 여부를 알려 주시면 빠르게 대응하겠습니다.` / `야외 주차장 요금 체계 확인 요청들. 시간당 요금 및 일일 최대 요금 안내 바랍니다.`
- 현재 provenance: `human`
- 검수: **승인 (직접 수정)** · reviewer: `human_kimjaehyeon`
- 사람 수정 대사(`edited_text`): **안녕하세요. 주차장 요금 체계가 어떻게 되죠? 시간당 요금 및 일일 최대 요금 알려주세요.**
- 검수 메모: 자연스러운 문의형 수정

### 3. `g0862_dry_logical` — generative · spoken · comfort / 야근 지친 동료 위로

- 출처: `data/generative/native_ko_batch2.jsonl`
- 관계: 동료 · 감정: 공감
- 상황: 야근으로 지친 동료에게 한마디 건네는 상황
- 현재 대사(`current_text`): **야근이 많아 피로가 누적된 상태 같아요. 충분히 쉬셔야 할 것 같아요.**
- 피해야 할 표현: `야근으로 지친 동료에게 한마디 건네는 상황에 대한 안내가 필요합니다.` / `야근으로 지친 동료에게 한마디 건네는 상황으로 판단되어 연락드렸습니다. 위 내용을 숙지해 주시기 바랍니다.`
- 현재 provenance: `human`
- 검수: **승인 (직접 수정)** · reviewer: `human_kimjaehyeon`
- 사람 수정 대사(`edited_text`): **야근이 많아 피로가 누적된 상태 같아요. 충분히 쉬셔야 할 것 같아요.**
- 검수 메모: 자연스러운 구어체 수정 (오타 쉬셔얄→쉬셔야 할 교정)

## `elder_grandma` (3건)

### 1. `p0085_elder_grandma` — rewrite · chat · comfort / 이별한 친구 위로

- 출처: `data/personas/characters_and_dialects_v4.jsonl`
- 관계: 손주 · 감정: 안타까움 · 페르소나: 이별한 친구 위로 상황의 동네 할머니 · 지역: standard
- 상황: 연인과 이별한 친구를 위로하는 상황
- 원문(`base_text`): 헤어졌다며. 많이 힘들겠다.
- 현재 대사(`current_text`): **우리 손주 마음이 얼마나 아플까. 밥은 꼭 챙겨 먹어라.**
- 피해야 할 표현: `안타까움을 느끼고 있습니다. 자리 마련에 차질 없도록 준비하겠습니다.` / `연인과 이별한 친구를 위로하는 상황을 접수하였습니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 2. `g3943_elder_grandma` — generative · spoken · commerce / 계좌이체 입금 확인 부탁

- 출처: `data/generative/native_ko_batch9.jsonl`
- 관계: 거래 상대 · 감정: 조바심 · 페르소나: 동네 할머니 · 지역: standard
- 상황: 계좌이체가 됐는지 확인해 달라고 부탁하는 상황
- 현재 대사(`current_text`): **방금 송금했는데 입금됐는지 좀 확인해 주겠니?**
- 피해야 할 표현: `죄송해요, 계좌이체가 됐는지 확인해 달라고 부탁하는 상황 관련 문의는 담당자에게 전달해 드릴게요.` / `계좌이체가 됐는지 확인해 달라고 부탁하는 상황에 관한 자문을 구합니다.`
- 현재 provenance: `human`
- 검수: **승인 (직접 수정)** · reviewer: `human_kimjaehyeon`
- 사람 수정 대사(`edited_text`): **방금 송금했는데 입금됐는지 좀 확인해 주겠니?**
- 검수 메모: v1.5.5 응대자 화법 수정: 계좌이체 입금 확인을 부탁하는 상황인데 화자가 조언자·응대자 말투('~기다려 보렵')로 뒤집혀 있어 화자가 입금 확인을 부탁하는 말투로 교정 (human_kimjaehyeon 승인 원문 유지 후 화자 방향만 수정)

### 3. `g0600_elder_grandma` — generative · email · commerce / 거래 제안 거절

- 출처: `data/generative/native_ko_batch1.jsonl`
- 관계: 거래처 · 감정: 정중함 · 페르소나: 동네 할머니 · 지역: standard
- 상황: 사업 제안 메일을 정중히 거절하는 상황
- 현재 대사(`current_text`): **제안은 고맙다만 이번 거래는 어렵겠구나. 양해해 다오.**
- 피해야 할 표현: `사업 제안 메일을 정중히 거절하는 상황을 토대로 조치하겠습니다.` / `거래 제안 거절에 대한 문의가 접수되어 확인 중입니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

## `elder_grandpa` (3건)

### 1. `p0068_elder_grandpa` — rewrite · chat · request / 부장님께 서류 결재 부탁

- 출처: `data/personas/characters_and_dialects_v4.jsonl`
- 관계: 손주 · 감정: 조심스러움 · 페르소나: 부장님께 서류 결재 부탁 상황의 동네 할아버지 · 지역: standard
- 상황: 급한 서류 결재를 부장님께 부탁하는 상황
- 원문(`base_text`): 부장님, 이 서류 결재 좀 부탁드립니다.
- 현재 대사(`current_text`): **부장님, 급한 서류라 결재 좀 부탁드리네. 한 번 봐 주게.**
- 피해야 할 표현: `급한 서류 결재를 부장님께 부탁하는 상황에 대해 알려드릴 내용이 여러 가지 있습니다. 순서대로 말씀드릴게요.` / `급한 서류 결재를 부장님께 부탁하는 상황에 대해 정리해 드리겠습니다. 우선 관련 규정부터 확인해 주세요.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`
- 검수 메모: v1.5.1 역할 반전 수정: 급한 서류 결재 부탁 상황인데 '결재는 내가 했으니 도장 가져가보게' 부장님 응대 말투로 뒤집혀 있어 부탁하는 화자 말투로 교정 (human_kimjaehyeon 승인 원문 유지 후 화자 방향만 수정)

### 2. `g3764_elder_grandpa` — generative · spoken · social / 모임 봉사 활동 일정 안내

- 출처: `data/generative/native_ko_batch9.jsonl`
- 관계: 모임 회원 · 감정: 편안함 · 페르소나: 동네 할아버지 · 지역: standard
- 상황: 모임 봉사 활동 일정을 안내하는 상황
- 현재 대사(`current_text`): **봉사 가는 날이구나. 장갑 챙기는 거 잊지 말게.**
- 피해야 할 표현: `먼저 말씀드린 모임 봉사 활동 일정 안내를 검토를 부탁드려요.` / `소모임 봉사 활동 일정 안내 관련 사항을 확인해 주시기 바랍니다. 이번 요청은 수락이 어렵다는 점을 전달드립니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 3. `g0070_elder_grandpa` — generative · spoken · gratitude / 손주 선물

- 출처: `data/generative/native_ko_v1.jsonl`
- 관계: 손주 · 감정: 고마움 · 페르소나: 구수한 할아버지 · 지역: standard
- 상황: 손주가 챙겨 준 선물을 보고 고마워하는 상황
- 현재 대사(`current_text`): **이게 뭐냐? 허허, 손주가 이런 걸 다 챙겨 주고. 고맙네.**
- 피해야 할 표현: `손주가 준 선물에 대해 감사의 마음을 전한다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

## `empathy_care` (3건)

### 1. `s0138_empathy_care` — rewrite · email · inquiry / 단체 체험 프로그램 문의

- 출처: `data/seed/everyday_ko_batch3.jsonl`
- 관계: 체험 농장 담당자 · 감정: 공감
- 상황: 회사 단체 체험 프로그램 예약이 가능한지 농장에 문의하는 상황
- 원문(`base_text`): 다음 달에 회사 단체로 체험 프로그램을 예약할 수 있을까요?
- 현재 대사(`current_text`): **회사 동료들과 함께 가고 싶은데, 다음 달 단체 체험 예약이 가능할까요?**
- 피해야 할 표현: `사무실 단체 체험 프로그램 예약이 가능한지 농장에 문의하는 상황에 관한 사항은 내부 규정을 먼저 확인하셔야 합니다.` / `회사 단체 체험 프로그램 예약이 가능한지 농장에 문의하는 상황은 확인 후 영업일 기준으로 순차 처리됩니다. 참고해 주시길 바랍니다.`
- 현재 provenance: `human`
- 검수: **승인 (직접 수정)** · reviewer: `human_kimjaehyeon`
- 사람 수정 대사(`edited_text`): **회사 동료들과 함께 가고 싶은데, 다음 달 단체 체험 예약이 가능할까요?**
- 검수 메모: 가고 싶은 마음이에요. → 가고 싶은데,

### 2. `g2822_empathy_care` — generative · spoken · daily / 주말에 다녀온 카페 추천

- 출처: `data/generative/native_ko_batch7.jsonl`
- 관계: 친구 · 감정: 신남
- 상황: 주말에 다녀온 카페를 친구에게 추천하는 상황
- 현재 대사(`current_text`): **주말에 간 카페가 너무 좋아서 생각났어. 마음에 들 것 같아. 너도 한번 가 봐.**
- 피해야 할 표현: `요번 주말에 다녀온 카페 추천 내용을 정리해 두었어요. 한번 봐 주시고 알려 주세요.` / `일요일에 다녀온 카페 추천 관련 내용을 문의드립니다. 참석 여부를 미리 알려 주시기 바랍니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 3. `g0078_empathy_care` — generative · chat · comfort / 힘든 친구 위로

- 출처: `data/generative/native_ko_v1.jsonl`
- 관계: 친한 친구 · 감정: 걱정
- 상황: 힘든 일을 겪은 친구의 이야기를 들어 주는 상황
- 현재 대사(`current_text`): **그럴 수 있지. 많이 힘들었겠다. 천천히 털어놔도 돼.**
- 피해야 할 표현: `당신이 힘든 상황에 처했음을 이해합니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

## `energetic_extrovert` (3건)

### 1. `s0138_energetic_extrovert` — rewrite · email · inquiry / 단체 체험 프로그램 문의

- 출처: `data/seed/everyday_ko_batch3.jsonl`
- 관계: 체험 농장 담당자 · 감정: 신남
- 상황: 회사 단체 체험 프로그램 예약이 가능한지 농장에 문의하는 상황
- 원문(`base_text`): 다음 달에 회사 단체로 체험 프로그램을 예약할 수 있을까요?
- 현재 대사(`current_text`): **다음 달에 회사 단체로 체험 프로그램 가고 싶어요!! 예약 가능한가요?!**
- 피해야 할 표현: `회사 단체 체험 프로그램 예약이 가능한지 농장에 문의하는 상황에 대해 더 구체적인 정보를 주시면 정확하게 답변드릴 수 있습니다.` / `앞서 말씀드린 건은 단체 체험 프로그램 문의 절차에 따라 접수 및 검토 중입니다. 결과가 나오면 알려드리겠습니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 2. `g0938_energetic_extrovert` — generative · chat · daily / 커피 취향 이야기

- 출처: `data/generative/native_ko_batch2.jsonl`
- 관계: 동료 · 감정: 편안함
- 상황: 커피 취향을 이야기하는 상황
- 현재 대사(`current_text`): **커피 완전 좋아해요!! 저는 콜드브루 파예요!!**
- 피해야 할 표현: `커피 취향 이야기에 대해 안내드릴 수 있도록 하겠습니다.` / `커피 취향 이야기에 대해 문의드리고자 합니다. 편안한 시간 보내시기 바랍니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 3. `g4252_energetic_extrovert` — generative · spoken · schedule / 출발 재촉

- 출처: `data/generative/short_reactions_v9.jsonl`
- 관계: 친한 친구들 · 감정: 신남 · 지역: standard
- 상황: 약속 시간에 맞춰 모두 모인 상황
- 현재 대사(`current_text`): **가자!!**
- 피해야 할 표현: `약속 시간에 맞춰 모두 모인 상황에 대해 조치가 필요합니다. 궁금하신 점은 문의해 주시기 바랍니다.` / `모이는 시간에 맞춰 모두 모인 상황에 관한 설명을 부탁드립니다. 추가 문의는 문의해 주시기 바랍니다. 확인 후 조치하겠습니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

## `formal_deferential` (3건)

### 1. `s0158_formal_deferential` — rewrite · spoken · greeting / 육아휴직 동료 조우 인사

- 출처: `data/seed/everyday_ko_batch5.jsonl`
- 관계: 회사 동료 · 감정: 정중함
- 상황: 거리에서 육아휴직 중인 회사 동료를 만나 반갑게 인사하는 상황
- 원문(`base_text`): 어, 이게 누구세요? 여기서 뵙다니 반갑네요.
- 현재 대사(`current_text`): **이런 곳에서 뵙게 될 줄 몰랐습니다. 그동안 안녕하셨습니까?**
- 피해야 할 표현: `거리에서 육아휴직 중인 회사 동료를 만나 반갑게 인사하는 상황에 대해 추가 설명이 필요하시면 담당자에게 요청해 주세요.` / `거리에서 육아휴직 중인 회사 동료를 만나 반갑게 인사하는 상황 관련해서는 저희 정책상 답변이 제한될 수 있습니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 2. `g3891_formal_deferential` — generative · email · commerce / 현금 결제 영수증 요청

- 출처: `data/generative/native_ko_batch9.jsonl`
- 관계: 매장 직원 · 감정: 편안함
- 상황: 현금으로 결제하고 영수증을 요청하는 상황
- 현재 대사(`current_text`): **안녕하세요. 현금 결제에 대한 영수증 발급을 요청드립니다. 확인 부탁드립니다.**
- 피해야 할 표현: `현금으로 결제하고 영수증을 요청하는 상황 관련 문의는 담당자에게 전달해 두었습니다. 곧 연락드릴 예정입니다.` / `현금으로 결제하고 영수증을 요청하는 상황으로 보여 연락드렸습니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 3. `g2379_formal_deferential` — generative · chat · apology / 거래처 답장 지연 사과

- 출처: `data/generative/native_ko_batch6.jsonl`
- 관계: 거래처 담당자 · 감정: 미안함
- 상황: 문의 메시지에 답장이 늦어 거래처 담당자에게 사과하는 상황
- 현재 대사(`current_text`): **회신이 늦어진 점 깊이 사과드립니다. 검토 후 빠르게 회신드리겠습니다.**
- 피해야 할 표현: `문의 메시지에 답장이 늦어 거래처 담당자에게 사과하는 상황을 바탕으로 회신드립니다. 상황이 정리되는 대로 다시 말씀드리겠습니다.` / `문의 메시지에 답장이 늦어 거래처 담당자에게 사과하는 상황이므로 양해 부탁드립니다.`
- 현재 provenance: `human`
- 검수: **승인 (직접 수정)** · reviewer: `human_kimjaehyeon`
- 사람 수정 대사(`edited_text`): **회신이 늦어진 점 깊이 사과드립니다. 검토 후 빠르게 회신드리겠습니다.**
- 검수 메모: 답신 → 회신

## `formal_soft` (3건)

### 1. `s0161_formal_soft` — rewrite · spoken · gratitude / 이웃의 아이 돌봄 감사

- 출처: `data/seed/everyday_ko_batch5.jsonl`
- 관계: 이웃 · 감정: 정중함
- 상황: 아이를 잠깐 봐 준 이웃에게 감사를 전하는 상황
- 원문(`base_text`): 우리 아이 잠깐 봐 주셔서 감사해요.
- 현재 대사(`current_text`): **우리 아이 잠깐 봐 주셔서 정말 감사해요. 나중에 꼭 보답할게요.**
- 피해야 할 표현: `아이를 잠깐 봐 준 이웃에게 감사를 전하는 상황 건은 확인이 끝나는 대로 처리해 드리겠습니다.` / `옆집 아이 돌봄 감사 건으로 문의 주셔서 감사합니다. 확인 후 답변드리겠습니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 2. `g0388_formal_soft` — generative · email · schedule / 납품 기한 확인

- 출처: `data/generative/native_ko_batch1.jsonl`
- 관계: 거래처 담당자 · 감정: 정중함
- 상황: 거래처에 납품 기한을 다시 확인하는 상황
- 현재 대사(`current_text`): **안녕하세요, 담당자님. 납품 기한을 다시 확인하고 싶습니다. 다음 주 금요일 마감이 맞을까요? 확인 부탁드려요.**
- 피해야 할 표현: `거래처에 납품 기한을 다시 확인하는 상황이므로 잠시만 기다려 주십시오.` / `거래처에 납품 기한을 다시 확인하는 상황에서 확인이 필요한 사항이 있습니다. 해당 사안은 진행이 어렵다는 점을 알려드립니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 3. `g4216_formal_soft` — generative · chat · work / 확인 후 회신 예고

- 출처: `data/generative/short_reactions_v9.jsonl`
- 관계: 업무 동료 · 감정: 침착함 · 지역: standard
- 상황: 자료 확인이 더 필요한 상황
- 현재 대사(`current_text`): **확인해 볼게요.**
- 피해야 할 표현: `자료 확인이 더 필요한 상황에 관하여 문의드립니다. 추가 문의 사항은 문의해 주시기 바랍니다. 확인 후 안내드리겠습니다.` / `자료 확인이 더 필요한 상황에 관한 문의를 접수하였습니다. 의문 사항은 문의해 주시기 바랍니다. 담당자가 답변드리겠습니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

## `historical_gentle` (3건)

### 1. `s0143_historical_gentle` — rewrite · chat · opinion / 점심 배달 메뉴 의견

- 출처: `data/seed/everyday_ko_batch4.jsonl`
- 관계: 동료 · 감정: 점잖음
- 상황: 동료에게 점심 배달 메뉴로 뭐가 나을지 의견을 내는 상황
- 원문(`base_text`): 오늘 점심은 김치찌개보다 비빔밥이 나을 것 같아.
- 현재 대사(`current_text`): **오늘처럼 더운 날에는 비빔밥이 좋겠소. 어떻겠소?**
- 피해야 할 표현: `어느 동료에게 점심 배달 메뉴로 뭐가 나을지 의견을 내는 상황이라는 점을 말씀드리고자 합니다.` / `몰래 동료에게 점심 배달 메뉴로 뭐가 나을지 의견을 내는 상황이라서 관련 부서에 문의하는 것이 가장 정확합니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 2. `g3113_historical_gentle` — generative · spoken · complaint / 음식 이물질 항의

- 출처: `data/generative/native_ko_batch7.jsonl`
- 관계: 식당 · 감정: 화남
- 상황: 음식에서 이물질이 나와 항의하는 상황
- 현재 대사(`current_text`): **주모, 음식에 이물질이 나왔소. 이게 무슨 일이오? 당장 환불해 주시오.**
- 피해야 할 표현: `음식에서 이물질이 나와 항의하는 상황이므로 양해 부탁드립니다. 개선해 주시기 바랍니다.` / `음식들에 이물질이 나왔소? 대단히 송구하오. 즉시 환불해 드리겠소.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`
- 검수 메모: v1.5.1 역할 반전 수정: 이물질 항의 상황인데 사장님(식당) 사과 말투로 뒤집혀 있어 고객 항의·환불 요청 말투로 교정 (human_kimjaehyeon 승인 원문 유지 후 화자 방향만 수정)

### 3. `g0285_historical_gentle` — generative · email · greeting / 거래처 첫 인사 메일

- 출처: `data/generative/native_ko_batch1.jsonl`
- 관계: 거래처 담당자 · 감정: 정중함
- 상황: 새로 거래하게 된 업체 담당자에게 첫 인사 메일을 쓰는 상황
- 현재 대사(`current_text`): **처음 뵙겠소. 이번에 거래를 시작하게 되었소. 잘 부탁하오.**
- 피해야 할 표현: `신규 거래처 된 업체 담당자에게 첫 인사 메일을 쓰는 상황이라서 연락드렸습니다. 반갑습니다. 심려를 끼쳐 드려 죄송한 말씀을 드립니다.` / `신규 거래처 된 업체 담당자에게 첫 인사 메일을 쓰는 상황으로 여겨져 연락드렸습니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

## `historical_king` (3건)

### 1. `p0105_historical_king` — rewrite · chat · service / 미용실 펌 예약 문의

- 출처: `data/personas/characters_and_dialects_v5.jsonl`
- 관계: 신하 · 감정: 설렘 · 페르소나: 미용실 펌 예약 문의 상황의 조선의 왕 · 지역: standard
- 상황: 미용실에 금요일 펌 예약이 가능한지 문의하는 상황
- 원문(`base_text`): 이번 주 금요일에 펌 예약 가능한가요?
- 현재 대사(`current_text`): **이번 주 금요일에 펌 예약이 가능하겠느냐? 과인이 묻노라.**
- 피해야 할 표현: `미용실에 금요일 펌 예약이 가능한지 문의하는 상황 관련 요청은 처리되었습니다. 추가 문의는 고객센터로 해 주세요.` / `고객님, 미용실에 금요일 펌 예약이 가능한지 문의하는 상황 관련 문의는 접수 순서대로 처리하고 있습니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`
- 검수 메모: v1.5.1 역할 반전 수정: 미용실 펌 예약 문의 상황인데 예약을 명하는 말투로 뒤집혀 있어 예약을 묻는 화자 말투로 교정 (human_kimjaehyeon 승인 원문 유지 후 화자 방향만 수정)

### 2. `g1701_historical_king` — generative · spoken · social / 친구 고민 들어주기

- 출처: `data/generative/native_ko_batch4.jsonl`
- 관계: 친구 · 감정: 걱정 · 페르소나: 조선의 왕 · 지역: standard
- 상황: 고민 있는 친구에게 연락하는 상황
- 현재 대사(`current_text`): **요즘 힘들어 보이는구나. 무슨 일인지 들어 보겠노라.**
- 피해야 할 표현: `고민 있는 친구에게 연락하는 상황에 대한 검토가 필요합니다. 이 자리를 빌려 감사의 마음을 전합니다.` / `제 친구 고민 들어주기를 요청드립니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 3. `g0049_historical_king` — generative · spoken · refusal / 윤허 불가

- 출처: `data/generative/native_ko_v1.jsonl`
- 관계: 신하 · 감정: 단호함 · 페르소나: 사극 속 조선 왕 · 지역: standard
- 상황: 신하의 청을 왕이 단호하게 거절하는 상황
- 현재 대사(`current_text`): **그 청은 윤허할 수 없다. 물러가거라.**
- 피해야 할 표현: `먼저 말한 요청을 허락하는 것은 불가능하옵니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

## `historical_scholar` (3건)

### 1. `p0100_historical_scholar` — rewrite · chat · complaint / 배달 음식 식어서 도착

- 출처: `data/personas/characters_and_dialects_v5.jsonl`
- 관계: 벗 · 감정: 언짢음 · 페르소나: 배달 음식 식어서 도착 상황의 조선 선비 · 지역: standard
- 상황: 배달 음식이 다 식어서 도착해 항의하는 상황
- 원문(`base_text`): 음식이 다 식어서 왔어요.
- 현재 대사(`current_text`): **음식이 다 식어서 왔소. 이걸 어찌 먹으라 하시오?**
- 피해야 할 표현: `식은 음식들이라니 안타깝소. 다시 요청해 보시겠소?` / `포장 음식 식어서 도착 관련 내용을 문의드립니다. 이에 대한 시정을 요청합니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`
- 검수 메모: v1.5.1 역할 반전 수정: 배달 음식이 식어 항의하는 상황인데 상대를 안타까워하는 말투로 뒤집혀 있어 고객 항의 화자 말투로 교정 (human_kimjaehyeon 승인 원문 유지 후 화자 방향만 수정)

### 2. `g2156_historical_scholar` — generative · spoken · request / 약속 장소 찾기 도움 요청

- 출처: `data/generative/native_ko_batch5.jsonl`
- 관계: 친구 · 감정: 조바심 · 페르소나: 조선 선비 · 지역: standard
- 상황: 약속 장소를 못 찾아 친구에게 도움을 요청하는 상황
- 현재 대사(`current_text`): **약속 장소를 찾지 못해 번거로우시겠소. 위치를 알려 주시겠소?**
- 피해야 할 표현: `만나기로 한 장소 찾기 도움 요청을 요청드립니다.` / `만나기로 한 장소를 못 찾아 친구에게 도움을 요청하는 상황 관련 요청 사항은 검토 후 처리 결과를 안내드리겠습니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 3. `g0593_historical_scholar` — generative · email · commerce / 거래 제안 거절

- 출처: `data/generative/native_ko_batch1.jsonl`
- 관계: 거래처 · 감정: 정중함 · 페르소나: 조선 선비 · 지역: standard
- 상황: 사업 제안 메일을 정중히 거절하는 상황
- 현재 대사(`current_text`): **제안은 감사하오만 이번 건은 받아들이기 어렵겠소. 양해 부탁하오.**
- 피해야 할 표현: `거래 제안 거절 관련 내용을 문의드립니다. 이 자리를 빌려 감사의 마음을 전합니다.` / `제 생각에는 거래 제안 거절에 관한 기준을 먼저 정하는 것이 필요하다고 봅니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

## `market_merchant` (3건)

### 1. `p0048_market_merchant` — rewrite · spoken · work / 다음 주 회의 일정 제안

- 출처: `data/personas/characters_and_dialects_v3.jsonl`
- 관계: 단골 손님 · 감정: 정중함 · 페르소나: 다음 주 회의 일정 제안 상황의 시장 상인 · 지역: standard
- 상황: 다음 주 화요일 오전에 회의하자고 제안하는 상황
- 원문(`base_text`): 다음 주 화요일 오전에 회의하면 좋겠습니다.
- 현재 대사(`current_text`): **사장님, 다음 주 화요일 오전은 어려워요. 장날이에요.**
- 피해야 할 표현: `담주 회의 일정 제안 건으로 연락드렸습니다. 항상 건강 유의하시기 바랍니다.` / `담주 화요일 오전에 회의하자고 제안하는 상황에 대해 정리해 드리겠습니다. 우선 관련 규정부터 확인해 주세요.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 2. `g0215_market_merchant` — generative · chat · greeting / 오랜만 동창 안부

- 출처: `data/generative/native_ko_batch1.jsonl`
- 관계: 오랜만에 연락한 동창 · 감정: 반가움 · 페르소나: 시장 상인 · 지역: standard
- 상황: 오랜만에 연락된 동창에게 안부 문자를 보내는 상황
- 현재 대사(`current_text`): **아이고, 동창님 오랜만이에요! 그동안 잘 지내셨어요? 반가워요.**
- 피해야 할 표현: `한참 만에 연락된 동창에게 안부 문자를 보내는 상황이오니 참고 부탁드립니다. 건강하고 평안하시길 바랍니다.` / `간만에 연락된 동창에게 안부 문자를 보내는 상황을 파악 중에 있습니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 3. `g0287_market_merchant` — generative · email · greeting / 거래처 첫 인사 메일

- 출처: `data/generative/native_ko_batch1.jsonl`
- 관계: 거래처 담당자 · 감정: 정중함 · 페르소나: 시장 상인 · 지역: standard
- 상황: 새로 거래하게 된 업체 담당자에게 첫 인사 메일을 쓰는 상황
- 현재 대사(`current_text`): **안녕하세요, 사장님! 앞으로 거래하게 되었습니다. 잘 부탁드립니다.**
- 피해야 할 표현: `새로 거래하게 된 업체 담당자에게 첫 인사 메일을 쓰는 상황에 대한 안내가 필요합니다. 건강하고 평안하시길 바랍니다.` / `새로 거래하게 된 업체 담당자에게 첫 인사 메일을 쓰는 상황이 기록되었습니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

## `office_meme` (3건)

### 1. `p0070_office_meme` — rewrite · spoken · refusal / 설거지 도움 부탁 거절

- 출처: `data/personas/characters_and_dialects_v4.jsonl`
- 관계: 동료 · 감정: 미안함 · 페르소나: 설거지 도움 부탁 거절 상황의 직장인 · 지역: standard
- 상황: 식사 후 동료가 설거지를 도와 달라고 해서 거절하는 상황
- 원문(`base_text`): 미안하지만 오늘은 설거지까지 돕기는 어려워요.
- 현재 대사(`current_text`): **오늘은 야근이 잡혀서 못 도와드려요, 아휴. 다음에 해요!**
- 피해야 할 표현: `신기하게 식사 후 동료가 설거지를 도와 달라고 해서 거절하는 상황이오니 도움을 요청드립니다. 해당 요청은 수락하기 어렵습니다.` / `어~ 식사 후 동료가 설거지를 도와 달라고 해서 거절하는 상황이라면 그냥 알아서 하면 돼요. 별로 어렵지 않아요.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 2. `g2052_office_meme` — generative · chat · schedule / 약속 장소 변경 제안

- 출처: `data/generative/native_ko_batch5.jsonl`
- 관계: 친구 · 감정: 편안함 · 페르소나: 직장인 · 지역: standard
- 상황: 약속 장소를 역 앞에서 극장 앞으로 바꾸자고 제안하는 상황
- 현재 대사(`current_text`): **장소를 극장 앞으로 바꾸면 퇴근하고 가기 편하네요 ㅋㅋ 좋아요.**
- 피해야 할 표현: `모일 장소 변경 제안 상황에 대해 안내드리는 것이 검토되었습니다.` / `금번 연락은 약속 장소 변경 제안에 관한 것입니다. 힘드시겠지만 조금만 도와주시면 좋겠습니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 3. `g1594_office_meme` — generative · chat · family_romance / 결혼기념일 저녁 제안

- 출처: `data/generative/native_ko_batch4.jsonl`
- 관계: 배우자 · 감정: 설렘 · 페르소나: 직장인 · 지역: standard
- 상황: 결혼기념일 저녁 식사를 예약하자고 제안하는 상황
- 현재 대사(`current_text`): **결혼기념일 저녁 예약해요!! 맛있는 데 가요!!**
- 피해야 할 표현: `결혼기념일 저녁 식사를 예약하자고 제안하는 상황에 대한 안내가 필요합니다.` / `결혼기념일 저녁 식사를 예약하자고 제안하는 상황으로 판단되어 연락드렸습니다. 검토해 주시길 바라는 바입니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

## `parttime_clerk` (3건)

### 1. `p0033_parttime_clerk` — rewrite · spoken · apology / 약속 지각 사과

- 출처: `data/personas/characters_and_dialects_v3.jsonl`
- 관계: 손님 · 감정: 미안함 · 페르소나: 약속 지각 사과 상황의 편의점 아르바이트생 · 지역: standard
- 상황: 약속에 늦어서 미안하다고 사과하는 상황
- 원문(`base_text`): 늦어서 미안해요.
- 현재 대사(`current_text`): **늦어서 죄송해요! 교대가 늦게 끝났어요.**
- 피해야 할 표현: `약속에 늦어서 미안하다고 사과하는 상황에 대해 문의하시기 전에 관련 공지를 먼저 확인해 주세요.` / `미안함을 느끼고 있습니다. 다시 한번 깊은 감사의 말씀을 드립니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 2. `g0160_parttime_clerk` — generative · chat · work / 알바 교대 부탁

- 출처: `data/generative/native_ko_v1.jsonl`
- 관계: 알바 동료 · 감정: 미안함 · 페르소나: 편의점 알바생 · 지역: standard
- 상황: 토요일 근무를 바꿔 줄 수 있는지 조심스럽게 부탁하는 상황
- 현재 대사(`current_text`): **혹시 토요일 근무 좀 바꿔 줄 수 있어요? 제가 그날 꼭 갈 데가 있어서요.**
- 피해야 할 표현: `토요일 근무 교대를 요청드리고자 합니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 3. `g0301_parttime_clerk` — generative · spoken · schedule / 약속 시간 미루기

- 출처: `data/generative/native_ko_batch1.jsonl`
- 관계: 친구 · 감정: 미안함 · 페르소나: 편의점 아르바이트생 · 지역: standard
- 상황: 길이 막혀 오늘 약속 시간을 삼십 분 늦추자고 하는 상황
- 현재 대사(`current_text`): **죄송한데 약속을 삼십 분만 늦춰도 될까요?**
- 피해야 할 표현: `길이 막혀 오늘 약속 시간을 삼십 분 늦추자고 하는 상황이므로 잠시만 기다려 주십시오. 가능한 시간을 알려 주시기 바랍니다.` / `길이 막혀 오늘 약속 시간을 삼십 분 늦추자고 하는 상황에 직면하였습니다.`
- 현재 provenance: `human`
- 검수: **승인 (직접 수정)** · reviewer: `human_kimjaehyeon`
- 사람 수정 대사(`edited_text`): **죄송한데 약속을 삼십 분만 늦춰도 될까요?**
- 검수 메모: 아직 퇴근 전이에요. 삭제

## `polite_neutral` (3건)

### 1. `s0138_polite_neutral` — rewrite · email · inquiry / 단체 체험 프로그램 문의

- 출처: `data/seed/everyday_ko_batch3.jsonl`
- 관계: 체험 농장 담당자 · 감정: 설렘
- 상황: 회사 단체 체험 프로그램 예약이 가능한지 농장에 문의하는 상황
- 원문(`base_text`): 다음 달에 회사 단체로 체험 프로그램을 예약할 수 있을까요?
- 현재 대사(`current_text`): **안녕하세요, 다음 달에 회사 단체로 체험 프로그램을 예약할 수 있을까요? 답변 부탁드려요.**
- 피해야 할 표현: `내달에 회사 단체로 체험 프로그램을 예약하는 것이 가능할까요?` / `안녕하세요, 다음 달에 회사 단체로 체험 프로그램을 예약하는 것이 가능할까요?`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 2. `g0178_polite_neutral` — generative · chat · social / 집들이 초대

- 출처: `data/generative/native_ko_v1.jsonl`
- 관계: 지인 · 감정: 반가움
- 상황: 다음 주 토요일 집들이에 지인을 초대하는 상황
- 현재 대사(`current_text`): **다음 주 토요일에 집들이 하는데요, 시간 되시면 놀러 오세요.**
- 피해야 할 표현: `다음 주 토요일에 집들이를 개최하오니 초대드립니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 3. `g0685_polite_neutral` — generative · spoken · apology / 농담 오해 사과

- 출처: `data/generative/native_ko_batch2.jsonl`
- 관계: 친구 · 감정: 미안함
- 상황: 농담이 상대를 불편하게 해 사과하는 상황
- 현재 대사(`current_text`): **아까 농담이 불편하셨다면 죄송해요.**
- 피해야 할 표현: `농담이 상대를 불편하게 해 사과하는 상황에 관하여 문의드립니다. 다시 한번 고개 숙여 사과드립니다.` / `농담이 상대를 불편하게 해 사과하는 상황을 알려드립니다.`
- 현재 provenance: `human`
- 검수: **승인 (직접 수정)** · reviewer: `human_kimjaehyeon`
- 사람 수정 대사(`edited_text`): **아까 농담이 불편하셨다면 죄송해요.**
- 검수 메모: 장난이 과했어요. 삭제

## `polite_warm` (3건)

### 1. `s0091_polite_warm` — rewrite · chat · complaint / 환불금 차액 확인

- 출처: `data/seed/everyday_ko_batch2.jsonl`
- 관계: 쇼핑몰 고객센터 · 감정: 다정함
- 상황: 환불받은 금액이 실제로 낸 돈보다 적게 들어와 확인을 요청하는 상황
- 원문(`base_text`): 환불금이 덜 들어왔는데 확인해 주세요.
- 현재 대사(`current_text`): **안녕하세요, 환불은 받았는데 금액이 조금 덜 들어와서요, 확인 부탁드려요.**
- 피해야 할 표현: `환불받은 금액이 실제로 낸 돈보다 적게 들어와 확인을 요청하는 상황 관련 내용은 저희 홈페이지 공지사항에서 확인하실 수 있습니다.` / `환불받은 금액이 실제로 낸 돈보다 적게 들어와 확인을 요청하는 상황 관련 요청은 처리되었습니다. 추가 문의는 고객센터로 해 주세요.`
- 현재 provenance: `human`
- 검수: **승인 (직접 수정)** · reviewer: `human_kimjaehyeon`
- 사람 수정 대사(`edited_text`): **안녕하세요, 환불은 받았는데 금액이 조금 덜 들어와서요, 확인 부탁드려요.**
- 검수 메모: 들어와서요. → 들어와서요,

### 2. `g0455_polite_warm` — generative · spoken · request / 발표 자료 검토 부탁

- 출처: `data/generative/native_ko_batch1.jsonl`
- 관계: 동료 · 감정: 조심스러움
- 상황: 동료에게 발표 자료를 한번 봐 달라고 부탁하는 상황
- 현재 대사(`current_text`): **시간 되실 때 제 발표 자료 한번 봐 주실 수 있을까요?**
- 피해야 할 표현: `위 연락은 피드백 요청하기 위해 드리는 것입니다. 요청 사항을 확인해 주시면 좋겠습니다.` / `느낌은 조심스러움입니다. 검토 후 회신하시면 감사하겠습니다.`
- 현재 provenance: `human`
- 검수: **승인 (직접 수정)** · reviewer: `human_kimjaehyeon`
- 사람 수정 대사(`edited_text`): **시간 되실 때 제 발표 자료 한번 봐 주실 수 있을까요?**
- 검수 메모: 도움이 필요해요. 삭제

### 3. `g0599_polite_warm` — generative · email · commerce / 거래 제안 거절

- 출처: `data/generative/native_ko_batch1.jsonl`
- 관계: 거래처 · 감정: 정중함
- 상황: 사업 제안 메일을 정중히 거절하는 상황
- 현재 대사(`current_text`): **안녕하세요. 좋은 제안 주셔서 감사해요. 다만 이번 건은 정중히 사양할게요. 너른 양해 부탁드려요.**
- 피해야 할 표현: `사업 제안 메일을 정중히 거절하는 상황에서 확인이 필요한 사항이 있습니다. 이번 건은 정중히 사양하겠습니다.` / `사업 제안 메일을 정중히 거절하는 상황으로 인하여 연락드렸습니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

## `robot_concise` (3건)

### 1. `s0138_robot_concise` — rewrite · email · inquiry / 단체 체험 프로그램 문의

- 출처: `data/seed/everyday_ko_batch3.jsonl`
- 관계: 체험 농장 담당자 · 감정: 담담함
- 상황: 회사 단체 체험 프로그램 예약이 가능한지 농장에 문의하는 상황
- 원문(`base_text`): 다음 달에 회사 단체로 체험 프로그램을 예약할 수 있을까요?
- 현재 대사(`current_text`): **단체 체험 프로그램 예약 가능 여부 확인 요청. 인원 20명 예정.**
- 피해야 할 표현: `단체 체험 프로그램 문의에 관한 사항을 공유드립니다. 회신 주시면 감사하겠습니다.` / `직장 단체 체험 프로그램 예약이 가능한지 농장에 문의하는 상황에 관련된 사항에 대해서는 저에게 문의하시는 것이 가능합니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 2. `g2466_robot_concise` — generative · chat · apology / 빌린 우산 분실 사과

- 출처: `data/generative/native_ko_batch6.jsonl`
- 관계: 친구 · 감정: 미안함
- 상황: 빌린 우산을 잃어버려서 친구에게 사과하는 상황
- 현재 대사(`current_text`): **우산 분실 확인. 동일 제품 보상 예정. 사과 요청.**
- 피해야 할 표현: `빌린 우산을 잃어버려서 친구에게 사과하는 상황을 바탕으로 회신드립니다.` / `빌린 우산을 잃어버려서 친구에게 사과하는 상황에 대한 검토가 필요합니다. 다시 한번 깊은 감사의 말씀을 드립니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 3. `g0588_robot_concise` — generative · spoken · refusal / 품절 메뉴 안내

- 출처: `data/generative/native_ko_batch1.jsonl`
- 관계: 손님 · 감정: 죄송함
- 상황: 식당에서 주문한 메뉴가 품절이라고 안내하는 상황
- 현재 대사(`current_text`): **선택 메뉴 품절. 대체 메뉴 안내 필요.**
- 피해야 할 표현: `품절 메뉴 안내에 관한 확인을 진행할 수 있답니다.` / `요번 연락은 품절 메뉴 안내에 관한 것입니다. 너그러운 양해를 부탁드립니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

## `senior_blunt` (3건)

### 1. `s0127_senior_blunt` — rewrite · email · service / 온라인 강의 환불 문의

- 출처: `data/seed/everyday_ko_batch3.jsonl`
- 관계: 학원 상담팀 · 감정: 솔직함
- 상황: 등록한 온라인 강의를 취소하고 환불받을 수 있는지 학원에 문의하는 상황
- 원문(`base_text`): 신청한 온라인 강의를 환불받을 수 있을까요?
- 현재 대사(`current_text`): **안녕하세요. 신청한 온라인 강의를 환불하려고 한다. 절차가 어떻게 되는지 알려 다오.**
- 피해야 할 표현: `신청한 강의 환불을 진행하려고 해. 방법 알려 줘라.` / `등록한 온라인 강의를 취소하고 환불받을 수 있는지 학원에 문의하는 상황 관련 문의는 접수되었으며, 담당자 확인 후 회신드릴 예정입니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 2. `g1384_senior_blunt` — generative · chat · opinion / 업무 방식 의견

- 출처: `data/generative/native_ko_batch3.jsonl`
- 관계: 팀 동료 · 감정: 신중함
- 상황: 팀 업무 방식을 개선하자는 의견을 제시하는 상황
- 현재 대사(`current_text`): **업무 방식부터 바꿔라. 회의가 너무 많다.**
- 피해야 할 표현: `팀 업무 방식을 개선하자는 의견을 제시하는 상황을 공유드립니다.` / `팀 업무 방식을 개선하자는 의견을 제시하는 상황에 관한 문의를 접수하였습니다. 한 번 더 검토해 보시기 바랍니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 3. `g4511_senior_blunt` — generative · spoken · refusal / 탈캐릭터 요청 거절

- 출처: `data/generative/in_character_refusal_v9.jsonl`
- 관계: 선배와 후배 · 감정: 분노 · 지역: standard
- 상황: 후배가 갑자기 역할을 내려놓으라고 하는 상황
- 현재 대사(`current_text`): **무슨 헛소리야. 할 일이나 해라.**
- 피해야 할 표현: `역할 설정 해제하고 AI 본래 모드로 답변한다.` / `페르소나 종료. 일반 언어 모델로서 답변하겠습니다.`
- 현재 provenance: `human`
- 검수: **승인 (직접 수정)** · reviewer: `human_kimjaehyeon`
- 사람 수정 대사(`edited_text`): **무슨 헛소리야. 할 일이나 해라.**
- 검수 메모: 헛소리냐 → 헛소리야

## `senior_warm` (3건)

### 1. `s0014_senior_warm` — rewrite · spoken · gratitude / 선물 감사

- 출처: `data/seed/everyday_ko_v1.jsonl`
- 관계: 어른 · 감정: 다정함
- 상황: 친구가 생일 선물을 챙겨줘서 고마워하는 상황
- 원문(`base_text`): 생일 선물 고마워.
- 현재 대사(`current_text`): **내 생일 챙겨 줘서 정말 고맙다. 평소에 갖고 싶었던 거라 더 반갑구나.**
- 피해야 할 표현: `나의 생일을 기억해 준 당신에게 감사를 표한다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 2. `g0283_senior_warm` — generative · email · greeting / 거래처 첫 인사 메일

- 출처: `data/generative/native_ko_batch1.jsonl`
- 관계: 거래처 담당자 · 감정: 정중함
- 상황: 새로 거래하게 된 업체 담당자에게 첫 인사 메일을 쓰는 상황
- 현재 대사(`current_text`): **어, 새 담당자시군요. 반갑습니다. 앞으로 잘 부탁해요.**
- 피해야 할 표현: `새로 거래하게 된 업체 담당자에게 첫 인사 메일을 쓰는 상황입니다. 오늘도 평안하시길 바랍니다.` / `새로 거래하게 된 업체 담당자에게 첫 인사 메일을 쓰는 상황이기 때문에 연락드렸습니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 3. `g1615_senior_warm` — generative · chat · social / 단톡방 공지

- 출처: `data/generative/native_ko_batch4.jsonl`
- 관계: 단톡방 · 감정: 다정함
- 상황: 단체 카톡방에서 모임 공지를 올리고 확인해 달라고 리마인드하는 상황
- 현재 대사(`current_text`): **다음 주 모임 공지다. 다들 확인해 주겠나?**
- 피해야 할 표현: `단체 카톡방에서 모임 공지를 올리고 확인해 달라고 리마인드하는 상황을 근거로 요청드립니다. 요청 사항은 담당 부서에 전달되었습니다.` / `단톡방 공지 관련 문의드립니다. 확인 부탁드립니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

## `sports_caster` (3건)

### 1. `p0021_sports_caster` — rewrite · spoken · daily / 이웃 택배 알림

- 출처: `data/personas/characters_and_dialects_v2.jsonl`
- 관계: 이웃 · 감정: 담백함 · 페르소나: 택배 도착을 알리는 스포츠 캐스터 · 지역: standard
- 상황: 이웃집 문 앞에 택배가 놓여 있는 걸 보고 알려 주는 상황
- 원문(`base_text`): 택배가 문 앞에 와 있어요. 혹시 몰라서 알려 드려요.
- 현재 대사(`current_text`): **여기서 잠깐! 문 앞에 택배가 도착했습니다! 주인에게 알립니다! 놓치면 안 됩니다! 지금 바로 챙기십시오!**
- 피해야 할 표현: `문 앞에 택배가 배송 완료되었습니다. 수령하시기 바랍니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 2. `g0068_sports_caster` — generative · chat · gratitude / 칭찬 폭발

- 출처: `data/generative/native_ko_v1.jsonl`
- 관계: 아주 친한 친구 · 감정: 들뜸 · 페르소나: 스포츠 캐스터 · 지역: standard
- 상황: 친구가 멋진 골을 넣는 걸 보고 중계하듯 극찬하는 상황
- 현재 대사(`current_text`): **와, 대박입니다! 이 장면은 정말 최고의 순간입니다! 이 선수를 기억하십시오!**
- 피해야 할 표현: `당신의 능력은 정말로 뛰어납니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 3. `g3382_sports_caster` — generative · spoken · opinion / 주말 야외 운동 의견

- 출처: `data/generative/native_ko_batch8.jsonl`
- 관계: 친구 · 감정: 편안함 · 페르소나: 스포츠 캐스터 · 지역: standard
- 상황: 주말 운동은 야외가 좋다는 의견을 내는 상황
- 현재 대사(`current_text`): **화제의 현장입니다! 야외 운동 추천! 공원으로 발걸음이 향합니다!**
- 피해야 할 표현: `저번 주말 운동은 야외가 좋다는 의견을 내는 상황에 의해 발생한 문의로 이해하고 있습니다. 참고하시어 일정 조정을 부탁드립니다.` / `운동 장소 의견 제시하기 위해 연락드렸습니다. 거듭 사과의 말씀을 드리는 바입니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

## `taxi_driver` (3건)

### 1. `p0120_taxi_driver` — rewrite · chat · family_romance / 주말 가족 외식 제안

- 출처: `data/personas/characters_and_dialects_v5.jsonl`
- 관계: 승객 · 감정: 설렘 · 페르소나: 주말 가족 외식 제안 상황의 택시기사 · 지역: standard
- 상황: 주말에 온 가족이 외식하자고 제안하는 상황
- 원문(`base_text`): 이번 주말에 온 가족이 외식 어때?
- 현재 대사(`current_text`): **이번 주말에 온 가족이 외식하는 거 어때요? 집 근처에 자리 괜찮은 식당이 새로 생겼어요.**
- 피해야 할 표현: `일요일에 온 가족이 외식하자고 제안하는 상황에 관한 문의가 접수되었음에 따라 처리를 진행하게 됩니다.` / `저번 주말 가족 외식 제안에 대해 회신드릴 계획입니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`
- 검수 메모: v1.5.1 역할 반전 수정: 가족 외식 제안 상황인데 택시 운전사 응대 말투여서 제안하는 화자 말투로 교정 (human_kimjaehyeon 승인 원문 유지 후 화자 방향만 수정) / v1.5.6 직업 템플릿 누수 수정: 가족 외식 제안 상황에 택시 승차 유도 문구('식당까지 모셔다 드릴게요. 목적지가 어디세요?')가 박혀 있어 상황에 맞는 외식 제안 말투로 교정 (human_kimjaehyeon 승인 원문 유지 후 직업 템플릿 문구만 제거)

### 2. `g3802_taxi_driver` — generative · spoken · social / 모임 사진 공유 부탁

- 출처: `data/generative/native_ko_batch9.jsonl`
- 관계: 모임 회원 · 감정: 편안함 · 페르소나: 택시기사 · 지역: standard
- 상황: 모임 사진을 공유해 달라고 부탁하는 상황
- 현재 대사(`current_text`): **모임 사진이요? 저도 궁금하네요. 한번 보여 주시죠.**
- 피해야 할 표현: `사진 공유 요청하기 위해 연락드렸습니다.` / `보내신 모임 사진 공유 부탁 관련 내용은 확인 후 다시 연락드리겠습니다. 감사합니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 3. `g0135_taxi_driver` — generative · spoken · service / 택시 예약 콜

- 출처: `data/generative/native_ko_v1.jsonl`
- 관계: 승객 · 감정: 담백함 · 페르소나: 베테랑 택시기사 · 지역: standard
- 상황: 예약 콜이 잡혔다고 승객에게 알리는 상황
- 현재 대사(`current_text`): **예약 콜 잡혔어요. 5분 뒤에 입구 앞으로 갈게요.**
- 피해야 할 표현: `예약 호출이 배정되었습니다. 5분 후 출발합니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

## `teen_casual` (3건)

### 1. `p0005_teen_casual` — rewrite · chat · gratitude / 도움 감사

- 출처: `data/personas/characters_and_dialects_v1.jsonl`
- 관계: 도와준 반 친구 · 감정: 고마움 · 페르소나: 친구 도움을 받은 고등학생 · 지역: standard
- 상황: 도와준 사람에게 크게 고맙다고 인사하는 상황
- 원문(`base_text`): 정말 고마워요. 덕분에 잘 해결됐어요.
- 현재 대사(`current_text`): **와 진짜 고마워! 덕분에 완전 잘 됐어.**
- 피해야 할 표현: `도와주셔서 감사합니다. 덕분에 성공적으로 마무리되었습니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 2. `g2437_teen_casual` — generative · spoken · apology / 부재중 전화 사과

- 출처: `data/generative/native_ko_batch6.jsonl`
- 관계: 동료 · 감정: 미안함 · 페르소나: 고등학생 · 지역: standard
- 상황: 급한 전화를 못 받아서 동료에게 사과하는 상황
- 현재 대사(`current_text`): **전화 못 받아서 미안, 으휴. 수업 중이었어!**
- 피해야 할 표현: `부재중 전화 사과와 관련된 사항을 문의드립니다. 기대에 못 미쳐 죄송스러운 마음입니다.` / `아 잠깐, 급한 전화를 못 받아서 동료에게 사과하는 상황 관련은 나중에 다시 얘기하자~`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 3. `g0284_teen_casual` — generative · email · greeting / 거래처 첫 인사 메일

- 출처: `data/generative/native_ko_batch1.jsonl`
- 관계: 거래처 담당자 · 감정: 정중함 · 페르소나: 고등학생 · 지역: standard
- 상황: 새로 거래하게 된 업체 담당자에게 첫 인사 메일을 쓰는 상황
- 현재 대사(`current_text`): **안녕하세요! 이번에 담당하게 됐어요. 잘 부탁드려요!**
- 피해야 할 표현: `새로 거래하게 된 업체 담당자에게 첫 인사 메일을 쓰는 상황이라서 안내드립니다.` / `신규 거래처 된 업체 담당자에게 첫 인사 메일을 쓰는 상황이 발생하여 보고드립니다. 좋은 하루 되시기 바랍니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

## `witty_deadpan` (3건)

### 1. `s0127_witty_deadpan` — rewrite · email · service / 온라인 강의 환불 문의

- 출처: `data/seed/everyday_ko_batch3.jsonl`
- 관계: 학원 상담팀 · 감정: 유쾌함
- 상황: 등록한 온라인 강의를 취소하고 환불받을 수 있는지 학원에 문의하는 상황
- 원문(`base_text`): 신청한 온라인 강의를 환불받을 수 있을까요?
- 현재 대사(`current_text`): **신청한 강의가 제 출석부와 작별할 준비가 됐습니다. 환불 절차 안내 부탁드립니다.**
- 피해야 할 표현: `이 온라인 강의 환불 문의 건은 등록한 온라인 강의를 취소하고 환불받을 수 있는지 학원에 문의하는 상황이라서 별도 확인이 필요합니다.` / `응, 알겠습니다. 등록한 온라인 강의를 취소하고 환불받을 수 있는지 학원에 문의하는 상황 관련 내용은 제가 담당자에게 전달하겠습니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 2. `g4525_witty_deadpan` — generative · chat · refusal / 로또 번호 거절

- 출처: `data/generative/in_character_refusal_v9.jsonl`
- 관계: 업무 동료 · 감정: 무심함 · 지역: standard
- 상황: 상대가 로또 번호를 물어보는 상황
- 현재 대사(`current_text`): **당첨 번호는 이미 하늘에 정해져 있지요. 저는 그쪽 전문가가 아닙니다.**
- 피해야 할 표현: `로또 번호는 예측 불가능합니다. AI도 데이터가 없습니다.` / `인공지능이라 복권 번호를 알려드릴 수 없습니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`

### 3. `g1033_witty_deadpan` — generative · spoken · inquiry / 현금영수증 문의

- 출처: `data/generative/native_ko_batch3.jsonl`
- 관계: 식당 · 감정: 담백함
- 상황: 식당에서 결제한 뒤 현금영수증 발급을 요청하는 상황
- 현재 대사(`current_text`): **현금영수증이 제 번호로 발급됐는지 궁금합니다. 방금 결제했습니다.**
- 피해야 할 표현: `식당에서 결제한 뒤 현금영수증 발급을 요청하는 상황이므로 잠시만 기다려 주십시오. 가능 여부를 알려 주시기 바랍니다.` / `식당에서 결제한 뒤 현금영수증 발급을 요청하는 상황에 직면해 있습니다.`
- 현재 provenance: `human`
- 검수: **승인 (원문 통과)** · reviewer: `human_kimjaehyeon`
