# Hosted development verification — October 1, 2026

## Release identity

- Code under verification: `79f2c47b7714fd6185fe992c563b029b37091b4f` (`main`).
- [Dashboard](https://energy-predictive-maintenance-ndqczb3hrdm2xfgxvzvvqj.streamlit.app/)
- [FastAPI documentation](https://energy-predictive-maintenance.onrender.com/docs)
- Model ID: `b85ac2f2-d912-4e35-979d-40c26d0adb87`; scikit-learn 1.7.2.
- Model SHA-256: `2ae93b525c3fab7ba197a5e05012f26c7f8a7d70b620d26e0ec0c995545e73c4`.
- Training asset SHA-256: `963b5e22825b34d8b21c69e1aeb4af3e647050eb672ee8834ba4b5d91d2de0f8`.
- [Passing CI run](https://github.com/hoang-luan-le/energy-predictive-maintenance/actions/runs/36748913682): full automated tests, Compose configuration validation, Docker build.

## Numerical checks

The existing local bundle was loaded without fitting, and inference ran with
one numerical-library thread. Only the development training trajectories and
the existing sample were used. No official test files were read.

| Case | Observations | Engines | Attention flags | Result |
| --- | ---: | ---: | ---: | --- |
| Sample: engines 1–3 through cycle 50 | 150 | 3 | 0 | Hosted API exactly equals local output and saved pre-redesign baseline |
| Seed-43 development demo | 11,913 | 100 | 55 | Hosted API exactly equals local output |
| Browser CSV export of demo | — | 100 | 55 | All exported rows exactly equal API/local output |

Equality includes unit IDs, observed cycles, predicted RUL, lower bounds,
upper bounds, threshold status, and Boolean attention flags. Comparison used
full-precision numeric values with no rounding or nonzero tolerance. The demo
uses two API batches of complete engine histories. These are deployment parity
checks, not new predictive-performance estimates or independent validation.

Reproduce the API comparison from the repository root after installing
`requirements-ops.txt` and downloading the trusted release artifacts:

```powershell
.\.venv\Scripts\python.exe scripts/verify_deployment.py
```

Place `development.joblib` in `models/` and `train_FD001.txt` in
`data/raw/cmapss/`. The verifier uses `data/processed/dashboard_sample.csv`
when present, otherwise derives engines 1–3 through cycle 50 from training
data. It writes detailed output to ignored `tmp/deployment-verification.json`.
The pre-redesign comparison is optional because its historical baseline is local.
The browser export check was performed separately against the downloaded CSV.

## Hosted interaction checks

- Signed-out public access to the correct dashboard URL succeeds.
- Demo button shows 100 engines, 11,913 observations, 55 flags, median estimated
  life 94.2 cycles, and lowest estimate 2.9 cycles (display rounding).
- Engine 001 displays observed cycle 49 and estimated RUL 181.72. Selecting
  Engine 003 updates to cycle 171, RUL 8.40, range 0.0–83.3, and Attention.
- Returning through Fleet Overview to Engine Explorer retains Engine 003 and
  its results without another Analyze/Demo button click.
- Switching to upload mode clears the demo results. Uploading the sample
  validates three engines and 150 observations. Analyze returns three results,
  zero attention flags, median RUL 181.6, and lowest RUL 174.9. Selecting sample
  Engine 003 preserves predictions and shows cycle 50, RUL 174.91, and range
  100.0–249.8 without another analysis click.
- Desktop (1280 pixels) and narrow (640 pixels) views were inspected. KPI cards
  stack at narrow width; the top-20 range chart, threshold label, and compact
  table remain readable. Narrow tables may scroll within their own container.
- No `canvascanvas` artifact appeared in the inspected hosted views. Its earlier
  reported source remains unidentified; no CSS hiding workaround was added.

![Hosted fleet](images/hosted-fleet.png)

![Selected engine](images/hosted-engine.png)

[Narrow-layout screenshot](images/hosted-narrow.png)

## Limits of this sign-off

This completes development portfolio deployment verification, not operational
certification. Free hosts can sleep; no uptime, latency, concurrency, or load
capacity guarantee was measured. Local Docker Compose execution remains
untested; Render successfully ran the Docker API image and CI built it.
The full suite was not rerun on the laptop during this final documentation pass;
the latest deployed revision's successful CI is the full-suite evidence.
No Docker, training, or local background servers were launched in this pass.

The official NASA endpoint evaluation, a final refit, real equipment validation,
and production hardening remain separate future work. Model, API, feature,
calibration, maintenance, and dashboard behavior were not changed by this pass.
