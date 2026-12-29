#!/usr/bin/env python3
"""ko-maltu-db v1.4.4: 큰 JSONL을 행 경계에서 무손실 분할한다 (Hugging Face 브라우저 업로더 한도 대응).

Hugging Face 웹 업로더는 35 MiB 단일 파일(`dist/dpo_train_balanced.jsonl`)을 올리지 못한다.
이 도구는 파일을 **줄(JSONL 레코드) 경계**에서만 나눠 각 조각이 `--max-bytes` 이하가 되도록
`<이름>.part1.jsonl` · `<이름>.part2.jsonl` … 로 저장한다. 각 조각은 원본의 연속된 줄 묶음이라
파일명 순으로 이어 붙이면(`cat dpo_train_balanced.part*.jsonl > dpo_train_balanced.jsonl`)
원본과 바이트 단위로 똑같아진다(SHA256 일치). 어떤 줄도 중간에서 잘리지 않는다.

사용:
    python3 scripts/split_jsonl.py dist/dpo_train_balanced.jsonl
    python3 scripts/split_jsonl.py dist/dpo_train_balanced.jsonl --max-bytes 12582912
    python3 scripts/split_jsonl.py --verify dist/dpo_train_balanced.jsonl dist/dpo_train_balanced.part*.jsonl
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

DEFAULT_MAX_BYTES = 12 * 1024 * 1024  # 12 MiB (v1.4.4: dpo_train_balanced 35.0 MiB → 3조각)


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def part_paths(path: Path, out_dir: Path | None = None) -> list[Path]:
    """`dpo_train_balanced.jsonl` → `dpo_train_balanced.part1.jsonl`, `part2`, … (현재 존재하는 것만)."""
    base = (out_dir or path.parent) / path.name
    out: list[Path] = []
    k = 1
    while True:
        p = base.with_name(f"{base.stem}.part{k}.jsonl")
        if not p.exists():
            break
        out.append(p)
        k += 1
    return out


def split_file(
    path: Path, max_bytes: int = DEFAULT_MAX_BYTES, out_dir: Path | None = None
) -> list[Path]:
    """`path`를 줄 경계에서 `max_bytes` 이하 조각으로 나눠 쓴다. 쓴 조각 경로 목록을 돌려준다."""
    if max_bytes <= 0:
        raise ValueError("max_bytes must be positive")
    target = (out_dir or path.parent) / path.name
    target.parent.mkdir(parents=True, exist_ok=True)
    for old in part_paths(path, out_dir):
        old.unlink()

    parts: list[Path] = []
    buf = bytearray()
    lines_in_part = 0

    def flush() -> None:
        nonlocal buf, lines_in_part
        if not buf:
            return
        out = target.with_name(f"{target.stem}.part{len(parts) + 1}.jsonl")
        out.write_bytes(bytes(buf))
        parts.append(out)
        buf = bytearray()
        lines_in_part = 0

    with path.open("rb") as f:
        for line_no, line in enumerate(f, start=1):
            if not line.strip():
                continue
            if not line.endswith(b"\n"):
                line += b"\n"
            # 줄 자체가 한도를 넘으면 자를 수 없다 — 명시적으로 실패한다.
            if len(line) > max_bytes:
                raise SystemExit(f"line {line_no} is {len(line)} bytes > max_bytes {max_bytes}")
            try:
                json.loads(line.decode("utf-8"))
            except Exception as e:  # noqa: BLE001
                raise SystemExit(f"line {line_no} is not valid JSON: {e}")
            if lines_in_part and len(buf) + len(line) > max_bytes:
                flush()
            buf.extend(line)
            lines_in_part += 1
    flush()
    return parts


def verify_parts(source: Path, parts: list[Path]) -> dict:
    """조각들을 파일명 순으로 이어 붙인 바이트가 원본과 정확히 같은지 검증한다."""
    if not parts:
        raise SystemExit("no part files given")
    missing = [str(p) for p in parts if not p.exists()]
    if missing:
        raise SystemExit(f"missing part file(s): {missing}")
    concat = bytearray()
    part_info = []
    for p in parts:
        data = p.read_bytes()
        if data and not data.endswith(b"\n"):
            raise SystemExit(f"{p.name}: does not end with a newline (would glue JSONL lines)")
        for i, line in enumerate(data.splitlines(), start=1):
            if not line.strip():
                continue
            try:
                json.loads(line.decode("utf-8"))
            except Exception as e:  # noqa: BLE001
                raise SystemExit(f"{p.name}:{i}: invalid JSON line ({e})")
        concat.extend(data)
        part_info.append({"name": p.name, "bytes": len(data), "sha256": _sha256_bytes(data)})
    src_sha = sha256_file(source)
    merged_sha = _sha256_bytes(bytes(concat))
    return {
        "source": str(source),
        "source_bytes": source.stat().st_size,
        "source_sha256": src_sha,
        "parts": part_info,
        "merged_bytes": len(concat),
        "merged_sha256": merged_sha,
        "match": src_sha == merged_sha and source.stat().st_size == len(concat),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="ko-maltu-db JSONL 행 경계 무손실 분할/검증 (v1.4.4)")
    ap.add_argument("source", type=Path, help="분할할 JSONL (또는 --verify의 원본)")
    ap.add_argument("parts", nargs="*", type=Path, help="--verify: 이어 붙일 part 파일들 (순서대로)")
    ap.add_argument("--max-bytes", type=int, default=DEFAULT_MAX_BYTES, help="조각 최대 바이트 (기본 12 MiB)")
    ap.add_argument("--out-dir", type=Path, default=None, help="조각 저장 디렉터리 (기본: 원본과 같은 폴더)")
    ap.add_argument("--verify", action="store_true", help="분할하지 않고 part 파일들과 원본의 바이트 일치만 검증")
    args = ap.parse_args(argv)

    if args.verify:
        parts = args.parts if args.parts else part_paths(args.source, args.out_dir)
        info = verify_parts(args.source, parts)
        for p in info["parts"]:
            print(f"{p['name']}: {p['bytes']:,} bytes  sha256 {p['sha256']}")
        print(
            f"source: {info['source_bytes']:,} bytes  sha256 {info['source_sha256']}\n"
            f"merged: {info['merged_bytes']:,} bytes  sha256 {info['merged_sha256']}\n"
            f"MATCH: {info['match']}"
        )
        return 0 if info["match"] else 1

    parts = split_file(args.source, args.max_bytes, args.out_dir)
    for p in parts:
        print(f"wrote {p} ({p.stat().st_size:,} bytes, {p.stat().st_size / 1024 / 1024:.2f} MiB)")
    info = verify_parts(args.source, parts)
    print(
        f"parts={len(parts)} max_bytes={args.max_bytes:,} "
        f"source_sha256={info['source_sha256']} merged_sha256={info['merged_sha256']} MATCH={info['match']}"
    )
    return 0 if info["match"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
