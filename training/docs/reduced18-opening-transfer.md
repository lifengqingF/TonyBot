# La Candeur | Free-digit transfer and repeated C3

## Physical task

The 1851 Paris Benoît aîné edition, BnF IMSLP 888592 page 3, has no printed lower-staff finger numbers for the first two bars. The v1 left fixture's 5-3-1 then 5-2-1 assignments were inferred. They require the thumb to stay on G3 almost until the second chord and authorize A3 at least 140 ms before it. At 584600d the measured miss was 21.855 px against an 8 px limit.

This opt-in experiment uses 5-4-2 for C3/E3/G3 and 5-3-1 for C3/F3/A3, leaving middle and thumb free throughout bar 1. The same little finger repeats C3. The lower-staff pitch IDs are read directly from the validated shared clock. The keyboard is ascending C2–G4 with E3 centred and no change of registration between bars. Physical key x positions in mm are −47, 0, 47 then −47, 23.5, 70.5. Only the coordinate frame is reflected. The prior D3-centred layout and first 142-attack right-hand result remain separate.

Bar 1 targets onset 1350 ms, release 8550 ms. Bar 2 targets onset 8550 ms, release 15750 ms. Isolated bar 2 uses the same preparation as isolated bar 1. Both triads retain full 7200 ms targets. The separate lhCC drill suppresses other notes only to measure the repeated key. It earns no score performance credit. At most 40 ms separates the earliest accepted first release and latest second onset. This is necessary but insufficient because both holds, synchrony, contact, joint and drive constraints also apply.

## Implementation and observations

The fan module is an opt-in gesture inside the common Duet loop. It uses the existing 18 requests, winding assumption, mixed current caps, passive balance, fixed 7 mm setback, case, bed and delayed three-view semantics. Authorization still requires every finger in a group to pass in one exposure. Spread currents prepare unoccupied fingers in advance. For each chord the calibrated rail and separate visible silhouettes give per-digit heights and velocities at −290, −270 and −250 ms. The bounded pickup adjustment is ±9 ms. A moving, loaded finger at bar 2 is measured as observed. No key depth, contact, line or joint truth is supplied to the controller.

The first screen found collisions between idle and active fingers. Shaping initial spread cleared these collisions on the development fixture but the little finger also brushed D3. Lateral support and a slower lift removed the middle/ring joint overshoot in the brace runs. Under load, more pickup on the outer fingers delayed the index and produced multiple pad spans. All initial, arc, brace and fill trials were kept. These are hand-tuned screens, not learned weights.

The original isolated C3 sweep used 0, 30, 60 and 90 ms delays on the second current rise. Zero delay never rearmed the key. The rest yielded actual off-to-on intervals of 63, 79.5 and 108.5 ms. Each had elbow pull slack starting at 8535 ms. The shorter release test advances both little-finger release and its next rise by 34 ms with independent offsets. The extra elbow support fades before the second attack. The target clock remains fixed.

In the reduced-overlap sweep on 20313600 reference, the 5, 12 and 19 ms offsets produced two pad spans but a single key-on and a single final key-off. At 26 ms offset the first off was 22 ms early and the second on 45 ms late. That gives 67 ms between physical events. There was no slack in those four runs. The existing conservative release audit also flags subsequent same-key spans when the next scheduled preparation window overlaps the earlier release. This test retains that flag. The raw key-off and key-on measurements are reported separately, independent of this audit limitation.

The isolated fillB retest on the older 20313600 reference case produced three pitch pairs per chord. G3 onset improved from 191.5 ms late on the old thumb to 75.5 ms late on the new index. That trial had 31 spans. In isolated m2 the first-to-last onset spread was 32.5 ms, with 40 spans including unintended B3 contact. C3, F3 and A3 were each triggered once. No triad passed. A new fixture 20313610 tested at reference20 and stackHi40 gave 0/4 across the two bars. All 12 pitch pairs occurred, with worst onset error 150.5 ms, peak 2.812 N, 0.6253 A, maximum penetration 0.7347 mm and joint excursion 0.004796 rad. All four failed wrong-digit, span, hold, synchrony and timing gates.

The combined run is a failure diagnostic only. It uses the same fixed hand and continuous camera state through both bars. No separate registration, target edits or hidden state input is used.

All four continuous reset26 trials (20313600, 20313610 × reference20 and stackHi40) obtained all six authorizations. The second triad was ready at 8360 ms in all four, with thumb error under 0.1 px at that instant. All six on/off pairs occurred per trial. There were 40, 79, 44 and 66 contact spans for six intended contacts. Strict result 0/4. A3 arrived 63–69.5 ms early and F3 39.5–41.5 ms early. C3 released 38.5–39.5 ms early and struck again 37.5–40.5 ms late, giving 76–79.5 ms between events. Worst total force 5.088 N, penetration 1.4088 mm, joint excursion 0.005404 rad. Peak modeled current reached 0.621 A. Middle return slack started near 8493 ms in every trial. Simultaneous loading of five anatomical digits during the exchange remains a mechanical problem. Do not promote this path or infer safe stopping.

## C3 interpretation

The 32 ms motor ramp with 119 mA follow-through produced a 28 ms isolated off-to-on interval at rise2, from −11.5 to +16.5 ms relative to the bar line. It cost 44 slack steps on the little return branch. The second pad span began at 8529 ms, before the first off at 8538.5 ms. Both drive and recontact gates fail. The threshold-to-threshold distance is at least 4.5 mm. Covering that distance in 40 ms needs at least 112.5 mm/s average downward motion despite residual upward momentum. These samples do not establish the physical minimum.

With a 46 ms rise and 55 mA boost, line3 achieved the shortest observed isolated event separation without slack, 31 ms. The first off was 9 ms early and the second on was 22 ms late. The incoming pad touched 14.5 ms before the off, so timing and contact both failed. Only the 26 ms offset trial in the reduced-overlap sweep showed both no slack and a second span starting after the first off (8564 ms versus 8528 ms), giving 67 ms between events. No tested transition satisfies all gates. A separate articulated study could target the first C3 release 70–80 ms before the bar line and delay the incoming middle and thumb. That would shorten a written hold and would require a separate benchmark. It has not been counted or validated here. The original 900 ms clock and all strict gates are unchanged.

## Replay and limitations

48 physical trials, zero strict passes. The independent sparse archive at 5b5635d reproduced both fillB isolated failures on reference 20313600 exactly except two runtime fields. All 324 reduced18 regression tests passed. Neither physical hardware nor two-arm coordination has been tested. The prior right-hand milestone was kept. No change to the earlier abort limitations.

```powershell
python -m openhand_rl.candeur_duet out/isolated --seed 20313600 20313610 --segment lhA lhB --shape fillB --base reference stackHi
python -m openhand_rl.candeur_duet out/link --seed 20313600 20313610 --segment lhAB --shape reset26 --base reference stackHi
python -m openhand_rl.candeur_duet out/cc --seed 20313600 --segment lhCC --shape gap0 gap30 gap60 gap90 reset5 reset12 reset19 reset26 rise1 rise2 rise3 rise4 line1 line2 line3 line4 --base reference
python -m openhand_rl.fan_audit out/traces.csv
python -m pytest -q (Get-ChildItem tests/test_reduced18*.py).FullName
```
