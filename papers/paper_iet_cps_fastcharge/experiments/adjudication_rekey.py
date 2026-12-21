"""2026-11-16: re-score the rated adjudication sample (199 charges) with the current categories cache (PAUSE_TRIG=1)
and the current STL verdicts. The sample and the ratings are unchanged; only the monitor columns of the key change.
Output: results/adjudication/KEY_ptrig.csv (then: adjudication_analysis.py --key ... --tag _ptrig)
usage: .venv/bin/python experiments/adjudication_rekey.py"""
import os, pickle
import pandas as pd
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
A = os.path.join(ROOT, "results/adjudication")
K = pd.read_csv(os.path.join(A, "KEY_do_not_open_before_rating.csv"), dtype={"ID": str})
cache = pickle.load(open(os.path.join(ROOT, "experiments/out/categories_cache_99999_dl_pl.pkl"), "rb"))
cat = {(c["batch"], int(c["cell"]), int(k)): v for c in cache for k, v in c["cat"].items()}
S = pd.read_csv(os.path.join(ROOT, "../paper_stl_charging/results/s1_cycles.csv.gz"))
adv = {(b, int(c), int(y)): (v, cl) for b, c, y, v, cl in zip(S.batch, S.cell, S.cycle, S.adv_verdict, S.adv_clause)}
new = [cat.get((b, int(c), int(y))) for b, c, y in zip(K.batch, K.cell, K.cycle)]
K["comp_cat_old"], K["comp_cause_old"] = K.comp_cat, K.comp_cause
K["comp_cat"] = [v[0] if v else "none" for v in new]
K["comp_cause"] = [v[1] if v else None for v in new]
K["adv_verdict"] = [adv[(b, int(c), int(y))][0] for b, c, y in zip(K.batch, K.cell, K.cycle)]
K.to_csv(os.path.join(A, "KEY_ptrig.csv"), index=False)
print(pd.crosstab(K.comp_cat_old, K.comp_cat))
