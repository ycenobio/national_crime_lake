CREATE OR REPLACE VIEW v_normalized_crime_incidents AS
SELECT
    id,
    source_agency,
    external_incident_id,
    city,
    state_code,
    occurred_at,
    reported_at,
    UPPER(TRIM(crime_category)) AS normalized_category,
    crime_description,
    CASE
        WHEN city = 'Chicago' AND location_area REGEXP '^[0-9]{3}XX ' THEN 'Chicago Street Block (Legacy)'
        WHEN location_area IS NULL OR TRIM(location_area) IN ('', '-') THEN 'UNSPECIFIED'
        ELSE TRIM(location_area)
    END AS normalized_area,
    latitude,
    longitude,
    status AS raw_status,
    CASE
        WHEN UPPER(TRIM(status)) IN ('ARREST_MADE', 'ADULT ARREST', 'JUV ARREST', 'CLEARED_BY_ARREST', 'CLEARED_BY_EXCEPTION')
            THEN 'ARREST_OR_CLEARED'
        WHEN UPPER(TRIM(status)) IN ('OPEN', 'INVEST CONT', 'NOT_CLEARED', 'ADULT OTHER')
            THEN 'OPEN_INVESTIGATION'
        WHEN UPPER(TRIM(status)) = 'ATTEMPTED'
            THEN 'ATTEMPTED'
        ELSE 'REPORTED_COMPLETED'
    END AS normalized_status,
    ingested_at
FROM crime_incidents;
