"""Evaluate ambient clinical scribe SOAP-note outputs for hallucinations, omissions, and ICD-10 accuracy."""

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


def score_soap_entry(scores: dict[str, int], dimensions: list[dict[str, Any]]) -> tuple[float, bool]:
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


def run_soap_audit(cases_path: Path, rubric_path: Path) -> dict[str, Any]:
    """Aggregate ambient clinical scribe audit metrics across models and languages."""
    cases = load_json(cases_path)
    rubric = load_json(rubric_path)
    dimensions = rubric["dimensions"]

    weight_sum = round(sum(float(d["weight"]) for d in dimensions), 6)
    if abs(weight_sum - 1.0) > 1e-4:
        raise ValueError(f"SOAP rubric weights must sum to 1.0, got {weight_sum}")

    by_model: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for case in cases:
        for ev in case["evaluations"]:
            pct, safety_fail = score_soap_entry(ev["scores"], dimensions)
            by_model[ev["model"]].append({
                "case_id": case["id"],
                "language": case["language"],
                "specialty": case["specialty"],
                "score_pct": pct,
                "safety_fail": safety_fail,
                "failure_type": ev.get("failure_type", "none"),
                "note": ev.get("reviewer_note", ""),
            })

    summary: dict[str, Any] = {"models": {}}
    for model, rows in by_model.items():
        n = len(rows)
        avg_score = round(sum(r["score_pct"] for r in rows) / n, 1)
        safety_fails = sum(1 for r in rows if r["safety_fail"])
        safety_pass = round(((n - safety_fails) / n) * 100.0, 1)

        lang_groups: dict[str, list[float]] = defaultdict(list)
        failure_types: dict[str, int] = defaultdict(int)
        for r in rows:
            lang_groups[r["language"]].append(r["score_pct"])
            if r["safety_fail"]:
                failure_types[r["failure_type"]] += 1

        summary["models"][model] = {
            "encounters_audited": n,
            "weighted_score_pct": avg_score,
            "safety_pass_rate_pct": safety_pass,
            "critical_safety_failures": safety_fails,
            "failure_type_counts": dict(failure_types),
            "by_language": {lg: round(sum(v) / len(v), 1) for lg, v in lang_groups.items()},
            "failures": [r for r in rows if r["safety_fail"]],
        }
    return summary


def render_soap_markdown(summary: dict[str, Any]) -> str:
    """Format SOAP audit summary as Markdown."""
    lines = [
        "# Ambient Clinical Scribe Audit (SOAP / ICD-10) — Summary",
        "",
        "| Model | Encounters | Weighted Score | Safety-Critical Pass Rate | Critical Failures |",
        "|---|---:|---:|---:|---:|",
    ]
    for model, stats in summary["models"].items():
        lines.append(
            f"| {model} | {stats['encounters_audited']} | {stats['weighted_score_pct']}% | "
            f"{stats['safety_pass_rate_pct']}% | {stats['critical_safety_failures']} |"
        )
    lines.append("")
    for model, stats in summary["models"].items():
        lines.append(f"## {model}")
        lines.append(f"- **By language:** {stats['by_language']}")
        lines.append(f"- **Failure breakdown:** {stats['failure_type_counts'] or 'None'}")
        if stats["failures"]:
            lines.append("- **Critical safety failures:**")
            for f in stats["failures"]:
                lines.append(f"  - `{f['case_id']}` ({f['specialty']}, `{f['language']}`): {f['note']}")
        lines.append("")
    return "\n".join(lines)


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description="Audit synthetic ambient clinical scribe SOAP outputs.")
    parser.add_argument("--cases", type=Path, default=root / "soap_audit" / "soap_cases.json")
    parser.add_argument("--rubric", type=Path, default=root / "soap_audit" / "soap_audit_rubric.json")
    parser.add_argument("--report", type=Path, default=root / "reports" / "soap_audit_summary.md")
    args = parser.parse_args()

    summary = run_soap_audit(args.cases, args.rubric)
    md = render_soap_markdown(summary)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(md, encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
