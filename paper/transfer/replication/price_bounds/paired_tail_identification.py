"""Sharp finite-support bounds from two reported SPX swap strikes.

Run with --fit once using scipy and numpy. Replaying a saved certificate uses
only the Python standard library. Every bound has a feasible portfolio of
historical states and a quadratic bound that applies on the entire support.
"""
import csv
import gzip
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STRIKES = (1.0, 17.80, 20.80**2)
DATA = HERE / "paired_moment_physics_paths.csv.gz"
CERTIFICATES = HERE / "paired_tail_certificates.json"


def load_states():
    with gzip.open(DATA, "rt", encoding="utf-8", newline="") as stream:
        rows = [r for r in csv.DictReader(stream) if r["variant"] == "all"]
    short = [float(r["vol"]) for r in rows if r["years"] == "5"]
    ten = {r["date"]: float(r["vol"]) for r in rows if r["years"] == "10"}
    assert len(ten) == 2432 and len(short) == 1174
    low, high = min(short), max(short)
    events = {
        "outside_five_year_range": lambda x: x < low or x > high,
        "below_five_year_min": lambda x: x < low,
        "above_five_year_max": lambda x: x > high,
        "below_7": lambda x: x < 7,
        "above_30": lambda x: x > 30,
        "above_40": lambda x: x > 40,
        "positive_convex_package_payoff": lambda x: (x - 17.8)**2 > 115.8,
    }
    return ten, events


def estimate(states, event):
    import numpy as np
    from scipy.optimize import linprog

    xs = np.asarray(list(states.values()))
    design = np.array([np.ones(len(xs)), xs, xs**2])
    payout = np.array([float(event(v)) for v in xs])
    bounds = {}
    for label, sign in [("minimum", 1), ("maximum", -1)]:
        fit = linprog(sign * payout, A_eq=design, b_eq=STRIKES,
                      bounds=(0, None), method="highs")
        if not fit.success:
            raise RuntimeError(fit.message)
        bounds[label] = {
            "probability": float(sign * fit.fun),
            "quadratic": (sign * fit.eqlin.marginals).tolist(),
            "attaining_weights": {d: float(w) for d, w in zip(states, fit.x) if w > 1e-10},
        }
    return bounds


def verify(states, event, result, upper):
    weights = result["attaining_weights"]
    assert weights and min(weights.values()) >= 0
    assert all(abs(sum(w*states[d]**k for d, w in weights.items()) - moment) < 1e-6
               for k, moment in enumerate(STRIKES))
    probability = result["probability"]
    assert abs(sum(w * event(states[d]) for d, w in weights.items()) - probability) < 1e-7
    a, b, c = result["quadratic"]
    for x in states.values():
        residual = a + b*x + c*x*x - float(event(x))
        assert residual >= -1e-7 if upper else residual <= 1e-7
    assert abs(a + b*STRIKES[1] + c*STRIKES[2] - probability) < 1e-7


if __name__ == "__main__":
    states, events = load_states()
    if "--fit" in sys.argv:
        results = {name: estimate(states, event) for name, event in events.items()}
        CERTIFICATES.write_text(json.dumps(results, indent=2), encoding="utf-8")
    results = json.loads(CERTIFICATES.read_bytes())
    assert set(results) == set(events)
    for name, event in events.items():
        bounds = results[name]
        for side, result in bounds.items():
            verify(states, event, result, upper=(side == "maximum"))
        print(name, *(round(100 * bounds[s]["probability"], 4) for s in ("minimum", "maximum")))
