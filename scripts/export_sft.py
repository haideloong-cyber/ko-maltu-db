#!/usr/bin/env python3
"""ko-maltu-db 3트랙을 LoRA SFT 학습용 JSONL로 변환한다 (표준 라이브러리만 사용).

지원 형식
- `--format openai`   : `{"messages": [{"role": "system|user|assistant", "content": "..."}, ...]}`
- `--format sharegpt` : `{"conversations": [{"from": "system|human|gpt", "value": "..."}, ...]}`

트랙 (`--tracks`, 기본 전체)
- `rewrite`    : 트랙 A 리라이트 데이터(`data/seed/`, `data/personas/`)
                 base_text + 상황·관계·감정·말투 → 해당 말투의 text
- `generative` : 트랙 B 순수 생성형 데이터(`data/generative/`)
                 situation + intent + 관계·감정·긴장도·말투 → 한국어 원어민 대사 text
- `multiturn`  : 트랙 C 멀티턴 대화(`data/multiturn/`)
                 상황·참여자·턴별 톤 흐름 → A(user)·B(assistant)가 주고받는 2~4턴 대화

사용:
    python3 scripts/export_sft.py --format openai --out dist/sft_openai.jsonl
    python3 scripts/export_sft.py --format sharegpt --out dist/sft_sharegpt.jsonl
    python3 scripts/export_sft.py --format openai --tracks generative,multiturn --out dist/sft_gen_mt.jsonl
    python3 scripts/export_sft.py --format openai --show 2        # 샘플 2건 출력
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"

ALL_TRACKS: tuple[str, ...] = ("rewrite", "generative", "multiturn")

SYSTEM_REWRITE = (
    "당신은 한국어 말투 변환기입니다. 주어진 상황·관계·채널·감정에 맞게, "
    "번역투 없는 자연스러운 한국어 말투로 원문을 다시 써 주세요."
)
SYSTEM_GENERATIVE = (
    "당신은 한국어 원어민 화자입니다. 주어진 상황과 의도에 맞게, 생략·도치·말줄임·감탄사가 "
    "자연스럽게 살아 있는 한국어 구어·메신저 대사를 만들어 주세요."
)
SYSTEM_MULTITURN = (
    "당신은 한국어 멀티턴 대화 생성기입니다. 상황과 참여자, 턴마다의 감정·긴장 변화를 반영해 "
    "자연스러운 한국어 대화를 이어 가세요."
)

TRACK_LABELS = {"rewrite": "리라이트", "generative": "생성형", "multiturn": "멀티턴"}


def _avoid_line(rec: dict[str, Any]) -> str:
    examples = rec.get("avoid_examples") or []
    return " / ".join(str(x) for x in examples)


def rewrite_messages(rec: dict[str, Any]) -> list[dict[str, str]]:
    user = "\n".join(
        [
            f"[상황] {rec.get('situation', '')}",
            f"[분류] {rec.get('domain', '')} / {rec.get('category', '')}",
            f"[관계] {rec.get('relationship', '')}",
            f"[채널] {rec.get('channel', '')}",
            f"[감정] {rec.get('emotion', '')}",
            f"[말투] {rec.get('style', '')}",
            f"[원문] {rec.get('base_text', '')}",
            f"[피해야 할 표현] {_avoid_line(rec)}",
            f"→ 위 원문을 '{rec.get('style', '')}' 말투로 자연스럽게 바꿔 주세요.",
        ]
    )
    return [
        {"role": "system", "content": SYSTEM_REWRITE},
        {"role": "user", "content": user},
        {"role": "assistant", "content": str(rec.get("text", ""))},
    ]


def generative_messages(rec: dict[str, Any]) -> list[dict[str, str]]:
    user = "\n".join(
        [
            f"[상황] {rec.get('situation', '')}",
            f"[의도] {rec.get('intent', '')}",
            f"[분류] {rec.get('domain', '')} / {rec.get('category', '')}",
            f"[관계] {rec.get('relationship', '')}",
            f"[채널] {rec.get('channel', '')}",
            f"[감정] {rec.get('emotion', '')}",
            f"[긴장도] {rec.get('tension', '')}",
            f"[말투] {rec.get('style', '')}",
        ]
    )
    if rec.get("persona"):
        user += f"\n[화자] {rec['persona']}"
    if rec.get("region"):
        user += f"\n[권역] {rec['region']}"
    user += "\n" + "\n".join(
        [
            f"[피해야 할 표현] {_avoid_line(rec)}",
            "→ 상황과 의도에 맞는 한국어 대사를 써 주세요.",
        ]
    )
    return [
        {"role": "system", "content": SYSTEM_GENERATIVE},
        {"role": "user", "content": user},
        {"role": "assistant", "content": str(rec.get("text", ""))},
    ]


def multiturn_messages(rec: dict[str, Any]) -> list[dict[str, str]]:
    participants = rec.get("participants") or []
    a_role = participants[0] if len(participants) > 0 else "A"
    b_role = participants[1] if len(participants) > 1 else "B"
    turns = rec.get("turns") or []
    tone_flow = " → ".join(
        f"{t.get('speaker', '')}:{t.get('style', '')}·{t.get('emotion', '')}·{t.get('tension', '')}"
        for t in turns
        if isinstance(t, dict)
    )
    system = "\n".join(
        [
            SYSTEM_MULTITURN,
            "",
            f"[상황] {rec.get('situation', '')}",
            f"[분류] {rec.get('domain', '')} / {rec.get('category', '')}",
            f"[채널] {rec.get('channel', '')}",
            f"[참여자] A={a_role}, B={b_role}",
            f"[톤 변화] {'있음' if rec.get('style_shift') else '없음'}",
            f"[턴별 톤] {tone_flow}",
            f"[피해야 할 표현] {_avoid_line(rec)}",
        ]
    )
    messages: list[dict[str, str]] = [{"role": "system", "content": system}]
    for turn in turns:
        if not isinstance(turn, dict):
            continue
        speaker = turn.get("speaker")
        role = "user" if speaker == "A" else "assistant"
        messages.append({"role": role, "content": str(turn.get("text", ""))})
    return messages


def record_messages(track: str, rec: dict[str, Any]) -> list[dict[str, str]]:
    if track == "rewrite":
        return rewrite_messages(rec)
    if track == "generative":
        return generative_messages(rec)
    if track == "multiturn":
        return multiturn_messages(rec)
    raise ValueError(f"unknown track: {track}")


def to_openai(messages: list[dict[str, str]]) -> dict[str, Any]:
    return {"messages": [{"role": m["role"], "content": m["content"]} for m in messages]}


def to_sharegpt(messages: list[dict[str, str]]) -> dict[str, Any]:
    role_map = {"system": "system", "user": "human", "assistant": "gpt"}
    return {
        "conversations": [
            {"from": role_map[m["role"]], "value": m["content"]} for m in messages
        ]
    }


def load_track_records(track: str, data_dir: Path = DATA_DIR) -> list[dict[str, Any]]:
    """트랙에 해당하는 data/ 하위 폴더의 JSONL 레코드를 읽는다."""
    if track not in ALL_TRACKS:
        raise ValueError(f"unknown track: {track}")
    if track == "rewrite":
        dirs = [data_dir / "seed", data_dir / "personas"]
    elif track == "generative":
        dirs = [data_dir / "generative"]
    else:
        dirs = [data_dir / "multiturn"]

    records: list[dict[str, Any]] = []
    for d in dirs:
        if not d.exists():
            continue
        for path in sorted(d.rglob("*.jsonl")):
            with path.open(encoding="utf-8") as f:
                for line_no, raw in enumerate(f, start=1):
                    line = raw.strip()
                    if not line:
                        continue
                    try:
                        rec = json.loads(line)
                    except json.JSONDecodeError as e:
                        raise SystemExit(f"{path}:{line_no}: invalid JSON ({e})")
                    records.append(rec)
    return records


def sft_sample(track: str, rec: dict[str, Any], fmt: str) -> dict[str, Any]:
    messages = record_messages(track, rec)
    if fmt == "openai":
        return to_openai(messages)
    if fmt == "sharegpt":
        return to_sharegpt(messages)
    raise ValueError(f"unknown format: {fmt}")


def convert_tracks(
    tracks: list[str], fmt: str, data_dir: Path = DATA_DIR
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    samples: list[dict[str, Any]] = []
    counts: dict[str, int] = {}
    for track in tracks:
        recs = load_track_records(track, data_dir)
        counts[track] = len(recs)
        for rec in recs:
            samples.append(sft_sample(track, rec, fmt))
    return samples, counts


def write_jsonl(samples: list[dict[str, Any]], out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as f:
        for sample in samples:
            f.write(json.dumps(sample, ensure_ascii=False, separators=(",", ":")) + "\n")


def parse_tracks(value: str) -> list[str]:
    tracks = [t.strip() for t in value.split(",") if t.strip()]
    if not tracks:
        raise argparse.ArgumentTypeError("at least one track is required")
    unknown = [t for t in tracks if t not in ALL_TRACKS]
    if unknown:
        raise argparse.ArgumentTypeError(
            f"unknown track(s): {unknown}; choose from {list(ALL_TRACKS)}"
        )
    # 중복 제거(순서 유지)
    seen: list[str] = []
    for t in tracks:
        if t not in seen:
            seen.append(t)
    return seen


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="ko-maltu-db LoRA SFT 변환기 (OpenAI / ShareGPT)")
    ap.add_argument("--format", choices=["openai", "sharegpt"], default="openai")
    ap.add_argument(
        "--tracks",
        type=parse_tracks,
        default=list(ALL_TRACKS),
        help="쉼표로 구분한 트랙 목록 (기본: rewrite,generative,multiturn 전체)",
    )
    ap.add_argument("--out", type=Path, default=None, help="출력 JSONL 경로 (기본: dist/sft_<format>.jsonl)")
    ap.add_argument("--data-dir", type=Path, default=DATA_DIR)
    ap.add_argument("--show", type=int, default=0, metavar="N", help="변환된 샘플 처음 N건을 표준출력으로 미리보기")
    args = ap.parse_args(argv)

    out = args.out or (ROOT / "dist" / f"sft_{args.format}.jsonl")
    samples, counts = convert_tracks(args.tracks, args.format, args.data_dir)
    if not samples:
        print(f"No records found under {args.data_dir} for tracks {args.tracks}", file=sys.stderr)
        return 1
    write_jsonl(samples, out)

    summary = ", ".join(f"{t}={counts[t]}" for t in args.tracks)
    print(f"Wrote {len(samples):,} SFT samples ({args.format}; {summary}) -> {out}")
    if args.show > 0:
        for i, sample in enumerate(samples[: args.show], start=1):
            print(f"\n=== sample {i} ===")
            print(json.dumps(sample, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
