from datetime import datetime, timedelta
from airflow.sdk import DAG
from airflow.providers.standard.operators.bash import BashOperator

default_args = {
    "owner": "hyduc",
    "depends_on_past": False,
    "retries": 1,
    "retry_delay": timedelta(minutes=2),
}

with DAG(
    dag_id="renewable_weather_elt_pipeline",
    default_args=default_args,
    description="Ingest Open-Meteo weather data into Postgres and run dbt",
    schedule="@hourly",
    start_date=datetime(2026, 1, 1),
    catchup=False,
    tags=["energy", "weather", "dlt", "dbt"],
) as dag:

    ingest_weather = BashOperator(
        task_id="ingest_open_meteo_weather",
        bash_command="python /opt/airflow/src/data_pipeline_for_renewables_energy/ingest.py",
    )

    run_dbt = BashOperator(
        task_id="run_dbt_models",
        bash_command="docker start -a dbt",
    )

    ingest_weather >> run_dbt
