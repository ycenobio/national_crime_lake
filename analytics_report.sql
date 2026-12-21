-- ============================================================================
-- NATIONAL CRIME LAKE: 5-CITY CROSS-JURISDICTION ANALYTICAL REPORT
-- ============================================================================

-- 1. TOP 3 OFFENSE CATEGORIES PER JURISDICTION (DENSE_RANK WINDOW FUNCTION)
WITH city_offenses AS (
    SELECT
        city,
        state_code,
        normalized_category,
        COUNT(*) AS incident_count,
        SUM(COUNT(*)) OVER (PARTITION BY city) AS city_total
    FROM v_normalized_crime_incidents
    GROUP BY city, state_code, normalized_category
),
ranked AS (
    SELECT
        city,
        state_code,
        normalized_category,
        incident_count,
        ROUND((incident_count / city_total) * 100, 1) AS pct_of_city,
        DENSE_RANK() OVER (PARTITION BY city ORDER BY incident_count DESC) AS rank_in_city
    FROM city_offenses
)
SELECT city, state_code, rank_in_city, normalized_category, incident_count, pct_of_city
FROM ranked
WHERE rank_in_city <= 3
ORDER BY city, rank_in_city;

-- 2. TOP 3 NORMALIZED SECTORS / DISTRICTS / BOROUGHS PER CITY
WITH area_counts AS (
    SELECT
        city,
        normalized_area,
        COUNT(*) AS total_incidents,
        DENSE_RANK() OVER (PARTITION BY city ORDER BY COUNT(*) DESC) AS area_rank
    FROM v_normalized_crime_incidents
    WHERE normalized_area != 'Chicago Street Block (Legacy)'
    GROUP BY city, normalized_area
)
SELECT city, area_rank, normalized_area, total_incidents
FROM area_counts
WHERE area_rank <= 3
ORDER BY city, area_rank;

-- 3. STANDARDIZED DISPOSITION / CLEARANCE DISTRIBUTION ACROSS ALL 5 CITIES
SELECT
    city,
    normalized_status,
    COUNT(*) AS incident_count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (PARTITION BY city), 1) AS status_pct
FROM v_normalized_crime_incidents
GROUP BY city, normalized_status
ORDER BY city, incident_count DESC;
