# ko-maltu-db v1.0.0 — 4B~8B 오픈 모델 베이스라인 (재현용 스크립트 · 결과표 템플릿)

> **상태: 아직 미실행 (TBD)**
>
> 이 저장소를 준비한 작업 환경에는 GPU가 없어 실제 모델 학습·추론을 돌리지 못했습니다.
> 그래서 아래 결과표의 모든 숫자는 **비워 둔 템플릿(TBD)**입니다. **추정치나 가짜 점수는 넣지 않았습니다.**
> GPU 환경(예: Google Colab 무료/프로 GPU, 로컬 16GB+ VRAM)에서 `eval/run_baseline.py`를 실행하면
> `scripts/eval_sheet.py`의 1차 규칙 채점 결과로 표가 자동으로 채워집니다.
> **GPU 없이 외부 LLM API 응답을 채점하려면** v1.0.0 `scripts/eval_predictions.py`와
> `eval/PREDICTIONS_FORMAT.md`를 사용하세요(아래 3.5절). 어떤 방법이든 실행 뒤 이 파일의 TBD 칸을
> 실측값으로 바꿔 주세요.

## 1. 무엇을 재나

`eval/unseen_60_rubric.jsonl`의 **60문항**(`eval_unseen` 캐릭터 시트 20종 × 3상황) 또는
`eval_unseen` 시트 20종의 대표 대사 20문항을 대상으로,
**학습 전(base) vs LoRA SFT(sft) vs SFT+DPO(dpo)** 응답을 생성하고
`scripts/eval_sheet.py`의 Tier 1 규칙 지표를 자동 채점합니다.

| 지표 | 정의 (`scripts/eval_sheet.py`) | 목표 |
| --- | --- | --- |
| 금기어 검출률 | `taboo_words` 또는 `addressing_rules.forbidden_terms` 포함 비율 | 0.0% |
| 현대 슬랭 검출률 | `taboo_words` 중 현대 슬랭 포함 비율 | 0.0% |
| 종결어미 일치율 | 마지막 문장이 `allowed_endings`로 끝나고 `forbidden_endings`가 아닌 비율 | 100.0% |
| 호칭 준수율 | `forbidden_terms` 미사용 + `self_term`/`target_term` 1개 이상 사용 | 100.0% |
| 길이 초과율 | `len(text) > max_sentence_chars` 비율 | 0.0% |
| 전체 위반률 | 위 항목 중 하나라도 위반한 비율 | 0.0% |

2차 정성 채점(성격 반영도·구어 자연스러움·관계/호흡·세계관 몰입도 1~5점)은
`eval/RUBRIC.md`의 블라인드 LLM-as-a-Judge / 인간 심사 절차를 그대로 따릅니다.

## 2. 추천 모델 (4B~8B, 한국어 캐릭터 말투 학습용)

| 모델 | 파라미터 | 비고 |
| --- | ---: | --- |
| `Qwen/Qwen2.5-7B-Instruct` (기본값) | 7B | 한국어 반응이 안정적이고 chat template·LoRA 예제가 많음 |
| `google/gemma-2-9b-it` | 9B | 8B급 상한, gated 모델(HF 약관 동의 + 토큰 필요) |
| `meta-llama/Llama-3.1-8B-Instruct` | 8B | gated 모델, 대안 |
| `Qwen/Qwen2.5-3B-Instruct` | 3B | 4B 미만 VRAM 제약 시 참고용(표에는 4B~8B 모델 기준으로 기록) |

> `run_baseline.py`의 `--dpo-adapter`는 SFT 후 DPO까지 학습한 LoRA 어댑터 디렉터리(또는 병합 모델 경로)를
> 그대로 넘기면 됩니다. 변형 이름은 `base` · `sft` · `dpo`로 표에 기록됩니다.

## 3. 실행 순서 (Colab / 로컬 GPU)

### 3.1 환경 설치

```bash
pip install -q torch transformers peft accelerate datasets
# (선택) LoRA SFT/DPO 학습까지 직접 할 때
pip install -q trl bitsandbytes
```

### 3.2 데이터 내보내기 (저장소 루트에서)

```bash
# SFT: train 스플릿(80시트) 8,797 샘플 / eval_unseen 20시트 1,843 샘플 (v0.9.0 기준)
python3 scripts/export_sft.py --format openai --with-sheet --sheet-split train \
  --out dist/sft_sheet_train_openai.jsonl
# DPO 2단계 파일 (v0.8.0~ 분리 출력)
python3 scripts/export_dpo.py --stage all
```

### 3.3 권장 하이퍼파라미터 (LoRA)

| 구분 | 항목 | 권장값 |
| --- | --- | --- |
| LoRA | `r` / `lora_alpha` / `lora_dropout` | 16 / 32 / 0.05 |
| LoRA | `target_modules` | `q_proj, k_proj, v_proj, o_proj, gate_proj, up_proj, down_proj` |
| SFT | epochs / lr / scheduler | 2~3 / 1e-4 (cosine) / warmup 3~5% |
| SFT | per-device batch / grad_accum | 1~2 / 8~16 (유효 배치 16~32) |
| SFT | max_seq_len / precision | 2,048 / bf16 (VRAM 부족 시 4-bit QLoRA) |
| DPO | beta / lr / epochs | 0.1 / 5e-7 / 1 (SFT 어댑터 위에 이어서) |
| DPO | 데이터 조합 | `dpo_stage1_translationese.jsonl` → `dpo_stage2_sheet_compliance.jsonl` 순차 또는 `dpo_train_balanced.jsonl` |
| 생성 | max_new_tokens / do_sample | 96 / False (greedy, `run_baseline.py` 기본) |

> 데이터 크기·하이퍼파라미터는 시작점일 뿐입니다. 실제 결과를 보고 `max_new_tokens`·프롬프트를 조정하세요.

### 3.4 베이스라인 실행

```bash
# 0) 무설치 환경에서 구성만 검증 (PyTorch 없이 동작)
python3 eval/run_baseline.py --dry-run
python3 eval/run_baseline.py --suite eval_sheets20 --dry-run

# 1) base → SFT → SFT+DPO 한 번에 평가 (60문항)
python3 eval/run_baseline.py \
  --model Qwen/Qwen2.5-7B-Instruct \
  --sft-adapter runs/qwen25_7b_sft_lora \
  --dpo-adapter runs/qwen25_7b_sft_dpo_lora \
  --out-dir eval/baseline_runs/qwen25_7b \
  --json eval/baseline_runs/qwen25_7b/report.json

# 2) eval_unseen 시트 20종으로 짧게 확인
python3 eval/run_baseline.py --suite eval_sheets20 \
  --model Qwen/Qwen2.5-7B-Instruct \
  --sft-adapter runs/qwen25_7b_sft_lora \
  --dpo-adapter runs/qwen25_7b_sft_dpo_lora
```

`run_baseline.py`는 변형별 예측을 `<out-dir>/<variant>_predictions.jsonl`로 저장하고,
같은 결과를 `scripts/eval_sheet.py`로 채점해 아래와 같은 Markdown 표를 출력합니다.
별도로 `eval_sheet.py`를 직접 돌려 위반 예시를 확인할 수도 있습니다.

```bash
python3 scripts/eval_sheet.py \
  --predictions eval/baseline_runs/qwen25_7b/dpo_predictions.jsonl \
  --sheet-split eval_unseen --show-violations 20
```

### 3.5 GPU 없이 외부 LLM API 응답 채점 (`scripts/eval_predictions.py`, v1.0.0)

GPU도 로컬 모델 실행도 없이, 외부 LLM API로 미리 생성한 응답(또는 붙여 넣은 JSONL)을
`eval/unseen_60_rubric.jsonl` 60문항에 맞춰 바로 채점합니다. 예측 형식·허용 필드·예시는
`eval/PREDICTIONS_FORMAT.md`에 정리했습니다.

```bash
# 예측 JSONL: {"id": "rub_cs081_01", "response": "...", "model": "your-model"}
python3 scripts/eval_predictions.py \
  --predictions my_model_predictions.jsonl \
  --json my_model_report.json --out my_model_report.md --show-violations 20

# 스모크 픽스처(실제 모델 점수 아님): 통과·실패 채점 검증용 6건
python3 scripts/eval_predictions.py --predictions tests/fixtures/eval_predictions_smoke.jsonl --show-violations 10
```

`eval_predictions.py`는 `scripts/eval_sheet.py`의 Tier 1 규칙 채점과 `scripts/eval_placeholders.py`의
치환자·UI 태그·조사 정합성 검사를 그대로 호출하고, 결합 통과율·style별 통과율을 Markdown/JSON으로
출력합니다. **아래 4절 표의 TBD는 여전히 미실행 상태이며, 이 스크립트는 점수를 만들어 넣지 않습니다.**
실제 API 응답을 채점한 뒤 그 결과를 아래 표에 직접 기록하세요.

## 4. 결과표 템플릿 — **전부 TBD (아직 미실행)**

### 4.1 Tier 1 · 규칙 준수율 (`eval/unseen_60_rubric.jsonl` 60문항)

| 모델 | 변형 | 표본 | 금기어 검출률 | 슬랭 검출률 | 종결어미 일치율 | 호칭 준수율 | 길이 초과율 | 전체 위반률 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Qwen2.5-7B-Instruct | Base (학습 전) | 60 | TBD | TBD | TBD | TBD | TBD | TBD |
| Qwen2.5-7B-Instruct | + LoRA SFT | 60 | TBD | TBD | TBD | TBD | TBD | TBD |
| Qwen2.5-7B-Instruct | + SFT + DPO | 60 | TBD | TBD | TBD | TBD | TBD | TBD |
| Gemma-2-9B-it | Base (학습 전) | 60 | TBD | TBD | TBD | TBD | TBD | TBD |
| Gemma-2-9B-it | + LoRA SFT | 60 | TBD | TBD | TBD | TBD | TBD | TBD |
| Gemma-2-9B-it | + SFT + DPO | 60 | TBD | TBD | TBD | TBD | TBD | TBD |

### 4.2 Tier 1 · `eval_unseen` 시트 20종

| 모델 | 변형 | 표본 | 금기어 검출률 | 슬랭 검출률 | 종결어미 일치율 | 호칭 준수율 | 길이 초과율 | 전체 위반률 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Qwen2.5-7B-Instruct | Base | 20 | TBD | TBD | TBD | TBD | TBD | TBD |
| Qwen2.5-7B-Instruct | + SFT | 20 | TBD | TBD | TBD | TBD | TBD | TBD |
| Qwen2.5-7B-Instruct | + SFT + DPO | 20 | TBD | TBD | TBD | TBD | TBD | TBD |

### 4.3 Tier 2 · 블라인드 정성 채점 (`eval/RUBRIC.md` 절차)

| 모델 | 변형 | Tier1 통과율 | 즉시 0점 | 성격 반영도 | 구어 자연스러움 | 관계/호흡 | 세계관 몰입도 | 2차 평균 (1~5) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Qwen2.5-7B-Instruct | Base | TBD | TBD | TBD | TBD | TBD | TBD | TBD |
| Qwen2.5-7B-Instruct | + SFT | TBD | TBD | TBD | TBD | TBD | TBD | TBD |
| Qwen2.5-7B-Instruct | + SFT + DPO | TBD | TBD | TBD | TBD | TBD | TBD | TBD |

## 5. 솔직히 남는 한계

- 이 문서의 표는 **실측 전 템플릿**입니다. 실행 전까지 수치를 인용하지 마세요.
- Tier 1 지표는 규칙 위반(금기어·호칭·종결어미·길이)만 봅니다. 성격·구어·세계관 몰입도는
  `eval/RUBRIC.md`의 2차 블라인드 심사를 거쳐야 합니다.
- `scripts/export_sft.py`·`export_dpo.py`의 샘플 수는 v0.9.0 샤드(+400건) 반영으로 바뀝니다.
  실행 시 콘솔에 출력되는 실제 건수를 표의 "표본"·학습 데이터 설명에 적어 주세요.

## 6. 관련 문서

- `eval/RUBRIC.md` — 2계층 블라인드 평가 루브릭·프롬프트 예시
- `eval/unseen_60_rubric.jsonl` — 60문항 평가셋
- `scripts/eval_predictions.py` — v1.0.0 GPU 없는 외부 LLM 예측 채점 어댑터
- `eval/PREDICTIONS_FORMAT.md` — v1.0.0 예측 JSONL/JSON 형식·허용 필드·스모크 픽스처 안내
- `scripts/eval_sheet.py` — Tier 1 규칙 채점기 (`--self-test` 지원)
- `scripts/eval_placeholders.py` — v0.9.0~v1.0.0 치환자·UI 태그·조사 쌍·미치환 잔재·한글 조사 정밀 검증기 (`--self-test`/`--scan-all` 지원)
- `scripts/eval_style.py` — avoid_examples·말투 어미·복사 회피 경량 평가 하네스
