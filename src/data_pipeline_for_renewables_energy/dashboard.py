import os
import pandas as pd
import plotly.express as px
import streamlit as st
from sqlalchemy import create_engine
from dotenv import load_dotenv
from data_pipeline_for_renewables_energy.optimize import run_battery_dispatch

load_dotenv()

st.set_page_config(
    page_title="Renewable Energy & Weather Analytics",
    page_icon="⚡",
    layout="wide",
)


@st.cache_resource
def get_engine():
    pg_user = os.getenv("POSTGRES_USER", "postgres_user")
    pg_pass = os.getenv("POSTGRES_PASSWORD", "postgres_password")
    pg_host = os.getenv("POSTGRES_HOST", "localhost")
    pg_port = os.getenv("POSTGRES_PORT", "5432")
    pg_db = os.getenv("POSTGRES_DB", "postgres_db")
    return create_engine(f"postgresql+psycopg2://{pg_user}:{pg_pass}@{pg_host}:{pg_port}/{pg_db}")

@st.cache_data(ttl=300)
def load_data():
    engine = get_engine()
    fct = pd.read_sql("SELECT * FROM dev.fct_renewable_generation ORDER BY observed_at", engine)
    dim = pd.read_sql("SELECT * FROM dev.dim_site_summary", engine)
    fct["observed_at"] = pd.to_datetime(fct["observed_at"])
    dim["total_solar_mwh_per_mw"] = dim["avg_solar_cf"] * dim["total_hours_recorded"]
    dim["total_wind_mwh_per_mw"] = dim["avg_wind_cf"] * dim["total_hours_recorded"]
    dim["dominant_resource"] = dim.apply(
        lambda r: "Solar Dominant" if r["avg_solar_cf"] >= r["avg_wind_cf"] else "Wind Dominant",
        axis=1,
    )
    return fct, dim


st.title("☀️💨 Renewable Energy & Weather Analytics Pipeline")
st.caption("Powered by Open-Meteo • dlt • PostgreSQL • dbt • Apache Airflow • Streamlit • Plotly • PyPSA")

try:
    fct_df, dim_df = load_data()
except Exception as exc:
    st.error(f"Could not connect to PostgreSQL marts. Ensure `dbt build` has completed.\n\nDetails: {exc}")
    st.stop()

# Sidebar Filters & What-If Capacity Sliders
st.sidebar.header("⚙️ Simulation & Filters")
sites = sorted(fct_df["site_name"].unique())
selected_site = st.sidebar.selectbox("Select Renewable Site", sites)

min_date = fct_df["observed_at"].min().date()
max_date = fct_df["observed_at"].max().date()
date_range = st.sidebar.date_input("Date Window", value=(min_date, max_date), min_value=min_date, max_value=max_date)

st.sidebar.subheader("Installed Capacity (What-If)")
solar_mw = st.sidebar.slider("Solar PV Capacity (MW)", min_value=0.0, max_value=100.0, value=20.0, step=1.0)
wind_mw = st.sidebar.slider("Wind Farm Capacity (MW)", min_value=0.0, max_value=100.0, value=30.0, step=1.0)
battery_mwh = st.sidebar.slider("Battery Storage (MWh)", min_value=0.0, max_value=200.0, value=40.0, step=5.0)
base_load_mw = st.sidebar.slider("Local Grid Demand (MW)", min_value=5.0, max_value=100.0, value=25.0, step=5.0)

# Filter DataFrame
mask = fct_df["site_name"] == selected_site
if len(date_range) == 2:
    mask &= (fct_df["observed_at"].dt.date >= date_range[0]) & (fct_df["observed_at"].dt.date <= date_range[1])

df = fct_df.loc[mask].copy()
df["solar_mwh"] = df["solar_cf"] * solar_mw
df["wind_mwh"] = df["wind_cf"] * wind_mw
df["total_mwh"] = df["solar_mwh"] + df["wind_mwh"]

# Top KPI Cards
total_solar = df["solar_mwh"].sum()
total_wind = df["wind_mwh"].sum()
peak_row = df.loc[df["total_mwh"].idxmax()]
total_cap = max(solar_mw + wind_mw, 1e-6)
combined_cf = (df["total_mwh"].sum() / (total_cap * len(df))) * 100

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Solar Generation", f"{total_solar:,.1f} MWh")
col2.metric("Total Wind Generation", f"{total_wind:,.1f} MWh")
col3.metric("Peak Combined Output", f"{peak_row['total_mwh']:,.2f} MW", delta=str(peak_row["observed_at"])[:16])
col4.metric("Portfolio Capacity Factor", f"{combined_cf:.1f}%")

# Tabs for Generation, Geospatial Map, PyPSA Optimization, and Raw Data
tab1, tab2, tab3, tab4 = st.tabs([
    "📈 Generation & Weather",
    "🗺️ Vietnam Sites Map",
    "🔋 PyPSA Battery Dispatch",
    "🧾 dbt Mart Explorer",
])

with tab1:
    melt_gen = df.melt(
        id_vars=["observed_at"],
        value_vars=["solar_mwh", "wind_mwh"],
        var_name="Source",
        value_name="Generation (MWh)",
    )
    melt_gen["Source"] = melt_gen["Source"].map({"solar_mwh": "Solar PV", "wind_mwh": "Onshore Wind"})
    fig_area = px.area(
        melt_gen,
        x="observed_at",
        y="Generation (MWh)",
        color="Source",
        title=f"Hourly Renewable Generation Forecast — {selected_site}",
        color_discrete_map={"Solar PV": "#FDB813", "Onshore Wind": "#00A8E8"},
    )
    st.plotly_chart(fig_area, use_container_width=True)

    fig_cf = px.line(
        df,
        x="observed_at",
        y=["solar_cf", "wind_cf"],
        title="Hourly Capacity Factors [pu] (Weather-Normalized Output)",
        labels={"value": "Capacity Factor [pu]", "observed_at": "Timestamp"},
    )
    st.plotly_chart(fig_cf, use_container_width=True)

with tab2:
    dim_scaled = dim_df.copy()
    dim_scaled["estimated_mwh"] = dim_scaled["total_solar_mwh_per_mw"] * solar_mw + dim_scaled["total_wind_mwh_per_mw"] * wind_mw
    fig_map = px.scatter_map(
        dim_scaled,
        lat="latitude",
        lon="longitude",
        size="estimated_mwh",
        color="dominant_resource",
        hover_name="site_name",
        hover_data=["region", "avg_solar_cf", "avg_wind_cf", "estimated_mwh"],
        map_style="carto-positron",
        zoom=4.8,
        center={"lat": 15.5, "lon": 107.5},
        height=550,
        title="Tracked Renewable Hubs Sized by Total Generation (MWh)",
    )
    st.plotly_chart(fig_map, use_container_width=True)

with tab3:
    st.subheader("Linear Optimal Grid & Battery Dispatch (PyPSA + HiGHS)")
    with st.spinner("Solving LP dispatch optimization with HiGHS..."):
        dispatch_df = run_battery_dispatch(df, solar_mw, wind_mw, battery_mwh, base_load_mw)

    dispatch_melt = dispatch_df.melt(
        id_vars=["observed_at"],
        value_vars=["Solar_PV", "Onshore_Wind", "Backup_Grid"] + (["Battery_Discharge"] if battery_mwh > 0 else []),
        var_name="Dispatch Source",
        value_name="Power (MW)",
    )
    fig_opt = px.area(
        dispatch_melt,
        x="observed_at",
        y="Power (MW)",
        color="Dispatch Source",
        title="Optimal Power Dispatch vs. Grid Demand",
    )
    fig_opt.add_scatter(
        x=dispatch_df["observed_at"],
        y=dispatch_df["Demand_MW"],
        mode="lines",
        name="Grid Demand (MW)",
        line=dict(color="black", dash="dash"),
    )
    st.plotly_chart(fig_opt, use_container_width=True)

with tab4:
    st.dataframe(df, use_container_width=True)
    csv_bytes = df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="⬇️ Download Filtered Analytics CSV",
        data=csv_bytes,
        file_name=f"{selected_site.lower().replace(' ', '_')}_generation.csv",
        mime="text/csv",
    )
