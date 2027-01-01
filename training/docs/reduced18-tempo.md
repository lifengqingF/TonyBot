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
