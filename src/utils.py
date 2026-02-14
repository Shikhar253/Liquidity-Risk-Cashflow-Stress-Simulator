
from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, Any, Optional
import json
import pandas as pd

@dataclass(frozen=True)
class Scenario:
    name: str
    revenue_shock_pct: float = 0.0     # e.g., -0.15 for -15%
    opex_shock_pct: float = 0.0        # e.g., 0.10 for +10%
    dso_increase_days: float = 0.0     # e.g., +15 days
    one_time_cash_outflow: float = 0.0 # applied in month 1 of forecast

def load_history_csv(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    if "month" not in df.columns:
        raise ValueError("Expected 'month' column in history CSV.")
    df["month"] = pd.to_datetime(df["month"])
    df = df.sort_values("month").reset_index(drop=True)
    return df

def load_assumptions(path: str) -> Dict[str, Any]:
    with open(path, "r") as f:
        return json.load(f)

def load_scenarios_csv(path: str) -> Dict[str, Scenario]:
    df = pd.read_csv(path)
    out = {}
    for _, r in df.iterrows():
        out[str(r["scenario"])] = Scenario(
            name=str(r["scenario"]),
            revenue_shock_pct=float(r.get("revenue_shock_pct", 0.0)),
            opex_shock_pct=float(r.get("opex_shock_pct", 0.0)),
            dso_increase_days=float(r.get("dso_increase_days", 0.0)),
            one_time_cash_outflow=float(r.get("one_time_cash_outflow", 0.0)),
        )
    return out
