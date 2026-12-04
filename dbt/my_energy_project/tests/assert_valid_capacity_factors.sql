SELECT
    weather_reading_id,
    site_name,
    observed_at,
    solar_cf,
    wind_cf
FROM {{ ref('fct_renewable_generation') }}
WHERE solar_cf < 0.0
   OR solar_cf > 1.0
   OR wind_cf < 0.0
   OR wind_cf > 1.0
