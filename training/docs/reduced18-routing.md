# M17 spatial tendon routing study

Use the balanced polymer arm, original tendon rate and preload, 18 motors
and thumb14 policy. Only M17 is converted to spatial tendons. No hidden
pose servo or tension commands. This is a local routing experiment. No
release of hardware drawings or complete cable harness is justified.

## Mechanical inventory

Nominal signed pull path equals +5 mm/rad times motor angle minus each
output radius times its joint angle. Return signs reverse. The compiled
inventory is in route-sheave.json under the ideal entry. The equivalent
radii are moment arms. They do not specify the guide pulley diameters.

| Motors | Nominal output arms in mm |
|---|---|
| 1, 3, 5, 7 | coupled flexion 15 / 7.5 / 3 |
| 2, 4, 6, 8 | spread 7 |
| 9, 10, 11 | opposition 8, coupled flexion 7.4 / 4, abduction 7 |
| 12, 13, 14 | shoulder yaw 42, pitch 25, roll 15 |
| 15, 16 | elbow 25, forearm roll 12 |
| 17, 18 | wrist pitch 12, deviation 12 |

A 42 mm yaw arm needs an external sector or linkage outside the 36 mm
tube. A 15 mm finger arm cannot be implemented by a concentric drum
inside the 6 mm collision capsule. The 3 mm distal arm needs a line bend
fatigue check. No verified load or bend rating for the proposed nylon.

## Experiment

A real MuJoCo spatial branch runs from an opposing 5 mm crank pin to a
fixed guide 60 mm away, through a shoulder yaw-axis eye, internal arm
guides and elbow, to a wrist attachment at ±12 mm. Its final neutral
span is 45 mm. Two branches on one rotor generate all torques from cable
extension and geometry. Set the two rest lengths independently at neutral
for 2.5 N each. The crank approximates a counterwound spool locally.
It cannot rotate through the original ±5 rad travel without losing leverage.
Mounting follows the fixture neutral pose when assembling the XML.
Controller input remains only time, calibration and observed semantic
features. There is no live pose-based correction.

Compare the original fixed transmission, point guides on the elbow
axis (0), guides offset ±10 mm (10), a 6 mm pitch-radius frictionless
cylinder per branch at ±3 mm along the elbow axis (sheave), and the
same with a fixed +0.030 Nm elbow spring bias (trim). The ideal cylinders
produce physical wrapping forces in the tendon solver. They are massless
routing surfaces within the existing elbow collision envelope, hidden
from cameras. Their bearings, cable thickness, optical occlusion, guide
friction, axial migration and collisions of the lines with solids are
unmodeled. Point guides are mathematical bends. Detailed shaft passages,
rounded guides and the other 17 channels remain outstanding.

The isolated test holds all other currents at startup and gives M17 two
opposite 55 mA pulses. No joints locked. Five variants had no contact,
clipping or slack. The wrist moved only about 0.0043 rad peak to peak.
Offline one-axis sweeps separately measure geometric leverage, without
asserting that motors could reach all poses. At ±0.5 rad wrist pitch the
12 mm nominal leverage falls to about 10.31–10.69 mm. At +0.5 rad elbow
the offset guides change lengths by +2.57 and +0.26 mm. The axis eyes
have zero pure elbow coupling. The two finite sheaves add +3 mm each.
At -0.5 rad both lose 3 mm, exceeding the roughly 1.8 mm initial stretch.
One differential motor cannot remove this common motion. Neutral bias
cancels the initial torque only. Wider motion needs a common take-up or
a different route such as a paired housing with measured friction.

## Full 900 ms C4–C5 scales

Five routes × three matched fixtures sustained 15/15. These share seeds
within each fixture. This narrow task moved the elbow by at most 0.0073
rad on trim. Its maximum absolute departure from ideal branch excursion
was 0.057 mm. Across trim runs the branches carried 1.237–3.818 N
(rounded outward), peak path speed below 35.24 mm/s and rotor speed
at most 6.95 rad/s. Peak current 0.15 A leaves 0.525 A and 0.0315 Nm
under the existing 0.675 A cap. Modeled voltage reserve exceeded 10.92 V.
No credible continuous operating margin follows without loaded tests.

Six timed identity losses each on ideal, axis eyes and trim gave 4/6
clean per design. The 540 ms C4 loss caused a later contact without
firing and 3180 ms during F4 caused collision. All 18 were musical
failures. The hypothesis that changing M17 alone solves aborts is rejected.

## Wrist transit risk for the hand

Offline only, use the measured 10 ms trace of the trim reference. Two
points on opposite sides of the wrist, each 25 mm from its pivot and
offset laterally by -6, 0 or +6 mm, model an unrestrained straight
pass-through. Over 755 samples the respective changes were -0.228 to
+0.943, -0.249 to 0 and -1.440 to +0.210 mm. At 1300 N/m, 1.44 mm
shortening removes up to 1.87 N of tension, enough to unload a 1.5 N
spread branch. These are hypothetical paths, not additional forces in
the trial. For M17 the closest sampled opposed straight spans were
3.15 mm apart. This excludes wrapped spans, other lines and solid bodies.
Keep the hand harness unqualified pending multi-line clearance and
simultaneous motion tests.

## Reproduction from training

~~~powershell
python -m openhand_rl.route_bench bench.json 20310300
python -m openhand_rl.route_screen ref --seed 20310300 --paths ideal 0 10 sheave trim
python -m openhand_rl.route_screen hi --seed 20310301 --base stackHi --paths ideal 0 10 sheave trim
python -m openhand_rl.route_screen lo --seed 20310302 --base stackLo --paths ideal 0 10 sheave trim
python -m openhand_rl.route_screen loss --seed 20310300 --paths ideal 0 trim --loss 520 540 1400 1420 3180 3360
python -m openhand_rl.reduced_phase_report loss
python -m openhand_rl.route_transit ref/trim-None.json transit.json
~~~

See artifacts/reduced18/route-*. Initial three-path pilot archived
separately. Route-specific source is pinned by Git. The inherited per-run
hash list covers reduced18 and semantic modules. Trace limits use every
0.5 ms step. The saved trajectory is decimated to 10 ms. 141 tests passed,
including finite differences of both paths on eight axes.
