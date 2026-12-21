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
    "false": 6,
    "true": 17
   }
  },
  "point_missed_observed": 6,
  "point_false_limit": 1,
  "reach_excluded_but_observed": 0,
  "auc_point_margin": 0.8683110367892977
 },
 "online": {
  "cycles": 8802,
  "point_missed_observed": 10,
  "point_false_limit": 304,
  "reach_excluded_but_observed": 0,
  "auc_point_margin": 0.9941047574583858,
  "auc_reach_margin": 0.9681669601236718,
  "auc_point_margin_cell_bootstrap": [
   0.9803438798603374,
   0.9998964234236966
  ],
  "auc_reach_margin_cell_bootstrap": [
   0.9172355838824515,
   0.9970118997742478
  ],
  "point_lopo_fa1": {
   "tp": 1075,
   "fp": 67,
   "fn": 66,
   "first_occurrences_flagged": 8
  },
  "reach_lopo_fa1": {
   "tp": 815,
   "fp": 96,
   "fn": 326,
   "first_occurrences_flagged": 14
  }
 }
}
```
