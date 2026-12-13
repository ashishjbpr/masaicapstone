# Swiggy Care Copilot

## Overview

This local CPU application estimates refund risk after delivery, routes support tickets and answers questions from a synthetic policy handbook. A deterministic mock produces the replies.

## Setup

From the repository root in PowerShell, use a clean Python 3.12 environment.

```powershell
python -m venv .venv-care
.\.venv-care\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## How to reproduce

Run in order. The first embedding run needs internet access unless all-MiniLM-L6-v2 is cached. Set HF_HUB_OFFLINE=1 for subsequent offline runs. The tracked prompts/system_prompt.md contains the static template. Running src.llm regenerates it from the same template used for inference.

```powershell
python src/generate_data.py
python -m src.data
python -m src.features
python -m src.segments
python -m src.train
python -m src.text
python -m src.llm
python -m src.rag
python -m src.agent
python -m src.verify
python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

With the server running, run `python -m src.api_log` in a second activated terminal. Timings and the registry date depend on the run.

## Repository layout

Generated inputs live in data/raw. All derived tables and the policy index live in data/processed. Reusable modules live in src, the system prompt in prompts, trained artifacts and the registry in models, and evaluation records in docs. The notebooks directory is reserved for exploration. app.py serves the API.

## Versions used

Python 3.12.10 on Windows with CPU inference, NumPy 2.5.4, pandas 3.1.2, scikit-learn 1.7.2, XGBoost 3.1.2, PyTorch 2.9.1 and sentence-transformers 5.1.2. See requirements.txt for exact package versions.

## Results summary

| Evaluation | Measured result | Evidence |
|---|---|---|
| Tuned XGBoost v2 | Training CV AUC 0.775560 ± 0.030202, test AUC 0.796125 | docs/modelling_report.md |
| Risk at 0.5 | Precision 1.000000, recall 0.188235, F1 0.316832 | models/model_registry.md and docs/modelling_report.md |
| Risk at 0.2 | Precision 0.406250, recall 0.458824, F1 0.430939, cost INR 6,375 | docs/modelling_report.md |
| TF-IDF logistic regression | Macro-F1 0.955441 | docs/text_report.md |
| MiniLM with MLP, active router | Macro-F1 0.977866 | docs/text_report.md |
| Section retrieval | hit@1 10/12 (83.33%), hit@3 11/12 (91.67%) | docs/rag_report.md |
| Fixed retrieval | hit@1 10/12 (83.33%), hit@3 11/12 (91.67%) | docs/rag_report.md |
| Keyword retrieval | hit@1 5/12 (41.67%), hit@3 8/12 (66.67%) | docs/rag_report.md |
| Agent | All eight scenarios and the extra whitespace check passed | docs/agent_report.md |

## Model card

**Use.** The model prioritizes delivered orders for a care check. Actual delivery time must already be known. The 0.2 threshold flags 96 of 800 test orders and catches 39 of 85 refund requests. A flag does not establish eligibility or prove that intervention would prevent a refund. A person must review every proposed adverse decision, including a high-risk refund rejection. P01 credit depends only on verified delay.

**Data.** The synthetic January–June 2026 data contain 4,000 distinct orders from 1,048 customers and 900 templated tickets. The generator has no real customer records. Customers can occur in both order splits. Full-data cleaning and segmentation introduce distribution information. The model accepts only known customer IDs. Template reuse can inflate ticket performance.

**Fairness.** Metro and Tier-2 respectively had 634 and 166 test orders, including 67 and 18 refund requests. Absolute flag-rate, recall and precision gaps were 7.66, 5.22 and 15.45 percentage points. All exceed the exploratory five-point tolerance. Validate group reweighting and obtain more Tier-2 outcomes before use beyond the demonstration.

**Evaluation limits.** Training CV selected the champion. The cost threshold and routing model were chosen on their respective holdouts, making those estimates optimistic. Use fresh validation data before release. The refusal threshold was calibrated on the same 15 questions used to report it. Two relevant questions received incorrect citations. Escalate disputed answers to human care.

**Operation.** Serve locally with one worker. Session IDs select in-memory transcripts without authentication or expiry. Restarting clears them. Use synthetic messages only. The first embedding request includes model initialization. The API log records cold and warm calls separately in request order.

## Monitoring and retraining

These are proposed operating rules. Each trigger starts a retraining evaluation with a new time-based holdout. A reviewer must approve any promotion after checking cost, recall and group gaps.

| Weekly signal | Trigger | Response |
|---|---|---|
| Refund share after outcomes mature | More than 3 percentage points from 10.675% for two weeks | Refit and recalibrate risk |
| Delivery delay | Median shifts by more than 5 minutes from training for two weeks | Check ETA instrumentation and retrain the risk model |
| Verified ticket categories | Any queue shifts by over 10 percentage points from its training share for two weeks | Label recent examples and retrain both routers |
| Policy revisions | Any change to delay thresholds | Reindex, update the P01 tool and rerun boundary tests |

## Versioning

This submission tracks code, locked dependencies, reports, raw and processed synthetic data, and trained files together in Git. The prompt template is versioned alongside src/llm.py. For larger releases keep code, configuration, report text, registry and DVC pointers in Git. Put immutable datasets, fitted models and embedding indexes under DVC. Record source revision, library versions and data hashes together. Different input rows change imputation, cluster assignments, split membership and fitted parameters even with identical code and seed.

## Responsible AI checklist

| Item | Status | Evidence or remaining work |
|---|---|---|
| Data representativeness | Not met | Synthetic templates and generated orders need validation against the intended population. |
| Missing data and outliers handled | Met | docs/data_audit.md records medians and retained extremes. |
| Bias evaluated on all groups | Not met | docs/modelling_report.md tests two city tiers only. Other groups and intersections remain untested. |
| Stability under cross-validation | Met | Five training folds and score dispersion appear in docs/modelling_report.md. |
| Explainability | Met | docs/modelling_report.md compares coefficients and forest importances. These are global diagnostics, with no individual causal attribution. |
| Privacy | Not met | Session memory lacks authentication, expiry and redaction. |
| Human oversight for high-risk decisions | Met | P12 and the model card require a reviewer. The API only flags risk and cannot reject refunds. |
| Continuous monitoring | Not met | The trigger plan above has no live telemetry or alert service. |
