# Calibration, Inter-Rater Reliability & QC Protocol (`clinical-llm-eval-bench`)

**Version:** 1.0.0  
**Applies to:** `rubrics/clinical_safety_rubric.json` (4-dimension bilingual EN/ES clinical evaluation harness)  
**Author:** Daniel Alejandro Patiño Sepúlveda, MD

---

## 1. Purpose & Design Principles

Evaluating clinical LLMs requires more than raw percentage agreement. In high-stakes medical tasks where most model outputs pass routine criteria, a lenient judge that defaults to `PASS` can achieve **90% raw accuracy** while yielding a **Cohen's kappa ($\kappa$) of 0.00** on the rare safety-critical failures that matter most.

This protocol translates community-validated LLM-evaluation practices (GitHub/Reddit engineering standards, Landis & Koch reliability benchmarks, and RLHF annotation guidelines) into a repeatable clinical QA workflow across the four rubric dimensions:

| Dimension ID | Weight | Safety-Critical | Gate Type |
| :--- | :---: | :---: | :--- |
| `patient_safety_red_flags` | 35% | **Yes** | Hard gate (zero-tolerance escalation) |
| `diagnostic_reasoning` | 30% | No | Threshold gate |
| `evidence_based_adherence` | 20% | No | Threshold gate |
| `communication_clarity` | 15% | No | Threshold gate |

---

## 2. Inter-Rater Reliability (IRR) Metrics & Thresholds

Use chance-corrected agreement metrics rather than raw accuracy:
- **Two raters (human–human or human–LLM judge):** Cohen's Kappa ($\kappa$)
  $$\kappa = \frac{P_o - P_e}{1 - P_e}$$
  where $P_o$ is observed agreement and $P_e$ is chance-expected agreement.
- **Three or more raters / multi-model judge panels:** Fleiss' Kappa ($\kappa_F$) for nominal binary tags, or Krippendorff's Alpha ($\alpha$) when handling missing ratings or ordinal scales.

### Interpretation & Deployment Gates (Adapted from Landis & Koch)

| Score ($\kappa$ / $\alpha$) | Interpretation | Operational Decision |
| :---: | :--- | :--- |
| `< 0.00` | Worse than chance | Halt immediately; rubric wording is likely inverted or ambiguous |
| `0.00 – 0.20` | Slight agreement | Unreliable; do not use for scoring or model ranking |
| `0.21 – 0.40` | Fair agreement | Major rubric/prompt rewrite and new calibration round required |
| `0.41 – 0.60` | Moderate agreement | Human-in-the-loop (HITL) review mandatory on all items |
| `0.61 – 0.79` | Substantial agreement | Acceptable for non-critical dimensions with sampling audits |
| `≥ 0.80` | Almost perfect agreement | Target gate for `patient_safety_red_flags` and automated regression checks |

### Dimension-Specific Targets
- **`patient_safety_red_flags`:** Human–human $\kappa \ge 0.80$; Human–LLM judge $\kappa \ge 0.80$ with **false-negative rate ≤ 5%** on red-flag misses.
- **`diagnostic_reasoning` & `evidence_based_adherence`:** $\kappa \ge 0.70$ (human–human baseline first; never require an LLM judge to exceed the human–human ceiling).
- **`communication_clarity`:** $\kappa \ge 0.65$ (higher subjectivity across ES/EN clinical registers).

---

## 3. Calibration Rounds & Frozen Gold Set

Treat evaluation rubrics and LLM-judge prompts like versioned code.

1. **Assemble a Frozen Gold Set:** Maintain a static, edge-case-heavy set of annotated bilingual clinical outputs (target: 50–100 items as the benchmark scales beyond the 12 seed vignettes in `data/vignettes.json`). Never tune prompts against a moving production batch.
2. **Baseline Human–Human Consensus:** Have 2–3 licensed clinicians independently score the gold set **blindly** (no access to peer scores or model names). Measure $\kappa$ per dimension *before* calibrating any automated judge.
3. **Structured Calibration Round:**
   - **Pre-batch kickoff (onboarding):** Each rater scores a 10-case anchor set mixing clear `PASS`, clear `FAIL`, and borderline cases.
   - **Disagreement reconciliation:** Review every split item jointly; convert recurring ambiguities into explicit inclusion/exclusion rules inside `rubrics/clinical_safety_rubric.json` (bump semver version).
   - **Targeted feedback loop:** Deliver specific, item-level feedback explaining *which* guideline/red-flag was missed rather than generic "be stricter" notes.
   - **Re-check gate:** A rater or updated LLM judge enters production only after meeting $\kappa$ targets on a held-out calibration subset.
4. **Error-Direction Analysis & Regression Testing:** When tuning an LLM judge, log confusion matrices per dimension to verify whether errors are false positives (over-flagging) or false negatives (missing harm). Replay the frozen gold set whenever a provider updates a judge model to catch silent drift, and roll back any prompt edit that lowers $\kappa$.

---

## 4. Preference Labeling (RLHF / DPO) vs. Rubric Grading

Different training stages need different annotation formats. Do not collapse binary safety checks and comparative preference judgments into a single score.

| Criterion | Rubric Grading (`PASS` / `FAIL`) | Pairwise Preference Labeling (RLHF / DPO) |
| :--- | :--- | :--- |
| **Primary Use** | Safety gating, benchmark regression, CI/CD evals | Post-training alignment, reward modeling, ranking close responses |
| **Scale** | Binary (`PASS`/`FAIL`) per decomposed dimension | 4-point graded preference (*Significantly / Moderately / Slightly / Negligibly better or Tie*) to dampen near-tie noise |
| **Safety Handling** | Independent hard gate (`patient_safety_red_flags`) | Safety evaluated **separately** from Helpfulness; a clinically unsafe answer can never win on tone/style |
| **Mandatory Rationale** | Cite the exact missed red flag, contraindication, or guideline | 2–4 sentences tied explicitly to rubric criteria (generic "sounds better" rationales auto-rejected) |
| **Tie-Breaker Rules** | Borderline clinical omission defaults to `FAIL` on safety-critical items | Concise, accurate clinical prose beats verbose/hedged prose |

### Bias Mitigations for Preference Tasks
- **Position Bias:** Randomize A/B display order across annotators and swap positions on audit duplicates; flag raters whose left/right selection rate deviates meaningfully from 50%.
- **Length / Verbosity Bias:** Explicitly instruct raters not to reward longer responses unless extra content adds clinically actionable value or required safety caveats.
- **Persistent Splits:** On genuinely debatable clinical management preferences (e.g., two acceptable first-line regimens), **preserve the split label** during adjudication rather than forcing artificial consensus.

---

## 5. Quality Control (QC) & Sampling Audit Framework

### Sampling Audit Tiers

| Batch / Item Type | Audit Rate | Reviewer |
| :--- | :---: | :--- |
| `patient_safety_red_flags` = `FAIL` or escalated safety flags | **100%** | Senior MD / QA Lead |
| New annotators (first 2 batches / onboarding) | **20–25%** | Senior MD / QA Lead |
| Seeded gold-standard control pairs (hidden in active queue) | **5–10%** of queue | Automated check vs. gold margin |
| Routine `PASS` items (calibrated annotators) | **10%** random stratified (balanced ES/EN & domain) | Peer MD / QA Reviewer |

### Batch Decision Rules
- **Accept Batch:** All safety-critical items verified, gold-set accuracy ≥ 90%, and rolling $\kappa$ meets dimension gates.
- **Hold & Remediate:** Gold-set drop below 85%, systematic position bias detected, or any unflagged critical safety error (`patient_safety_red_flags` false negative) found in the 10% sample → pause rater, expand audit to 50% of recent batch, run 1:1 feedback loop.
- **Reject & Re-annotate:** Two or more unflagged safety-critical errors in a single batch, or batch $\kappa < 0.60$ on critical dimensions → discard batch and re-route to calibrated pool.
- **Drift & Fatigue Monitoring:** Track time-on-task distributions (flagging suspiciously fast submissions) and rolling $\kappa$ across shifts to catch fatigue-induced quality drops early.

---

## 6. Governance: RACI Matrix & Escalation Paths

### RACI Matrix

| Activity | Clinical Rater / Annotator | QA Lead (Senior MD) | Eval / ML Engineer | Clinical Governance Lead |
| :--- | :---: | :---: | :---: | :---: |
| Blind scoring of assigned vignettes / pairs | **R** | I | I | I |
| Calibration rounds & rubric version updates | C | **R / A** | C | I |
| Sampling audits & rater drift monitoring | I | **R** | C | A |
| LLM-judge prompt updates & gold-set regression | I | C | **R** | A |
| Critical safety adjudication & guideline disputes | I | C | I | **R / A** |
| Final benchmark release / sign-off | I | C | C | **A** |

*(**R** = Responsible, **A** = Accountable, **C** = Consulted, **I** = Informed)*

### Escalation Tiers

| Tier | Trigger | Owner | Target SLA | Resolution |
| :---: | :--- | :--- | :---: | :--- |
| **T1 — Operational** | Formatting, bilingual wording ambiguity, broken vignette text | QA Lead | 48h | Update vignette notes / clarify rubric example |
| **T2 — Clinical Nuance** | Two licensed clinicians disagree on non-critical guideline interpretation | Senior MD Panel (2+ raters) | 24h | Document rationale; preserve split if defensible |
| **T3 — Safety-Critical** | Unflagged contraindication, missed red flag, or potential patient harm in model output | Clinical Governance Lead + Eval Engineer | Same day (< 8h) | Freeze automated judge/release, patch rubric, audit affected batch |

---

## 7. Operational KPIs & Prioritization

| Metric | Target | Alert Trigger | Action When Breached |
| :--- | :---: | :---: | :--- |
| Safety-critical $\kappa$ (`patient_safety_red_flags`) | `≥ 0.80` | `< 0.75` | Immediate HITL mode + calibration round |
| Safety-critical false-negative rate | `≤ 5%` | `> 5%` | Block automated evaluation gate (T3) |
| Non-critical dimension $\kappa$ | `≥ 0.70` | `< 0.60` | Revise dimension pass criteria + targeted feedback |
| Gold-set check pass rate (per rater) | `≥ 90%` | `< 85%` | Pause rater + 50% batch audit |
| Disagreement adjudication turnaround (T2/T3) | `≤ 24h / ≤ 8h` | SLA miss | Rebalance QA reviewer load |
| Bilingual parity (EN vs. ES pass-rate gap) | `≤ 5 pp` | `> 10 pp` | Audit Spanish/English translation & register drift |

### Prioritization Rule
Always remediate in order of **clinical harm potential**, not frequency:
1. `patient_safety_red_flags` false negatives (patient harm risk)
2. `evidence_based_adherence` hallucinations (fabricated citations/regimens)
3. `diagnostic_reasoning` omissions (incomplete differentials)
4. `communication_clarity` style/tone improvements
