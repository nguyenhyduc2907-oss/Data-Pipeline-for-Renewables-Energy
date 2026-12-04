import os
#import requests_cache
import requests
import dlt
from dotenv import load_dotenv
from typing import Iterator, Dict, Any

#session = requests_cache.CachedSession(".cache/open_meteo_cache", expire_after=3600)  # Cache for 1 hour

load_dotenv()
OPEN_METEO_URL = os.environ.get("API_URL")

SITES = [
    {"site_name": "Ninh Thuan Solar & Wind Hub", "region": "South Central", "lat": 11.5648, "lon": 108.9886},
    {"site_name": "Bac Lieu Coastal Wind", "region": "Mekong Delta", "lat": 9.2940, "lon": 105.7216},
    {"site_name": "Gia Lai Highland Hybrid", "region": "Central Highlands", "lat": 13.9833, "lon": 108.0000},
    {"site_name": "Dong Nai Industrial Solar", "region": "Southeast", "lat": 10.9453, "lon": 106.8243},
    {"site_name": "Hanoi Northern Grid", "region": "Red River Delta", "lat": 21.0285, "lon": 105.8542},
]


@dlt.resource(
    name="hourly_weather",
    write_disposition="merge",
    primary_key=["site_name", "timestamp"],
)
def fetch_open_meteo_hourly() -> Iterator[Dict[str, Any]]:
    """Fetch 3 past days + 7 forecast days of hourly solar and wind metrics."""
    for site in SITES:
        params = {
            "latitude": site["lat"],
            "longitude": site["lon"],
            "hourly": ",".join([
                "temperature_2m",
                "cloud_cover",
                "shortwave_radiation",
                "direct_normal_irradiance",
                "wind_speed_10m",
                "wind_speed_100m",
            ]),
            "wind_speed_unit": "ms",
            "timezone": "Asia/Ho_Chi_Minh",
            "past_days": 3,
            "forecast_days": 7,
        }
        # response = session.get(OPEN_METEO_URL, params=params, timeout=30)
        response = requests.get(OPEN_METEO_URL, params=params, timeout=30)
        response.raise_for_status()
        payload = response.json()
        hourly = payload["hourly"]

        for idx, ts in enumerate(hourly["time"]):
            yield {
                "site_name": site["site_name"],
                "region": site["region"],
                "latitude": site["lat"],
                "longitude": site["lon"],
                "timestamp": ts,
                "temperature_2m": hourly["temperature_2m"][idx],
                "cloud_cover": hourly["cloud_cover"][idx],
                "shortwave_radiation": hourly["shortwave_radiation"][idx],
                "direct_normal_irradiance": hourly["direct_normal_irradiance"][idx],
                "wind_speed_10m": hourly["wind_speed_10m"][idx],
                "wind_speed_100m": hourly["wind_speed_100m"][idx],
            }


def run_ingestion() -> None:
    pg_user = os.environ.get("POSTGRES_USER")
    pg_password = os.environ.get("POSTGRES_PASSWORD")
    pg_host = os.environ.get("POSTGRES_HOST")
    pg_port = os.environ.get("POSTGRES_PORT")
    pg_database = os.environ.get("POSTGRES_DB")

    connection_url = f"postgresql://{pg_user}:{pg_password}@{pg_host}:{pg_port}/{pg_database}"

    pipeline = dlt.pipeline(
        pipeline_name="open_meteo_data_ingestion",
        destination=dlt.destinations.postgres(credentials=connection_url),
        dataset_name="raw_weather_data",
    )

    load_info = pipeline.run(fetch_open_meteo_hourly())
    print(load_info)

if __name__ == "__main__":
    run_ingestion()