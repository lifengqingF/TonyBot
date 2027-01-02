# Dynamic aperture and removable D5 calibration experiment

Same 7 mm mounting, fixed case and bed, long passive balance, mixed SSI limits and 18 current commands. No change to the 1851 BnF score clock or the production cameras. digit48 and time78 retained. No Eb5 addition. This is a bounded simulation and an optical installation proposal. All commissioning runs explicitly fail musical admission. No new 142-note stock run.

## Why the static survey did not transfer

At 20 ms intervals from 6200 through 8000 ms, 91 exposures span approach, D5 contact, full stroke, return and withdrawal. These discrete samples do not prove visibility between frames. For seeds 20315300/400, reference20, both original digit48 trials replayed exactly excluding runtime with the observer enabled. Coarse and fine replays are repeats. Recompute footprints for each camera using actual geometry, opaque groups and first hits. Require the entire projected disk including its perimeter to remain in view and at least 12 native pixels. At twice the original raster the horizontal FOV is 49.57°, 640×320, camera ranges 298/303/312 mm to the nominal front point. The offline coverage.audit files give signed pixel counts for each candidate at each exposure (negative for failed visibility), occluder counts and ranges.

On the 22.5 mm wide D5, test 4 mm disks at four lateral offsets and six top setbacks plus four centers on the 10 mm vertical edge. The front rail reaches 35 mm height only 6 mm in front of the key. The front face was never fully observable throughout the envelope. Only (+3,10) mm passed all sampled frames of both held runs in the coarse grid. A 49-point finer grid found a small clear region. Try (+4,10) and (+5,16) mm from centerline and front edge. Use 3.5 mm paint with a 0.25 mm clear annulus and at least 12 paint pixels each, not a substitute if any camera loses a mark.

All six isolated slow probe attempts refused before contact at 6320 ms. An isolated full-speed softD scan over both grids explains why. At best only 38/91 frames were clear on each fixture. Middle and index links occluded the marks in this different pose. Do not infer impossibility for other geometries or treat a preflight check as continuous visibility. The isolated key was not accessible to the tested optical setup, so the following independent head is for commissioning only.

## Range head assumptions

Model an external rigidly mounted dual-field optical range head at (−24,−90,235) mm in keyboard coordinates, aimed at (−17,5,40) mm on D5 and (100,−21,35) mm on the stationary rail. Release the fixture before performance. The target bundle was the only one of nine tested clear in all 91 frames of both isolated scans. This is a noncontact accessory requiring a real emitter, receiver and a fixed bracket. Assumed optical paths only. Housing fit, mounting tolerance, reflectance, wrist clearance of the bracket, eyesafety and available hardware have not been established. No such hardware is installed.

For each field use five first-hit ranges over a 1 mm cross, sampled at 250 Hz with 8 ms delay, independent 0.05 mm Gaussian range noise and 0.05 mm quantization. Convert differences from surveyed nominal distances into apparent vertical motion and subtract the measured rail reference. Reject excessive range spread, rail motion, missing/inconsistent timestamps and out-of-envelope motion. Hit identity is logged only offline. Five sample rays cannot guarantee clearance of the entire optical footprint and matching ranges from an occluder could fool this detector. The original rail reference (−17,−21,35) was obscured by the wrist adapter. All six trials at 0e28cf4 rejected before motion. The lateral rail target was then frozen. No playback adjustment or direct qpos, depth, force or hidden settings supplied to the estimator.

## Bounded release and fault tests

Isolated index softD support and optical permission. Preflight needs at least 70 valid 4 ms samples and stable zero within .35 mm before the rise. M1 goes from −.05 to .365 A over 390 ms beginning at 6630, starts unloading at 7180 over 280 ms. Slew is +2/−5 mA per ms maximum. On loss latch the bounded return to −.05 A without reacquisition. A 1 mA quantized simulated q-axis current estimate represents a local phase shunt. It does not measure DC bus current, tendon force or actual temperature.

With the lateral reference, both normal runs had a single uninterrupted contact, no note and zero recontacts. Both 6700 capture losses detected at 6708 prevented all touch but the current was still negative. Both loaded losses at 7100 detected at 7108 preserved the one already-active contact until 7181/7181.5 ms. No new spans or events. Measured simulated current .365 A just before trip, .361 at trip, .311 after 10 ms and −.004 at 7181. This avoids the old side probe's 6/9 contact spans in this small set. It fails a zero-touch-after-detection criterion on both loaded losses. No general safe stop. The optics, fault timing and current ramp changed together.

## Matched response

Use the same 20315400 fixture, initial state and camera noise for both D5 downweights (46/54 g, upweight held at 25 g). This changes modeled D5 balance and friction together. No other key profile changed. The two repeats vary range noise, not mechanics. For a valid full probe compute unloading minus loading median apparent displacement for measured M1 .15–.31 A. It is a path-dependent whole-rig response, not a pure key friction measurement. The existing wrist and arm currents are also moving.

At 46 g the differences were .599 and .613 mm. At 54 g they were −.028 and −.002 mm. The robust rest noise scale was .027–.029 mm. Residual rest offsets were under .005 mm. All four had one continuous span, no note, no clip or slack. Only a small part of key travel was exercised. A and B are not independent hardware validations.

At 2691c4b freeze an offline rule using only optical trace and quantized local currents. Predict earlier for a difference above .20 mm plus a margin, later below .20 mm minus the margin, otherwise abstain. Margin is max(.10 mm, three robust rest noise scales). Abstain on inconsistent return ≥.15 mm. No seed or fixture identity enters the rule. The direction test below uses unmodified digit48, with no compensation based on this probe.

## Independent transfer on 20315500 reference20

Third pre-touch loss at capture 6800, receipt 6808, measured +.125 A at detection, first negative at 6833.5 ms. No contact or onset. Across two early and this near-touch interruption 3/3 no touches, across two loaded interruptions 2/2 no **new** spans and 0/2 no continuing touch. No score or safety credit.

One new matched installation, two D5-only plant variations. Identical simulated 18-current controller and initial fixtures, no head in dynamic runs. Probe A predicts the ordering correctly on this one pair. Noise scale .024 mm, rest residual −.007 mm. The optical difference for 46 g more than doubled vs training fixture. Do not extrapolate a millisecond gain from these readings.

| D5 downweight | Slow difference | Predicted | Dynamic onset error | Hold | D5 spans | Max pad | Peak force |
|---|---:|---|---:|---:|---:|---:|---:|
|46 g|1.230 mm|earlier|−33 ms|943.5 ms|4|1.00145 mm|3.077 N|
|54 g|−.035 mm|later|+11.5 ms|897 ms|1|1.00428 mm|3.090 N|

Both runs had a single G5 span and one registered on/off per key. Same G5 onset +11.5 ms and hold 3592.5 ms. The 44.5 ms D5 difference is attributable to the controlled key profile in this simulation. Both failed the original 1 mm compression gate. The 46 g trial also failed continuous contact, timing and hold. Minimum finger gap 1.903 mm. Joint excess below .00324 rad, no clip, slack or wrong key. Strict 0/2, no promotion. Further work should address pre-impact energy independently of the probe response. Test the ordering on independent hardware settings, especially intermediate resistance and mechanical variation. No direct admission based on an assigned downweight.

## Reproduction

Six continuous optical survey runs, 25 commissioning records in reduced18-probe.csv and two separate dynamic transfer trials. Original 15 mm patch and later experiments retained in prior commits. Reproduce the rejected wrist-obstructed head-first runs at 0e28cf4. The lateral mount replaces only that commissioning experiment. Run from training with unique paths. The independent mechanical fixture label is separated from the policy spec before keyboard construction.

```
python -m openhand_rl.dynamic_aperture coarse300 20315300
python -m openhand_rl.dynamic_aperture fine300 20315300 --fine
python -m openhand_rl.dynamic_aperture single300 20315300 --isolated
# Repeat with distinct directories and seed 20315400
python -m openhand_rl.descent_screen scan patch scanA scanEarly scanLoaded
python -m openhand_rl.descent_screen rail patch headA headEarly headLoaded
python -m openhand_rl.descent_screen matched matchProbe headA_46 headB_46 headA_54 headB_54
python -m openhand_rl.descent_screen validation transferProbe headA_46 headA_54 digit48_46 digit48_54 headNear_46
python -m openhand_rl.probe_audit outcome.csv scan-first head-first head-rail head-match head-transfer
```

The signature function uses config.patch.rows and config.patch.current only. Original held evaluator rows matched exactly apart from runtime in the coarse and fine surveys. The 400 reduced18 tests passed. Local increment prerequisite 73e459c73af5099d91ff7a0475b9326a20b6051b.
