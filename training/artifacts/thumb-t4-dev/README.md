T4 development: static reach screening plus adaptive servo settle on actual
25-axis hand passed exploratory single thumb black/white, 5 white keys at
+0.25rad (prior T0 unreachable), and black thumb-index pair. Spatial
preparation 1.20–1.25s in these examples vs old 2.022s. Mixed pair white
thumb at shortened reach was geometrically reachable with no collision,
but original T1 learned controller stalled near 6.20mm reference depth
and missed both events. Physical teacher succeeded on same task with both
events, no unintended contact, 14–15ms skew. Preserve T1; separately
adapt its learned controller using real mobile/short/mixed geometry
teacher demonstrations. No threshold or collision relaxation.

First T4 teacher seed20270136 77/80 full, actual attempted 824/824
events; three black-thumb/white-index mixed groups had no feasible palm
pose and were not attempted (420 requested vs412 physically attempted).
Refine mixed contact locations (white .045m, black .069m), search small
palm offsets while maintaining requested yaw, and add known 10ms black
key cue preview to synchronize differing physical lever actions.
All input event timestamps and collision/force thresholds unchanged.
