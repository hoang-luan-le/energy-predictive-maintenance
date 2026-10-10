"""Compare the trusted local bundle with hosted inference; never train or read test data.

Run from the repository root: python scripts/verify_deployment.py
"""

import os

for variable in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[variable] = "1"

import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import httpx
import pandas as pd
from app.ui.demo import load_demo
from app.ui.state import request_predictions
from src.models.bundle import load_bundle
from src.data.load_data import load_cmapss_file


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api-url", default="https://energy-predictive-maintenance.onrender.com")
    parser.add_argument("--output", default="tmp/deployment-verification.json")
    args = parser.parse_args()
    api = args.api_url.rstrip("/")
    artifact = ROOT / "models/development.joblib"
    bundle = load_bundle(artifact)
    report = {"api_url": api, "model_id": bundle.metadata["model_id"],
              "model_sha256": hashlib.sha256(artifact.read_bytes()).hexdigest(),
              "official_test_used": False, "cases": {}}
    with httpx.Client(timeout=120) as client:
        ready = client.get(api + "/ready")
        ready.raise_for_status()
        assert ready.json()["model_id"] == bundle.metadata["model_id"]
        print("Readiness and model identity match", flush=True)
        sample_path = ROOT / "data/processed/dashboard_sample.csv"
        if sample_path.is_file():
            sample = pd.read_csv(sample_path)
        else:
            training = load_cmapss_file(ROOT / "data/raw/cmapss/train_FD001.txt")
            sample = training.loc[(training.unit_number <= 3) & (training.time_in_cycles <= 50)]
        cases = {"sample": sample,
                 "development_demo": load_demo()}
        for name, frame in cases.items():
            expected = bundle.predict(frame)
            actual = request_predictions(client, api, frame)
            assert actual["model_id"] == expected["model_id"], name
            assert actual["predictions"] == expected["predictions"], f"Full-precision mismatch: {name}"
            baseline = ROOT / "tmp/product_baseline.json"
            baseline_matches = None
            if name == "sample" and baseline.is_file():
                baseline_matches = actual == json.loads(baseline.read_text())
                assert baseline_matches, "Sample differs from pre-redesign baseline"
            report["cases"][name] = {
                "rows": len(frame), "engines": len(actual["predictions"]),
                "attention_flags": sum(p["low_rul_flag"] for p in actual["predictions"]),
                "exact_match": True, "pre_redesign_baseline_match": baseline_matches,
                "predictions": actual["predictions"],
            }
            print(f"{name}: exact match for {len(actual['predictions'])} engines", flush=True)
    destination = Path(args.output)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Evidence saved to {destination}", flush=True)


if __name__ == "__main__":
    main()
