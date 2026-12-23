-- One output row per source row. Nothing is dropped or filled in:
-- problems become NULLs or flags that later steps can filter on.
SELECT
    event_id,
    asset_id,
    id,
    train_test,
    time_stamp,
    -- Two source files run on a clock one day ahead of the turbine's other files.
    time_stamp - to_days(coalesce(shift_days, 0)) AS time_aligned,
    status_type_id,
    status_type_id IN (0, 2) AS is_normal,
    -- 10-minute steps missing between the previous row and this one.
    coalesce(
        date_diff('minute', lag(time_stamp) OVER (PARTITION BY event_id ORDER BY id), time_stamp) // 10 - 1,
        0
    )::INTEGER AS missing_steps_before,
    {invalid_temps} AS invalid_temps,
    {tag_columns}
FROM bronze_scada
LEFT JOIN clock_shift USING (event_id)
