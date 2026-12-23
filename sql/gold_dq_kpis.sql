-- One data-quality row per event, for the report and Power BI.
WITH shared AS (
    SELECT asset_id, time_aligned FROM silver_scada GROUP BY ALL HAVING count(*) > 1
)
SELECT
    s.event_id,
    s.asset_id,
    any_value(e.event_label) AS event_label,
    count(*) AS source_rows,
    count(*) FILTER (train_test = 'train') AS train_rows,
    count(*) FILTER (train_test = 'train' AND is_normal) AS train_normal_rows,
    count(*) FILTER (train_test = 'prediction') AS prediction_rows,
    count(*) FILTER (missing_steps_before > 0) AS gaps,
    sum(missing_steps_before)::BIGINT AS missing_steps,
    round(max(missing_steps_before) / 6, 1) AS longest_gap_hours,
    count(*) FILTER (invalid_temps > 0) AS rows_with_invalid_temps,
    count(shared.asset_id) AS rows_shared_with_other_events
FROM silver_scada s
JOIN gold_events e USING (event_id)
LEFT JOIN shared ON shared.asset_id = s.asset_id AND shared.time_aligned = s.time_aligned
GROUP BY s.event_id, s.asset_id
ORDER BY s.event_id
