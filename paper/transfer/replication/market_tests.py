"""Common-date rolling ratios, with a strict forward-horizon embargo."""

from bisect import bisect_left, bisect_right
from datetime import date, timedelta
from math import log
from statistics import median


def market_ratios(days, prices, quotes):
    returns = [log(b / a) ** 2 if a and b else None for a, b in zip(prices, prices[1:])]
    result = {}
    for i, (day, q) in enumerate(zip(days, quotes)):
        end = day + timedelta(days=30)
        if not q or end > days[-1]:
            continue
        right = bisect_right(days, end) - 1
        window = returns[i:right]
        if window and None not in window:
            result[day] = sum(window) * 365 / 30 / (q / 100) ** 2
    return result


def years_before(day, years):
    try:
        return day.replace(year=day.year - years)
    except ValueError:
        return day.replace(year=day.year - years, day=28)


def forecast(us, local, years, minimum, omit=None, through=date(2025, 12, 31)):
    common = sorted(us.keys() & local.keys())
    # Remove any training return window intersecting the excluded episode.
    past = [
        s
        for s in common
        if not omit or s >= omit[1] or s + timedelta(days=30) < omit[0]
    ]
    u, b = [[market[s] for s in past] for market in (us, local)]
    result = {}
    for day in common:
        if not date(2017, 1, 1) <= day <= through:
            continue
        lo = bisect_left(past, years_before(day, years))
        hi = bisect_left(past, day - timedelta(days=30))
        if hi - lo < minimum:
            continue
        result[day] = (local[day], median(u[lo:hi]), median(b[lo:hi]))
    return result


def summarize(rows):
    rows = list(rows)
    n = len(rows)
    if not n:
        return {"n": 0}
    us_hits = sum(actual <= us for actual, us, local in rows)
    local_hits = sum(actual <= local for actual, us, local in rows)
    return {
        "n": n,
        "us_hits": us_hits,
        "local_hits": local_hits,
        "gap_pp": round(100 * (local_hits - us_hits) / n, 4),
    }
