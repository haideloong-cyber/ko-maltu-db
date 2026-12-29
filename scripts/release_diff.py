#!/usr/bin/env python3
"""ko-maltu-db v1.0.0 릴리즈 diff 리포트 자동화 (표준 라이브러리만 사용).

현재 `data/SHA256SUMS`·데이터 통계를 이전 버전(git ref, 이전 data 디렉터리, 이전 통계 스냅샷,
이전 SHA256SUMS)과 비교해 Markdown/JSON 요약을 만듭니다.

비교 내용
---------
- 전체 레코드 증감, 트랙별(A 리라이트 / B 생성형 / C 멀티턴 대화·턴) 증감, 상황·말투·파일·시트 수
- style / tension / emotion / provenance 분포 변화 (변경된 항목만 표로 출력)
- `data/SHA256SUMS` 기준 추가·삭제·변경·동일 파일 목록

사용:
    # 직전 릴리즈 태그(v0.9.0)와 현재 작업 트리 비교
    python3 scripts/release_diff.py --prev-ref v0.9.0 --to-version v1.0.0 \\
        --out eval/archive/release_diff_v1.0.0.md --json eval/archive/release_diff_v1.0.0.json

    # 이전 통계 스냅샷(stats.py --json 등)과 비교
    python3 scripts/stats.py --json /tmp/prev_stats.json --version v0.9.0  # 이전 트리에서 실행
    python3 scripts/release_diff.py --prev-stats /tmp/prev_stats.json --prev-sha256 /tmp/prev_SHA256SUMS

    # 이전 data 디렉터리와 비교
    python3 scripts/release_diff.py --prev-data-dir /tmp/old_data
"""

from __future__ import annotations

import argparse
import io
import json
import subprocess
import sys
import tarfile
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any

import stats as ST

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DISTRIBUTION_KEYS = ("style", "tension", "emotion", "provenance")
DISTRIBUTION_LABELS = {
    "style": "style 분포 (레코드 + 멀티턴 턴)",
    "tension": "tension 분포 (생성형 + 멀티턴 턴)",
    "emotion": "emotion 분포 (레코드 + 멀티턴 턴)",
    "provenance": "provenance 분포 (레코드)",
}


def parse_sha256sums(text: str) -> dict[str, str]:
    """`<sha256>  <path>` 형식의 SHA256SUMS 내용을 {path: digest}로 읽는다."""
    out: dict[str, str] = {}
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        parts = line.split(None, 1)
        if len(parts) != 2:
            continue
        digest, path = parts[0], parts[1].lstrip("*").strip()
        out[path] = digest
    return out


def count_jsonl_lines(path: Path) -> int:
    if not path.exists():
        return 0
    with path.open(encoding="utf-8") as f:
        return sum(1 for line in f if line.strip())


def load_snapshot_from_data_dir(data_dir: Path, version: str = "current") -> dict[str, Any]:
    """data 디렉터리에서 통계 스냅샷을 만든다(시트 수 포함)."""
    records = ST.iter_records(data_dir)
    stats_data = ST.compute_stats(records)
    snap = ST.build_snapshot(stats_data, version=version)
    sheets_dir = data_dir / "sheets"
    sheet_files = sorted(sheets_dir.glob("*.jsonl")) if sheets_dir.exists() else []
    snap["sheet_count"] = sum(count_jsonl_lines(p) for p in sheet_files)
    snap["file_count_total"] = int(snap["file_count"]) + len(sheet_files)
    return snap


def extract_git_data(ref: str, repo_root: Path, dest: Path) -> Path:
    """`git archive <ref> data`를 풀어서 data 디렉터리 경로를 돌려준다."""
    proc = subprocess.run(
        ["git", "archive", "--format=tar", ref, "data"],
        cwd=str(repo_root),
        capture_output=True,
    )
    if proc.returncode != 0:
        raise SystemExit(
            f"git archive {ref} data failed: {proc.stderr.decode('utf-8', 'replace').strip()}"
        )
    with tarfile.open(fileobj=io.BytesIO(proc.stdout), mode="r:") as tf:
        try:
            tf.extractall(path=dest, filter="data")
        except TypeError:  # Python < 3.12
            tf.extractall(path=dest)
    return dest / "data"


def _delta_rows(prev: dict[str, int], cur: dict[str, int]) -> dict[str, Any]:
    keys = sorted(set(prev) | set(cur), key=lambda k: (-(cur.get(k, 0) + prev.get(k, 0)), k))
    rows = []
    changed = 0
    for k in keys:
        p, c = int(prev.get(k, 0)), int(cur.get(k, 0))
        rows.append({"key": k, "prev": p, "cur": c, "delta": c - p})
        if c != p:
            changed += 1
    return {
        "rows": rows,
        "changed_count": changed,
        "unchanged_count": len(rows) - changed,
        "prev_kinds": len(prev),
        "cur_kinds": len(cur),
    }


def compare_snapshots(prev: dict[str, Any], cur: dict[str, Any]) -> dict[str, Any]:
    """두 통계 스냅샷의 레코드·분포 증감을 계산한다."""
    prev_tracks = prev.get("track_counts", {})
    cur_tracks = cur.get("track_counts", {})
    track_keys = [
        "rewrite", "generative", "multiturn", "multiturn_turns",
        "long_horizon", "long_horizon_turns", "emotion_matrix", "adversarial",
    ]
    tracks = {
        k: {
            "prev": int(prev_tracks.get(k, 0)),
            "cur": int(cur_tracks.get(k, 0)),
            "delta": int(cur_tracks.get(k, 0)) - int(prev_tracks.get(k, 0)),
        }
        for k in track_keys
    }
    extras = {
        "groups": {
            "prev": int(prev.get("total_groups", 0)),
            "cur": int(cur.get("total_groups", 0)),
            "delta": int(cur.get("total_groups", 0)) - int(prev.get("total_groups", 0)),
        },
        "styles": {
            "prev": int(prev.get("total_styles", 0)),
            "cur": int(cur.get("total_styles", 0)),
            "delta": int(cur.get("total_styles", 0)) - int(prev.get("total_styles", 0)),
        },
        "dataset_files": {
            "prev": int(prev.get("file_count", 0)),
            "cur": int(cur.get("file_count", 0)),
            "delta": int(cur.get("file_count", 0)) - int(prev.get("file_count", 0)),
        },
        "sheets": {
            "prev": int(prev.get("sheet_count", 0)),
            "cur": int(cur.get("sheet_count", 0)),
            "delta": int(cur.get("sheet_count", 0)) - int(prev.get("sheet_count", 0)),
        },
    }
    prev_dist = prev.get("distributions", {})
    cur_dist = cur.get("distributions", {})
    distributions = {
        key: _delta_rows(prev_dist.get(key, {}), cur_dist.get(key, {}))
        for key in DISTRIBUTION_KEYS
    }
    return {
        "total": {
            "prev": int(prev.get("total_records", 0)),
            "cur": int(cur.get("total_records", 0)),
            "delta": int(cur.get("total_records", 0)) - int(prev.get("total_records", 0)),
        },
        "tracks": tracks,
        "extras": extras,
        "distributions": distributions,
    }


def compare_files(prev_sha: dict[str, str], cur_sha: dict[str, str]) -> dict[str, Any]:
    added = sorted(set(cur_sha) - set(prev_sha))
    removed = sorted(set(prev_sha) - set(cur_sha))
    changed = sorted(k for k in set(prev_sha) & set(cur_sha) if prev_sha[k] != cur_sha[k])
    unchanged = sorted(k for k in set(prev_sha) & set(cur_sha) if prev_sha[k] == cur_sha[k])
    return {
        "prev_count": len(prev_sha),
        "cur_count": len(cur_sha),
        "added": added,
        "removed": removed,
        "changed": changed,
        "unchanged": unchanged,
    }


def _row(label: str, item: dict[str, int], fmt: str = "{:,}") -> str:
    delta = item["delta"]
    sign = "+" if delta > 0 else ""
    return f"| {label} | {fmt.format(item['prev'])} | {fmt.format(item['cur'])} | {sign}{fmt.format(delta)} |"


def render_markdown(diff: dict[str, Any]) -> str:
    lines: list[str] = []
    add = lines.append
    add(f"# ko-maltu-db 릴리즈 diff — {diff['from_label']} → {diff['to_label']}")
    add("")
    add(f"- 비교 기준: `{diff['prev_source']}`")
    add(f"- 현재 데이터: `{diff['cur_source']}`")
    add("")
    add("## 1. 전체·트랙별 레코드 증감")
    add("")
    add("| 항목 | 이전 | 현재 | 증감 |")
    add("| --- | ---: | ---: | ---: |")
    add(_row("**전체 레코드**", diff["total"]))
    t = diff["tracks"]
    add(_row("Track A · rewrite (리라이트)", t["rewrite"]))
    add(_row("Track B · generative (생성형)", t["generative"]))
    add(_row("Track C · multiturn (대화)", t["multiturn"]))
    add(_row("Track C · 멀티턴 턴", t["multiturn_turns"]))
    for key, label in (
        ("long_horizon", "Track D · long_horizon (긴 호흡 대화)"),
        ("long_horizon_turns", "Track D · 긴 호흡 턴"),
        ("emotion_matrix", "Track E · emotion_matrix (감정 변주)"),
        ("adversarial", "Track F · adversarial (거친 입력 방어)"),
    ):
        if key in t:
            add(_row(label, t[key]))
    e = diff["extras"]
    add(_row("상황(group_id) 수", e["groups"]))
    add(_row("말투(style) 수", e["styles"]))
    add(_row("3트랙 데이터 파일 수", e["dataset_files"]))
    add(_row("캐릭터 시트 수", e["sheets"]))
    add("")
    add("## 2. 분포 변화 (style / tension / emotion / provenance)")
    add("")
    for key in DISTRIBUTION_KEYS:
        d = diff["distributions"][key]
        add(f"### {DISTRIBUTION_LABELS[key]}")
        add("")
        if d["changed_count"] == 0:
            add(
                f"- 변화 없음 — {d['cur_kinds']}종 모두 동일 (prev {d['prev_kinds']}종 / cur {d['cur_kinds']}종)."
            )
            add("")
            continue
        add(f"- 변경된 항목 {d['changed_count']}종 (동일 {d['unchanged_count']}종)")
        add("")
        add("| 값 | 이전 | 현재 | 증감 |")
        add("| --- | ---: | ---: | ---: |")
        for row in d["rows"]:
            if row["delta"] == 0:
                continue
            sign = "+" if row["delta"] > 0 else ""
            add(
                f"| `{row['key']}` | {row['prev']:,} | {row['cur']:,} | {sign}{row['delta']:,} |"
            )
        add("")
    add("## 3. 파일 변경 (`SHA256SUMS`)")
    add("")
    f = diff["files"]
    add(
        f"- 이전 {f['prev_count']}개 → 현재 {f['cur_count']}개 · "
        f"추가 **{len(f['added'])}** · 삭제 **{len(f['removed'])}** · 변경 **{len(f['changed'])}** · 동일 **{len(f['unchanged'])}**"
    )
    add("")
    if f["added"]:
        add("### 추가된 파일")
        add("")
        for p in f["added"]:
            add(f"- `{p}`")
        add("")
    if f["removed"]:
        add("### 삭제된 파일")
        add("")
        for p in f["removed"]:
            add(f"- `{p}`")
        add("")
    if f["changed"]:
        add("### 변경된 파일")
        add("")
        for p in f["changed"]:
            add(f"- `{p}`")
        add("")
    if not (f["added"] or f["removed"] or f["changed"]):
        add("SHA256SUMS 기준 변경된 파일이 없습니다.")
        add("")
    if diff.get("notes"):
        add("## 4. 메모")
        add("")
        for note in diff["notes"]:
            add(f"- {note}")
        add("")
    return "\n".join(lines).rstrip() + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="ko-maltu-db v1.0.0 릴리즈 diff 리포트")
    ap.add_argument("--repo-root", type=Path, default=ROOT)
    ap.add_argument("--data-dir", type=Path, default=DATA_DIR)
    ap.add_argument("--sha256", type=Path, default=DATA_DIR / "SHA256SUMS")
    ap.add_argument("--prev-ref", default=None, help="이전 git ref (예: v0.9.0)")
    ap.add_argument("--prev-data-dir", type=Path, default=None, help="이전 data 디렉터리")
    ap.add_argument("--prev-stats", type=Path, default=None, help="이전 통계 스냅샷 JSON")
    ap.add_argument("--prev-sha256", type=Path, default=None, help="이전 SHA256SUMS 파일")
    ap.add_argument("--from-label", default=None, help="이전 버전 라벨 (기본: prev-ref 또는 'previous')")
    ap.add_argument("--to-version", default="v1.0.0", help="현재 버전 라벨")
    ap.add_argument("--out", type=Path, default=None, metavar="PATH", help="Markdown 저장")
    ap.add_argument("--json", type=Path, default=None, metavar="PATH", help="diff JSON 저장")
    ap.add_argument("--save-stats", type=Path, default=None, metavar="PATH", help="현재 통계 스냅샷 JSON 저장")
    ap.add_argument("--note", action="append", default=[], help="메모로 넣을 문장(여러 번 가능)")
    args = ap.parse_args(argv)

    if not any([args.prev_ref, args.prev_data_dir, args.prev_stats, args.prev_sha256]):
        ap.error("--prev-ref / --prev-data-dir / --prev-stats / --prev-sha256 중 하나는 지정해야 합니다")

    tmp_ctx = tempfile.TemporaryDirectory()
    tmp = Path(tmp_ctx.name)
    prev_snap: dict[str, Any] | None = None
    prev_sha_text: str | None = None
    prev_source: str = ""
    prev_label: str | None = args.from_label

    if args.prev_ref:
        prev_data = extract_git_data(args.prev_ref, args.repo_root, tmp)
        prev_snap = load_snapshot_from_data_dir(prev_data, version=args.from_label or args.prev_ref)
        sha_file = prev_data / "SHA256SUMS"
        if sha_file.exists():
            prev_sha_text = sha_file.read_text(encoding="utf-8")
        prev_source = f"git ref {args.prev_ref}"
        prev_label = prev_label or args.prev_ref
    elif args.prev_data_dir:
        prev_data = args.prev_data_dir
        prev_snap = load_snapshot_from_data_dir(prev_data, version=args.from_label or "previous")
        sha_file = prev_data / "SHA256SUMS"
        if sha_file.exists():
            prev_sha_text = sha_file.read_text(encoding="utf-8")
        prev_source = str(prev_data)
        prev_label = prev_label or "previous"
    if args.prev_stats:
        prev_snap = json.loads(args.prev_stats.read_text(encoding="utf-8"))
        prev_source = str(args.prev_stats) if not prev_source else f"{prev_source} + {args.prev_stats}"
        prev_label = prev_label or str(prev_snap.get("version", "previous"))
    if args.prev_sha256:
        prev_sha_text = args.prev_sha256.read_text(encoding="utf-8")
        prev_source = str(args.prev_sha256) if not prev_source else f"{prev_source} + {args.prev_sha256}"

    cur_snap = load_snapshot_from_data_dir(args.data_dir, version=args.to_version)
    try:
        cur_source_label = str(args.data_dir.resolve().relative_to(args.repo_root.resolve()))
    except ValueError:
        cur_source_label = str(args.data_dir)
    if args.save_stats:
        args.save_stats.parent.mkdir(parents=True, exist_ok=True)
        args.save_stats.write_text(json.dumps(cur_snap, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    cur_sha_text = args.sha256.read_text(encoding="utf-8")
    cur_sha = parse_sha256sums(cur_sha_text)
    prev_sha = parse_sha256sums(prev_sha_text) if prev_sha_text is not None else {}

    file_diff = compare_files(prev_sha, cur_sha)
    if prev_snap is not None:
        stat_diff = compare_snapshots(prev_snap, cur_snap)
    else:
        stat_diff = {
            "total": {"prev": 0, "cur": cur_snap.get("total_records", 0), "delta": cur_snap.get("total_records", 0)},
            "tracks": {
                k: {"prev": 0, "cur": int(cur_snap.get("track_counts", {}).get(k, 0)), "delta": int(cur_snap.get("track_counts", {}).get(k, 0))}
                for k in (
                    "rewrite", "generative", "multiturn", "multiturn_turns",
                    "long_horizon", "long_horizon_turns", "emotion_matrix", "adversarial",
                )
            },
            "extras": {
                k: {"prev": 0, "cur": int(cur_snap.get(k2, 0)), "delta": int(cur_snap.get(k2, 0))}
                for k, k2 in (
                    ("groups", "total_groups"),
                    ("styles", "total_styles"),
                    ("dataset_files", "file_count"),
                    ("sheets", "sheet_count"),
                )
            },
            "distributions": {
                key: _delta_rows({}, cur_snap.get("distributions", {}).get(key, {}))
                for key in DISTRIBUTION_KEYS
            },
        }

    diff = {
        "from_label": prev_label or "previous",
        "to_label": args.to_version,
        "prev_source": prev_source or "(unknown)",
        "cur_source": cur_source_label,
        "total": stat_diff["total"],
        "tracks": stat_diff["tracks"],
        "extras": stat_diff["extras"],
        "distributions": stat_diff["distributions"],
        "files": file_diff,
        "notes": args.note,
    }
    md = render_markdown(diff)
    print(md, end="")
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(md, encoding="utf-8")
        print(f"\nWrote {args.out}", file=sys.stderr)
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(diff, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Wrote {args.json}", file=sys.stderr)
    tmp_ctx.cleanup()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
