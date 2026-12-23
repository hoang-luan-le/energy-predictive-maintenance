-- Model inputs. Used for both training and prediction rows so they cannot differ.
-- status_type_id is left out on purpose: inside fault windows it reveals the label.
SELECT
    s.event_id,
    s.asset_id,
    s.id,
    s.time_stamp,
    -- Inside a logged fault of this turbine, possibly one from another file.
    EXISTS (
        SELECT 1 FROM gold_events e
        WHERE e.asset_id = s.asset_id
          AND e.event_label = 'anomaly'
          AND s.time_aligned BETWEEN e.event_start AND e.event_end
    ) AS in_known_fault,
    {features}
FROM silver_scada s
WHERE {rows}
ORDER BY s.event_id, s.id
