"""CLI entry point for ko-maltu (`ko-maltu` / `python -m ko_maltu`)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from . import (
    __version__,
    data_dir,
    get_prompt_bundle,
    get_sheet,
    get_stats,
    list_styles,
    render_sheet_text,
)


def _print_json(data: Any) -> None:
    print(json.dumps(data, ensure_ascii=False, indent=2))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ko-maltu",
        description="ko-maltu-db zero-dependency lookup CLI (sheet / prompt / stats)",
    )
    parser.add_argument("--version", action="version", version=f"ko-maltu {__version__}")
    parser.add_argument(
        "--data-dir", type=Path, default=None, help="ko-maltu-db data/ directory (default: repo data/)"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_styles = sub.add_parser("list-styles", help="list all 36 styles and their character sheets")
    p_styles.add_argument("--json", action="store_true", help="emit JSON")

    p_sheet = sub.add_parser("sheet", help="show a character sheet by sheet_id or style")
    p_sheet.add_argument("target", help="sheet_id (cs001) or style (casual_friend)")
    p_sheet.add_argument("--json", action="store_true", help="emit JSON")

    p_prompt = sub.add_parser("prompt", help="build a ready-to-paste prompt bundle")
    p_prompt.add_argument("target", help="sheet_id (cs001) or style (casual_friend)")
    p_prompt.add_argument("--emotion", default=None, help="calm|urgent|cynical|angry|playful or Korean label")
    p_prompt.add_argument("--k", type=int, default=3, help="number of few-shot examples (default: 3)")
    p_prompt.add_argument("--json", action="store_true", help="emit JSON bundle instead of prompt text")

    p_stats = sub.add_parser("stats", help="dataset summary counts")
    p_stats.add_argument("--json", action="store_true", help="emit JSON")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    root = args.data_dir if args.data_dir is not None else data_dir()

    try:
        if args.command == "list-styles":
            rows = list_styles(data_dir_path=root)
            if args.json:
                _print_json({"styles": rows, "count": len(rows)})
            else:
                print(f"{'style':<24} {'sheets':>6}  sheet_ids")
                for row in rows:
                    print(f"{row['style']:<24} {row['sheet_count']:>6}  {', '.join(row['sheet_ids'])}")
            return 0

        if args.command == "sheet":
            sheet = get_sheet(args.target, data_dir_path=root)
            if args.json:
                _print_json(sheet)
            else:
                print(render_sheet_text(sheet))
            return 0

        if args.command == "prompt":
            bundle = get_prompt_bundle(
                args.target, emotion=args.emotion, k=args.k, data_dir_path=root
            )
            if args.json:
                _print_json(bundle)
            else:
                print(bundle["system_prompt"])
            return 0

        if args.command == "stats":
            stats = get_stats(data_dir_path=root)
            if args.json:
                _print_json(stats)
            else:
                print(f"ko-maltu-db v{__version__} — {stats['total_records']:,} records across {stats['files']} files")
                for track, count in stats["track_counts"].items():
                    print(f"  {track:<16} {count:>6,}")
                print(f"  styles: {stats['styles']} · sheets: {stats['sheets']}")
                print(
                    f"  multiturn turns: {stats['multiturn_turns']:,} · "
                    f"long_horizon turns: {stats['long_horizon_turns']:,}"
                )
            return 0
    except (KeyError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
