import sys, numpy as np
sys.path.insert(0, sys.argv[1]); from load import load
for f in sys.argv[2:]:
    d = load(f)
    print(f, type(d), list(d.keys())[:3] if isinstance(d, dict) else "")
    def walk(x, depth=0):
        if isinstance(x, dict):
            for k in list(x)[:3]: print("  " * depth, repr(k), type(x[k]).__name__); walk(x[k], depth + 1)
    walk(d)
    break
