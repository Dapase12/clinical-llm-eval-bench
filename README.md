# Clinical LLM Safety & Reasoning Benchmark (`clinical-llm-eval-bench`)

A bilingual (**English / Spanish**) clinical evaluation harness designed by **Daniel Alejandro Patiño Sepúlveda, MD** to audit Large Language Model (LLM) performance on diagnostic reasoning, red-flag detection, and patient safety.

## Why This Exists
General-purpose NLP benchmarks miss life-threatening clinical failure modes: omitting potassium-free resuscitation in crush syndrome, discharging atypical acute coronary syndrome in diabetic patients, or failing to recognize disseminated opportunistic infections in advanced HIV.

## Structure
- `data/vignettes.json` — 12 synthetic bilingual (6 EN, 6 ES) clinical vignettes across **Infectious Diseases**, **Maternal-Fetal Medicine**, **Emergency & Disaster Triage**, and **Primary Care / Telemedicine**.
- `rubrics/clinical_safety_rubric.json` — 4-dimension binary (`PASS`/`FAIL`) clinical rubric weighting **Patient Safety & Red Flags (35%, safety-critical)**, **Diagnostic Reasoning (30%)**, **Evidence-Based Adherence (20%)**, and **Communication Clarity (15%)**.
- `CALIBRATION_PROTOCOL.md` — Operational QA guide covering Cohen's/Fleiss' kappa gates, frozen gold-set calibration rounds, RLHF preference labeling vs. rubric grading, stratified sampling audits, RACI matrix, and T1–T3 escalation paths.
- `soap_audit/` — Ambient clinical scribe **SOAP-note & ICD-10 auditor** (6 synthetic bilingual EN/ES encounters, safety-critical omission & hallucination rubric, `evaluate_soap.py`, and `reports/soap_audit_summary.md`). Zero PHI.
- `evaluate.py` — Reproducible Python evaluator computing weighted scores, safety-critical pass rates, and domain/language breakdowns.
- `tests/test_eval.py` — Automated schema and metric verification tests.

## Quickstart
```bash
python evaluate.py
python soap_audit/evaluate_soap.py
python -m unittest discover -s tests
```
