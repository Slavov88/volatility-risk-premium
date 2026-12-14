"""Write the pgfplots data tables for the manuscript (figures are drawn in LaTeX from data/*.dat).

Reads the archived runs in research/short_history_pooling/results. The per-market 95th percentiles in
data/q95.dat are descriptive (all origins of each series, circular block bootstrap, block 126, 1,999 draws,
seed 20261231); they are recomputed here from the derived panels in research/short_history_pooling/data_build.
Usage: python paper/multiplier/make_data.py
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
RS = HERE.parents[1] / "research/short_history_pooling"
RES = RS / "results"
OUT = HERE / "data"
OUT.mkdir(exist_ok=True)
sys.path.insert(0, str(RS))
from pilot import block_indices  # noqa: E402

US = [("SPX", "S\\&P 500"), ("EWZ", "Brazil (EWZ)"), ("EEM", "Emerging (EEM)"), ("EFA", "Developed (EFA)"),
      ("FXI", "China (FXI)"), ("GDX", "Gold miners (GDX)"), ("GLD", "Gold (GLD)"), ("SLV", "Silver (SLV)"),
      ("USO", "Oil (USO)"), ("TLT", "Treasuries (TLT)")]
INTL = [("VSTOXX", "Euro area"), ("VDAX", "Germany"), ("INDIAVIX", "India"), ("ASXVIX", "Australia"),
        ("NIKKEIVI", "Japan"), ("BTC", "Bitcoin"), ("ETH", "Ether")]


def wilson(p, n, z=1.96):
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return c - h, c + h


def boot_q(y, q, rng, draws=1999):
    idx = block_indices(len(y), draws, rng)
    return np.array([np.quantile(y[i], q) for i in idx])


def write(name, df):
    fmt = lambda v: f"{v:.4f}" if isinstance(v, (float, np.floating)) else str(v)  # noqa: E731
    lines = [" ".join(df.columns)] + [" ".join(fmt(v) for v in row) for row in df.itertuples(index=False)]
    (OUT / name).write_text("\n".join(lines) + "\n", encoding="utf-8")


def q95_table():
    rng = np.random.default_rng(20261231)
    us = pd.read_csv(RS / "data_build/etf_panel.csv.gz")
    intl = pd.read_csv(RS / "data_build/intl_panel.csv")
    rows = []
    for code, lab in US + INTL:
        src = us if code in dict(US) else intl
        y = src[src.market == code].sort_values("origin").rv_iv.values
        y = y[np.isfinite(y)]
        b = boot_q(y, 0.95, rng)
        grp = "crypto" if code in ("BTC", "ETH") else ("intl" if code in dict(INTL) else "us")
        rows.append(dict(label="{" + lab + "}", q=np.quantile(y, .95), lo=np.quantile(b, .025),
                         hi=np.quantile(b, .975), group=grp, n=len(y)))
    df = pd.DataFrame(rows)
    df["y"] = np.arange(len(df))[::-1] + np.where(df.group == "us", 2.0, np.where(df.group == "intl", 1.0, 0.0))
    df["em"] = df.q - df.lo
    df["ep"] = df.hi - df.q
    df = df[["y", "q", "em", "ep", "group", "n", "label"]]
    write("q95.dat", df)
    for g in ("us", "intl", "crypto"):
        write(f"q95_{g}.dat", df[df.group == g])


def coverage_table():
    s11 = pd.read_csv(RES / "state11_20261214T163038Z/per_series.csv")
    s11 = s11[s11.tau == 0.95].set_index("market")
    h12 = {h["holdout"]: h for h in json.loads((RES / "holdout12_20261214T163213Z/results.json").read_text())["holdouts"]}
    i15 = pd.read_csv(RES / "intl15_20261214T164957Z/per_market.csv").set_index("market")
    rows = []
    for code, lab in US:
        r = s11.loc[code]
        rows.append(("us", lab, r.cov_const, r.n / 21.0))
    for k, lab in (("H1_2026", "Ten U.S. series, 2026"), ("H2_SMH", "SMH, launched 2025"),
                   ("H3_SPX_1990_2004", "S\\&P 500, 1990--2004")):
        rows.append(("hold", lab, h12[k]["cov_0.95"], h12[k]["n_nov_0.95"]))
    for code, lab in INTL:
        r = i15.loc[code]
        rows.append(("crypto" if code in ("BTC", "ETH") else "intl", lab, r["cov_0.95"], r.n_nov))
    out = []
    y = len(rows) + 3
    last = None
    for g, lab, p, n in rows:
        if last is not None and g != last and not (last == "intl" and g == "crypto"):
            y -= 1
        lo, hi = wilson(p, n)
        out.append(dict(y=y, p=100 * p, em=100 * (p - lo), ep=100 * (hi - p), group=g, label="{" + lab + "}"))
        y -= 1; last = g
    out = pd.DataFrame(out)
    write("coverage.dat", out)
    for g in ("us", "hold", "intl", "crypto"):
        write(f"coverage_{g}.dat", out[out.group == g])


def launch_table():
    e1 = pd.read_csv(RES / "e123_20261214T151529Z/e1_joint.csv")
    e1 = e1[e1.taus == "tail"]
    for rule, name in (("POOL", "launch_pool.dat"), ("CONST", "launch_fixed.dat")):
        d = e1[e1.rule == rule].sort_values("k").reset_index(drop=True)
        write(name, pd.DataFrame(dict(x=np.arange(len(d)), k=d.k, g=100 * d.G, em=100 * (d.G - d.lo),
                                      ep=100 * (d.hi - d.G))))
    i15 = pd.read_csv(RES / "intl15_20261214T164957Z/per_market.csv").set_index("market")
    write("launch_intl.dat", pd.DataFrame([dict(y=len(INTL) - 1 - i, g=100 * i15.loc[c].launch_G_tail,
                                                group="crypto" if c in ("BTC", "ETH") else "intl", label="{" + l + "}")
                                           for i, (c, l) in enumerate(INTL)]))


def hist_table():
    us = pd.read_csv(RS / "data_build/etf_panel.csv.gz")
    y = us[us.market.isin([c for c, _ in US])].rv_iv.values
    y = y[np.isfinite(y)]
    edges = np.arange(0, 4.0001, 0.1)
    h, _ = np.histogram(np.clip(y, 0, 3.999), bins=edges)
    dens = h / len(y) / 0.1
    write("hist.dat", pd.DataFrame(dict(x=edges[:-1], d=dens)))
    (OUT / "hist_stats.tex").write_text("\\def\\HistN{%d}\\def\\HistAbove{%.1f}\\def\\HistTail{%.1f}\n"
                                         % (len(y), 100 * (y > 1.7847582164158555).mean(), 100 * (y >= 4).mean()))


def model_table():
    s9 = json.loads((RES / "sv9_20261214T154830Z/results.json").read_text())
    s10 = json.loads((RES / "sv10_20261214T160931Z/results.json").read_text())["models"]
    rows = [("Heston", s9["models"]["M1_heston_prop"]), ("Log-normal OU", s9["models"]["M3_logou"]),
            ("Rough volatility", s9["models"]["M4_rough"]), ("Rough + clustered jumps", s10["C2_hawkes08"]),
            ("Rough + jumps", s10["C0_poisson"])]
    write("models.dat", pd.DataFrame([dict(y=i, q95=r["q95"], q90=r["q90"], txt=f"{r['q95']:.2f}", label="{" + n + "}")
                                      for i, (n, r) in enumerate(rows)]))
    e = s9["empirical"]["q95"]
    (OUT / "models_empirical.tex").write_text(
        "\\def\\EmpQ{%.3f}\\def\\EmpLo{%.3f}\\def\\EmpHi{%.3f}\n" % (e[0], e[1], e[2]))


if __name__ == "__main__":
    q95_table(); coverage_table(); launch_table(); model_table(); hist_table()
    print("tables written to", OUT)
