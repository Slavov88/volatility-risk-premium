"""Verify the smallest relative pricing-weight ratio allowing all historical states."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from paired_tail_density import load_states, MOMENTS

FILE = HERE / "paired_density_ratio_certificate.json"


def fit(states):
    import numpy as np
    from scipy.optimize import linprog
    from scipy.sparse import csr_matrix, eye, hstack

    n = len(states)
    x = np.asarray(list(states.values()))
    # Scale all probabilities by their smallest value. The resulting variables
    # are >=1; their common upper bound is the price-weight ratio being minimized.
    eq = np.column_stack((np.vstack((x-MOMENTS[1], x*x-MOMENTS[2])), np.zeros(2)))
    ub = hstack([eye(n, format="csr"), csr_matrix(-np.ones((n, 1)))])
    opt = linprog(np.r_[np.zeros(n), 1.0], A_ub=ub, b_ub=np.zeros(n), A_eq=eq,
                  b_eq=np.zeros(2), bounds=(1., None), method="highs")
    if not opt.success:
        raise RuntimeError(opt.message)
    w = opt.x[:-1] / sum(opt.x[:-1])
    return {"minimum_max_to_min_ratio": float(opt.fun), "dual": opt.eqlin.marginals.tolist(),
            "relative_weight_range": [float(n*min(w)), float(n*max(w))],
            "weights": dict(zip(states, w.tolist()))}


def verify(states, result):
    weights = result["weights"]
    ratio = result["minimum_max_to_min_ratio"]
    assert set(weights) == set(states) and min(weights.values()) > 0
    assert abs(max(weights.values())/min(weights.values()) - ratio) < 1e-7
    for k, moment in enumerate(MOMENTS):
        assert abs(sum(w * states[d]**k for d, w in weights.items()) - moment) < 1e-7
    b, c = result["dual"]
    g = [b*(x-MOMENTS[1]) + c*(x*x-MOMENTS[2]) for x in states.values()]
    # Every feasible set of weights gives this centered polynomial zero value.
    # Comparing its positive and negative sums gives a lower bound on max/min.
    pos = sum(max(y, 0) for y in g)
    neg = sum(max(-y, 0) for y in g)
    assert min(pos, neg) > 0 and abs(max(pos/neg, neg/pos) - ratio) < 1e-7
    print("Sharp maximum/minimum ratio with all historical weights positive:", ratio)
    print("Witness weight range relative to uniform:", result["relative_weight_range"])


if __name__ == "__main__":
    states = load_states()
    if "--fit" in sys.argv:
        FILE.write_text(json.dumps(fit(states), indent=2), encoding="utf-8")
    verify(states, json.loads(FILE.read_bytes()))
