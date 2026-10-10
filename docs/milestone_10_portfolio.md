# Milestone 10: Development portfolio release

## Project story

This project connects leakage-aware remaining-useful-life modeling to a deployed
decision-support demonstration. NASA C-MAPSS FD001 provides simulated turbofan
histories; it does not validate claims about real industrial or energy equipment.
The dashboard helps visitors compare engine estimates, see broad uncertainty,
and inspect the observed measurements underlying the latest endpoint.

## Architecture

```mermaid
flowchart LR
    V[Visitor] --> S[Streamlit Community Cloud]
    U[Compatible CSV or TXT upload] --> S
    G[GitHub release assets] -->|SHA-256 checked training data| S
    S -->|Truncate demo before inference| B[Complete engine batches]
    B -->|HTTPS POST /predict| A[FastAPI on Render Docker]
    G -->|SHA-256 checked model at startup| A
    A --> P[Causal features and fitted preprocessing]
    P --> M[Saved Gradient Boosting model]
    M --> R[Endpoint RUL, bounds, attention flag]
    R --> S
    C[Saved maintenance reports] -->|Separate retrospective comparison| S
    S --> E[Session results, engine detail, CSV export]
```

Training is an offline workflow tracked with MLflow. Serving loads a trusted
versioned artifact; it does not retrain. The dashboard calls the API instead of
performing inference locally. Observed sensor-history charts are distinct from
the latest endpoint RUL and uncertainty range: no historical RUL curve is invented.

Dataset replacement clears session predictions and selection. Engine and sensor
selection reuse existing predictions. Maintenance Analysis reads frozen results
for a separate 20-engine retrospective study, not the current upload.

## Results with their evaluation scope

| Evidence | Result | Scope |
| --- | --- | --- |
| Model comparison | 5 regressor families; grouped 5-fold tuning | Development model selection |
| Selected earlier evaluation fit | MAE 22.04; RMSE 29.03; R² 0.8045 | Milestone 6, all-cycle development validation |
| Earlier near-failure error | MAE 6.82 cycles | Milestone 6 rows with true RUL ≤30 |
| Deployed model | MAE 24.09; RMSE 29.52; R² 0.731 | Separate 64/16/20 fit/calibration/evaluation split; 20 evaluation snapshots |
| Exploratory interval coverage | 20/20; mean width 137.30 cycles | Small development snapshot evaluation, not a coverage guarantee |
| Maintenance comparison | 4 policies; 20 engines; 9 cost scenarios | Hypothetical costs, not measured financial savings |
| Hosted demo | 100 engines; 11,913 observations | Retrospective development demo, not a new benchmark |
| Deployment parity | Exact local/API agreement for 103 case endpoints | 3 sample plus 100 demo cases; overlapping engines, not 103 independent engines |

Source details: [Milestone 6](milestone_6_evaluation.md),
[Milestone 7](milestone_7_uncertainty.md),
[Milestone 8](milestone_8_maintenance.md), and
[deployment verification](deployment_verification.md).

## A two-minute demonstration

1. Open the [live dashboard](https://energy-predictive-maintenance-ndqczb3hrdm2xfgxvzvvqj.streamlit.app/).
2. Select **Try demo fleet**. Explain the 100 engines and the top-20 priority view.
3. Point out the blue endpoint estimate, gray uncertainty range, and 30-cycle
   reference. Attention means the lower bound is at or below 30, not a probability.
4. Open Engine Explorer and select Engine 003. Explain observed cycle 171,
   predicted 8.40 remaining cycles, and the broad 0.0–83.3 interval.
5. Switch tabs and return to show preserved selection. Open Model Insights to
   explain the fitted feature importance and evaluation scopes.
6. Explain that Maintenance Analysis contains a separate retrospective study.
   Download all predictions for full-precision review.

Free hosting may require a wake-up and retry. Check readiness before a scheduled
demo rather than promising an immediate response. A browser refresh or server
restart can clear session state; selector persistence applies within the session.

## Reproduce without training

Use Python 3.10 and the existing setup commands in the README. Install
`requirements-ops.txt`. Download `development.joblib` and `train_FD001.txt` from
the [demo release](https://github.com/luanhoangle05/energy-predictive-maintenance/releases/tag/v0.9.0-demo)
to `models/` and `data/raw/cmapss/`, respectively. Check the SHA-256 values in
[the verification record](deployment_verification.md) before loading the model.

Run the API in one terminal:

```powershell
.\.venv\Scripts\python.exe -m uvicorn src.api.main:app --host 127.0.0.1 --port 8000
```

Run the dashboard in a second terminal:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app/dashboard.py
```

These commands are reproduction instructions; they were not launched during
the final cloud verification. Cloud configuration is documented separately in
[Render setup](render_deployment.md) and [Streamlit setup](streamlit_cloud.md).

## Suggested portfolio bullets

- Built a leakage-aware NASA FD001 RUL pipeline comparing five regression
  families with engine-grouped validation; the selected development evaluation
  achieved MAE 22.04 cycles and near-failure MAE 6.82 cycles.
- Deployed a FastAPI model service and Streamlit dashboard on free hosting,
  presenting a 100-engine, 11,913-observation demo with endpoint uncertainty,
  persistent engine exploration, and full-precision CSV export.
- Verified exact local-to-cloud predictions and bounds for a three-engine
  sample and 100-engine demo; documented four retrospective maintenance policies
  across nine hypothetical cost scenarios, with automated tests and Docker CI.

## Completion boundary

Milestones 9 and 10 are complete for a documented development portfolio release.
The following are intentionally outside that claim: final model refitting,
reserved official NASA test evaluation, real-world validation, production
authentication/rate limiting, load testing, paid availability guarantees, and
live maintenance optimization. Do not describe this release as production-ready,
as proven real-world savings, or as official NASA test performance.
