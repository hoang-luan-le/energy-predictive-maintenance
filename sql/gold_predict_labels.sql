-- Answers for scoring only. Kept apart from gold/predict so a model never sees them.
SELECT
    s.event_id,
    s.id,
    s.status_type_id,
    s.is_normal,
    e.event_label = 'anomaly' AND s.id BETWEEN e.event_start_id AND e.event_end_id AS is_anomaly
FROM silver_scada s
JOIN gold_events e USING (event_id)
WHERE s.train_test = 'prediction'
ORDER BY s.event_id, s.id
