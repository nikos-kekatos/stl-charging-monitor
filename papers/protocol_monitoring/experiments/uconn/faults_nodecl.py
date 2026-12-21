"""Red team v3 Q3 (2026-11-01): the fault table of experiment 4a without the fault charges taken from the
declaration files (the file that supplies the declared level of each group is excluded from every other result).

Input: results/uconn_onestep.json. Output: results/UCONN_FAULTS_NODECL.md, results/uconn_faults_nodecl.json
usage: .venv/bin/python experiments/uconn/faults_nodecl.py
"""
import json
import os

import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")


def main():
    d = json.load(open(os.path.join(ROOT, "results/uconn_onestep.json")))
    decl = {(x["cell"], x["file"]) for x in d["charges"] if x["decl_file"]}
    f = pd.DataFrame(d["faults"])
    f["decl"] = [(c, n) in decl for c, n in zip(f.cell, f.file)]
    f["det"] = f.proto.map(bool)
    out = {}
    for name, x in (("all", f), ("without_decl", f[~f.decl])):
        g = x.groupby("fault")
        t = pd.DataFrame({"n": g.size(), "bms": g.bms.mean(), "static": g.static.mean(), "proto": g.det.mean(),
                          "delay_med_s": g.proto_delay.median()})
        out[name] = t.round(4).reset_index().to_dict("records")
    L = ["# UConn fault table with and without the declaration-file charges", "",
         f"experiments/uconn/faults_nodecl.py; fault charges from declaration files: {int(f[f.fault == 'F1a'].decl.sum())} per fault.", ""]
    for name in out:
        L += [f"## {name}", "", pd.DataFrame(out[name]).to_markdown(index=False), ""]
    open(os.path.join(ROOT, "results/UCONN_FAULTS_NODECL.md"), "w").write("\n".join(L) + "\n")
    json.dump(out, open(os.path.join(ROOT, "results/uconn_faults_nodecl.json"), "w"), indent=1)
    print("\n".join(L))


if __name__ == "__main__":
    main()
