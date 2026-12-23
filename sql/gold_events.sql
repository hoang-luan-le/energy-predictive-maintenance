-- One row per labelled event, on the turbine's aligned clock.
SELECT
    e.event_id,
    e.asset AS asset_id,
    e.event_label,
    e.event_description,
    e.event_start_id,
    e.event_end_id,
    s.time_aligned AS event_start,
    f.time_aligned AS event_end
FROM bronze_events e
JOIN silver_scada s ON s.event_id = e.event_id AND s.id = e.event_start_id
JOIN silver_scada f ON f.event_id = e.event_id AND f.id = e.event_end_id
ORDER BY e.event_id
