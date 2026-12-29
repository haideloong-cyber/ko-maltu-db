#!/usr/bin/env python3
"""ko-maltu-db 말투 system prompt → OpenAI 호환 API 요청 페이로드 (게임·LLM 연동 최소 예제).

`examples/game_prompts_sample.json`에서 `--style`에 해당하는 캐릭터 system prompt를 꺼내
OpenAI 호환 `/chat/completions` 요청 페이로드를 만듭니다.

- 기본은 `--dry-run` — API 키가 없어도 페이로드(JSON)만 stdout으로 출력하고 종료합니다.
- 실제 호출은 `--send` + 환경변수 `OPENAI_API_KEY`(+ 필요 시 `OPENAI_BASE_URL` 또는 `--base-url`)가 있을 때만 합니다.
- 샘플 JSON(12개 시트 · 9개 말투)에 없는 말투(polite_warm · boss_oldschool · dialect_gyeongsang 등)는
  저장소의 `ko_maltu` 패키지(`get_prompt_bundle`)로 즉석에서 같은 형식의 prompt를 만들어 씁니다(36종 전부 지원).

사용 예:
    python3 examples/python_style_prompt.py --style polite_neutral --dry-run
    python3 examples/python_style_prompt.py --style boss_oldschool --user "또 늦었네?" --dry-run
    python3 examples/python_style_prompt.py --style dialect_gyeongsang --user "밥 먹었나?" --dry-run
    OPENAI_API_KEY=sk-... python3 examples/python_style_prompt.py --style polite_warm \\
        --base-url https://api.openai.com/v1 --model gpt-4o-mini --send

페이로드만 다른 스크립트로 넘기려면:
    python3 examples/python_style_prompt.py --style polite_warm --dry-run | jq .messages[0].role
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SAMPLE_PATH = HERE / "game_prompts_sample.json"
DEFAULT_MODEL = "gpt-4o-mini"
DEFAULT_BASE_URL = "https://api.openai.com/v1"
DEFAULT_USER = "방금 도착했어. 한 줄로 인사해 줘."


def load_sample(path: Path) -> dict:
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def pick_from_sample(sample: dict, style: str, sheet_id: str | None) -> dict | None:
    """샘플 프리셋에서 style(및 선택적 sheet_id)이 맞는 항목을 고른다."""
    matches = [p for p in sample.get("prompts", []) if p.get("style") == style]
    if not matches:
        return None
    if sheet_id:
        for p in matches:
            if p.get("sheet_id") == sheet_id:
                return p
        return None
    return matches[0]


def build_from_ko_maltu(style: str, k: int) -> dict | None:
    """샘플에 없는 말투는 저장소의 stdlib-only `ko_maltu` 패키지로 같은 형식 prompt를 만든다."""
    root_str = str(ROOT)
    if root_str not in sys.path:
        sys.path.insert(0, root_str)
    try:
        from ko_maltu import get_prompt_bundle  # type: ignore
    except Exception:
        return None
    try:
        bundle = get_prompt_bundle(style, k=k)
    except (KeyError, ValueError):
        return None
    return {
        "sheet_id": bundle.get("sheet_id", ""),
        "split": "train",
        "style": bundle.get("style", style),
        "name": (bundle.get("character_sheet") or {}).get("name", ""),
        "rules": {
            "taboo_words": bundle.get("taboo_words", []),
            "forbidden_terms": bundle.get("forbidden_terms", []),
            "forbidden_endings": bundle.get("forbidden_endings", []),
            "allowed_endings": bundle.get("allowed_endings", []),
        },
        "few_shot_examples": bundle.get("few_shot_examples", []),
        "system_prompt": bundle["system_prompt"],
        "source": "ko_maltu.get_prompt_bundle",
    }


def build_payload(prompt: dict, user_text: str, model: str, temperature: float, max_tokens: int) -> dict:
    return {
        "model": model,
        "messages": [
            {"role": "system", "content": prompt["system_prompt"]},
            {"role": "user", "content": user_text},
        ],
        "temperature": temperature,
        "max_tokens": max_tokens,
    }


def send_payload(payload: dict, base_url: str, api_key: str) -> str:
    url = base_url.rstrip("/") + "/chat/completions"
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    return body["choices"][0]["message"]["content"]


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(
        description="ko-maltu-db 말투 system prompt를 OpenAI 호환 chat/completions 페이로드로 구성합니다."
    )
    ap.add_argument("--style", default="polite_neutral", help="말투 style (기본 polite_neutral). 예: polite_warm, boss_oldschool, dialect_gyeongsang")
    ap.add_argument("--sheet-id", default=None, help="샘플에 같은 style 시트가 여러 개일 때 특정 시트(cs001 등) 선택")
    ap.add_argument("--user", default=DEFAULT_USER, help="플레이어/사용자 발화 (user 메시지)")
    ap.add_argument("--model", default=DEFAULT_MODEL, help=f"모델 이름 (기본 {DEFAULT_MODEL})")
    ap.add_argument("--base-url", default=os.environ.get("OPENAI_BASE_URL", DEFAULT_BASE_URL), help="OpenAI 호환 API base URL")
    ap.add_argument("--temperature", type=float, default=0.8)
    ap.add_argument("--max-tokens", type=int, default=120)
    ap.add_argument("--examples", type=int, default=4, help="샘플 밖 말투를 ko_maltu로 만들 때의 few-shot 예시 수")
    ap.add_argument("--sample", type=Path, default=SAMPLE_PATH, help="game_prompts_sample.json 경로")
    ap.add_argument("--dry-run", dest="dry_run", action="store_true", default=True, help="페이로드만 출력 (기본값)")
    ap.add_argument("--send", dest="dry_run", action="store_false", help="실제 API 호출 (OPENAI_API_KEY 필요)")
    ap.add_argument("--compact", action="store_true", help="JSON을 한 줄로 출력")
    return ap.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    if not args.sample.exists():
        print(f"sample not found: {args.sample}", file=sys.stderr)
        return 2
    sample = load_sample(args.sample)
    prompt = pick_from_sample(sample, args.style, args.sheet_id)
    source = "examples/game_prompts_sample.json"
    if prompt is None:
        prompt = build_from_ko_maltu(args.style, args.examples)
        source = "ko_maltu.get_prompt_bundle"
    if prompt is None:
        available = sorted({p.get("style", "") for p in sample.get("prompts", [])})
        print(
            f"unknown style: {args.style!r}. sample styles: {', '.join(available)} "
            "(ko_maltu 패키지가 있으면 36종 style 전부 지원)",
            file=sys.stderr,
        )
        return 2

    payload = build_payload(prompt, args.user, args.model, args.temperature, args.max_tokens)

    if args.dry_run:
        print(
            f"[dry-run] style={prompt.get('style')} sheet={prompt.get('sheet_id')} source={source} "
            f"| system prompt {len(prompt['system_prompt'])}자 · few-shot {len(prompt.get('few_shot_examples', []))}개. "
            "실제 호출: --send + OPENAI_API_KEY",
            file=sys.stderr,
        )
        if args.compact:
            print(json.dumps(payload, ensure_ascii=False))
        else:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        print("[send] OPENAI_API_KEY 환경변수가 없습니다. --dry-run으로 페이로드만 확인하거나 키를 설정하세요.", file=sys.stderr)
        return 2
    try:
        reply = send_payload(payload, args.base_url, api_key)
    except urllib.error.HTTPError as e:  # pragma: no cover - network path
        print(f"[send] HTTP {e.code}: {e.read().decode('utf-8', 'replace')[:500]}", file=sys.stderr)
        return 1
    except urllib.error.URLError as e:  # pragma: no cover - network path
        print(f"[send] request failed: {e.reason}", file=sys.stderr)
        return 1
    print(reply)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
