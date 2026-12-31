# P4 wrist and cross-key actual physics: passed nominal held-out gate

Shared mobile palm has physical xyz slide and yaw actuators, each of five
parallel digits has actual splay (MCP ab/adduction) + three flex actuators.
24 total driven axes; 32-key keyboard range 48–79; five fingertips have
independent transferred P1 trained depth policies (policy SHA
37eeb2b86cbde1fbef8826588a5af9ceddf7987348a15614a90a96272999a863).
Palm translation/yaw, clearance-first waypoint and finger assignment are
analytical planners, not learned wrist neural policies. Actual measured
palm transform, 3D splay+flex IK, capped position servo and collision force.
Simplified equal-length digits, not a complete opposed-thumb human hand.
Mixed color target contact points use actual lever geometry. No direct
key force or key position override. Static 4N per-key simulated cap only.

Initial dev source6545185 11/16 episodes despite all 168 events, due
unintended contact and inter-finger collisions. Retained evidence in
piano-p4-dev. No relaxation: stronger palm servo (2400N/m), reach adapted
to key/splay geometry, park fingers raised, lift first then preposition at
clearance before lowering. Actual loaded pose gate <=2.5mm and yaw <=1.5°.
Final implementation f2c2bf9c20b0c285055069e2fdf1397154e771e2;
fresh development seed20270117, 16/16, 84 presses. Independent untouched
seed20270116 100/100 complete episodes, 225 goal groups, all 525 presses
and 525 releases (1050/1050 events), 350 white and 175 black contacts,
all 32 keys and 5 digit IDs exercised. Single cross-key transitions,
five-white-key simultaneous, black pairs, mixed black/white pairs each
25/25 episodes. Zero wrong/nonpad/finger collision, no force breach,
all rearmed. Max per-key 1.800N; sum at one timestep 5.988N.
Actual loaded wrist angles -18.325° to +18.167°, minimum absolute 9.127°;
measured palm onset span 474.108mm lateral, 79.598mm longitudinal.
Max loaded pose error1.443mm and yaw0.116°, max 5-finger white skew3ms,
black pair1ms, mixed pair13ms; all 150 simultaneous groups <=20ms.
5ms controller clock phase coverage [50,45,32,56,42].
Median/p95 press after spatial readiness110/120ms; release52/57ms.
Spatial preparation median2.022s, P95 2.024s per group. This is
clearance-first slow repositioning, not performance-speed wide-key music,
and latency after readiness is not total end-to-end. Future acceleration
should improve adaptive motion planning (without hiding failures).
P5 next: >5 contiguous simulated minutes on randomized unseen key/force
loads and cues. Full actual event counts/long-run, no resets within run.
