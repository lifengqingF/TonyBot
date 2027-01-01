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
