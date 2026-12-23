"""Build the CARE Wind Farm A lake: bronze -> silver -> gold.

Usage: python -m src.pipeline bronze|silver|gold|build

Each layer is written to a temporary folder, checked, and only then swapped in,
so a failed check leaves the previous version untouched. The database connection
closes before the swap because Windows cannot rename a folder with open files.
"""

import argparse
from contextlib import contextmanager
import csv
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import zipfile

import duckdb

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "data/raw/care/CARE_To_Compare.zip"
LAKE = ROOT / "data/lake"
SQL = ROOT / "sql"
TAGS_FILE = ROOT / "configs/farm_a_tags.csv"
FARM_FOLDER = "CARE_To_Compare/Wind Farm A/"

# Events whose clock runs ahead of the turbine's other files, in days. Found by
# matching identical readings; the silver "conflicting readings" check proves it.
CLOCK_SHIFT_DAYS = {40: 1, 71: 1}
# 205 C is the sensors' fault code, and averages that include it land just below.
# The highest plausible reading in the farm is 150 C.
MAX_TEMPERATURE = 150
ID_COLUMNS = {"time_stamp": "TIMESTAMP", "asset_id": "INTEGER", "id": "BIGINT",
              "train_test": "VARCHAR", "status_type_id": "INTEGER"}


class DataCheckError(ValueError):
    """A layer broke one of its rules, so it was not published."""


def expect_zero(con, rule: str, query: str) -> None:
    count = con.sql(query).fetchone()[0]
    if count:
        raise DataCheckError(f"{rule}: {count:,} violation(s)")


def load_tags() -> list[dict]:
    with open(TAGS_FILE, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def parquet(path: Path) -> str:
    return f"read_parquet('{path.as_posix()}', hive_partitioning = true)"


def write(con, query: str, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    con.sql(f"COPY ({query}) TO '{path.as_posix()}' (FORMAT parquet, COMPRESSION zstd)")


def sql_file(name: str, **values: str) -> str:
    return (SQL / f"{name}.sql").read_text(encoding="utf-8").format(**values)


@contextmanager
def publish(lake: Path, layer: str):
    """Yield a staging folder and replace the layer only if the block succeeds."""
    staging, final = lake / f"_staging_{layer}", lake / layer
    shutil.rmtree(staging, ignore_errors=True)
    staging.mkdir(parents=True)
    try:
        yield staging
        if final.exists():
            shutil.rmtree(final)
        staging.rename(final)
    finally:
        shutil.rmtree(staging, ignore_errors=True)


def write_manifest(con, folder: Path, **details) -> None:
    """Record what was built, so a model can be traced to its data."""
    tables = {}
    for table in sorted(path for path in folder.iterdir() if path.is_dir()):
        source = parquet(table / "**/*.parquet")
        tables[table.name] = {
            "rows": con.sql(f"SELECT count(*) FROM {source}").fetchone()[0],
            "columns": con.sql(f"SELECT * FROM {source} LIMIT 0").columns,
        }
    (folder / "manifest.json").write_text(
        json.dumps({**details, "tables": tables}, indent=2) + "\n", encoding="utf-8")


def build_bronze(archive: Path, lake: Path) -> None:
    """Copy each source CSV to Parquet with its values unchanged."""
    with archive.open("rb") as handle:
        digest = hashlib.sha256()
        while block := handle.read(1 << 24):
            digest.update(block)
    with (publish(lake, "bronze") as out, duckdb.connect() as con,
          zipfile.ZipFile(archive) as source, tempfile.TemporaryDirectory() as temporary):
        csv_path = Path(temporary) / "source.csv"

        def extract(name: str) -> str:
            with source.open(FARM_FOLDER + name) as packed, csv_path.open("wb") as plain:
                shutil.copyfileobj(packed, plain)
            return f"'{csv_path.as_posix()}', delim = ';', header = true"

        for table in ("event_info", "feature_description"):
            write(con, f"SELECT * FROM read_csv({extract(table + '.csv')})",
                  out / table / "data.parquet")
        events = [row[0] for row in con.sql(
            f"SELECT event_id FROM {parquet(out / 'event_info/data.parquet')} ORDER BY 1").fetchall()]
        for event_id in events:
            options = extract(f"datasets/{event_id}.csv")
            with csv_path.open("rb") as plain:
                header = plain.readline().decode("utf-8").strip().split(";")
                source_rows = sum(1 for line in plain if line.strip())
            # Explicit types make a malformed value fail here instead of becoming text.
            types = {name: ID_COLUMNS.get(name, "DOUBLE") for name in header}
            target = out / f"scada/event_id={event_id}/data.parquet"
            write(con, f"SELECT * FROM read_csv({options}, columns = {types})", target)
            expect_zero(con, f"Event {event_id}: rows lost in conversion",
                        f"SELECT abs(count(*) - {source_rows}) FROM {parquet(target)}")
        write_manifest(con, out, archive=archive.name, archive_sha256=digest.hexdigest())


def build_silver(lake: Path) -> None:
    """Clean the readings and store them in wide and historian layouts."""
    with publish(lake, "silver") as out, duckdb.connect() as con:
        tags = load_tags()
        names = [tag["tag"] for tag in tags]
        bronze = lake / "bronze"
        con.sql(f"CREATE VIEW bronze_scada AS SELECT * FROM {parquet(bronze / 'scada/*/data.parquet')}")
        con.sql(f"CREATE VIEW bronze_events AS SELECT * FROM {parquet(bronze / 'event_info/data.parquet')}")
        # The source file lost its degree signs to an encoding error.
        con.sql(f"""CREATE TABLE features AS SELECT * REPLACE (replace(unit, chr(65533), '°') AS unit)
                    FROM {parquet(bronze / 'feature_description/data.parquet')}""")
        con.sql("CREATE TABLE clock_shift (event_id BIGINT, shift_days INTEGER)")
        con.executemany("INSERT INTO clock_shift VALUES (?, ?)", list(CLOCK_SHIFT_DAYS.items()))
        con.sql(f"CREATE TABLE tags AS SELECT * FROM read_csv('{TAGS_FILE.as_posix()}')")
        expect_zero(con, "configs/farm_a_tags.csv does not match the source sensors",
                    "SELECT count(*) FROM features FULL JOIN tags ON sensor_name = tag "
                    "WHERE tag IS NULL OR sensor_name IS NULL")

        source_columns = set(con.sql("SELECT * FROM bronze_scada LIMIT 0").columns)
        source_of = {name: f"{name}_avg" if f"{name}_avg" in source_columns else name for name in names}
        temperatures = {row[0] for row in con.sql(
            "SELECT sensor_name FROM features WHERE unit = '°C'").fetchall()}
        tag_columns = [
            f"CASE WHEN {source_of[name]} <= {MAX_TEMPERATURE} THEN {source_of[name]} END AS {name}"
            if name in temperatures else f"{source_of[name]} AS {name}" for name in names]
        invalid_temps = " + ".join(
            f"coalesce({source_of[name]} > {MAX_TEMPERATURE}, false)::INTEGER"
            for name in names if name in temperatures)

        write(con, sql_file("silver_scada", invalid_temps=invalid_temps,
                            tag_columns=",\n    ".join(tag_columns)), out / "scada/data.parquet")
        con.sql(f"CREATE VIEW silver_scada AS SELECT * FROM {parquet(out / 'scada/data.parquet')}")
        expect_zero(con, "Rows lost between bronze and silver",
                    "SELECT abs((SELECT count(*) FROM bronze_scada) - (SELECT count(*) FROM silver_scada))")
        expect_zero(con, "Duplicate row ids",
                    "SELECT count(*) - count(DISTINCT (event_id, id)) FROM silver_scada")
        expect_zero(con, "Timestamps out of order or off the 10-minute grid",
                    "SELECT count(*) FROM silver_scada "
                    "WHERE missing_steps_before < 0 OR epoch(time_stamp) % 600 <> 0")
        expect_zero(con, "Readings from a different turbine than the event log says",
                    "SELECT count(*) FROM silver_scada s LEFT JOIN bronze_events e USING (event_id) "
                    "WHERE e.asset IS DISTINCT FROM s.asset_id")
        # Overlapping files must agree on every value once their clocks are aligned.
        expect_zero(con, "Conflicting readings for one turbine and time",
                    f"""SELECT count(*) FROM (
                            SELECT asset_id, time_aligned
                            FROM (SELECT DISTINCT asset_id, time_aligned, status_type_id, {', '.join(names)}
                                  FROM silver_scada)
                            GROUP BY ALL HAVING count(*) > 1)""")

        write(con, sql_file("silver_tags", tags=", ".join(names)), out / "tags/data.parquet")
        write(con, """SELECT 'A' AS farm, asset_id, component, tag, description, unit,
                             is_angle, model_input, note
                      FROM tags JOIN features ON sensor_name = tag
                      CROSS JOIN (SELECT DISTINCT asset AS asset_id FROM bronze_events)
                      ORDER BY asset_id, component, tag""", out / "asset_hierarchy/data.parquet")
        write_manifest(con, out)


def build_gold(lake: Path) -> None:
    """Write model-ready features, labels, events and data-quality numbers."""
    with publish(lake, "gold") as out, duckdb.connect() as con:
        features = []
        for tag in load_tags():
            name = tag["tag"]
            if tag["model_input"] == "value":
                features.append(name)
            elif tag["model_input"] == "circular":  # 359 and 1 degrees must be close together
                features += [f"sin(radians({name})) AS {name}_sin", f"cos(radians({name})) AS {name}_cos"]
        columns = ",\n    ".join(features)
        con.sql(f"CREATE VIEW silver_scada AS SELECT * FROM {parquet(lake / 'silver/scada/data.parquet')}")
        con.sql(f"CREATE VIEW bronze_events AS SELECT * FROM {parquet(lake / 'bronze/event_info/data.parquet')}")

        def table(name: str, query: str) -> None:
            write(con, query, out / name / "data.parquet")
            con.sql(f"CREATE VIEW gold_{name} AS SELECT * FROM {parquet(out / name / 'data.parquet')}")

        table("events", sql_file("gold_events"))
        expect_zero(con, "Event start or end does not match its row id",
                    """SELECT (SELECT count(*) FROM bronze_events) - count(*)
                       FROM bronze_events e
                       JOIN silver_scada s ON s.event_id = e.event_id AND s.id = e.event_start_id
                       JOIN silver_scada f ON f.event_id = e.event_id AND f.id = e.event_end_id
                       WHERE s.time_stamp = e.event_start AND f.time_stamp = e.event_end
                         AND s.train_test = 'prediction' AND f.train_test = 'prediction'""")
        table("train_normal", sql_file("gold_features", features=columns,
                                       rows="s.train_test = 'train' AND s.is_normal"))
        # in_known_fault would hand the model the answer for these rows.
        table("predict", "SELECT * EXCLUDE (in_known_fault) FROM (" + sql_file(
            "gold_features", features=columns, rows="s.train_test = 'prediction'") + ")")
        table("predict_labels", sql_file("gold_predict_labels"))
        table("dq_kpis", sql_file("gold_dq_kpis"))
        expect_zero(con, "Prediction rows and labels do not line up",
                    """SELECT count(*) FROM gold_predict p FULL JOIN gold_predict_labels l USING (event_id, id)
                       WHERE p.asset_id IS NULL OR l.is_normal IS NULL""")
        expect_zero(con, "Events without normal training rows",
                    "SELECT count(*) FROM gold_events WHERE event_id NOT IN "
                    "(SELECT event_id FROM gold_train_normal)")
        write_manifest(con, out)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("layer", choices=["bronze", "silver", "gold", "build"])
    layer = parser.parse_args().layer
    if layer in ("bronze", "build"):
        build_bronze(ARCHIVE, LAKE)
        print("bronze ready", flush=True)
    if layer in ("silver", "build"):
        build_silver(LAKE)
        print("silver ready", flush=True)
    if layer in ("gold", "build"):
        build_gold(LAKE)
        print("gold ready", flush=True)


if __name__ == "__main__":
    main()
