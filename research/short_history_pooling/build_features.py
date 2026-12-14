"""Daily HAR and implied-variance features for pilot 5, from the public_markets.py cache.

For each market and origin t (close of day t): y = R/Q (as in the panel), log Q, and log trailing realized
variance over 1, 5 and 22 sessions ending at t (annualized x252). The 1-session value is floored at 5% of
the 22-session value (known at t) so that zero-return days do not become extreme log outliers.
Writes data_build/features.csv.gz and checks y against data_build/etf_panel.csv.gz.
Usage: python research/short_history_pooling/build_features.py
"""
import sys
from math import log
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "paper/transfer/replication"))
from market_tests import market_ratios  # noqa: E402
from public_markets import ETF, index_data, prices  # noqa: E402

CACHE, BUILD = HERE / "data_cache", HERE / "data_build"
PAIRS = {"SPX": ("SPX", "VIX"), **{e: (e, i) for e, i in ETF.items() if e not in ("XLE", "FXE", "SMH")}}
FLOOR = 1e-12
RVD_FLOOR_SHARE = 0.05


def load(symbol):
    csv_path, json_path = CACHE / f"{symbol}.csv", CACHE / f"{symbol}.json"
    return index_data(csv_path.read_bytes()) if csv_path.exists() else prices(json_path.read_bytes())


def main():
    spx = load("SPX")
    days = sorted(d for d in spx if d.weekday() < 5)
    rows = []
    for market, (px_sym, iv_sym) in PAIRS.items():
        px, iv = load(px_sym), load(iv_sym)
        p = [px.get(d) for d in days]
        q = [iv.get(d) for d in days]
        ratios = market_ratios(days, p, q)
        r2 = np.array([log(b / a) ** 2 if a and b else np.nan for a, b in zip(p, p[1:])])  # r2[i]: day i -> i+1
        for i, d in enumerate(days):
            if d not in ratios or i < 22:
                continue
            past = r2[i - 22:i]  # returns ending at days i-21 .. i
            if np.isnan(past).any():
                continue
            rv = [252 * past[-1:].mean(), 252 * past[-5:].mean(), 252 * past.mean()]
            rv[0] = max(rv[0], RVD_FLOOR_SHARE * rv[2])
            rows.append((market, d.isoformat(), ratios[d], 2 * np.log(q[i] / 100), *np.log(np.maximum(rv, FLOOR))))
    f = pd.DataFrame(rows, columns=["market", "origin", "y", "logQ", "logRVd", "logRVw", "logRVm"])
    BUILD.mkdir(exist_ok=True)
    f.to_csv(BUILD / "features.csv.gz", index=False)
    panel = pd.read_csv(BUILD / "etf_panel.csv.gz")
    m = f.merge(panel, on=["market", "origin"], how="left")
    print("rows", len(f), "| matched to panel", m.rv_iv.notna().sum(), "| max |y - panel|", float(np.nanmax(abs(m.y - m.rv_iv))))
    print("panel rows without features (first 22 sessions or a missing return):",
          len(panel[panel.market.isin(PAIRS)]) - m.rv_iv.notna().sum())
    print("1-session values at the floor:", int((f.logRVd <= np.log(RVD_FLOOR_SHARE * np.exp(f.logRVm)) + 1e-9).sum()))
    print(f.groupby("market").origin.agg(["min", "max", "count"]).to_string())


if __name__ == "__main__":
    main()
