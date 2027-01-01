# H · Motor-only tempo curriculum

Separate from b1b0cfc and the 44-spool rig. The [octave](reduced18-octave.md)
bench remains frozen. From training use unique output directories, Python
3.12, MuJoCo 4.2.0, NumPy and a working GL backend. Examples for the initial
version of this experiment follow.

```
python -m openhand_rl.reduced18_tempo first scale --beat 1800 --seed 20296000 --count 8
python -m openhand_rl.reduced18_tempo loss loss --beat 1800 --seed 20296100 --count 8
python -m pytest -q tests/test_reduced18_tempo.py
```

The task planner retimes the 550 ms first onset and fixed beat schedule
by changing inter-onset interval only. Positioning ramps scale with beat.
The 160 ±20 ms hold, ±20 ms event gates, true thumb-under, all contact and
actuation checks remain. Only 8/8 fresh complete sustained scales qualify
the next stage in this pilot. A missed beat or any pad gap invalidates that
qualification. No inference of 100-trial reliability.

Each JSON includes source hashes, independent fixture seed, schedule, actual
events, contact intervals, arm and image logs, motor peaks and reserves.
The release audit checks both new and continued contacts after every actual
key-off even if sequence matching fails. Loss trials omit new packets around
F4 in the E4–F4–G4 segment at offsets −30,10,50,90,110,130,150,170 ms,
quantized to the next scheduled image. Monitor age from the last receipt.
All aborts fail musical acceptance regardless of physical outcome.

Initial 1800 ms run tempo-1800-a (20296000–007) passed 8/8 event trials
but 7/8 sustained. Seed 20296006 lost C5 contact for one 0.5 ms step.
tempo-1800-loss (20296100–107) preserved inactive lift during a 75 ms
retraction. All eight failed musical acceptance as intended. At 20296104
the F4 pad remained in contact at release and touched four more times.
Keep this physical failure. Next test a bounded scheduled withdrawal.

At 853ae0d the baseline failed continuous contact on C5. Next subtract up
to 18 mA from the approach. For camera loss during the F4 release only,
retain the decreasing part of the commanded envelope, with frozen lateral
positioning and inactive lifts. The earlier 75 ms fallback still applies
outside the release phase. tempo-1800-b preserves a pre-score C5 exception,
corrected by computing time from ms. The exception did not affect the separate
crossing dropout trials. tempo-1800-b-loss (20296300–307) had eight intended
aborts without physical contact faults. tempo-1800-c 20296200–207 retained
eight continuous contact intervals each but four C5 timing/hold failures
(21–23 ms late). 4/8 qualified. Do not advance on this candidate.

## 1800 ms clearance

The next policy advanced only the rising portion and arm support for C5
by 10 ms and A4 by 4 ms. Release targets and stroke durations at the
evaluator remain unchanged. LF-normalized policy SHA-256
99bb8ee9382e6d2cc086efa8ff2c18ae3cc4a5c9c029041033077eba98943737.
tempo-1800-d 20296400–407 qualified 8/8 sustained. Hold 151.5–177.5 ms,
worst event error 17.5 ms, peak 1.863 N, closest sampled gap 2.620 mm.
No current clipping, slack or post-release contact. Use the commands below
from training. The independent log audit exits nonzero on an incomplete or
failed stage. Use separate output directories for every attempt.

```
python -m openhand_rl.reduced18_tempo d scale --beat 1800 --seed 20296400 --count 8 --workers 4
python -m openhand_rl.tempo_audit d
python -m openhand_rl.tempo_report d.html d
```

## Hardware constraints for Tony's support audit

At this stage M12 shoulder yaw peaks at 0.6955 A and 0.04173 Nm, leaving
0.0545 A or 0.00327 Nm (7.27%). M11 thumb abduction has 0.11 A left,
ordinary flexion 0.20 A, wrist deviation 0.23 A and shoulder pitch
0.30 A. The voltage peak is 3.864 V or less on a 12 V bus and travel
at most 2.024 rad of 5 rad. Tightest branch reserve is about 0.285 N.
Current reserves assume a cool motor, 0.06 Nm/A and ideal transmission.
Peak loads occur at different times. The shoulder and forearm roll channels
are present but do not receive active currents on this trajectory.

Keep ideal 95% arm support as an explicit benchmark assumption. The actual
mechanism must supply an angle-dependent torque while permitting free yaw.
A spring or cam attached off axis can consume yaw margin. The M12 5 mm spool
and 25 mm joint radius give an ideal additional differential line load
of 0.654 N, or about 0.0164 Nm joint torque at peak demand, before friction
and inertia. Shoulder pitch has about 0.090 Nm equivalent joint margin.
These are screening numbers, not measured tolerance to added loads. Use
the logged arm angle trajectory to check cable routing, spring moment arms,
worst-case residual torques, friction and hysteresis under payload on both
motion directions. Tony owns the independent mechanism evaluation. No new
gravity model or hardware qualification is claimed here.

First 1500 ms attempt tempo-1500-a, 20296500–507, failed 0/8.
The thumb clipped the G4 surface while pressing F4 and the index
was not visually aligned in time for G4. Late recontacts scored even
with missing events. Stop acceleration until this stage passes.

## Faster repositioning

The 1500 ms baseline (193d5cb) failed all trials. The next candidate began
shoulder yaw 170 ms after E4 and F4, ahead of thumb opposition and deviation.
Two focused crossings (tempo-1500-p1, 20296500–501) passed. The complete
tempo-1500-b batch (20296700–707) achieved 5/8. Three trials had extra
index-pad contact on A4 during G4 without an additional key event.
These runs predate the local index correction below.

At 1500 ms only, subtract up to 22 mA of index spread from 290 ms before
G4 and ease out 150–390 ms after onset. Both development crossings at
20296703–704 passed (tempo-1500-p2). No changes to key thresholds, beat,
support, image permissions or contact guards.

Yaw now peaks at 0.7315 A (0.04389 Nm). The remaining 0.0185 A is only
2.47% of the nominal current limit or 0.00111 Nm at the spool. This reduces
ideal differential line reserve to 0.222 N and axis reserve to 0.00555 Nm
before losses. Any physically realized support needs to avoid significant
parasitic yaw. No passive spring model was fitted here.

tempo-1500-c, seeds 20296900–907, eliminated wrong-digit contact but
only 4/8 sustained passes. C5 was up to 20.5 ms early, with three long
holds and two gaps. The next revision reduces C5 advance from 10 to 5 ms
at 1500 ms and below. The 1800 ms controller is unchanged. Intermediate
profiles can be reconstructed from the final schedule at 1500 ms by using
10 ms C5 advance for candidate c and also removing the 22 mA index
correction for candidate b. Source digests are in each trial.

## 1500 ms qualification

tempo-1500-d (20297100–107) 8/8 complete sustained. Holds 150–174 ms,
worst event error 12 ms, peak 1.729 N, minimum sampled finger gap 2.205 mm.
Peak 0.7315 A, 3.876 V and 2.029 rad, branch tension 0.289–9.394 N.
LF-normalized policy SHA-256
685910a6c5cbc84630c97f242ea5d2863ee191e1c981fc0e438ba00e66b7545c.

```
python -m openhand_rl.reduced18_tempo d1500 scale --beat 1500 --seed 20297100 --count 8 --workers 4
python -m openhand_rl.tempo_audit d1500
```

## 1200 ms

Initial tempo-1200-a 20297200–207 at 2f3bf30 failed 0/8. Thumb overshoot
on G4 while playing F4, recontact and missed G4 preparation. One trial
lost a marker identity. The 1200 ms candidate now starts the shoulder turn
150 ms after E4 over 280 ms and 130 ms after F4 over 290 ms. All frames
are still checked for association. Only for F4, ignore early horizontal
corrections until 340 ms before onset, then halve the visual correction
increment. No change to the visual readiness test. The 20297200–202
focused retests in tempo-1200-p1 passed 3/3 including sustained contact.

```
python -m openhand_rl.reduced18_tempo b1200 scale --beat 1200 --seed 20297300 --count 8 --workers 4
python -m openhand_rl.tempo_audit b1200
python -m openhand_rl.reduced18_tempo loss1200 loss --beat 1200 --seed 20297400 --count 8
python -m openhand_rl.reduced18_tempo check1200 scale --beat 1200 --seed 20297500 --count 8 --workers 4
python -m openhand_rl.tempo_audit check1200
python -m openhand_rl.tempo_report review.html b1200 check1200
python -m openhand_rl.octave_report individual.html b1200
```

LF-normalized policy SHA-256 2c94cd177eee6f55dfac916461f15557d77f3235d9a6482a7a66df833cc37ce4.
tempo-1200-b 20297300–307 8/8 sustained. Holds 146.5–169 ms, worst
event error 15 ms. Peak 1.709 N and sampled gap 2.000 mm. Current peak
0.7315 A (M12), voltage peak 3.853 V, travel 2.031 rad, branches
0.363–9.396 N. All eight separate F4 dropouts (tempo-1200-loss
20297400–407) failed the music, with no observed recontact, collision,
slack or other physical faults. Abort outcomes apply to the isolated
three-note crossing and tested loss windows only.

These are limited trials, not physical accuracy estimates. A two-millimetre
simulated separation cannot establish hardware clearance from camera
measurements. No calibration or three-camera precision is assumed.

The first eight covered only 49.17–53.53 g. Additional tempo-1200-check
20297500–507 with the identical controller covered 46.9–52.4 g and passed
8/8 sustained, 152.5–174.5 ms holds, 12 ms worst error, peak 1.697 N.
Combined 16/16 fresh scales, 128 registered press/release pairs. Two
independent batches, not a 100-trial qualification. No trial faster than
1200 ms. Avoid increasing shoulder yaw current without mechanical checks.
