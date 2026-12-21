"""One-at-a-time sensitivity of the fast-step voltage-limit throughput to Prada2013 transport parameters."""
import os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, ".."))
import sim_charge as S

def q_hit(tr):
    ts = 60.0 * tr["t"]; I = tr["I"]; V = tr["V"]
    q = np.concatenate([[0.0], np.cumsum(100.0 * np.clip(I[1:], 0, None) * np.diff(ts) / 3600.0)])
    h = np.flatnonzero((V >= 3.599) & (q < 80.0))
    return None if h.size == 0 else round(float(q[h[0]]), 1)

if __name__ == "__main__":
  POL = [(5.4, 40, 3.6), (6.0, 30, 3.6), (8.0, 15, 3.6), (4.8, 80, 4.8)]
  KEYS = ["Positive particle diffusivity [m2.s-1]", "Negative particle diffusivity [m2.s-1]",
          "Positive electrode conductivity [S.m-1]", "Electrolyte diffusivity [m2.s-1]"]
  for key, f in [(None, 1)] + [(k, f) for k in KEYS for f in (3, 10)]:
      S.SCALE.clear(); S._SIMS.clear()
      if key: S.SCALE[key] = f
      t0 = time.time()
      print(key, f, [q_hit(S.simulate(*p, noise=False)) for p in POL], f"{time.time() - t0:.0f}s", flush=True)
