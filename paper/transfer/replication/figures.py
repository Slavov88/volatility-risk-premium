"""Draw the three manuscript figures from the public replication tables."""
import csv
import json
from datetime import date
from math import sqrt
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from verify import read_rows


HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "figures"
NAVY, TEAL, COPPER = "#284865", "#007267", "#99532C"
GREY, GRID = "#566771", "#DCE4E6"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9.5, "pdf.fonttype": 42,
    "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
    "axes.edgecolor": "#AAB9BD", "axes.labelcolor": NAVY, "text.color": NAVY,
    "xtick.color": GREY, "ytick.color": GREY, "axes.axisbelow": True,
    "ytick.major.size": 0, "xtick.major.size": 3, "savefig.transparent": True,
})



def interval(values, block=126):
    values = np.asarray(values)
    n = len(values)
    k = (n+block-1)//block
    starts = np.random.default_rng(4137).integers(0, n, (1999, k))
    lengths = np.full(k, block)
    lengths[-1] = n-block*(k-1)
    cumulative = np.r_[0., np.cumsum(np.tile(values, 2))]
    means = (cumulative[starts+lengths]-cumulative[starts]).sum(axis=1)/n
    return np.quantile(means, [.025, .975])


def save(fig, name):
    fig.savefig(OUT / (name + ".pdf"), metadata={"CreationDate": None, "ModDate": None})
    plt.close(fig)


def revision_rows(filename):
    with (HERE / "revision" / filename).open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def panel_heading(ax, letter, title, unit):
    for y, text, weight, size, color in [
        (1.19, letter + "   " + title, "bold", 10.4, NAVY),
        (1.055, unit, "normal", 8.8, GREY),
    ]:
        ax.text(0, y, text, transform=ax.transAxes, ha="left", va="baseline",
                weight=weight, size=size, color=color)


def transfer():
    annual = [r for r in revision_rows("periods.csv") if r["period"].isdigit()]
    years = [int(r["period"]) for r in annual]
    fig, (coverage, thresholds) = plt.subplots(1, 2, figsize=(7.1, 2.96))
    fig.subplots_adjust(left=.065, right=.985, bottom=.26, top=.78, wspace=.28)
    panel_heading(coverage, "A", "Coverage on the traded share", "Share of outcomes below the forecast (%)")
    panel_heading(thresholds, "B", "Calibration from each history", "Median forecast / EWZ implied variance")
    for ax in (coverage, thresholds):
        ax.set_xticks([2017, 2020, 2023, 2026])
        ax.set_xlim(2016.75, 2026.55)
        ax.axvspan(2025.5, 2026.55, color="#E9EEEF", zorder=-1)
        ax.grid(axis="y", color=GRID, lw=.65)
    coverage.set(ylim=(0, 82), yticks=[0, 25, 50, 75])
    thresholds.set(ylim=(.40, .80), yticks=[.4, .5, .6, .7, .8])
    target = coverage.axhline(50, color=GREY, ls=(0, (3, 3)), lw=1.1, label="50% target")
    for field, color, marker, label in [
        ("us", NAVY, "o", "S&P 500 history"), ("local", TEAL, "D", "EWZ history"),
    ]:
        rates = [100 * int(r[field]) / int(r["n"]) for r in annual]
        multipliers = [float(r["median_" + field]) for r in annual]
        for ax, values in ((coverage, rates), (thresholds, multipliers)):
            ax.plot(years, values, color=color, marker=marker, ms=4.4,
                    lw=1.75, mfc="white" if field == "us" else color, mew=1, label=label)
    fig.legend(handles=[*thresholds.lines, target], loc="lower center", ncol=3,
               bbox_to_anchor=(.5, .002), frameon=False, handlelength=2.1, columnspacing=2.1)
    save(fig, "transfer")


def attribution():
    grid = revision_rows("exposure_grid.csv")
    sample = next(r for r in revision_rows("periods.csv") if r["period"] == "2017-25")
    intervals = json.loads((HERE / "revision/refit_intervals.json").read_text())
    fig, (sensitivity, refit) = plt.subplots(1, 2, figsize=(7.1, 3.04),
                                              gridspec_kw={"width_ratios": [1.12, 1]})
    fig.subplots_adjust(left=.065, right=.977, bottom=.24, top=.77, wspace=.24)
    panel_heading(sensitivity, "A", "Baseline sensitivity", "Option contribution (percentage points)")
    panel_heading(refit, "B", "Refitted 95% intervals", "Option contribution (percentage points)")
    gap = float(sample["gap_pp"])
    sensitivity.axhline(gap, color=GREY, ls=(0, (1.2, 2.4)), lw=1)
    sensitivity.axhline(0, color=GREY, lw=.75)
    for scale, color, style in [(1.2, COPPER, "--"), (1., TEAL, "-"), (.8, NAVY, "-.")]:
        rows = [r for r in grid if float(r["ewz_scale"]) == scale]
        values = [float(r["option_pp"]) for r in rows]
        sensitivity.plot([float(r["alpha"]) for r in rows], values, color=color, ls=style, lw=1.9)
        sensitivity.annotate(f"{scale:.1f}×", (1, values[-1]), xytext=(4, -2),
                             textcoords="offset points", color=color, fontsize=8.8, weight="bold")
    sensitivity.set(xlim=(-.035, 1.17), ylim=(-15, 45), yticks=[-10, 0, 10, 20, 30, 40],
                    xticks=[0, .25, .50, .75, 1], xlabel=r"Exposure exponent $\alpha$")
    sensitivity.grid(axis="y", color=GRID, lw=.65)
    refit.set(xlim=(-15, 41), ylim=(-.40, 1.57), xticks=[-10, 0, 10, 20, 30, 40], yticks=[])
    refit.grid(axis="x", color=GRID, lw=.65)
    refit.axvline(0, color=GREY, ls="--", lw=1.1)
    for y, key, label, marker in [(1, "fixed_notional_option", "Fixed variance notional", "D"),
                                  (0, "fixed_budget_option", "Fixed initial risk budget", "o")]:
        lower, _, upper = intervals[key]
        estimate = float(sample[key])
        refit.hlines(y, lower, upper, color=TEAL, lw=2.25)
        refit.vlines([lower, upper], y-.07, y+.07, color=TEAL, lw=1.3)
        refit.plot(estimate, y, marker=marker, color=TEAL, mfc="white", mew=1.7, ms=5.8)
        refit.text(-14.6, y+.19, label, size=9.0, weight="bold", bbox={"facecolor": "white", "edgecolor": "none", "pad": .3})
        limits = f"{estimate:.1f}  [{lower:.1f}, {upper:.1f}]".replace("-", "−")
        refit.text(estimate, y-.16, limits, ha="center", va="top", fontsize=8.6, bbox={"facecolor": "white", "edgecolor": "none", "pad": .3})
    save(fig, "attribution")


def lifecycle():
    notices = read_rows("ibov_notices.csv")
    starts = [r for r in notices if r["Action type"] == "NEWT"]
    ends = {r["Original Dissemination Identifier"]: r["day"] for r in notices if r["Action type"] == "TERM"}
    accrual = {r["effective"]: r for r in read_rows("ibov_accrual.csv")}
    cutoff = date(2026, 12, 11)
    fig, ax = plt.subplots(figsize=(7.1, 1.94))
    fig.subplots_adjust(left=.12, right=.685, top=.78, bottom=.19)
    for i, row in enumerate(starts):
        y = len(starts) - 1 - i
        start = date.fromisoformat(row["day"])
        end = ends.get(row["Dissemination Identifier"])
        stop = date.fromisoformat(end) if end else cutoff
        ax.hlines(y, start, stop, color=NAVY, lw=2.1)
        ax.plot(start, y, "o", color=NAVY, ms=4.7)
        ax.plot(stop, y, marker="x" if end else "o", color=TEAL, mfc="white", mew=1.5, ms=6.5)
        entry = accrual[row["day"]]
        floor = 100 * sqrt(252 * float(entry["sum_squared_log_returns"]) / int(entry["scheduled_returns"]))
        for x, value in [(1.17, 100 * float(row["Strike Price"])), (1.37, floor)]:
            ax.text(x, y, f"{value:.2f}", transform=ax.get_yaxis_transform(), ha="center", va="center")
    for x, label in [(1.17, "Strike"), (1.37, "Accrued floor")]:
        ax.text(x, 1.07, label, transform=ax.transAxes, ha="center", weight="bold", fontsize=9.4)
    event = date(2026, 10, 26)
    ax.axvline(event, ls=(0, (3, 3)), color=GREY, lw=.95)
    ax.text(event, 1.07, "Oct 26 return", transform=ax.get_xaxis_transform(), ha="center", fontsize=8.7)
    ax.set_ylim(-.45, len(starts)-.55)
    ax.set_xlim(date(2026, 4, 1), date(2026, 12, 22))
    ax.set_xticks([date(2026, m, 1) for m in (4, 6, 8, 10, 12)], ["Apr", "Jun", "Aug", "Oct", "Dec"])
    ax.set_yticks(range(len(starts)-1, -1, -1), [date.fromisoformat(r["day"]).strftime("%b %d").replace(" 0", " ") for r in starts])
    ax.grid(axis="y", color=GRID, lw=.65)
    save(fig, "contracts")


if __name__ == "__main__":
    transfer()
    attribution()
    lifecycle()
