
from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, Any, Tuple
import numpy as np
import pandas as pd
from .utils import Scenario

@dataclass
class SimulationResult:
    forecast_df: pd.DataFrame
    breach_probability: float
    breach_month_probability: pd.Series
    min_cash_p5: float
    min_cash_p50: float
    min_cash_p95: float

def _monthly_collection_factor(dso_days: np.ndarray) -> np.ndarray:
    # heuristic: more DSO => less collected same month
    # clamp to avoid extremes
    return np.clip(1 - dso_days/90.0, 0.20, 0.92)

def build_base_forecast(history: pd.DataFrame, assumptions: Dict[str, Any], horizon_months: int) -> pd.DataFrame:
    """Driver-based deterministic baseline forecast using last observed levels."""
    history = history.sort_values("month").reset_index(drop=True)
    last = history.iloc[-1]

    start_month = (history["month"].max() + pd.offsets.MonthBegin(1)).normalize()
    months = pd.date_range(start=start_month, periods=horizon_months, freq="MS")

    g = float(assumptions.get("base_growth_monthly", 0.0))
    rev0 = float(last["revenue_billed"])
    opex0 = float(last["opex_cash"])
    cogs_ratio = float(assumptions.get("cogs_ratio_mean", 0.42))

    revenue_billed = np.array([rev0*((1+g)**i) for i in range(1, horizon_months+1)])
    # mild seasonality from last 12 months if available
    if len(history) >= 12:
        last12 = history.tail(12).copy()
        season_idx = (last12["revenue_billed"] / last12["revenue_billed"].mean()).to_numpy()
        season_idx = np.resize(season_idx, horizon_months)
        revenue_billed = revenue_billed * season_idx

    opex_cash = np.array([opex0*((1+g*0.6)**i) for i in range(1, horizon_months+1)])
    if len(history) >= 12:
        last12o = history.tail(12)
        o_season = (last12o["opex_cash"]/last12o["opex_cash"].mean()).to_numpy()
        o_season = np.resize(o_season, horizon_months)
        opex_cash = opex_cash * o_season

    cogs_cash = revenue_billed * cogs_ratio * 0.95

    capex_mean = float(assumptions.get("capex_mean", 120_000))
    capex_cash = np.full(horizon_months, capex_mean)

    interest_mean = float(assumptions.get("interest_mean", 55_000))
    interest_cash = np.full(horizon_months, interest_mean)

    tax_rate = float(assumptions.get("tax_rate", 0.18))
    taxes_cash = np.maximum(0, (revenue_billed - cogs_cash - opex_cash - interest_cash)*tax_rate)

    dso_mean = float(assumptions.get("dso_mean_days", 38))
    dso = np.full(horizon_months, dso_mean)
    col_factor = _monthly_collection_factor(dso)
    cash_collected = revenue_billed*col_factor
    # lagged collections (1m and 2m) to mimic AR
    cash_collected[1:] += revenue_billed[:-1]*(1-col_factor[:-1])*0.85
    cash_collected[2:] += revenue_billed[:-2]*(1-col_factor[:-2])*0.15

    misc_inflows = np.full(horizon_months, float(last.get("misc_inflows", 0.0)))
    misc_outflows = np.full(horizon_months, float(last.get("misc_outflows", 0.0)))

    cash_inflows = cash_collected + misc_inflows
    cash_outflows = cogs_cash + opex_cash + capex_cash + interest_cash + taxes_cash + misc_outflows
    net_cash_flow = cash_inflows - cash_outflows

    df = pd.DataFrame({
        "month": months,
        "revenue_billed": revenue_billed,
        "cash_collected": cash_collected,
        "cogs_cash": cogs_cash,
        "opex_cash": opex_cash,
        "capex_cash": capex_cash,
        "interest_cash": interest_cash,
        "taxes_cash": taxes_cash,
        "misc_inflows": misc_inflows,
        "misc_outflows": misc_outflows,
        "cash_inflows": cash_inflows,
        "cash_outflows": cash_outflows,
        "net_cash_flow": net_cash_flow,
    })
    return df

def apply_scenario(forecast: pd.DataFrame, scenario: Scenario) -> pd.DataFrame:
    df = forecast.copy()
    df["revenue_billed"] = df["revenue_billed"] * (1.0 + scenario.revenue_shock_pct)
    df["opex_cash"] = df["opex_cash"] * (1.0 + scenario.opex_shock_pct)

    # Recompute dependent lines
    # cogs as percentage of revenue (use existing ratio implied by baseline)
    ratio = (forecast["cogs_cash"] / forecast["revenue_billed"]).replace([np.inf, -np.inf], np.nan).fillna(0.42)
    df["cogs_cash"] = df["revenue_billed"] * ratio

    # DSO increase => reduce same-month collection factor
    if scenario.dso_increase_days != 0:
        # approximate by scaling collection factor
        dso = np.full(len(df), 38.0 + scenario.dso_increase_days)
        col_factor = np.clip(1 - dso/90.0, 0.20, 0.92)
        cash_collected = df["revenue_billed"].to_numpy()*col_factor
        cash_collected[1:] += df["revenue_billed"].to_numpy()[:-1]*(1-col_factor[:-1])*0.85
        cash_collected[2:] += df["revenue_billed"].to_numpy()[:-2]*(1-col_factor[:-2])*0.15
        df["cash_collected"] = cash_collected

    df["cash_inflows"] = df["cash_collected"] + df["misc_inflows"]
    tax_rate = 0.18
    df["taxes_cash"] = np.maximum(0, (df["revenue_billed"] - df["cogs_cash"] - df["opex_cash"] - df["interest_cash"])*tax_rate)
    df["cash_outflows"] = df["cogs_cash"] + df["opex_cash"] + df["capex_cash"] + df["interest_cash"] + df["taxes_cash"] + df["misc_outflows"]
    df["net_cash_flow"] = df["cash_inflows"] - df["cash_outflows"]

    if scenario.one_time_cash_outflow != 0:
        df.loc[df.index[0], "cash_outflows"] += scenario.one_time_cash_outflow
        df.loc[df.index[0], "net_cash_flow"] -= scenario.one_time_cash_outflow

    return df

def monte_carlo_cash_paths(
    base_forecast: pd.DataFrame,
    assumptions: Dict[str, Any],
    scenario: Scenario,
    starting_cash: float,
    min_threshold: float,
    n_iter: int,
    seed: int,
) -> Tuple[np.ndarray, np.ndarray]:
    """Returns (cash_paths [n_iter, horizon], breach_indicator [n_iter])."""
    rng = np.random.default_rng(seed)
    horizon = len(base_forecast)

    # Baseline drivers
    rev = base_forecast["revenue_billed"].to_numpy()
    opex = base_forecast["opex_cash"].to_numpy()

    # Stochastic shocks
    rev_sigma = float(assumptions.get("revenue_volatility", 0.06))
    opex_sigma = float(assumptions.get("opex_volatility", 0.05))

    # ratios
    cogs_ratio_mean = float(assumptions.get("cogs_ratio_mean", 0.42))
    cogs_ratio_sd = float(assumptions.get("cogs_ratio_sd", 0.015))

    capex_mean = float(assumptions.get("capex_mean", 120_000))
    capex_cv = float(assumptions.get("capex_cv", 0.25))
    interest_mean = float(assumptions.get("interest_mean", 55_000))
    tax_rate = float(assumptions.get("tax_rate", 0.18))

    dso_mean = float(assumptions.get("dso_mean_days", 38))
    dso_sd = float(assumptions.get("dso_sd_days", 6))

    misc_inflows = base_forecast["misc_inflows"].to_numpy()
    misc_outflows = base_forecast["misc_outflows"].to_numpy()

    # Apply deterministic scenario shifts first
    rev_det = rev*(1+scenario.revenue_shock_pct)
    opex_det = opex*(1+scenario.opex_shock_pct)

    cash_paths = np.zeros((n_iter, horizon), dtype=float)
    breached = np.zeros(n_iter, dtype=int)

    for i in range(n_iter):
        rev_shock = rng.lognormal(mean=0.0, sigma=rev_sigma, size=horizon)
        opex_shock = rng.lognormal(mean=0.0, sigma=opex_sigma, size=horizon)

        rev_i = rev_det * rev_shock
        opex_i = opex_det * opex_shock

        cogs_ratio = np.clip(rng.normal(cogs_ratio_mean, cogs_ratio_sd), 0.25, 0.75)
        cogs_i = rev_i * cogs_ratio * 0.95

        capex_i = rng.lognormal(mean=np.log(capex_mean) - 0.5*np.log(1+capex_cv**2),
                                sigma=np.sqrt(np.log(1+capex_cv**2)), size=horizon)

        interest_i = interest_mean * rng.lognormal(mean=0.0, sigma=0.03, size=horizon)

        taxes_i = np.maximum(0, (rev_i - cogs_i - opex_i - interest_i) * tax_rate)

        dso_i = np.clip(rng.normal(dso_mean + scenario.dso_increase_days, dso_sd, size=horizon), 15, 90)
        col_factor = np.clip(1 - dso_i/90.0, 0.20, 0.92)
        cash_collected = rev_i*col_factor
        cash_collected[1:] += rev_i[:-1]*(1-col_factor[:-1])*0.85
        cash_collected[2:] += rev_i[:-2]*(1-col_factor[:-2])*0.15

        inflows = cash_collected + misc_inflows
        outflows = cogs_i + opex_i + capex_i + interest_i + taxes_i + misc_outflows

        # one-time shock
        if scenario.one_time_cash_outflow:
            outflows[0] += scenario.one_time_cash_outflow

        cash = starting_cash
        for m in range(horizon):
            cash = cash + inflows[m] - outflows[m]
            cash_paths[i, m] = cash

        breached[i] = int(np.min(cash_paths[i, :]) < min_threshold)

    return cash_paths, breached

def run_simulation(
    history: pd.DataFrame,
    assumptions: Dict[str, Any],
    scenario: Scenario,
    horizon_months: int,
    n_iter: int,
) -> SimulationResult:
    min_threshold = float(assumptions.get("minimum_liquidity_threshold", 0.0))
    starting_cash = float(assumptions.get("starting_cash_balance", history.iloc[-1].get("ending_cash_balance", 0.0)))
    seed = int(assumptions.get("random_seed", 7))

    base_fcst = build_base_forecast(history, assumptions, horizon_months)
    det_fcst = apply_scenario(base_fcst, scenario)

    cash_paths, breached = monte_carlo_cash_paths(
        base_forecast=det_fcst,
        assumptions=assumptions,
        scenario=scenario,
        starting_cash=starting_cash,
        min_threshold=min_threshold,
        n_iter=n_iter,
        seed=seed,
    )

    breach_probability = float(breached.mean())

    # probability of first breach by month (approx): P(min up to month t < threshold)
    breach_by_month = np.maximum.accumulate((cash_paths < min_threshold).astype(int), axis=1).mean(axis=0)
    breach_month_probability = pd.Series(breach_by_month, index=det_fcst["month"])

    min_cash = cash_paths.min(axis=1)
    p5, p50, p95 = np.percentile(min_cash, [5,50,95])

    # Deterministic cash balance for report
    cash = starting_cash
    ending_cash = []
    for x in det_fcst["net_cash_flow"].to_numpy():
        cash += x
        ending_cash.append(cash)
    det_fcst = det_fcst.copy()
    det_fcst["ending_cash_balance_det"] = ending_cash
    det_fcst["min_liquidity_threshold"] = min_threshold

    return SimulationResult(
        forecast_df=det_fcst,
        breach_probability=breach_probability,
        breach_month_probability=breach_month_probability,
        min_cash_p5=float(p5),
        min_cash_p50=float(p50),
        min_cash_p95=float(p95),
    )
