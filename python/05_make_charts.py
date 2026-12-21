"""
05_make_charts.py
-----------------
Step 5. Creates the static charts used in the README and the business brief
(reports/figures/*.png). They are drawn from the same CSVs the Power BI
dashboard uses, so the numbers always match.

Run:  python python/05_make_charts.py
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mt
import pandas as pd

import config as cfg

D = cfg.POWERBI_DATA_DIR
OUT = cfg.FIGURES_DIR
NAVY, TEAL, ORANGE, GREY, RED = "#1F3A5F", "#2A9D8F", "#E76F51", "#8A97A6", "#C0392B"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.titleweight": "bold", "axes.titlesize": 12, "figure.dpi": 130,
})


def save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / name, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"  {name}")


def churn_by_contract():
    s = pd.read_csv(D / "segment_summary.csv")
    s = s[s.dimension == "Contract"].sort_values("churn_rate_pct")
    overall = pd.read_csv(D / "customer_360.csv")["churn_flag"].mean() * 100
    fig, ax = plt.subplots(figsize=(6.5, 3.2))
    bars = ax.barh(s.dimension_value, s.churn_rate_pct,
                   color=[GREY, TEAL, ORANGE])
    ax.axvline(overall, color=NAVY, ls="--", lw=1)
    ax.text(overall + 0.6, -0.45, f"average {overall:.1f}%", color=NAVY, fontsize=8)
    for b, v, n in zip(bars, s.churn_rate_pct, s.customers):
        ax.text(v + 0.8, b.get_y() + b.get_height() / 2,
                f"{v:.1f}%  ({n:,} customers)", va="center", fontsize=9)
    ax.set_xlim(0, 62)
    ax.set_xlabel("Churn rate (%)")
    ax.set_title("Month-to-month customers churn 15x more than two-year customers")
    save(fig, "01_churn_by_contract.png")


def tenure_curve():
    t = pd.read_csv(D / "tenure_curve.csv")
    fig, ax = plt.subplots(figsize=(6.5, 3.4))
    ax.plot(t.tenure_months, t.cumulative_pct_of_all_churners, color=ORANGE, lw=2.5)
    for m in (6, 12, 24):
        v = t.loc[t.tenure_months == m, "cumulative_pct_of_all_churners"].iloc[0]
        ax.scatter([m], [v], color=NAVY, zorder=3)
        ax.annotate(f"{v:.0f}% gone by month {m}", (m, v), xytext=(m + 3, v - 9),
                    fontsize=9, color=NAVY)
    ax.set_xlabel("Months as a customer")
    ax.set_ylabel("Share of all churners who have left (%)")
    ax.set_ylim(0, 105)
    ax.set_title("Half of all churn happens in the first year")
    save(fig, "02_tenure_curve.png")


def risk_value():
    m = pd.read_csv(D / "risk_value_matrix.csv")
    grid = (m.pivot(index="risk_tier", columns="value_tier", values="revenue_at_risk_12m")
              .reindex(["High", "Medium", "Low"])[["High", "Low"]])
    cust = (m.pivot(index="risk_tier", columns="value_tier", values="customers")
              .reindex(["High", "Medium", "Low"])[["High", "Low"]])
    total = grid.values.sum()
    fig, ax = plt.subplots(figsize=(6.2, 3.8))
    im = ax.imshow(grid.values, cmap="Oranges", aspect="auto")
    ax.set_xticks([0, 1], ["High value", "Low value"])
    ax.set_yticks([0, 1, 2], ["High risk", "Medium risk", "Low risk"])
    for i in range(3):
        for j in range(2):
            v = grid.values[i, j]
            ax.text(j, i, f"${v/1000:,.0f}k\n{v/total*100:.0f}% of total\n{cust.values[i, j]:,} customers",
                    ha="center", va="center", fontsize=9,
                    color="white" if v > grid.values.max() * 0.55 else "black")
    ax.spines[:].set_visible(False)
    ax.set_title("Where the revenue at risk sits (next 12 months)")
    save(fig, "03_risk_value_matrix.png")


def budget_scenarios():
    c = pd.read_csv(D / "customer_360.csv")
    pos = c[c.net_benefit > 0]
    rows = []
    for b in (5000, 10000, 25000, 50000, 75000, 100000):
        s = pos[pos.cumulative_offer_cost <= b]
        rows.append((b, len(s), s.offer_cost.sum(), s.expected_revenue_saved.sum()))
    d = pd.DataFrame(rows, columns=["budget", "n", "spend", "saved"])
    d["roi"] = (d.saved - d.spend) / d.spend
    fig, ax = plt.subplots(figsize=(7, 3.8))
    x = range(len(d))
    ax.bar([i - 0.2 for i in x], d.spend, 0.4, color=GREY, label="Spend")
    ax.bar([i + 0.2 for i in x], d.saved, 0.4, color=TEAL, label="Expected revenue saved")
    ax.set_xticks(list(x), [f"${b/1000:.0f}k" for b in d.budget])
    ax.yaxis.set_major_formatter(mt.FuncFormatter(lambda v, _: f"${v/1000:.0f}k"))
    ax.set_xlabel("Retention budget")
    ax2 = ax.twinx()
    ax2.plot(list(x), d.roi, color=ORANGE, marker="o", lw=2, label="Return per $1")
    ax2.set_ylim(0, 5)
    ax2.spines["right"].set_visible(True)
    ax2.set_ylabel("Net return per $1 spent")
    for i, r in enumerate(d.roi):
        ax2.text(i, r + 0.22, f"{r:.1f}x", ha="center", color=ORANGE, fontsize=9,
                 fontweight="bold", bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none"))
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc="upper left", frameon=False, fontsize=8)
    ax.set_title("Diminishing returns: the first dollars work hardest")
    save(fig, "04_budget_scenarios.png")


def calibration():
    c = pd.read_csv(D / "model_calibration.csv")
    fig, ax = plt.subplots(figsize=(4.8, 4.4))
    ax.plot([0, 0.8], [0, 0.8], color=GREY, ls="--", lw=1, label="Perfect")
    ax.plot(c.avg_predicted, c.actual_churn_rate, color=NAVY, marker="o", lw=2, label="Model")
    ax.set_xlabel("Predicted churn probability (decile average)")
    ax.set_ylabel("Actual churn rate")
    ax.xaxis.set_major_formatter(mt.PercentFormatter(1.0))
    ax.yaxis.set_major_formatter(mt.PercentFormatter(1.0))
    ax.legend(frameon=False)
    ax.set_title("Can we trust the probabilities?")
    save(fig, "05_model_calibration.png")


def drivers():
    c = pd.read_csv(D / "model_coefficients.csv").head(10).iloc[::-1]
    fig, ax = plt.subplots(figsize=(6.8, 3.9))
    ax.barh(c.feature.str.replace("_", " "), c.coefficient,
            color=[RED if v > 0 else TEAL for v in c.coefficient])
    ax.axvline(0, color="black", lw=0.8)
    ax.set_xlabel("Effect on churn (model coefficient)   <- stays | leaves ->")
    ax.set_title("Top 10 churn drivers")
    save(fig, "06_churn_drivers.png")


def offers():
    o = pd.read_csv(D / "offer_summary.csv").sort_values("net_benefit")
    fig, ax = plt.subplots(figsize=(7, 3.4))
    bars = ax.barh(o.offer_name, o.net_benefit, color=TEAL)
    for b, v, r in zip(bars, o.net_benefit, o.roi_per_dollar):
        ax.text(v + 1500, b.get_y() + b.get_height() / 2,
                f"${v/1000:,.0f}k  ({r:.1f}x return)", va="center", fontsize=9)
    ax.set_xlim(0, o.net_benefit.max() * 1.35)
    ax.xaxis.set_major_formatter(mt.FuncFormatter(lambda v, _: f"${v/1000:.0f}k"))
    ax.set_xlabel("Expected net benefit if every profitable customer is targeted")
    ax.set_title("Net benefit by retention offer (assumed save rates)")
    save(fig, "07_offer_net_benefit.png")


if __name__ == "__main__":
    print("Creating charts ...")
    churn_by_contract()
    tenure_curve()
    risk_value()
    budget_scenarios()
    calibration()
    drivers()
    offers()
