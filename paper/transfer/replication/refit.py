"""Refit past cash coefficients and rolling medians with paired calendar-block weights."""

import argparse
import csv
import gzip
import json
from datetime import date
from pathlib import Path
import numpy as np
from numba import njit
from market_tests import years_before
from verify import COLUMNS, scores

OUT = Path(__file__).resolve().parent / "revision"


@njit
def rolling_medians(values, weights, left, right, eligible):
    # A Fenwick tree stores weights by value rank while the eligible dates roll forward.
    ordered = np.argsort(values)
    rank = np.empty(len(values), np.int64)
    for pos, ix in enumerate(ordered):
        rank[ix] = pos + 1
    tree = np.zeros(len(values) + 1)
    result = np.empty(len(values))
    result[:] = np.nan
    l = 0
    h = 0
    for i in range(len(values)):
        for edge, end, sign in ((h, right[i], 1), (l, left[i], -1)):
            for day in range(edge, end):
                if not eligible[day]:
                    continue
                j = rank[day]
                while j < len(tree):
                    tree[j] += sign * weights[day]
                    j += j & -j
        l = left[i]
        h = right[i]
        if not eligible[i]:
            continue
        total = 0.0
        j = len(values)
        while j > 0:
            total += tree[j]
            j -= j & -j
        if total <= 0:
            continue
        # The two searches coincide for fractional weights. At an exact half
        # they recover the conventional average of the two central observations.
        pair = 0.0
        for side in (0, 1):
            target = total / 2
            j = 0
            step = 1
            while step < len(tree):
                step *= 2
            while step:
                k = j + step
                if k < len(tree) and (
                    tree[k] < target or (side == 1 and tree[k] == target)
                ):
                    target -= tree[k]
                    j = k
                step //= 2
            pair += values[ordered[j]]
        result[i] = pair / 2
    return result


class History:
    def __init__(self):
        with gzip.open(OUT / "calibration_history.csv.gz", "rt") as s:
            rows = list(csv.DictReader(s))
        ds = [date.fromisoformat(r["date"]) for r in rows]
        self.days = np.array([d.toordinal() for d in ds])
        self.left = np.searchsorted(
            self.days, [years_before(d, 5).toordinal() for d in ds]
        )
        self.right = np.searchsorted(self.days, self.days - 30)
        self.fields = {
            key: np.array([float(r[key]) if r[key] else np.nan for r in rows])
            for key in ("us_b", "us_z", "us_x", "ewz_b", "ewz_z", "ewz_x")
        }
        self.eligible = np.ones(len(ds), bool)
        for prefix in ("us", "ewz"):
            physical = np.isfinite(self.fields[prefix + "_z"])
            self.eligible &= np.isfinite(self.fields[prefix + "_x"]) & (
                self.total(physical) >= 1000
            )
        published = scores()["fixed_notional", "historical"]
        self.target = np.searchsorted(
            self.days, [date.fromisoformat(r["date"]).toordinal() for r in published]
        )
        assert (
            self.eligible[self.target].all()
            and (self.total(self.eligible)[self.target] >= 1000).all()
        )

    def total(self, values):
        sums = np.r_[0.0, np.cumsum(values)]
        return sums[self.right] - sums[self.left]

    def fitted(self, weights, alpha):
        pieces = []
        for prefix in ("us", "ewz"):
            b, z, x = [self.fields[prefix + "_" + c] for c in ("b", "z", "x")]
            w = weights * np.nan_to_num(b ** (1 - alpha))
            # Only days with an observed physical outcome enter the denominator.
            w = np.where(np.isfinite(z), w, 0.0)
            denominator = self.total(w)
            k = np.divide(
                self.total(w * np.nan_to_num(z)),
                denominator,
                out=np.full_like(w, np.nan),
                where=denominator > 0,
            )
            pieces.append((z / k, k * x / z, x))
        au, du, u = pieces[0]
        ae, de, e = pieces[1]
        return np.stack(
            [
                rolling_medians(v, weights, self.left, self.right, self.eligible)[
                    self.target
                ]
                for v in (u, ae * du, au * de, e)
            ]
        )

    def components(self, thresholds, weights, scale=1.0):
        # A scale on EWZ's B divides its R/B and multiplies its B/Q.
        q = thresholds * np.array([1.0, 1 / scale, scale, 1.0])[:, None]
        actual = self.fields["ewz_x"][self.target]
        u, p, o, l = np.average(
            actual[None, :] <= q, axis=1, weights=weights[self.target]
        )
        return np.array([50 * (p - u + l - o), 50 * (o - u + l - p)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--draws", type=int, default=999)
    args = parser.parse_args()
    hist = History()
    n = len(hist.days)
    ones = np.ones(n)
    groups = scores()
    for alpha, name in [
        (0.0, "fixed_notional"),
        (0.5, "inverse_vol"),
        (1.0, "fixed_budget"),
    ]:
        original = np.array(
            [[float(r[c]) for r in groups[name, "historical"]] for c in COLUMNS]
        )
        assert np.allclose(hist.fitted(ones, alpha), original, rtol=3e-8, atol=1e-10)
    with (OUT / "exposure_grid.csv").open("w", newline="") as s:
        out = csv.writer(s, lineterminator="\n")
        out.writerow(["alpha", "ewz_scale", "physical_pp", "option_pp"])
        for alpha in np.linspace(0, 1, 21):
            fitted = hist.fitted(ones, alpha)
            for scale in np.linspace(0.80, 1.20, 21):
                out.writerow(
                    [
                        round(alpha, 2),
                        round(scale, 2),
                        *hist.components(fitted, ones, scale),
                    ]
                )
    block = 126
    rng = np.random.default_rng(4137)
    draws = []
    for _ in range(args.draws):
        phase = rng.integers(block)
        groups = (np.arange(n) + phase) // block
        weights = rng.exponential(size=groups[-1] + 1)[groups]
        draws.append(
            np.concatenate(
                [
                    hist.components(hist.fitted(weights, alpha), weights)
                    for alpha in (0.0, 1.0)
                ]
            )
        )
    draws = np.array(draws)
    names = [
        "fixed_notional_physical",
        "fixed_notional_option",
        "fixed_budget_physical",
        "fixed_budget_option",
    ]
    results = {
        name: np.quantile(draws[:, i], [0.025, 0.5, 0.975]).tolist()
        for i, name in enumerate(names)
    }
    results.update(
        draws=args.draws,
        block=block,
        seed=4137,
        paired_option_difference=np.quantile(
            draws[:, 1] - draws[:, 3], [0.025, 0.5, 0.975]
        ).tolist(),
    )
    (OUT / "refit_intervals.json").write_text(json.dumps(results, indent=2) + "\n")
    print(results)


if __name__ == "__main__":
    main()
