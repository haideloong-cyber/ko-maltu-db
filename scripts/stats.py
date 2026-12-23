#!/usr/bin/env python3
"""ko-maltu-db 데이터 통계를 마크다운으로 출력한다.

출력 내용
- 전체 요약: 파일 수, 상황(group) 수, 말투(style) 수, 총 레코드 수
- 파일별 현황
- domain / category / channel / region 분포
- seed/ vs personas/ 스플릿별 (group_id × style) 채움률과 부족한 스타일 Top 5

사용:
    python3 scripts/stats.py                 # 마크다운을 표준출력으로
    python3 scripts/stats.py --summary       # 표준출력 + $GITHUB_STEP_SUMMARY에 append
    python3 scripts/stats.py --out stats.md  # 파일로 저장
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"

DOMAIN_LABELS_KO: dict[str, str] = {
    "greeting": "인사·안부",
    "schedule": "일정·약속",
    "request": "부탁·요청",
    "refusal": "거절·양보",
    "apology": "사과·화해",
    "gratitude": "감사·칭찬·축하",
    "comfort": "위로·공감",
    "daily": "일상·잡담",
    "inquiry": "문의·확인",
    "complaint": "불만·환불",
    "service": "서비스 이용",
    "opinion": "의견·피드백",
    "work": "직장·업무",
    "family_romance": "가족·연인",
    "social": "모임·초대·공지",
    "commerce": "거래·결제",
}


def iter_records(data_dir: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for path in sorted(data_dir.rglob("*.jsonl")):
        with path.open(encoding="utf-8") as f:
            for line_no, raw in enumerate(f, start=1):
                line = raw.strip()
                if not line:
                    continue
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError as e:
                    raise SystemExit(f"{path}:{line_no}: invalid JSON ({e})")
                rec["_file"] = str(path.relative_to(data_dir.parent))
                rec["_split"] = path.relative_to(data_dir).parts[0]
                records.append(rec)
    return records


def compute_stats(records: list[dict[str, Any]]) -> dict[str, Any]:
    files = sorted({r["_file"] for r in records})
    groups = sorted({r["group_id"] for r in records})
    styles = sorted({r["style"] for r in records})

    file_counts: Counter[str] = Counter(r["_file"] for r in records)
    file_groups: dict[str, set[str]] = defaultdict(set)
    file_styles: dict[str, set[str]] = defaultdict(set)
    for r in records:
        file_groups[r["_file"]].add(r["group_id"])
        file_styles[r["_file"]].add(r["style"])

    by_domain: Counter[str] = Counter(r["domain"] for r in records)
    by_category: Counter[str] = Counter(r["category"] for r in records)
    by_channel: Counter[str] = Counter(r["channel"] for r in records)
    by_region: Counter[str] = Counter(r.get("region", "(미기재)") for r in records)
    by_style: Counter[str] = Counter(r["style"] for r in records)

    # domain -> category 분포
    domain_categories: dict[str, Counter[str]] = defaultdict(Counter)
    for r in records:
        domain_categories[r["domain"]][r["category"]] += 1

    # 스플릿별(group_id × style) 채움률
    splits: dict[str, dict[str, Any]] = {}
    split_names = sorted({r["_split"] for r in records})
    for split in split_names:
        sub = [r for r in records if r["_split"] == split]
        s_groups = sorted({r["group_id"] for r in sub})
        s_styles = sorted({r["style"] for r in sub})
        pairs = {(r["group_id"], r["style"]) for r in sub}
        slots = len(s_groups) * len(s_styles)
        fill_rate = (len(pairs) / slots * 100.0) if slots else 0.0

        style_group_counts: Counter[str] = Counter()
        for gid, st in pairs:
            style_group_counts[st] += 1
        # 부족한 스타일 = 그룹 커버리지가 낮은 순(동률이면 레코드 수가 적은 순, 이름 순)
        style_rows = []
        for st in s_styles:
            covered = style_group_counts[st]
            style_rows.append(
                {
                    "style": st,
                    "groups_covered": covered,
                    "groups_total": len(s_groups),
                    "coverage_pct": covered / len(s_groups) * 100.0 if s_groups else 0.0,
                    "records": by_style_in_split(sub, st),
                }
            )
        style_rows.sort(key=lambda x: (x["coverage_pct"], x["records"], x["style"]))
        splits[split] = {
            "groups": len(s_groups),
            "styles": len(s_styles),
            "records": len(sub),
            "pairs": len(pairs),
            "slots": slots,
            "fill_rate": fill_rate,
            "least_covered": style_rows[:5],
            "all_fully_covered": all(x["coverage_pct"] == 100.0 for x in style_rows),
        }

    return {
        "files": files,
        "file_counts": file_counts,
        "file_groups": file_groups,
        "file_styles": file_styles,
        "total_records": len(records),
        "total_groups": len(groups),
        "total_styles": len(styles),
        "by_domain": by_domain,
        "by_category": by_category,
        "by_channel": by_channel,
        "by_region": by_region,
        "by_style": by_style,
        "domain_categories": domain_categories,
        "splits": splits,
    }


def by_style_in_split(sub: list[dict[str, Any]], style: str) -> int:
    return sum(1 for r in sub if r["style"] == style)


def render_markdown(stats: dict[str, Any]) -> str:
    lines: list[str] = []
    add = lines.append

    add("# ko-maltu-db 통계")
    add("")
    add("## 전체 요약")
    add("")
    add("| 항목 | 값 |")
    add("| --- | ---: |")
    add(f"| JSONL 파일 수 | {len(stats['files'])} |")
    add(f"| 상황(group_id) 수 | {stats['total_groups']} |")
    add(f"| 말투(style) 수 | {stats['total_styles']} |")
    add(f"| 총 레코드 수 | {stats['total_records']:,} |")
    add("")

    add("### 파일별 현황")
    add("")
    add("| 파일 | 상황 | 말투 | 레코드 |")
    add("| --- | ---: | ---: | ---: |")
    for file in stats["files"]:
        add(
            f"| `{file}` | {len(stats['file_groups'][file])} | "
            f"{len(stats['file_styles'][file])} | {stats['file_counts'][file]:,} |"
        )
    add("")

    add("## domain 분포")
    add("")
    add("| domain | 설명 | 레코드 | 비율 |")
    add("| --- | --- | ---: | ---: |")
    total = stats["total_records"] or 1
    for domain, count in stats["by_domain"].most_common():
        label = DOMAIN_LABELS_KO.get(domain, "")
        add(f"| `{domain}` | {label} | {count:,} | {count / total * 100:.1f}% |")
    add("")

    add("## category 분포")
    add("")
    add("| category | domain | 레코드 |")
    add("| --- | --- | ---: |")
    cat_domain: dict[str, set[str]] = defaultdict(set)
    for domain, counter in stats["domain_categories"].items():
        for cat in counter:
            cat_domain[cat].add(domain)
    for cat, count in sorted(stats["by_category"].items(), key=lambda kv: (-kv[1], kv[0])):
        domains = ", ".join(f"`{d}`" for d in sorted(cat_domain[cat]))
        add(f"| {cat} | {domains} | {count:,} |")
    add("")

    add("## channel 분포")
    add("")
    add("| channel | 레코드 | 비율 |")
    add("| --- | ---: | ---: |")
    for channel, count in stats["by_channel"].most_common():
        add(f"| `{channel}` | {count:,} | {count / total * 100:.1f}% |")
    add("")

    add("## region 분포")
    add("")
    add("| region | 레코드 | 비율 |")
    add("| --- | ---: | ---: |")
    for region, count in stats["by_region"].most_common():
        label = f"`{region}`" if region != "(미기재)" else region
        add(f"| {label} | {count:,} | {count / total * 100:.1f}% |")
    add("")

    add("## 말투(style) 분포")
    add("")
    add("| style | 레코드 |")
    add("| --- | ---: |")
    for style, count in stats["by_style"].most_common():
        add(f"| `{style}` | {count:,} |")
    add("")

    add("## 스플릿별 (group_id × style) 채움률")
    add("")
    add("| 스플릿 | 상황 | 말투 | 채워진 칸 | 전체 칸 | 채움률 | 레코드 |")
    add("| --- | ---: | ---: | ---: | ---: | ---: | ---: |")
    for split, s in stats["splits"].items():
        add(
            f"| `{split}/` | {s['groups']} | {s['styles']} | {s['pairs']:,} | "
            f"{s['slots']:,} | {s['fill_rate']:.1f}% | {s['records']:,} |"
        )
    add("")
    add("채움률 = 실제 존재하는 `(group_id, style)` 조합 ÷ (스플릿의 상황 수 × 스플릿에 등장하는 말투 수).")
    add("")

    add("### 부족한 스타일 Top 5")
    add("")
    for split, s in stats["splits"].items():
        add(f"#### `{split}/`")
        add("")
        if s["all_fully_covered"]:
            add(f"모든 말투가 {s['groups']}개 상황에 100% 채워져 있습니다.")
            add("")
            continue
        add("| style | 커버한 상황 | 상황 대비 커버율 | 레코드 |")
        add("| --- | ---: | ---: | ---: |")
        for row in s["least_covered"]:
            add(
                f"| `{row['style']}` | {row['groups_covered']}/{row['groups_total']} | "
                f"{row['coverage_pct']:.1f}% | {row['records']:,} |"
            )
        add("")

    return "\n".join(lines).rstrip() + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="ko-maltu-db 데이터 통계 마크다운 출력")
    ap.add_argument("--summary", action="store_true", help="$GITHUB_STEP_SUMMARY에 마크다운 append")
    ap.add_argument("--out", type=Path, help="마크다운을 지정 파일로 저장")
    ap.add_argument("--data-dir", type=Path, default=DATA_DIR, help="데이터 디렉터리 (기본: data/)")
    args = ap.parse_args(argv)

    records = iter_records(args.data_dir)
    if not records:
        print(f"No .jsonl files found under {args.data_dir}", file=sys.stderr)
        return 1
    md = render_markdown(compute_stats(records))

    if args.out:
        args.out.write_text(md, encoding="utf-8")
        print(f"Wrote {args.out}", file=sys.stderr)
    else:
        print(md, end="")

    if args.summary:
        summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
        if summary_path:
            with open(summary_path, "a", encoding="utf-8") as f:
                f.write(md)
                f.write("\n")
        else:
            print("WARNING: --summary was given but GITHUB_STEP_SUMMARY is not set", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
