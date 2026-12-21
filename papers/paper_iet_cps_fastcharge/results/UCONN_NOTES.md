# Experiment 4a notes (2026-10-30): reading of results/UCONN_ONESTEP.md

Charges below exclude each group's declaration file (cycling 1 of one cell).

1. Non-derating groups (G1-G5, G16, G17, G19, G23): 59,679 first-life and 29,582 second-life charges. PROTO alarms
   93 and 323, every one on the last charge of a 5-day cycling file (the block ends for the RPT mid-charge:
   endBeforeCv / endAtCutoff). On all other charges: 0 alarms. Static and BMS: 0 alarms.
   Over the whole corpus, 583 of 1,209 last-of-file charges are cut off this way.
2. G6, G7, G8 are the SOH-based derating groups. The CC level steps down once per 5-day block after about
   6-7 blocks (G6 5.10 -> 4.74 -> 4.40 -> 4.09 A; G7 5.81 -> 5.49 -> 5.19 / 4.90 A; G8 5.49 -> 5.01 -> 4.56 -> 4.15 A).
   Against a fixed declaration PROTO flags exactly the derated charges (levelDeclared + ccHeld: G6 1,339, G7 1,816,
   G8 2,095); STATIC flags the same 5,273. Not C0 x SOH (SOH from the RPT ref_dchg capacity): the steps are
   roughly fixed decrements, and cells at the same SOH are at different levels. The rule needs the unpublished
   cycling_parameters.csv; no rule was fitted. Also 2 cvHeld and 2 cvMonotone alarms in G6 (not inspected).
3. Faults (300 charges each): F1a/F1b, F3a, F3b, F4, F5, F6 100 %; F2 99.3 %; F10 77 %; F8 0 % (inside tolerance,
   as designed); F9 100 % but through cvHeld (the spike opens CV early), not an expected obligation; BMS gets F9.
   STATIC catches F1, F2, F5, F6 but none of the termination faults F3a, F3b, F4 and not F10. Delays 0-9 s
   (F5: 90 s, the gap length).
   F10 misses (G2, G4, G5, G7, G17): in early CV at 5-6C the current falls about 0.07 A/s, so a +0.5 A rebound
   returns below the running minimum + 0.06 A within the 8 s confirmation time.
Caveats: declared CC levels are taken from data (the group table is not published); fault edits do not
re-simulate the voltage; only one-step and derating groups exist in the released data (no two-step groups).

# Experiment 4b notes (2026-10-30): results/UCONN_SWEEP.md
11 groups (G19 data deleted after 4a). 8,635 unedited charges per setting (every 10th, last of file excluded),
137 fault charges per fault.
- False alarms: 0 at every confirmation time (2-16 s) for sampling 1, 2 and 5 s (95 % upper bound about 0.035 %,
  rule of three). At 10 s sampling: 8 charges (0.093 %) endAtCutoff, because the last sample before the cut-off
  is still above 0.06 A. Static and BMS: 0.
- Derated charges of G6-G8 (535): flagged in 100 % at every setting.
- Confirmation 2-4 s at 1 Hz: every fault except F8 at 100 %, F10 included, with no false alarms on this corpus.
  F10 falls with longer confirmation (75 / 54 / 38 % at 8 / 12 / 16 s) and coarser sampling (29 % at 10 s).
  The 8 s default comes from the main dataset and was not re-tuned; a shorter time here is a finding of 4b, not
  a pre-stated choice.
- F9 (one-sample voltage spike) is seen only if a kept sample hits it: 46 / 18 / 6 % at 2 / 5 / 10 s for PROTO and BMS alike.
- STATIC misses F6 at 10 s (the 3 dip samples look like a transient), F2 drops to 93 %, F5 to 87 %.
- Median delay = max(confirmation time, sampling interval), up to 19-20 s.

# Experiment 4c notes: results/UCONN_OVERHEAD.md
C port agrees with Python on 848/848 charges (obligations, order, times). 2.8 ns/sample (performance core),
7.0 ns/sample (efficiency core), 383 ns/sample Python; 736 bytes of state per charge. Timed under load (upper bounds).

# Experiment 4d notes (2026-10-30): results/UCONN_SPOOF.md (P3 attack A3, current-sensor gain spoofing)
8 non-derating groups, 24 cells, 53,656 first-life charges; thresholds from one cell per group, tested on the
other 16 cells (34,943 unattacked, 6,997 attacked charges per gain). Attacked CC phase synthesised from the recorded
charge: V_att(q) = V_nom(k q) + R0 C (k - 1); "noR0" drops the ohmic term (lower bound; extra polarisation ignored in both).
- SELF (the cell's own previous 10 charges): false alarms 0.98 % (target 1 %) and 0.15 % (target 0.1 %).
  At 1 %: k 1.02 / 1.03 / 1.05 / 1.08 detected in 96.6 / 97.3 / 97.9 / 97.7 % (noR0: 73.0 / 96.3 / 97.3 / 98.1 %).
  At 0.1 %: 96.4 / 97.1 / 97.9 / 97.7 % (noR0: 13.7 / 72.8 / 96.6 / 97.6 %).
- The ceiling near 97.8 % is abstention: 2.2 % of charges reach 3.59 V within 5-15 % of throughput (high starting
  SOC), so no CC features exist. On charges with features the detection at k >= 1.05 is about 99.9 %.
- FLEET (other cells of the group, the P3 VCHECK analogue): 2-5 % detection at 1-3 % false alarms, no better than chance
  here. Cell-to-cell spread of the CV-entry throughput is +-42 % (0.5 % quantile) against +-2.4 % within a cell.
- Limits: onset only (the attack begins on the tested charge; a persistent attack enters the rolling reference after
  10 charges unless the reference is frozen); R0 from the first 1 s step includes some polarisation; the voltage of
  the attacked charge is synthesised, not measured; the simulator (P3) was not re-run with the SELF detector.

# Experiments 4e and 4f notes (2026-10-30): the caveats of 4d
(results/UCONN_SPOOF_FOLLOWUP.md, UCONN_SPOOF_FOLLOWUP2.md; spoof_followup.py, spoof_followup2.py)
- Synthesis vs physics (P3 PyBaMM traces, 183 simulated cells): the 4d rule with R0 from the 1 s step overstates the
  attack voltage shift (synthesised / simulated median 1.35-1.47); with R0 from the 0.2 s step it understates it
  (0.59-0.70); without R0, 0.21-0.33. The 4d table is therefore optimistic.
- Lower bound on UConn (R0 x 0.334, the simulator's R0(0.2 s)/R0(1 s)): at 1 % false alarms k 1.02 / 1.03 / 1.05 /
  1.08 detected in 95.0 / 96.7 / 97.5 / 98.1 %; at 0.1 %: 68.6 / 96.2 / 97.2 / 98.0 %. Use these numbers in the paper.
- P3 re-run with the SELF voltage feature: the simulated shift exceeds the 4d thresholds in 183/183 cells for
  k = 1.03, 1.05, 1.08 (P3 VCHECK: 17-39 %). Single nominal charge as reference; simulator noise only.
- Persistent attacks (rolling reference): the first attacked charge alarms in 96.5-99.7 %; afterwards the attack enters
  the reference and only about 21 % of the next 30 attacked charges alarm (the alarm has to be latched).
- Slow ramps to k = 1.08: over 50 charges 3/119 missed (first alarm at median k 1.010); over 200 charges 75/114 missed.
- Two fixes failed: (a) gated reference (only charges without alarm enter it): false alarms 15.4 %, lock-out runs up
  to 1,129 charges; (b) a second reference 200 charges back: its 1 % thresholds are 39 mV / 38 % because charges 200
  apart differ far more than the attack (start SOC, RPT breaks), so ramps are still missed (71/100). Slow spoofing
  remains a limitation; it needs a measurement independent of the current sensor.
