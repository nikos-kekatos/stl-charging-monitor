"""Fill specs/fastcharge.qtl.in from a thresholds JSON -> a concrete .qtl file.

usage: .venv/bin/python experiments/render_spec.py [thresholds.json] [out.qtl]
"""
import json
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def render(th, tmpl):
    def sub(m):
        k = m.group(1)
        if k not in th:
            raise KeyError(f"threshold {k} missing")
        return str(int(th[k]))
    return re.sub(r"@([A-Z_]+)@", sub, tmpl)


if __name__ == "__main__":
    thp = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "specs", "thresholds.json")
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "specs", "fastcharge.qtl")
    tmpl = open(os.path.join(ROOT, "specs", "fastcharge.qtl.in")).read()
    open(out, "w").write(render(json.load(open(thp)), tmpl))
    print("wrote", out)
