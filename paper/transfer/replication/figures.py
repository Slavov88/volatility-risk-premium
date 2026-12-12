"""Generate all manuscript vector figures and report the paired block intervals."""
from pathlib import Path
from datetime import date
from math import sqrt
import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np
from verify import COLUMNS, hits, read_rows, scores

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


def indicators(rows):
    return np.array([[float(r["realized_ratio"]) <= float(r[c]) for c in COLUMNS]
                     for r in rows], dtype=float).T


def save(fig, name):
    fig.savefig(OUT / (name+".pdf"), metadata={"CreationDate":None, "ModDate":None})
    plt.close(fig)


def transfer(groups):
    fig, (design, ax) = plt.subplots(1, 2, figsize=(7.15, 2.64),
        gridspec_kw={"width_ratios":[.85, 1.65]})
    fig.subplots_adjust(left=.015,right=.92,bottom=.33,top=.81,wspace=.61)
    design.axis("off")
    design.set_title("A   Forecast inputs", loc="left", fontsize=11, weight="bold", pad=13)
    for y, label, value in [(0.92,"Current option signal","EWZ options"),(.57,"Calibration history","S&P 500 or EWZ"),
                           (.22,"Realized outcome","Next 30 days of EWZ")]:
        design.text(0,y,label,size=9,color=GREY,transform=design.transAxes)
        design.text(0,y-.14,value,size=10,weight="bold",transform=design.transAxes)
    ax.set_title("B   Share of outcomes covered",loc="left",fontsize=11,weight="bold",pad=13)
    ax.axvline(50,color="#777777",ls="--",lw=1)
    for y, (cohort, label) in enumerate([("later","2026"),("historical","2017–25")]):
        rows=groups["trailing",cohort]; us,_,_,local=hits(rows)
        rates=[100*us/len(rows),100*local/len(rows)]
        ax.plot(rates,[y,y],color="#bdc7c7",lw=2,zorder=1)
        for rate,colour,marker,dy in zip(rates,[NAVY,TEAL],["o","D"],[-.19,.18]):
            ax.plot(rate,y,marker=marker,color=colour,ms=6)
            ax.text(rate,y+dy,f"{rate:.1f}%",ha="center",va="center",fontsize=9.6,color=colour)
        d=indicators(rows);print(cohort, "gap 95% block interval (pp)",interval(100*(d[3]-d[0])))
    ax.set_yticks([0,1],["2026","2017–25"]); ax.tick_params(axis="y",length=0)
    ax.set_ylim(-.45,1.43);ax.set_xlim(20,65);ax.set_xticks([20,30,40,50,60]);ax.set_xlabel("Coverage (%)")
    handles=[Line2D([],[],marker=m,linestyle="",color=c,label=l) for m,c,l in
             [("o",NAVY,"US history"),("D",TEAL,"EWZ history")]]
    fig.legend(handles=handles,ncol=2,loc="lower center",bbox_to_anchor=(.67,-.01),frameon=False,fontsize=9)
    save(fig,"transfer")


def attribution(groups):
    fig,ax=plt.subplots(figsize=(7.15,2.95))
    fig.subplots_adjust(left=.33,right=.97,bottom=.32,top=.93)
    policies=[("fixed_notional","Fixed variance notional"),("inverse_vol","Inverse trailing volatility"),
              ("fixed_budget","Fixed initial risk budget"),("geometric","Geometric return model"),
              ("smear","Arithmetic return model")]
    ax.axvline(0,color="#a4b0b3",lw=1); ax.grid(axis="x",color="#e1e6e6")
    for y,(policy,label) in enumerate(policies[::-1]):
        rows=groups[policy,"historical"]; u,p,o,l=indicators(rows)
        for vals,dy,colour,marker in [(50*(p-u+l-o),.13,NAVY,"o"),(50*(o-u+l-p),-.13,TEAL,"D")]:
            val=np.mean(vals);low,high=interval(vals)
            ax.errorbar(val,y+dy,xerr=[[val-low],[high-val]],fmt=marker,color=colour,
                        ms=5,capsize=2,elinewidth=1.2)
            print(policy, round(val,2),np.round([low,high],2))
    ax.set_yticks(range(5),[name for _,name in policies[::-1]]);ax.tick_params(axis="y",length=0)
    ax.set_ylim(-.55,4.55);ax.set_xlim(-6,35);ax.set_xlabel("Contribution to the coverage gap (percentage points)")
    handles=[Line2D([],[],marker=m,linestyle="",color=c,label=l) for m,c,l in
             [("o",NAVY,"Realized risk relative to baseline"),("D",TEAL,"Baseline relative to option price")]]
    fig.legend(handles=handles,loc="lower center",ncol=2,frameon=False,fontsize=9)
    save(fig,"attribution")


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
    data=scores()
    transfer(data)
    attribution(data)
    lifecycle()
