# First frozen T5 protocol: seed 20270140 (development), 20270141–43 (held-out)
Source commit 56f3343. Retain raw results from all independent runs, including failed outcomes.
- 20270141: dynamic thumb flex limits reached in five-key group 29. Physical reach failure, not a pass.
- 20270142: completed all 399 presses and 798 events; strict numerical sync gate rejected a computed 20.000000000095497 ms due to floating-point timestamp arithmetic (physics tick spacing 1 ms). Original result retained.
- 20270143: independently run on Windows desktop, all 367 presses and 734 events, 334.421 simulated seconds, full gate passed.
Any geometry change requires fresh frozen independent validation seeds and unchanged physical criteria.
