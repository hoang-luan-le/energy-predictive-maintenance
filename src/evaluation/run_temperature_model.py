"""Score the temperature model on Wind Farm A under the Gate 2 rule.

Usage: python -m src.evaluation.run_temperature_model
"""

from src.data.care_data import load_events
from src.evaluation.care import care_score, score_events
from src.evaluation.care_gate import check
from src.evaluation.tune_alarms import flag_events, tune_and_apply
from src.models.temperature_model import excess_heat


def main() -> None:
    events = load_events()
    flags, chosen = tune_and_apply(events, flag_events(events, excess_heat))
    scored = score_events(events, flags)

    print("\nSetting chosen for each turbine (hours, quantile):", chosen)
    print("\nScore:", {name: round(value, 3) for name, value in care_score(scored).items()})
    print("Gate 2 rule:", check(events, [flags]))
    details = events[["asset_id", "event_id", "event_description"]].merge(scored)
    print("\n" + details.sort_values(["asset_id", "event_id"]).round(3).to_string(index=False, na_rep="-"))


if __name__ == "__main__":
    main()
