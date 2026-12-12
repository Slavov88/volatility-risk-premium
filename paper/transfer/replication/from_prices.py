"""Rebuild the four main forecast paths from a supplied daily market-close panel."""
import argparse
import csv
from bisect import bisect_left, bisect_right
from datetime import date, timedelta
from math import isclose, log
from statistics import median

from verify import COLUMNS, scores

HORIZON = timedelta(days=30)


def five_years_before(day):
    try:
        return day.replace(year=day.year - 5)
    except ValueError:
        return day.replace(year=day.year - 5, day=28)


def market_history(panel, mark, quote):
    dates = sorted(panel)
    closes = [panel[d][mark] for d in dates]
    squared = [log(b/a)**2 if a and b else None for a, b in zip(closes, closes[1:])]
    history = {}
    for i, day in enumerate(dates):
        start, end = day - HORIZON, day + HORIZON
        if start < dates[0] or end > dates[-1]:
            continue
        left, right = bisect_left(dates, start), bisect_right(dates, end) - 1
        if not left < i < right or None in squared[left:right]:
            continue
        trailing = sum(squared[left:i]) * 365/30
        realized = sum(squared[i:right]) * 365/30
        iv = panel[day][quote]
        if trailing > 0 and realized > 0:
            history[day] = (trailing, realized, (iv/100)**2 if iv else None)
    available = sorted(history)
    output = {}
    for day in available:
        base, realized, implied = history[day]
        if not implied:
            continue
        lo = bisect_left(available, five_years_before(day))
        hi = bisect_left(available, day-HORIZON)
        if hi-lo < 1000:
            continue
        # The physical first stage uses all matured returns, including days without quotes.
        past = [history[t] for t in available[lo:hi]]
        sums = {}
        for name, power in (("fixed_notional", 1.), ("inverse_vol", .5), ("fixed_budget", 0.)):
            total = sum(b**power for b, r, q in past)
            sums[name] = base * sum(b**power * (r/b) for b, r, q in past) / total
        sums["trailing"] = base
        output[day] = realized, implied, sums
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("daily_csv", help="date,spx,vix,ewz,ewz_iv on the NY session grid")
    args = parser.parse_args()
    panel = {}
    with open(args.daily_csv, encoding="utf-8-sig", newline="") as stream:
        for record in csv.DictReader(stream):
            day = date.fromisoformat(record["date"])
            if day in panel:
                raise ValueError(f"duplicate date {day}")
            panel[day] = {key: float(record[key]) if record[key] else None
                          for key in ("spx", "vix", "ewz", "ewz_iv")}
    us = market_history(panel, "spx", "vix")
    br = market_history(panel, "ewz", "ewz_iv")
    common = sorted(us.keys() & br.keys())
    targets = scores()
    for model in ("trailing", "fixed_notional", "inverse_vol", "fixed_budget"):
        factors = []
        for day in common:
            ru, qu, u = us[day]
            rb, qb, b = br[day]
            factors.append((ru/qu, (rb/b[model])*(u[model]/qu),
                            (ru/u[model])*(b[model]/qb), rb/qb))
        expected = targets[model, "historical"] + targets[model, "later"]
        for row in expected:
            day = date.fromisoformat(row["date"])
            left = bisect_left(common, five_years_before(day))
            right = bisect_left(common, day-HORIZON)
            assert right-left >= 1000 and day in br
            actual = br[day][0] / br[day][1]
            assert isclose(actual, float(row["realized_ratio"]), rel_tol=3e-8)
            for column, history in zip(COLUMNS, zip(*factors[left:right])):
                value = median(history)
                assert isclose(value, float(row[column]), rel_tol=3e-8), (day, model, column)
                assert (actual <= value) == (float(row["realized_ratio"]) <= float(row[column]))
        print(model, len(expected), "origins reproduced from daily prices")


if __name__ == "__main__":
    main()
