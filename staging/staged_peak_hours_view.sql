-- RFC-20261221-002: Staged Production View (Authored by Yovanny Cenobio)
CREATE OR REPLACE VIEW v_city_peak_hours AS
SELECT
    city,
    state_code,
    HOUR(occurred_at) AS hour_24h,
    COUNT(*) AS incident_count,
    DENSE_RANK() OVER (PARTITION BY city ORDER BY COUNT(*) DESC) AS hour_rank
FROM v_normalized_crime_incidents
WHERE occurred_at IS NOT NULL
GROUP BY city, state_code, HOUR(occurred_at);

GRANT SELECT ON national_crime_lake.v_city_peak_hours TO 'crime_app'@'localhost';
FLUSH PRIVILEGES;
