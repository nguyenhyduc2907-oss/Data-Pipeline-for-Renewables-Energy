{% macro calc_solar_cf(irradiance_col, temp_col) %}
    -- Standard PV model: 1000 W/m2 STC irradiance with -0.4%/°C temperature derating above 25°C
    LEAST(
        1.0,
        GREATEST(
            0.0,
            ({{ irradiance_col }} / 1000.0) * (1.0 - 0.004 * GREATEST(0.0, {{ temp_col }} - 25.0))
        )
    )
{% endmacro %}

{% macro calc_wind_cf(wind_speed_col, cut_in=3.0, rated=12.0, cut_out=25.0) %}
    -- Piecewise cubic turbine power curve (wind speed in m/s)
    CASE
        WHEN {{ wind_speed_col }} < {{ cut_in }} OR {{ wind_speed_col }} >= {{ cut_out }} THEN 0.0
        WHEN {{ wind_speed_col }} >= {{ rated }} THEN 1.0
        ELSE POWER(
            ({{ wind_speed_col }} - {{ cut_in }}) / ({{ rated }} - {{ cut_in }}),
            3
        )
    END
{% endmacro %}
