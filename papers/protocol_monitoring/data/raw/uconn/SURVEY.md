# UConn-MathWorks LFP/Gr dataset: protocol survey (2026-10-30)
Source: https://digitalcommons.lib.uconn.edu/reil_datasets/3 (CC BY 4.0). Raw data stays in ~/Downloads/Batch* (disk is nearly full).
Files: per cell, "cycling N.csv" (5-day blocks, 1 Hz) and "RPT N.csv". Columns: Record number, State, Jump, Cycle, Steps,
Current(A), Voltage(V), Capacity(Ah), Energy(Wh), Relative Time, Date, Phase (First life / second life).
Scripts: survey.py (step pattern of the first and a middle file per cell), derate.py (max charge current per first-life file).

Groups found (charge current measured, not declared; 1C = 1.2 A):
- One-step CCCV to 3.6 V, constant over first life (no derating seen):
  G1 6.65 A, G2 6.88 A, G3 4.9 A, G4 6.14 A, G5 5.72 A, G6 5.1 A, G7 5.8 A, G8 5.5 A, G16 5.1 A, G17 5.81 A,
  G19 4.9 A, G23 4.9 A. Discharge 2.5-4.3 A depending on group.
- 1C CCCV charge with fast discharge (G11 3.44 A, G13 4.77 A, G15 3.99 A, G20 4.77 A). The first charge of every
  cycling file is a two-step charge (CC 4.9-6.3 A to about 0.95 Ah, then 1C CCCV); all other charges are 1C only.
  Possibly the declared two-step protocol executed only once per block: needs the group table to decide.
- Second life: 0.5C (0.6 A) CCCV for every cell.
- G18C2, G18C3 empty in the archive; groups G9, G10, G12, G14, G21, G22 not in any downloaded part.
Missing: the group -> protocol table (dataset PDF and RPT_note.csv on the page).
