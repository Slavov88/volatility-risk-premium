"""Build R/Q for international volatility indices and crypto (test 15) from data_cache_intl/.

Uses the repository's market_ratios (30 calendar days of squared close-to-close log returns, annualized 365/30,
divided by (index/100)^2). Writes data_build/intl_panel.csv and data_build/intl_manifest.json.
Usage: python research/short_history_pooling/build_intl.py
"""
import bisect
import csv
import io
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "paper/transfer/replication"))
from market_tests import market_ratios  # noqa: E402
from pilot import sha256  # noqa: E402

RAW = HERE / "data_cache_intl"
OUT = HERE / "data_build"


def yahoo(name):
    j = json.loads((RAW / f"yahoo_{name}.json").read_bytes())["chart"]["result"][0]
    off = j["meta"].get("gmtoffset", 0)
    out = {}
    for ts, c in zip(j["timestamp"], j["indicators"]["quote"][0]["close"]):
        if c is not None and c > 0:
            out[(datetime.fromtimestamp(ts + off, timezone.utc)).date()] = float(c)
    return out


def stoxx(name):
    out = {}
    for r in csv.reader(io.StringIO((RAW / name).read_text(encoding="utf-8-sig")), delimiter=";"):
        if len(r) >= 3 and r[0][:1].isdigit():
            v = float(r[2])
            if v > 0:
                out[datetime.strptime(r[0], "%d.%m.%Y").date()] = v
    return out


def nikkei():
    out = {}
    for r in csv.reader(io.StringIO((RAW / "nikkei_vi_daily.csv").read_bytes().decode("utf-8-sig", errors="replace"))):
        if r and r[0][:1].isdigit() and r[1] not in ("", "-"):
            out[datetime.strptime(r[0], "%Y/%m/%d").date()] = float(r[1])
    return out


def dvol(cur):
    out = {}
    for p in sorted(RAW.glob(f"deribit_dvol_{cur}_*.json")):
        for ts, o, h, lo, c in json.loads(p.read_bytes())["result"]["data"]:
            out[datetime.fromtimestamp(ts / 1000, timezone.utc).date()] = float(c)
    return out


PAIRS = {
    "VSTOXX": (lambda: yahoo("STOXX50E"), lambda: stoxx("stoxx_h_v2tx.txt")),
    "VDAX": (lambda: yahoo("GDAXI"), lambda: stoxx("stoxx_h_v1x.txt")),
    "INDIAVIX": (lambda: yahoo("NSEI"), lambda: yahoo("INDIAVIX")),
    "ASXVIX": (lambda: yahoo("AXJO"), lambda: yahoo("AXVI")),
    "NIKKEIVI": (lambda: yahoo("N225"), nikkei),
    "BTC": (lambda: yahoo("BTC-USD"), lambda: dvol("BTC")),
    "ETH": (lambda: yahoo("ETH-USD"), lambda: dvol("ETH")),
}


def main():
    rows, man = [], {}
    for m, (pf, qf) in PAIRS.items():
        px, iv = pf(), qf()
        days = sorted(d for d in px if d >= min(iv))
        r = market_ratios(days, [px[d] for d in days], [iv.get(d) for d in days])
        # each origin's 30-day window must have no gap longer than 7 calendar days in prices
        keep = {}
        for d, y in r.items():
            w = days[bisect.bisect_left(days, d):bisect.bisect_right(days, d + timedelta(days=30))]
            if w and max((b - a).days for a, b in zip(w, w[1:])) <= 7 and w[-1] >= d + timedelta(days=26):
                keep[d] = y
        for d, y in sorted(keep.items()):
            rows.append((m, d.isoformat(), y))
        man[m] = dict(price_days=len(days), index_days=len(iv), origins=len(keep), dropped_gaps=len(r) - len(keep),
                      first=min(keep).isoformat() if keep else None, last=max(keep).isoformat() if keep else None)
        print(m, man[m], flush=True)
    OUT.mkdir(exist_ok=True)
    with (OUT / "intl_panel.csv").open("w", newline="") as f:
        w = csv.writer(f); w.writerow(["market", "origin", "rv_iv"]); w.writerows(rows)
    raw = json.loads((RAW / "download_manifest.json").read_text())
    (OUT / "intl_manifest.json").write_text(json.dumps(dict(markets=man, raw=raw, build_sha256=sha256(Path(__file__))), indent=1))


if __name__ == "__main__":
    main()
