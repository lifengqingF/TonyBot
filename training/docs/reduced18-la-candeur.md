# La Candeur • right hand v1

## Source and audit

F. Burgmüller, Op. 100 No. 1, Paris, Benoît aîné [1851], plate 410 B. [BnF scan, PDF page 3, printed page 2](https://s9.imslp.org/files/imglnks/usimg/3/3f/IMSLP888592-PMLP7983-burgmuller_25_etudes_op.100.pdf#page=3), [IMSLP record 888592](https://imslp.org/wiki/25_%C3%89tudes_Faciles,_Op.100_%28Burgm%C3%BCller,_Friedrich%29). The PDF digest is in openhand_rl/la_candeur_v1.json. Only this historical source was used. I read the treble staff by system, rechecked enlarged passages and checked a separate numeric pitch table against the transcription. No independent second human sign-off. Dynamics, phrasing and local tempo changes still require performance interpretation.

Numbering counts both endings separately. Beats are quarter-based from 1, duration8 counts eighths. Read simultaneous entries together, merge the m16 tie, keep m13 voices independent. Tests cover both voices, chords, repeats and the two endings (23 written bars, 38 played). Printed finger numbers are separate from proposed fingering. No left-hand execution.

## Curriculum

* m1 G5 E5 D5 C5 twice, m2 C6 A5 G5 F5 twice. Both use 5 3 2 1. The first two printed m1 digits are 5 and 3. The outer m2 digits are 5 and 1. Shift the hand three white keys right (70.5 mm), then return for m3.
* m3–4 require moving finger 2 below thumb 1 for B4. Restore the C5–G5 frame, descend in m5–6 and relocate toward G4–D5 for m7–8. Repeat.
* m9–12 alternate B4–F5 runs with sustained C5/E5 dyads on 2/4. m13 needs a black-key approach with an independent held upper voice. m14–15 require wider jumps and crossings. Play ending 1, repeat from m9, then ending 2. m17–20 alternate the C5 turn and B4–F5 position. m21–23 move down to the G4/C5/E5 chord and E4/C5 sixth.
* Qualify continuous right hand with score durations and articulation before reducing the eighth interval from 900 to 750, 600, 500, 400, 300, 250 and 197.37 ms (printed quarter 152). Eventually add the left arm with separate collision and synchronization tests.

## Physical experiment

The earlier bench ended at C5, seven semitones below even the opening note. Use C4–G6 centered at E5, with the complete right-hand range E4–C6. An isolated m2 diagnostic instantiates C4–F7 centered at A5. Only that diagnostic changes registration. Joined trials use one fixed piano and one fixed base throughout. No pitch remapping, carriage or joint position actuator.

The task clock cues an attack every 900 ms from 550 ms. Target key release is 160 ms later. Independent ±20 ms checks on attack, release and hold remain active. This detached practice articulation leaves gaps in the printed slurs. Each occurrence needs its own visual permission, matching finger, unique uninterrupted contact and actual key on/off. Post-off contact remains a failure until a scheduled repeat's allowed approach. Historical octave scoring is unchanged.

Stock stage2 routing and SSI approximation, 18 current requests, 0.675 A on M1/3/5/7/11/12/18, 0.5 A elsewhere. Simulated optical semantics from three geometric views, coherent triangulation plus primary-view identity and alignment, 8 px gate, 45 ms age and 30 ms receipt watchdog. Lateral corrections use the measured horizontal marker offset. Timing drives flexion and arm support. No key truth or joint truth in the policy. Manual current shaping only. These experiments do not validate RGB recognition, physical electronics, fault containment or safe hardware operation.

## Development trail

Raw per-run files are in artifacts/reduced18/lc-*. Each row includes events, contact intervals in half-millisecond steps, semantic permissions, motor reserves and sampled arm movement. Early traces include file hashes from intermediate edits. Keep the original score and all outcomes.

| Prefix | Observation |
| --- | --- |
| first | 0/4. Passing only the view tuple to triangulation lost the packet context. These pre-fix failures require the old call triangulate(p.views,self.cal). |
| start | Correct packet. Opening G5 passed alone. Repeated D5 contact broke into multiple spans. The initial 16-note trial missed the second position and collided. |
| fill, touch | 0/3 eight-note current fills, then 5/5 short three-note screens with earlier release. Chose slow for a softer approach and near-center timing. |
| one, two | 4/5 each in separate registrations, including 3/4 each fresh. Identical relative layouts. Seed 20312212 was 22 ms late on index, now development data. |
| rail | 0/2 m1 with assumed front boundary, even though all events occurred. |
| arc, brake, trim | 0/9 joined. Large yaw overshoot, then adjacent D6 touches, then inset achieved 16 clean spans but missed hold limits. |
| join | 4/4 across two settings and two development fixtures. Freeze join at 9ddaf1a. |

The controller starts M12 yaw after the last m1 release target, then reverses M18 deviation and trims M8 inward by up to 43 mA during arrival. It advances index by 3 ms and delays the second-position little finger and thumb by 7 ms with earlier release ramps. No change to scoring or hardware.

## Reproduction

From training with the MuJoCo environment active, use new output directories.

```powershell
python -m openhand_rl.semantic_candeur out-fresh --seed 20312220 20312221 20312222 20312223 20312224 --count 16 --policy join
python -m openhand_rl.semantic_candeur out-delay --seed 20312220 20312221 --count 16 --policy join --base stackHi --delay 40
python -m openhand_rl.semantic_candeur out-case --seed 20312220 20312221 --count 16 --policy join --rail
python -m openhand_rl.semantic_candeur out-isolated --start 2 --seed 20312200 --count 8 --policy slow
python -m pytest -q (Get-ChildItem tests/test_reduced18*.py).FullName
```

## Frozen results

Open front, reference, 20 ms, seeds 20312220–24 passed 5/5 with 80 actual on/off pairs and 80 uninterrupted contacts. Worst absolute event error 11 ms, hold 159.5–172 ms, peak 1.708 N, peak current 0.640 A, no slack or clipping. Sampled peak lateral wrist displacement 70.12–71.03 mm. Minimum modeled interdigit gap 4.67 mm. No physical clearance inference.

Matched 20312220–21, same command policy and scoring. Reproduce lag by dropping --base stackHi from out-delay. Reproduce high by dropping --delay 40 instead.

| Geometry | Delay | Strict | Evidence |
| --- | --- | --- | --- |
| reference | 20 ms | 2/2 | subset of fresh |
| reference | 40 ms | 1/2 | D6 brush despite all events |
| stackHi | 20 ms | 0/2 | D6 contacts, one missed pair, other 59 ms hold, minimum gap 1.84 mm |
| stackHi | 40 ms | 0/2 | C6 and D6 simultaneously contacted, 15 pairs each |
| reference with rail | 20 ms | 0/2 | 16 pairs each, eight extra collision spans each, first at 775.5 ms |

StackHi combines cable drag 0.03 N, damping 0.10 Ns/m, bias +1%, stiffness +10%, effective radius and yaw lever +5%. Both lag and mechanical stack independently expose C6 approach risk. Next test measured lateral velocity and camera capture age for braking before little-finger touchdown. Retain nominal results as a diagnostic only.

The illustrative rail covers x ±225 mm, y −36 to −6 mm and z 0–35 mm. Bed top is 12 mm. The opposing robot geom is unnamed in the traces. Survey the case, name and check the arm surfaces, raise the working envelope and verify a vertical unloading path with healthy wrist and arm axes before any lateral withdrawal. No curling beneath the keyboard. No promotion, speed increase or fault-stop claim.
