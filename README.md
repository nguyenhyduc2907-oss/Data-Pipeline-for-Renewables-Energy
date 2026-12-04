# ☀️💨 Renewable Energy & Weather Analytics Pipeline

An end-to-end data engineering, analytics, and linear grid optimization pipeline that ingests hourly meteorological forecasts across **5 renewable energy hubs in Vietnam**, transforms weather metrics into physical solar and wind capacity factors using **dbt**, orchestrates hourly updates via **Apache Airflow**, and simulates battery storage dispatch with **PyPSA** and **Streamlit**.

---

## 🏗️ Architecture & Tech Stack

```text
Open-Meteo API ──▶ dlt (Python) ──▶ PostgreSQL (raw_weather_data)
                                           │
                                           ▼
                                  dbt Core (Staging & Marts)
                                  ├── stg_weather_hourly (View)
                                  ├── fct_renewable_generation (Incremental)
                                  └── dim_site_summary (Table)
                                           │
                      ┌────────────────────┴────────────────────┐
                      ▼                                         ▼
           dbt Docs (Port 8081)               Streamlit + Plotly + PyPSA (Port 8501)
        (Lineage & Data Catalog)             (Capacity Scaling & HiGHS LP Dispatch)
```

* **Ingestion:** Python, `dlt` (`write_disposition="merge"`), Open-Meteo API
* **Data Warehouse & Modeling:** PostgreSQL 16, `dbt-postgres` (custom Jinja physics macros, incremental models, two-tier data quality tests, persisted column docs)
* **Orchestration:** Apache Airflow 3 (`@hourly` DAG)
* **Optimization & Visualization:** Streamlit, Plotly Express, PyPSA, HiGHS LP Solver
* **Infrastructure:** Docker Compose, `uv`

---

## 📍 Tracked Vietnam Renewable Sites

| Site Name | Region | Coordinates | Primary Resource |
| :--- | :--- | :--- | :--- |
| **Ninh Thuan Solar & Wind Hub** | South Central | `11.5648, 108.9886` | Hybrid Solar & Wind |
| **Bac Lieu Coastal Wind** | Mekong Delta | `9.2940, 105.7216` | Onshore / Nearshore Wind |
| **Gia Lai Highland Hybrid** | Central Highlands | `13.9833, 108.0000` | Highland Wind & Solar |
| **Dong Nai Industrial Solar** | Southeast | `10.9453, 106.8243` | Utility Solar PV |
| **Hanoi Northern Grid** | Red River Delta | `21.0285, 105.8542` | Grid Demand Benchmark |

---

## 🚀 Quickstart (Docker Compose)

### 1. Configure Environment & dbt Profile
Create a `.env` file in the repository root:
```env
API_URL=https://open-meteo.com
POSTGRES_USER=postgres_user
POSTGRES_PASSWORD=postgres_password
POSTGRES_HOST=db
POSTGRES_PORT=5432
POSTGRES_DB=postgres_db
```

Create `.dbt/profiles.yml`:
```yaml
my_energy_project:
  target: dev
  outputs:
    dev:
      type: postgres
      host: db
      port: 5432
      user: postgres_user
      password: postgres_password
      dbname: postgres_db
      schema: dev
      threads: 4
```

### 2. Launch All Services
```bash
docker compose up -d --build
```

### 3. Access the Local Interfaces
* **Streamlit + PyPSA Dashboard:** [http://localhost:8501](http://localhost:8501)
* **dbt Documentation & Lineage Graph:** [http://localhost:8081](http://localhost:8081)
* **Apache Airflow UI:** [http://localhost:8080](http://localhost:8080)
* **pgAdmin:** [http://localhost:5050](http://localhost:5050)
