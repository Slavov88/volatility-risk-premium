"""Build the ETF realized/implied ratio panel from the public_markets.py download cache.

Uses the repository's own parsers (public_markets.index_data, public_markets.prices) and
ratio construction (market_tests.market_ratios), skipping series that could not be downloaded.
Writes data_build/etf_panel.csv.gz and data_build/panel_manifest.json, then compares the paper's
median rule on each ETF with the committed market_screen.json.
Usage: python research/short_history_pooling/build_panel.py
"""
import csv
import gzip
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPL = HERE.parents[1] / "paper/transfer/replication"
sys.path.insert(0, str(REPL))
from market_tests import forecast, market_ratios, summarize  # noqa: E402
from public_markets import ETF, index_data, prices  # noqa: E402

CACHE, BUILD = HERE / "data_cache", HERE / "data_build"


def main():
    series, sources = {}, {}
    for symbol in ["SPX", "VIX", *ETF.values()]:
        path = CACHE / f"{symbol}.csv"
        if path.exists():
            series[symbol] = index_data(path.read_bytes())
            sources[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
    for symbol in ETF:
        path = CACHE / f"{symbol}.json"
        if path.exists():
            series[symbol] = prices(path.read_bytes())
            sources[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
    days = sorted(d for d in series["SPX"] if d.weekday() < 5)
    values = lambda s: [series[s].get(d) for d in days]  # noqa: E731
    panel = {"SPX": market_ratios(days, values("SPX"), values("VIX"))}
    missing = []
    for etf, index in ETF.items():
        if etf in series and index in series:
            panel[etf] = market_ratios(days, values(etf), values(index))
        else:
            missing.append(f"{etf}/{index}")
    BUILD.mkdir(exist_ok=True)
    with gzip.open(BUILD / "etf_panel.csv.gz", "wt", newline="") as s:
        w = csv.writer(s)
        w.writerow(["market", "origin", "rv_iv"])
        for m, data in panel.items():
            for d in sorted(data):
                w.writerow([m, d.isoformat(), repr(data[d])])
    screen = json.loads((REPL / "revision/market_screen.json").read_text())
    check = {}
    for m in panel:
        if m == "SPX":
            continue
        mine = summarize(forecast(panel["SPX"], panel[m], 5, 1000).values())
        paper = screen.get(m, {}).get("available")
        check[m] = {"mine": mine, "paper_market_screen": paper, "identical": mine == paper}
    manifest = {"missing_series": missing, "source_sha256": sources,
                "first_last": {m: [str(min(d)), str(max(d)), len(d)] for m, d in panel.items() if d},
                "median_rule_check": check}
    (BUILD / "panel_manifest.json").write_text(json.dumps(manifest, indent=1))
    print(json.dumps({"missing": missing, "first_last": manifest["first_last"]}, indent=0))
    for m, c in check.items():
        print(m, "identical" if c["identical"] else "DIFFERS", c["mine"], c["paper_market_screen"])


if __name__ == "__main__":
    main()
