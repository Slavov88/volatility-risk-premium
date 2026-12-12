"""Retrieve a separate source vintage. Build NY-session price inputs and ETF comparison panels."""

import argparse
import csv
import hashlib
import io
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

from market_tests import forecast, market_ratios, summarize

ETF = {
    "EWZ": "VXEWZ",
    "EEM": "VXEEM",
    "EFA": "VXEFA",
    "FXI": "VXFXI",
    "GDX": "VXGDX",
    "XLE": "VXXLE",
    "GLD": "GVZ",
    "USO": "OVX",
    "FXE": "EVZ",
    "SLV": "VXSLV",
    "TLT": "VXTLT",
    "SMH": "VXSMH",
}
END = date(2026, 12, 10)


def acquire(task, cache):
    name, urls, parser = task
    errors = []
    for url in urls:
        try:
            path = cache / name
            if path.exists():
                raw = path.read_bytes()
                url = path.with_suffix(".source").read_text()
            else:
                req = Request(
                    url,
                    headers={"User-Agent": "Mozilla/5.0 (academic data replication)"},
                )
                with urlopen(req, timeout=30) as response:
                    raw = response.read()
            data = parser(raw)
            if not data:
                raise ValueError("empty series")
            if not path.exists():
                path.write_bytes(raw)
                path.with_suffix(".source").write_text(url)
            return (
                name,
                data,
                {
                    "url": url,
                    "sha256": hashlib.sha256(raw).hexdigest(),
                    "first": str(min(data)),
                    "last": str(max(data)),
                    "rows": len(data),
                },
            )
        except (OSError, ValueError, KeyError, IndexError) as exc:
            errors.append(str(exc))
    return name, {}, {"unavailable": errors, "attempts": urls}


def index_data(raw):
    rows = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
    out = {}
    for r in rows:
        day, value = list(r.values())[0], list(r.values())[-1]
        if value in ("", ".", None):
            continue
        d = (
            datetime.strptime(day, "%m/%d/%Y").date()
            if "/" in day
            else date.fromisoformat(day)
        )
        if date(2005, 1, 1) <= d <= END and float(value) > 0:
            out[d] = float(value)
    return out


def prices(raw):
    data = json.loads(raw)["chart"]["result"][0]
    return {
        datetime.fromtimestamp(t, timezone.utc).date(): p
        for t, p in zip(data["timestamp"], data["indicators"]["quote"][0]["close"])
        if p and p > 0 and datetime.fromtimestamp(t, timezone.utc).date() <= END
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path, help="directory for local vendor downloads")
    parser.add_argument(
        "output", type=Path, help="empty or existing directory for computed results"
    )
    args = parser.parse_args()
    args.cache.mkdir(exist_ok=True, parents=True)
    args.output.mkdir(exist_ok=True, parents=True)
    tasks = []
    for symbol in ["SPX", "VIX", *ETF.values()]:
        urls = [
            f"https://cdn.cboe.com/api/global/us_indices/daily_prices/{symbol}_History.csv",
            f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={symbol}CLS&cosd=2005-01-01&coed=2026-12-10",
        ]
        tasks.append((symbol + ".csv", urls, index_data))
    for symbol in ETF:
        urls = [
            f"https://query{server}.finance.yahoo.com/v8/finance/chart/{symbol}?period1=1104537600&period2=1796947200&interval=1d&events=div%2Csplits"
            for server in [1, 2]
        ]
        tasks.append((symbol + ".json", urls, prices))
    with ThreadPoolExecutor(max_workers=5) as pool:
        result = list(pool.map(lambda task: acquire(task, args.cache), tasks))
    failures = {name: report for name, data, report in result if not data}
    if failures:
        raise RuntimeError(f"Unable to compare the specified universe: {failures}")
    series = {Path(n).stem: d for n, d, r in result}
    (args.output / "market_sources.json").write_text(
        json.dumps({n: r for n, d, r in result}, indent=2) + "\n"
    )
    days = sorted(d for d in series["SPX"] if d.weekday() < 5)

    def values(symbol):
        return [series[symbol].get(d) for d in days]

    with (args.cache / "fresh_daily.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["date", "spx", "vix", "ewz", "ewz_iv"])
        writer.writerows(
            zip(days, values("SPX"), values("VIX"), values("EWZ"), values("VXEWZ"))
        )
    us = market_ratios(days, values("SPX"), values("VIX"))
    ledgers = {}
    for symbol, index in ETF.items():
        local = market_ratios(days, values(symbol), values(index))
        ledgers[symbol] = forecast(us, local, 5, 1000)
    quotes = values("VXEWZ")
    repeated = {
        days[i] for i in range(1, len(days)) if quotes[i] and quotes[i] == quotes[i - 1]
    }
    ewz = market_ratios(days, values("EWZ"), quotes)
    screened = forecast(
        us, {d: v for d, v in ewz.items() if d not in repeated}, 5, 1000
    )
    matched = sorted(screened.keys() & ledgers["EWZ"].keys())
    crude = {
        "observed_2017_25": sum(
            q is not None for d, q in zip(days, quotes) if 2017 <= d.year <= 2025
        ),
        "missing_weekday_session_close": [
            str(d) for d, q in zip(days, quotes) if 2017 <= d.year <= 2025 and q is None
        ],
        "repeat_previous_session_2017_25": sum(
            2017 <= d.year <= 2025 for d in repeated
        ),
        "ordinary_on_matched": summarize(ledgers["EWZ"][d] for d in matched),
        "retrained_without_repeats": summarize(screened[d] for d in matched),
    }
    (args.output / "repeat_closes.json").write_text(json.dumps(crude, indent=2) + "\n")
    core = ("EWZ", "EEM", "EFA", "FXI", "GDX", "XLE", "GLD", "USO")
    common = set.intersection(*(set(ledgers[k]) for k in core))
    if not common:
        raise ValueError("No dates common to all eight comparison ETFs")
    summary = {}
    for k, data in ledgers.items():
        common_dates = sorted(set(data) & common)
        summary[k] = {
            "index": ETF[k],
            "available": summarize(data.values()),
            "common": summarize(data[d] for d in common_dates),
            "first": str(min(data)) if data else None,
            "last": str(max(data)) if data else None,
            "common_first": str(common_dates[0]) if common_dates else None,
            "common_last": str(common_dates[-1]) if common_dates else None,
        }
    (args.output / "market_screen.json").write_text(
        json.dumps(summary, indent=2) + "\n"
    )
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
