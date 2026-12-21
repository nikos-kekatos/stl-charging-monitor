# E1 baseline: nominal point simulation vs reachability (exploratory), experiments/e1_point.py

```
{
 "offline": {
  "steps": 231,
  "point_vs_observed": {
   "false": {
    "false": 203,
    "true": 2
   },
   "true": {
    "false": 6,
    "true": 20
   }
  },
  "point_missed_observed": 6,
  "point_false_limit": 2,
  "reach_excluded_but_observed": 1,
  "auc_point_margin": 0.8821763602251407
 },
 "online": {
  "cycles": 8802,
  "point_missed_observed": 0,
  "point_false_limit": 547,
  "reach_excluded_but_observed": 0,
  "auc_point_margin": 0.9948229567992046,
  "auc_reach_margin": 0.9907272196514918,
  "point_lopo_fa1": {
   "tp": 877,
   "fp": 89,
   "fn": 250,
   "first_occurrences_flagged": 4
  },
  "reach_lopo_fa1": {
   "tp": 903,
   "fp": 102,
   "fn": 224,
   "first_occurrences_flagged": 19
  }
 }
}
```
