"""Re-evaluate relative weight bounds on 80 disjoint-window sampling phases."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from paired_tail_density import load_states, MOMENTS
from paired_tail_density_ratio import fit, verify as verify_ratio
from contextlib import redirect_stdout
from io import StringIO

FILE = HERE / "paired_disjoint_certificates.json"


def range_certificate(xs):
    ordered = sorted(xs)
    m = MOMENTS[1]
    if not ordered[0] <= m <= ordered[-1]:
        return False
    low = max(x for x in ordered if x <= m)
    high = min(x for x in ordered if x >= m)
    # Interpolate x² at the closest bracketing points and at the two extrema.
    return (low+high)*m-low*high <= MOMENTS[2] <= (ordered[0]+ordered[-1])*m-ordered[0]*ordered[-1]


if __name__ == "__main__":
    xs = load_states()
    dates = sorted(xs)
    if "--fit" in sys.argv:
        results = {}
        for i in range(80):
            part = {d: xs[d] for d in dates[i::80]}
            feasible = range_certificate(part.values())
            results[str(i)] = {"n": len(part), "feasible": feasible,
                               "certificate": fit(part) if feasible else None}
        FILE.write_text(json.dumps(results, indent=2), encoding="utf-8")
    results = json.loads(FILE.read_bytes())
    assert len(results) == 80
    vals = []
    for i in range(80):
        part = {d: xs[d] for d in dates[i::80]}
        row = results[str(i)]
        assert row["n"] == len(part) and row["feasible"] == range_certificate(part.values())
        if row["feasible"]:
            with redirect_stdout(StringIO()):
                verify_ratio(part, row["certificate"])
            vals.append(row["certificate"]["minimum_max_to_min_ratio"])
    from statistics import median
    print("Feasible nonoverlapping samples:", len(vals), "/ 80")
    print("Minimum, median, maximum feasible weight ratio:", min(vals), median(vals), max(vals))
