{{
    config(
        materialized='incremental',
        unique_key='weather_reading_id',
        incremental_strategy='merge'
    )
}}

WITH weather AS (
    SELECT * FROM {{ ref('stg_weather_hourly') }}
    {% if is_incremental() %}
        WHERE observed_at >= (SELECT MAX(observed_at) - INTERVAL '24 hours' FROM {{ this }})
    {% endif %}
)

SELECT
    weather_reading_id,
    site_name,
    region,
    latitude,
    longitude,
    observed_at,
    temperature_c,
    solar_irradiance_wm2,
    wind_speed_ms,
    ROUND({{ calc_solar_cf('solar_irradiance_wm2', 'temperature_c') }}::numeric, 4) AS solar_cf,
    ROUND({{ calc_wind_cf('wind_speed_ms') }}::numeric, 4) AS wind_cf
FROM weather
