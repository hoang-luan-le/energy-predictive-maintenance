# Industrial Equipment Predictive Maintenance

An end-to-end machine-learning project for estimating the remaining useful life
(RUL) of rotating machinery from multivariate time-series sensor data.

The current development scope uses the FD001 subset of NASA's C-MAPSS dataset.
The project includes reproducible RUL prediction, model interpretation, and
exploratory uncertainty calibration, risk indicators, and hypothetical
maintenance timing and cost simulation. A development API, dashboard, and
container configuration are available. The development application is deployed
on Streamlit Community Cloud with a FastAPI service on Render.

## Try the live demo

[Open the dashboard](https://energy-predictive-maintenance-ndqczb3hrdm2xfgxvzvvqj.streamlit.app/)
| [API documentation](https://energy-predictive-maintenance.onrender.com/docs)
| [Model and demo assets](https://github.com/luanhoangle05/energy-predictive-maintenance/releases/tag/v0.9.0-demo)

Click **Try demo fleet** to inspect 100 simulated development engines, then
switch to **Engine Explorer** to view observed sensor history and the latest
endpoint prediction. You can also upload compatible FD001 CSV/TXT histories.
The demo contains 11,913 observations and returns 55 attention flags; these
flags are not failure probabilities or maintenance instructions.

Free hosts can sleep when idle. Allow time for startup; if a prediction times
out, wait for [API readiness](https://energy-predictive-maintenance.onrender.com/ready)
and retry. This is a portfolio demonstration, not a production service.

![Hosted dashboard overview](docs/images/hosted-overview.png)

See [deployment verification](docs/deployment_verification.md) for numerical
parity and interaction checks, and [the portfolio guide](docs/milestone_10_portfolio.md)
for architecture, demonstration steps, and interpretation of results.

## Business problem

Unexpected failures of turbines, compressors, pumps, and generators can cause
production losses, safety risks, and expensive repairs. RUL prediction estimates
how many operating cycles remain before an asset reaches a defined failure
point. A reliable estimate can support condition-based maintenance by helping
teams prioritize inspections, plan outages, and replace components before
failure while avoiding unnecessary early maintenance.

This portfolio project focuses on the technical workflow behind that decision
support. It does not prescribe real maintenance actions. Any operational use
would require equipment-specific data, engineering review, uncertainty analysis,
and independent validation.

## Dataset disclaimer

This project uses NASA's C-MAPSS simulated turbofan engine degradation dataset.
The original assets are **simulated aircraft turbofan engines**, not oil and gas,
Canadian energy-sector, or real industrial equipment. Results from this project
must not be interpreted as validated performance for turbines, compressors,
pumps, generators, or other real-world machinery.

The project presents the methodology as potentially transferable to other
sensor-equipped rotating machinery while keeping that application framing
separate from the dataset's actual origin.

Raw data is excluded from Git history. The development training file is also
available as a public release asset for the hosted demo; official test data
and endpoint labels are not included in that release.
The current modeling scope is **FD001**, which contains one simulated operating
condition and one simulated fault mode.

## Current status

- Milestone 9 is complete for the development portfolio deployment: MLflow,
  persisted artifacts, FastAPI, Streamlit, Docker packaging, and passing CI.
  Hosted outputs exactly match local predictions, bounds, and flags for the
  3-engine sample and 100-engine demo. See the
  [verification record](docs/deployment_verification.md).
- Milestone 10 documents the architecture, live demo, reproduction steps,
  screenshots, and limitations in the [portfolio guide](docs/milestone_10_portfolio.md).

- Milestones 1–6 are complete for development modeling and evaluation.
- Milestone 7 is complete for exploratory uncertainty calibration and risk
  assessment.
- Milestone 8 is complete for exploratory maintenance timing, hypothetical
  costs, and nine predefined cost-sensitivity scenarios.
- Five regression model families were compared using engine-separated
  validation and leakage-safe grouped cross-validation.
- Gradient Boosting with time_in_cycles is the selected development
  candidate: validation MAE 22.04 cycles, RMSE 29.03 cycles, and R² 0.8045
  across all cycles of 20 held-out development engines (Milestone 6).
- The deployed model is a separate fit on 64 engines, with 16 calibration
  engines; on one cutoff snapshot from each of 20 evaluation engines it
  scores MAE 24.09, RMSE 29.52, and R² 0.731. The two results use different
  splits and protocols, so they are not directly comparable.
- Near-failure MAE is 6.82 cycles for observations with true RUL <= 30.
- Evaluation includes NASA's asymmetric score, equal-weight engine
  comparisons, lifecycle diagnostics, feature importance, and ablation.
- Endpoint selection and prediction-target alignment are implemented
  and tested using synthetic data.
- The local suite now contains 190 tests, all passing (170 at the
  pre-deployment checkpoint). Subsequent focused
  startup/cloud checks passed, and the deployed revision passed the full
  [GitHub CI workflow](https://github.com/luanhoangle05/energy-predictive-maintenance/actions/runs/36748913682).
- Initial Milestone 7 uncertainty calibration uses 64 model-fitting,
  16 calibration, and 20 development-evaluation engines.
- Prediction intervals covered 20/20 evaluation snapshots, with a
  mean width of 137.30 cycles. These exploratory intervals are broad.
- Low-RUL flags identified all four snapshots within 30 cycles of
  failure, with eight false positives.
- Four maintenance policies were simulated on the 20 development-evaluation
  engines with frozen model and timing settings. Predicted RUL produced
  20 preventive successes and discarded 21.10 cycles per engine on average.
- Predicted RUL had the lowest hypothetical cost in six sensitivity scenarios
  and tied with the lower-bound policy in three. Costs are arbitrary scenario
  weights, not validated maintenance economics or real savings.
- NASA's official FD001 test set remains untouched.
- Final fitting and official endpoint evaluation remain pending.

See [Milestone 6 evaluation](docs/milestone_6_evaluation.md)
for results, limitations, and the final test protocol.

See [Milestone 7 uncertainty](docs/milestone_7_uncertainty.md)
for the calibration method, threshold indicators, and limitations.

See [Milestone 8 maintenance simulation](docs/milestone_8_maintenance.md)
for frozen timing rules, cost assumptions, results, reproduction commands,
and exploratory limitations.

## Current machine-learning workflow

1. Load the C-MAPSS text files and assign documented column names.
2. Validate required columns, missing and infinite values, duplicate
   engine-cycle records, and cycle order.
3. Explore FD001 engine lifetimes, operating settings, sensor variability, and
   degradation patterns.
4. Calculate an **uncapped RUL target** for every training cycle.
5. Split the development data by `unit_number` so complete engine trajectories
   remain together.
6. Create temporal features independently for each engine using only the
   current and previous cycles.
7. Fit variance filtering and feature scaling on training engines only, then
   reuse the fitted preprocessing pipeline for validation data.
8. Train the mean, Linear Regression, Decision Tree, Random Forest, and
   Gradient Boosting models.
9. Tune tree-ensemble complexity and boosting settings using five-fold grouped
   cross-validation with fold-local preprocessing.
10. Fit selected configurations using all training engines and evaluate them
    on the held-out development-validation engines.

```text
Raw FD001 training data
        |
        v
Validate and add uncapped RUL
        |
        v
Split complete engines into training and validation
        |
        v
Build per-engine temporal features
        |
        v
Fit outer preprocessing on training engines only
        |
        v
Train baselines and candidate models
        |
        v
Tune with engine-grouped folds and fold-local preprocessing
        |
        v
Evaluate selected configurations on held-out validation engines
```

## Leakage-safe feature preparation

The current feature workflow:

- Retains the current cycle, operational settings, and raw sensor values.
- Adds rolling sensor means over the current and previous four cycles by
  default.
- Adds rolling sensor standard deviations over the same window.
- Adds cycle-to-cycle sensor differences.
- Restarts every rolling calculation and difference at each engine boundary.
- Excludes `unit_number` and `remaining_useful_life` from model inputs.
- Removes features that are constant in the training split.
- Standardizes retained features using statistics learned from training data
  only.

The feature definitions and FD001 verification are documented in
[docs/milestone_4_features.md](docs/milestone_4_features.md).

## Evaluation protocol

The Milestones 5–6 model-comparison protocol uses these rules:

- Use uncapped RUL as the first target definition.
- Keep complete engines separated between training and validation.
- Keep NASA's official FD001 test trajectories and `RUL_FD001.txt` untouched
  while choosing features and models.
- Evaluate predictions across all validation cycles using MAE, RMSE, and
  R-squared.
- Tune Decision Tree, Random Forest, and Gradient Boosting configurations using
  five-fold grouped cross-validation within the 80 training engines.
- Fit variance filtering and scaling separately inside each cross-validation
  training fold before transforming that fold's validation engines.
- Fit selected configurations using all 80 training engines, then evaluate
  on the 20 development-validation engines. Repeated inspection makes these
  development results exploratory.
- Report NASA's asymmetric score, near-failure performance, and engine-level
  diagnostics alongside the model comparison.

The last row of each complete run-to-failure validation engine is not a useful
endpoint benchmark because every such row has true RUL equal to zero. Official
endpoint evaluation will instead use the last observed row of each truncated
NASA test trajectory together with `RUL_FD001.txt`. Milestone 7 uses artificial
cutoff snapshots for development evaluation, with features based only on the
history available at each cutoff.

The initial uncertainty experiment uses engine-separated model-fitting,
calibration, and evaluation partitions, with one artificial cutoff snapshot
per calibration and evaluation engine. Historical reuse during model
selection means these results remain exploratory. The official NASA test
set is not used for calibration.

## Repository structure

```text
energy-predictive-maintenance/
|-- app/                    # Streamlit prediction dashboard
|-- configs/                # Future reproducible project configuration
|-- data/
|   |-- raw/                # Original, immutable source files (ignored)
|   |-- interim/            # Intermediate transformed data (ignored)
|   `-- processed/          # Model-ready data (ignored)
|-- docs/                   # Dataset and milestone documentation
|-- models/                 # Trained model artifacts (ignored)
|-- notebooks/              # Exploratory analysis notebooks
|-- reports/
|   `-- figures/            # Generated evaluation figures
|-- sql/                    # Future reusable SQL queries
|-- src/
|   |-- data/               # Loading, validation, targets, splitting, preparation
|   |-- evaluation/         # Evaluation metrics and diagnostics
|   |-- features/           # Temporal feature engineering and preprocessing
|   `-- models/             # Baseline and candidate-model training and prediction
|-- tests/                  # Automated unit and workflow tests
|-- .gitignore
|-- LICENSE
|-- README.md
`-- requirements.txt
```

## Setup (Windows PowerShell, Python 3.10)

From the repository root, confirm that the Python launcher can find Python 3.10:

```powershell
py -3.10 --version
```

Create and activate a local virtual environment:

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-ops.txt
```

If PowerShell blocks the activation script, allow locally created scripts for
your user and retry:

```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1
```

Run the tests:

```powershell
python -m pytest
```

Deactivate the environment when finished:

```powershell
deactivate
```

## Roadmap

- [x] Milestone 1: Create the project scaffold and development foundation
- [x] Milestone 2: Acquire and document the C-MAPSS dataset
- [x] Milestone 3: Load, validate, clean, and explore FD001
- [x] Milestone 4: Build leakage-safe RUL targets, features, and preprocessing
- [x] Milestone 5: Establish trustworthy baselines and train candidate models
  - Mean, Linear Regression, controlled Decision Tree, and controlled Random
    Forest implemented
  - Gradient Boosting implemented and tuned with grouped cross-validation
  - MAE, RMSE, and R-squared implemented
  - Engine-grouped cross-validation uses fold-local preprocessing
  - Gradient Boosting is the strongest current development candidate
  - Extended evaluation completed in Milestone 6
- [x] Milestone 6: Evaluate, interpret, and compare models
  - Core regression metrics
  - NASA asymmetric score
  - Near-failure and engine-level diagnostics
  - Explainability and failure-case analysis
- [x] Milestone 7: Add engine-separated uncertainty calibration and risk
  assessment (exploratory development scope)
  - One cutoff snapshot per calibration and evaluation engine
  - Prediction intervals and 30-cycle threshold indicators
  - Calibration, interval, and threshold helpers tested and results documented
  - Final fitting and official NASA test evaluation remain pending
- [x] Milestone 8: Simulate maintenance timing and hypothetical cost policies
  (exploratory development scope)
  - Four policies evaluated on 20 development engines
  - Timing and cost helpers tested; saved runner outputs checked
  - Initial hypothetical costs and nine sensitivity scenarios documented
- [x] Milestone 9: Operationalize the development workflow with MLflow, FastAPI, Streamlit,
  Docker, automated testing, CI, and deployment
  - Tracked training, persisted model bundle, API, and dashboard implemented
  - Integration tests and Docker/CI configuration added
  - Render container and Streamlit deployment verified; local Compose runtime not tested
- [x] Milestone 10: Finalize documentation, limitations, and portfolio narrative
  - Development portfolio scope; official NASA endpoint evaluation remains a separate future stage

Maintenance and cost outputs are explicitly presented as hypothetical
decision-support simulations, not validated maintenance recommendations.

## License

Project code is available under the [MIT License](LICENSE). The NASA dataset is
distributed separately and remains subject to its source terms.
