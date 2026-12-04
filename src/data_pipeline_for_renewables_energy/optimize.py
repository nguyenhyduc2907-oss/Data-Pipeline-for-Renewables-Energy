import pandas as pd
import pypsa


def run_battery_dispatch(
    df_site: pd.DataFrame,
    solar_mw: float,
    wind_mw: float,
    battery_mwh: float,
    base_load_mw: float,
) -> pd.DataFrame:
    """Solve linear optimal dispatch for Solar + Wind + Li-ion Battery using PyPSA & HiGHS."""
    ts = df_site.sort_values("observed_at").set_index("observed_at")
    if ts.index.tz is not None:
        ts.index = ts.index.tz_convert("Asia/Ho_Chi_Minh").tz_localize(None)
    snapshots = ts.index


    n = pypsa.Network()
    n.set_snapshots(snapshots)
    n.add("Bus", "local_grid")

    # Synthetic diurnal commercial/industrial load profile
    hours = snapshots.hour
    diurnal_factor = 0.75 + 0.35 * ((hours >= 8) & (hours <= 20)).astype(float)
    n.add("Load", "regional_demand", bus="local_grid", p_set=base_load_mw * diurnal_factor)

    # Renewable generators constrained by dbt capacity factors [pu]
    n.add(
        "Generator",
        "Solar_PV",
        bus="local_grid",
        p_nom=solar_mw,
        p_max_pu=ts["solar_cf"].values,
        marginal_cost=0.0,
    )
    n.add(
        "Generator",
        "Onshore_Wind",
        bus="local_grid",
        p_nom=wind_mw,
        p_max_pu=ts["wind_cf"].values,
        marginal_cost=0.0,
    )

    # Backup Grid Import
    n.add(
        "Generator",
        "Backup_Grid",
        bus="local_grid",
        p_nom=base_load_mw * 2.0,
        marginal_cost=85.0,
    )

    # 4-hour Lithium-Ion Battery Storage Unit
    if battery_mwh > 0:
        n.add(
            "StorageUnit",
            "Battery_Storage",
            bus="local_grid",
            p_nom=battery_mwh / 4.0,
            max_hours=4.0,
            efficiency_store=0.92,
            efficiency_dispatch=0.92,
            cyclic_state_of_charge=True,
            marginal_cost=1.0,
        )

    n.optimize(solver_name="highs")

    dispatch = n.generators_t.p.copy()
    if battery_mwh > 0:
        dispatch["Battery_Discharge"] = n.storage_units_t.p_dispatch["Battery_Storage"]
        dispatch["Battery_Charge"] = -n.storage_units_t.p_store["Battery_Storage"]
        dispatch["Battery_SOC_MWh"] = n.storage_units_t.state_of_charge["Battery_Storage"]
    dispatch["Demand_MW"] = n.loads_t.p_set["regional_demand"]
    dispatch.index.name = "observed_at"
    return dispatch.reset_index()
