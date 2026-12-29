# examples — ko-maltu-db 시작용 예제

| 파일 | 무엇 | 사용법 |
| --- | --- | --- |
| [`quickstart_colab.ipynb`](quickstart_colab.ipynb) | **Open in Colab 원클릭 노트북** — HF 데이터 다운로드 → `dpo_train_balanced.part1~3` 병합·SHA256 검증 → 통계·말투별 분포 미리보기 → `scripts/eval_sheet.py` 규칙 채점 데모 → (선택) `Qwen/Qwen2.5-7B-Instruct` LoRA SFT | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/haideloong-cyber/ko-maltu-db/blob/main/examples/quickstart_colab.ipynb) (①~④ CPU OK, ⑤ GPU 필요) |
| [`python_style_prompt.py`](python_style_prompt.py) | `game_prompts_sample.json`에서 말투별 캐릭터 system prompt를 꺼내 OpenAI 호환 `/chat/completions` 페이로드로 구성하는 최소 예제 (10줄 핵심 + CLI) | `python3 examples/python_style_prompt.py --style polite_neutral --dry-run` |
| [`game_prompts_sample.json`](game_prompts_sample.json) | 게임 엔진·LLM API에 그대로 붙여넣는 **드롭인 system prompt 프리셋 12개**(캐릭터 시트 12종 × few-shot 예시 4개 · 9개 말투, `data_version: v1.5.9`) | `scripts/export_game_prompts.py`로 재생성 · `dist/game_prompts.json`에 전체 시트 버전 |
| [`human_regression_template.jsonl`](human_regression_template.jsonl) | 실제 대사 실패 회귀쌍(`ai_text → human_text`)을 남기는 빈 템플릿 (회귀쌍 0건 유지 · 검수 108건 골든 스냅샷 `golden_108_v1.5.1.jsonl` 별도) | [`eval/HUMAN_REGRESSION_GUIDE.md`](../eval/HUMAN_REGRESSION_GUIDE.md) |

## python_style_prompt.py 빠른 사용

```bash
# 1) 기본: API 키 없이 페이로드(JSON)만 stdout으로 출력 (--dry-run이 기본값)
python3 examples/python_style_prompt.py --style polite_neutral --dry-run

# 2) 샘플 JSON에 없는 말투도 36종 전부 지원 (저장소의 ko_maltu.get_prompt_bundle로 즉석 생성)
python3 examples/python_style_prompt.py --style polite_warm --user "오늘 시간 있어?" --dry-run
python3 examples/python_style_prompt.py --style boss_oldschool --user "또 늦었네?" --dry-run
python3 examples/python_style_prompt.py --style dialect_gyeongsang --user "밥 먹었나?" --dry-run

# 3) 실제 호출 (OpenAI 호환 API · 키는 환경변수로만)
OPENAI_API_KEY=sk-... python3 examples/python_style_prompt.py --style polite_warm \
    --base-url https://api.openai.com/v1 --model gpt-4o-mini --send
```

- `--dry-run`(기본)은 `{"model", "messages": [{"role": "system", ...}, {"role": "user", ...}], "temperature", "max_tokens"}` 페이로드만 출력합니다. `--compact`로 한 줄 JSON, `--sheet-id cs001`로 같은 말투의 특정 시트를 고를 수 있습니다.
- 샘플 JSON(`examples/game_prompts_sample.json`)은 12개 시트만 담은 가벼운 프리셋이고, 전체 100종은 `python3 scripts/export_game_prompts.py --split all --out dist/game_prompts.json`로 만듭니다.
- 시스템 프롬프트만 뽑아 게임 엔진(Unity·Unreal·Godot)에 넣고 싶다면 `--dry-run --compact` 출력의 `messages[0].content`를 그대로 쓰면 됩니다.
- 세부 규칙·지표는 [docs/TOOLS.md](../docs/TOOLS.md) · [eval/BENCHMARK.md](../eval/BENCHMARK.md)를 참고하세요.
