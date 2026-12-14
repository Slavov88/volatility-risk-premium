"""Draw the manuscript figures from the archived research runs (research/short_history_pooling/results)."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
RES = HERE.parents[1] / "research/short_history_pooling/results"
OUT = HERE / "figures"
OUT.mkdir(exist_ok=True)
NAVY, TEAL, COPPER = "#284865", "#007267", "#99532C"
GREY, GRID = "#566771", "#DCE4E6"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9.0, "pdf.fonttype": 42,
    "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
    "axes.edgecolor": "#AAB9BD", "axes.labelcolor": NAVY, "text.color": NAVY,
    "xtick.color": GREY, "ytick.color": GREY, "axes.axisbelow": True,
    "ytick.major.size": 0, "xtick.major.size": 3, "savefig.transparent": True,
})
FIXED95 = 1.7847582164158555


def save(fig, name):
    fig.savefig(OUT / f"{name}.pdf", bbox_inches="tight", metadata={"CreationDate": None, "ModDate": None})
    plt.close(fig)


def heading(ax, letter, title, unit):
    ax.text(0, 1.10, f"{letter}   {title}", transform=ax.transAxes, weight="bold", size=10, color=NAVY)
    ax.text(0, 1.035, unit, transform=ax.transAxes, size=8.4, color=GREY)


def wilson(p, n, z=1.96):
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return c - h, c + h


def fig_coverage():
    s11 = pd.read_csv(RES / "state11_20261214T163038Z/per_series.csv")
    s11 = s11[s11.tau == 0.95]
    h12 = json.loads((RES / "holdout12_20261214T163213Z/results.json").read_text())["holdouts"]
    i15 = pd.read_csv(RES / "intl15_20261214T164957Z/per_market.csv")
    rows = []
    names = {"SPX": "S&P 500", "TLT": "TLT (Treasuries)", "GLD": "GLD (gold)", "SLV": "SLV (silver)", "USO": "USO (oil)",
             "GDX": "GDX (gold miners)", "EWZ": "EWZ (Brazil)", "EEM": "EEM (emerging)", "EFA": "EFA (developed)",
             "FXI": "FXI (China)"}
    for _, r in s11.iterrows():
        rows.append(("U.S.-listed, 2017–2025", names[r.market], r.cov_const, r.n / 21.0))
    lab = {"H1_2026": "Ten U.S. series, 2026", "H2_SMH": "SMH (index launched 2025)", "H3_SPX_1990_2004": "S&P 500, 1990–2004"}
    for h in h12:
        rows.append(("Later, earlier, new", lab[h["holdout"]], h["cov_0.95"], h["n_nov_0.95"]))
    il = {"VSTOXX": "Euro area (VSTOXX)", "VDAX": "Germany (VDAX-NEW)", "INDIAVIX": "India (India VIX)",
          "ASXVIX": "Australia (ASX 200 VIX)", "NIKKEIVI": "Japan (Nikkei VI, 2023–)", "BTC": "Bitcoin (DVOL)",
          "ETH": "Ether (DVOL)"}
    for m in ["VSTOXX", "VDAX", "INDIAVIX", "ASXVIX", "NIKKEIVI", "BTC", "ETH"]:
        r = i15[i15.market == m].iloc[0]
        rows.append(("Non-U.S. and crypto", il[m], r["cov_0.95"], r.n_nov))
    fig, ax = plt.subplots(figsize=(6.6, 6.2))
    y, ticks, labels, group_y = 0, [], [], []
    last = None
    for g, name, p, n in rows:
        if g != last:
            y -= 0.9 if last else 0
            group_y.append((y, g)); y -= 1
            last = g
        lo, hi = wilson(p, n)
        col = COPPER if name.startswith("Ether") else TEAL
        ax.plot([100 * lo, 100 * hi], [y, y], color=col, lw=1.4, alpha=.55)
        ax.plot(100 * p, y, "o", color=col, ms=5)
        ticks.append(y); labels.append(name); y -= 1
    for gy, g in group_y:
        ax.text(80.2, gy, g, weight="bold", size=8.8, color=NAVY, va="center")
    ax.axvline(95, color=NAVY, ls=":", lw=1)
    ax.set_yticks(ticks, labels, size=8.3)
    ax.set_xlim(80, 100); ax.set_ylim(y + .5, 1)
    ax.grid(axis="x", color=GRID, lw=.6)
    ax.set_xlabel("Share of months with realized variance below 1.785 × implied variance (%)")
    heading(ax, "", "Coverage of one frozen 95% limit", "Points: daily coverage. Lines: approximate 95% intervals, one independent month per 30 days")
    save(fig, "coverage")


def fig_launch():
    e1 = pd.read_csv(RES / "e123_20261214T151529Z/e1_joint.csv")
    e1 = e1[(e1.taus == "tail")]
    i15 = pd.read_csv(RES / "intl15_20261214T164957Z/per_market.csv")
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.0, 2.9), gridspec_kw=dict(width_ratios=[1.15, 1], wspace=.45))
    for rule, col, off, lab in (("POOL", NAVY, -.12, "Rolling cross-market pool"), ("CONST", TEAL, .12, "Fixed multiplier")):
        d = e1[e1.rule == rule].sort_values("k")
        x = np.arange(len(d)) + off
        a.errorbar(x, 100 * d.G, yerr=[100 * (d.G - d.lo), 100 * (d.hi - d.G)], fmt="o", color=col, ms=4.5,
                   elinewidth=1.2, capsize=0, label=lab)
    a.set_xticks(range(5), ["3", "6", "12", "24", "36"])
    a.axhline(0, color=GREY, lw=.8)
    a.set_xlabel("Months of the market's own history")
    a.grid(axis="y", color=GRID, lw=.6)
    a.legend(frameon=False, fontsize=7.6, loc="upper right", bbox_to_anchor=(1.04, 1.0)); a.set_ylim(-3, 52)
    heading(a, "A", "U.S.-listed ETFs, 2017–2025", "Tail loss reduction vs own history (%), 95% intervals")
    order = ["VSTOXX", "VDAX", "INDIAVIX", "ASXVIX", "NIKKEIVI", "BTC", "ETH"]
    lab = ["Euro area", "Germany", "India", "Australia", "Japan", "Bitcoin", "Ether"]
    v = [100 * i15[i15.market == m].launch_G_tail.iloc[0] for m in order]
    b.barh(range(len(v))[::-1], v, color=[TEAL] * 5 + [COPPER] * 2, height=.6)
    b.set_yticks(range(len(v))[::-1], lab)
    b.axvline(0, color=GREY, lw=.8)
    b.grid(axis="x", color=GRID, lw=.6)
    b.set_xlabel("Tail loss reduction (%)")
    heading(b, "B", "First two years of each new market", "Fixed multiplier vs own expanding history")
    save(fig, "launch")


def fig_models():
    s9 = json.loads((RES / "sv9_20261214T154830Z/results.json").read_text())
    s10 = json.loads((RES / "sv10_20261214T160931Z/results.json").read_text())["models"]
    emp = s9["empirical"]["q95"]
    rows = [("Heston", s9["models"]["M1_heston_prop"]), ("Log-normal OU", s9["models"]["M3_logou"]),
            ("Rough volatility", s9["models"]["M4_rough"]), ("Rough + clustered jumps", s10["C2_hawkes08"]),
            ("Rough + jumps", s10["C0_poisson"])]
    fig, ax = plt.subplots(figsize=(5.6, 2.5))
    ax.axvspan(emp[1], emp[2], color=TEAL, alpha=.12, lw=0)
    ax.axvline(emp[0], color=TEAL, lw=1.2)
    ax.text(emp[0] + .01, len(rows) - .35, "data 1.83", color=TEAL, size=8)
    for i, (n, r) in enumerate(rows):
        ax.plot(r["q95"], i, "o", color=NAVY, ms=5)
        ax.text(r["q95"] - .015, i, f"{r['q95']:.2f}", ha="right", va="center", size=7.8, color=GREY)
    ax.set_yticks(range(len(rows)), [r[0] for r in rows])
    ax.set_xlim(1.35, 2.25); ax.set_ylim(-.6, len(rows) - .2)
    ax.grid(axis="x", color=GRID, lw=.6)
    ax.set_xlabel("95th percentile of realized / implied variance")
    heading(ax, "", "Model-implied multiplier", "Calibrated to the dispersion and persistence of realized variance only; band: data 95% interval")
    save(fig, "models")


if __name__ == "__main__":
    fig_coverage(); fig_launch(); fig_models()
    print("figures written to", OUT)
