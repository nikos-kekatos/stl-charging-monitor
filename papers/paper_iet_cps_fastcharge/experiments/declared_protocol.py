"""Phase 2: declared-protocol conformance (after the freeze; exploratory, not part of the frozen plan).

The causal abstraction of abstraction_causal.py is extended with the charge throughput q (per cent of the
nominal 1.1 Ah, integrated causally from the measured current since the start of the charge). Each cycle
becomes a log of integer-coded events:

  declared(k, lo, hi)     once per cell: step k must run at a level in [lo, hi] centi-C (tail k = nfast+1: 1C)
  band(k, lo, hi)         once per cell: step k must start at a charge throughput in [lo, hi] deci-per-cent
  tail(k)                 once per cell: index of the 1C tail step
  cycle(n)                start of the charge of cycle n
  stepstart(k, a, b)      step k is confirmed; its true start lies between throughput a and b (deci-%),
                          the samples before and at the first sample of the new level
  steplevel(k, c)         step k ended; c is its median plateau current (centi-C; LEVEL_RES, default 0.01C)
  levelconf(k, c)         step k confirmed; c is the median of the confirming samples (decided 8 s after the start)
  soc(q)                  the throughput passed q deci-per-cent (every 1 %, up to 85 %)
  vlim(k, q)              a fast step reached 3.6 V at throughput q (deci-%)
  cv, chend, gap(d)       as in the frozen abstraction

The declared policy (C1, Q1, C2) gives: step 1 at C1; for two-step policies step 2 at C2 starting at Q1;
then the 1C tail starting at 80 %. N-step policies (Attia et al. 2020: CC1-CC4 at 0/20/40/60 %) use declared_n(levels,
switches); the (C1, Q1, C2) functions are thin wrappers of the N-step ones (2026-11-16, regress_nstep.py). Two monitors read the same logs:

  * protocol_automaton(): an extended automaton (location, step index, throughput) written in Python;
  * specs/protocol.qtl: the same obligations as first-order past-time properties, monitored with DejaVu.

Verdict per obligation: violated (definite), inconclusive (the start interval [a, b] straddles a band edge),
or satisfied. Voltage-limited fast steps are classified by the throughput at which the limit is reached and
by whether the next step still starts inside its band (protective taper to the planned endpoint) or not.

Outputs: experiments/out/protocol_logs/*.csv, results/declared_protocol.json, results/PROTOCOL.md.
usage: .venv/bin/python experiments/declared_protocol.py [--no-dejavu]
"""
import collections
import itertools
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import abstraction_causal as A
from run_dejavu import monitor, synthesise

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
LOGS = os.path.join(ROOT, "experiments/out/protocol_logs" + os.environ.get("SUFFIX", ""))
WORK = os.path.join(ROOT, "experiments/out/dj_protocol" + os.environ.get("SUFFIX", ""))
DEADLINE_FIX = os.environ.get("DEADLINE_FIX", "1") == "1"   # default 1 since 2026-11-15 (paper configuration)   # red team v4: deadline allows one confirmation window
SPEC = os.path.join(ROOT, "specs/protocol_deadline.qtl" if DEADLINE_FIX else "specs/protocol.qtl")
N = 100
LEVEL_TOL_REL = float(os.environ.get("BAND_TOL", "0.03"))   # level band: |c - C| <= max(3 % of C, 0.05C)
LEVEL_TOL_ABS = 0.05
EPS_Q = float(os.environ.get("EPS_Q", "2.0"))  # per cent of nominal capacity, transition band half-width
END_FAST = float(os.environ.get("END_FAST", "80"))  # the fast steps end at 80 % (policy definition); HUST (2026-11-16):
                                                # END_FAST=78, the one 5C step ends at 78 % of 1.1 Ah (read from the data)
Q_SRC = os.environ.get("Q_SRC", "int")         # throughput source: int = integrated current (paper), qc = cycler Qc
NOM_AH = 1.1                                    # nominal capacity (Ah) of the A123 APR18650M1A cells
SOC_TICK_MAX = 85                               # soc(q) ticks every 1 % of throughput up to 85 %


class ProtocolMonitor(A.CycleMonitor):
    """Frozen abstraction plus causal charge throughput and start intervals of each step."""

    def __init__(self, n):
        super().__init__(n)
        self.q, self.lt = 0.0, None
        self.hist = collections.deque(maxlen=256)   # (ts, q, I) of recent samples
        self.out, self.out_ts = [], []
        self.tick = 0                               # last integer per cent of throughput reported by soc()

    def update(self, t, V, I, T, Qc=None):
        """Qc (Ah, cycler charge counter) is used only when given and Q_SRC=qc: q = 100 (Qc - Qc at the first
        charging sample) / NOM_AH. Otherwise q is integrated from the current (the paper's observation model)."""
        ts = 60.0 * t
        if Qc is not None and Q_SRC == "qc":
            if getattr(self, "qc0", None) is not None and self.phase in ("charge", "cv"):
                self.q = 100.0 * (Qc - self.qc0) / NOM_AH
        elif self.lt is not None and self.phase in ("charge", "cv") and ts - self.lt <= A.GAP_S:
            self.q += 100.0 * max(I, 0.0) * (ts - self.lt) / 3600.0
        self.lt = ts
        self.hist.append((ts, self.q, I))
        super().update(t, V, I, T)
        if Qc is not None and getattr(self, "qc0", None) is None and self.phase in ("charge", "cv"):
            self.qc0 = Qc
        if self.phase in ("charge", "cv"):
            while self.tick + 1 <= min(self.q, SOC_TICK_MAX):
                self.tick += 1
                self._out(ts, ("soc", 10 * self.tick))

    def _out(self, t, e):
        self.out.append(e)
        self.out_ts.append(t)

    def _q_interval(self, t0):
        prev, at = None, None
        for ts, q, _ in self.hist:
            if ts < t0:
                prev = q
            elif at is None:
                at = q
        return (prev if prev is not None else at), at

    def _emit(self, t, name, *args):
        if name == "stepend" and self.step_I:
            level = int(round(100 * float(np.median(self.step_I)) / LEVEL_RES)) * LEVEL_RES
            self._out(t, ("steplevel", args[0], level))
        if name == "step":
            # level fix (Phase 2 only): the frozen abstraction takes the first candidate sample, rounded
            # to 0.1C, as the level; a ramp sample (e.g. 2.94C before a 3.00C plateau) then splits one step
            # into two. Here the level is the median of the samples that confirmed the plateau.
            self.level = float(np.median([i for ts, _, i in self.hist if ts >= self.cand_t0]))
            a, b = self._q_interval(self.cand_t0)
            self._out(t, ("stepstart", args[0], int(np.floor(10 * a)), int(np.ceil(10 * b))))
            self._out(t, ("levelconf", args[0], int(round(100 * self.level / LEVEL_RES)) * LEVEL_RES))
        elif name == "vlim":
            self._out(t, ("vlim", args[0], int(round(10 * self.q))))
        elif name in ("cycle",):
            self.tick = 0
            self._out(t, ("cycle", args[0]))
        elif name in ("cv", "chend"):
            self._out(t, (name,))
        elif name == "gap":
            self._out(t, ("gap", args[0]))
        super()._emit(t, name, *args)


DELTA_MAX = float(os.environ.get("DELTA_MAX", "5.07"))   # largest fast-step sampling interval, results/SAMPLING_MAX.md
# loop r1 TH1 (2026-11-15): the switch can lie one interval before the first sample at the new level, so confirmation
# comes at most t_c + 2 Delta after it. DEADLINE_2D=0 restores the old margin t_c + 5 s.
DEADLINE_DT = A.CONFIRM_S + (2.0 * DELTA_MAX if os.environ.get("DEADLINE_2D", "1") == "1" else 5.0)
LEVEL_RES = int(os.environ.get("LEVEL_RES", "1"))   # loop r1 TH3: level resolution in centi-C (1 = test the band on the
# median to 0.01C, the resolution of the bands; 5 = the old 0.05C grid)
PLATEAU_EPS = 0.01   # plateau samples lie within 1 % of their level (premise of Proposition 1; plateau_noise.py)


def observable(C1, C2):
    """The abstraction opens a new step only when the current leaves the plateau band of the active level
    (LEVEL_TOL relative). The first sample at C2 lies within PLATEAU_EPS * C2 of C2, so a C1 -> C2 switch is
    observable iff |C2 - C1| > LEVEL_TOL * C1 + PLATEAU_EPS * C2 (Proposition 1; deep review 2026-10-25, the
    earlier condition LEVEL_TOL * C1 + 0.05C was not implied by the premise; both give the same cells).
    Otherwise the step may or may not be split."""
    return abs(C2 - C1) > A.LEVEL_TOL * C1 + PLATEAU_EPS * C2


def merge_equal(levels, switches):
    """N-step declaration (2026-11-16): drop the switch between two adjacent fast steps with identical levels.
    No switch exists in the current, so the two steps are one declared step, as for a Severson policy with
    C1 = C2 (one fast step). Returns (levels, switches) of the merged plan."""
    L, S = [float(levels[0])], []
    for lv, sw in zip(levels[1:], switches):
        if abs(float(lv) - L[-1]) <= 1e-9:
            continue
        L.append(float(lv))
        S.append(float(sw))
    return L, S


def vlim_step_n(k, q, levels, switches):
    """Declared fast step of a voltage-limit event logged in abstract step k at throughput q (per cent), N-step
    plan. When the next plateau is shorter than the confirmation time (cell 2017-06-30/23), the abstraction still
    logs the limit in step k although it occurs after the declared switch S_k; such an event belongs to the
    declared step whose throughput interval holds q (deep review M3). Equal adjacent levels are merged first."""
    L, S = merge_equal(levels, switches)
    if k < len(L):
        j = k
        while j < len(L) and q > S[j - 1]:
            j += 1
        return j
    return k


def vlim_step(k, q, C1, Q1, C2):
    """Two-step entry point of vlim_step_n (policy C1(Q1%)-C2)."""
    return vlim_step_n(k, q, [C1, C2], [Q1])


def deadlines(dsp):
    """Deadline of each step (deci-%): the upper edge of its start band plus the throughput charged at
    (1 + PLATEAU_EPS) times the step's declared level (midpoint of its level band) during DEADLINE_DT =
    t_c + 2 DELTA_MAX seconds (DEADLINE_2D=1, the default; t_c + 5 s with DEADLINE_2D=0). A step whose switch lies
    inside its band and whose plateau current is at most (1 + PLATEAU_EPS) times its declared level is confirmed
    before the throughput passes the deadline (Proposition 1 and Lemma 1 with Delta <= DELTA_MAX). The level band
    admits up to 3 % above the declared level, so a plateau between 1.01 and 1.03 times the level is not covered by
    this margin (readability review M6, 2026-11-17; results/DEADLINE_GAP.md). The verdict comes at the first whole-%
    soc tick strictly above the deadline, at least 0.1 % later, which covers the rest of the band for levels below
    9.9C (results/DEADLINE_MARGIN_ARITH.md, results/BOUNDARY_BAND_EDGE.md; external review 2026-11-18)."""
    out = {}
    for k, bands in dsp["starts"].items():
        C = max((lo + hi) / 200.0 for lo, hi in dsp["levels"].get(k, [(100, 100)]))
        extra = int(np.ceil(10 * 100.0 * (1 + PLATEAU_EPS) * C * DEADLINE_DT / 3600.0))
        out[k] = [hi + extra for _, hi in bands]
    return out


def head_lines(dsp):
    lines = [("declared", k, lo, hi) for k, bands in dsp["levels"].items() for lo, hi in bands]
    lines += [("band", k, lo, hi) for k, bands in dsp["starts"].items() for lo, hi in bands]
    lines += [("tail", t) for t in dsp["tails"]]
    if DEADLINE_FIX:
        lines += [("deadline", k, d) for k, ds in deadlines(dsp).items() for d in ds]
    return lines


def declared_n(levels, switches):
    """Admissible abstract step structures of a declared N-step policy under the observation model.

    levels = [L1..Ln] (C), switches = [S1..S(n-1)] (per cent of nominal throughput): fast step k runs at Lk from
    S(k-1) (S0 = 0) to Sk, the last fast step ends at 80 %, then the 1C tail. Severson C1(Q1%)-C2 is n = 2,
    L = [C1, C2], S = [Q1]; C1 = C2 is n = 1.

    Switches that cannot be seen in the current:
      * identical adjacent levels: no switch exists; the two steps are merged into one declared step and the switch
        is removed (merge_equal; as C1 = C2 in the two-step code);
      * distinct levels whose switch is not observable (observable(Lk, Lk+1) false, e.g. 4.9C -> 4.75C): handled
        with alternatives, as the two-step code does. Each such switch may or may not open a new abstract step;
        every combination gives one admissible sequence of abstract steps (a merged group of declared steps
        carries the level bands of all its members and the start band of its first member), and the declaration
        holds, per abstract index k, the union of the bands of the k-th step over all sequences (the "all split"
        sequence first). This is a sound over-approximation of the joint alternatives. A run of unobservable
        switches whose end levels differ by more than the band is over-approximated in the same way.
    Non-monotone sequences (e.g. 3.6-6-5.6-4.755) need nothing special: each step is checked against its own band.
    Returns {"levels": {k: [bands centi-C]}, "starts": {k: [bands deci-%]}, "tails": [k], "observable": bool,
    "plan": {"levels": L, "switches": S}} with L, S after merging equal levels."""
    def lev(C):
        tol = max(LEVEL_TOL_REL * C, LEVEL_TOL_ABS)
        return int(round(100 * (C - tol))), int(round(100 * (C + tol)))
    qb = lambda Q: (int(round(10 * (Q - EPS_Q))), int(round(10 * (Q + EPS_Q))))
    L, S = merge_equal(levels, switches)
    n = len(L)
    starts_q = [None] + S                               # start throughput of each declared fast step
    unobs = [i for i in range(n - 1) if not observable(L[i], L[i + 1])]
    out = {"levels": {}, "starts": {}, "tails": [], "observable": not unobs}
    for split in itertools.product((True, False), repeat=len(unobs)):
        cut = {i for i, sp in zip(unobs, split) if not sp}        # switch i (Li+1 -> Li+2, 0-based) not seen
        groups = [[0]]
        for i in range(n - 1):
            if i in cut:
                groups[-1].append(i + 1)
            else:
                groups.append([i + 1])
        seq = [([lev(L[m]) for m in g], None if g[0] == 0 else qb(starts_q[g[0]])) for g in groups]
        seq.append(([lev(1.0)], qb(END_FAST)))
        for k, (bands, st) in enumerate(seq, start=1):
            lv = out["levels"].setdefault(k, [])
            lv += [x for x in bands if x not in lv]
            if st is not None:
                sb = out["starts"].setdefault(k, [])
                if st not in sb:
                    sb.append(st)
        if len(seq) not in out["tails"]:
            out["tails"].append(len(seq))
    out["tails"].sort()
    out["plan"] = {"levels": L, "switches": S}
    return out


def declared(C1, Q1, C2):
    """Two-step entry point of declared_n (policy C1(Q1%)-C2; C1 = C2 is the one-step policy)."""
    return declared_n([C1, C2], [Q1])


def signal_keys(z):
    """Per-sample arrays fed to the monitor: t, V, I, T, plus Qc when Q_SRC=qc (the file must hold it)."""
    if Q_SRC == "qc":
        if "Qc" not in z.files:
            raise KeyError("Q_SRC=qc but the npz has no Qc array")
        return ("t", "V", "I", "T", "Qc")
    return ("t", "V", "I", "T")


def cell_log_n(path, levels, switches, n_max=N):
    """Protocol log of one cell (npz at path) under the N-step declaration, cycles 1..n_max."""
    z = np.load(path)
    keys = signal_keys(z)
    o, nos = z["offsets"], z["cycle_no"]
    dsp = declared_n(levels, switches)
    lines = head_lines(dsp)
    for j, n in enumerate(nos):
        if n < 1:
            continue
        if n > n_max:
            break
        m = ProtocolMonitor(int(n))
        for x in zip(*(z[key][o[j]:o[j + 1]] for key in keys)):
            m.update(*map(float, x))
        if m.signals is None:
            m._finish(60.0 * float(z["t"][o[j + 1] - 1]))
        lines += m.out
    return lines


def cell_log(b, c, C1, Q1, C2):
    return cell_log_n(os.path.join(ROOT, "data/processed", b, f"cell{c:03d}.npz"), [C1, C2], [Q1])


def protocol_automaton(lines):
    """Extended automaton over one cell's log. Returns {obligation: [line numbers]} (1-based) and the
    voltage-limit records. Locations: before a cycle, in step k, in cv; data: the declared bands."""
    dec, band, tails = collections.defaultdict(list), collections.defaultdict(list), []
    dl = collections.defaultdict(list)
    v = collections.defaultdict(list)
    vl = []
    loc, k_cur, seen = "idle", 0, set()
    for i, e in enumerate(lines, start=1):
        name, args = e[0], e[1:]
        if name == "declared":
            dec[args[0]].append(args[1:])
        elif name == "band":
            band[args[0]].append(args[1:])
        elif name == "tail":
            tails.append(args[0])
        elif name == "deadline":
            dl[args[0]].append(args[1])
        elif name == "cycle":
            loc, k_cur, seen = "charge", 0, set()
        elif name == "stepstart":
            k, a, bq = args
            k_cur = k
            seen.add(k)
            if k not in dec:
                v["noExtraStep"].append(i)
            if k in band:
                over = [(lo, hi) for lo, hi in band[k] if not (bq < lo or hi < a)]
                if not over:
                    v["startInBand"].append(i)
                elif not any(lo <= a and bq <= hi for lo, hi in over):
                    v["startInconclusive"].append(i)
        elif name == "steplevel":
            k, c = args
            if k in dec and not any(lo <= c <= hi for lo, hi in dec[k]):
                v["levelDeclared"].append(i)
        elif name == "levelconf":
            k, c = args
            if k in dec and not any(lo <= c <= hi for lo, hi in dec[k]):
                v["levelConfirmed"].append(i)
        elif name == "soc":
            qd = args[0]
            # N-step (2026-11-16): with alternatives (unobservable switch not split) the charge can reach a tail
            # index t below k; abstract step k is then not owed. No-op when the declaration has one tail index.
            if loc != "idle" and any(k not in seen and not any(t < k and t in seen for t in tails)
                                     and (all(d < qd for d in dl[k]) if dl.get(k)
                                                         else all(h < qd for _, h in band[k])) for k in band):
                v["switchDeadline"].append(i)
        elif name == "vlim":
            v["fastStepNotVoltageLimited"].append(i)
            vl.append((i, args[0], args[1]))
        elif name == "cv":
            if not any(t in seen for t in tails):
                v["tailBeforeCv"].append(i)
            loc = "cv"
        elif name == "gap":
            v["noDataGap"].append(i)
    return dict(v), vl


def write_log(path, lines):
    with open(path, "w") as fh:
        for e in lines:
            fh.write(",".join(str(x) for x in e) + "\n")


def classify_vlim(lines, vl, dsp):
    """For each voltage-limited fast step: throughput at the limit, planned end, and whether the next
    step started inside its band (taper to the planned endpoint) or earlier."""
    rows = []
    starts = [(i, e[1], e[2], e[3]) for i, e in enumerate(lines, start=1) if e[0] == "stepstart"]
    for i, k, q in vl:
        planned = dsp["starts"].get(k + 1, [None])[0]                    # start band of step k+1
        nxt = next(((a, b) for j, kk, a, b in starts if j > i and kk == k + 1), None)
        if planned is None or nxt is None:
            kind = "no next step"
        elif nxt[1] < planned[0]:
            kind = "next step started early"
        else:
            kind = "taper to planned endpoint"
        end = (planned[0] + planned[1]) / 2 if planned else None
        rows.append({"step": k, "q_limit_pct": q / 10, "planned_end_pct": None if end is None else end / 10,
                     "shortfall_pct": None if end is None else (end - q) / 10, "kind": kind})
    return rows


def derating(x, dsp):
    """An undeclared step that runs below the preceding fast level and above 1C and starts before the
    planned end of the fast steps: the cycler reduced the current near the voltage limit before it."""
    tail_lo = min((lo + hi) / 2 for lo, hi in dsp["starts"][max(dsp["tails"])])   # planned end (80 %)
    ks = sorted(x["steps"])
    for a, b in zip(ks, ks[1:]):
        if b not in dsp["levels"] or len(ks) > len(dsp["levels"]):
            if 105 < x["steps"][b] < x["steps"][a] and x["starts"].get(b, (10 ** 6,))[0] < tail_lo:
                return True
    return False


def not_delivered(x, dsp):
    """N-step generalisation of 'C2 step not delivered' (2026-11-16): the cycle reaches the voltage limit in
    abstract step k, k below the number n of declared fast steps, the switches S1..Sk are observable (so abstract
    step k + 1 is meant to be declared step k + 1), and abstract step k + 1 runs at the level of a later declared
    step (k + 2 .. n, or the 1C tail): declared step k + 1 was not delivered because the limit held the current
    down through the switch. Returns the first such k + 1, or None. For n = 2 this is the two-step rule (limit in
    step 1, step 2 in the 1C band, observable switch)."""
    plan = dsp["plan"]
    L, n = plan["levels"], len(plan["levels"])
    for k in sorted(set(x["vlim"])):
        if not 1 <= k < n or not all(observable(L[i], L[i + 1]) for i in range(k)):
            continue
        later = [b for j in range(k + 2, max(dsp["levels"]) + 1) for b in dsp["levels"][j]]
        if any(lo <= x["steps"].get(k + 1, -1) <= hi for lo, hi in later):
            return k + 1
    return None


def diagnose(lines, ref, dsp):
    """Root cause per cycle with at least one declared-protocol verdict (after the automaton):
    'C<k> step not delivered (voltage limit at the switch)' when the cycle reaches the voltage limit in fast step
    k - 1 and abstract step k runs at the level of a later declared step or the 1C tail (not_delivered; for a
    two-step policy, 'C2 step not delivered' as before); 'undeclared derating step before the planned end',
    'extra step', 'level outside band', 'start outside band', 'start inconclusive' otherwise.
    Returns {cause: [cycles]}."""
    viol = {i: p for p in ("levelDeclared", "levelConfirmed", "startInBand", "startInconclusive", "switchDeadline",
                           "noExtraStep", "tailBeforeCv")
            for i in ref.get(p, [])}
    cyc, by = 0, collections.defaultdict(lambda: {"v": set(), "vlim": [], "steps": {}, "starts": {}})
    for i, e in enumerate(lines, start=1):
        if e[0] == "cycle":
            cyc = e[1]
        elif e[0] == "vlim":
            by[cyc]["vlim"].append(e[1])
        elif e[0] == "steplevel":
            by[cyc]["steps"][e[1]] = e[2]
        elif e[0] == "stepstart":
            by[cyc]["starts"][e[1]] = (e[2], e[3])
        if i in viol:
            by[cyc]["v"].add(viol[i])
    out = collections.defaultdict(list)
    for c, x in sorted(by.items()):
        if not x["v"]:
            continue
        nd = not_delivered(x, dsp)
        if nd is not None:
            out[f"C{nd} step not delivered (voltage limit at the switch)"].append(c)
        elif "noExtraStep" in x["v"] and derating(x, dsp):
            out["undeclared derating step before the planned end"].append(c)
        elif "noExtraStep" in x["v"]:
            out["extra step"].append(c)
        elif x["v"] == {"startInconclusive"}:
            out["start inconclusive"].append(c)
        elif "levelDeclared" in x["v"]:
            out["level outside band"].append(c)
        else:
            out["start outside band"].append(c)
    return dict(out)


def main():
    use_dj = "--no-dejavu" not in sys.argv
    d = pd.read_csv(os.path.join(ROOT, "data/processed/severson_features.csv"))
    os.makedirs(LOGS, exist_ok=True)
    if use_dj:
        synth = synthesise(SPEC, WORK)
    props = ("levelDeclared", "levelConfirmed", "startInBand", "startInconclusive", "switchDeadline", "noExtraStep",
             "tailBeforeCv", "fastStepNotVoltageLimited", "noDataGap")
    per_cell, vrows, agree, events, analysis = [], [], 0, 0, 0.0
    for r in d.itertuples():
        lines = cell_log(r.batch, int(r.cell), r.C1, r.Q1, r.C2)
        path = os.path.join(LOGS, f"{r.batch}_cell{int(r.cell):03d}.csv")
        write_log(path, lines)
        ref, vl = protocol_automaton(lines)
        same = None
        if use_dj:
            res = monitor(path, WORK, bits=12, timeout=600)
            same = res["status"] == "ok" and {p: sorted(x) for p, x in res["violations"].items() if x} == \
                {p: sorted(x) for p, x in ref.items() if x}
            agree += bool(same)
            analysis += res["analysis_s"] or 0.0
        events += len(lines)
        cyc_at = {}
        cur = 0
        for i, e in enumerate(lines, start=1):
            if e[0] == "cycle":
                cur = e[1]
            cyc_at[i] = cur
        rec = {"batch": r.batch, "cell": int(r.cell), "policy": r.policy, "C1": r.C1, "Q1": r.Q1, "C2": r.C2,
               "observable_switch": declared(r.C1, r.Q1, r.C2)["observable"],
               "events": len(lines), "agree_dejavu": same}
        rec["causes"] = diagnose(lines, ref, declared(r.C1, r.Q1, r.C2))
        for p in props:
            rec[p] = len(ref.get(p, []))
            rec[p + "_cycles"] = sorted({cyc_at[i] for i in ref.get(p, [])})
        per_cell.append(rec)
        for x in classify_vlim(lines, vl, declared(r.C1, r.Q1, r.C2)):
            vrows.append({"batch": r.batch, "cell": int(r.cell), "policy": r.policy, **x})
        print(r.batch, int(r.cell), r.policy, {p: rec[p] for p in props}, "agree" if same else same, flush=True)
    pc = pd.DataFrame(per_cell)
    vr = pd.DataFrame(vrows)
    out = {"eps_q_pct": EPS_Q, "level_tol": [LEVEL_TOL_REL, LEVEL_TOL_ABS], "cells": len(pc), "events": events,
           "dejavu_agree_cells": agree if use_dj else None,
           "dejavu_us_per_event": (1e6 * analysis / events) if use_dj else None,
           "cells_with": {p: int((pc[p] > 0).sum()) for p in props},
           "cycles_with": {p: int(sum(len(x) for x in pc[p + "_cycles"])) for p in props},
           "causes_cells": {k: int(sum(k in rec["causes"] for rec in per_cell)) for k in
                            sorted({k for rec in per_cell for k in rec["causes"]})},
           "causes_cycles": {k: int(sum(len(rec["causes"].get(k, [])) for rec in per_cell)) for k in
                             sorted({k for rec in per_cell for k in rec["causes"]})},
           "unobservable_switch_cells": int(sum(not rec["observable_switch"] for rec in per_cell)),
           "vlim_kinds_steps": vr.kind.value_counts().to_dict() if len(vr) else {},
           "vlim_cells_by_kind": vr.groupby("kind").apply(lambda g: g[["batch", "cell"]].drop_duplicates().shape[0]).to_dict() if len(vr) else {},
           "vlim_shortfall_pct_median_by_cell": vr.groupby(["batch", "cell", "policy", "step"]).shortfall_pct.median().reset_index().to_dict("records") if len(vr) else [],
           "per_cell": per_cell}
    json.dump(out, open(os.path.join(ROOT, f"results/declared_protocol{os.environ.get('SUFFIX', '')}.json"), "w"), indent=1, default=str)
    # SUFFIX=_dl is used with DEADLINE_FIX=1
    L = [f"# Declared-protocol conformance (Phase 2, exploratory), experiments/declared_protocol.py", "",
         f"eps_Q = {EPS_Q} %; level band max(3 %, 0.05C); cells {len(pc)}; events {events}; "
         f"DejaVu agrees with the automaton on {agree if use_dj else 'n/a'} cells", "",
         "| Obligation | Cells | Cycles |", "|---|---|---|"]
    for p in props:
        L.append(f"| {p} | {out['cells_with'][p]} | {out['cycles_with'][p]} |")
    L += ["", f"Cells whose C1 -> C2 switch is not observable at the abstraction tolerance: {out['unobservable_switch_cells']}", "",
          "## Root causes (cells / cycles)", ""] + [f"- {k}: {out['causes_cells'][k]} / {out['causes_cycles'][k]}" for k in out["causes_cells"]]
    L += ["", "## Voltage-limited fast steps", "", f"- steps by kind: {out['vlim_kinds_steps']}",
          f"- cells by kind: {out['vlim_cells_by_kind']}", "",
          "| Batch | Cell | Policy | Step | Median shortfall to planned end (% SOC) |", "|---|---|---|---|---|"]
    for x in out["vlim_shortfall_pct_median_by_cell"]:
        L.append(f"| {x['batch']} | {x['cell']} | {x['policy']} | {x['step']} | {x['shortfall_pct']} |")
    L += ["", "## Cells with declared-protocol deviations", "", "| Batch | Cell | Policy | Obligation | Cycles |", "|---|---|---|---|---|"]
    for rec in per_cell:
        for p in ("levelDeclared", "levelConfirmed", "startInBand", "startInconclusive", "switchDeadline", "noExtraStep", "tailBeforeCv"):
            if rec[p]:
                cy = rec[p + "_cycles"]
                L.append(f"| {rec['batch']} | {rec['cell']} | {rec['policy']} | {p} | {len(cy)}: {cy[:12]}{' ...' if len(cy) > 12 else ''} |")
    open(os.path.join(ROOT, f"results/PROTOCOL{os.environ.get('SUFFIX', '')}.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L[:20]))


if __name__ == "__main__":
    main()
