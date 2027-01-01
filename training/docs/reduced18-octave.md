# H · Full 18-motor octave on weighted keys

Run from training with Python 3.12, NumPy, MuJoCo 4.2.0, GLFW and a working GL
context. Use new output names. Original 71fa373 entry points are unchanged.
The first four commands illustrate separate stage and full scale runs.

```
python -m openhand_rl.reduced18_octave start.json start --seed 20293000
python -m openhand_rl.reduced18_octave finish.json finish --seed 20293002
python -m openhand_rl.reduced18_octave cross.json cross --seed 20293003
python -m openhand_rl.reduced18_octave scale.json scale --seed 20293004
python -m openhand_rl.reduced18_octave_matrix octave --seed 20293200 --count 8 --workers 3
python -m openhand_rl.octave_report octave octave.html
python -m pytest -q tests/test_reduced18_octave.py
```

## Changes from the three-note benchmark

Extend the physical keyboard symmetrically to G3–C5 so E4 stays centred.
The independent camera and all 18 rotors, passive routes and compliant pads
use the [existing model](reduced18-full.md). The 2 s clock starts at 550 ms.
The fixed task is C4 D4 E4 F4 G4 A4 B4 C5 with fingers 1 2 3 1 2 3 4 5.
One stroke requires a new permission even if that finger has played before.
The hand coordinates a finger fan for the upper notes, holds the thumb
clear after crossover, and winds down each visual correction independently.
Column targets are fixed calibration assumptions. Only captured marker
positions and the clock enter the policy. No force sensors are enabled.
Spread and thumb opposition use pixel error. Flexion, arm repositioning
and wrist load support are timed currents. Development policy at e155271, LF-normalized SHA-256
c1381a3ee51d612460987313e54517c7920e8fcd86a0c3d8e45b3e8bcc2b26d0.
No weight file. All source hashes are stored in each report.

## Scoring and telemetry

No gate changes. Sequence pass requires 16 ordered threshold crossings,
correct fingertip and key, no extras, 20 ms onset and release tolerances,
160 ±20 ms hold, complete rearm, force ≤4 N, no collisions, nonpad contact,
slack, drive, joint, pad or solver faults. Thumb must actually cross below
index between E4 and F4. Sustained additionally requires one continuous
contact interval per requested strike. Score the two results separately.
An abort is a failed musical trial. Overlap, reversed frame order and mixed
capture times are injected at 6.10 s into measured detections before F4.

Each trial records contacts as inclusive half-ms step intervals, actual key
events in seconds and the camera batch log (receipt ms and per-marker
capture ms, u, v). The evaluator records arm rows every 20 ms, containing
time in ms, wrist displacement XYZ in mm, then shoulder yaw/pitch/roll,
elbow, forearm roll, wrist pitch and deviation in radians. min_gap contains
minimum sampled surface clearance in mm, time in ms and geom names across
all pairs of different digits, pads and bones. It is not a continuous lower
bound. Collision and force checks run every 0.5 ms. The separate crossing
record measures relative pad and distal-link centres at the lateral sign
change. No evaluator trace feeds control.

## Development records in artifacts/reduced18

- oct-a 20293000 passed C4–D4. oct-b 20293001 struck the final three notes
  but the resting thumb brushed F4. The later pose now holds more thumb lift.
- oct-b2 20293002 missed timing at B4 and C5. oct-c 20293003 had a thumb
  bone touch E4. Reduced lead on the upper three keys by 6 ms and increased
  opposition excursion for F4. oct-b3 and oct-c2 passed on the same fixtures.
- oct-d 20293004 was the first complete development pass, including sustained
  contact. Use fresh trials to assess generalization. These are uncalibrated
  simulation hypotheses, with constant 95% ideal arm gravity support, identical
  ordinary finger links, simulated coloured markers and fixed 20 ms image delay.

## Frozen 2 s results

The original octave-v1 matrix (e155271, 20293100–110) passed 6/8 scales.
At 53.5 and 52.6 g C4 was 28.5 and 21.5 ms late. Original musical failures
are retained. Only the opening thumb current ramp and its timed arm support
now start 14 ms earlier. The beat and acceptance criteria did not change.
oct-early1 and oct-early2 show isolated C4 retests on 20293101 and 20293106.

Final policy SHA-256 c2ca1091f1347e70840ac91d5e9349829bf24c934ad30e94fcefb62c45745ba0.
Use the commands above and compare with artifacts/reduced18/octave-v2.
Seeds 20293200–207 were fresh. 8/8 full passes and 8/8 uninterrupted,
64 physical simulated on/off pairs. Holds 145.5–176.5 ms, worst absolute
event error 19 ms. Peak 1.641 N or less, peak backing travel 1.222 mm,
maximum numerical penetration 0.804 mm, no sampled slack. Across those
scales the smallest 50 Hz interdigit surface sample was 2.329 mm and
maximum lateral wrist displacement was 64.011 mm. The extra three camera
fault trials 20293208–210 registered only C4/D4/E4 and failed intentionally
at 6.1 s. No F4 or later strike after abort. No accelerated trial.

Recheck on independent machines and a wider range of support and camera
conditions. The 19 ms event leaves only 1 ms margin. Eight trials do not
establish reliability at the long-term target of 100 independent scales.
The HTML reads only recorded traces. It cannot operate the model or monitor.
