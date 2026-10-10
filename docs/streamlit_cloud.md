# Streamlit Community Cloud

Use `main`, entry point `app/dashboard.py`, and Python 3.10 where available.
`app/requirements.txt` provides the dashboard dependencies. The entry point
adds the repository root to the import path for cloud script execution.

Set the following top-level entries in Streamlit's Secrets settings:

```toml
API_URL = "https://energy-predictive-maintenance.onrender.com"
DEMO_SOURCE_URL = "https://github.com/luanhoangle05/energy-predictive-maintenance/releases/download/v0.9.0-demo/train_FD001.txt"
DEMO_SOURCE_SHA256 = "963b5e22825b34d8b21c69e1aeb4af3e647050eb672ee8834ba4b5d91d2de0f8"
```

The demo settings require uploading the existing `data/raw/cmapss/train_FD001.txt`
as an asset on release `v0.9.0-demo`. This is a public dataset attachment, not
a Git source file; the `.gitignore` rules stay unchanged. It is the NASA C-MAPSS
FD001 simulated development training data, not original industrial telemetry.
Retain the project's NASA dataset attribution and source terms. Do not upload
or use the official test trajectories or RUL labels for the development demo.

The expected training file is 3,515,356 bytes. Cloud demo loading checks the
SHA-256 digest before parsing, caches verified bytes in process memory, then
uses the same seed-43 cutoff selection and observed-history truncation as local
use. A local training file takes precedence. Missing configuration, failed
download, or failed verification leaves compatible user uploads available.
No model training or historical RUL prediction is added.

Live dashboard: https://energy-predictive-maintenance-ndqczb3hrdm2xfgxvzvvqj.streamlit.app/

Verified October 1, 2026: the hosted demo displays 100 engines and 55 attention
flags. The full-precision downloaded CSV agrees exactly with the hosted API and
local model. Engine selection survives tab navigation; changing the source
clears previous predictions. See [verification evidence](deployment_verification.md).

## Visitor and maintainer notes

Render Free sleeps after 15 idle minutes and may take about a minute to wake.
The dashboard uses a 60-second request timeout, so a cold first attempt may
require a retry after `/ready` responds. Streamlit can also hibernate; use its
wake control if shown. Do not use automated keep-alive traffic to hide this
limitation. No availability or concurrent-user capacity is claimed.

Preserve the release assets and their matching hashes. A changed or missing
artifact fails verification rather than silently substituting a different
model or dataset. Changing the model requires a separate deliberate evaluation.
Repository pushes can trigger cloud rebuilds. Re-run the verification script
after changing serving dependencies or artifacts.

References: [Render free hosting](https://render.com/docs/free) and
[Streamlit app management](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app).

Reference: [Community Cloud dependencies](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies).
