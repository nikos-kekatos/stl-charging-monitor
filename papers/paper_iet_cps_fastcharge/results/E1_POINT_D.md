# E1 baseline: nominal point simulation vs reachability (exploratory), experiments/e1_point.py

```
{
 "offline": {
  "steps": 231,
  "point_vs_observed": {
   "false": {
    "false": 207,
    "true": 1
   },
   "true": {
    "false": 7,
    "true": 16
   }
  },
  "point_missed_observed": 7,
  "point_false_limit": 1,
  "reach_excluded_but_observed": 1,
  "auc_point_margin": 0.8468854515050167
 },
 "online": {
  "cycles": 8802,
  "point_missed_observed": 46,
  "point_false_limit": 134,
  "reach_excluded_but_observed": 0,
  "auc_point_margin": 0.9792378644536375,
  "auc_reach_margin": 0.9751227548708696,
  "auc_point_margin_cell_bootstrap": [
   0.9493584203823966,
   0.9962676680071276
  ],
  "auc_reach_margin_cell_bootstrap": [
   0.9310469963616194,
   0.9980210747330076
  ],
  "point_lopo_fa1": {
   "tp": 1073,
   "fp": 51,
   "fn": 68,
   "first_occurrences_flagged": 7
  },
  "reach_lopo_fa1": {
   "tp": 793,
   "fp": 130,
   "fn": 348,
   "first_occurrences_flagged": 15
  }
 }
}
```
