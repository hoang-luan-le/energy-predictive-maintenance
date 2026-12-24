# Gate 2: can a model warn about Wind Farm A faults?

**Result: not reliably.** Both planned models failed the
[pass rule](gate2_pass_rule.md), which was written before either was built. No
model goes forward.

## Scores

12 faults and 10 normal periods. Alarm settings were chosen on four turbines and
scored on the fifth, for each turbine in turn.

| Model | CARE | Shuffles beaten | Faults caught | False alarms | Rule |
|---|---:|---:|---:|---:|---|
| Coin flip | 0.491 | - | - | - | Baseline |
| Isolation forest, 5 seeds | 0.586 | 98.9% | 2 to 3 | 0 | Weak |
| Temperature model | 0.488 | 29.4% | 2 | 4 | Stop |
| Autoencoder, 5 seeds | 0.490 | 49.5% | 1 to 3 | 1 to 5 | Stop |

The temperature model first scored 0.600. That score depended on a bug: averages
at the start of a scoring period covered too few readings. It was scored a second
time after the fix, and the corrected score is the one that counts.

```powershell
python -m src.evaluation.run_care_baselines
python -m src.evaluation.run_temperature_model
python -m src.evaluation.run_autoencoder
```

## Why they failed

These checks were made after scoring, to understand the result. They were not
used to change any model.

- **Most faults hardly show.** In 10 of the 12 fault windows, readings looked
  about as normal as they do in healthy periods. Only events 40 (generator
  bearing) and 73 (hydraulics) stood out in both models.
- **Alarm settings are not the problem.** Even the single best setting, picked
  with hindsight, stays at or below 0.55 for both models.
- **The isolation forest mostly reacts to operating conditions.** Given only
  weather, power, speed and blade angle, it scores 0.603. Given only the other
  sensors, it scores 0.544. Its result says little about the condition of the
  parts.
- **One of the temperature model's two catches came too late.** Its alarm for event
  40 fired about two days after that turbine had already stopped.
- **The models only knew their own turbine.** Both failed generator bearings ran
  hotter than the same bearing on the other turbines, which these models could not
  see. The [notebook](../notebooks/explore_wind_farm_a.ipynb) shows this. It was
  found with hindsight and has not been tested.

## Limits

- Twelve faults are few. One event more or less moves the score noticeably.
- Only 10-minute averages were used. Short events inside those 10 minutes are lost.
- The published autoencoder scores 0.66 across all three wind farms. No result for
  Wind Farm A alone was found, so this does not contradict it.
- The autoencoder follows the published layers and training settings but uses
  scikit-learn, and its alarm limit is this project's own.
