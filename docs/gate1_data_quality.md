# Gate 1: Wind Farm A data-quality report

Source: CARE to Compare v6 (see [dataset notes](care_dataset.md)). Rebuild with:

```powershell
python -m src.pipeline build
```

The archive goes in `data/raw/care/`; output is written to `data/lake/` (not committed).

## What was built

| Layer | Table | Rows | Contents |
|---|---|---:|---|
| Bronze | `scada` | 1,196,747 | Source values unchanged, one Parquet file per event |
| Silver | `scada` | 1,196,747 | Average signals only, typed, clock-aligned, impossible temperatures removed |
| Silver | `tags` | 22,949,810 | Historian layout: turbine, tag, timestamp, value |
| Silver | `asset_hierarchy` | 270 | Farm, turbine, component, tag, unit |
| Gold | `train_normal` | 1,024,381 | Training rows in normal operation, 49 model inputs |
| Gold | `predict` | 50,593 | Rows to score, same 49 inputs |
| Gold | `predict_labels` | 50,593 | Answers, stored apart from the inputs |
| Gold | `events` | 22 | 12 faults, 10 normal periods |
| Gold | `dq_kpis` | 22 | Data-quality numbers per event |

A layer is published only after its checks pass. The checks cover row counts,
unique ids, time order, the 10-minute grid, turbine ids, conflicting readings,
event boundaries, and matching inputs and labels.

## Findings

### 1. The 22 files overlap heavily

Files from one turbine are windows over the same period. After alignment,
1,196,747 rows hold only **425,023 distinct readings, or 8.1 turbine-years**.

| Turbine | Files | Faults | Normal | Source rows | Distinct readings | Years |
|---|---:|---:|---:|---:|---:|---:|
| 0 | 5 | 3 | 2 | 272,477 | 94,578 | 1.80 |
| 10 | 5 | 3 | 2 | 274,213 | 98,632 | 1.88 |
| 11 | 4 | 1 | 3 | 217,950 | 76,484 | 1.46 |
| 13 | 4 | 2 | 2 | 216,543 | 80,048 | 1.52 |
| 21 | 4 | 3 | 1 | 215,564 | 75,281 | 1.43 |

Of 48,675 distinct prediction readings, 38,406 (79%) also appear in another
file's training period. Evaluation must therefore separate whole turbines;
separating files would leak.

### 2. The status code gives away the answer

Status 4 is described as downtime, but in this farm it marks a block of about 17
days around each logged fault. The dataset authors added it from the failure log
so that training data could be filtered. Turbines were still producing power for
43% to 97% of the rows in each fault window.

In 11 of the 12 fault windows, every row is marked not normal. In all 10 normal
files, every prediction row is marked normal. A model given `status_type_id` would
score well without learning anything, so it is excluded from `train_normal` and
`predict` and kept only in `predict_labels`.

### 3. One fault sits inside other files' "normal" training data

Event 40 (generator bearing failure, turbine 10) has 2,522 fault-window rows still
marked normal. Events 3, 10, 17 and 42 each train on them: 10,088 rows, about
1% of all training rows. They are flagged as `in_known_fault`, not removed.

### 4. Two files run one day ahead

Events 40 and 71 carry timestamps exactly one day later than identical readings
in the turbine's other files. `time_aligned` corrects this. With the correction,
no turbine has conflicting readings for the same time.

### 5. Some temperatures are fault codes

Six generator temperature sensors sometimes report exactly 205 °C, the sensors'
fault code. Values above 150 °C are stored as missing: 993 distinct readings,
almost all on turbines 10 and 21. `invalid_temps` keeps the count, because a
failing sensor can itself be a symptom.

### 6. Smaller points

- Missing 10-minute steps are counted, never filled in. The longest gap is 9.5 days (event 13).
- `sensor_46` and `sensor_49` are always zero. Six energy meters repeat the power signals. All eight are left out of the model inputs.
- Wind and nacelle directions become sine and cosine. Pitch angle never wraps in this farm (range -5 to 90), so it is used as is.
- 28% of normal training rows have no power output, mostly low wind.
- Events 51 and 72 are overlapping gearbox faults on turbine 21, so the 12 faults are probably 11 independent failures.

## What this means for modelling

- With 12 faults on 5 turbines, one missed or caught fault moves the score noticeably. Results need to be reported per event, not only as an average.
- Minimum, maximum and standard-deviation columns are in bronze but unused for now, because the dataset authors warn that many are implausible.
