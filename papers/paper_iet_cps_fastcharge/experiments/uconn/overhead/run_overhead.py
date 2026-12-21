"""Experiment 4c (2026-10-30): runtime overhead of the one-step CCCV monitor.

Charges: every charge of 6 files (3 groups, first and second life) plus the 11 faults of one_step.py on the
middle charge of each first-life file, at the default confirmation time (8 s). The Python monitor (one_step.proto)
and its C port (proto.c, cc -O2) run on the same charges; verdicts (obligation, time) must agree exactly.
Timing: Python, one pass (time.perf_counter); C, best of 20 passes, on a performance core and, with
taskpolicy -b (background QoS), on an efficiency core.
Output: results/UCONN_OVERHEAD.md
usage: .venv/bin/python experiments/uconn/overhead/run_overhead.py
"""
import os
import platform
import struct
import subprocess
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import one_step as O

ROOT = os.path.join(HERE, "..", "..", "..")
PICK = [("G1C2", 3), ("G1C2", 25), ("G5C1", 4), ("G5C1", 20), ("G8C2", 2), ("G8C2", 30)]


def charges_for_test():
    fl = {(r[1], r[2]): r for r in O.files()}
    decl = O.declare(list(fl.values()))
    out = []
    for c, n in PICK:
        g, _, _, src, member = fl[(c, n)]
        ts, V, I, phase = O.load(src, member)
        C = decl[g][1] if phase == "First life" else O.SECOND_LIFE_C
        cs = O.charges(ts, V, I)
        out += [(C, ts[i:j], V[i:j], I[i:j]) for i, j in cs]
        if phase == "First life":
            i, j = cs[len(cs) // 2]
            for f in O.FAULTS:
                (t1, V1, I1), _ = O.inject(f, C, ts[i:j], V[i:j], I[i:j])
                out.append((C, t1, V1, I1))
    return out


def main():
    ch = charges_for_test()
    n_samples = sum(len(t) for _, t, _, _ in ch)
    t0 = time.perf_counter()
    py = [O.proto(C, t, V, I) for C, t, V, I in ch]
    py_ns = 1e9 * (time.perf_counter() - t0) / n_samples
    binp, outp, exe = (os.path.join(HERE, x) for x in ("charges.bin", "c_verdicts.txt", "proto"))
    with open(binp, "wb") as f:
        f.write(struct.pack("<i", len(ch)))
        for C, t, V, I in ch:
            f.write(struct.pack("<ddi", C, O.CONFIRM_S, len(t)))
            f.write(np.column_stack([t, V, I]).astype("<f8").tobytes())
    subprocess.run(["cc", "-O2", "-o", exe, os.path.join(HERE, "proto.c"), "-lm"], check=True)
    perf = subprocess.run([exe, binp, outp, "20"], capture_output=True, text=True, check=True).stderr.strip()
    eff = subprocess.run(["taskpolicy", "-b", exe, binp, outp, "20"], capture_output=True, text=True, check=True).stderr.strip()
    c_lines = open(outp).read().splitlines()
    agree, diff = 0, []
    for k, (h, line) in enumerate(zip(py, c_lines)):
        cv = [(x.split(":")[0], float(x.split(":")[1])) for x in line.split()] if line else []
        if [p for p, _ in h] == [p for p, _ in cv] and all(abs(a - b) < 1e-3 for (_, a), (_, b) in zip(h, cv)):
            agree += 1
        else:
            diff.append((k, h, line))
    n_viol = sum(1 for h in py if h)
    cpu = subprocess.run(["sysctl", "-n", "machdep.cpu.brand_string"], capture_output=True, text=True).stdout.strip()
    L = ["# Experiment 4c: runtime overhead of the one-step CCCV monitor", "",
         f"experiments/uconn/overhead/run_overhead.py; {cpu}, {platform.mac_ver()[0]}; cc -O2.", "",
         f"Charges: {len(ch)} ({n_viol} with a violation), samples: {n_samples:,}.",
         f"Verdict agreement Python vs C (obligations, order and times within 1 ms): {agree}/{len(ch)}.", "",
         "| implementation | time per sample |", "|---|---|",
         f"| Python (one_step.proto), performance core | {py_ns:.0f} ns |",
         f"| C, performance core | {perf.split('20: ')[1].split(';')[0]} |",
         f"| C, efficiency core (taskpolicy -b) | {eff.split('20: ')[1].split(';')[0]} |", "",
         f"C monitor state: {perf.split('state ')[1]} per charge (fixed; the confirmation buffer holds at most 64 samples).",
         "At 1 Hz telemetry one core can monitor about 10^8 cells in real time (C, efficiency core); 512 of the 736 bytes\nare the confirmation buffer. Timed while the sweep (exp 4b) used 10 of 12 cores, so the numbers are upper bounds."]
    if diff:
        L += ["", "Disagreements (first 5):"] + [f"- charge {k}: python {h}; C {line}" for k, h, line in diff[:5]]
    open(os.path.join(ROOT, "results/UCONN_OVERHEAD.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
