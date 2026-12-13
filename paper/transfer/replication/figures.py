"""Generate all manuscript vector figures and report the paired block intervals."""
from pathlib import Path
from datetime import date
from math import sqrt
import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import csv
import numpy as np
from verify import read_rows

OUT = Path(__file__).resolve().parents[1] / "figures"
NAVY, TEAL, GREY = "#243D55", "#007A71", "#525E65"
plt.rcParams.update({"font.family":"DejaVu Sans", "font.size":10.5, "pdf.fonttype":42,
                     "axes.spines.top":False, "axes.spines.right":False,
                     "axes.spines.left":False, "axes.edgecolor":"#b9c3c6",
                     "axes.labelcolor":NAVY, "text.color":NAVY, "xtick.color":GREY,
                     "ytick.color":NAVY, "axes.axisbelow":True, "savefig.transparent":True})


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
    fig.savefig(OUT / (name+".pdf"), metadata={"CreationDate":None, "ModDate":None})
    plt.close(fig)



def transfer():
    with (OUT.parent / "replication/revision/periods.csv").open() as stream:
        annual = [row for row in csv.DictReader(stream) if row["period"].isdigit()]
    years = np.array([int(row["period"]) for row in annual])
    fig, (coverage, thresholds) = plt.subplots(1, 2, figsize=(7.1, 2.45), layout="constrained")
    coverage.axhline(50, color=GREY, ls="--", lw=.9)
    for field, color, marker, label in [("local", TEAL, "D", "EWZ history"), ("us", NAVY, "o", "US history")]:
        rates = [100 * int(r[field]) / int(r["n"]) for r in annual]
        coverage.plot(years, rates, color=color, marker=marker, ms=3.8, lw=1.6, label=label)
        thresholds.plot(years, [float(r["median_" + field]) for r in annual],
                        color=color, marker=marker, ms=3.8, lw=1.6)
    coverage.set_title("A   Outcomes below forecast", loc="left", fontsize=10.4, weight="bold")
    coverage.set_ylabel("Coverage (%)")
    coverage.set_ylim(0, 83)
    coverage.legend(ncol=2, loc="lower left", bbox_to_anchor=(-.05, -.39), frameon=False, fontsize=8.4)
    thresholds.set_title("B   Median forecast multipliers", loc="left", fontsize=10.4, weight="bold")
    thresholds.set_ylabel("Forecast / implied variance")
    for ax in (coverage, thresholds):
        ax.set_xticks([2017, 2019, 2021, 2023, 2025, 2026], ["17", "19", "21", "23", "25", "26"])
        ax.set_xlim(2016.6, 2026.45)
        ax.axvspan(2025.5, 2026.45, color="#f0f3f3", zorder=-1)
        ax.grid(axis="y", color="#e1e6e6")
    save(fig, "transfer")


def attribution():
    with (OUT.parent / "replication/revision/exposure_grid.csv").open() as stream:
        grid = list(csv.DictReader(stream))
    fig, ax = plt.subplots(figsize=(7.1, 2.65), layout="constrained")
    ax.axhline(0, lw=.9, color=GREY)
    ax.axhline(28.3377542, ls=":", lw=1.2, color=GREY, label="Total coverage gap")
    for scale, color, style in [(1.2, "#a85c27", "--"), (1., TEAL, "-"), (.8, NAVY, "-.")]:
        rows = [r for r in grid if float(r["ewz_scale"]) == scale]
        ax.plot([float(r["alpha"]) for r in rows], [float(r["option_pp"]) for r in rows],
                lw=2, ls=style, color=color, label=f"EWZ scale {scale:.1f}")
    ax.set_xticks([0., .25, .5, .75, 1.], ["0 (fixed notional)", "0.25", "0.50", "0.75", "1 (fixed budget)"])
    ax.set_xlabel(r"Exposure exponent $\alpha$")
    ax.set_ylabel("Option component (pp)")
    ax.grid(axis="y", color="#e1e6e6")
    ax.legend(loc="upper left", bbox_to_anchor=(1, 1), frameon=False, fontsize=8.7)
    save(fig, "attribution")


def lifecycle():
    notices = read_rows("ibov_notices.csv")
    starts = [r for r in notices if r["Action type"] == "NEWT"]
    ends = {r["Original Dissemination Identifier"]:r["day"] for r in notices if r["Action type"] == "TERM"}
    accrual = {r["effective"]:r for r in read_rows("ibov_accrual.csv")}
    fig,ax = plt.subplots(figsize=(7.15,2.14))
    fig.subplots_adjust(left=.14,right=.69,top=.78,bottom=.20)
    cutoff = date(2026,12,11)
    for i,r in enumerate(starts):
        y = 2-i
        start = date.fromisoformat(r["day"])
        end = ends.get(r["Dissemination Identifier"])
        stop = date.fromisoformat(end) if end else cutoff
        ax.hlines(y,start,stop,color=NAVY,lw=2)
        ax.plot(start,y,"o",color=NAVY,ms=5)
        ax.plot(stop,y,marker="x" if end else "o",color=TEAL,mfc="white",ms=7)
        a = accrual[r["day"]]
        floor = 100*sqrt(252*float(a["sum_squared_log_returns"])/int(a["scheduled_returns"]))
        for x,value in ((1.14,100*float(r["Strike Price"])),(1.38,floor)):
            ax.text(x,y,f"{value:.2f}",transform=ax.get_yaxis_transform(),ha="center",va="center")
    for x,label in ((1.14,"Strike"),(1.38,"Floor")):
        ax.text(x,1.05,label,transform=ax.transAxes,ha="center",weight="bold")
    ax.axvline(date(2026,10,26),ls="--",color=GREY,lw=.9)
    ax.text(mdates.date2num(date(2026,10,26)),2.58,"Oct 26 return",ha="center",size=8.5)
    ax.set_ylim(-.45,2.52)
    ax.set_xlim(date(2026,4,1),date(2026,12,22))
    ticks=[date(2026,m,1) for m in (4,6,8,10,12)]
    ax.set_xticks(ticks,["Apr","Jun","Aug","Oct","Dec"])
    ax.set_yticks([2,1,0],["Apr 7","Sep 23","Oct 14"]);ax.tick_params(axis="y",length=0)
    save(fig,"contracts")


if __name__ == "__main__":
    transfer()
    attribution()
    lifecycle()
