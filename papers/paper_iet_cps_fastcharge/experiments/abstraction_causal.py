"""Causal event abstraction (replaces the draft abstract_events.py; red team M3, M4).

Samples are consumed strictly in time order by a state machine. Every event is stamped with the
time of the sample that confirms it (a plateau is confirmed after CONFIRM consecutive samples), so
an event at time t depends on samples at or before t only. Step currents are measured from the
data, never read from the policy string. Per-cycle signals are final at the end of that cycle's
charge, which is when an online monitor would receive them.

Per-cycle signals (ANALYSIS_PLAN.md Section 4):
  cv_s     duration of the constant-voltage phase at V_max (s)
  hv_mV    headroom of the fast steps: V_max minus the highest voltage reached while a step above
           FAST_C is active (mV); 0 when the step hits the cycler limit
  dT_dC    temperature rise over the fast steps, max T during fast steps minus T at charge start (degC)
Conformance events (for the first-order DejaVu monitor, reported descriptively):
  step(k,c) with the measured level c (centi-C), vlim(k), pause/resume inside a step, cv, chend.

This module never reads cycle life.

usage: .venv/bin/python experiments/abstraction_causal.py [n_cycles]   (default 100)
       .venv/bin/python experiments/abstraction_causal.py --selftest
"""
import csv
import os
import sys

import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
VMAX = 3.5995        # V, the cycler clamps at 3.600 V
VMAX_MV = 3600.0
import os as _os
VLIM_MIN = int(_os.environ.get("VLIM_MIN", "2"))  # 2026-11-15: default 2 (user decision): a vlim event needs 2 consecutive fast samples at the limit (closes the single-spike masking route, red team #4); VLIM_MIN=1 = old rule
LIMIT_TRIG = _os.environ.get("LIMIT_TRIG", "1") == "1"   # 2026-11-15 (user decision "limit-triggered taper"): a step-down
DV_TRIG = float(_os.environ.get("DV_TRIG", "0.005"))      # out of the level band right after a fast sample with V >= VMAX - DV_TRIG
# is a voltage-limit event (the cycler derates at about 3.598-3.600 V; results/TRIG_DEV.md). LIMIT_TRIG=0 = plain two-sample rule.
PAUSE_TRIG = _os.environ.get("PAUSE_TRIG", "1") == "1"   # 2026-11-16 (adjudication finding, user decision "fix code to
# match text"): a step-down through a zero-current sample (the cycler passes through 0 A when it switches or derates)
# directly after a fast sample with V >= VMAX - DV_TRIG is also a voltage-limit event. PAUSE_TRIG=0 = code of 2026-11-15.
I_ON = 0.05          # C, current above this is charging
I_REST = 0.05        # C, |I| below this is rest
FAST_C = 1.05        # C, steps above this are fast steps
LEVEL_TOL = float(os.environ.get("LEVEL_TOL", "0.03"))   # relative tolerance of a current plateau
CONFIRM_S = float(os.environ.get("CONFIRM_S", "8.0"))    # s; a new plateau is confirmed once held this long (ramps are < 1 s)
DOWNSAMPLE = int(os.environ.get("DOWNSAMPLE", "1"))      # keep every k-th sample (sampling-resolution sensitivity)
DS_OFFSET = int(os.environ.get("DS_OFFSET", "0"))        # first kept sample of each cycle when downsampling
SIGNALS_OUT = os.environ.get("SIGNALS_OUT", "data/processed/rv_signals.csv")   # relative to the paper folder
EVENT_DIR = os.environ.get("EVENT_DIR")   # when set, per-cell untimed DejaVu logs are written here
GAP_S = 60.0         # s; a larger sampling gap is a data gap, excluded from every duration
VMAX_CV = float(_os.environ.get("VMAX_CV", str(VMAX)))  # 2026-11-16 (HUST): V at which a non-fast step counts as the CV
# hold. Default VMAX (unchanged for Severson and Attia). The HUST cycler holds CV at 3.5962-3.6002 V (every charge
# reaches 3.5962 V; data/processed_hust/HUST_NOTES.md), so the HUST runs use VMAX_CV=3.596. Fast-step limit events keep VMAX.


class CycleMonitor:
    """Consumes one cycle's samples in order; emits events and, at charge end, the cycle signals."""

    def __init__(self, n):
        self.n = n
        self.events = []
        self.phase = "idle"          # idle -> charge -> cv -> done
        self.k = 0
        self.level = None            # confirmed current level of the active step (C)
        self.cand, self.cand_t0 = None, None
        self.T0 = None
        self.last_ts = None
        self.cv_acc = 0.0
        self.gaps = 0
        self.vlim_k = None
        self.step_I = []             # currents of the active step, for its median level
        self.maxV_fast = None
        self.maxT_fast = None
        self.cv_start = None
        self.paused = False
        self.signals = None

    def _emit(self, t, name, *args):
        if name == "stepend" and self.step_I:
            # measured level of the step that ends: median plateau current, 0.05C resolution
            # (every policy level in the cohort is a multiple of 0.05C)
            self.events.append((t, "steplevel", (args[0], int(round(20 * float(np.median(self.step_I)))) * 5)))
            self.step_I = []
        self.events.append((t, name, args))

    def update(self, t, V, I, T):
        ts = 60.0 * t
        if self.phase == "done":
            return
        dt = 0.0 if self.last_ts is None else ts - self.last_ts
        self.last_ts = ts
        if dt > GAP_S:
            self.gaps += 1
            self._emit(ts, "gap", int(round(dt)))
            dt = 0.0
        if self.phase == "cv":
            self.cv_acc += dt
        if self.phase == "idle":
            if I > I_ON:
                self.phase, self.T0 = "charge", T
                self._emit(ts, "cycle", self.n)
            return
        if I < -I_ON or (self.phase == "cv" and abs(I) < I_REST):
            self._finish(ts)
            return
        if self.phase == "cv":
            return
        # ---- charge phase, CC steps
        if abs(I) < I_REST:
            pv0 = getattr(self, "prevV_fast", None)
            if (LIMIT_TRIG and PAUSE_TRIG and pv0 is not None and pv0 >= VMAX - DV_TRIG and self.level is not None
                    and self.level > FAST_C and self.vlim_k != self.k):
                self.stepdowns = getattr(self, "stepdowns", []) + [(pv0, I, self.level, self.k)]
                self.vlim_k = self.k
                self._emit(ts, "vlim", self.k)
            self.prevV_fast = None
            if not self.paused and self.level is not None:
                self.paused = True
                self._emit(ts, "pause", self.k)
            self.cand, self.cand_t0 = None, None
            return
        if self.paused:
            self.paused = False
            self._emit(ts, "resume", self.k)
        fast = self.level is not None and self.level > FAST_C
        pv = getattr(self, "prevV_fast", None)
        if fast and V < VMAX and pv is not None and I < self.level * (1.0 - LEVEL_TOL):
            # a step-down out of the band of a fast step; record the voltage of the sample before it
            self.stepdowns = getattr(self, "stepdowns", []) + [(pv, I, self.level, self.k)]
            if LIMIT_TRIG and pv >= VMAX - DV_TRIG and self.vlim_k != self.k:
                self.vlim_k = self.k
                self._emit(ts, "vlim", self.k)
        self.prevV_fast = V if fast else None
        if self.level is not None and V < VMAX and abs(I - self.level) <= LEVEL_TOL * self.level:
            self.step_I.append(I)
        if fast:
            self.maxV_fast = V if self.maxV_fast is None else max(self.maxV_fast, V)
            self.maxT_fast = T if self.maxT_fast is None else max(self.maxT_fast, T)
        if V >= VMAX or (not fast and self.level is not None and V >= VMAX_CV):
            if fast:
                self.vlim_run = getattr(self, "vlim_run", 0) + 1
                if self.vlim_k != self.k and self.vlim_run >= VLIM_MIN:
                    self.vlim_k = self.k
                    self._emit(ts, "vlim", self.k)
                # the cycler holds V and tapers I; the step stays the same step
            elif self.level is not None:
                self.phase, self.cv_start = "cv", ts
                self._emit(ts, "stepend", self.k)
                self._emit(ts, "cv")
            return
        self.vlim_run = 0
        # plateau detection on the current
        if self.level is not None and abs(I - self.level) <= LEVEL_TOL * self.level:
            self.cand, self.cand_t0 = None, None
            return
        if self.cand is None or abs(I - self.cand) > LEVEL_TOL * max(self.cand, I_ON):
            self.cand, self.cand_t0 = I, ts
        if ts - self.cand_t0 >= CONFIRM_S:
            if self.level is not None:
                self._emit(ts, "stepend", self.k)
            self.k += 1
            self.level = round(float(self.cand), 1)
            self._emit(ts, "step", self.k, int(round(100 * self.level)))
            self.cand, self.cand_t0 = None, None

    def _finish(self, ts):
        self.phase = "done"
        self._emit(ts, "chend")
        self.signals = {
            "cycle": self.n,
            "cv_s": self.cv_acc if self.cv_start is not None else np.nan,
            "hv_mV": (VMAX_MV - 1000.0 * self.maxV_fast) if self.maxV_fast is not None else np.nan,
            "dT_dC": (self.maxT_fast - self.T0) if self.maxT_fast is not None else np.nan,
            "n_steps": self.k,
            "levels": "|".join(str(e[2][1]) for e in self.events if e[1] == "step"),
            "vlim": int(any(e[1] == "vlim" for e in self.events)),
            "pauses": sum(1 for e in self.events if e[1] == "pause"),
            "gaps": self.gaps,
        }


def run_cycle(n, t, V, I, T):
    m = CycleMonitor(n)
    for x in zip(t, V, I, T):
        m.update(*map(float, x))
    if m.signals is None:                 # cycle record ends before discharge
        m._finish(60.0 * float(t[-1]))
    return m


def selftest():
    """Causality check: events of a prefix equal the full run's events up to the prefix end."""
    import random
    z = np.load(os.path.join(ROOT, "data/processed/2017-05-12/cell020.npz"))
    o = z["offsets"]
    rnd = random.Random(1)
    bad = 0
    for j in (5, 50, 200):
        t, V, I, T = (z[k][o[j]:o[j + 1]] for k in "tVIT")
        full = run_cycle(j, t, V, I, T).events
        for cut in sorted(rnd.sample(range(10, len(t)), 20)):
            pre = run_cycle(j, t[:cut], V[:cut], I[:cut], T[:cut]).events
            tend = 60.0 * float(t[cut - 1])
            a = [e for e in full if e[0] <= tend and e[1] != "chend"]
            b = [e for e in pre if e[1] != "chend"]
            if a != b:
                bad += 1
                print("MISMATCH cycle", j, "cut", cut, a[-3:], b[-3:])
    print("causality selftest:", "PASS" if bad == 0 else f"FAIL ({bad})")
    return bad == 0


def main(n_cycles):
    cohort = list(csv.DictReader(open(os.path.join(ROOT, "data/processed/cohort124.csv"))))
    out = []
    for r in cohort:
        b, c = r["batch"], int(r["cell"])
        z = np.load(os.path.join(ROOT, "data/processed", b, f"cell{c:03d}.npz"))
        o, nos = z["offsets"], z["cycle_no"]
        log = []
        for j, n in enumerate(nos):
            if n > n_cycles:
                break
            a, e = o[j], o[j + 1]
            sl = slice(a + DS_OFFSET, e, DOWNSAMPLE)
            m = run_cycle(int(n), z["t"][sl], z["V"][sl], z["I"][sl], z["T"][sl])
            out.append({"batch": b, "cell": c, **m.signals})
            log += m.events
        if EVENT_DIR:
            os.makedirs(EVENT_DIR, exist_ok=True)
            with open(os.path.join(EVENT_DIR, f"{b}_cell{c:03d}.csv"), "w") as fh:
                for _, name, args in log:
                    fh.write(",".join([name] + [str(x) for x in args]) + "\n")
        print(b, c, "cycles", sum(1 for x in out if x["batch"] == b and x["cell"] == c), flush=True)
    p = os.path.join(ROOT, SIGNALS_OUT)
    with open(p, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
    print("wrote", p, len(out), "rows")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(0 if selftest() else 1)
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 100)
