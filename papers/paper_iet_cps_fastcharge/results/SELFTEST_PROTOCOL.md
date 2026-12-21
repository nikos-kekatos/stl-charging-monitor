# Causality self-test of ProtocolMonitor (experiments/selftest_protocol.py)

cells 2017-05-12/20, 2017-06-30/23, 2018-04-12/7; cycles 5, 50, 90; 20 random prefixes each
result: 180 prefixes, PASS (events of every prefix equal the full run's events up to the prefix end)

Run 1: 2026-11-14 20:12 (code before PAUSE_TRIG, the N-step generalisation and the HUST CV threshold): PASS.
Run 2: 2026-11-16, rerun on the current code (flags F2B_EXACT=1 DEADLINE_FIX=1 POSTLIMIT=1, PAUSE_TRIG=1 default)
for steelman round 2 audit M10; code files and mtimes: 2026-11-16 17:00 experiments/abstraction_causal.py;2026-11-16 16:53 experiments/declared_protocol.py;
console output: "protocol causality selftest: 180 prefixes, PASS".
