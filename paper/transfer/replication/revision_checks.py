"""Rebuild descriptive and sensitivity tables for the referee revision."""

import csv
import gzip
import json
from collections import defaultdict
from datetime import date
from pathlib import Path
from statistics import median
import numpy as np
from figures import interval
from market_tests import forecast, summarize, years_before
from verify import COLUMNS, contributions, hits, scores

OUT = Path(__file__).resolve().parent / "revision"


def write_table(name, rows):
    with (OUT / name).open("w", newline="", encoding="utf-8") as s:
        writer = csv.DictWriter(s, list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def read(name):
    with gzip.open(OUT / name, "rt", encoding="utf-8-sig") as s:
        return list(csv.DictReader(s))


def values(rows, key):
    return np.array([float(r[key]) for r in rows])


def panel():
    grouped = scores()
    models = ["trailing", "fixed_notional", "fixed_budget"]
    both = {key: grouped[key, "historical"] + grouped[key, "later"] for key in models}
    periods = [(str(y), y, y) for y in range(2017, 2027)]
    periods += [
        ("2017-19", 2017, 2019),
        ("2020-22", 2020, 2022),
        ("2023-25", 2023, 2025),
        ("2017-25", 2017, 2025),
    ]
    report = []
    for label, lo, hi in periods:
        rows = [r for r in both["trailing"] if lo <= int(r["date"][:4]) <= hi]
        n = len(rows)
        u, p, o, l = hits(rows)
        record = dict(
            period=label,
            n=n,
            us=u,
            local=l,
            gap_pp=100 * (l - u) / n,
            median_ratio=median(values(rows, "local") / values(rows, "us")),
            median_us=median(values(rows, "us")),
            median_local=median(values(rows, "local")),
        )
        for key in models[1:]:
            compare = [r for r in both[key] if lo <= int(r["date"][:4]) <= hi]
            assert [r["date"] for r in rows] == [r["date"] for r in compare]
            record[key + "_physical"], record[key + "_option"] = contributions(
                hits(compare), n
            )
        report.append(record)
    write_table("periods.csv", report)
    loss = []
    for cohort in ("historical", "later"):
        rows = grouped["trailing", cohort]
        x, u, l = [values(rows, k) for k in ("realized_ratio", "us", "local")]
        variables = {
            "gap_pp": 100 * ((x <= l).astype(float) - (x <= u)),
            "local_excess_over_50_pp": 100 * (x <= l) - 50,
            "us_mae_minus_local_mae": abs(x - u) - abs(x - l),
        }
        for name, value in variables.items():
            for block in (21, 63, 126, 252, 504):
                if block > len(x):
                    continue
                low, high = interval(value, block)
                loss.append(
                    dict(
                        period=cohort,
                        variable=name,
                        block=block,
                        estimate=value.mean(),
                        lower=low,
                        upper=high,
                    )
                )
        loss_values = {
            "unadjusted_Q": [int(sum(x <= 1)), float(abs(x - 1).mean())],
            "us": [int(sum(x <= u)), float(abs(x - u).mean())],
            "local": [int(sum(x <= l)), float(abs(x - l).mean())],
            "us_strictly_lower": int(sum(u < l)),
        }
        (OUT / (cohort + "_loss.json")).write_text(
            json.dumps(loss_values, indent=2) + "\n"
        )
    write_table("paired_intervals.csv", loss)
    log_parts = []
    for name in (
        "trailing",
        "fixed_notional",
        "inverse_vol",
        "fixed_budget",
        "geometric",
        "smear",
    ):
        u, p, o, l = [np.log(values(grouped[name, "historical"], c)) for c in COLUMNS]
        total = (l - u).mean()
        option = ((o - u + l - p) / 2).mean()
        log_parts.append(
            dict(
                model=name,
                log_gap=total,
                option_log_contribution=option,
                option_fraction=option / total,
            )
        )
    write_table("log_thresholds.csv", log_parts)


def histories():
    six = defaultdict(lambda: ({}, {}))
    for r in read("original_median_inputs.csv.gz"):
        u, b = six[r["market"]]
        day = date.fromisoformat(r["origin"])
        u[day] = float(r["spx_rv_iv"])
        b[day] = float(r["target_rv_iv"])
    originals = []
    market_periods = []
    periods = [(str(year), year, year) for year in range(2017, 2026)]
    periods.extend([("2017-19", 2017, 2019), ("2020-22", 2020, 2022), ("2023-25", 2023, 2025)])
    for market, (us, local) in sorted(six.items()):
        ledger = forecast(us, local, 5, 1000)
        originals.append(dict(market=market, **summarize(ledger.values())))
        for label, first, last in periods:
            sample = [row for day, row in ledger.items() if first <= day.year <= last]
            market_periods.append(dict(market=market, period=label, **summarize(sample),
                                       median_us=median(row[1] for row in sample),
                                       median_local=median(row[2] for row in sample)))
    write_table("original_markets.csv", originals)
    write_table("market_periods.csv", market_periods)
    u, b = six["EWZ"]
    first_common = min(u.keys() & b.keys())
    series = {}
    for years in (3, 5, 10):
        data = forecast(u, b, years, 200 * years)
        # Compare actual full-length histories. Initial partial windows are omitted.
        series[str(years)] = {
            t: v
            for t, v in data.items()
            if years_before(t, years) >= first_common
        }
    base = series["5"]
    common = set.intersection(*(set(d) for d in series.values()))
    results = []
    for key, ledger in series.items():
        results.append(dict(years=key, sample="all", **summarize(ledger.values())))
        results.append(
            dict(
                years=key,
                sample="matched",
                **summarize(ledger[t] for t in sorted(common)),
            )
        )
    write_table("lookbacks.csv", results)
    drops = []
    for key, l, r in [
        ("2015-16", date(2015, 1, 1), date(2017, 1, 1)),
        ("2020", date(2020, 1, 1), date(2021, 1, 1)),
    ]:
        for floor in (1000, 500):
            data = forecast(u, b, 5, floor, omit=(l, r))
            for year in ["all", *range(2017, 2026)]:
                keep = [
                    t
                    for t in sorted(data.keys() & base.keys())
                    if year == "all" or t.year == year
                ]
                if not keep:
                    continue
                same = summarize(base[t] for t in keep)
                change = summarize(data[t] for t in keep)
                drops.append(
                    dict(
                        omitted=key,
                        min_train=floor,
                        period=year,
                        n=len(keep),
                        before_pp=same["gap_pp"],
                        after_pp=change["gap_pp"],
                        threshold_ratio_before=median(
                            base[t][2] / base[t][1] for t in keep
                        ),
                        threshold_ratio_after=median(
                            data[t][2] / data[t][1] for t in keep
                        ),
                    )
                )
    write_table("episode_deletions.csv", drops)


def alternatives():
    idx = read("index_forecasts.csv.gz")
    y, u, l = [values(idx, k) for k in ("actual", "us", "index_local")]
    mae = abs(y - u) - abs(y - l)
    result = {
        "n": len(y),
        "first": idx[0]["date"],
        "last": idx[-1]["date"],
        "us": int(sum(y <= u)),
        "index_local": int(sum(y <= l)),
        "mae_gain": float(mae.mean()),
        "mae_gain_interval_126": interval(mae).tolist(),
    }
    (OUT / "index_fit.json").write_text(json.dumps(result, indent=2) + "\n")
    data = read("option_method_scores.csv.gz")
    methods = []
    for key in sorted({r["method"] for r in data}):
        rows = [r for r in data if r["method"] == key]
        methods.append(
            dict(
                method=key,
                **summarize(
                    (float(r["actual"]), float(r["us"]), float(r["local"]))
                    for r in rows
                ),
            )
        )
    write_table("option_methods.csv", methods)


if __name__ == "__main__":
    panel()
    histories()
    alternatives()
