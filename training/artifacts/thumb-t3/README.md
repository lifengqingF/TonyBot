# T3 new-thumb fixed-palm coordination and adjacent undercrossing

Full 25-axis opposed-thumb hand; physical keys, separate learned T1 thumb
model SHA d1ce461f1fccb70eb455751a871252a57b1f7bff317e1144df0f0d5314c78199.
The four normal digit original P1 model is preserved; short-palm-reach
adaptation trained (initialised from P1) from 45/45 physical teacher
episodes, 100,000 observed/action samples, 70 epochs, MSE
.00237573→.000103917. Source a7cce707b77eada937b495d6e5e769df44ffd177,
normal-short-reach weight SHA
c76853f9400380249f234f47eda942b74de991ba796e160acb0f37fb330276b7.
Deeper actual normal-digit compliant travel, no threshold relaxation.
T1 thumb weights unchanged. Fixed hand pose per episode, analytic IK
and high-level cue scheduler; learned fingertip increments. Actual
adjacent index undercross path is geometric clearance planning, not a
separately learned crossover planner; known home-thumb cue uses 10ms
preview without changing event targets. No reaction-speed claim.

Initial development 28/30 with soft regressions, adapted fresh dev30/30.
First untouched test20270130 122/125 (97.6% full, all5700/5700 events);
3 crossover irregular timing failures (26-28ms vs 25ms interval cap),
no missed/extra/collision. Preserve report; not a pass. New 10ms home
preview tested independently on development seed20270133, 30/30.
Fresh untouched test seed20270134 125/125 full episodes, all 2850
presses+2850 releases, 5700/5700 events. Zero missed/extra,
wrong/nonpad/finger collisions, zero simulated force breaches, all
rearmed. Maximum per-key force1.516N, simultaneous aggregate6.795N.
Max synchronous skew17ms, max interval error17ms. All five phase bins
relative to 5ms tick covered [197,221,202,220,210]. Actual simultaneous
absolute cue latency range76.17–202.83ms across speed settings; overall
on p50/p95 86.35/192.79ms. Five-repeat four groups/s (20 individual
events/s simultaneous, not sequential). Max loaded palm displacement
1.873mm, no intentional palm/wrist motion.

Adjacent undercross25/25, home thumb presses then crosses beneath raised
index to its originally assigned white key and presses it, returns home
and restores normal digit. Actual thumb tip reaches index root plane
within3mm with minimum vertical index-tip separation60.623mm and no
inter-finger collision. The lateral crossing segment median0.45s.
This is adjacent-index undercross, not wide middle-finger crossing:
the latter collided in dev and remains outside validated scope.
Five actual six-view replay modes, source, policies and test reports.
