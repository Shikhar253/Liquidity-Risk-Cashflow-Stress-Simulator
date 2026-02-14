from __future__ import annotations
from typing import Optional, Dict
import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

def plot_deterministic_cash(forecast_df: pd.DataFrame, outpath: Optional[str]=None, title: str="Deterministic Cash Balance Forecast") -> None:
    fig, ax = plt.subplots(figsize=(10,4))
    ax.plot(forecast_df["month"], forecast_df["ending_cash_balance_det"], label="Cash Balance")
    ax.axhline(float(forecast_df["min_liquidity_threshold"].iloc[0]), linestyle="--", label="Min Liquidity Threshold")
    ax.set_title(title)
    ax.set_xlabel("Month")
    ax.set_ylabel("Cash ($)")
    ax.legend()
    fig.autofmt_xdate()
    fig.tight_layout()
    if outpath:
        os.makedirs(os.path.dirname(outpath), exist_ok=True)
        fig.savefig(outpath, dpi=160)
    plt.close(fig)


def plot_breach_probability_curve(breach_month_probability: pd.Series, outpath: Optional[str]=None, title: str="Cumulative Probability of Liquidity Breach (by Month)") -> None:
    fig, ax = plt.subplots(figsize=(10,4))
    y = breach_month_probability.values

    ax.plot(breach_month_probability.index, y, marker="o", linewidth=2)
    ax.set_title(title)
    ax.set_xlabel("Month")
    ax.set_ylabel("Probability")
    ax.grid(True, alpha=0.3)

    ymax = float(np.max(y)) if len(y) else 0.0
    if ymax <= 0.05:
        ax.set_ylim(0, max(0.01, ymax * 1.2))
    else:
        ax.set_ylim(0, 1)

    fig.autofmt_xdate()
    fig.tight_layout()
    if outpath:
        fig.savefig(outpath, dpi=160)
    plt.close(fig)


def plot_cash_distribution_at_horizon(cash_paths: np.ndarray, outpath: Optional[str]=None, month_index: int=-1) -> None:
    vals = cash_paths[:, month_index]
    fig, ax = plt.subplots(figsize=(8,4))
    ax.hist(vals, bins=40)
    ax.set_title("Distribution of Ending Cash (Monte Carlo)")
    ax.set_xlabel("Ending Cash ($)")
    ax.set_ylabel("Frequency")
    fig.tight_layout()
    if outpath:
        os.makedirs(os.path.dirname(outpath), exist_ok=True)
        fig.savefig(outpath, dpi=160)
    plt.close(fig)

def plot_deterministic_comparison(
    base_df: pd.DataFrame,
    stress_df: pd.DataFrame,
    outpath: str,
    base_label: str = "Base",
    stress_label: str = "Combo_Stress",
    title: str = "Deterministic Liquidity: Base vs Stress"
) -> None:
    fig, ax = plt.subplots(figsize=(10,4))
    ax.plot(base_df["month"], base_df["ending_cash_balance_det"], label=base_label)
    ax.plot(stress_df["month"], stress_df["ending_cash_balance_det"], label=stress_label)

    thr = float(base_df["min_liquidity_threshold"].iloc[0])
    ax.axhline(thr, linestyle="--", label="Min Liquidity Threshold")

    ax.set_title(title)
    ax.set_xlabel("Month")
    ax.set_ylabel("Cash ($)")
    ax.legend()
    fig.autofmt_xdate()
    fig.tight_layout()

    os.makedirs(os.path.dirname(outpath), exist_ok=True)
    fig.savefig(outpath, dpi=200)
    plt.close(fig)

def plot_all_scenarios_grid(
    scenario_forecasts: Dict[str, pd.DataFrame],
    outpath: str,
    title: str = "Deterministic Cash Forecast — All Scenarios"
) -> None:
    names = list(scenario_forecasts.keys())
    n = len(names)
    cols = 2
    rows = int(np.ceil(n / cols))

    fig, axes = plt.subplots(rows, cols, figsize=(12, 4*rows))
    axes = np.array(axes).reshape(-1)

    for i, name in enumerate(names):
        df = scenario_forecasts[name]
        ax = axes[i]
        ax.plot(df["month"], df["ending_cash_balance_det"])
        ax.axhline(float(df["min_liquidity_threshold"].iloc[0]), linestyle="--")
        ax.set_title(name)
        ax.set_xlabel("Month")
        ax.set_ylabel("Cash ($)")
        ax.tick_params(axis='x', rotation=30)

    # hide any unused subplots
    for j in range(i+1, len(axes)):
        axes[j].axis("off")

    fig.suptitle(title, y=0.99, fontsize=14)
    fig.tight_layout()
    os.makedirs(os.path.dirname(outpath), exist_ok=True)
    fig.savefig(outpath, dpi=200)
    plt.close(fig)
