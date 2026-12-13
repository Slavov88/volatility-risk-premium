"""Re-score the released forecast panel and check the paper's cash and pricing exhibits."""
import csv
import gzip
import hashlib
import json
import subprocess
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta
from decimal import Decimal
from math import isclose, sqrt
from pathlib import Path
from statistics import mean, median
from bisect import bisect_left
from market_tests import years_before

HERE = Path(__file__).resolve().parent
COLUMNS = ("us", "local_physical", "local_option", "local")


def read_rows(name):
    path = HERE / name
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def scores():
    groups = defaultdict(list)
    for row in read_rows("forecast_scores.csv.gz"):
        period = "later" if row["date"] >= "2026" else "historical"
        groups[row["baseline"], period].append(row)
    return groups


def hits(rows):
    return [sum(float(r["realized_ratio"]) <= float(r[c]) for r in rows) for c in COLUMNS]


def disjoint(rows):
    selected = []
    next_day = date.min
    for row in sorted(rows, key=lambda r: r["date"]):
        day = date.fromisoformat(row["date"])
        if day >= next_day:
            selected.append(row)
            next_day = day + timedelta(days=30)
    return selected


def contributions(counts, n):
    us, physical, option, local = counts
    return (50 * (physical - us + local - option) / n,
            50 * (option - us + local - physical) / n)


def check_revision(groups):
    directory = HERE / "revision"
    original_plan = (directory / "original_market_design.txt").read_bytes()
    assert hashlib.sha256(original_plan).hexdigest() == "351f964b0b926a741f6dfbeb9533fbb7699a148677dede83893cc107d219a11b"
    for report in read_rows("revision/periods.csv"):
        first, _, end = report["period"].partition("-")
        last = "20" + end if end else first
        for model in ("fixed_budget", "fixed_notional"):
            rows = [r for cohort in ("historical", "later") for r in groups[model, cohort]
                    if first <= r["date"][:4] <= last]
            counts = hits(rows)
            assert (len(rows), counts[0], counts[3]) == tuple(int(report[k]) for k in ("n", "us", "local"))
            assert isclose(contributions(counts, len(rows))[1], float(report[model + "_option"]))
        for rule in ("us", "local"):
            assert isclose(median(float(r[rule]) for r in rows), float(report["median_" + rule]))
    for cohort in ("historical", "later"):
        rows = groups["trailing", cohort]
        actual = [float(r["realized_ratio"]) for r in rows]
        naive = json.loads((directory / (cohort + "_loss.json")).read_text())["unadjusted_Q"]
        assert sum(x <= 1 for x in actual) == naive[0] and isclose(mean(abs(x - 1) for x in actual), naive[1])
    index = {date.fromisoformat(r["date"]): float(r["realized_over_ewz_implied"])
             for r in read_rows("revision/index_training_ratios.csv.gz")}
    dates = sorted(index)
    forecast_by_day = {r["date"]: r for r in read_rows("revision/index_forecasts.csv.gz")}
    rebuilt = 0
    for row in groups["trailing", "historical"]:
        day = date.fromisoformat(row["date"])
        start = bisect_left(dates, years_before(day, 5))
        end = bisect_left(dates, day - timedelta(days=30))
        if end - start < 1000:
            assert row["date"] not in forecast_by_day
            continue
        reference = forecast_by_day[row["date"]]
        assert isclose(index[day], float(reference["actual"]))
        assert isclose(float(row["us"]), float(reference["us"]))
        fitted = median(index[s] for s in dates[start:end])
        assert isclose(fitted, float(reference["index_local"]))
        rebuilt += 1
    assert rebuilt == len(forecast_by_day) == 2221
    assert [sum(float(r["actual"]) <= float(r[key]) for r in forecast_by_day.values())
            for key in ("us", "index_local")] == [1048, 1280]
    print("Annual decompositions, naive forecasts and 2,221 index-trained medians verified.")


def main():
    groups = scores()
    check_revision(groups)
    expected = {"trailing": (744, 1320), "fixed_notional": (743, 1309),
                "inverse_vol": (948, 1121), "fixed_budget": (1182, 881),
                "geometric": (712, 1185), "smear": (983, 876)}
    baseline = groups["trailing", "historical"]
    for name, pair in expected.items():
        rows = groups[name, "historical"]
        assert len(rows) == len({r["date"] for r in rows}) == 2262
        assert [r["date"] for r in rows] == [r["date"] for r in baseline]
        for r, ref in zip(rows, baseline):
            for col in ("us", "local", "realized_ratio"):
                assert abs(float(r[col]) - float(ref[col])) < 1e-8
        counts = hits(rows)
        assert counts == [623, *pair, 1264]
        print(name, counts, tuple(round(v, 2) for v in contributions(counts, len(rows))))
    for cohort, count, ends in (("historical", 108, (32, 65)), ("later", 11, (4, 4))):
        rows = disjoint(groups["trailing", cohort])
        assert len(rows) == count and tuple(hits(rows)[::3]) == ends
    for name, mid in (("fixed_notional", (68, 78)), ("fixed_budget", (91, 60))):
        later = groups[name, "later"]
        assert len(later) == 216 and hits(later) == [67, *mid, 83]
    for name in ("us", "local"):
        print("normalized absolute loss", name,
              mean(abs(float(r["realized_ratio"])-float(r[name])) for r in baseline))
    marks = {r["date"]: r for r in read_rows("valuation_scores.csv.gz")}
    assert set(marks) == {r["date"] for r in baseline}
    for target in ("adjusted_ratio", "nav_ratio", "benchmark_ratio"):
        print(target, [sum(float(marks[r["date"]][target]) <= float(r[c]) for r in baseline)
                       for c in ("us", "local")])
    share = [float(r["realized_ratio"]) <= float(r["us"]) for r in baseline]
    index = [float(marks[r["date"]]["benchmark_ratio"]) <= float(r["us"]) for r in baseline]
    assert sum(index) == 1065 and sum(i and not s for i, s in zip(index, share)) == 472
    assert sum(s and not i for i, s in zip(index, share)) == 30
    clock = read_rows("currency_clock.csv")
    assert len({r["date"] for r in clock}) == len(clock) == 693
    assert [sum(float(r[c]) <= float(r["us_ratio"]) for r in clock)
            for c in ("benchmark_ratio", "revalued_ratio", "share_ratio")] == [357, 280, 240]
    notices = read_rows("ibov_notices.csv")
    trades = {r["Dissemination Identifier"]: r for r in notices if r["Action type"] == "NEWT"}
    term = {r["Original Dissemination Identifier"]: r["day"] for r in notices
            if (r["Action type"], r["Event type"]) == ("TERM", "ETRM")}
    assert set(term) <= trades.keys()
    assert [(r["Effective Date"], round(100*float(r["Strike Price"]), 2), term.get(key))
            for key, r in trades.items()] == [
        ("2026-04-07", 29.55, "2026-10-29"), ("2026-09-23", 27., "2026-12-02"),
        ("2026-10-14", 27.4, None)]
    accrual = read_rows("ibov_accrual.csv")
    assert [round(100*sqrt(252*float(r["sum_squared_log_returns"])/int(r["scheduled_returns"])), 2)
            for r in accrual] == [25.07, 40.47, 42.40]
    pair = json.loads((HERE / "spx_pair.json").read_text())
    assert len({(r["effective"], r["expiry"]) for r in pair}) == 1
    executions = [datetime.fromisoformat(r["execution"].replace("Z", "+00:00")) for r in pair]
    assert (executions[1] - executions[0]).total_seconds() == 12
    variance, volatility = [100 * Decimal(r["strike"]) for r in pair]
    assert variance**2 - volatility**2 == Decimal("115.80")
    marks = defaultdict(Decimal)
    positions = json.loads((HERE / "fund_positions.json").read_text())
    assert len(positions) == 4
    for r in positions:
        assert Decimal(r["notional"]) == 170_000 and r["expiry"] == "2020-09-18"
        assert (r["asset"], r["direction"], r["strike"]) in {
            ("EEM", "receive", 23), ("SPX", "pay", 21.5)}
        marks[r["date"]] += Decimal(r["fair_value_usd"])
    assert marks["2020-04-30"] == Decimal("-98384.44")
    assert marks["2020-07-31"] - marks["2020-04-30"] == Decimal("-129178.58")
    for name in ("paired_tail_identification", "paired_tail_density",
                 "paired_tail_density_ratio", "paired_tail_disjoint"):
        subprocess.run([sys.executable, str(HERE / "price_bounds" / (name + ".py"))], check=True)
    print("Forecast, valuation, lifecycle and price-bound checks passed.")


if __name__ == "__main__":
    main()
