# Little-finger continuity • La Candeur

Keep 7 mm fixed setback, both case solids, lead, 18 current channels and mixed 0.5/0.675 A caps. Detached timing at 900 ms per eighth, 160 ms target, unchanged ±20 ms on, off and hold checks, uninterrupted individual contact and exact order. Every note needs fresh visual permission. The three-view semantic provider models visibility and transport. Existing camera-dependent braking and marker velocity estimation remain in use. No new sensor or key-state feedback, no learned weights. All peak currents and forces are simulated. These are short feasibility samples, no hardware or stop certification.

## Development

Seed 20312410 stackHi 40 ms, through cue 13. All five produced 13 actual pairs. Stock split notes 9/13 into multiple intervals (18 spans overall), reaching key-on speeds 170/182 mm/s. The 40 mA dip and both follow-through alternatives still split (15 spans each). load also violated hold. deep passed with 13 spans, speeds 164/165 and C6 onset errors −1.5/−3 ms. Compare only within this fixture. Event speeds are evaluator evidence, not inputs. No inference of real finger impact from simulated key speed.

deep subtracts up to 75 mA from M7 relative to the authorized C6 clock. Cubic ramps from −109 to −79 ms and −70 to −46 ms relative to the existing +7 ms shifted pulse. No other axis changes in this profile. Replayed four bars on 20312400 and 20312410 stackHi 40. Both passed with 32 pairs each, including the former 7 mm failure. Fresh 20312500 passed reference and stackHi, 20312501 failed both despite continuous contacts. The latter exceeded 180 ms on middle or little finger notes other than C6 (up to 183 ms). All six trials had exactly 32 spans. Retain failures.

Freeze settled at bdf9875. Keep deep and start the ordinary release ramp 4 ms later on C6, 6 ms earlier on middle and other little finger attacks. No changes in thresholds. Existing legacy tests restored to their own file in 3f19025.

settled achieved three matched passes (20312400 stackHi, 20312501 both). Fresh matched 20312510–11 passed reference 2/2, stackHi 40 ms 1/2. All 128 expected pairs registered with 128 uninterrupted contact spans and no case collision, clipping or slack. Hold range 153–180.5 ms, peak 1.728 N, 0.640 A, worst event 19 ms, minimum modeled case gap 3.689 mm. Narrowest interdigit gap 1.788 mm at 20312510 stackHi. In 20312511 stackHi, cue 30 C5 held 180.5 ms so the run fails. No promotion. The C6 result justified an isolated feasibility drill only.

## Isolated second system

Rechecked the [1851 Benoît aîné BnF scan, plate 410 B, PDF page 3](https://s9.imslp.org/files/imglnks/usimg/3/3f/IMSLP888592-PMLP7983-burgmuller_25_etudes_op.100.pdf#page=3), treble staff. Use the unchanged fixture through the first repeat. m5 G5 F5 E5 D5 twice, m6 F5 E5 D5 C5 twice, m7 B4 A4 C5 B4 D5 C5 B4 A4, m8 G4 B4 C5 D5 G4 then rest. Finger 3 plays B4 in m7–8. The last G4 is printed as a quarter. The 160 ms drill release remains mandatory, so the simulator observes the full bar clock and rests but does not reproduce written sustain. No legato or left hand.

The same 7 mm fixed base and keyboard are used throughout each trial. The shoulder and wrist shift the hand three white keys left after m6. At 20312510 m5–6 passed with all 16 pairs. The first 29-note attempt aborted at 14.82 s on missing thumb identity. The low G primary column would be −163.85 px outside the 320 px view. Optional centered aims all three cameras 25 mm left before calibration. It shifts the empirical column origin 25 × 26.95/23.5 pixels and damps the lateral approach. Same resolution, field of view, visibility, gate and motor limits. No runtime camera motion. With centered, both development cases reached all 29 notes but G4 onset and duration failed, and reference penetration reached 1.197 mm (limit 1). Penetration diagnostics are evaluator only.

Development seed 20312510 with fixed centered camera. First lower G profiles delayed thumb attack 10 ms, changed pulse release start from 60 to 45 ms relative to shifted cue and varied M11 pulse amplitude between 0.650 and 0.740 A on top of the negative lift command. Actual commands stay capped. All three cases failed penetration (1.061–1.179 mm) on thumb G4. Keep the same phase, choose 0.710 A amplitude and vary M10/M11 attack width, keeping the rise endpoint fixed. 115 ms barely passed with 0.993 mm penetration, 145 ms failed by up to 46 ms in timing. Freeze wide (125 ms) for more penetration margin. It passed the development drill with 29 pairs and continuous contacts, hold 143–170 ms, worst 17.5 ms, peak 1.857 N, peak penetration 0.890 mm. Little room in the timing and duration budget. Keep detached articulation, no acceleration.

Independent m5–8, two paired seeds, 29 registered pairs per trial. Peak 0.640 A, case clearance ≥3.827 mm rounded, no clipping or slack. Keep as isolated feasibility only.

| Seed | Profile | Strict | Spans | Worst ms | Hold ms | Peak N |
|---|---|---|---|---|---|---|
|20312520|reference 20|fail G4 timing/hold|29|22.5|138–169|1.685|
|20312521|reference 20|pass|29|19.5|158–174|1.876|
|20312520|stackHi 40|pass|29|13.5|147–169|1.961|
|20312521|stackHi 40|fail contact|332|20|160–175|1.803|

The last case includes repeated contact on the adjacent lower keys after the left shift. Ring brushed B4, middle A4, little C5 and index G4. Repeated tiny spans are physics contact intervals, not extra note events. Keep raw failure, no approval for increased speed. Revisit lateral settling against visible pitch references before qualification.

## Integrated demonstration

One development fixture 20312510 reference 20 ms with wide and a single centered installation from the start. One uninterrupted m1–8 first traversal, no repeat, no registration changes, no reset. 61/61 correct key pairs, 61 contact spans in 116300 physical steps, holds 143–170 ms, worst event error 17.5 ms, peak 1.864 N and 0.640 A. Minimum case clearance 3.712 mm, finger gap 2.948 mm, maximum key/pad penetration 0.893 mm. No collision, slack or clipping. Development feasibility only. The centered view changes m1–4 optics compared to settled tests, so do not pool them. Failed drive static unloading and true hardware remain unresolved.

## Reproduce from training in PowerShell

Use new directories, with the native MuJoCo dependencies available. Raw traces are in artifacts/reduced18/touch-* under the corresponding short name, with all for joined. Heights and force traces are evaluator only. Earlier hashes correspond to earlier commits.

```powershell
$common = @("--policy","lead","--setback-mm","7","--rail")
$stress = @("--base","stackHi","--delay","40")
python -m openhand_rl.semantic_candeur screen @common @stress --seed 20312410 --count 13 --touch stock ease deep blend load
python -m openhand_rl.semantic_candeur old @common @stress --seed 20312400 20312410 --count 32 --touch deep
python -m openhand_rl.semantic_candeur fresh @common --seed 20312500 20312501 --count 32 --touch deep
python -m openhand_rl.semantic_candeur stress @common @stress --seed 20312500 20312501 --count 32 --touch deep
python -m openhand_rl.semantic_candeur nom @common --seed 20312501 20312510 20312511 --count 32 --touch settled
python -m openhand_rl.semantic_candeur mix @common @stress --seed 20312400 20312501 20312510 20312511 --count 32 --touch settled
python -m openhand_rl.semantic_candeur bars @common --start 5 --seed 20312510 --count 16 29 --touch settled
python -m openhand_rl.semantic_candeur center @common --start 5 --seed 20312510 --count 29 --touch settled --centered
python -m openhand_rl.semantic_candeur centermix @common @stress --start 5 --seed 20312510 --count 29 --touch settled --centered
python -m openhand_rl.semantic_candeur bass @common --start 5 --seed 20312510 --count 29 --touch lightG lowG mildG --centered
python -m openhand_rl.semantic_candeur bass2 @common --start 5 --seed 20312510 --count 29 --touch wide long early --centered
python -m openhand_rl.semantic_candeur later @common --seed 20312520 20312521 --start 5 --count 29 --touch wide --centered
python -m openhand_rl.semantic_candeur laterstack @common @stress --seed 20312520 20312521 --start 5 --count 29 --touch wide --centered
python -m openhand_rl.semantic_candeur joined @common --seed 20312510 --start 1 --count 61 --touch wide --centered
python -m openhand_rl.candeur_audit screen old fresh stress nom mix bars center centermix bass bass2 later laterstack joined
python -m pytest -q (Get-ChildItem tests/test_reduced18*.py).FullName
```
