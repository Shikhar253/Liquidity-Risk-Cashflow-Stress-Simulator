import pandas as pd
from src.utils import load_history_csv, load_assumptions, load_scenarios_csv
from src.model import run_simulation

def test_smoke_run():
    history = load_history_csv("data/raw/cashflow_history_monthly.csv")
    assumptions = load_assumptions("data/raw/assumptions.json")
    scenarios = load_scenarios_csv("data/raw/scenario_catalog.csv")
    res = run_simulation(history, assumptions, scenarios["Combo_Stress"], horizon_months=6, n_iter=200)
    assert 0.0 <= res.breach_probability <= 1.0
    assert len(res.forecast_df) == 6
