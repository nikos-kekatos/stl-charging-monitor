"""Regression of the N-step generalisation of stl_monitor.py against the frozen two-step monitor (2026-11-16).

record: run the monitor in place before the edit (stl_monitor.py == stl_monitor_v4.py, md5 41f62d28...) on every
        charge of six Severson cells (two per batch: single-step, observable and non-observable two-step, low-first,
        a 4.36C cell) under the three variants none/hold/adv and store every output of verdict() (verdict, first
        clause/time/throughput, rho and clause outcome per clause, evidence, fast_vlim, q_vlim, advanced) together with
        monitor_charge() for adv -> results/regress_nstep_baseline.pkl
check:  rerun with the edited module and require exact equality (floats compared with ==, inf/None as such) for
        (a) monitor_charge() and verdict() of the edited module, (b) monitor_charge_n(t, V, I, [C1, C2], [Q1],
        merge="equal"), which is what the wrapper calls. Also reports how many charges change when the non-observable
        pair 4.9C-4.75C is merged (merge="observable", the default for declared N-step policies); that is expected.
usage: [RAMP_RAW=0] ../paper_iet_cps_fastcharge/.venv/bin/python experiments/regress_nstep.py record|check [--module PATH]
(v6, 2026-11-16: the baseline is v4 = v6 with RAMP_RAW=0, which must PASS; RAMP_RAW=1 (default) reports the diff counts)
"""
import importlib.util
import hashlib
import os
import pickle
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
OUT = os.path.join(ROOT, "results/regress_nstep_baseline.pkl")
CELLS = [("2017-05-12", 3), ("2017-05-12", 40), ("2017-06-30", 0), ("2017-06-30", 27),
         ("2018-04-12", 6), ("2018-04-12", 7)]
VARIANTS = ("none", "hold", "adv")


def load(path):
    spec = importlib.util.spec_from_file_location("stl_monitor_regress", path)
    M = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(M)
    return M


def policies(M):
    import csv
    pol = {}
    with open(os.path.join(M.IET, "data/processed/severson_features.csv")) as fh:
        for r in csv.DictReader(fh):
            pol[(r["batch"], int(r["cell"]))] = (r["policy"], float(r["C1"]), float(r["Q1"]), float(r["C2"]))
    return pol


def strip(res):
    """Every output of verdict() as plain Python values."""
    if res is None:
        return None
    return {"verdict": res["verdict"], "first": res["first"], "rho": dict(res["rho"]), "clause": dict(res["clause"]),
            "evidence": list(res["evidence"]), "fast_vlim": res["fast_vlim"], "q_vlim": res["q_vlim"],
            "advanced": res["advanced"]}


def run(M, mode):
    pol = policies(M)
    out = {}
    for b, c in CELLS:
        _, C1, Q1, C2 = pol[(b, c)]
        for n, (t, V, I, T) in M.cell_cycles(b, c):
            raw = M.charge_raw(t, V, I)
            if raw is None or len(raw[0]) < 10:
                continue
            S = M.grid(*raw)
            rec = {}
            for v in VARIANTS:
                M.VARIANT = v
                rec[v] = strip(M.verdict(S, C1, Q1, C2))
            M.VARIANT = "adv"
            rec["mc"] = strip(M.monitor_charge(t, V, I, C1, Q1, C2)[0])
            if mode == "check":
                rec["mcn_equal"] = strip(M.monitor_charge_n(t, V, I, [C1, C2], [Q1], merge="equal")[0])
                rec["mcn_obs"] = strip(M.monitor_charge_n(t, V, I, [C1, C2], [Q1])[0])
                for v in VARIANTS:
                    M.VARIANT = v
                    rec[f"n_{v}"] = strip(M.verdict_n(S, M.declared([C1, C2], [Q1], merge="equal")))
                M.VARIANT = "adv"
            out[(b, c, n)] = rec
        print(b, c, len([k for k in out if k[:2] == (b, c)]), "charges", flush=True)
    return out


def main():
    mode = sys.argv[1]
    path = sys.argv[sys.argv.index("--module") + 1] if "--module" in sys.argv else os.path.join(HERE, "stl_monitor.py")
    print("module", path, "md5", hashlib.md5(open(path, "rb").read()).hexdigest(), flush=True)
    M = load(path)
    R = run(M, mode)
    if mode == "record":
        pickle.dump(R, open(OUT, "wb"))
        print("recorded", len(R), "charges ->", OUT)
        return
    B = pickle.load(open(OUT, "rb"))
    assert set(B) == set(R), "charge sets differ"
    bad, n_cmp, obs_diff = [], 0, 0
    for k in sorted(B):
        b, r = B[k], R[k]
        pairs = [(v, b[v], r[v]) for v in VARIANTS] + [("mc", b["mc"], r["mc"]), ("mcn_equal", b["mc"], r["mcn_equal"])]
        pairs += [(f"n_{v}", b[v], r[f"n_{v}"]) for v in VARIANTS]
        for name, x, y in pairs:
            n_cmp += 1
            if x != y:
                bad.append((k, name, x, y))
        obs_diff += int(r["mcn_obs"] != b["mc"])
    tr = {}
    for v in VARIANTS + ("mc",):
        for k in B:
            x, y = B[k][v], R[k][v]
            if x != y:
                key = (v, x["verdict"] if x else None, y["verdict"] if y else None)
                tr[key] = tr.get(key, 0) + 1
    print("changed charges by variant (before verdict -> after verdict):")
    for key in sorted(tr, key=str):
        print("  ", key, tr[key])
    print("charges with any change:", len({k[0] for k in bad}))
    for k, name, x, y in bad[:3]:
        print("DIFF", k, name, "\n  before", x, "\n  after ", y)
    nch = len(B)
    nbycell = {}
    for k in B:
        nbycell[k[:2]] = nbycell.get(k[:2], 0) + 1
    print("cells", nbycell)
    print(f"charges {nch}; compared result dicts {n_cmp}; differences {len(bad)}")
    print(f"monitor_charge_n with merge='observable' differs from the frozen monitor on {obs_diff} charges "
          f"(expected only for the non-observable pair 2017-06-30/27, 4.9C-4.75C)")
    print("REGRESSION", "PASS" if not bad else "FAIL")
    sys.exit(0 if not bad else 1)


if __name__ == "__main__":
    main()
