"""Cross-check of the PAIR relational property with RTAMT 0.3.5 (after the freeze, exploratory).
For every pair of comparable cells (same policy and batch) RTAMT monitors the product trace of the two
reference-relative CV signals over cycles 26..100 with  out = historically(abs(za - zb) <= eps)  (eps of the
group from results/relational.json, factor 1.5). Cycles with a sampling gap in either cell are fed as equal
values (no information). The first cycle with negative robustness must equal the numpy monitor.
With PERSIST=3 (deep review 2026-10-25) the property is the revised one of experiments/relational_v2.py,
  out = historically(once[0,2](abs(za - zb) <= eps)),  eps = F * M_G + 5 s,  M_G the largest pairwise |za - zb| of
the group over cycles 6..25 and F the in-sample threshold of results/relational_v2.json; the reference is the
first cycle that ends three consecutive violating cycles. Output then results/relational_rtamt_p3.json.
F=0 gives a tighter tolerance with many violations for the cross-check (relational_rtamt_p3_f0.json).
usage: [PERSIST=3 [F=..]] .venv-rtamt/bin/python experiments/relational_rtamt.py
"""
import csv, itertools, json, os, statistics, time
import rtamt

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def main():
    pol = {(r["batch"], int(r["cell"])): r["policy"] for r in csv.DictReader(open(os.path.join(ROOT, "data/processed/severson_features.csv")))}
    cv = {}
    for r in csv.DictReader(open(os.path.join(ROOT, "data/processed/rv_signals.csv"))):
        n = int(r["cycle"])
        if 1 <= n <= 100:
            cv.setdefault((r["batch"], int(r["cell"])), {})[n] = None if int(r["gaps"]) > 0 else float(r["cv_s"])
    z = {}
    for k, x in cv.items():
        ref = statistics.median([x[n] for n in range(2, 6) if x.get(n) is not None])
        z[k] = {n: (v - ref if v is not None else None) for n, v in x.items()}
    P = int(os.environ.get("PERSIST", "1"))
    groups = {}
    for k, p in pol.items():
        groups.setdefault(f"{p}|{k[0]}", []).append(k)
    if P == 1:
        eps = json.load(open(os.path.join(ROOT, "results/relational.json")))["eps_by_group"]
    else:
        F = float(os.environ["F"]) if "F" in os.environ else \
            json.load(open(os.path.join(ROOT, "results/relational_v2.json")))["monitors"]["PAIR"]["in_sample_threshold"]
        eps = {}
        for g, cells in groups.items():
            if len(cells) >= 2:
                M = max(abs(z[a][n] - z[b][n]) for a, b in itertools.combinations(cells, 2) for n in range(6, 26)
                        if z[a].get(n) is not None and z[b].get(n) is not None)
                eps[g] = F * M + 5.0
    res, t0, ups = [], time.perf_counter(), 0
    for g, cells in groups.items():
        if len(cells) < 2:
            continue
        e = eps[g]
        for a, b in itertools.combinations(sorted(cells), 2):
            m = rtamt.StlDiscreteTimeSpecification()
            for v in ("za", "zb", "out"):
                m.declare_var(v, "float")
            m.spec = (f"out = historically(abs(za - zb) <= {e})" if P == 1 else
                      f"out = historically(once[0,{P - 1}](abs(za - zb) <= {e}))")
            m.parse()
            first_rt = None
            # monitoring starts at cycle 26; with persistence the P - 1 cycles before it are fed as equal values,
            # so that once[0,P-1] at cycle 26 does not decide on a shorter window than the numpy reference
            for i, n in enumerate(range(26 - (P - 1), 101)):
                xa, xb = z[a].get(n), z[b].get(n)
                if xa is None or xb is None or n < 26:
                    xa = xb = 0.0
                rob = m.update(i, [("za", xa), ("zb", xb)])
                ups += 1
                if rob < 0 and first_rt is None:
                    first_rt = n
            bad = {n: z[a].get(n) is not None and z[b].get(n) is not None and abs(z[a][n] - z[b][n]) > e for n in range(26, 101)}
            first_np = next((n for n in range(26 + P - 1, 101) if all(bad[n - i] for i in range(P))), None)
            res.append({"group": g, "a": list(a), "b": list(b), "rtamt": first_rt, "numpy": first_np})
    agree = sum(r["rtamt"] == r["numpy"] for r in res)
    out = {"pairs": len(res), "agree": agree, "violated_pairs": sum(r["rtamt"] is not None for r in res),
           "us_per_update": 1e6 * (time.perf_counter() - t0) / ups, "pairs_detail": res}
    out["persist"] = P
    out["factor"] = None if P == 1 else F
    suffix = "" if P == 1 else f"_p{P}" + (f"_f{os.environ['F']}" if "F" in os.environ else "")
    json.dump(out, open(os.path.join(ROOT, f"results/relational_rtamt{suffix}.json"), "w"), indent=1)
    print({k: v for k, v in out.items() if k != "pairs_detail"})


if __name__ == "__main__":
    main()
