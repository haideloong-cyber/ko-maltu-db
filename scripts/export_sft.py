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

v0.7.0 캐릭터 시트 주입 (`--with-sheet`)
- `--with-sheet`      : system 프롬프트 자리에 각 레코드에 배정된 캐릭터 시트를 고정 주입.
                        레코드의 style(멀티턴은 첫 응답자 B의 style)과 같은 style의 시트 중
                        하나를 레코드 id 해시로 결정적으로 배정한다.
- `--sheet-format`    : `text`(구조화 텍스트, 기본) | `json`(시트 JSON 그대로)
- `--sheet-split`     : `train`(cs001~cs080) | `eval_unseen`(cs081~cs100) | `all`(기본)
- 멀티턴은 시트 뒤에 원래 컨텍스트(상황·참여자·턴별 톤)를 이어 붙여 문맥을 유지한다.

사용:
    python3 scripts/export_sft.py --format openai --out dist/sft_openai.jsonl
    python3 scripts/export_sft.py --format sharegpt --out dist/sft_sharegpt.jsonl
    python3 scripts/export_sft.py --format openai --tracks generative,multiturn --out dist/sft_gen_mt.jsonl
    python3 scripts/export_sft.py --format openai --show 2        # 샘플 2건 출력
    python3 scripts/export_sft.py --format openai --with-sheet --sheet-split train --out dist/sft_sheet_train_openai.jsonl
    python3 scripts/export_sft.py --format openai --with-sheet --sheet-split eval_unseen --sheet-format json --out dist/sft_sheet_eval_unseen_openai.jsonl
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import sheet_lib as sheetlib

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"

ALL_TRACKS: tuple[str, ...] = ("rewrite", "generative", "multiturn")
SHEET_SPLIT_CHOICES: tuple[str, ...] = ("train", "eval_unseen", "all")
SHEET_FORMAT_CHOICES: tuple[str, ...] = ("text", "json")
PROVENANCE_CHOICES: tuple[str, ...] = ("human", "synthetic_edited", "synthetic_raw")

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


def sheet_messages(
    track: str,
    rec: dict[str, Any],
    sheet: dict[str, Any],
    sheet_format: str = "text",
) -> list[dict[str, str]]:
    """레코드 메시지의 system 자리에 캐릭터 시트를 주입한 메시지 목록을 만든다.

    - rewrite / generative: system = 시트 렌더링 결과(텍스트 또는 JSON) 그대로.
    - multiturn: 시트 뒤에 원래 system 컨텍스트(상황·참여자·턴별 톤)를 이어 붙여 문맥을 유지.
    """
    messages = record_messages(track, rec)
    block = sheetlib.render_sheet(sheet, sheet_format)
    if track == "multiturn":
        content = block + "\n\n" + messages[0]["content"]
    else:
        content = block
    return [{"role": "system", "content": content}] + [
        {"role": m["role"], "content": m["content"]} for m in messages[1:]
    ]


def sft_sample_with_sheet(
    track: str,
    rec: dict[str, Any],
    fmt: str,
    sheet: dict[str, Any],
    sheet_format: str = "text",
) -> dict[str, Any]:
    messages = sheet_messages(track, rec, sheet, sheet_format)
    if fmt == "openai":
        return to_openai(messages)
    if fmt == "sharegpt":
        return to_sharegpt(messages)
    raise ValueError(f"unknown format: {fmt}")


def to_openai(messages: list[dict[str, str]]) -> dict[str, Any]:
    return {"messages": [{"role": m["role"], "content": m["content"]} for m in messages]}


def to_sharegpt(messages: list[dict[str, str]]) -> dict[str, Any]:
    role_map = {"system": "system", "user": "human", "assistant": "gpt"}
    return {
        "conversations": [
            {"from": role_map[m["role"]], "value": m["content"]} for m in messages
        ]
    }


def load_track_records(
    track: str,
    data_dir: Path = DATA_DIR,
    provenances: set[str] | None = None,
) -> list[dict[str, Any]]:
    """트랙에 해당하는 data/ 하위 폴더의 JSONL 레코드를 읽는다.

    provenances가 주어지면 해당 provenance 값을 가진 레코드만 남긴다(v1.0.0 필터).
    """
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
            # v1.1.0: `data/multiturn/long_horizon_*.jsonl`은 별도 트랙(D)으로 분리되어
            # 기존 3트랙 SFT/LoRA 변환(트랙 C 1,040대화)에는 포함하지 않는다(하위 호환).
            if track == "multiturn" and path.name.startswith("long_horizon"):
                continue
            with path.open(encoding="utf-8") as f:
                for line_no, raw in enumerate(f, start=1):
                    line = raw.strip()
                    if not line:
                        continue
                    try:
                        rec = json.loads(line)
                    except json.JSONDecodeError as e:
                        raise SystemExit(f"{path}:{line_no}: invalid JSON ({e})")
                    if provenances is not None and rec.get("provenance") not in provenances:
                        continue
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
    tracks: list[str],
    fmt: str,
    data_dir: Path = DATA_DIR,
    with_sheet: bool = False,
    sheet_format: str = "text",
    sheet_split: str = "all",
    provenances: set[str] | None = None,
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    """트랙 레코드를 SFT 샘플로 변환한다.

    with_sheet=True이면 각 레코드에 배정된 캐릭터 시트를 system에 주입하고,
    sheet_split("train" | "eval_unseen" | "all")으로 시트 스플릿을 거른다.
    배정은 항상 전체 시트(100종) 기준으로 결정하므로 train/eval 출력이 겹치지 않는다.
    """
    samples: list[dict[str, Any]] = []
    counts: dict[str, int] = {}

    if not with_sheet:
        for track in tracks:
            recs = load_track_records(track, data_dir, provenances=provenances)
            counts[track] = len(recs)
            for rec in recs:
                samples.append(sft_sample(track, rec, fmt))
        return samples, counts

    all_sheets = sheetlib.load_sheets(data_dir, split="all")
    if not all_sheets:
        raise SystemExit(f"No character sheets found under {Path(data_dir) / sheetlib.SHEETS_DIRNAME}")
    if sheet_split not in SHEET_SPLIT_CHOICES:
        raise ValueError(f"unknown sheet split: {sheet_split}")

    for track in tracks:
        recs = load_track_records(track, data_dir, provenances=provenances)
        counts[track] = 0
        for rec in recs:
            sheet = sheetlib.assign_sheet_for_record(rec, track, all_sheets)
            if sheet is None:
                continue
            if provenances is not None and sheet.get("provenance") not in provenances:
                continue
            if sheet_split != "all" and sheet.get("split") != sheet_split:
                continue
            samples.append(sft_sample_with_sheet(track, rec, fmt, sheet, sheet_format))
            counts[track] += 1
    return samples, counts


def write_jsonl(samples: list[dict[str, Any]], out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as f:
        for sample in samples:
            f.write(json.dumps(sample, ensure_ascii=False, separators=(",", ":")) + "\n")


def parse_provenance(value: str) -> set[str]:
    """`--provenance` CSV 값을 검증된 provenance 집합으로 바꿉니다."""
    vals = [v.strip() for v in str(value).split(",") if v.strip()]
    if not vals:
        raise argparse.ArgumentTypeError("at least one provenance value is required")
    if vals == ["all"]:
        return set(PROVENANCE_CHOICES)
    unknown = [v for v in vals if v not in PROVENANCE_CHOICES]
    if unknown:
        raise argparse.ArgumentTypeError(
            f"unknown provenance value(s): {unknown}; choose from {list(PROVENANCE_CHOICES)} or 'all'"
        )
    return set(vals)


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
    ap.add_argument(
        "--with-sheet",
        action="store_true",
        help="v0.7.0: system 프롬프트 자리에 캐릭터 시트(data/sheets/)를 고정 주입",
    )
    ap.add_argument(
        "--sheet-format",
        choices=list(SHEET_FORMAT_CHOICES),
        default="text",
        help="--with-sheet 시 시트 렌더링 형식 (기본: text)",
    )
    ap.add_argument(
        "--sheet-split",
        choices=list(SHEET_SPLIT_CHOICES),
        default="all",
        help="--with-sheet 시 사용할 시트 스플릿 (기본: all)",
    )
    ap.add_argument(
        "--provenance",
        type=parse_provenance,
        default=None,
        metavar="LIST",
        help="v1.0.0: provenance 필터. 쉼표 구분(human,synthetic_edited,synthetic_raw) 또는 all (기본: 필터 없음)",
    )
    args = ap.parse_args(argv)

    out = args.out or (ROOT / "dist" / f"sft_{args.format}.jsonl")
    samples, counts = convert_tracks(
        args.tracks,
        args.format,
        args.data_dir,
        with_sheet=args.with_sheet,
        sheet_format=args.sheet_format,
        sheet_split=args.sheet_split,
        provenances=args.provenance,
    )
    if not samples:
        print(f"No records found under {args.data_dir} for tracks {args.tracks}", file=sys.stderr)
        return 1
    write_jsonl(samples, out)

    summary = ", ".join(f"{t}={counts[t]}" for t in args.tracks)
    extras = ""
    if args.with_sheet:
        extras = f"; with_sheet={args.sheet_format}, sheet_split={args.sheet_split}"
    if args.provenance is not None:
        extras += f"; provenance={','.join(sorted(args.provenance))}"
    print(f"Wrote {len(samples):,} SFT samples ({args.format}; {summary}{extras}) -> {out}")
    if args.show > 0:
        for i, sample in enumerate(samples[: args.show], start=1):
            print(f"\n=== sample {i} ===")
            print(json.dumps(sample, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
