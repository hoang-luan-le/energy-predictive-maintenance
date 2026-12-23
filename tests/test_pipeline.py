"""Lake build on a tiny archive that carries the defects found in the real one."""

from datetime import datetime, timedelta
import json
import zipfile

import duckdb
import pytest

from src.pipeline import (FARM_FOLDER, DataCheckError, build_bronze, build_gold,
                          build_silver, load_tags)

TAGS = [tag["tag"] for tag in load_tags()]
START = datetime(2022, 1, 1)
# (event, turbine, label, first step, clock shift in days). Events 0 and 71 are the
# same turbine and overlap for 20 steps; 71 runs one day ahead, as in the source.
EVENTS = [(0, 0, "anomaly", 0, 0), (71, 0, "normal", 20, 1), (3, 10, "normal", 0, 0)]
STEPS, TRAIN_STEPS = 40, 30


def column(tag):
    return tag if tag in {f"sensor_{n}" for n in range(44, 52)} else f"{tag}_avg"


def dataset(turbine, first, shift, edit):
    """Rows depend only on turbine and real time, so overlapping files agree."""
    rows = []
    for index in range(STEPS):
        step = first + index
        row = {"time_stamp": START + timedelta(minutes=10 * step, days=shift),
               "asset_id": turbine, "id": index,
               "train_test": "train" if index < TRAIN_STEPS else "prediction",
               "status_type_id": 4 if step in (5, 35) else 0}
        row.update({column(tag): 20 + turbine + (step + n) % 7 for n, tag in enumerate(TAGS)})
        rows.append(edit(step, row))
    return "\n".join([";".join(rows[0])] + [";".join(str(v) for v in r.values()) for r in rows]) + "\n"


def make_archive(path, edit=lambda event, step, row: row):
    info = ["asset;event_id;event_label;event_start;event_start_id;event_end;event_end_id;event_description"]
    with zipfile.ZipFile(path, "w") as archive:
        for event, turbine, label, first, shift in EVENTS:
            archive.writestr(f"{FARM_FOLDER}datasets/{event}.csv",
                             dataset(turbine, first, shift, lambda s, r: edit(event, s, r)))
            at = [START + timedelta(minutes=10 * (first + i), days=shift) for i in (32, 38)]
            info.append(f"{turbine};{event};{label};{at[0]};32;{at[1]};38;")
        archive.writestr(FARM_FOLDER + "event_info.csv", "\n".join(info) + "\n")
        archive.writestr(FARM_FOLDER + "feature_description.csv", "\n".join(
            ["sensor_name;statistics_type;description;unit;is_angle;is_counter"]
            + [f"{tag};average;test;{chr(65533) + 'C' if tag == 'sensor_14' else 'kW'};False;False"
               for tag in TAGS]) + "\n")
    return path


def build(tmp_path, edit=lambda event, step, row: row):
    lake = tmp_path / "lake"
    build_bronze(make_archive(tmp_path / "care.zip", edit), lake)
    build_silver(lake)
    build_gold(lake)
    return lake


def query(lake, table, sql):
    return duckdb.sql(sql.format(t=f"'{(lake / table).as_posix()}/data.parquet'")).fetchall()


def test_clean_build_keeps_rows_and_separates_labels(tmp_path):
    lake = build(tmp_path)
    assert query(lake, "silver/scada", "SELECT count(*) FROM {t}") == [(120,)]
    # Turbine 0 has 60 distinct steps across two overlapping files, turbine 10 has 40.
    assert query(lake, "silver/tags", "SELECT asset_id, count(DISTINCT time_stamp), count(*) "
                 "FROM {t} GROUP BY 1 ORDER BY 1") == [(0, 60, 60 * len(TAGS)), (10, 40, 40 * len(TAGS))]
    assert query(lake, "gold/predict", "SELECT count(*) FROM {t}") == [(30,)]
    assert query(lake, "gold/predict_labels", "SELECT count(*) FILTER (is_anomaly) FROM {t}") == [(7,)]
    columns = {name: duckdb.sql(f"SELECT * FROM '{(lake / 'gold' / name).as_posix()}/data.parquet'").columns
               for name in ("train_normal", "predict")}
    assert [c for c in columns["train_normal"] if c != "in_known_fault"] == columns["predict"]
    assert not {"status_type_id", "is_normal", "in_known_fault", "train_test"} & set(columns["predict"])
    manifest = json.loads((lake / "gold/manifest.json").read_text(encoding="utf-8"))
    assert manifest["tables"]["predict"]["rows"] == 30


def test_training_rows_are_normal_and_other_files_faults_are_flagged(tmp_path):
    lake = build(tmp_path)
    # Event 71 trains on steps 20-49. Step 35 is downtime; 32-38 is event 0's fault.
    assert query(lake, "gold/train_normal", "SELECT count(*), count(*) FILTER (in_known_fault) "
                 "FROM {t} WHERE event_id = 71") == [(29, 6)]


def test_fault_code_temperature_becomes_missing(tmp_path):
    def edit(event, step, row):
        if event == 3 and step in (2, 3):
            row["sensor_14_avg"] = 205.0 if step == 2 else 150.0
        return row

    lake = build(tmp_path, edit)
    assert query(lake, "silver/scada", "SELECT sensor_14, invalid_temps FROM {t} "
                 "WHERE event_id = 3 AND id IN (2, 3) ORDER BY id") == [(None, 1), (150.0, 0)]
    assert query(lake, "silver/tags", "SELECT count(*) FROM {t} "
                 "WHERE asset_id = 10 AND tag = 'sensor_14'") == [(39,)]


def test_conflicting_overlap_stops_the_build_and_keeps_the_old_layer(tmp_path):
    lake = build(tmp_path)
    before = (lake / "silver/manifest.json").read_bytes()

    def edit(event, step, row):
        if event == 71 and step == 25:
            row["sensor_11_avg"] = 99.0
        return row

    build_bronze(make_archive(tmp_path / "bad.zip", edit), lake)
    with pytest.raises(DataCheckError, match="Conflicting readings"):
        build_silver(lake)
    assert (lake / "silver/manifest.json").read_bytes() == before
    assert not list(lake.glob("_staging_*"))


def test_malformed_reading_fails_in_bronze(tmp_path):
    def edit(event, step, row):
        if event == 0 and step == 1:
            row["sensor_11_avg"] = "broken"
        return row

    with pytest.raises(duckdb.Error):
        build_bronze(make_archive(tmp_path / "care.zip", edit), tmp_path / "lake")
    assert not (tmp_path / "lake/bronze").exists()


def test_missing_steps_are_counted_not_filled(tmp_path):
    def edit(event, step, row):
        if event == 3 and step >= 10:
            row["time_stamp"] += timedelta(minutes=30)
        return row

    archive = make_archive(tmp_path / "care.zip", edit)
    lake = tmp_path / "lake"
    build_bronze(archive, lake)
    build_silver(lake)
    assert query(lake, "silver/scada", "SELECT id, missing_steps_before FROM {t} "
                 "WHERE event_id = 3 AND missing_steps_before > 0") == [(10, 3)]
