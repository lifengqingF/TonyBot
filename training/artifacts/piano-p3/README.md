# P3 fixed-palm five articulated digits: passed held-out gate

Parallel three-phalange finger arrangement, shared fixed palm, 15 controlled
hinges. Individual learned P1 depth policy reused as-is (same policy SHA
37eeb2b86cbde1fbef8826588a5af9ceddf7987348a15614a90a96272999a863)
with analytic IK/position servos and deterministic abstract cue scheduler.
This is NOT an anatomically opposed thumb or full human hand. All five
assigned neighboring white keys, cross-digit collision masks enabled.
1ms physics, 5ms learned depth control, 4N per-key simulated force cap.

Source 8ae65deb6f3baa8a43513107a51b66da7670259e. Dev seed20270113
24/24 episodes,660 presses. Independent held-out seed20270114 100/100
full episodes, 2,750 presses and 2,750 releases, 5,500/5,500 events.
Each of 4 modes 25/25: random single250 presses, random mixed750
(1–5 simultaneously), five-repeat1000 (five simultaneous per group,
4 groups/sec = 20 individual events/sec in bursts, NOT 20 successive
notes per second), variable speed750. All 2,750 actual key-down velocity
values in the corresponding frozen P1 bands. Zero missing/extra, wrong
or nonpad contacts, inter-finger collisions, force-cap breaches; all rearm.
Max per-key contact 1.67979N; sum of simultaneous key contact forces at
one timestamp peaked at 8.16117N (not same metric as per-key cap).
Maximum simultaneous onset skew2ms; max interval error5.5473ms;
minimum preceding same-key release threshold gap before next cue28.255ms.
Overall on p50/p95 85.018/189.771ms; off51.062/54.157ms. Absolute
per-digit simultaneous onset latency 76.33–199.07ms across varied
requested speeds; detailed per-digit stats in test.json. All 5 start-phase
bins of 5ms policy clock represented [202,196,155,227,170]; group sizes
one/two/three/four/five [350,100,100,100,300] over 950 groups. Key weights
and per-episode base offsets randomized from prior nominal ranges.
Replay actual four learned cases, six orthographic schematic views; no
camera images, acoustic output or real-device validation.

Next P4: add physical actuated palm translation and wrist yaw, and lateral
finger reach (e.g. MCP ab/adduction), with clearance-aware move/press
states, then black/white reach. Demonstrate contact at nonzero wrist
angle as well as shifting. Do not confuse a scripted wrist waypoint
with a trained wrist policy; separately train or report the distinction.
