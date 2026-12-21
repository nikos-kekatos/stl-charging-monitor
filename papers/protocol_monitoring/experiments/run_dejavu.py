"""Run DejaVu 2.1 on one spec and one or more timed traces; print violations per property.

DejaVu synthesises a Scala 2 monitor; it is compiled and run with scala-cli pinned to
Scala 2.13.14 (Scala 3 rejects the generated code; ../paper_abstraction/dejavu/README.md).

usage: .venv/bin/python experiments/run_dejavu.py <spec.qtl> <trace.timed.csv> [...]
       [--bits N] [--timeout S] [--work DIR]
Writes <work>/<trace stem>.violations.json with {property: [event numbers]} and wall time.
"""
import argparse
import json
import os
import re
import subprocess
import time
from collections import defaultdict

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
JAR = os.path.abspath(os.path.join(ROOT, "vendor", "dejavu.jar"))
SCALA = "2.13.14"
VIOL = re.compile(r"\*\*\* Property (\w+) violated on event number (\d+)")


def synthesise(spec, work):
    os.makedirs(work, exist_ok=True)
    t0 = time.time()
    subprocess.run(["java", "-cp", JAR, "dejavu.Verify", os.path.abspath(spec)],
                   cwd=work, check=True, capture_output=True, text=True, timeout=600)
    return time.time() - t0


def monitor(trace, work, bits, timeout):
    t0 = time.time()
    try:
        r = subprocess.run(["scala-cli", "run", "TraceMonitor.scala", "--scala", SCALA,
                            "--jar", JAR, "--", os.path.abspath(trace), str(bits)],
                           cwd=work, capture_output=True, text=True, timeout=timeout)
        out, status = r.stdout + r.stderr, "ok"
    except subprocess.TimeoutExpired as e:
        out, status = (e.stdout or b"").decode(errors="ignore") if isinstance(e.stdout, bytes) else (e.stdout or ""), "timeout"
    viol = defaultdict(list)
    for m in VIOL.finditer(out):
        viol[m.group(1)].append(int(m.group(2)))
    m = re.search(r"Elapsed analysis time: ([\d.]+)s", out)
    return {"status": status, "wall_s": round(time.time() - t0, 3),
            "analysis_s": float(m.group(1)) if m else None,
            "violations": dict(viol)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec")
    ap.add_argument("traces", nargs="+")
    ap.add_argument("--bits", type=int, default=12)
    ap.add_argument("--timeout", type=float, default=600)
    ap.add_argument("--work", default=os.path.join(ROOT, "experiments", "out", "dejavu_work"))
    a = ap.parse_args()
    print(f"synthesis {synthesise(a.spec, a.work):.2f}s")
    for tr in a.traces:
        res = monitor(tr, a.work, a.bits, a.timeout)
        stem = os.path.basename(tr).replace(".timed.csv", "")
        json.dump(res, open(os.path.join(a.work, stem + ".violations.json"), "w"), indent=1)
        counts = {k: len(v) for k, v in res["violations"].items()}
        print(f"{stem}: {res['status']} wall {res['wall_s']}s analysis {res['analysis_s']}s {counts}")


if __name__ == "__main__":
    main()
