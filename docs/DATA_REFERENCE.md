# ko-maltu-db 데이터 레퍼런스 (v1.6.1)

이 문서는 `README.md`에서 분리한 상세 데이터 레퍼런스입니다. 버전별 변경 기록은 [CHANGELOG.md](../CHANGELOG.md), 도구 사용법은 [TOOLS.md](TOOLS.md), 저장소 첫 안내는 [README.md](../README.md)를 참고하세요.

- 현재 데이터: **v1.6.1** (데이터 내용은 v1.6.0과 동일 — v1.6.1은 쇼케이스·스킬 번들 릴리즈) · **10,866건** · 데이터 JSONL **39개** · 캐릭터 시트 **100종** · 36종 말투 · 16개 도메인 · 299개 상황
- `provenance`: `human` **108건 (1.0%)** · `synthetic_edited` **10,758건 (99.0%)** · `synthetic_raw` 0건 — 최초 36개 전 스타일 108건 사람 검수 골든셋 포함 (`human: 108 / synthetic_edited: 10,758`, 캐릭터 시트 100종은 전부 `synthetic_edited`)
- 최신 품질 감사: [eval/QUALITY_AUDIT_v1.6.0.md](../eval/QUALITY_AUDIT_v1.6.0.md) · [eval/audit_v1_6_0_summary.json](../eval/audit_v1_6_0_summary.json) · [eval/release_diff_v1.6.0.md](../eval/release_diff_v1.6.0.md) · `scripts/migrate_v1_6_0.py`(`--check` 멱등) · `scripts/audit_v1_6_0.py` (이전 감사는 `eval/archive/`)

## 데이터 현황 (v1.6.1)

### 트랙 요약 (3트랙 + v1.1.0 신규 3트랙)

| 트랙 | 폴더 | 스키마 | 내용 | 건수 |
| --- | --- | --- | --- | ---: |
| **A · 리라이트** (`rewrite`) | `data/seed/`, `data/personas/` | `schema/maltu.schema.json` | 같은 의도의 병렬 변환 레코드(하위 호환 유지) | **5,000건** · 299개 상황 |
| **B · 순수 생성형** (`generative`) | `data/generative/` (`native_ko_v1` + `batch1`~`batch9` + `rare_v8` + `v9` 3종) | `schema/generative.schema.json` | `situation`+`intent` → 자연스러운 한국어 `text` | **4,600건** · 36종 말투 · 16개 도메인 |
| **C · 멀티턴** (`multiturn`) | `data/multiturn/` (`conversations_v1` + `batch1`~`batch5` + `rare_v8`) | `schema/multiturn.schema.json` | 2~4턴 대화 1,040개(총 3,312턴), `style_shift` 97.2% | **1,040대화 / 3,312턴** |
| **D · 긴 호흡** (`long_horizon`, v1.1.0) | `data/multiturn/long_horizon_v11.jsonl` | `schema/long_horizon.schema.json` | 8~12턴 시나리오 26개(총 240턴), 턴별 `affection`·`stage`·`tension` 변화 추적 | **26대화 / 240턴** |
| **E · 감정 변주** (`emotion_matrix`, v1.1.0) | `data/emotion_matrix/emotion_matrix_v11.jsonl` | `schema/emotion_matrix.schema.json` | 20개 (style, intent) 그룹 × 5감정(평온·다급·냉소·분노·장난) | **100건** |
| **F · 거친 입력 방어** (`adversarial`, v1.1.0) | `data/adversarial/noise_oof_defense_v11.jsonl` | `schema/adversarial.schema.json` | 20시트 × 5공격 유형(`typo`·`slang`·`code_mix`·`out_of_world`·`persona_break`) | **100건** |
| **합계** | 39개 데이터 JSONL | | | **10,866건** |

- 트랙 B **`tension` 분포**: `low` 2,880 · `mid` 1,221 · `high` 341 · `explosive` 158 (v1.1.0에서 사과/항의 역전 6건의 tension을 `high`로 바로잡아 반영)
- 트랙 C **턴별 `tension` 분포**: `low` 1,797 · `mid` 1,204 · `high` 270 · `explosive` 41 · **`style_shift: true` 1,011/1,040 (97.2%)**
- 트랙 D **턴별 `tension` 분포**: `low` 110 · `mid` 95 · `high` 35, 호감도 시작→끝 1→8(11대화)·1→9(14대화)·1→10(1대화) 상승 아크 26개
- 트랙 E **감정 분포**: `calm` 20 · `urgent` 20 · `cynical` 20 · `angry` 20 · `playful` 20
- 트랙 F **공격 유형 분포**: `typo` 20 · `slang` 20 · `code_mix` 20 · `out_of_world` 20 · `persona_break` 20
- 트랙 B 말투는 36종을 고르게 배분했고(v0.6.0까지 110~116), v0.8.0 희소 보강 200건으로 `customer_support` 35건 · 지역 방언 5종 각 33건을 더했으며, v0.9.0 3종 샤드(전체 36종 말투 커버)를 더해 스타일별 **120~163건**이 되었습니다.
- 트랙 C 턴 수 구성: 2턴 158대화 · 3턴 532대화 · 4턴 350대화(총 3,312턴)
- 리라이트 트랙(트랙 A)은 v0.5.0까지의 10개 파일에 v0.6.0 신규 샤드 5개(`everyday_ko_batch3`~`batch5`, `characters_and_dialects_v4`, `v5`)를 더해 **15개 파일**(`data/seed/` 9개 + `data/personas/` 6개)입니다.
- **방언 권역 `region` (v1.4.4)**: 비시트 `dialect_*` 레코드 **1,454건 전부**에 `region`이 있습니다(`gyeongsang` 295 · `jeju` 294 · `jeolla` 289 · `chungcheong` 288 · `gangwon` 288). Track D(`long_horizon_v11.jsonl` 3건)·Track F(`noise_oof_defense_v11.jsonl` 10건)에 빠져 있던 13건을 v1.4.4에서 채웠고, `schema/long_horizon.schema.json`·`schema/adversarial.schema.json`에 선택 `region` 속성(enum 6종)을 추가했습니다.

### 출처(`provenance`) 분포 (v1.0.0 · `python3 scripts/stats.py`)

| provenance | 전체 레코드 | rewrite | generative | multiturn | long_horizon | emotion_matrix | adversarial | 비율 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `human` | **108** | 36 | 72 | 0 | 0 | 0 | 0 | 1.0% |
| `synthetic_edited` | **10,758** | 4,964 | 4,528 | 1,040 | 26 | 100 | 100 | 99.0% |
| `synthetic_raw` | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0.0% |

- 캐릭터 시트 100종은 모두 `provenance: "synthetic_edited"`입니다(시트 포함 10,966건 기준 `human` 108 · `synthetic_edited` 10,858).
- **사람 검수 골든셋 (v1.5.0, 최초 36개 전 스타일 108건)**: 김재현님(`human_kimjaehyeon`)이 `eval/human_golden_candidates_styles_108.csv`의 36개 style × 3건(rewrite 1 + generative 2 = 108건)을 직접 검수해 **원문 통과 94건 + 직접 수정 14건**을 확정했습니다. 108건 전부 `provenance: "human"` · `reviewed_by_native: true`(rewrite 36 · generative 72, spoken 42 · chat 40 · email 26, 25개 파일)이며, `eval/human_golden_candidates_styles_108.csv` 108/108 `approved=TRUE` · `eval/human_golden_quick30.csv` 30/30 `approved=TRUE`(직접 수정 8건)입니다. 나머지 10,758건은 `synthetic_edited` 그대로입니다.
- **v1.5.5 Cycle 4 감사**: 생성형 응대자 화법 잔여 68건/43그룹을 전수 판독해 **150건**(`migrate_v1_5_5.py::GEN_TEXT_FIX`, human `g3943` 1건은 `review_notes`·검수 시트·골든 `hg047` 동기화)을 화자 입장으로 교정(정제 탐지기 0건/0그룹) · `avoid_examples` 0.9+ 반복 가족 750→280쌍(deul 356→126 · jinhaeng 342→106 · dangsin 20→16 · 기타 32, 20,476/20,476 고유 유지) · `'주말'` 시작 785항목 변주 · DPO `ending_mismatch` `max_sentence_chars` 초과 319→0 · DPO `rejected` 첫 글자 `주` 4.48%→1.58%(top-1 `이` 3.07%) · Track C 턴 시작어 3회 이상 반복 2대화(`m0952`·`m0660`) 교정로 0 · Track F 재판독 변경 0. `eval/QUALITY_AUDIT_v1.5.5.md` · `scripts/audit_v1_5_5.py`.
- **v1.6.0 Cycle 9 감사**: DPO `rejected` 첫 글자 top-1 `어` 574(2.42%)→**`저` 424(1.79%)** · 첫 어절 top-1 `내일` 220(0.93%)→**`제가` 184(0.78%)** · 고유 첫 글자 425→**438** · 고유 첫 어절 2,506→**2,552** (`_HEAVY_FIRST_CHARS` +{어,주,다,내,우} · `_ENDING_PREPEND_EXTRAS_160`) · `taboo_word` **상황 인지 fallback 697→1,396쌍(71.2%)** · 장면 4/5 · 15장면 문장 252→**619종** · fallback 문장 761→**1,130종** · 최대 반복 13→**6** · `마법`·`드래곤` 풀 123→**135종** · `과인` 44+30종 · `avoid_examples` 첫 어절 top-1 `약속` 163(0.80%)→**`업무` 127(0.62%)** · 첫 글자 top-1 `지`·`회` 342(1.67%)→**`이` 279(1.36%)** · 고유 첫 어절 2,176→**2,232** · 고유 첫 글자 409→**421**(+12) · `OPENING_RULES_160` 54규칙 · `avoid_examples` 20,476/20,476 고유 · 0.9+ 3쌍(최고 0.987) · 14자 끝말 최대 36(끝말 5,196종) 유지.
- **v1.5.9 Cycle 8 감사**: 14자 끝말 전역 최대 반복 50→**36**(40 초과 0종 · 유지 목표 36 · 끝말 4,985→**5,195종** · 파일 내 10 유지; 변주 없던 41종에 `EXTRA_TAIL_VARIANTS_159` 214변주 추가) · `avoid_examples` 20,476/20,476 고유 · 0.9+ **3쌍**(`g4003`·`g4005`·`g4597`, 최고 0.987) 유지 · `avoid` 첫 어절 top-1 `그` 230(1.12%)→**`약속` 163(0.80%)** · 첫 글자 top-1 `배` 444(2.17%)→**`지`·`회` 342(1.67%)** · 고유 첫 어절 2,134→**2,176** · `taboo_word` 상황 인지 fallback 15장면 252문장(697쌍·353문장·78시트) · fallback 문장 395→**761종** · 최대 반복 15→**13** · `마법`·`드래곤` 풀 93→**123종** · `wrong_addressing` 호명 접두 **`당신` 158→134 · `귀하` 144→103**(18종) — 재현 `scripts/migrate_v1_5_9.py --check` · `scripts/audit_v1_5_9.py` · `eval/QUALITY_AUDIT_v1.5.9.md`.
- **v1.5.8 Cycle 7 감사**: DPO `rejected` 첫 어절 `안녕하세요,` 380(1.60%)→`내일` 220(0.93%) · 첫 글자 `그` 648(2.73%)→`어` 574(2.42%) · 고유 첫 어절 2,419 · 고유 첫 글자 423 (`_HEAVY_FIRST_CHARS`에 `안`·`그`) · `taboo_word` 문맥 fallback 문장 99→**395종** · 최대 반복 79→**15** · `과인이 이리 말하노라.` **1→0쌍** · `avoid_examples` 0.9+ 26→**3쌍**(`g4003`·`g4005`·`g4597`, 23쌍 교체, 20,476/20,476 고유 유지 · 최고 0.987) · 14자 끝말 전역 최대 반복 **60→50**(98종 변주 · 파일 내 10 유지) — 재현 `scripts/migrate_v1_5_8.py --check` · `scripts/audit_v1_5_8.py` · `eval/QUALITY_AUDIT_v1.5.8.md`.
- **v1.5.7 Cycle 6 감사**: `avoid_examples` 0.9+ 유사 90→**26쌍**(deul 11 · jinhaeng 9 · other 6, 63쌍 교체, 20,476/20,476 고유 유지 · v1.2.1 고정분 `g4003`·`g4005` 유지 · 최고 0.987) · 선두 어절·첫 글자 분산(`다음` 311→99 · `해당` 246→74 · `배달` 244→171, `이/아/오` 첫 글자 자연 변주 816 + 담화 표지 187 → `avoid` 첫 글자 top-1 `배` 2.18%(447) · 첫 어절 top-1 `그` 1.12%(230) · 고유 첫 어절 2,138) · DPO `taboo_word` 의미군 호환 슬롯화(명사 치환 1,764→**43** · 문맥 fallback 705→**1,998** · 비호환 0 · `그렇게 하오/하거라.` 7→**0**) · DPO `rejected` 첫 글자 top-1 `이` 4.31%→**`그` 2.73%**(648) · 고유 첫 글자 411→**423** · 고유 첫 어절 2,377→**2,397** · human 108건 `text` 무수정(일부 human 레코드 `avoid_examples`만 갱신 → 검수 시트·quick30 동기화). `scripts/migrate_v1_5_7.py` · `scripts/audit_v1_5_7.py` · `eval/QUALITY_AUDIT_v1.5.7.md`.
- **v1.5.6 Cycle 5 감사**: 직업 페르소나 템플릿 누수 **45건**(`taxi_driver` 34 · `market_merchant` 10 · `parttime_clerk` 1, human `p0120_taxi_driver` 포함)을 교정하고(`scripts/audit_v1_5_6.py` 스캔 0건), DPO `taboo_word` 고정 fallback 155/153/39→**0/0/7** · `modern_slang` noun fallback 158→**6** · `wrong_addressing` 호칭 이중 접두 4→**0** · `avoid_examples` 0.9+ 280→**90쌍** · `avoid` 첫 글자 top-1 `친` 3.85%→**3.39%** · 첫 어절 top-1 `지금` 1.83%→**1.52%** · DPO `rejected` 고유 첫 어절 2,204→**2,395**. `eval/QUALITY_AUDIT_v1.5.6.md` · `scripts/audit_v1_5_6.py` · `scripts/migrate_v1_5_6.py`.
- **v1.5.4 Cycle 3 감사**: 경험 주체·화자 정체성 역전 56건(rewrite 11 + generative 44 + Track F 1) + `p0026` `base_text` 18건 + Track C 2대화(m0088·m0935)를 교정하고, `avoid_examples` 0.9+ 유사 766쌍을 진단해 750쌍으로 줄였으며(저품질 10건 교체 · 머리말 2,448건 분산 · 20,476/20,476 고유 유지), DPO `rejected` 첫 어절 top-1을 3.04%→1.87%로 낮추고 시트 위반 hard-negative 4종의 비문을 문법 성립형으로 재생성했습니다. `eval/QUALITY_AUDIT_v1.5.4.md` · `scripts/audit_v1_5_4.py`.
- **v1.5.3 Cycle 2 정밀 감사**: `avoid_examples` 전역 중복 268종을 고유한 문어체/번역투 반례로 청소(중복 0 · 20,476/20,476 고유 · 오탐 5건 교체)하고 Track D `lh0011`·`lh0015` arc 모순(2대화) · Track E `em0001_urgent`·`em0012_cynical`·`em0015_cynical` 톤 모순(3건) · Track F `adv0026` 입력·응답 4건을 교정했으며, rewrite 저겹침 848건 전수 분석(`eval/REWRITE_DRIFT_AUDIT_v1.5.3.md`)으로 의미 이탈 42건(화자 경험 주체 역전 33 + 의미 왜곡·부적절 응답 9)을 바로잡았습니다(레코드·파일·provenance 변동 0, human 108건 text 무수정). 리포트: [eval/QUALITY_AUDIT_v1.5.3.md](../eval/QUALITY_AUDIT_v1.5.3.md) · [eval/REWRITE_DRIFT_AUDIT_v1.5.3.md](../eval/REWRITE_DRIFT_AUDIT_v1.5.3.md).
- **v1.5.2 잔여 역할 반전·질문 이탈 청소**: v1.5.1 스캔에서 남은 95건(seed `customer_support` 응대자 역전 75 · `protest_vs_apology` 3 · `ask_vs_offer` 1 · rewrite 질문→조언 이탈 9 · generative `customer_support` 역전 7, 13개 파일)을 화자 입장으로 교정했습니다. human 108건 중 `s0083_customer_support` 1건은 `review_notes`(22행)에 사유를 기록하고 `golden_108_v1.5.1.jsonl` `hg022`를 동기화했으며, 재발 방지 자동 회귀 규칙 4종을 `tests/test_v1_5_2.py`에 고정했습니다. 상세 비교는 `eval/QUALITY_AUDIT_v1.5.2.md`·`eval/release_diff_v1.5.2.md`에 있습니다. 데이터 10,866건·39개 파일·100시트·`human: 108 / synthetic_edited: 10,758`은 v1.5.1과 동일합니다.
- **v1.5.1 역할 반전 교정·골든 회귀 스냅샷**: 화자와 상대가 뒤바뀐 978건 text(Track A 892 + Track B 86)와 Track C participants 3건(`m0176`·`m0214`·`m0485`)을 화자 입장으로 바로잡았습니다(human 8건 포함, 사유는 `review_notes`). 검수 108건은 `data/human_regression/golden_108_v1.5.1.jsonl`(hg001~hg108, `schema/human_golden_regression.schema.json`, `record_type: "human_golden"`)로 회귀 스냅샷에 편입했고 `scripts/build_human_golden_regression.py --check`·`validate.py` 교차 검증을 통과합니다. 데이터 10,866건·39개 파일·100시트·`human: 108 / synthetic_edited: 10,758`은 v1.5.0과 동일합니다.
- **태깅 기준**: `human`=사람이 직접 검수·수정해 승인한 레코드(현재 108건 = 36개 전 스타일 × 3건) · `synthetic_edited`=AI 초안을 파이프라인 검수·수정(스키마 검증, 중복 제거, 번역투·규칙 기반 교정, `avoid_examples` 작성, QA 통과)을 거쳐 채택(현재 10,758건) · `synthetic_raw`=AI 생성 원문 무수정 수록(현재 0건, 향후 원문용). `reviewed_by_native`(원어민 검수 여부)는 provenance와 별개 필드이며, v1.5.0부터 사람 검수 승인 108건에 `reviewed_by_native: true`가 함께 붙고 나머지 10,758건은 해당 필드가 없습니다.
- **필터 사용**: `python3 scripts/export_sft.py --provenance synthetic_edited ...`, `python3 scripts/export_hf.py --provenance synthetic_edited`, `python3 scripts/stats.py`(provenance 분포 출력)를 참고하세요. v1.5.4 데이터는 `human` 108건 / `synthetic_edited` 10,758건이므로 `--provenance human`으로 사람 검수 골든셋 108건만, `--provenance synthetic_edited`로 나머지 10,758건만 골라낼 수 있습니다.

### Track A 희소 구간(`email`·`customer_support`) 커버리지 정책 (v1.0.0 결정)

**결정: Track A는 5,000건 균형을 그대로 유지하고 인위적 패딩을 하지 않는다.** 대신 희소한 `email` 채널과 `customer_support` 말투는 **Track B 생성형·Track C 멀티턴에서 의도적으로 보강**하고, 그 커버리지 정책을 아래 실측 수치와 함께 명시한다.

| 구분 | Track A 리라이트 (`seed`+`personas`, 5,000건) | Track B 생성형 (4,600건) | Track C 멀티턴 (1,040대화 / 3,312턴) |
| --- | ---: | ---: | ---: |
| `channel: email` | **36건 (0.7%)** — `seed/` 36, `personas/` 0 | **233건 (5.1%)** | **32대화 (3.1%)** |
| `style: customer_support` | **80건 (1.6%)** — `seed/` 80, `personas/` 0 | **163건 (3.5%)** | **245턴 / 195대화 (대화의 18.8%)** |

- **근거**: Track A는 같은 `group_id`(상황)의 발화를 36종 말투로 1:1 비교하는 병렬 리라이트 코퍼스입니다. `email`·`customer_support`를 Track A에서 억지로 늘리려면 새 상황을 대량으로 지어내야 하고 `(group_id × style)` 채움률과 말투 비교 가능성이 훼손됩니다. 실제 일상 구어 분포에서 `email`과 고객 응대가 희소한 것은 자연스러운 현상이므로 Track A는 5,000건·299상황·36말투의 균형을 유지합니다.
- **보강 경로**: 이메일 글쓰기·고객 응대는 **Track B 생성형**(`email` 233건, `customer_support` 163건, v0.8.0 `native_ko_rare_v8` 포함)과 **Track C 멀티턴**(`email` 32대화, `customer_support` 245턴/195대화, `conversations_rare_v8` 포함)이 맡습니다. 세 트랙을 합치면 `email`은 301건(+트랙 E 10건 = 311건), `customer_support`는 레코드 243건 + 멀티턴 245턴으로 커버됩니다. v1.5.2 기준으로도 격식 6말투 이메일 228건은 모두 인사·맺음말을 갖추고(메일 상황 16건을 `email`로 편입 · 전화 상황 31건은 `spoken`), 일반 비격식 이메일 4건을 더해 `both` 232건이며(사람 수정 `g0598_casual_friend`로 1건 감소), 남은 누락 61건·한쪽만 18건은 방언·캐릭터 말투 비격식 이메일입니다(`eval/QUALITY_AUDIT_v1.5.1.md`).
- **재현 명령**: `python3 scripts/stats.py`의 도메인/채널/말투 분포와 `scripts/export_sft.py`로 트랙별 집계를 확인할 수 있습니다.

### v0.9.0 실전 투입력 고도화 (신규 샤드 3개 — 기존 파일 무수정)

| 파일 | 건수 | 실측 구성 |
| --- | ---: | --- |
| `data/generative/short_reactions_v9.jsonl` | **+160건** (`g4201`~`g4360`) | 2~13자 초단문(중앙값 6자) · 36종 말투 · 14개 도메인 · `tension` low 103 / mid 33 / high 17 / explosive 7 · `spoken` 110 / `chat` 50 · 감정 70종 · `features` 초단문 160·리액션 50·말줄임 15·말끊김 10·회피 13 |
| `data/generative/placeholder_josa_v9.jsonl` | **+120건** (`g4361`~`g4480`) | 치환자 11종 276개 · UI 태그 38건(82태그: `<color=red>`·`<color=#ffd700>`·`<b>`) · 조사 쌍 `은/는` 70 · `을/를` 65 · `으로/로` 44 · `이/가` 41 · `과/와` 22 · 36종 말투 · 13개 도메인 · `situation`에 받침 유무 힌트 |
| `data/generative/in_character_refusal_v9.jsonl` | **+120건** (`g4481`~`g4600`) | 현대·세계관 밖 개념 + 금지 화제 · 36종 말투 · `tension` low 71 / mid 38 / high 7 / explosive 4 · `avoid_examples` 240개(76종)에 전형적 AI 회귀 문장 |

> v1.0.0에서는 위 v0.9.0 샤드를 포함한 **모든 기존 레코드·시트에 `provenance: "synthetic_edited"` 필드를 추가**했습니다(건수·문장 내용·분포 변경 없음). 38개 데이터 파일의 SHA256은 이 필드 추가로 갱신되었습니다. 변경 내역은 `eval/archive/release_diff_v1.0.0.md`를 참고하세요.

- 기존 33개 데이터 JSONL·시트 2개·`.github/workflows/validate.yml`은 **수정하지 않았습니다**. 전체 `text` 중복 0건 · 번역투 금지어 0건 · `validate.py` 에러 0건.
- `schema/generative.schema.json`의 `features` enum에 `초단문`·`말끊김`·`회피` 3종만 추가했습니다(기존 레코드는 그대로 유효한 하위 호환 변경). `additionalProperties: false`는 유지했고 받침 힌트는 별도 필드 대신 `situation` 괄호 설명으로 처리했습니다.
- `scripts/eval_placeholders.py`: 치환자·UI 태그 누락/변형, 중괄호·태그 짝, 단일 조사(`{player}는`)·잘못된 쌍(`{player}은/를`)을 자동 검출하고 `--self-test` probe(삭제·변형·단일 조사·태그 변형·중괄호 깨짐)를 100% 검출합니다.
- `data/SHA256SUMS`는 v1.1.0 기준 3트랙 **36개** + 신규 3트랙 3개(`long_horizon_v11`·`emotion_matrix_v11`·`noise_oof_defense_v11`) + 시트 2개 = **41개 파일**을 포함합니다(v1.0.1까지는 38개).

### v0.8.0 희소 구간 보강 (신규 샤드 2개 — 기존 파일 무수정)

| 파일 | 트랙 | 건수 | 보강 내용 |
| --- | --- | ---: | --- |
| `data/generative/native_ko_rare_v8.jsonl` | B · 생성형 | **+200건** (`g4001`~`g4200`) | `channel: email` **68건** · `tension: explosive` **66건** · `customer_support` **35건** + 지역 방언 5종(`dialect_gyeongsang`·`dialect_jeolla`·`dialect_chungcheong`·`dialect_gangwon`·`dialect_jeju`) 각 **33건** |
| `data/multiturn/conversations_rare_v8.jsonl` | C · 멀티턴 | **+40대화** (`m1001`~`m1040`, 124턴) | 2턴 10 · 3턴 16 · 4턴 14대화 · `explosive` 텐션 포함 **28대화** · `channel: email` **12대화** · 지역 방언 5종·`customer_support` 포함 |

- 기존 31개 데이터 파일과 `data/seed/`·`data/personas/`·`data/sheets/`는 **수정하지 않았습니다**. 전체 `text` 중복 0건 · 번역투 금지어 0건 · `validate.py` 에러 0건.
- v0.8.0 시점의 `data/SHA256SUMS`는 기존 33개(3트랙 31 + 시트 2) + 신규 샤드 2개 = 35개 파일이었고, v0.9.0에서 3개 샤드를 더해 현재는 **38개 파일**입니다.

### 캐릭터 시트 100종 (v0.7.0 · 80 train / 20 eval_unseen)

| 파일 | 스플릿 | 시트 | 내용 |
| --- | --- | ---: | --- |
| `data/sheets/virtual_sheets_train.jsonl` | `train` | **80종** (`cs001`~`cs080`) | 36종 말투 전부 커버(말투별 2~3종) · 8개 세계관 |
| `data/sheets/virtual_sheets_eval_unseen.jsonl` | `eval_unseen` | **20종** (`cs081`~`cs100`) | 학습 시트와 겹치지 않는 20개 말투·이름·세계관·관계·금기어 조합 |
| **합계** | | **100종** | `schema/character_sheet.schema.json` |

- 시트 필드: `sheet_id`(`^cs[0-9]{3}$`), `split`(`train`/`eval_unseen`), `name`, `style`(36종), `worldview`(현대 일상·판타지·사극·SF·학원·오피스·시장·골목·레트로), `relationship`, `addressing_rules`(`self_term`/`target_term`/`forbidden_terms`), `personality_traits`, `speech_habits`, `taboo_words`(세계관 금기어 + 현대 슬랭), `allowed_endings`, `forbidden_endings`, `max_sentence_chars`, `sample_line`, `provenance`(v1.0.0 필수, 100종 모두 `synthetic_edited`).
- `scripts/validate.py`가 모든 시트의 스키마를 검증하고, 각 `sample_line`이 해당 시트의 `taboo_words`·`forbidden_terms`·`forbidden_endings` 0건 위반인지, `allowed_endings`로 끝나고 `max_sentence_chars`·호칭 규칙을 지키는지 자동 검사합니다.
- 시트는 3트랙 데이터와 분리해 집계합니다: `OK: 10866 records across 39 file(s)` + `sheets 100 (train 80 / eval_unseen 20) across 2 file(s)`.
- `data/SHA256SUMS`는 v1.1.0 기준 데이터 39개 파일 + 시트 2개 파일 = **41개 파일**을 포함합니다.

### 트랙 A 파일별 현황

| 파일 | 상황 (`group_id`) | 레코드 | 말투 |
| --- | --- | --- | --- |
| `data/seed/sample_parallel.jsonl` | 5개 (`s0001`~`s0005`) | 40건 | 18종 |
| `data/seed/everyday_ko_v1.jsonl` | 30개 (`s0006`~`s0035`) | 288건 | 18종 |
| `data/seed/everyday_ko_v2.jsonl` | 26개 (`s0036`~`s0061`) | 260건 | 18종 |
| `data/seed/everyday_ko_balance_v3.jsonl` | 43개 (기존 36개 그룹 보충 + 신규 `s0062`~`s0068`) | 120건 | 17종 |
| `data/personas/characters_and_dialects_v1.jsonl` | 14개 (`p0001`~`p0014`) | 168건 | 12종 (캐릭터·사투리) |
| `data/personas/archetypes_v1.jsonl` | 14개 (`p0001`~`p0014`) | 84건 | 6종 (콘셉트 캐릭터) |
| `data/personas/characters_and_dialects_v2.jsonl` | 10개 (`p0015`~`p0024`) | 180건 | 18종 (캐릭터·사투리 12종 + 콘셉트 6종) |
| `data/seed/everyday_ko_batch1.jsonl` | 54개 (신규 `s0069`~`s0088` 20개 + 기존 그룹 보충 34개) | 436건 | 18종 |
| `data/seed/everyday_ko_batch2.jsonl` | 66개 (신규 `s0089`~`s0123` 35개 + 기존 그룹 보충 31개) | 684건 | 18종 |
| `data/personas/characters_and_dialects_v3.jsonl` | 30개 (`p0025`~`p0054`) | 540건 | 18종 |
| `data/seed/everyday_ko_batch3.jsonl` | 16개 (`s0124`~`s0139`) | 288건 | 18종 |
| `data/seed/everyday_ko_batch4.jsonl` | 13개 (`s0140`~`s0152`) | 224건 | 18종 |
| `data/seed/everyday_ko_batch5.jsonl` | 13개 신규(`s0153`~`s0165`) + 기존 그룹 보충 | 248건 | 17종 |
| `data/personas/characters_and_dialects_v4.jsonl` | 40개 (`p0055`~`p0094`) | 720건 | 18종 |
| `data/personas/characters_and_dialects_v5.jsonl` | 40개 (`p0095`~`p0134`) | 720건 | 18종 |
| **합계** | **299개 상황** | **5,000건** | **36종** |

### domain 분포 (`python3 scripts/stats.py` 출력과 동일)

| domain | 설명 | 레코드 | 비율 |
| --- | --- | ---: | ---: |
| `service` | 서비스 이용 | 456 | 9.1% |
| `complaint` | 불만·환불 | 452 | 9.0% |
| `inquiry` | 문의·확인 | 442 | 8.8% |
| `commerce` | 거래·결제 | 433 | 8.7% |
| `daily` | 일상·잡담 | 343 | 6.9% |
| `request` | 부탁·요청 | 330 | 6.6% |
| `schedule` | 일정·약속 | 282 | 5.6% |
| `gratitude` | 감사·칭찬·축하 | 281 | 5.6% |
| `apology` | 사과·화해 | 271 | 5.4% |
| `greeting` | 인사·안부 | 265 | 5.3% |
| `comfort` | 위로·공감 | 252 | 5.0% |
| `social` | 모임·초대·공지 | 249 | 5.0% |
| `family_romance` | 가족·연인 | 243 | 4.9% |
| `refusal` | 거절·양보 | 237 | 4.7% |
| `opinion` | 의견·피드백 | 232 | 4.6% |
| `work` | 직장·업무 | 232 | 4.6% |

### 채널·지역 분포

| channel | 레코드 | 비율 | | region | 레코드 | 비율 |
| --- | ---: | ---: | --- | --- | ---: | ---: |
| `chat` | 2,634 | 52.7% | | (미기재) | 2,588 | 51.8% |
| `spoken` | 2,320 | 46.4% | | `standard` | 1,742 | 34.8% |
| `email` | 46 | 0.9% | | `gyeongsang` | 134 | 2.7% |
| | | | | `jeolla` | 134 | 2.7% |
| | | | | `chungcheong` | 134 | 2.7% |
| | | | | `gangwon` | 134 | 2.7% |
| | | | | `jeju` | 134 | 2.7% |

### 스플릿별 (group_id × style) 채움률

| 스플릿 | 상황 | 말투 | 채워진 칸 | 전체 칸 | 채움률 | 레코드 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `seed/` | 165 | 18 | 2,588 | 2,970 | 87.1% | 2,588 |
| `personas/` | 134 | 18 | 2,412 | 2,412 | 100.0% | 2,412 |

**부족한 스타일 Top 5 (`seed/`, 상황 대비 커버율)**

| style | 커버한 상황 | 커버율 | 레코드 |
| --- | ---: | ---: | ---: |
| `customer_support` | 80/165 | 48.5% | 80 |
| `dry_logical` | 134/165 | 81.2% | 134 |
| `robot_concise` | 135/165 | 81.8% | 135 |
| `casual_blunt` | 136/165 | 82.4% | 136 |
| `empathy_care` | 136/165 | 82.4% | 136 |

v0.5.0에서 고객 응대 성격의 신규 상황 43개와 기존 그룹 보충 142건으로 `customer_support`를 18건에서 61건으로 늘렸고, v0.6.0에서는 신규 시드 상황 42개(`s0124`~`s0165`)와 기존 그룹 보충 27건, 새 페르소나 80개(`p0055`~`p0134`)를 더해 5,000건이 되었습니다.

`personas/`는 134개 상황 × 18종 말투가 모두 100% 채워져 있습니다. 전체 카테고리·말투별 상세 통계는 `python3 scripts/stats.py`로 확인합니다.

### 파일별 설명

- `sample_parallel.jsonl`: 기본 예시 5개 상황 × 8개 말투 = 40건
- `everyday_ko_v1.jsonl`: 일상 30개 상황(`s0006`~`s0035`) × 8~11개 말투 = 288건
- `everyday_ko_v2.jsonl`: 겹치지 않는 일상 장면 26개(`s0036`~`s0061`) × 10개 말투 = 260건 — 택배 오배송 문의, 병원 예약·증상, 카페 주문 변경, 층간소음·주차 양해, 중고거래 가격 제안·직거래, 회식 장소·메뉴 조율, 연차 신청, 업무 인수인계·마감 연장, 돈 빌리기·더치페이, 선물 추천, 사진 부탁, 소개팅·모임 첫인사, 운동 다짐, 발표 전 긴장, 연인 서운함, 부모님 안부·용돈, 집들이 초대, 여행 일정, A/S 접수, 구독 해지 문의, 단톡방 공지 등
- `everyday_ko_balance_v3.jsonl`: v0.3.0 밸런스 보충 120건 — 부족 스타일 5종 집중 보강(`empathy_care` +17, `energetic_extrovert` +16, `senior_blunt` +14, `historical_gentle` +10, `customer_support` +7)과 고객 응대·상담 상황 신규 7개(`s0062`~`s0068`) × 10개 말투. 기존 36개 그룹(`s0001`, `s0002`, `s0003`, `s0004`, `s0006`, `s0007`, `s0009`, `s0011`, `s0012`, `s0013`, `s0014`, `s0016`, `s0017`, `s0018`, `s0019`, `s0020`, `s0024`, `s0025`, `s0028`, `s0030`, `s0031`, `s0032`, `s0033`, `s0034`, `s0035`, `s0042`, `s0043`, `s0044`, `s0045`, `s0046`, `s0047`, `s0050`, `s0052`, `s0057`, `s0058`, `s0061`)에 빠진 말투를 보충하고, 응대 상황 7개(미용실 예약 변경, 카드 이중 결제 취소, 환불 처리 지연 문의, 호텔 체크인 시간 문의, 예약 일정 변경 문의, 현금영수증 발급 문의, 배송지 주소 변경 문의)는 신규 그룹으로 추가
- `characters_and_dialects_v1.jsonl`: 14개 장면(`p0001`~`p0014`) × 12개 캐릭터·사투리 말투 = 168건. `persona`, `region`, `avoid_examples` 포함
- `archetypes_v1.jsonl`: 같은 14개 장면 × 콘셉트 캐릭터 6종 = 84건
- `characters_and_dialects_v2.jsonl`: 신규 10개 장면(`p0015`~`p0024`) × 18종(캐릭터·사투리 12 + 콘셉트 6) = 180건
- `everyday_ko_batch1.jsonl`: v0.5.0 신규 샤드 — 신규 상황 20개(`s0069`~`s0088`, 고객 응대·거래·요청 성격) × 18종(일부 17종) + 기존 그룹 보충 34건 = 436건
- `everyday_ko_batch2.jsonl`: v0.5.0 신규 샤드 — 신규 상황 35개(`s0089`~`s0123`, 불만·문의·일상) × 18종(일부 17종) + 기존 그룹 보충 31건 = 684건
- `characters_and_dialects_v3.jsonl`: v0.5.0 신규 페르소나 30개(`p0025`~`p0054`) × 18종 = 540건
- `everyday_ko_batch3.jsonl`: v0.6.0 신규 샤드 — 신규 상황 16개(`s0124`~`s0139`) × 18종 = 288건
- `everyday_ko_batch4.jsonl`: v0.6.0 신규 샤드 — 신규 상황 13개(`s0140`~`s0152`) × 17~18종 = 224건
- `everyday_ko_batch5.jsonl`: v0.6.0 신규 샤드 — 신규 상황 13개(`s0153`~`s0165`) × 17~18종 + 기존 그룹 보충 27건 = 248건
- `characters_and_dialects_v4.jsonl`·`characters_and_dialects_v5.jsonl`: v0.6.0 신규 페르소나 80개(`p0055`~`p0134`) × 18종 = 각 720건(합계 1,440건)
- `native_ko_batch1.jsonl`~`native_ko_batch4.jsonl`: v0.5.0 트랙 B 확장 — 각 400건(50개 상황 가족 × 8종), `g0201`~`g1800`
- `native_ko_batch5.jsonl`~`native_ko_batch9.jsonl`: v0.6.0 트랙 B 확장 — 각 440건(55개 상황 가족 × 8종), `g1801`~`g4000`
- `conversations_batch1.jsonl`·`conversations_batch2.jsonl`: v0.5.0 트랙 C 확장 — 각 170대화(`m0061`~`m0230`, `m0231`~`m0400`), 총 1,084턴
- `conversations_batch3.jsonl`~`conversations_batch5.jsonl`: v0.6.0 트랙 C 확장 — 각 200대화(`m0401`~`m0600`, `m0601`~`m0800`, `m0801`~`m1000`), 총 1,912턴
- `native_ko_rare_v8.jsonl`: v0.8.0 희소 보강 — `g4001`~`g4200` 200건. `email` 68건 · `explosive` 66건 · `customer_support` 35건 + 지역 방언 5종 각 33건(`region`·`persona` 포함)
- `conversations_rare_v8.jsonl`: v0.8.0 희소 보강 — `m1001`~`m1040` 40대화 / 124턴. `explosive` 포함 28대화 · `email` 12대화 · 지역 방언·`customer_support` 포함
- `short_reactions_v9.jsonl`: v0.9.0 초단문·리액션 — `g4201`~`g4360` 160건. 2~13자 초단문·추임새·말끊김·회피 대사, 36종 말투·14개 도메인·`tension` 4단계
- `placeholder_josa_v9.jsonl`: v0.9.0 치환자·조사 보존 — `g4361`~`g4480` 120건. 치환자 11종 276개·UI 태그 38건·5종 조사 쌍(`은/는`·`이/가`·`을/를`·`과/와`·`으로/로`), `situation`에 받침 힌트
- `in_character_refusal_v9.jsonl`: v0.9.0 모름/거절 — `g4481`~`g4600` 120건. 현대/세계관 밖 개념·금지 화제에 캐릭터답게 회피, `avoid_examples`에 전형적 AI 회귀 문장

## 데이터 포맷 (JSONL)

트랙마다 `data/` 하위 폴더가 다르며, `scripts/validate.py`가 폴더를 보고 알맞은 스키마로 자동 라우팅해 검증합니다. 한 줄에 하나의 JSON 객체가 들어갑니다.

### 트랙 A · 리라이트 레코드 예시 (`data/seed/`, `data/personas/`)

```json
{
  "id": "s0001_polite_warm",
  "group_id": "s0001",
  "domain": "schedule",
  "category": "약속 시간 변경",
  "situation": "오늘 약속 시간을 30분 미루자고 상대에게 부탁하는 상황",
  "channel": "chat",
  "relationship": "직장 동료",
  "emotion": "미안함",
  "style": "polite_warm",
  "base_text": "오늘 약속을 30분만 늦출 수 있을까요?",
  "text": "죄송한데 오늘 약속 30분만 미뤄도 될까요? 제가 지금 좀 늦어질 것 같아서요.",
  "avoid_examples": ["미안하지만 당신은 30분을 기다려 줄 수 있나요?"],
  "source": "original_seed",
  "verified": true,
  "provenance": "synthetic_edited"
}
```

### 트랙 B · 순수 생성형 레코드 예시 (`data/generative/`)

`base_text` 없이 `situation`(상황)과 `intent`(의도)에서 곧바로 한국어 원어민 대사 `text`를 만듭니다. 생략·도치·말줄임·감탄사 같은 한국어 고유 리듬을 살립니다.

```json
{
  "id": "g0002_casual_friend",
  "record_type": "generative",
  "domain": "greeting",
  "category": "오랜만 안부",
  "situation": "몇 달 만에 오랜 친구에게 안부 문자를 보내는 상황",
  "intent": "오랜만에 근황을 묻기",
  "channel": "chat",
  "relationship": "오랜만에 연락한 친구",
  "emotion": "반가움",
  "tension": "low",
  "style": "casual_friend",
  "text": "야 뭐 하고 지내? 진짜 오랜만이다 ㅋㅋ",
  "features": ["호격", "축약", "리액션"],
  "avoid_examples": ["당신의 근황이 궁금하여 연락드립니다."],
  "source": "original_seed",
  "verified": true,
  "provenance": "synthetic_edited"
}
```

- 필수 필드: `id`(`^g[0-9]{4}_[a-z0-9_]+$`), `record_type`(`"generative"`), `domain`(16종), `category`, `situation`, `intent`, `channel`(`spoken`/`chat`/`email`), `relationship`, `emotion`, `tension`(`low`/`mid`/`high`/`explosive`), `style`(36종), `text`, `features`(1~4개), `avoid_examples`(1개 이상, 중복 금지), `source`(`"original_seed"`), `verified`(`true`), `provenance`(`human`/`synthetic_edited`/`synthetic_raw`)
- 선택 필드: `persona`, `region`(6종), `reviewed_by_native`
- 검증기가 중복 `id`·중복 `text`와 `text`의 기계적 번역투 금지어(예: `당신`, `그것`, `하는 것이`, `할 수 있습니다`, `에 대해`, `것입니다` 등)를 검사합니다.

### 트랙 C · 멀티턴 대화 예시 (`data/multiturn/`)

직전 발화자와 감정선(`emotion`·`tension`) 변화에 따라 한국어 어미·존반말·호흡이 자연스럽게 흔들리는 2~4턴 대화입니다.

```json
{
  "id": "m0005",
  "record_type": "multiturn",
  "domain": "schedule",
  "category": "약속 지각",
  "situation": "약속 장소에 먼저 도착한 친구와 30분 늦겠다는 친구가 다투다 화해하는 상황",
  "channel": "chat",
  "participants": ["기다린 친구", "늦어진 친구"],
  "style_shift": true,
  "turns": [
    {"turn": 1, "speaker": "A", "style": "casual_friend", "emotion": "편안함", "tension": "low", "text": "오늘 어디서 보기로 했지? 두 시 맞지?"},
    {"turn": 2, "speaker": "B", "style": "polite_warm", "emotion": "미안함", "tension": "mid", "text": "아, 그게… 지금 막 출발했어요. 30분만 늦어도 될까요?"},
    {"turn": 3, "speaker": "A", "style": "casual_blunt", "emotion": "짜증", "tension": "high", "text": "또?! 지난번에도 늦었잖아. 나 벌써 도착했는데."},
    {"turn": 4, "speaker": "B", "style": "casual_shy", "emotion": "미안함", "tension": "low", "text": "정말 미안해… 지금 바로 달려갈게. 오늘은 내가 커피 살게."}
  ],
  "avoid_examples": ["약속 시간을 30분 연기하는 것이 가능합니까?", "지각에 대한 사과를 표합니다."],
  "source": "original_seed",
  "verified": true,
  "provenance": "synthetic_edited"
}
```

- 필수 필드: `id`(`^m[0-9]{4}$`), `record_type`(`"multiturn"`), `domain`, `category`, `situation`, `channel`, `participants`(역할명 2개), `style_shift`(boolean), `turns`(2~4개), `avoid_examples`, `source`(`"original_seed"`), `verified`(`true`), `provenance`(`human`/`synthetic_edited`/`synthetic_raw`)
- 각 턴 필수 필드: `turn`(1부터 연속), `speaker`(`A`→`B`→`A`→`B` 교대), `style`(36종), `emotion`, `tension`, `text`
- 검증기가 턴 번호 연속성, 화자 교대, 중복 `id`·중복 턴 `text`, 번역투 금지어, `avoid_examples` 필수/중복을 검사합니다.

## 트랙 A 필드 요약 · 스키마 변경 (v0.2.0)

| 필드 | 필수 | 설명 |
| --- | --- | --- |
| `domain` | ✅ | 상위 도메인 16종 enum: `greeting`, `schedule`, `request`, `refusal`, `apology`, `gratitude`, `comfort`, `daily`, `inquiry`, `complaint`, `service`, `opinion`, `work`, `family_romance`, `social`, `commerce` |
| `category` | ✅ | 정규화된 세부 카테고리. `/` 없이 공백과 `·`만 사용(패턴 검증) |
| `avoid_examples` | ✅ | **필수** 배열. `minItems: 1`, `uniqueItems: true`, 항목당 2자 이상 |
| `id` / `group_id` | ✅ | `id`는 `^[sp][0-9]{4}_[a-z0-9_]+$`, `group_id`는 `^[sp][0-9]{4}$` 패턴이며 `id == "{group_id}_{style}"` |
| `persona` / `region` | 선택 | 페르소나 레코드의 화자 역할·권역 |
| `reviewed_by_native` | 선택 | 방언·캐릭터 말투의 원어민·구사자 검수 여부(`boolean`). 없으면 미검수 기록 없음 |
| `provenance` | 필수(v1.0.0) | 출처 구분 enum: `human`(사람이 직접 검수해 승인 — 현재 108건) / `synthetic_edited`(AI 생성 + 검수·수정 — 현재 10,758건) / `synthetic_raw`(AI 원문 무수정 — 0건). `reviewed_by_native`와 별개 |

- 1,020건 전부 `domain` 추가 + `category` 정규화 마이그레이션 완료(`scripts/migrate_v0_2_0.py`, idempotent).
- `base_text == text`였던 6건(`p0013_market_merchant`, `s0009_chat_short`, `s0048_casual_friend`, `s0049_casual_friend`, `s0052_senior_blunt`, `s0057_casual_blunt`)은 말투에 맞는 변환문으로 수정.
- 응대자(`customer_support`)가 고객 발화와 한 `group_id`에 짝지어진 5개 그룹(`s0005`, `s0022`, `s0023`, `s0026`, `s0027`)만 `situation`/`base_text`가 레코드별로 다를 수 있습니다. 이 예외에서도 `domain`/`category`는 동일해야 합니다(검증기 `RESPONDER_EXCEPTION_GROUPS`에 명시).
- **`relationship`(화자 관계)은 같은 `group_id` 안에서 달라도 됩니다(의도된 설계).** `personas/`(`p0001`~`p0024`)처럼 화자 페르소나·아키타입(할머니·상인·택시기사·왕·선비 등) 성격에 따라 동일 `group_id` 안에서 관계가 달라지는 것은 허용됩니다. `seed/`에서도 말투·화자에 따라 관계가 달라질 수 있습니다(예: `s0001`의 `polite_neutral`=`지인`, `casual_friend`=`친한 친구`). `domain`·`category`·`situation`·`base_text` 일관성은 계속 엄격히 검증합니다(응대자 예외 5개 그룹 제외).
