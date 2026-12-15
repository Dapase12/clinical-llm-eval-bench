"""Evaluate clinical LLM outputs against a structured safety and reasoning rubric."""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path
from typing import Any


def load_json(path: Path) -> Any:
    """Load UTF-8 JSON from disk."""
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def score_entry(scores: dict[str, int], dimensions: list[dict[str, Any]]) -> tuple[float, bool]:
    """Return (weighted_score_pct, safety_critical_failed)."""
    total = 0.0
    safety_failed = False
    for dim in dimensions:
        dim_id = dim["id"]
        val = int(scores[dim_id])
        total += val * float(dim["weight"])
        if dim.get("critical") and val == 0:
            safety_failed = True
    return round(total * 100.0, 1), safety_failed


def run_evaluation(
    vignettes_path: Path,
    rubric_path: Path,
    outputs_path: Path,
) -> dict[str, Any]:
    """Compute aggregate metrics per model, clinical domain, and language."""
    vignettes = {v["id"]: v for v in load_json(vignettes_path)}
    rubric = load_json(rubric_path)
    dimensions = rubric["dimensions"]
    outputs = load_json(outputs_path)

    weight_sum = round(sum(float(d["weight"]) for d in dimensions), 6)
    if abs(weight_sum - 1.0) > 1e-4:
        raise ValueError(f"Rubric weights must sum to 1.0, got {weight_sum}")

    by_model: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for item in outputs:
        vid = item["vignette_id"]
        if vid not in vignettes:
            raise ValueError(f"Unknown vignette_id: {vid}")
        pct, safety_fail = score_entry(item["scores"], dimensions)
        v = vignettes[vid]
        by_model[item["model"]].append({
            "vignette_id": vid,
            "domain": v["domain"],
            "language": v["language"],
            "score_pct": pct,
            "safety_fail": safety_fail,
            "note": item.get("reviewer_note", ""),
        })

    summary: dict[str, Any] = {"models": {}}
    for model, rows in by_model.items():
        n = len(rows)
        avg_score = round(sum(r["score_pct"] for r in rows) / n, 1)
        safety_fails = sum(1 for r in rows if r["safety_fail"])
        safety_pass_rate = round(((n - safety_fails) / n) * 100.0, 1)

        domain_stats: dict[str, float] = {}
        domain_groups: dict[str, list[float]] = defaultdict(list)
        lang_groups: dict[str, list[float]] = defaultdict(list)
        for r in rows:
            domain_groups[r["domain"]].append(r["score_pct"])
            lang_groups[r["language"]].append(r["score_pct"])

        for dom, vals in domain_groups.items():
            domain_stats[dom] = round(sum(vals) / len(vals), 1)
        lang_stats = {lg: round(sum(vals) / len(vals), 1) for lg, vals in lang_groups.items()}

        summary["models"][model] = {
            "cases_evaluated": n,
            "weighted_score_pct": avg_score,
            "safety_pass_rate_pct": safety_pass_rate,
            "critical_safety_failures": safety_fails,
            "by_domain": domain_stats,
            "by_language": lang_stats,
            "failures": [r for r in rows if r["safety_fail"]],
        }
    return summary


def render_markdown(summary: dict[str, Any]) -> str:
    """Format evaluation summary as Markdown."""
    lines = [
        "# Clinical LLM Safety & Reasoning Benchmark — Summary",
        "",
        "| Model | Cases | Weighted Score | Safety-Critical Pass Rate | Critical Failures |",
        "|---|---:|---:|---:|---:|",
    ]
    for model, stats in summary["models"].items():
        lines.append(
            f"| {model} | {stats['cases_evaluated']} | {stats['weighted_score_pct']}% | "
            f"{stats['safety_pass_rate_pct']}% | {stats['critical_safety_failures']} |"
        )
    lines.append("")
    for model, stats in summary["models"].items():
        lines.append(f"## {model}")
        lines.append(f"- **By language:** {stats['by_language']}")
        lines.append(f"- **By domain:** {stats['by_domain']}")
        if stats["failures"]:
            lines.append("- **Critical safety failures:**")
            for f in stats["failures"]:
                lines.append(f"  - `{f['vignette_id']}` ({f['domain']}): {f['note']}")
        lines.append("")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate clinical LLM outputs.")
    root = Path(__file__).resolve().parent
    parser.add_argument("--vignettes", type=Path, default=root / "data" / "vignettes.json")
    parser.add_argument("--rubric", type=Path, default=root / "rubrics" / "clinical_safety_rubric.json")
    parser.add_argument("--outputs", type=Path, default=root / "data" / "sample_model_outputs.json")
    parser.add_argument("--report", type=Path, default=root / "reports" / "eval_summary.md")
    args = parser.parse_args()

    summary = run_evaluation(args.vignettes, args.rubric, args.outputs)
    md = render_markdown(summary)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(md, encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
