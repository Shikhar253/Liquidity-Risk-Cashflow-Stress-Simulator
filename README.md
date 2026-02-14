# 🥇 Liquidity Risk & Cash Flow Stress Testing Simulator

A **treasury-grade liquidity risk analytics engine** that forecasts monthly cash positions, applies structured stress scenarios, and runs Monte Carlo simulations to estimate the probability of breaching a minimum liquidity threshold.

This project simulates how corporate treasury and FP&A teams evaluate short-term funding risk, liquidity buffers, and downside survivability under volatile operating conditions.

---

# 🎯 Project Purpose

Corporate finance teams must answer:

- Will we remain above our minimum liquidity buffer?
- Under macro or operational stress, how likely are we to breach?
- How does risk evolve month-by-month?
- What does the distribution of potential cash outcomes look like?

This simulator provides a structured, automated framework to answer those questions using deterministic modeling + probabilistic simulation.

---

# 🧠 Core Capabilities

## 1️⃣ Deterministic Liquidity Forecasting

- Monthly inflow / outflow modeling  
- Rolling 24-month projection  
- Liquidity threshold monitoring  
- Scenario-driven stress overlays  
- Executive-style cash visibility  

---

## 2️⃣ Driver-Based Stress Testing

Pre-configured scenarios:

- Base  
- Revenue_-15%  
- Expense_+10%  
- Delayed_Receivables  
- Combo_Stress  

Stress drivers include:

- Revenue shock (%)  
- OPEX shock (%)  
- COGS variability  
- Capex lumpiness  
- DSO increase (receivable delays)  
- One-time liquidity shocks  

All scenarios are configurable via:

    data/raw/scenario_catalog.csv


---

## 3️⃣ Monte Carlo Risk Simulation

- Default: 5,000 iterations (configurable)
- Revenue volatility modeling
- Cost variability
- Cash path simulation
- Ending liquidity distribution
- Risk-adjusted percentiles (P5 / P50 / P95)

This converts static forecasting into risk-adjusted liquidity analytics.

---

# 📊 Executive Risk Summary (Sample Output)

After running all scenarios, the model produces a ranked liquidity risk table:

| Scenario              | Breach Probability | P5 Min Cash | P50 Min Cash | P95 Min Cash |
|-----------------------|-------------------|------------:|-------------:|-------------:|
| **Combo_Stress**      | **98.22%**        | $498,813    | $1,104,020   | $1,421,783   |
| Delayed_Receivables   | 4.18%             | $1,518,193  | $1,865,045   | $2,196,641   |
| Expense_+10%          | 0.08%             | $1,860,317  | $2,196,185   | $2,533,718   |
| Revenue_-15%          | 0.02%             | $1,978,923  | $2,251,868   | $2,499,580   |
| Base                  | 0.00%             | $2,063,758  | $2,413,199   | $2,758,833   |

Full output saved to:

    reports/data/scenario_summary.csv


This mirrors internal treasury risk dashboards.

---

# 📈 Key Visual Outputs

All visualizations are auto-generated in:

    reports/figures/


---

## 🔹 Deterministic Liquidity: Base vs Stress

Shows comparative cash trajectory and liquidity threshold breach.

    reports/figures/deterministic_comparison_base_vs_combo.png


![Deterministic Comparison](reports/figures/deterministic_comparison_base_vs_combo.png)

---

## 🔹 Monte Carlo Breach Probability Curve

Cumulative probability of breaching the liquidity threshold by month.

    reports/figures/breach_probability_curve.png


![Breach Probability Curve](reports/figures/breach_probability_curve.png)

---

## 🔹 All Scenario Comparison Grid

Side-by-side deterministic forecasts across all stress cases.

    reports/figures/all_scenarios_summary.png


![All Scenario Summary](reports/figures/all_scenarios_summary.png)

---

# 📁 Generated Data Outputs

After execution:

    reports/data/forecast_deterministic.csv
    reports/data/breach_probability_by_month.csv
    reports/data/scenario_summary.csv


These files provide export-ready reporting for executive or treasury review.

---

# ⚙ Modeling Configuration

Core modeling inputs:

    data/raw/cashflow_history_monthly.csv
    data/raw/assumptions.json
    data/raw/scenario_catalog.csv


### assumptions.json controls:

- Forecast horizon
- Monte Carlo iterations
- Liquidity threshold
- Volatility parameters

### scenario_catalog.csv controls:

- Revenue shocks
- Expense shocks
- DSO delays
- Liquidity events

All modeling is fully driver-based and configurable.

---

# 🏗 Repository Structure

    Liquidity-Risk-Cashflow-Stress-Simulator/
    ├── data/
    │ ├── raw/
    │ └── processed/
    ├── src/
    │ ├── cli.py
    │ ├── model.py
    │ ├── plots.py
    │ └── utils.py
    ├── reports/
    │ ├── data/
    │ ├── figures/
    │ └── scenarios/
    ├── assets/
    ├── tests/
    ├── requirements.txt
    ├── run_example.bat
    ├── run_example.sh
    └── README.md

---

# 🚀 Quickstart

## 1️⃣ Setup Environment

```bash
python -m venv .venv

# Mac/Linux
source .venv/bin/activate

# Windows
.venv\Scripts\activate

pip install -r requirements.txt
```
------------------------------------------------------------------------
## 2️⃣ Run Single Scenario

```bash
python -m src.cli --scenario Combo_Stress
```
------------------------------------------------------------------------
## 3️⃣ Run All Scenarios + Generate Executive Charts

``` bash
python -m src.cli --scenario ALL --grid --compare
```

This generates:

Scenario-level folders (separate outputs per scenario)

Ranked liquidity risk summary table

Base vs Combo_Stress comparison chart

All-scenarios deterministic grid visualization

New outputs include:

    reports/
    ├── scenarios/
    │   ├── Base/
    │   ├── Revenue_-15%/
    │   ├── Expense_+10%/
    │   ├── Delayed_Receivables/
    │   └── Combo_Stress/
    ├── data/
    │   └── scenario_summary.csv
    └── figures/
        ├── deterministic_comparison_base_vs_combo.png
        └── all_scenarios_summary.png


This mirrors structured treasury reporting workflows.

## 🧩 Technical Stack

Python (Pandas, NumPy)

Monte Carlo simulation

Financial forecasting models

CLI-driven modular architecture

Matplotlib visualization

CSV-driven configuration

Structured treasury-style reporting

## 📌 Real-World Application

This simulator reflects practical workflows used in:

Liquidity buffer monitoring

Short-term funding risk management

Scenario-based capital planning

Treasury stress testing

Risk-adjusted decision making

It demonstrates the ability to translate financial modeling concepts into automated, reproducible analytics pipelines suitable for FP&A and treasury environments.

## 👤 Author

Shikhar Saxena
| Financial Analyst | FP&A | Liquidity Forecasting | Risk Analytics

📧 shikhars@myitemail.com

🔗 https://www.linkedin.com/in/shikhar181/

💻 https://github.com/Shikhar253