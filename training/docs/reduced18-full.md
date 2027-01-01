# H · Fixed shoulder, five digits and 18 rotors

Run from training with Python 3.12, MuJoCo 4.2.0, NumPy and GLFW. Use a
fresh directory for every matrix. For headless replay use an appropriate
MuJoCo OpenGL backend. The measurement camera always runs, independent of
any optional viewer. No monitor or remote service is involved.

```
python -m openhand_rl.reduced18_matrix replay --workers 3 --seed 20292600 --count 8
python -m openhand_rl.reduced18_cross one.json cross --seed 20292607
python -m pytest -q tests/test_reduced18_full.py
```

## Assembly

A single MuJoCo tree with the 95% ideally supported arm from the attached
thumb bench, a rigid adapter, four identical index geometries and the linked
thumb. Wrist and hand mass uses the surrogate hand plus digit masses. Motor
order M1–18 follows reduced18.MOTORS. All actuators are rotor motors and
joint loading is passive, including two thumb linkage equalities. No carriage,
pose inputs, direct key loads or active joint torques. Each motor owns two
opposing unilateral spring routes. Fixed arm spring biases offset added weight.
The ordinary digit bases are 14 mm above the thumb plane at 23.5 mm pitch.
This layout provides space to tuck the thumb. The adapter is a rigid frame,
not a collision mesh. Finger, key and arm geometry collide across groups.
Adjacent connected segments and same-digit internal collisions are excluded.

High assumed preloads need bench checks. Ordinary flexion 4.8 N, spread
1.5 N, thumb 3/3/4.5 N. Shoulder yaw and wrist deviation each use 5 N.
Check packaging, fatigue, friction, realistic finger proportions and support
under variable weight. No durability, thermal endurance or hardware claim.

## Measurement and control

D10–12 apply. A 320×160 camera at 50 Hz delivers images one frame late.
Look-at (25,22,50) mm, distance 300 mm, azimuth 90°, elevation −48°,
vertical field of view 26°. Fixed horizontal target columns are relative
to the centre at the key plane. Track green index, red middle, blue ring,
magenta little and cyan thumb by pigment rather than lateral order. No
geometry IDs, key depth, encoders, force, tension or external viewer frames
reach the controller. The clock, planned targets and prior commands are known.
The reports preserve receive time and each sighting's capture time in ms.

An atomic five-marker update rejects missing/duplicate identities, mixed or
non-increasing captures, age outside 0–80 ms and centres less than nine pixels
apart. Startup waits at most 80 ms, receipt timeout 30 ms. Abort latches the
last lateral commands, ramps to lift and drops strike support over 45 ms.
The three stress cases perturb a real detection batch at 2100 ms before F4.
They test association failures at the measurement interface, not physical
occlusions or camera reliability. Aborts must fail musical acceptance.

Planner assigns middle E4, thumb F4, index G4 at 550, 2550 and 4550 ms.
Two seconds per beat is a slow feasibility setting. Motor groups coordinate
arm yaw, wrist counter-deviation, timed pitch support, finger spread and thumb
opposition. Timed strokes require visual readiness. Lateral error drives
spread or opposition correction. Vertical motion has no visual servo yet.

## Evaluation

Weighted A3–B4 keyboard, randomized 46–54 g downweight, ±1 mm base offset,
4–5 mm nominal thumb gap, 1300–1500 N/m cable stiffness. Require exactly
one on/off pair per requested key, events ±20 ms, 160 ±20 ms hold,
4 N total normal force cap, no unplanned, wrong-digit, nonpad, interdigit
or post-release recontact, no sampled slack or travel violation, 0.005 rad
joint tolerance, rearm and release. During the crossing the thumb must pass
from left to right below the index, with at least 8 mm vertical clearance
to both the index pad and distal link centre and less than 18 mm longitudinal
offset from that centre. Geometry is evaluator-only. Sustained additionally
requires one continuous contact interval per note, inclusive 0.5 ms steps.
No inference of continuous contact from a held key.

Artifacts under artifacts/reduced18 retain normalized source hashes and manual
parameters. full-home1 exposed joint stop penetration, home2 corrected it.
full-m*, full-t*, full-i* preserve passive preload, reach and clearance failures
on 20292000–002. full-cross1 (20292003) had index-middle collision despite
three correct events. full-cross2 (20292004) added coordinated spread and
passed the sequence with contact gaps. Later scoring checks the distal link
as well. full-v1 contains initial records and partial writes when a NumPy
boolean could not be serialized. full-replay reruns the same seeds with the
output conversion corrected. Only complete records count.

At revision 53268b2 with the initial full-replay settings (seeds 20292100–112), home passed and
two of three isolated presses passed. E4 held 135.5 ms. All three association
faults aborted at 2.1 s after E4 with no F4 or G4. Fresh crossings 20292107–112
passed 6/6 for events and physical gates, 0/6 sustained. Next tune the current
profile to soften bottom impact and retest on new seeds.

## Larger ordinary pads · experimental contact sensitivity

Reproduce this section at 0c66c24. Manual middle-finger development reused 20292200–20292202. full-s1..3 varied
the ramp and support current. s4 increased arm damping, s5–6 increased finger
damping, s7 added a late current pulse. None reliably removed gaps. s8 used
softer 5 mm pads and failed nonpad contact. s9–10 increased radius to 6.5 mm
and used a 7 ms contact time constant. s11 used 9 ms. The arm and hinge damping
and pulse shape reverted to the original configuration for the pad tests.

```
python -m openhand_rl.reduced18_matrix pads --seed 20292300 --count 4 --workers 3 --params .47 .13 .064
```

full-pad records 20292300–310. The same gates yielded home and 3/3 isolated
passes, three intended association aborts, 4/4 ordered crossings and 3/4
sustained. Worst timing error 10 ms. Peak simulated pad penetration reached
4.32 mm in these four trials, a substantial fraction of a 6.5 mm radius.
This is solver overlap, not a measured compression curve. Treat these results
as contact sensitivity only. Prefer less penetration before claiming a design.

## Passive pad backing

At b3091b1 each tip has a passive slide along local Z, nominal 3 mm
stroke, 800 N/m spring and 3 N s/m damping. No motor or feedback channel
was added. Pad contact priority 1, solref 0.003 1, solimp 0.55 0.70 0.001.
Reject solver penetration above 1 mm or backing movement above 3.1 mm.
A small advance current begins up to 190 ms before an ordinary strike after
visual permission. full-p1..8 preserve the development screens on seeds
20292400–404, including early excessive penetration and contact gaps.

Run python -m openhand_rl.reduced18_matrix cushion --seed 20292500 --count 8 --workers 3
with .55 .127 .06. full-cushion retained 3/3 isolated passes and three
correctly aborted performances. All eight crossings failed because the thumb
touched F4 again after G4, 4.882–4.920 s at contact start or end. Two missed
timing. No additional key event. Peak numerical penetration under 0.78 mm.
Next maintain thumb clearance through recovery and test a longer end window.

## Current recovery policy · full-hold

The commands at the top reproduce this revision. The index group retains
an extra −0.045 A of thumb lift from the final stroke to the end. Ordinary
stroke lead changed from 127 to 132 ms. Observe through 700 ms after the last
scheduled onset, 300 ms longer than the preceding trials. Policy SHA-256
849b0598a85840e88d73afe843f0e37ce2c5ddbe50da4e6456e553cab49a0dc0
(LF normalized). Deterministic, no hidden-state training or weight files.

Full-hold seeds 20292600–614 are separate from development. Home passed.
Isolated E4, F4, G4 3/3, all sustained. All three invalid batches at 2.1 s
latched abort, only E4 registered.
All three count as musical failures. Fresh 20292607–614 crossings 8/8
for event and physical gates, 8/8 for uninterrupted contact. 24 on/off
pairs. Holds 151–176 ms, peak event error 13 ms, peak force 1.535 N or
less, peak slide displacement 1.238 mm, solver overlap under 0.8 mm.
Thumb pad centre passed about 14.7 mm below the distal index link centre.
Peak 0.6955 A, 0.04173 Nm, 31.05 rad/s, 3.88 V. Tendon range 0.28–9.18 N.
All at 2 s per beat. No instability or sampled slack in these eight runs.

This is a three-note controlled simulation with opaque coloured markers,
fixed clock, idealized mechanics and limited fixture variation. A 5 mm thumb
pad and 6.5 mm ordinary pads use uncalibrated compliance. Marker pigment
recognition cannot establish real-world identity robustness. No evidence yet
for full-octave acceptance, fast playing, varying camera placement, physical
joint force sensors or real motor safety. Next reproduce independently,
then vary support and measure pad force/displacement before extrapolating.
