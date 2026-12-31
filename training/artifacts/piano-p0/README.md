# P0 weighted-key contact controller, 2026-12-31

Frozen implementation de6d2f59779d335a954add2eb8783cb962a51f25. Deterministic
10ms velocity-feedback controller (2 N·s/m) with actual normal-force soft
guard, on unchanged 1ms physics and original 250ms event scorer, 4N cap.
This is a fixed independent vertical-probe teacher, not learned and not
anthropomorphic/hardware control. No full acoustic hammer model.

| metric | old 24-fixture baseline | new same 24 fixtures | independent 200 episodes |
|--|--:|--:|--:|
| pass | 22/24 | 24/24 | 200/200 |
| expected/matched events | 66/66 | 66/66 | 2000/2000 |
| max contact N | 4.208 | 2.208 | 2.391 |
| force-cap breach samples | 2 | 0 | 0 |
| median press latency ms | 133 | 93 | 89.346 |
| P95 press latency ms | 158.4 | 100.2 | 100.360 |
| median release latency ms | 138 | 66 | 66.931 |
| P95 release latency ms | 165.8 | 70.4 | 71.520 |
| rearmed | yes | yes | yes |

1000 nominal randomized presses and 1000 releases (seed20270106, 200
separate episodes, five presses each), all exactly matched; no wrong key,
wrong probe contact, extra event, missed event, or force breach. Nominal
50g/25g key weight, load .72-.81N, order/hold/gap/phase randomized. Zero
failures is observed performance on this fixed suite, not proof of real
hand generalization or unlimited reliability. No force threshold relaxed.
The next gate is actual jointed anthropomorphic fixed-wrist finger geometry,
then learned single-finger press/release with three separable key-velocity
targets.
