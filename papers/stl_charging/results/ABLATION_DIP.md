# Ablation DIP_ADMIT: admit a partially logged switch dip inside the switching bands (experiments/ablation_dip.py)

Default off: every frozen result is unchanged. rampraw = ramp exemption R on raw samples (held raw sample not below its predecessor, above the raw minimum of the last T_R s by 0.2C). hull = any current between rest and max(Lk, Lk+1) inside the band of every declared switch point (equal-level switches included); dip = the same only while the current is falling or was below min(Lk, Lk+1) - delta within the last T_R s. Both readings.

## Violations (adv)

| mode    | frame                                   |   charges |   viol_frozen |   viol_ablation |   removed | removed_to                          |   new_viol |   other_changes | removed_by_mech                                                                                                                                                                 | kept_by_mech                                                                                                                                                                                                            |
|:--------|:----------------------------------------|----------:|--------------:|----------------:|----------:|:------------------------------------|-----------:|----------------:|:--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|:------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| hull    | Severson S1, 120 cells (4.36C excluded) |     90639 |          1335 |             753 |       582 | {'sat': 405, 'inc': 92, 'vac': 85}  |          0 |             852 | nan                                                                                                                                                                             | nan                                                                                                                                                                                                                     |
| hull    | Severson S1, four 4.36C cells           |      6345 |          6345 |            6345 |         0 | {}                                  |          0 |               0 | nan                                                                                                                                                                             | nan                                                                                                                                                                                                                     |
| hull    | Attia S1 (Q_SRC=int)                    |     34863 |           539 |              44 |       495 | {'vac': 227, 'sat': 202, 'inc': 66} |          0 |             569 | {'partial dip at a switch': 481, 'other in-band': 7, 'partial dip at a switch outside the band (q within 5 % of S)': 7}                                                         | {'partial dip at a switch outside the band (q within 5 % of S)': 30, 'partial dip at a switch': 9, 'voltage-limit related (lev near a limit episode)': 4, 'voltage-limit related: current rise at the limit (mon)': 1}  |
| dip     | Severson S1, 120 cells (4.36C excluded) |     90639 |          1335 |             753 |       582 | {'sat': 392, 'inc': 105, 'vac': 85} |          0 |             775 | nan                                                                                                                                                                             | nan                                                                                                                                                                                                                     |
| dip     | Severson S1, four 4.36C cells           |      6345 |          6345 |            6345 |         0 | {}                                  |          0 |               0 | nan                                                                                                                                                                             | nan                                                                                                                                                                                                                     |
| dip     | Attia S1 (Q_SRC=int)                    |     34863 |           539 |              63 |       476 | {'vac': 226, 'sat': 202, 'inc': 48} |          0 |             568 | {'partial dip at a switch': 468, 'other in-band': 7, 'partial dip at a switch outside the band (q within 5 % of S)': 1}                                                         | {'partial dip at a switch outside the band (q within 5 % of S)': 36, 'partial dip at a switch': 22, 'voltage-limit related (lev near a limit episode)': 4, 'voltage-limit related: current rise at the limit (mon)': 1} |
| rampraw | Severson S1, 120 cells (4.36C excluded) |     90639 |          1335 |             775 |       560 | {'inc': 560}                        |          0 |               0 | nan                                                                                                                                                                             | nan                                                                                                                                                                                                                     |
| rampraw | Severson S1, four 4.36C cells           |      6345 |          6345 |            6345 |         0 | {}                                  |          0 |               0 | nan                                                                                                                                                                             | nan                                                                                                                                                                                                                     |
| rampraw | Attia S1 (Q_SRC=int)                    |     34863 |           539 |              40 |       499 | {'inc': 499}                        |          0 |               0 | {'partial dip at a switch': 457, 'partial dip at a switch outside the band (q within 5 % of S)': 32, 'other in-band': 6, 'voltage-limit related (lev near a limit episode)': 4} | {'partial dip at a switch': 33, 'partial dip at a switch outside the band (q within 5 % of S)': 5, 'other in-band': 1, 'voltage-limit related: current rise at the limit (mon)': 1}                                     |

## Severson adv violations in the two-rater adjudication (adjudication_merged.csv)

| mode    | adjudication   | clause   |   charges |   removed | now                                        |
|:--------|:---------------|:---------|----------:|----------:|:-------------------------------------------|
| hull    | departure      | lev      |         7 |         0 | {'viol': 7}                                |
| hull    | protective     | lev      |        18 |        16 | {'sat': 10, 'inc': 4, 'viol': 2, 'vac': 2} |
| hull    | protective     | volt     |         7 |         0 | {'viol': 7}                                |
| dip     | departure      | lev      |         7 |         0 | {'viol': 7}                                |
| dip     | protective     | lev      |        18 |        16 | {'sat': 10, 'inc': 4, 'viol': 2, 'vac': 2} |
| dip     | protective     | volt     |         7 |         0 | {'viol': 7}                                |
| rampraw | departure      | lev      |         7 |         0 | {'viol': 7}                                |
| rampraw | protective     | lev      |        18 |        14 | {'inc': 14, 'viol': 4}                     |
| rampraw | protective     | volt     |         7 |         0 | {'viol': 7}                                |

## Injected faults: STL detections (viol on the edited charge, unedited charge not viol), cycles 50/300/600 (Severson) and 50/300 (Attia)

| mode    | data     | fault   |   runs |   det_off |   det_on |   lost |   gained |
|:--------|:---------|:--------|-------:|----------:|---------:|-------:|---------:|
| hull    | Severson | F1a     |    275 |       275 |      271 |      4 |        0 |
| hull    | Severson | F1b     |    275 |       275 |      271 |      4 |        0 |
| hull    | Severson | F2a     |    262 |       251 |      251 |      0 |        0 |
| hull    | Severson | F2b     |    274 |       261 |      261 |      0 |        0 |
| hull    | Severson | F3      |    274 |       266 |      266 |      0 |        0 |
| hull    | Severson | F4      |    275 |       275 |      275 |      0 |        0 |
| hull    | Severson | F5      |    274 |         0 |        0 |      0 |        0 |
| hull    | Severson | F6      |    275 |       275 |      271 |      4 |        0 |
| hull    | Severson | F8      |    275 |         0 |        0 |      0 |        0 |
| hull    | Severson | F9      |    275 |       217 |      217 |      0 |        0 |
| hull    | Attia    | F1a     |     90 |        90 |       90 |      0 |        0 |
| hull    | Attia    | F1b     |     90 |        90 |       90 |      0 |        0 |
| hull    | Attia    | F2a     |     90 |        90 |       90 |      0 |        0 |
| hull    | Attia    | F2b     |     90 |        89 |       89 |      0 |        0 |
| hull    | Attia    | F3      |     90 |        90 |       90 |      0 |        0 |
| hull    | Attia    | F5      |     90 |         0 |        0 |      0 |        0 |
| hull    | Attia    | F9      |     90 |        74 |       74 |      0 |        0 |
| dip     | Severson | F1a     |    275 |       275 |      271 |      4 |        0 |
| dip     | Severson | F1b     |    275 |       275 |      275 |      0 |        0 |
| dip     | Severson | F2a     |    262 |       251 |      251 |      0 |        0 |
| dip     | Severson | F2b     |    274 |       261 |      261 |      0 |        0 |
| dip     | Severson | F3      |    274 |       266 |      266 |      0 |        0 |
| dip     | Severson | F4      |    275 |       275 |      275 |      0 |        0 |
| dip     | Severson | F5      |    274 |         0 |        0 |      0 |        0 |
| dip     | Severson | F6      |    275 |       275 |      271 |      4 |        0 |
| dip     | Severson | F8      |    275 |         0 |        0 |      0 |        0 |
| dip     | Severson | F9      |    275 |       217 |      217 |      0 |        0 |
| dip     | Attia    | F1a     |     90 |        90 |       90 |      0 |        0 |
| dip     | Attia    | F1b     |     90 |        90 |       90 |      0 |        0 |
| dip     | Attia    | F2a     |     90 |        90 |       90 |      0 |        0 |
| dip     | Attia    | F2b     |     90 |        89 |       89 |      0 |        0 |
| dip     | Attia    | F3      |     90 |        90 |       90 |      0 |        0 |
| dip     | Attia    | F5      |     90 |         0 |        0 |      0 |        0 |
| dip     | Attia    | F9      |     90 |        74 |       74 |      0 |        0 |
| rampraw | Severson | F1a     |    275 |       275 |      275 |      0 |        0 |
| rampraw | Severson | F1b     |    275 |       275 |      275 |      0 |        0 |
| rampraw | Severson | F2a     |    262 |       251 |      251 |      0 |        0 |
| rampraw | Severson | F2b     |    274 |       261 |      261 |      0 |        0 |
| rampraw | Severson | F3      |    274 |       266 |      266 |      0 |        0 |
| rampraw | Severson | F4      |    275 |       275 |      275 |      0 |        0 |
| rampraw | Severson | F5      |    274 |         0 |        0 |      0 |        0 |
| rampraw | Severson | F6      |    275 |       275 |      275 |      0 |        0 |
| rampraw | Severson | F8      |    275 |         0 |        0 |      0 |        0 |
| rampraw | Severson | F9      |    275 |       217 |      217 |      0 |        0 |
| rampraw | Attia    | F1a     |     90 |        90 |       90 |      0 |        0 |
| rampraw | Attia    | F1b     |     90 |        90 |       90 |      0 |        0 |
| rampraw | Attia    | F2a     |     90 |        90 |       90 |      0 |        0 |
| rampraw | Attia    | F2b     |     90 |        89 |       89 |      0 |        0 |
| rampraw | Attia    | F3      |     90 |        90 |       90 |      0 |        0 |
| rampraw | Attia    | F5      |     90 |         0 |        0 |      0 |        0 |
| rampraw | Attia    | F9      |     90 |        74 |       74 |      0 |        0 |
