# H · Grouped control for ordinary fingers

Run from training with MuJoCo 4.2.0, NumPy and an OpenGL context (Windows GLFW tested).

```
python -m openhand_rl.reduced18_group_bench replay.json --seed 20290900 --count 20
python -m pytest -q tests/test_reduced18.py tests/test_reduced18_digit.py tests/test_reduced18_reach.py tests/test_reduced18_visual.py tests/test_reduced18_groups.py
```

Use a fresh filename. All four fingers share a B3–G4 weighted keyboard, one
360×120 RGB camera, calibrated C4/D4/E4/F4 columns and a clock. Each uses the
same index geometry with its own two counterwound motors, gap and pad colour.
23.5 mm fixed base pitch. Collision masks allow key contact and interdigit
contact. Force, contacts, key depth, encoder and tension data stay outside
the controller. Zero joint force sensors. No learning from hidden state.

| Layer | Input and decision | Output |
|---|---|---|
| Task | Fixed keyboard mapping, one or two keys per beat | Finger assignments with deadlines |
| Hand | 50 Hz RGB, delayed 20 ms, marker spacing and alignment | Per-finger errors and permitted phases |
| Finger | 1 kHz timed stroke and visual spread correction | Two requested currents |
| Motor | Validate complete group and clamp to ±0.75 A | M1–8 only |

M1–8 own index, middle, ring, little in flex/spread pairs. M9–11 thumb,
M12–14 shoulder, M15 elbow, M16 forearm, M17–18 wrist are reserved and
absent from this bench. All commands use the existing electrical plant.
Lost markers, stale images or spacing under 29 px latch zero requested
current. A marker within 14 px of target 130–160 ms before onset authorizes
that digit's timed stroke. Authorization is per digit. A missed permission
can produce a partial pair, counted as failure. This is a simulation guard,
not a guarantee of safe physical stopping.

## Outcomes

All reports in artifacts/reduced18/groups-*.json. Pilot preserves the pre-run XML
name failure. Development seeds 20290800–801 scored 0/2 with one unready
finger per run. First beat moved from 300 to 360 ms. No other policy change.
Development 20290810–813 passed 4/4. Frozen test 20290900–919 passed 20/20,
10 shuffled single-strike runs and 10 shuffled paired runs. Permutation seed
is fixture seed + 10000. 80 strikes and 80 releases, 151.5–166 ms holds,
11 ms maximum event error, 3.5 ms maximum paired onset separation, peak
2.028 N per key, no sampled slack. Policy is deterministic with no weights.
LF-normalized SHA-256 of reduced18_groups.py is
9b819f550eda6035cd7c1f7bc78bdcc95c03ca7d75f75b5036f6887326267551.
The earlier failed policy is recoverable by restoring the 0.3 s first beat.
Each report includes source hashes.

The 350 ms interval is between scheduled beats on four fixed keys. Require
each matching press and release within 20 ms and hold 160 ±20 ms, per-key
force ≤4 N, no wrong, nonpad or interdigit contact, no spool overtravel,
no simulator warnings, complete release. Same fixture randomization as
the visual index except independent gaps and shared shift, weight and stiffness.
This is a small feasibility test. It does not exercise thumb-under, variable
finger anatomy, wrist travel, repeated strokes on one key, hardware sensing
or the strict scale. Next test heterogeneous fingers and hand repositioning.
