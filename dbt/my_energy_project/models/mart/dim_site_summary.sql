{{ config(materialized='table') }}

SELECT
    site_name,
    region,
    MAX(latitude) AS latitude,
    MAX(longitude) AS longitude,
    COUNT(*) AS total_hours_recorded,
    MIN(observed_at) AS first_observation,
    MAX(observed_at) AS last_observation,
    ROUND(AVG(solar_cf), 4) AS avg_solar_cf,
    ROUND(AVG(wind_cf), 4) AS avg_wind_cf,
    ROUND(MAX(solar_irradiance_wm2)::numeric, 2) AS peak_irradiance_wm2,
    ROUND(MAX(wind_speed_ms)::numeric, 2) AS peak_wind_speed_ms
FROM {{ ref('fct_renewable_generation') }}
GROUP BY site_name, region
