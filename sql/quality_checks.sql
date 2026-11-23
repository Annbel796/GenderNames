-- Illustrative ANSI-style SQL; replace table names for your own local engine.
-- original_synthetic(record_id, fullname, known_gender)
-- external_enriched(record_id, fullname, external_gender)
SELECT
    COUNT(*) AS total_records,
    SUM(CASE WHEN e.external_gender IN (1, 2) THEN 1 ELSE 0 END) AS classified_records,
    SUM(CASE WHEN e.external_gender IN (1, 2) AND e.external_gender <> o.known_gender THEN 1 ELSE 0 END) AS mismatches,
    1.0 * SUM(CASE WHEN e.external_gender IN (1, 2) THEN 1 ELSE 0 END)
      / NULLIF(COUNT(*), 0) AS coverage,
    1.0 * SUM(CASE WHEN e.external_gender = o.known_gender THEN 1 ELSE 0 END)
      / NULLIF(SUM(CASE WHEN e.external_gender IN (1, 2) THEN 1 ELSE 0 END), 0) AS accuracy_on_classified
FROM original_synthetic o
LEFT JOIN external_enriched e ON o.record_id = e.record_id;
