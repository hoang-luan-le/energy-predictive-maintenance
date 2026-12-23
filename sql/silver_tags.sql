-- Historian layout: one row per turbine, tag and timestamp.
-- Source files of one turbine overlap, so shared readings are kept once.
-- UNPIVOT skips NULLs, as a historian stores no row for a missing reading.
SELECT asset_id, tag, time_aligned AS time_stamp, value
FROM (
    UNPIVOT (SELECT DISTINCT asset_id, time_aligned, {tags} FROM silver_scada)
    ON {tags}
    INTO NAME tag VALUE value
)
ORDER BY asset_id, tag, time_stamp
