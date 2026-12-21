# Property library (method step 3), draft 2026-10-24

Formal text: `fastcharge.qtl.in` (DejaVu 2.1 syntax, thresholds filled in by
`experiments/render_spec.py` from `thresholds.json`). Nothing here has been run on the full data.

## What the data allow (measured on batch 2017-05-12, `experiments/inspect_mat.py`)

- Per-cycle samples `t` (min, cycle-relative), `V` (V), `I` (C-rate units: 3.6 means 3.6C),
  `T` (degC, surface). Sampling about 5 s in CC phases, with duplicate timestamps.
- Charge structure: CC at C1 to Q1, CC at C2 to 80% SOC, a rest of about 1 min (about 12
  samples), 1C CC to 3.6 V, CV at 3.6 V, then 4C discharge to 2.0 V with a CV hold at 2.0 V,
  then a rest. Observed on cells 0 and 20, cycles 2, 10, 100, 500.
- V never exceeds 3.6 V. The cycler clamps it. An over-voltage property is therefore never
  violated and is not in the library. The informative event is **reaching** 3.6 V during a
  fast CC step (cell 20, `5.4C(80%)-5.4C`, cycle 10: V reaches 3.6 V at 8.76 min, the step pauses,
  re-ramps and finishes in CV at 5.4C).
- Batch 2017-05-12 has 46 cells, 23 policies, cycle life 534 to 1227 (`inspect` output; the
  processed `cells.csv` is the record).

## Properties

| Id | Name | Class | Informal statement | Limit and source | State |
|---|---|---|---|---|---|
| E1 | fastStepNotVoltageLimited | electrical | A CC step above 1C ends on its SOC target, not on V_max | V_max = 3.6 V: cycler limit observed in data; datasheet 3.6 V charge voltage UNVERIFIED | ready |
| E2 | currentNonIncreasing | electrical, conformance | Step currents within one charge do not increase | protocol definition | **WRONG for 24 cells** (C2 > C1 in batches 2017-06-30 and 2018-04-12, `data/DATA_NOTES.md`); replace by stepMatchesPolicy (measured step current equals the declared one, both rounded to 10 centi-C) |
| E3 | restOnlyAtStepBoundary | electrical, conformance | A rest inside a charge directly follows a step end (no pause inside a step) | protocol definition; catches the pause/re-ramp of cell 20 | ready |
| E4 | cvDurationBounded | electrical | The 3.6 V CV tail ends within T_CV | T_CV by the threshold rule | threshold open |
| T1 | sustainedHeatingBounded | thermal | dT/dt above r lasts at most T_HEAT | r and T_HEAT by the threshold rule | threshold open |
| T2 | chargeStartsCool | thermal | A charge starts inside the chamber band | chamber 30 degC (Severson 2019 methods, to verify in the paper text); band by the rule | threshold open |
| T3 | tempBelowLimit | thermal, conformance | T below the charge temperature limit | datasheet operating range -30 to 60 degC from search snippets, UNVERIFIED | needs datasheet |
| C1 | relaxationBounded | electrochemical proxy | Voltage drop over the 80% SOC rest at most DV | DV by the threshold rule | threshold open; see caveat |

Deliberately excluded:
- discharge time, discharge capacity and anything derived from `Qd`: these measure the cycle-life
  label itself, so violation features built on them would leak the target into RQ1;
- over-voltage and under-voltage: clamped by the cycler, never violated.

## Caveats to carry into the paper

1. **C1 is an overpotential proxy, not plating detection.** Konz et al. 2020 detect plating from
   the shape of dV/dt during relaxation after charging graphite cells. Here the rest is about
   60 s at 5 s sampling, at 80% SOC, on LFP/graphite with a flat cathode OCV. Whether the Konz
   signature is visible at this resolution is an open question; test it before calling C1 a
   plating indicator.
2. E2 and E3 are conformance properties. Their violations indicate cycler behaviour (pause and
   re-ramp, data errors), not cell ageing. Report them separately from the ageing analysis.
3. T2 depends on the chamber temperature, which varies by channel.

## Threshold rule (author decision before the full run)

Constants must be fixed before RQ1 is evaluated. Proposal, to be confirmed by the authors:

- **Option A (sources only).** Every constant comes from a datasheet, a standard or a paper.
  Cleanest for certification, but sources exist only for V_max and the absolute temperature
  limit; E4, T1, T2 and C1 would have no sourced value.
- **Option B (early-cycle reference, recommended).** For each constant, take the 95th percentile
  of that quantity over cycles 2 to 5 of the training cells of each cross-validation fold.
  Cycles 2 to 5 precede measurable fade, and the label is never used, so the envelope means
  "behaviour outside what fresh cells of this type do". RQ3 then sweeps the percentile and the
  multiplier.
- **Option C (protocol-relative).** Scale each constant by the step current (for example
  T_HEAT inversely to C1). More physical, but more free parameters.

## Abstraction choices still open (step 4)

- smoothing window for dT/dt (5 s samples; a 60 s moving slope is the obvious start);
- hysteresis on heaton/heatoff and thot/tcool to avoid chattering;
- the step segmentation rule for the pause/re-ramp case (count as the same step k);
- time unit 1 s; metric constants stay at or below a few thousand (DejaVu BDD time handling,
  `../paper_abstraction/dejavu/README.md`, defect 5).

## DejaVu smoke tests (2026-10-24, batch 2017-05-12 cells 0, 8, 20; PROVISIONAL thresholds)

These check the tool chain and the formulas, not the science. No number here is a result.

- All properties parse and synthesise (`experiments/run_dejavu.py`, synthesis 0.14 to 0.27 s).
- Integer comparison is numeric: `relax(1000)` violates `dv <= 150` (toy trace
  `experiments/tests/cmp.timed.csv`, violations at events 1 and 3 of 4, as expected).
- Fixed: the first draft of E2 measured "since the charge start" and reached back into the previous
  cycle, so it fired at every new cycle. It now measures since `cycle(n)`.
- Fixed: `! ((! chend) S[>d] cv)` is evaluated only at events, so a long CV phase with no event
  inside it was never flagged. E4 and T1 now check at the closing event
  (`chend -> P[<=d] cv`, `heatoff -> P[<=d] heaton`). Toy trace
  `experiments/tests/toy_cv.timed.csv` gives exactly the expected violation (event 7).
- **Cost of metric operators.** The untimed properties run in about 1 s on 1,000 events of cell 20.
  With 1 s time units, the two timed properties did not finish in 120 s on 1,000 events, nor in
  400 s on the full cell 20 trace (6,810 events). With 10 s units, the full cell 20 trace finished
  in 34.7 s (`experiments/out/dj_t10/`). This is the BDD time-encoding cost seen before in
  `../paper_abstraction` (defect 5). Decision needed: 10 s units (constants 90 and 30), or
  per-cycle traces with a cycle-relative clock, or MonPoly for the timed properties. This
  is directly an RQ2 finding and must be reported, not tuned away.
