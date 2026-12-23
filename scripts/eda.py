"""Create eight charts and two rate comparisons from the Phase 3 reports."""
from math import log, sqrt
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from scipy.stats import norm

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports/eda"
OUT.mkdir(exist_ok=True)
TEAL, ORANGE, INK = "#087D79", "#BD501F", "#173451"
plt.rcParams.update({"text.color": INK, "xtick.color": INK, "ytick.color": INK,
                     "text.parse_math": False, "font.size": 10})


def chart(title, subtitle, left=.09):
    fig, ax = plt.subplots(figsize=(11, 6))
    fig.subplots_adjust(left=left, right=.95, top=.78, bottom=.16)
    fig.text(.05, .90, title, fontsize=19, weight="bold")
    fig.text(.05, .835, subtitle, fontsize=11)
    fig.text(.05, .04, "SBA 7(a)   /   FY2010–2019 approvals   •   Resolved loans only   •   30 Sep 2026 snapshot",
             fontsize=9, color="#52687D")
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0, pad=8)
    return fig, ax


def save(fig, name):
    fig.savefig(OUT / f"{name}.png", dpi=150)
    plt.close(fig)


def bars(name, title, subtitle, labels, values, template):
    fig, ax = chart(title, subtitle, left=.38)
    colors = [ORANGE if value == max(values) else TEAL for value in values]
    rectangles = ax.barh(labels, values, color=colors, height=.62)
    ax.invert_yaxis()
    ax.set_xlim(0, max(values) * 1.29)
    ax.set_xticks([])
    ax.bar_label(rectangles, labels=[template.format(x) for x in values], padding=7, fontsize=11)
    save(fig, name)


def test_rates(label, first, second):
    # Pooled two-sided z test and unpooled interval, with two comparisons.
    n1, n2 = int(first.loans), int(second.loans)
    a, b = int(first.defaults), int(second.defaults)
    p1, p2 = a / n1, b / n2
    pooled = (a + b) / (n1 + n2)
    gap = p1 - p2
    z = gap / sqrt(pooled * (1 - pooled) * (1 / n1 + 1 / n2))
    alpha = .05 / 2
    margin = norm.ppf(1 - alpha / 2) * sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
    log_p = log(2) + norm.logsf(abs(z))
    return dict(comparison=label, loans_a=n1, defaults_a=a, loans_b=n2, defaults_b=b,
                pct_a=100*p1, pct_b=100*p2, gap_pp=100*gap, lower_97_5_pp=100*(gap-margin),
                upper_97_5_pp=100*(gap+margin), z=z, log10_p=log_p/log(10),
                p_value="<0.001" if log_p < log(.001) else f"{2*norm.sf(abs(z)):.6g}",
                reject_equal_rates=log_p < log(alpha))


def main():
    total, annual, industry, age, size, collateral, product, losses = [
        pd.read_csv(ROOT / f"reports/sql/query_{i:02}.csv") for i in [1, 2, 3, 4, 5, 6, 7, 9]]
    # Cross-check the SQL totals and get industry descriptions from the loan file.
    parts = []
    names = {}
    for chunk in pd.read_csv(ROOT / "data/processed/loans_clean.csv", chunksize=50_000,
                             usecols=["ApprovalFY", "default_flag", "NaicsCode", "NaicsDescription"]):
        parts.append(chunk.groupby("ApprovalFY").default_flag.agg(["size", "sum"]))
        names.update(zip(chunk.NaicsCode, chunk.NaicsDescription))
    counts = pd.concat(parts).groupby(level=0).sum()
    expected = annual.set_index("fiscal_year")[["loans", "defaults"]]
    if not counts.equals(expected.rename(columns={"loans": "size", "defaults": "sum"})):
        raise ValueError("Check approval years against SQL")
    for table in [size, age, collateral, product]:
        if table.loans.sum() != total.loans.iloc[0] or table.defaults.sum() != total.defaults.iloc[0]:
            raise ValueError("Refresh SQL reports")
    if round(losses.gross_loss_usd.sum(), 2) != total.gross_loss_usd.iloc[0]:
        raise ValueError("Check gross losses")

    fig, ax = chart("Charge-off rate by approval year",
                    "Share of resolved loans charged off (%)   •   Fiscal year of approval")
    ax.grid(axis="y", color="#E1E9EF")
    ax.plot(annual.fiscal_year, annual.default_pct, color=TEAL, linewidth=3, marker="o", markersize=8)
    ax.set_xticks(annual.fiscal_year)
    ax.set_ylim(0, 12)
    for year, rate in zip(annual.fiscal_year, annual.default_pct):
        ax.text(year, rate+.39, f"{rate:.2f}", ha="center", weight="bold")
    save(fig, "01_approval_year")

    size = size.sort_values("size_band")
    bands = ["Up to $50,000", "Over $50,000 to $250,000", "Over $250,000 to $1 million", "Over $1 million"]
    bars("02_size_rate", "Charge-off frequency by approval amount",
         "Charged-off loans as a share of resolved loans in each band", bands, size.default_pct, "{:.2f}%")
    bars("03_size_severity", "Average gross loss per charged-off loan",
         "Gross charge-offs divided by charge-off count in each approval band",
         bands, size.loss_per_default_usd, "$" + "{:,.0f}")

    names.update({721110: "Hotels and motels (excl. casinos)", 713940: "Fitness and recreation centers",
                  445110: "Supermarkets and grocery stores", 238990: "Other specialty trade contractors",
                  621111: "Physician offices (excl. mental health)",
                  713990: "Other recreation and amusement"})
    labels = [f"{code}   {names[code]}" for code in industry.naics_code]
    bars("04_industry", "Top 10 industry codes by gross charge-offs",
         "USD millions   •   Two historical codes for full-service restaurants are shown separately",
         labels, industry.gross_loss_usd / 1e6, "$" + "{:,.1f}M")

    age = age.set_index("business_age")
    groups = {"Startup, Loan Funds will Open Business": "Startup",
              "New, Less than 1 Year old": "Under 1 year",
              "Less than 3 years old but at least 2": "2 to under 3 years",
              "Less than 4 years old but at least 3": "3 to under 4 years",
              "Less than 5 years old but at least 4": "4 to under 5 years",
              "Existing, 5 or more years": "5 years or more"}
    bars("05_age", "Charge-off rates for selected business ages",
         "Six distinct age labels   •   Other, overlapping and unknown categories omitted",
         [f"{name}   (n={age.loc[key, 'loans']:,})" for key, name in groups.items()],
         age.loc[list(groups), "default_pct"], "{:.2f}%")

    collateral = collateral.set_index("collateral")
    bars("06_collateral", "Charge-off rates by collateral status",
         "Reported collateral at loan level   •   Percent of resolved loans in each group",
         ["No collateral reported", "Collateral reported"], collateral.loc[["N", "Y"], "default_pct"], "{:.2f}%")
    labels = [("Fixed" if r.rate_type == "F" else "Variable") +
              (" · revolving" if r.revolving == "Y" else " · term") for r in product.itertuples()]
    bars("07_product", "Charge-off rates by rate and loan type",
         "Fixed and variable rates shown separately for term and revolving loans",
         labels, product.default_pct, "{:.2f}%")

    fig, ax = chart("Gross charge-offs by calendar year",
                    "USD millions   •   Year of charge-off   •   2026 covers January through September")
    values = losses.gross_loss_usd / 1e6
    colors = [ORANGE if v == values.max() else TEAL for v in values]
    colors[-1] = "#85ACBD"
    rects = ax.bar(losses.charge_off_year, values, color=colors)
    ax.bar_label(rects, labels=[f"{v:.0f}" if v >= 1 else "<1" for v in values], padding=4, fontsize=9)
    ax.set_xticks(losses.charge_off_year, losses.charge_off_year, rotation=45)
    ax.set_yticks([])
    ax.set_ylim(0, values.max()*1.12)
    save(fig, "08_loss_year")

    tests = pd.DataFrame([
        test_rates("No collateral vs collateral", collateral.loc["N"], collateral.loc["Y"]),
        test_rates("Startup vs 5+ years", age.loc["Startup, Loan Funds will Open Business"],
                   age.loc["Existing, 5 or more years"]),
    ])
    tests.to_csv(OUT / "tests.csv", index=False)
    print(tests.to_string(index=False))


if __name__ == "__main__":
    main()
