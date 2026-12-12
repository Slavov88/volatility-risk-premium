"""Minimum uniform-history density cap consistent with two SPX swap prices."""
import csv
import gzip
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MOMENTS = (1.0, 17.8, 20.8**2)
FILE = HERE / "paired_density_certificate.json"


def load_states():
    with gzip.open(HERE / "paired_moment_physics_paths.csv.gz", "rt",
                   encoding="utf-8", newline="") as stream:
        return {r["date"]: float(r["vol"]) for r in csv.DictReader(stream)
                if r["years"] == "10" and r["variant"] == "all"}


def fit(states):
    import numpy as np
    from scipy.optimize import linprog
    from scipy.sparse import csr_matrix, eye, hstack

    n = len(states)
    x = np.asarray(list(states.values()))
    # q_i = n*p_i is each state's weight relative to its empirical frequency.
    eq = np.column_stack((np.vstack((np.ones(n), x, x*x)), np.zeros(3)))
    ub = hstack([eye(n, format="csr"), csr_matrix(-np.ones((n, 1)))])
    obj = np.r_[np.zeros(n), 1.0]
    opt = linprog(obj, A_ub=ub, b_ub=np.zeros(n), A_eq=eq,
                  b_eq=n*np.asarray(MOMENTS), bounds=(0, None), method="highs")
    if not opt.success:
        raise RuntimeError(opt.message)
    return {"minimum_density_cap": float(opt.fun),
            "dual_polynomial": (n*opt.eqlin.marginals).tolist(),
            "weights": {d: float(w/n) for d, w in zip(states, opt.x[:-1]) if w > 1e-10}}


def verify(states, result):
    n = len(states)
    assert n == 2432
    weights = result["weights"]
    cap = result["minimum_density_cap"]
    assert min(weights.values()) >= 0 and n*max(weights.values()) < cap+1e-7
    for k, moment in enumerate(MOMENTS):
        assert abs(sum(w * states[d]**k for d, w in weights.items()) - moment) < 1e-7
    # For any density bounded above by D, E_Q[g] <= D * E_uniform[max(g,0)].
    a, b, c = result["dual_polynomial"]
    positive = sum(max(0., a+b*x+c*x*x) for x in states.values()) / n
    lower_bound = (a+b*MOMENTS[1]+c*MOMENTS[2]) / positive
    assert positive > 0 and abs(lower_bound - cap) < 1e-7
    print("Minimum maximum relative weight:", cap)
    print("Support atoms carrying positive witness weights:", len(weights))
    print("Effective count in the witness:", 1/sum(w*w for w in weights.values()))


if __name__ == "__main__":
    states = load_states()
    if "--fit" in sys.argv:
        FILE.write_text(json.dumps(fit(states), indent=2), encoding="utf-8")
    verify(states, json.loads(FILE.read_bytes()))
