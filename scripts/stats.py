#!/usr/bin/env python3
"""ko-maltu-db 3트랙 데이터 통계를 마크다운으로 출력한다.

트랙
- `rewrite`    : 트랙 A 리라이트(`data/seed/`, `data/personas/`)
- `generative` : 트랙 B 순수 생성형(`data/generative/`)
- `multiturn`  : 트랙 C 멀티턴 대화(`data/multiturn/`)

출력 내용
- 전체 요약: 3트랙 건수(리라이트·생성형·멀티턴 대화/턴), 파일 수, 말투·도메인 수
- 트랙별 현황과 분포(domain/category/channel/region/style)
- `tension` 분포(생성형 레코드, 멀티턴 턴)와 `style_shift` 비율
- 리라이트 트랙의 스플릿별 (group_id × style) 채움률과 부족한 스타일 Top 5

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

TRACKS = (
    "rewrite",
    "generative",
    "multiturn",
    "long_horizon",
    "emotion_matrix",
    "adversarial",
)
TENSION_ORDER = ("low", "mid", "high", "explosive")
LONG_HORIZON_FILE_PREFIX = "long_horizon"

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


def split_track(split: str) -> str:
    if split in ("seed", "personas"):
        return "rewrite"
    if split == "generative":
        return "generative"
    if split == "multiturn":
        return "multiturn"
    return "rewrite"


def iter_records(data_dir: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for path in sorted(data_dir.rglob("*.jsonl")):
        rel_parts = path.resolve().relative_to(data_dir.resolve()).parts
        if rel_parts and rel_parts[0] in ("sheets", "human_regression"):
            # v0.7.0 캐릭터 시트·v1.2.0 human 회귀 폴더는 3트랙 데이터 통계 대상이 아니다.
            continue
        split = rel_parts[0] if rel_parts else ""
        if split == "multiturn" and path.name.startswith(LONG_HORIZON_FILE_PREFIX):
            track = "long_horizon"
        elif split in ("emotion_matrix", "adversarial"):
            track = split
        else:
            track = split_track(split)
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
                rec["_split"] = split
                rec["_track"] = track
                records.append(rec)
    return records


def compute_stats(records: list[dict[str, Any]]) -> dict[str, Any]:
    rewrite = [r for r in records if r["_track"] == "rewrite"]
    generative = [r for r in records if r["_track"] == "generative"]
    multiturn = [r for r in records if r["_track"] == "multiturn"]
    long_horizon = [r for r in records if r["_track"] == "long_horizon"]
    emotion_matrix = [r for r in records if r["_track"] == "emotion_matrix"]
    adversarial = [r for r in records if r["_track"] == "adversarial"]

    files = sorted({r["_file"] for r in records})
    groups = sorted({r["group_id"] for r in rewrite})
    styles = sorted(
        {r["style"] for r in rewrite if "style" in r}
        | {a["style"] for r in multiturn for a in r.get("turns", []) if "style" in a}
        | {r["style"] for r in long_horizon + emotion_matrix + adversarial if "style" in r}
    )

    file_counts: Counter[str] = Counter(r["_file"] for r in records)
    file_groups: dict[str, set[str]] = defaultdict(set)
    file_styles: dict[str, set[str]] = defaultdict(set)
    file_track: dict[str, str] = {}
    for r in records:
        file_track[r["_file"]] = r["_track"]
        if r["_track"] == "rewrite":
            file_groups[r["_file"]].add(r["group_id"])
            file_styles[r["_file"]].add(r["style"])
        elif r["_track"] == "generative":
            file_styles[r["_file"]].add(r["style"])
        elif r["_track"] == "multiturn":
            for a in r.get("turns", []):
                file_styles[r["_file"]].add(a["style"])
        else:
            if isinstance(r.get("style"), str):
                file_styles[r["_file"]].add(r["style"])
            for a in r.get("turns", []):
                if isinstance(a, dict) and isinstance(a.get("style"), str):
                    file_styles[r["_file"]].add(a["style"])

    # 리라이트 트랙 분포
    by_domain: Counter[str] = Counter(r["domain"] for r in rewrite)
    by_category: Counter[str] = Counter(r["category"] for r in rewrite)
    by_channel: Counter[str] = Counter(r["channel"] for r in rewrite)
    by_region: Counter[str] = Counter(r.get("region", "(미기재)") for r in rewrite)
    by_style: Counter[str] = Counter(r["style"] for r in rewrite)

    domain_categories: dict[str, Counter[str]] = defaultdict(Counter)
    for r in rewrite:
        domain_categories[r["domain"]][r["category"]] += 1

    # 스플릿별(group_id × style) 채움률 (리라이트 트랙만)
    splits: dict[str, dict[str, Any]] = {}
    split_names = sorted({r["_split"] for r in rewrite})
    for split in split_names:
        sub = [r for r in rewrite if r["_split"] == split]
        s_groups = sorted({r["group_id"] for r in sub})
        s_styles = sorted({r["style"] for r in sub})
        pairs = {(r["group_id"], r["style"]) for r in sub}
        slots = len(s_groups) * len(s_styles)
        fill_rate = (len(pairs) / slots * 100.0) if slots else 0.0

        style_group_counts: Counter[str] = Counter()
        for gid, st in pairs:
            style_group_counts[st] += 1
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

    # 생성형 트랙 분포
    gen_by_domain: Counter[str] = Counter(r["domain"] for r in generative)
    gen_by_category: Counter[str] = Counter(r["category"] for r in generative)
    gen_by_channel: Counter[str] = Counter(r["channel"] for r in generative)
    gen_by_style: Counter[str] = Counter(r["style"] for r in generative)
    gen_by_tension: Counter[str] = Counter(r.get("tension", "(미기재)") for r in generative)
    gen_by_region: Counter[str] = Counter(r.get("region", "(미기재)") for r in generative)
    gen_features: Counter[str] = Counter(
        f for r in generative for f in r.get("features", []) if isinstance(f, str)
    )

    # 멀티턴 트랙 분포
    mt_turns = [a for r in multiturn for a in r.get("turns", []) if isinstance(a, dict)]
    mt_turns_per_conv: Counter[int] = Counter(len(r.get("turns", [])) for r in multiturn)
    mt_speakers: Counter[str] = Counter(a.get("speaker", "?") for a in mt_turns)
    mt_by_style: Counter[str] = Counter(a.get("style", "") for a in mt_turns)
    mt_by_tension: Counter[str] = Counter(a.get("tension", "(미기재)") for a in mt_turns)
    mt_by_domain: Counter[str] = Counter(r["domain"] for r in multiturn)
    mt_by_channel: Counter[str] = Counter(r["channel"] for r in multiturn)
    mt_style_shift_true = sum(1 for r in multiturn if r.get("style_shift") is True)
    mt_style_shift_ratio = (
        mt_style_shift_true / len(multiturn) * 100.0 if multiturn else 0.0
    )
    mt_transitions: Counter[str] = Counter(
        "→".join(
            a.get("tension", "?") for a in r.get("turns", []) if isinstance(a, dict)
        )
        for r in multiturn
    )

    # v1.1.0 긴 호흡 시나리오(트랙 D) 분포
    lh_turns = [a for r in long_horizon for a in r.get("turns", []) if isinstance(a, dict)]
    lh_turns_per_conv: Counter[int] = Counter(len(r.get("turns", [])) for r in long_horizon)
    lh_by_tension: Counter[str] = Counter(a.get("tension", "(미기재)") for a in lh_turns)
    lh_by_style: Counter[str] = Counter(a.get("style", "") for a in lh_turns)
    lh_affection_arcs = [
        [a.get("affection") for a in r.get("turns", []) if isinstance(a, dict)]
        for r in long_horizon
    ]
    lh_start_end = Counter(
        (arc[0], arc[-1]) for arc in lh_affection_arcs if arc and isinstance(arc[0], int) and isinstance(arc[-1], int)
    )

    # v1.1.0 감정 변주 매트릭스(트랙 E) 분포
    em_by_emotion: Counter[str] = Counter(r.get("emotion", "(미기재)") for r in emotion_matrix)
    em_by_style: Counter[str] = Counter(r.get("style", "") for r in emotion_matrix)
    em_by_intent: Counter[str] = Counter(r.get("intent_code", "") for r in emotion_matrix)
    em_groups = sorted({r["group_id"] for r in emotion_matrix if isinstance(r.get("group_id"), str)})

    # v1.1.0 거친 입력 방어(트랙 F) 분포
    adv_by_attack: Counter[str] = Counter(r.get("attack_type", "(미기재)") for r in adversarial)
    adv_by_style: Counter[str] = Counter(r.get("style", "") for r in adversarial)
    adv_by_strategy: Counter[str] = Counter(r.get("defense_strategy", "(미기재)") for r in adversarial)

    # v1.0.0 provenance 분포 (전체·트랙별)
    by_provenance: Counter[str] = Counter(r.get("provenance", "(미기재)") for r in records)
    provenance_by_track: dict[str, Counter[str]] = {
        track: Counter(r.get("provenance", "(미기재)") for r in records if r["_track"] == track)
        for track in TRACKS
    }

    # emotion 분포 (트랙별·턴 포함)
    rewrite_by_emotion: Counter[str] = Counter(
        r.get("emotion", "(미기재)") for r in rewrite if isinstance(r.get("emotion"), str)
    )
    gen_by_emotion: Counter[str] = Counter(
        r.get("emotion", "(미기재)") for r in generative if isinstance(r.get("emotion"), str)
    )
    mt_by_emotion: Counter[str] = Counter(
        a.get("emotion", "(미기재)") for a in mt_turns if isinstance(a.get("emotion"), str)
    )

    # 릴리즈 diff용 통합 분포 (스타일: 레코드+턴, 긴장도: 생성형+멀티턴+긴 호흡 턴, 감정: 레코드+턴)
    style_all: Counter[str] = Counter()
    for r in rewrite + generative + emotion_matrix + adversarial:
        if isinstance(r.get("style"), str):
            style_all[r["style"]] += 1
    for a in mt_turns + lh_turns:
        if isinstance(a.get("style"), str):
            style_all[a["style"]] += 1
    tension_all: Counter[str] = (
        Counter(gen_by_tension) + Counter(mt_by_tension) + Counter(lh_by_tension)
    )
    lh_turn_emotions: Counter[str] = Counter(
        a.get("emotion", "(미기재)") for a in lh_turns if isinstance(a.get("emotion"), str)
    )
    emotion_all: Counter[str] = (
        Counter(rewrite_by_emotion)
        + Counter(gen_by_emotion)
        + Counter(mt_by_emotion)
        + Counter(em_by_emotion)
        + Counter(lh_turn_emotions)
    )
    channel_all: Counter[str] = Counter(
        r.get("channel", "(미기재)") for r in records if isinstance(r.get("channel"), str)
    )

    return {
        "files": files,
        "file_counts": file_counts,
        "file_groups": file_groups,
        "file_styles": file_styles,
        "file_track": file_track,
        "total_records": len(records),
        "total_groups": len(groups),
        "total_styles": len(styles),
        "track_counts": {
            "rewrite": len(rewrite),
            "generative": len(generative),
            "multiturn": len(multiturn),
            "multiturn_turns": len(mt_turns),
            "long_horizon": len(long_horizon),
            "long_horizon_turns": len(lh_turns),
            "emotion_matrix": len(emotion_matrix),
            "adversarial": len(adversarial),
        },
        "by_domain": by_domain,
        "by_category": by_category,
        "by_channel": by_channel,
        "by_region": by_region,
        "by_style": by_style,
        "domain_categories": domain_categories,
        "splits": splits,
        "gen_by_domain": gen_by_domain,
        "gen_by_category": gen_by_category,
        "gen_by_channel": gen_by_channel,
        "gen_by_style": gen_by_style,
        "gen_by_tension": gen_by_tension,
        "gen_by_region": gen_by_region,
        "gen_features": gen_features,
        "mt_turns_per_conv": mt_turns_per_conv,
        "mt_speakers": mt_speakers,
        "mt_by_style": mt_by_style,
        "mt_by_tension": mt_by_tension,
        "mt_by_domain": mt_by_domain,
        "mt_by_channel": mt_by_channel,
        "mt_style_shift_true": mt_style_shift_true,
        "mt_style_shift_ratio": mt_style_shift_ratio,
        "mt_transitions": mt_transitions,
        "lh_turns_per_conv": lh_turns_per_conv,
        "lh_by_tension": lh_by_tension,
        "lh_by_style": lh_by_style,
        "lh_start_end": lh_start_end,
        "em_by_emotion": em_by_emotion,
        "em_by_style": em_by_style,
        "em_by_intent": em_by_intent,
        "em_groups": em_groups,
        "adv_by_attack": adv_by_attack,
        "adv_by_style": adv_by_style,
        "adv_by_strategy": adv_by_strategy,
        "by_provenance": by_provenance,
        "provenance_by_track": provenance_by_track,
        "rewrite_by_emotion": rewrite_by_emotion,
        "gen_by_emotion": gen_by_emotion,
        "mt_by_emotion": mt_by_emotion,
        "style_all": style_all,
        "tension_all": tension_all,
        "emotion_all": emotion_all,
        "channel_all": channel_all,
    }


def build_snapshot(stats: dict[str, Any], version: str = "v1.0.0") -> dict[str, Any]:
    """릴리즈 diff(--prev-stats)용 JSON 스냅샷을 만든다."""
    tc = stats["track_counts"]
    return {
        "version": version,
        "total_records": stats["total_records"],
        "track_counts": {
            "rewrite": tc["rewrite"],
            "generative": tc["generative"],
            "multiturn": tc["multiturn"],
            "multiturn_turns": tc["multiturn_turns"],
            "long_horizon": tc.get("long_horizon", 0),
            "long_horizon_turns": tc.get("long_horizon_turns", 0),
            "emotion_matrix": tc.get("emotion_matrix", 0),
            "adversarial": tc.get("adversarial", 0),
        },
        "total_groups": stats["total_groups"],
        "total_styles": stats["total_styles"],
        "file_count": len(stats["files"]),
        "distributions": {
            "style": dict(sorted(stats["style_all"].items())),
            "tension": dict(sorted(stats["tension_all"].items())),
            "emotion": dict(sorted(stats["emotion_all"].items())),
            "provenance": dict(sorted(stats["by_provenance"].items())),
            "provenance_by_track": {
                track: dict(sorted(counter.items()))
                for track, counter in stats["provenance_by_track"].items()
            },
            "channel": dict(sorted(stats["channel_all"].items())),
        },
    }


def by_style_in_split(sub: list[dict[str, Any]], style: str) -> int:
    return sum(1 for r in sub if r["style"] == style)


def _pct(count: int, total: int) -> str:
    return f"{count / total * 100:.1f}%" if total else "0.0%"


def render_markdown(stats: dict[str, Any]) -> str:
    lines: list[str] = []
    add = lines.append
    tc = stats["track_counts"]
    mt_turns = tc["multiturn_turns"]

    add("# ko-maltu-db 통계")
    add("")
    add("## 전체 요약 (3트랙)")
    add("")
    add("| 트랙 | 내용 | 건수 |")
    add("| --- | --- | ---: |")
    add(f"| A · `rewrite` | 리라이트(병렬) 레코드 | {tc['rewrite']:,}건 |")
    add(f"| B · `generative` | 순수 생성형 레코드 | {tc['generative']:,}건 |")
    add(f"| C · `multiturn` | 멀티턴 대화 | {tc['multiturn']:,}대화 / {mt_turns:,}턴 |")
    add(f"| D · `long_horizon` | 긴 호흡 8~12턴 시나리오 | {tc.get('long_horizon', 0):,}대화 / {tc.get('long_horizon_turns', 0):,}턴 |")
    add(f"| E · `emotion_matrix` | 감정 변주 매트릭스 | {tc.get('emotion_matrix', 0):,}건 |")
    add(f"| F · `adversarial` | 거친 입력 방어 | {tc.get('adversarial', 0):,}건 |")
    total_all = (
        tc['rewrite'] + tc['generative'] + tc['multiturn']
        + tc.get('long_horizon', 0) + tc.get('emotion_matrix', 0) + tc.get('adversarial', 0)
    )
    add(f"| **합계** | JSONL 파일 {len(stats['files'])}개 | **{total_all:,}건** |")
    add("")
    add("| 항목 | 값 |")
    add("| --- | ---: |")
    add(f"| 상황(group_id) 수 (리라이트) | {stats['total_groups']} |")
    add(f"| 말투(style) 수 | {stats['total_styles']} |")
    add(f"| 멀티턴 `style_shift` 비율 | {stats['mt_style_shift_true']}/{tc['multiturn']} ({stats['mt_style_shift_ratio']:.1f}%) |")
    add("")

    add("### 출처(provenance) 분포 (v1.0.0 ~ v1.1.0)")
    add("")
    add("| provenance | 전체 | rewrite | generative | multiturn | long_horizon | emotion_matrix | adversarial | 비율 |")
    add("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    prov_total = stats["total_records"] or 1
    for prov, count in stats["by_provenance"].most_common():
        add(
            f"| `{prov}` | {count:,} | {stats['provenance_by_track']['rewrite'].get(prov, 0):,} | "
            f"{stats['provenance_by_track']['generative'].get(prov, 0):,} | "
            f"{stats['provenance_by_track']['multiturn'].get(prov, 0):,} | "
            f"{stats['provenance_by_track'].get('long_horizon', {}).get(prov, 0):,} | "
            f"{stats['provenance_by_track'].get('emotion_matrix', {}).get(prov, 0):,} | "
            f"{stats['provenance_by_track'].get('adversarial', {}).get(prov, 0):,} | {_pct(count, prov_total)} |"
        )
    add("")

    add("### 파일별 현황")
    add("")
    add("| 파일 | 트랙 | 상황 | 말투 | 건수/턴 |")
    add("| --- | --- | ---: | ---: | ---: |")
    for file in stats["files"]:
        track = stats["file_track"][file]
        groups = len(stats["file_groups"][file]) if track == "rewrite" else "—"
        add(
            f"| `{file}` | `{track}` | {groups} | "
            f"{len(stats['file_styles'][file])} | {stats['file_counts'][file]:,} |"
        )
    add("")

    add("## tension 분포")
    add("")
    add("| tension | 생성형 레코드 | 멀티턴 턴 | 긴 호흡 턴 |")
    add("| --- | ---: | ---: | ---: |")
    for tension in TENSION_ORDER:
        add(
            f"| `{tension}` | {stats['gen_by_tension'].get(tension, 0):,} | "
            f"{stats['mt_by_tension'].get(tension, 0):,} | "
            f"{stats.get('lh_by_tension', {}).get(tension, 0):,} |"
        )
    add("")
    add("### 멀티턴 긴장 전이 패턴 (상위 10)")
    add("")
    add("| 전이 | 대화 수 |")
    add("| --- | ---: |")
    for pattern, count in stats["mt_transitions"].most_common(10):
        add(f"| `{pattern}` | {count} |")
    add("")
    add("| 대화당 턴 수 | 대화 수 |")
    add("| ---: | ---: |")
    for n in sorted(stats["mt_turns_per_conv"]):
        add(f"| {n}턴 | {stats['mt_turns_per_conv'][n]} |")
    add("")
    add(f"- 멀티턴 `style_shift: true` 비율: **{stats['mt_style_shift_ratio']:.1f}%** "
        f"({stats['mt_style_shift_true']}/{tc['multiturn']})")
    add(f"- 멀티턴 발화자 분포: " + ", ".join(
        f"`{sp}` {cnt}" for sp, cnt in sorted(stats["mt_speakers"].items())
    ))
    add("")

    add("## emotion 분포 (상위 20)")
    add("")
    add("| emotion | rewrite | generative | 멀티턴 턴 | 합계 |")
    add("| --- | ---: | ---: | ---: | ---: |")
    rw_emo = stats.get("rewrite_by_emotion", Counter())
    gn_emo = stats.get("gen_by_emotion", Counter())
    mt_emo = stats.get("mt_by_emotion", Counter())
    for emotion, total_cnt in stats.get("emotion_all", Counter()).most_common(20):
        add(f"| {emotion} | {rw_emo.get(emotion, 0):,} | {gn_emo.get(emotion, 0):,} | {mt_emo.get(emotion, 0):,} | {total_cnt:,} |")
    add("")

    add("## 트랙 A · 리라이트 분포")
    add("")
    add("### domain 분포")
    add("")
    add("| domain | 설명 | 레코드 | 비율 |")
    add("| --- | --- | ---: | ---: |")
    total = stats["total_records"] or 1
    rw_total = tc["rewrite"] or 1
    for domain, count in stats["by_domain"].most_common():
        label = DOMAIN_LABELS_KO.get(domain, "")
        add(f"| `{domain}` | {label} | {count:,} | {_pct(count, rw_total)} |")
    add("")

    add("### category 분포")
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

    add("### channel 분포")
    add("")
    add("| channel | 레코드 | 비율 |")
    add("| --- | ---: | ---: |")
    for channel, count in stats["by_channel"].most_common():
        add(f"| `{channel}` | {count:,} | {_pct(count, rw_total)} |")
    add("")

    add("### region 분포")
    add("")
    add("| region | 레코드 | 비율 |")
    add("| --- | ---: | ---: |")
    for region, count in stats["by_region"].most_common():
        label = f"`{region}`" if region != "(미기재)" else region
        add(f"| {label} | {count:,} | {_pct(count, rw_total)} |")
    add("")

    add("### 말투(style) 분포")
    add("")
    add("| style | 레코드 |")
    add("| --- | ---: |")
    for style, count in stats["by_style"].most_common():
        add(f"| `{style}` | {count:,} |")
    add("")

    add("### 스플릿별 (group_id × style) 채움률")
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

    add("## 트랙 B · 생성형 분포")
    add("")
    add("| domain | 레코드 | | channel | 레코드 |")
    add("| --- | ---: | --- | --- | ---: |")
    g_dom = stats["gen_by_domain"].most_common()
    g_ch = stats["gen_by_channel"].most_common()
    for i in range(max(len(g_dom), len(g_ch))):
        left = f"`{g_dom[i][0]}` | {g_dom[i][1]}" if i < len(g_dom) else " | "
        right = f"`{g_ch[i][0]}` | {g_ch[i][1]}" if i < len(g_ch) else " | "
        add(f"| {left} | {right} |")
    add("")
    add("| style | 레코드 |")
    add("| --- | ---: |")
    for style, count in stats["gen_by_style"].most_common():
        add(f"| `{style}` | {count:,} |")
    add("")
    add("| region | 레코드 |")
    add("| --- | ---: |")
    for region, count in stats["gen_by_region"].most_common():
        label = f"`{region}`" if region != "(미기재)" else region
        add(f"| {label} | {count:,} |")
    add("")
    add("| features (상위 10) | 레코드 |")
    add("| --- | ---: |")
    for feat, count in stats["gen_features"].most_common(10):
        add(f"| {feat} | {count:,} |")
    add("")

    add("## 트랙 C · 멀티턴 분포")
    add("")
    add("| domain | 대화 수 | | channel | 대화 수 |")
    add("| --- | ---: | --- | --- | ---: |")
    m_dom = stats["mt_by_domain"].most_common()
    m_ch = stats["mt_by_channel"].most_common()
    for i in range(max(len(m_dom), len(m_ch))):
        left = f"`{m_dom[i][0]}` | {m_dom[i][1]}" if i < len(m_dom) else " | "
        right = f"`{m_ch[i][0]}` | {m_ch[i][1]}" if i < len(m_ch) else " | "
        add(f"| {left} | {right} |")
    add("")
    add("| 턴 style | 턴 수 |")
    add("| --- | ---: |")
    for style, count in stats["mt_by_style"].most_common():
        add(f"| `{style}` | {count:,} |")
    add("")

    add("## v1.1.0 신규 트랙")
    add("")
    add("### 트랙 D · 긴 호흡 8~12턴 시나리오 (`long_horizon`)")
    add("")
    add(f"- 대화 {tc.get('long_horizon', 0):,}개 · 턴 {tc.get('long_horizon_turns', 0):,}개")
    add("")
    add("| 대화당 턴 수 | 대화 수 |")
    add("| ---: | ---: |")
    for n in sorted(stats.get("lh_turns_per_conv", {})):
        add(f"| {n}턴 | {stats['lh_turns_per_conv'][n]} |")
    add("")
    add("| 턴 tension | 턴 수 |")
    add("| --- | ---: |")
    for tension in TENSION_ORDER:
        add(f"| `{tension}` | {stats.get('lh_by_tension', {}).get(tension, 0):,} |")
    add("")
    if stats.get("lh_start_end"):
        add("- 호감도 시작→끝 분포(상위 8): " + ", ".join(
            f"`{a}→{b}` {c}" for (a, b), c in stats["lh_start_end"].most_common(8)
        ))
        add("")

    add("### 트랙 E · 감정 변주 매트릭스 (`emotion_matrix`)")
    add("")
    add(f"- 레코드 {tc.get('emotion_matrix', 0):,}건 · (style, intent) 그룹 {len(stats.get('em_groups', []))}개 × 5감정")
    add("")
    add("| emotion | 레코드 |")
    add("| --- | ---: |")
    for emo, count in stats.get("em_by_emotion", Counter()).most_common():
        add(f"| `{emo}` | {count:,} |")
    add("")
    add("| intent_code | 레코드 |")
    add("| --- | ---: |")
    for code, count in stats.get("em_by_intent", Counter()).most_common():
        add(f"| `{code}` | {count:,} |")
    add("")

    add("### 트랙 F · 거친 입력 방어 스트레스 테스트 (`adversarial`)")
    add("")
    add(f"- 레코드 {tc.get('adversarial', 0):,}건")
    add("")
    add("| attack_type | 레코드 |")
    add("| --- | ---: |")
    for attack, count in stats.get("adv_by_attack", Counter()).most_common():
        add(f"| `{attack}` | {count:,} |")
    add("")
    add("| defense_strategy (상위 10) | 레코드 |")
    add("| --- | ---: |")
    for strategy, count in stats.get("adv_by_strategy", Counter()).most_common(10):
        add(f"| {strategy} | {count:,} |")
    add("")

    return "\n".join(lines).rstrip() + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="ko-maltu-db 3트랙 데이터 통계 마크다운 출력")
    ap.add_argument("--summary", action="store_true", help="$GITHUB_STEP_SUMMARY에 마크다운 append")
    ap.add_argument("--out", type=Path, help="마크다운을 지정 파일로 저장")
    ap.add_argument("--json", type=Path, metavar="PATH", help="릴리즈 diff용 통계 JSON 스냅샷 저장")
    ap.add_argument("--version", default="v1.0.0", help="--json 스냅샷에 기록할 버전 라벨")
    ap.add_argument("--data-dir", type=Path, default=DATA_DIR, help="데이터 디렉터리 (기본: data/)")
    args = ap.parse_args(argv)

    records = iter_records(args.data_dir)
    if not records:
        print(f"No .jsonl files found under {args.data_dir}", file=sys.stderr)
        return 1
    stats_data = compute_stats(records)
    md = render_markdown(stats_data)
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(
            json.dumps(build_snapshot(stats_data, version=args.version), ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        print(f"Wrote {args.json}", file=sys.stderr)

    if args.out:
        args.out.write_text(md, encoding="utf-8")
        print(f"Wrote {args.out}", file=sys.stderr)
    else:
        print(md, end="")
        # v1.5.1: human_golden 회귀 스냅샷·human_regression 쌍은 별도 카운트로만 표시한다.
        hr_dir = args.data_dir / "human_regression"
        if hr_dir.exists():
            n_golden = n_pairs = 0
            for p in sorted(hr_dir.glob("*.jsonl")):
                for raw in p.read_text(encoding="utf-8").splitlines():
                    if not raw.strip():
                        continue
                    try:
                        rt = json.loads(raw).get("record_type")
                    except json.JSONDecodeError:
                        continue
                    if rt == "human_golden":
                        n_golden += 1
                    elif rt == "human_regression":
                        n_pairs += 1
            if n_golden or n_pairs:
                print(f"\n- human_golden 회귀 스냅샷: {n_golden}건 · human_regression 쌍: {n_pairs}건 (10,866건 본 데이터와 분리)")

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
