# CARE to Compare dataset

Source: Fraunhofer IEE, "Wind Turbine SCADA Data For Early Fault Detection"
(CARE to Compare), Zenodo, version v6: https://zenodo.org/records/14006163/latest

Paper: Gück, Roelofs and Faulstich, "CARE to Compare: A Real-World Benchmark
Dataset for Early Fault Detection in Wind Turbine Data", Data 2024, 9, 138.
https://doi.org/10.3390/data9120138

License: CC BY-SA 4.0. The project code stays MIT; any part of this data that
the project republishes (for example a demo subset) keeps the same license and
this attribution.

## Local copy

The archive is not committed. Place it at `data/raw/care/CARE_To_Compare.zip`.

| Property | Value |
|---|---|
| Size | 5,503,439,673 bytes |
| MD5 | `2547b58c21ac8c242d13232860cf500c` |
| SHA-256 | `ca61379e98956d891041ad45c885109bd8a14199fde0688d0184a11c2d4194f1` |
| Entries | 103 files, 19.99 GB uncompressed; all CRC checks pass |
| Checked | 2026-12-21; MD5 matches the Zenodo v6 record |

## Contents

Each wind farm folder (`Wind Farm A`, `B`, `C`) holds:

- `datasets/<event_id>.csv`: one turbine's 10-minute SCADA time series with a
  training period and a prediction period containing one event. Semicolon
  separated. Columns: `time_stamp`, `asset_id`, `id`, `train_test`,
  `status_type_id`, then `sensor_<n>_avg` (plus `_min`, `_max`, `_std` for
  some sensors).
- `event_info.csv`: one row per event (`asset`, `event_id`, `event_label`
  anomaly/normal, start/end timestamps and row ids, root-cause description).
- `feature_description.csv`: sensor name, statistics available, description,
  unit, and whether it is an angle or counter.

Status IDs: 0 normal operation, 1 derated, 2 idling, 3 service, 4 downtime,
5 other. 0 and 2 count as normal operation.

In Wind Farm A, status 4 does not mean the turbine stopped. It marks the days
around each logged fault and must never be used as a model input.

Wind Farm A (first scope): 5 turbines, 22 datasets (12 anomaly, 10 normal),
86 features, about 803 MB uncompressed. Sensor descriptions are in plain
language, for example gearbox bearing and oil temperatures, generator bearing
temperatures, hydraulic oil temperature and transformer phase temperatures.
