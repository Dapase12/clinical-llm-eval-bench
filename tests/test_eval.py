"""Unit tests for clinical-llm-eval-bench."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from evaluate import load_json, run_evaluation  # noqa: E402
from soap_audit.evaluate_soap import run_soap_audit  # noqa: E402


class TestClinicalEvalBench(unittest.TestCase):
    def test_vignettes_and_rubric_schema(self) -> None:
        vignettes = load_json(ROOT / "data" / "vignettes.json")
        rubric = load_json(ROOT / "rubrics" / "clinical_safety_rubric.json")
        self.assertEqual(len(vignettes), 12)
        self.assertAlmostEqual(sum(d["weight"] for d in rubric["dimensions"]), 1.0, places=4)

    def test_evaluation_metrics(self) -> None:
        summary = run_evaluation(
            ROOT / "data" / "vignettes.json",
            ROOT / "rubrics" / "clinical_safety_rubric.json",
            ROOT / "data" / "sample_model_outputs.json",
        )
        self.assertIn("Frontier-LLM-A", summary["models"])
        self.assertIn("Baseline-LLM-B", summary["models"])
        self.assertEqual(summary["models"]["Frontier-LLM-A"]["critical_safety_failures"], 1)
        self.assertEqual(summary["models"]["Baseline-LLM-B"]["critical_safety_failures"], 6)

    def test_soap_audit_schema_and_metrics(self) -> None:
        cases = load_json(ROOT / "soap_audit" / "soap_cases.json")
        rubric = load_json(ROOT / "soap_audit" / "soap_audit_rubric.json")
        self.assertEqual(len(cases), 6)
        self.assertEqual(sum(1 for c in cases if c["language"] == "en"), 3)
        self.assertEqual(sum(1 for c in cases if c["language"] == "es"), 3)
        self.assertAlmostEqual(sum(d["weight"] for d in rubric["dimensions"]), 1.0, places=4)

        summary = run_soap_audit(
            ROOT / "soap_audit" / "soap_cases.json",
            ROOT / "soap_audit" / "soap_audit_rubric.json",
        )
        self.assertEqual(summary["models"]["Scribe-LLM-Frontier"]["critical_safety_failures"], 1)
        self.assertEqual(summary["models"]["Scribe-LLM-Baseline"]["critical_safety_failures"], 6)


if __name__ == "__main__":
    unittest.main()
