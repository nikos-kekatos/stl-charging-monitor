"""v5 -> v6 (RAMP_RAW) diff of the numbers main.tex cites (2026-11-16).

For every '% src' comment block of main.tex: the results files it names and the numbers of the text paragraph it
documents (the lines since the previous comment block or blank line). A number counts as
  same      when it occurs in the old (results/before_rampraw/) and in the new version of a named results file,
  CHANGED   when it occurs in the old version and not in the new one,
  new-only  when it occurs only in the new one, and
  derived   when it occurs in neither (a sum, ratio or rounding; check by hand).
Numbers are compared after removing thousands separators; percentages and decimals as written.
Then, per results file, the changed lines of the file (old -> new, difflib).
Output: results/RAMPRAW_DIFF_AUTO.md (the hand-written summary with the flipped claims is results/RAMPRAW_DIFF.md)
usage: ../paper_iet_cps_fastcharge/.venv/bin/python experiments/rampraw_diff.py
"""
import difflib
import os
import re

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OLD = os.path.join(ROOT, "results/before_rampraw")
NUM = re.compile(r"(?<![\w.])-?\d{1,3}(?:,\d{3})+(?:\.\d+)?|(?<![\w.])-?\d+(?:\.\d+)?")


def norm(x):
    return x.replace(",", "")


def nums(text):
    text = re.sub(r"\\(?:label|ref|cite|eqref|S?ref)\{[^}]*\}", " ", text)
    return [norm(m.group(0)) for m in NUM.finditer(text)]


def read(p):
    try:
        return open(p, errors="replace").read()
    except OSError:
        return None


def numset(text):
    return set(nums(text)) if text else set()


def main():
    tex = open(os.path.join(ROOT, "main.tex")).read().splitlines()
    blocks, i = [], 0
    while i < len(tex):
        if tex[i].lstrip().startswith("% src"):
            j = i
            while j + 1 < len(tex) and tex[j + 1].lstrip().startswith("%"):
                j += 1
            k = i - 1
            while k >= 0 and tex[k].strip() and not tex[k].lstrip().startswith("%"):
                k -= 1
            files = sorted(set(re.findall(r"results/([A-Za-z0-9_\-]+\.(?:md|json))", " ".join(tex[i:j + 1]))))
            blocks.append((i + 1, files, " ".join(tex[k + 1:i])))
            i = j + 1
        else:
            i += 1
    L = ["# v5 -> v6 (RAMP_RAW=1): numbers of main.tex against the old and new results files "
         "(experiments/rampraw_diff.py)", "",
         "same = in the old and the new file; CHANGED = in the old file only; new-only = in the new file only; "
         "derived = in neither (check by hand). Only paragraphs whose src comment names a results .md/.json file.", ""]
    used = set()
    for line, files, para in blocks:
        if not files:
            continue
        used |= set(files)
        o = set().union(*[numset(read(os.path.join(OLD, f))) for f in files])
        n = set().union(*[numset(read(os.path.join(ROOT, "results", f))) for f in files])
        st = {}
        for x in dict.fromkeys(nums(para)):
            if len(x.lstrip("-").replace(".", "")) < 2 and "." not in x:
                continue            # single digits: section numbers, counts too ambiguous to match
            st[x] = "same" if (x in o and x in n) else "CHANGED" if x in o else "new-only" if x in n else "derived"
        ch = [x for x, s in st.items() if s == "CHANGED"]
        L += [f"## main.tex line {line} ({', '.join(files)})", "",
              f"CHANGED: {', '.join(ch) if ch else 'none'}", "",
              "; ".join(f"{x} {s}" for x, s in st.items()) or "no numbers", ""]
    L += ["# Changed lines per results file (old -> new)", ""]
    for f in sorted(used):
        a, b = read(os.path.join(OLD, f)), read(os.path.join(ROOT, "results", f))
        if a is None or b is None:
            L += [f"## {f}: missing ({'old' if a is None else 'new'})", ""]
            continue
        d = [x for x in difflib.unified_diff(a.splitlines(), b.splitlines(), lineterm="", n=0)
             if x[:1] in "+-" and not x.startswith(("+++", "---"))]
        L += [f"## {f}: {sum(1 for x in d if x.startswith('-'))} lines changed", "", "```"] + d + ["```", ""]
    open(os.path.join(ROOT, "results/RAMPRAW_DIFF_AUTO.md"), "w").write("\n".join(L) + "\n")
    print(len(blocks), "src blocks;", len(used), "files")


if __name__ == "__main__":
    main()
