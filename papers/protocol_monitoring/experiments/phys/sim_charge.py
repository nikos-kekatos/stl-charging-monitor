"""Physics-based charge simulator for the declared-protocol fault study (experiment P1, 2026-10-29).

A PyBaMM single-particle model with electrolyte (SPMe), isothermal, with the Prada2013 parameter
set (A123 LFP/graphite, the maker of the APR18650M1A cells of the dataset; different format, so currents are
in C-rates of the parameter set's nominal capacity), is driven by a charger controller in Python:
  - the controller commands a current per protocol state, decided on the charge throughput q (% of nominal);
  - a cycler voltage limit of 3.6 V: when the voltage reaches the limit, the current tapers (proportional
    control on the voltage), as the cycler of the dataset does, until the planned endpoint of the step;
  - charge: step 1 at C1 to Q1, step 2 at C2 to 80 %, rest, 1C CC to 3.6 V, CV until I < 0.1C.
Temperature: a lumped thermal balance outside PyBaMM (Prada2013 has no thermal parameters), heat
I (V - U_ocv) with heat capacity 40 J/K and conductance 0.15 W/K for an 18650-size cell (illustrative values).
Command-level faults change the controller, so voltage, taper and temperature follow from the model.
The logger samples every 5 s and densely (0.2 s) for 2 s after each command change, and adds noise.
Output arrays are in the units of the monitors: t in minutes, V in volts, I in C-rate, T in degC.
"""
import numpy as np
import pybamm

VMAX = 3.6
_SIMS = {}
# Calibration (experiments/phys/calib/): multipliers on Prada2013 parameters, fitted to the recorded voltage-limit
# statistics in calib/target.json. Empty = the uncalibrated model (stress test, p1_phys_faults.py --uncalibrated).
SCALE = {"Negative particle diffusivity [m2.s-1]": 1.75}     # calib/grid.json, selected k


def _sim(variant=0):
    if variant in _SIMS:
        return _SIMS[variant]
    p = pybamm.ParameterValues("Prada2013")
    rng = np.random.default_rng(1000 + variant)
    if variant:   # cell-to-cell variation: capacity-related and kinetic parameters within a few per cent
        for k, s in [("Negative electrode thickness [m]", 0.02), ("Positive electrode thickness [m]", 0.02),
                     ("Negative particle radius [m]", 0.05), ("Positive particle radius [m]", 0.05),
                     ("Contact resistance [Ohm]", 0.2)]:
            if k in p.keys():
                p[k] = p[k] * float(1 + s * rng.standard_normal())
    for k, f in SCALE.items():
        p[k] = p[k] * f
    p["Ambient temperature [K]"] = 303.15
    p["Initial temperature [K]"] = 303.15
    p["Current function [A]"] = "[input]"
    p["Upper voltage cut-off [V]"] = 4.0
    p["Lower voltage cut-off [V]"] = 1.5
    cap = p["Nominal cell capacity [A.h]"]
    model = pybamm.lithium_ion.SPMe()
    _SIMS[variant] = (model, p, cap)
    return _SIMS[variant]


class Charger:
    """Declared two-step protocol with optional command-level fault."""

    def __init__(self, C1, Q1, C2, fault=None, mag=None, rest_s=60.0):
        self.C1, self.Q1, self.C2, self.fault, self.mag, self.rest_s = C1, Q1, C2, fault, mag, rest_s
        k = mag if mag is not None else {"F1a": 0.92, "F1b": 1.08}.get(fault, 1.0)
        self.c1 = C1 * k if fault in ("F1a", "F1b") else C1
        sh = mag if mag is not None else 5.0
        self.q1 = Q1 - sh if fault == "F2a" else Q1 + sh if fault == "F2b" else Q1
        self.state, self.t_state = "s1", 0.0
        self.f6_t0 = None
        self.onset = None

    def plan(self, t, q, V):
        """Returns (target current in C, endpoint throughput of this state or None)."""
        f = self.fault
        if self.state == "s1":
            if q >= self.q1 - 1e-9:
                self._go("s2", t)
                return self.plan(t, q, V)
            if f == "F3":
                self.q1 = 80.0
            lvl = self.C2 if f == "F4" else self.c1
            if f == "F6":
                if self.f6_t0 is None and q >= 0.5 * self.Q1:
                    self.f6_t0 = t; self.onset = t
                if self.f6_t0 is not None and t < self.f6_t0 + (self.mag or 30.0):
                    return 0.5 * self.C1, None
            if f in ("F1a", "F1b", "F4") and self.onset is None:
                self.onset = t
            if f == "F2a" and self.onset is None:
                self.onset = None
            return lvl, (self.q1 if self.f6_t0 is None or t >= self.f6_t0 + (self.mag or 30.0) else None)
        if self.state == "s2":
            if q >= 80.0 - 1e-9:
                self._go("rest", t)
                return self.plan(t, q, V)
            if f in ("F2a", "F2b") and self.onset is None:
                self.onset = t
            lvl = self.C1 if f in ("F4", "F2b_unused") else self.C2
            if f == "F3":
                lvl = self.C1
            return lvl, 80.0
        if self.state == "rest":
            if t - self.t_state >= self.rest_s:
                self._go("cc", t)
                return self.plan(t, q, V)
            return 0.0, None
        if self.state == "cc":
            if V >= VMAX - 5e-4:
                self._go("cv", t)
            return 1.0, None
        return 1.0, None    # cv: 1C command capped by the voltage limit

    def _go(self, s, t):
        self.state, self.t_state = s, t


def _vstep(sim, state, I, dt, cap):
    sol = sim.step(dt=dt, inputs={"Current function [A]": -I * cap}, starting_solution=state)
    return sol, float(sol["Terminal voltage [V]"].entries[-1]), float(sol["Bulk open-circuit voltage [V]"].entries[-1])


def simulate(C1, Q1, C2, fault=None, mag=None, variant=0, seed=0, i_end=0.1, dt=2.0, noise=True):
    model, p, cap = _sim(variant)
    sim = pybamm.Simulation(model, parameter_values=p, solver=pybamm.IDAKLUSolver())
    sim.build(initial_soc=0.01)     # fully discharged, as after the 2.0 V discharge of the dataset
    rng = np.random.default_rng(seed)
    ch = Charger(C1, Q1, C2, fault, mag)
    sol, V, U = _vstep(sim, None, 0.0, 1.0, cap)
    state = sol.last_state
    T, t, q, I_act, last_cmd = 30.0, 1.0, 0.0, 0.0, 0.0
    log, marks = [(0.0, V, 0.0, T)], [0.0]
    while t < 3 * 3600:
        tgt, endq = ch.plan(t, q, V)
        if ch.state == "cv":
            tgt, endq = 1.0, None
            if I_act < i_end:
                break
        step = dt
        if endq is not None and tgt > 0:              # land exactly on the planned endpoint
            need = (endq - q) / 100.0 * 3600.0 / max(min(tgt, I_act if V >= VMAX - 1e-3 and I_act > 0 else tgt), 1e-3)
            if 0 < need < step:
                step = max(need, 0.05)
        if ch.fault == "F6" and ch.state == "s1" and ch.f6_t0 is None and tgt > 0:
            need = (0.5 * ch.Q1 - q) / 100.0 * 3600.0 / tgt
            if 0 < need < step:
                step = max(need, 0.05)
        try:
            sol, Vn, U = _vstep(sim, state, tgt, step, cap)
            I_new = tgt
            if tgt > 0 and Vn > VMAX + 2e-4:            # cycler voltage limit: Illinois regula falsi on the current
                hi, Vhi = tgt, Vn
                lo = 0.9 * min(I_act, tgt) if I_act > 0 else 0.0
                _, Vlo, _ = _vstep(sim, state, lo, step, cap)
                if Vlo > VMAX:
                    lo = 0.0
                    _, Vlo, _ = _vstep(sim, state, lo, step, cap)
                side = 0
                for _ in range(10):
                    I_new = lo + (hi - lo) * (VMAX - Vlo) / max(Vhi - Vlo, 1e-9)
                    sol, Vn, U = _vstep(sim, state, I_new, step, cap)
                    if abs(Vn - VMAX) < 2e-4:
                        break
                    if Vn > VMAX:
                        hi, Vhi = I_new, Vn
                        if side == 1:
                            Vlo = VMAX - (VMAX - Vlo) / 2
                        side = 1
                    else:
                        lo, Vlo = I_new, Vn
                        if side == -1:
                            Vhi = VMAX + (Vhi - VMAX) / 2
                        side = -1
        except pybamm.SolverError as e:
            print("solver stop", C1, Q1, C2, fault, round(t), str(e)[:80])
            break
        if abs(I_new - last_cmd) > 0.05 * max(last_cmd, 0.2):
            marks.append(t)
        last_cmd = I_new
        state, V = sol.last_state, Vn
        heat = max(I_new * (V - U), 0.0) * 1.1        # W for the 1.1 Ah cell of the dataset (current in C-rate)
        T += step * (heat - 0.15 * (T - 30.0)) / 40.0
        I_act = I_new
        t += step
        q += 100.0 * I_act * step / 3600.0
        if ch.state == "cv" and I_act >= 1.0 - 1e-9 and V < VMAX - 1e-3:
            pass
        log.append((t, V, I_act, T))
    L = np.array(log)
    # logger: every 5 s, plus 0.2 s samples for 2 s after each command change; values at the logged instants
    ts = np.unique(np.concatenate([np.arange(0, L[-1, 0], 5.0)] + [m + np.arange(0, 2.0, 0.2) for m in marks]))
    ts = ts[ts <= L[-1, 0]]
    idx = np.clip(np.searchsorted(L[:, 0], ts, side="left"), 0, len(L) - 1)   # current of the step that contains ts
    I = L[idx, 2]
    Vs = np.interp(ts, L[:, 0], L[:, 1]); Ts = np.interp(ts, L[:, 0], L[:, 3])
    if noise:
        I = I * (1 + 0.002 * rng.standard_normal(I.size))
        Vs = Vs + 0.0005 * rng.standard_normal(Vs.size)
        Ts = Ts + 0.02 * rng.standard_normal(Ts.size)
    # end of charge: one discharge sample, as the next cycle starts (the monitors cut the window there)
    ts = np.append(ts, ts[-1] + 5.0); I = np.append(I, -4.0); Vs = np.append(Vs, Vs[-1] - 0.2); Ts = np.append(Ts, Ts[-1])
    return {"t": ts / 60.0, "V": Vs, "I": I, "T": Ts, "onset": ch.onset, "end_state": ch.state, "q_end": q}
