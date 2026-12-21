"""Red team v4 R8 (2026-11-14): causality test of ProtocolMonitor, the monitor that produces the results.

For one cell of each batch and cycles 5, 50 and 90, the monitor runs on 20 random prefixes of the cycle. The events
of each prefix must equal the events of the full run up to the time of the last sample of the prefix.
usage: .venv/bin/python experiments/selftest_protocol.py
"""
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import declared_protocol as D

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
CELLS = [("2017-05-12", 20), ("2017-06-30", 23), ("2018-04-12", 7)]


def run(n, t, V, I, T):
    m = D.ProtocolMonitor(n)
    for x in zip(t, V, I, T):
        m.update(*map(float, x))
    return list(zip(m.out_ts, m.out))


def main():
    rnd, bad, checked = random.Random(1), 0, 0
    for b, c in CELLS:
        z = np.load(os.path.join(ROOT, "data/processed", b, f"cell{c:03d}.npz"))
        o, nos = z["offsets"], list(z["cycle_no"])
        for n in (5, 50, 90):
            j = nos.index(n)
            t, V, I, T = (z[k][o[j]:o[j + 1]] for k in "tVIT")
            full = run(n, t, V, I, T)
            for cut in sorted(rnd.sample(range(10, len(t)), 20)):
                pre = run(n, t[:cut], V[:cut], I[:cut], T[:cut])
                tend = 60.0 * float(t[cut - 1])
                checked += 1
                if [e for e in full if e[0] <= tend] != pre:
                    bad += 1
                    print("MISMATCH", b, c, n, cut)
    print(f"protocol causality selftest: {checked} prefixes, {'PASS' if bad == 0 else f'FAIL ({bad})'}")
    return bad == 0


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
