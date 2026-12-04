{{ config(materialized='view') }}

WITH source_data AS (
    SELECT
        site_name,
        region,
        latitude,
        longitude,
        timestamp AS observed_at,
        COALESCE(temperature_2m, 25.0) AS temperature_c,
        GREATEST(0.0, COALESCE(shortwave_radiation, 0.0)) AS solar_irradiance_wm2,
        GREATEST(0.0, COALESCE(wind_speed_10m, 0.0)) AS wind_speed_ms
    FROM {{ source('raw_weather_data', 'hourly_weather') }}
),

deduplicated AS (
    SELECT
        *,
        ROW_NUMBER() OVER (
            PARTITION BY site_name, observed_at
            ORDER BY observed_at DESC
        ) AS row_num
    FROM source_data
)

SELECT
    md5(site_name || '-' || observed_at::text) AS weather_reading_id,
    site_name,
    region,
    latitude,
    longitude,
    observed_at,
    temperature_c,
    solar_irradiance_wm2,
    wind_speed_ms
FROM deduplicated
WHERE row_num = 1
