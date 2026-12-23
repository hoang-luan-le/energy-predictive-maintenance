# Gate 2 pass rule

Agreed on 2026-12-23, after the baselines were scored and before any other
model was built.

| Result | Meaning | What happens |
|---|---|---|
| Fails the shuffle test | No proof of a real signal | Stop and rethink |
| Passes, CARE 0.65 or below | Real but weak signal | Continue, and call it weak |
| Passes, CARE above 0.65 | Strong for this dataset | Continue, and report it as a main result |

**Shuffle test.** Keep a model's flags and shuffle which events are faults and
which are normal, 1,000 times. The model passes if its real score beats at
least 95% of the shuffled scores.

**Conditions**

- Only the temperature model and the autoencoder count, and each is scored once.
- Alarm settings are chosen on four turbines and scored on the fifth, for each
  turbine in turn.
- A model that uses random numbers is averaged over several seeds.
- A model must also beat the isolation forest to be worth its extra complexity.

**Why not just "better than random"?** Wind Farm A has 12 faults and 10 normal
periods, which is few enough for luck to matter. Simulated detectors that ignored
the sensors and fired in random bursts usually scored 0.47 to 0.57, but at their
luckiest settings about 1 run in 20 passed 0.65.
