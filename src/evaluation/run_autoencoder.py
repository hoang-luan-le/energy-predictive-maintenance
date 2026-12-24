"""Score the autoencoder on Wind Farm A under the Gate 2 rule.

Usage: python -m src.evaluation.run_autoencoder
"""

from functools import partial

from src.data.care_data import load_events
from src.evaluation.care import care_score, score_events
from src.evaluation.care_gate import check
from src.evaluation.tune_alarms import flag_events, tune_and_apply
from src.models.autoencoder import rebuild_error

# Training starts from random numbers, so one run could be lucky.
SEEDS = range(5)


def main() -> None:
    events = load_events()
    runs = []
    for seed in SEEDS:
        flags, chosen = tune_and_apply(events, flag_events(events, partial(rebuild_error, seed=seed)))
        scored = score_events(events, flags)
        caught = scored.loc[scored["is_fault"] & scored["alarm"], "event_id"].tolist()
        false_alarms = scored.loc[~scored["is_fault"] & scored["alarm"], "event_id"].tolist()
        print(f"\nSeed {seed}:", {name: round(value, 3) for name, value in care_score(scored).items()})
        print("Faults caught:", caught, "False alarms:", false_alarms)
        print("Setting chosen for each turbine (hours, quantile):", chosen)
        runs.append(flags)
    print("\nGate 2 rule, averaged over the seeds:", check(events, runs))


if __name__ == "__main__":
    main()
