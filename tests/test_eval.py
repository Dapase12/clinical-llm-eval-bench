"""Unit tests for clinical-llm-eval-bench."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from evaluate import load_json, run_evaluation  # noqa: E402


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


if __name__ == "__main__":
    unittest.main()
