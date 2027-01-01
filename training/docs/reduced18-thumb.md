# H · M9–11 camera thumb

From training with GLFW and MuJoCo 4.2.0 use a fresh output filename.

```
python -m openhand_rl.reduced18_thumb_bench thumb.json --seed 20291300 --count 20 --policy .35 .64 .28 .44 --stress
python -m openhand_rl.reduced18_thumb_bench loss.json --seed 20291400 --count 6 --policy .35 .64 .28 .44 --loss
python -m pytest -q tests/test_reduced18_thumb.py
```

D10 applies. Three direct rotor currents, one differential pair each.
Existing passive pronation and IP linkages, 3/3/4.5 N fixed preload, 5 mm
painted pad, narrower 3 mm bones and redistributed distal mass. A fixed
200×120 camera looks at C4. Only delayed green pixel positions and clock
reach control. Visual opposition corrects the 9–14 mm signed lateral offset.
Flexion and abduction follow timed currents only after visual readiness.
Initial lift and abort use −0.012/−0.145 A, separately tuned for thumb.
A post-release clearance pulse reduces bounce. No joint sensors.

See artifacts/reduced18/thumb-{pilot1..3,dev1..5,test,loss}.json with normalized
hashes, policies, hidden fixture draws, outcomes and failures. Manual tuning
used seeds 20291100–108 and disjoint batches from 20291200–233 and 240–243.
Early pilots missed timing, readiness and prestrike contact. Dev5 added
post-release recontact rejection after inspecting contact intervals.
C4 target 380/540 ms ±20 ms, hold 160 ±20 ms, peak ≤4 N, no slack,
wrong or nonpad contact, unplanned contact outside the stroke window,
overtravel, physics warnings or missing release. Contact intervals are
inclusive half-millisecond step indices. No full scale or hardware claim.

Frozen 20291300–319, 50 Hz camera, delivery delays 20/40/60/80 ms cycled,
5/5 at each delay. Hold 149–157.5 ms, peak 2.682 N. Startup waits ≤80 ms
under lift. Receipt age over 30 ms latches abort with last opposition.
20291400–405 stopped arrivals at 160/440 ms, all six failed as required.
One mid-hold abort had slack. Test a slew-limited abort before reuse.
The terminal abort is bounded by trial duration. No general safety claim.

## H · Attached thumb and seven-axis arm

```
python -m openhand_rl.reduced18_thumb_arm recovery.json --seed 20291700 --count 8 --policy .35 .64 .28 .44 --fixed --loss
python -m openhand_rl.reduced18_thumb_arm combined.json --seed 20291800 --count 20 --policy .35 .64 1.663 1.84 --stress
python -m pytest -q tests/test_reduced18_thumb_arm.py
```

The isolated Recovery controller ramps to lift over 45 ms after a stale
frame while retaining opposition. All eight dropout tests failed performance
as required. No slack in those runs. This check does not cover dropout on
the attached arm. See thumb-recovery.json.

M9–18 share one dynamic tree with fixed shoulder, no carriage and a horizontal
adapter on the 300 g hand surrogate. Two-link geometry, ideal 95% arm gravity
compensation and high passive return stiffness are uncalibrated. Axis stiffness
in Nm/rad is 2/65/8/42/3/7/0.55 with fixed spring bias in Nm of
0/0.25/0/0.141/0/0.035/0. Check packaging, passive support and real motor
authority. The thumb carries full gravity. Only key collisions are enabled.
M1–8 absent. No self-collision or anatomical thumb-under qualification.

The single task requests one 23.5 mm lateral wrist displacement and a C4
strike at 1780 ms, release at 1940 ms. The coordinator schedules shoulder
yaw and wrist deviation as timed current ramps. At 1.36 s the green pad
image sets the opposition target. A 360×120 camera with the same calibration
guides opposition and gates the local stroke. Timed pitch, elbow and wrist
current pulses oppose expected key load. No feedback from actual contact,
arm state or wrist error. Arm rotation about the measured forward axis is
not scored. Direct commands remain bounded currents. No learned weights.

Artifacts thumb-arm1..5 retain pretrial XML error, first two 20291600–601
under endpoint-only checks, 0/2 on 20291610–611 with continuous wrist gates
(5.8 mm error), 3/4 with feedforward support on 20291620–623 (one late
press), 4/4 with earlier stroke 20291630–633. The frozen thumb-arm-test.json
records normalized source hashes and all seeds 20291800–819. Independent
fixtures, same randomized ranges and constant ideal support. 20/20 passed
with 5 at each delay. Hold 149.5–170 ms, worst event error 14.5 ms, peak
2.489 N, 0.64 A, 0.0384 Nm, branch tension 0.464–8.726 N. Wrist displacement
error ≤4.576 mm and forward-axis error ≤1.414 degrees from 1.5 s through
2.18 s (limits 5 mm and 5 degrees). Passive joint limit tolerance 0.005 rad.
16/20 had one-step (0.5 ms) contact interruptions before key release.
No duplicate key events or post-release recontact. Continuous pad contact
was not a pass requirement. Next check time-step sensitivity, robustness to
support errors and real marker occlusion before extending to five digits.
