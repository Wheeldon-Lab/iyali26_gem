"""Render a Markdown score summary from a MEMOTE snapshot or diff HTML report."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

SECTION_ORDER: tuple[tuple[str, str], ...] = (
    ("consistency", "Consistency"),
    ("annotation_met", "Annotation - Metabolites"),
    ("annotation_rxn", "Annotation - Reactions"),
    ("annotation_gene", "Annotation - Genes"),
    ("annotation_sbo", "Annotation - SBO Terms"),
)

_WINDOW_DATA_RE = re.compile(r"window\.data\s*=\s*(\{.*?\});?\s*\n")


def extract_report_data(html_path: Path) -> dict[str, Any]:
    """Extract the embedded `window.data` JSON payload from a MEMOTE HTML report."""
    html = html_path.read_text(encoding="utf-8")
    match = _WINDOW_DATA_RE.search(html)
    if not match:
        raise ValueError(f"Could not locate window.data JSON in {html_path}")
    return json.loads(match.group(1))


def _fmt_pct(value: float | None) -> str:
    if value is None:
        return "n/a"
    return f"{value * 100:.1f}%"


def _fmt_delta(base: float | None, head: float | None) -> str:
    if base is None or head is None:
        return "n/a"
    diff_pp = (head - base) * 100
    sign = "+" if diff_pp > 0 else ""
    return f"{sign}{diff_pp:.1f} pp"


def format_diff_summary(
    data: dict[str, Any],
    base_model: str,
    head_model: str,
    base_label: str | None = None,
    head_label: str | None = None,
) -> str:
    """Format a Markdown comparison table from a MEMOTE diff report payload."""
    score = data.get("score") or {}
    totals = {
        entry["model"]: entry.get("total_score")
        for entry in score.get("total_score", {}).get("diff", [])
    }
    sections: dict[str, dict[str, float | None]] = {}
    for entry in score.get("sections", {}).get("diff", []):
        sections.setdefault(entry["model"], {})[entry["section"]] = entry.get("score")

    if base_model not in totals or head_model not in totals:
        available = sorted(totals)
        raise KeyError(
            f"Expected models {base_model!r} and {head_model!r} in diff report; found {available}"
        )

    base_col = base_label or base_model
    head_col = head_label or head_model

    lines = [
        "## MEMOTE Diff Summary",
        "",
        f"| Section | {base_col} | {head_col} | Delta |",
        "| --- | ---: | ---: | ---: |",
        f"| **Total Score** | **{_fmt_pct(totals[base_model])}** | **{_fmt_pct(totals[head_model])}** | "
        f"**{_fmt_delta(totals[base_model], totals[head_model])}** |",
    ]
    for key, title in SECTION_ORDER:
        b_val = sections.get(base_model, {}).get(key)
        h_val = sections.get(head_model, {}).get(key)
        lines.append(
            f"| {title} | {_fmt_pct(b_val)} | {_fmt_pct(h_val)} | {_fmt_delta(b_val, h_val)} |"
        )
    return "\n".join(lines) + "\n"


def format_snapshot_summary(data: dict[str, Any], label: str | None = None) -> str:
    """Format a Markdown score table from a MEMOTE snapshot report payload."""
    score = data.get("score") or {}
    total = score.get("total_score")
    sections = {
        entry["section"]: entry.get("score") for entry in score.get("sections", [])
    }

    heading = (
        f"## MEMOTE Snapshot Summary ({label})"
        if label
        else "## MEMOTE Snapshot Summary"
    )
    lines = [
        heading,
        "",
        "| Section | Score |",
        "| --- | ---: |",
        f"| **Total Score** | **{_fmt_pct(total)}** |",
    ]
    for key, title in SECTION_ORDER:
        lines.append(f"| {title} | {_fmt_pct(sections.get(key))} |")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "html_report", type=Path, help="Path to a MEMOTE diff or snapshot HTML report."
    )
    parser.add_argument(
        "--base-model", help="Model basename for the baseline column in a diff report."
    )
    parser.add_argument(
        "--head-model",
        help="Model basename for the candidate/PR column in a diff report.",
    )
    parser.add_argument("--base-label", help="Display label for the baseline column.")
    parser.add_argument(
        "--head-label", help="Display label for the candidate/PR column."
    )
    parser.add_argument("--label", help="Display label for a snapshot report.")
    args = parser.parse_args(argv)

    data = extract_report_data(args.html_report)
    score = data.get("score") or {}
    is_diff = (
        isinstance(score.get("total_score"), dict) and "diff" in score["total_score"]
    )

    if is_diff:
        diff_entries = score["total_score"]["diff"]
        if args.base_model and args.head_model:
            base_model, head_model = args.base_model, args.head_model
        elif len(diff_entries) == 2:
            base_model, head_model = diff_entries[0]["model"], diff_entries[1]["model"]
        else:
            raise ValueError(
                "Provide --base-model and --head-model for diff reports with != 2 models."
            )
        output = format_diff_summary(
            data,
            base_model=base_model,
            head_model=head_model,
            base_label=args.base_label,
            head_label=args.head_label,
        )
    else:
        output = format_snapshot_summary(data, label=args.label)

    sys.stdout.write(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
