from __future__ import annotations
import argparse
from pathlib import Path
import pandas as pd

from .utils import load_history_csv, load_assumptions, load_scenarios_csv
from .model import run_simulation
from .plots import (
    plot_deterministic_cash,
    plot_breach_probability_curve,
    plot_deterministic_comparison,
    plot_all_scenarios_grid,
)

def _safe_name(name: str) -> str:
    # file-name friendly
    return (
        name.replace(" ", "_")
            .replace("/", "_")
            .replace("\\", "_")
            .replace("%", "pct")
            .replace("+", "plus")
            .replace("-", "minus")
    )

def run_one(history, assumptions, scenarios, scenario_name: str, horizon: int, iters: int, outdir: Path):
    res = run_simulation(history, assumptions, scenarios[scenario_name], horizon, iters)

    (outdir/"figures").mkdir(parents=True, exist_ok=True)
    (outdir/"data").mkdir(parents=True, exist_ok=True)

    res.forecast_df.to_csv(outdir/"data/forecast_deterministic.csv", index=False)
    res.breach_month_probability.to_csv(outdir/"data/breach_probability_by_month.csv", header=["probability"])

    plot_deterministic_cash(
        res.forecast_df,
        str(outdir/"figures/deterministic_cash.png"),
        title=f"Deterministic Cash Balance Forecast — {scenario_name}"
    )
    plot_breach_probability_curve(
        res.breach_month_probability,
        str(outdir/"figures/breach_probability_curve.png"),
        title=f"Cumulative Probability of Liquidity Breach — {scenario_name}"
    )

    return res

def main() -> None:
    p = argparse.ArgumentParser(description="Liquidity Risk & Cash Flow Stress Testing Simulator")
    p.add_argument("--history", default="data/raw/cashflow_history_monthly.csv")
    p.add_argument("--assumptions", default="data/raw/assumptions.json")
    p.add_argument("--scenarios", default="data/raw/scenario_catalog.csv")

    # NEW: allow ALL
    p.add_argument("--scenario", default="Combo_Stress", help="Scenario name from scenario_catalog.csv OR 'ALL'")

    p.add_argument("--horizon", type=int, default=None, help="Forecast horizon months")
    p.add_argument("--iters", type=int, default=None, help="Monte Carlo iterations")
    p.add_argument("--outdir", default="reports", help="Output directory")

    # NEW: generate Base vs Combo comparison png
    p.add_argument("--compare", action="store_true", help="Also generate Base vs Combo_Stress comparison chart")

    # NEW: grid summary png across all scenarios
    p.add_argument("--grid", action="store_true", help="Also generate all-scenarios grid chart")

    args = p.parse_args()

    history = load_history_csv(args.history)
    assumptions = load_assumptions(args.assumptions)
    scenarios = load_scenarios_csv(args.scenarios)

    horizon = int(args.horizon or assumptions.get("forecast_horizon_months", 24))
    iters = int(args.iters or assumptions.get("monte_carlo_iterations", 5000))

    outroot = Path(args.outdir)
    outroot.mkdir(parents=True, exist_ok=True)

    # ---------- Single scenario ----------
    if args.scenario != "ALL":
        if args.scenario not in scenarios:
            raise SystemExit(f"Scenario '{args.scenario}' not found. Available: {list(scenarios.keys())}")

        res = run_one(history, assumptions, scenarios, args.scenario, horizon, iters, outroot)

        print("=== Liquidity Stress Test Summary ===")
        print(f"Scenario: {args.scenario}")
        print(f"Horizon: {horizon} months | Iterations: {iters}")
        print(f"Probability of liquidity breach (< threshold): {res.breach_probability:.2%}")
        print(f"Outputs saved to: {outroot.resolve()}")
        return

    # ---------- ALL scenarios ----------
    scenario_forecasts = {}
    summary_rows = []

    for sname in scenarios.keys():
        sdir = outroot / "scenarios" / _safe_name(sname)
        res = run_one(history, assumptions, scenarios, sname, horizon, iters, sdir)

        scenario_forecasts[sname] = res.forecast_df

        summary_rows.append({
            "scenario": sname,
            "breach_probability": float(res.breach_probability),
            "min_cash_p5": float(res.min_cash_p5),
            "min_cash_p50": float(res.min_cash_p50),
            "min_cash_p95": float(res.min_cash_p95),
        })

        print(f"[OK] {sname} -> {sdir}")

    # Save summary table
    summary_df = pd.DataFrame(summary_rows).sort_values("breach_probability", ascending=False)
    (outroot/"data").mkdir(parents=True, exist_ok=True)
    summary_df.to_csv(outroot/"data/scenario_summary.csv", index=False)

    # Optional: grid chart
    if args.grid:
        (outroot/"figures").mkdir(parents=True, exist_ok=True)
        plot_all_scenarios_grid(
            scenario_forecasts,
            str(outroot/"figures/all_scenarios_summary.png")
        )

    # Optional: Base vs Combo comparison chart
    if args.compare:
        if "Base" in scenario_forecasts and "Combo_Stress" in scenario_forecasts:
            (outroot/"figures").mkdir(parents=True, exist_ok=True)
            plot_deterministic_comparison(
                scenario_forecasts["Base"],
                scenario_forecasts["Combo_Stress"],
                str(outroot/"figures/deterministic_comparison_base_vs_combo.png"),
                base_label="Base",
                stress_label="Combo_Stress"
            )
        else:
            print("[WARN] compare requested but Base/Combo_Stress not found in scenarios.")

    print("\n=== ALL Scenarios Completed ===")
    print(f"Saved scenario outputs under: { (outroot/'scenarios').resolve() }")
    print(f"Scenario summary saved to: { (outroot/'data/scenario_summary.csv').resolve() }")
    if args.grid:
        print(f"Grid chart saved to: { (outroot/'figures/all_scenarios_summary.png').resolve() }")
    if args.compare:
        print(f"Comparison chart saved to: { (outroot/'figures/deterministic_comparison_base_vs_combo.png').resolve() }")

if __name__ == "__main__":
    main()
