# Wind Turbine Early-Warning System

Finding signs of wind-turbine faults in real sensor data before the turbine
breaks down.

**[See the project page](https://hoang-luan-le.github.io/wind-turbine-data-pipeline/)**
for the whole story with charts.

The project has two parts: a data pipeline that turns raw SCADA files into
checked, model-ready tables, and an honest test of whether a model can really
warn about faults early.

**Status:** the data pipeline is finished. Two models were tested and both were
rejected, so there is no working fault predictor yet.

## Data

[CARE to Compare](docs/care_dataset.md) is a public benchmark of real wind-farm
sensor data. This project uses Wind Farm A: 5 turbines with one reading every 10
minutes, 12 logged faults and 10 normal periods.

![Timeline of the 22 source files, grouped by turbine](docs/images/files_overlap.png)

## Pipeline

```text
Raw archive -> Bronze -> Silver -> Gold -> Models
```

| Layer | Contents |
|---|---|
| Bronze | 1.2 million source rows, unchanged, stored as Parquet |
| Silver | Cleaned readings, plus a historian-style table of 23 million tag readings and an asset hierarchy |
| Gold | Training rows, rows to score, events and data-quality numbers, with the answers kept apart |

It is written in DuckDB SQL and Python. A layer is replaced only after its checks
pass, so a failed build never leaves half-finished data behind.

What the checks found, from the [data-quality report](docs/gate1_data_quality.md):

- The 22 source files overlap heavily. They hold 425,000 distinct readings, so
  alarm settings are chosen on four turbines and scored on the fifth.
- The status code gives away the answer, so models never see it.
- Two files ran exactly one day ahead of the others.
- 205 °C was a sensor fault code, not a temperature.

## Why these models

Twelve faults are too few to teach a model what a fault looks like, so a normal
fault classifier was ruled out. Instead, each model learns what a healthy turbine
looks like and flags readings that don't fit.

| Model | Why it was chosen |
|---|---|
| Coin flip | Shows what luck alone scores |
| Isolation forest | A simple, common baseline with the benchmark's published settings. Anything more complex has to beat it |
| Temperature model (gradient boosting) | A failing part often runs hot. This model predicts how warm each part should be for the weather and load, so an alarm also says which part is too hot |
| Autoencoder | The method the benchmark's authors published. It looks at all sensors together, so it could catch problems that never show up as heat |

## Model results

Models are scored with the benchmark's CARE score, which rewards catching faults
early and penalizes false alarms. The [pass rule](docs/gate2_pass_rule.md) was
written before any real model was built, because detectors that guess at random
can reach 0.65 by luck.

| Model | CARE | Faults caught | False alarms | Result |
|---|---:|---:|---:|---|
| Coin flip | 0.49 | - | - | Baseline |
| Isolation forest (5 seeds) | 0.59 | 2 to 3 of 12 | 0 of 10 | Weak |
| Temperature model (gradient boosting) | 0.49 | 2 of 12 | 4 of 10 | Failed |
| Autoencoder (5 seeds) | 0.49 | 1 to 3 of 12 | 1 to 5 of 10 | Failed |

Most of the 12 faults hardly show in 10-minute averages, and the isolation forest
turned out to react mainly to weather and load. The temperature model first scored
0.60, but one catch looked too good and turned out to be a bug. The
[Gate 2 report](docs/gate2_report.md) has the details.

![Share of unusually hot readings in fault and healthy periods](docs/images/faults_look_healthy.png)

## A better place to look

Each model learned only from its own turbine's past. If a part has always run hot,
that looks normal.

The other turbines are a useful second opinion. They stand on the same wind farm, so
at the same power and outside temperature, the same part should be about as warm on
each of them. Going [back to the data](notebooks/explore_wind_farm_a.ipynb)
and comparing turbines with each other showed something the models could not see:
both generator bearings that failed had run hotter than the same bearing on the
other turbines.

![Generator bearing temperatures compared with the other turbines](docs/images/bearings_vs_fleet.png)

This is an idea and not a result. It rests on two faults and was found with
hindsight, so it still has to be tested on turbines that had no part in it.

## Run it

Needs Python 3.10 or newer. Download the [dataset](docs/care_dataset.md) to
`data/raw/care/CARE_To_Compare.zip` first.

```powershell
python -m pip install -r requirements.txt
python -m pytest
python -m src.pipeline build
python -m src.evaluation.run_care_baselines
python -m src.evaluation.run_temperature_model
python -m src.evaluation.run_autoencoder
```

## Repository

| Path | Contents |
|---|---|
| `src/pipeline.py`, `sql/` | The bronze, silver and gold build |
| `src/data/`, `src/models/` | Loading the gold tables, and the detectors |
| `src/evaluation/` | CARE score, pass rule, alarm tuning and scoring runs |
| `notebooks/` | The charts, and the search for a better sign of faults |
| `configs/` | Which component each sensor belongs to |
| `docs/` | Dataset notes, data-quality report, pass rule, model report and the project page (`index.html`) |

## Earlier version

Version 1 predicted the remaining life of simulated jet engines from NASA data.
It is kept under the
[`v1-cmapss` tag](https://github.com/hoang-luan-le/wind-turbine-data-pipeline/tree/v1-cmapss).

## License

The code is under the [MIT License](LICENSE). The dataset is by Fraunhofer IEE
under CC BY-SA 4.0 and is not included here.
