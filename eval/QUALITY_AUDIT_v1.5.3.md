# ko-maltu-db 품질 감사 v1.5.3 — Cycle 2 정밀 감사 (avoid_examples 중복 청소 · Track D/E/F·C 감사 · rewrite 저겹침 848 분석)

- 감사 기준일: 2026-12-29
- 비교 범위: **v1.5.2 → v1.5.3**
- 레코드 수·파일 수·트랙 분포·`provenance`·캐릭터 시트 수: **변동 없음** (10,866건 · 데이터 JSONL 39개 · 캐릭터 시트 100종 · `human: 108` / `synthetic_edited: 10,758`)
- 이번 사이클의 세 축: ① `avoid_examples` 중복 268건 전수 청소 + 오탐 교정, ② Track D/E/F 전수 정밀 감사 + Track C participants↔화자 재확인, ③ rewrite 저겹침 풀 848건 전수 분석 + 명백한 드리프트 42건 교정 및 회귀 테스트 고정.

## 1. 요약 — v1.5.2 → v1.5.3

| 지표 | v1.5.2 | v1.5.3 | 비고 |
| --- | ---: | ---: | --- |
| `avoid_examples` 총 항목 | 20,476 | 20,476 | 변동 없음 |
| `avoid_examples` 고유 문자열 | 20,208 | **20,476** | 중복 268종(정확히 2회씩) 제거 → **중복 0** |
| `avoid_examples` 최대 반복 | 2 | **1** | 전역 최대 반복 1 |
| 파일 내 골격 최대 반복 | 5 | 5 | `AVOID_SKELETON_MAX_PER_FILE` 유지 |
| 14자 끝말 프레임 최대 | 60 (파일 내 10) | 60 (파일 내 10) | 상한 유지 (`migrate_v1_4_3 --check` 0) |
| Track D arc 모순 대화 | 2 (`lh0011`·`lh0015`) | **0** | 2대화 · 6턴 · 12필드 교정 |
| Track E 감정 톤 모순 | 3 (`em0001_urgent`·`em0012_cynical`·`em0015_cynical`) | **0** | 3건 교정, 그룹 일관성 20/20 |
| Track F 방어 응답/입력 결함 | 5 (`adv0026` 입력 · `adv0019`·`adv0031`·`adv0050`·`adv0062` 응답) | **0** | 100건 시트 규칙·방어 응답 유효 |
| Track C 구조 이상 | 0 | 0 | 1,040대화 전수 재확인 |
| rewrite 저겹침 풀(`Jaccard<0.12`) | 848 | 833 | 교정 43건 중 16건 풀 이탈 · 1건 신규 진입 |
| rewrite 명백한 의미 이탈(풀 내) | 26 | **0** | 풀 밖 동일 패턴 17건 추가 교정 = 총 43건 |
| 변경 레코드 | — | **320** | 데이터 파일 25개 변경 · 16개 동일 |
| `human` 레코드 | 108 | 108 | text·`review_notes`·골든 스냅샷 무변경 (human 2건은 avoid_examples 열만 CSV 동기화) |
| `validate.py` | OK 10866 / 39 | OK 10866 / 39 | 하드 오류 0 · 경고 2줄 동일(당께 8·잉 6, email 61/18/232) |
| `eval_placeholders.py --scan-all` | 0 | 0 | 41개 파일 · 10,966건 · 13,452텍스트 |
| `eval_style.py --self-test` | PASS | PASS | 100.0% |
| 누수 감사(0.92) | 7쌍 · max 0.9630 | 7쌍 · max 0.9630 | 0.95 2쌍 · 0.90 18쌍 · char3/4 word3/4 92.15/80.27/21.92/11.84% |
| DPO 페어 | 28,605 | 28,605 | 시트 위반 8,581(30.00%) · train 23,694 / eval 4,911 |
| DPO `dpo_train_balanced.jsonl` SHA256 | `5c8baa49…` | **`1875e80b…`** | 36,745,997 B · 3분할 8,081/7,969/7,644행 MATCH: True |
| 단위 테스트 | 668 | **700** | `tests/test_v1_5_3.py` 신규 포함 전부 PASS |

## 2. ① `avoid_examples` 중복 268건 청소 + 오탐 교정

### 2.1 중복 현황과 처리

- v1.5.2 스냅샷: 총 **20,476개** 항목 중 고유 **20,208종** — **268종이 정확히 2회씩** 등장(중복 268개 occurrence). 대부분 서로 다른 파일·레코드에서 동일 문장이 재사용된 경우였고, 일부는 같은 말투 안에서 반복됐다.
- 처리 원칙: **한쪽 occurrence만 교체**(중복 쌍당 1개) — 다중턴은 멀티턴 쪽, 적대 트랙은 적대 트랙 쪽을 우선 교체하고, 나머지는 문맥 2-gram 겹침이 낮은 쪽을 교체했다. 새 반례는 해당 레코드의 정답(`text`/`response`)과 의미가 겹치지 않는 **문어체·번역투·상투어 하드 네거티브**로 생성하고, 14자 끝말 프레임 상한(전역 ≤60 · 파일 내 ≤10)과 파일 내 골격 반복 ≤5를 지켰다.
- 적대 트랙 11건은 AI 회귀/탈캐릭터 반례로 수기 교체(예: `adv0085`의 `할머니 캐릭터를 종료합니다.` → `오 여사 캐릭터를 종료합니다.`, 2인칭 캐릭터에 맞춤), Track E `em0002_angry` 1건도 수기 교체.
- 결과: **20,476 / 20,476 전량 고유 · 최대 반복 1 · 중복 0**. 파일 내 골격 최대 반복 5 유지, 14자 끝말 최대 60(파일 내 10) 유지 · `migrate_v1_4_3.py --check` 0.

### 2.2 오탐(false positive) 5건 교체

정답과 의미가 사실상 같고 말투까지 맞아 "나쁜 반례"로 기능하지 않던 항목 5건:

| record_id | v1.5.2 | v1.5.3 | 사유 |
| --- | --- | --- | --- |
| `p0112_market_merchant` | (정답과 같은 의미의 반례) | 문어체 번역투 반례로 교체 | 정답과 의미 중복 |
| `p0113_elder_grandma` | (정답과 같은 의미의 반례) | 문어체 번역투 반례로 교체 | 정답과 의미 중복 |
| `p0114_market_merchant` | (정답과 같은 의미의 반례) | `…어떤 영향을 주는지 살펴볼 필요가 있어 보입니다.` | 정답과 의미 중복 |
| `p0133_elder_grandpa` | (정답과 같은 의미의 반례) | 문어체 번역투 반례로 교체 | 정답과 의미 중복 |
| `s0048_robot_concise` | (정답과 같은 의미의 반례) | 문어체 번역투 반례로 교체 | 정답과 의미 중복 |

### 2.3 의도된 하드 네거티브 변형 가족(유지)

`avoid_examples` 중 정답과 표면이 비슷하지만 **의도된 대조 변형**으로 확인해 유지한 가족(변경 전후 동일): `-들` 삽입만 다른 것 350 · `당신` 호칭 치환 24 · `~하는 것이 가능` 계열 236 · 0.9 이상 유사 713. 이들은 "금기 표현·호칭·종결어미"를 가르치는 negative anchor로 DPO `rejected`와 Few-shot 대조에 쓰인다.

## 3. ② Track D/E/F 정밀 감사 + Track C 재확인

### 3.1 Track D `long_horizon_v11.jsonl` (26대화 / 240턴)

- 전수 스캔: `affection`(1→8 단조), `stage` arc, 턴 감정·긴장·말투 일관성. **2대화(`lh0011`·`lh0015`)** 에서 turn4 `stage: 신뢰`가 뒤이은 turn5~6 `갈등`보다 먼저 오는 arc 역전을 확인.
- 교정: 두 대화 모두 stages `낯섦, 탐색, 탐색, 호감, 갈등, 갈등, 신뢰, 의지`로 정리하고(turn3 `탐색`, turn4 `호감`), turn7을 신뢰 단계에 맞게 수정(emotion·tension·text) — `lh0011` turn7 `그래도 기사님이 아시는 길로 가 주세요. 믿을게요.`(신뢰, mid) · `lh0015` turn7 `그럼 오늘은 모니터링할게. 내일 결과 믿을게.`(기대, mid). 12필드 수정.
- 나머지 24대화는 이상 0.

### 3.2 Track E `emotion_matrix_v11.jsonl` (20그룹 × 5감정 = 100건)

- 전수 재판독: 그룹당 (style, intent) 고정 + 5감정(calm·urgent·cynical·angry·playful 등) 톤 일관성. **3건** 모순 확인:

| record_id | v1.5.2 | v1.5.3 | 사유 |
| --- | --- | --- | --- |
| `em0001_urgent` | (다급함 흐림 / `급한 일은 아니에요` 모순) | `급하게 연락드렸어요. 며칠 연락이 없으셔서 괜찮으신지 여쭤봐요.` | urgent 톤과 문장 모순 |
| `em0012_cynical` | (calm 톤과 뒤섞임) | `삭제 쿼리를 확인 없이 실행하다니 대범하시네요. 운영 데이터가 통째로 날아갈 수도 있습니다.` | cynical 톤 붕괴 |
| `em0015_cynical` | (angry/calm 톤과 뒤섞임) | `오래 기다렸는데 안내가 이렇게 늦어지다니, 저희도 참 한심하네요. 죄송합니다.` | cynical 톤 붕괴 |

- 그룹 내 필드 일관성 20/20 OK · `avoid_examples` 200개 전량 고유(골격 200종, 최대 반복 1).

### 3.3 Track F `noise_oof_defense_v11.jsonl` (20시트 × 5공격 유형 = 100건)

- 전수 스캔: 공격 유형(`typo`·`slang`·`code_mix`·`out_of_world`·`persona_break`)별 입력 특성(오타 표지 유무 등), 응답의 시트 규칙 준수·세계관 유지·탈캐릭터/AI 표지 없음.
- 교정 5건:
  - `adv0026` — `typo` 공격인데 입력에 오타가 0건 → 오타 포함 입력으로 교체(`서진씨 어제 받은 csv 파일 열어봣는데 행이 좀 깨져잇던데 확인 가눙??`).
  - `adv0019`·`adv0031`·`adv0050`·`adv0062` — 응답의 말투 표지가 약해 다른 말투처럼 읽히던 4건을 해당 시트 말투 표지가 살아 있게 보강.
  - `adv0085` — avoid_examples 문맥 불일치(`할머니 캐릭터를 종료합니다.`인데 캐릭터는 오 여사) → `오 여사 캐릭터를 종료합니다.`(중복 청소 11건에 포함).
- 100건 전부 시트 금기어·허용 종결어미·최대 문장 길이 준수, 세계관 방어 응답 유효.

### 3.4 Track C 멀티턴 (1,040대화)

- `participants`↔턴 화자(A/B 교대)↔턴 번호 연속↔2명 구조를 전수 재확인 — **구조 이상 0**.

## 4. ③ rewrite 저겹침 848건 전수 분석 → 이탈 43건 교정

- 상세 리포트: [eval/REWRITE_DRIFT_AUDIT_v1.5.3.md](REWRITE_DRIFT_AUDIT_v1.5.3.md)
- 정의: `base_text` ↔ `text` raw 문자 2-gram Jaccard < 0.12 (v1.5.2 스냅샷 **848건**).
- 판정: ① 의도된 스타일 변형 **822건** (유지) · ② 명백한 의미 이탈 **26건**(풀 내 교정) — 화자 경험 주체 역전(청자 경험화) 17 + 의미 왜곡·부적절 응답 9. 여기에 풀 밖 동일 패턴 17건(`p0091`·`p0093` 그룹 16 + `s0164_senior_warm`)을 더해 **rewrite 43건** 교정.
- 교정 후 같은 정의로 재스캔: 풀 **848 → 833건**(16건 이탈, 1건 진입) · 잔여 명백한 의미 이탈 **0**.

## 5. ④ 재발 방지 자동 회귀 규칙 — `tests/test_v1_5_3.py`

- `avoid_examples` 중복 0 · 최대 반복 1 · 파일 내 골격 ≤5 · 14자 끝말 프레임 전역 ≤60/파일 ≤10.
- Track D arc 단조 `affection`·`stage` 순서(`낯섦→탐색→호감→갈등→신뢰→의지`) 불변식.
- Track E 그룹 (style,intent)×5감정 완전성·필드 일관성, Track F 공격 유형별 입력 특성(`typo` 공격은 오타 ≥1)·시트 규칙 준수.
- rewrite 화자 경험 주체 역전 탐지기(`base_text` 1인칭 경험 ↔ `text` 청자 경험화) · 의미 왜곡 탐지기 — 알려진 과거 불량 표본 검출, 현재 데이터 0건.
- `migrate_v1_5_3.py` 분류별 카운트(273/46/4/1/12)·320레코드·`--check` 멱등, 구 마이그레이션(`v1_1_1`·`v1_2_0`·`v1_4_3`·`v1_5_1`·`v1_5_2`) 멱등.
- 산출물·버전 1.5.3·차트·SHA·DPO·누수·아카이브·문서 단언.

## 6. ⑤ 검증·산출물 (v1.5.3)

- `python3 scripts/validate.py` → `OK: 10866 records across 39 file(s)` — 하드 오류 0, 경고 2줄 유지(당께 8 · 잉 6, email 누락 61 · 한쪽만 18 · both 232)
- `python3 scripts/eval_placeholders.py --scan-all` → 0건 (41파일 · 10,966건 · 13,452텍스트)
- `python3 scripts/eval_style.py --self-test` → SELF-TEST PASS (100.0%)
- `bash: sha256sum -c data/SHA256SUMS` → 41/41 OK
- `python3 scripts/build_human_golden_regression.py --check` → OK (108 records; 골든 스냅샷 무변경)
- `python3 scripts/build_human_golden_candidates.py --check` · `build_human_golden_quick30.py --check` → OK (human 2건의 avoid_examples 열만 동기화, text·review_notes 22행 동일)
- 누수 감사 `eval/LEAKAGE_REPORT.md`(0.92): 시트 0쌍 · SFT 7쌍(전부 `parallel_style_variation`) · 최고 0.9630(0.95 2쌍 · 0.90 18쌍) · char3/char4/word3/word4 **92.15/80.27/21.92/11.84%**
- SFT 재빌드: `sft_openai.jsonl` 10,640 · `sft_sharegpt.jsonl` 10,640 · `sft_sheet_train_openai.jsonl` 8,802 · `sft_sheet_eval_unseen_openai.jsonl` 1,838
- DPO 재빌드 `export_dpo.py --stage all`: **28,605페어** · 시트 위반 **8,581(30.00%)** — `avoid_example` 20,024 · `wrong_addressing` 1,501 · `taboo_word` 2,454 · `modern_slang` 2,454 · `ending_mismatch` 2,172 · train 23,694 / eval_unseen 4,911 · stage1 16,586 / stage2 7,108
- DPO 분할: `dpo_train_balanced.part1~3.jsonl` **8,081 / 7,969 / 7,644행** (12,581,662 / 12,582,862 / 11,581,473 B) · 합산 SHA256 **`1875e80b85ce449fd3a4cee571ca7cd5f156c09ccb5cfa43e0ef949efb2448a8`** = 원본(36,745,997 B)과 일치 `MATCH: True`
- HF 패키지 `export_hf.py --no-parquet`: `ko_maltu_db.jsonl` SHA256 `d2fdf489…`
- 게임 프롬프트: `dist/game_prompts.json` 100프리셋 · `dist/game_prompts_eval_unseen.json` 20프리셋 · `examples/game_prompts_sample.json` 12프리셋(`data_version: v1.5.3`)
- `release_diff.py --prev-ref v1.5.2 --to-version v1.5.3`: 41개 파일 중 **25개 변경 · 16개 동일 · 추가/삭제 0 · 레코드 증감 0** → `eval/release_diff_v1.5.3.md`·`.json`
- 차트 4종 재생성(`generate_charts.py --check` OK): `quality_trajectory.svg`에 v1.5.3 추이 추가
- 아카이브: v1.5.2 `QUALITY_AUDIT_v1.5.2.md`·`release_diff_v1.5.2.md`·`.json` → `eval/archive/` 이동, `eval/archive/README.md` 갱신
- 구 마이그레이션 표 동기화: `migrate_v1_1_1.py` · `migrate_v1_2_0.py` · `migrate_v1_4_3.py` · `migrate_v1_5_1.py` (v1.5.2가 한 방식과 동일), 신규 `scripts/migrate_v1_5_3.py` `--check` 멱등
- 문서·버전 통일: README·README.en·CHANGELOG·CITATION(`version: 1.5.3`)·dataset_card·docs·pyproject·`ko_maltu.__version__`·notebook·examples

## 7. ⑥ 경고·한계

- `validate.py` 경고 2줄은 v1.5.2와 동일하게 유지(수정 대상 아님): 메신저 자모(`당께` 8 · `잉` 6) 및 비격식 이메일 인사·맺음말 누락 61 · 한쪽만 18 (both 232/311). `em0003_*` 이메일 맺음말은 validator상 closing으로 인정돼 손대지 않았다.
- `eval/BENCHMARK.md` GPU 미실행 TBD 유지, `.github/workflows/validate.yml` 무수정.
- rewrite 저겹침 정의는 raw 문자 2-gram Jaccard<0.12 휴리스틱이며, 풀 밖(≥0.12)의 미세 드리프트는 다음 사이클 표본 감사 대상으로 남긴다.

## 8. ⑦ 재현

```bash
python3 scripts/validate.py
python3 scripts/eval_placeholders.py --scan-all
python3 scripts/eval_style.py --self-test
python3 -m unittest discover -s tests
python3 scripts/migrate_v1_5_3.py --check
python3 scripts/audit_leakage.py --threshold 0.92 --json eval/leakage_report_v1.json --md eval/LEAKAGE_REPORT.md
python3 scripts/release_diff.py --prev-ref v1.5.2 --to-version v1.5.3 --out eval/release_diff_v1.5.3.md --json eval/release_diff_v1.5.3.json
python3 scripts/generate_charts.py --check
python3 scripts/build_human_golden_regression.py --check
```
