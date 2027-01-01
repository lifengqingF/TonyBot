# Mirrored left hand | individual attacks and observed return

Development on 20313600 reference20, then frozen comparisons. Historical source and shared bar order unchanged (1851 Paris Benoît aîné plate 410 B, BnF / IMSLP 888592). Inferred 5-4-2 on C3 E3 G3, 5-3-1 on C3 F3 A3. Each triad starts at 1350 ms in its own rig and lasts 7200 ms. No m1 to m2 chord run in this batch. The previously demonstrated 142 RH pairs remain separate.

## Commands and measurement

The canonical driver requests 18 currents under the existing mixed .5/.675 A caps with SSI approximation, 7 mm setback and collidable case. Direct three-view semantics at 50 Hz with fixed camera calibration. No rendered RGB test in this batch. Only pre-attack observations and the scheduled clock drive the ramps. Each digit uses signed marker height above the surveyed plane at -290, -270 and -250 ms capture time and velocity over 40 ms. Advance by 2 ms/mm from a nominal 24 mm (thumb 12) plus 30 ms per m/s of upward motion, bounded to ±9 ms. A missing survey or missing marker at the measurement window fails closed. Height refers to marker centre, not measured pad clearance. No key state, pressure or simulator joint input. These are manually selected profiles.

Bed splits pickup into two ramps. Low reduces index peak and retimes thumb assistance. PadA retains the low first ramp with a .600 A index increment and .638 A for the other ordinary fingers from -.050 A. Index and thumb second ramps last 140 ms, other fingers 148 ms. Thumb gains .023 and .029 A transiently on M10/M11. PadB/C progressively trade outer load for index and thumb lead. PadA was frozen at c5d3751 for timing, without a development pass. Matched fillB uses the same fresh fixtures.

## C3-only mechanism

The repeated-key drill keeps both attacks at 1350 and 8550 ms and final release at 15750 ms. Watch targets the written first release. Short, loose and taut target an earlier first release at 8450 ms for a distinct articulated study. No articulated run can pass the written score. The second M7 pickup waits for a previously depressed marker, a capture at or after planned first release, at least 10 mm apparent height and a rise of at least 1 mm in 20 ms, packet age at most 45 ms. This is a proxy. Other support currents follow the task clock. Physical off precedes permission only if confirmed offline. The second ramp lasts 59 ms with .042 A boost. The passive M7 pull and return spring rest lengths use the same preload divided by branch stiffness, 4.8 N nominal and 4.4/5.2 N sensitivity only. Linear unilateral lines are uncalibrated.

Release audit retains the original 190 ms advance window. When the next preparation window already started before first off, its next eligible start becomes infinity. This flags a separate second intended contact as recontact even after physical release. The CSV separately measures time to the second span and counts missing 0.5 ms samples between inclusive endpoints. No flag is removed. A repeated key event and a fragmented pad span are different measurements.

## Results

46 simulated runs, 126 actual note-on/off pairs, zero strict passes. 18 triad development runs, 16 frozen comparisons, 12 C3 drills including four development runs. Across all trials peak 3.473 N rounded up, .659 A, worst event error 156.5 ms, penetration 1.5492 mm, joint overshoot .005315 rad rounded up. Keep all original gates including ±20 ms on, off, hold, 20 ms chord spread, 4 N, 1 mm pad, .005 rad joint tolerance, no slack, no wrong contact and one uninterrupted span per attack.

| Fresh (two seeds × two conditions) | Strict | Timing faults | Hold faults | Synchrony faults | Wrong pad/key | Total spans per trial |
|---|---|---|---|---|---|---|
| m1 fillB |0/4|4|2|2|3|31–92|
| m1 padA |0/4|0|0|0|3|32–86|
| m2 fillB |0/4|4|3|4|4|37–85|
| m2 padA |0/4|4|4|4|1|26–64|

Each fresh padA trial produced exactly three physical pairs. M1 G3 errors +10 to +19 ms, holds across notes 7184–7207.5 ms. M2 A3 moved from 27–30.5 ms early to 16–19 ms late. C3 still came 21.5–24.5 ms late. Thumb return slack occurred twice starting at 1392 ms, two joint violations. Worst padA event error 25.5 ms, peak 3.025 N and .659 A, pad travel .9415 mm, joint excursion .005214 rad, minimum finger and case gaps 6.864 and 2.385 mm. Wrong pad/key for padA was little touching D3 without a D3 onset. Many breaks were a single absent contact step (23–40 per trial), still failed. Next isolate lateral M8 centring relative to D3 and test earlier taper of thumb loading and a smoother extension release. Audit substep sensitivity separately before inferring hardware bounce.

C3 only, three fixtures per profile including development. Exactly two physical spans and two pairs each. Retry permission came 49–69.5 ms after measured off and second pad contact 100.5–119.5 ms after off. Watch second onset late by 109–129.5 ms. With 100 ms planned articulation, second onset late by 9–29.5 ms, 6/9 met alternative musical timing and holds, 0/9 physically clean. The 40 ms stress condition missed timing for every profile. Loose, nominal and taut gave 48, 37–38 and 26–28 slack steps respectively. All 12 exceeded 1 mm compression and failed drive and recontact checks. No inferred minimum reset or safe stop. Reduce second pickup slew before considering any higher preload. No linked trial, controller promotion, change to previous unloading risks, dual-arm or hardware validation.

## Replay from training (use new output directories)

```powershell
python -m openhand_rl.candeur_duet replay-bed --seed 20313600 --segment lhA lhB --shape bed1 bed2 bed3
python -m openhand_rl.candeur_duet replay-low --seed 20313600 --segment lhA lhB --shape low1 low2 low3
python -m openhand_rl.candeur_duet replay-shape --seed 20313600 --segment lhA lhB --shape padA padB padC
python -m openhand_rl.candeur_duet replay-paired --seed 20313700 20313701 --base reference stackHi --segment lhA lhB --shape padA fillB
python -m openhand_rl.candeur_duet replay-retry --seed 20313600 --segment lhCC --shape watch short loose taut
python -m openhand_rl.candeur_duet replay-retryfresh --seed 20313710 --base reference stackHi --segment lhCC --shape watch short loose taut
python -m openhand_rl.pickup_audit replay.csv
```

The CSV command reads the archived touch-*/left-score-*.json trials. Source checkpoints a6f7ce0, f6cb01b, 7840fc9 and c5d3751. Sparse Git archive of 7840fc9 (training/openhand_rl and dist) reproduced both development watch and short rows exactly excluding provider and elapsed times. 327 reduced18 tests passed.
