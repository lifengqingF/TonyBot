# One controller, two reflected assemblies

The left drill reuses the right hand's 18-channel controller without fitting any left-hand parameters. Each run contains one arm, five digits, real unilateral tendons, existing passive support, 7 mm installation, rail, bed, local drive and unchanged mixed current limits. This tests symmetry in the MuJoCo bench. The historical right-hand score remains unchanged. A separate left-hand score planner, shared keyboard, inter-arm clearance and synchronized two-arm operation remain open.

## Coordinate contract

Reflect the robot across x=0 before compilation. Positions, capsule endpoints and slider axes transform by S = diag(−1,1,1). Hinge axes and rotation vectors transform by −S. This preserves generalized coordinate signs and tendon moment arms. Anatomical channels stay in order, including thumb to thumb. The mirrored assembly assumes each positive motor command reels in its corresponding pull branch. The winding polarity vector is therefore all +1. Physical installation requires checking all 18 signs, neutral positions, line lengths, loads and caps before any transfer.

The direct provider casts real first-hit rays using reflected camera origins and axes. This fuses a mirrored camera mount and horizontal image flip. The calibration delivered to the controller remains in the right-hand frame, including the projected columns. The eight rail dots also reflect. No new joint or key feedback enters control. The same seed pairs manufacturing error, mechanics, camera noise and latency between sides. Independent mismatched hardware, real image recognition and a shared camera installation are untested.

The piano remains ascending. The mirrored exercise uses a separately built MIDI 33–64 range against the original 60–91 range. D4 symmetry maps a key n to 124−n here, including black keys. Only the evaluator's target labels are transformed after controller construction. Actual left key events come from the left bench. This mapping demonstrates a movement primitive and cannot generate the written accompaniment. The right-hand template is the 1851 Paris Benoît aîné BnF edition, plate 410 B, bars 9–12 at 900 ms per eighth, including 7200 ms dyads.

## Intervention and results

The first three settle-dev jobs loaded 0c8ec5d with a profile-selection bug, so their requests were unchanged. Source files changed during that run and end-of-run hashes can refer to the subsequent fix. Exclude them from treatment estimates. At 5e0bccf the 18 mA little-finger approach brake reduced F5 penetration from 1.036 to 0.927 mm on 20313211 reference. Increasing it to 35 mA with more index pickup produced 1.211 mm. Late index pickup alone left split contacts. Additional early deceleration increased bounce, including two drive failures. All traces remain archived.

Three earlier take-up variants passed on the same development fixture. The middle early2 setting adds 18 mA early and 28 mA late to M1 before 0.88 scaling, with the 18 mA M7 brake. Timing comes from the task clock after vision permission, alongside the existing measured approach adjustment. This is manual current shaping. No threshold changed.

| Paired conditions | Right fine | Right early2 | Left early2 drill |
|---|---|---|---|
| 20313210–11, reference20 and stackHi40 | 0/4 | 4/4 | 4/4 |
| 20313300–01, reference20 and stackHi40 | 0/4 | 0/4 | 0/4 |

The first row reuses the previous failures, including the development case. The second uses separate fixtures. Baseline results on these became visible before final selection, so this is a paired comparison with no blind qualification. Across all eight matched pairs, all 320 on/off event times match exactly after key reflection and sorting simultaneous events by key. Each arm had 160 press/release pairs in 160 spans. These symmetric samples are dependent. On the successful row worst event error was 6.5 ms, peak force 2.376 N or less, peak current 0.570 A or less, max penetration 0.953 mm, minimum finger gap 1.735 mm and case clearance 3.453 mm. No clipping or slack.

The second row removed compression violations and extra spans but retained timing and hold failures. Worst right-hand event error was 44.5 ms against 20 ms, concentrated on B4 thumb and the following dyads. Both sides reproduced the same timing limitations. Next investigate observable thumb and chord approach before entry. Preserve the earlier failed safe-unloading evidence and avoid hardware or reliability claims.

## Replay

From training, use new output folders and the existing MuJoCo environment at 2cb2633. The audit reads the saved cohort directories. The full reduced18 suite passed 311 tests. A separate sparse Git archive reproduced both left 20313211 trials exactly except provider and elapsed time.

```powershell
python -m openhand_rl.candeur_duet out/right --seed 20313210 20313211 20313300 20313301 --base reference stackHi --segment phrase --shape early2
python -m openhand_rl.candeur_duet out/left --mirror --seed 20313210 20313211 20313300 20313301 --base reference stackHi --segment phrase --shape early2
python -m openhand_rl.mirror_audit artifacts/reduced18 out/pairs.json
python -m openhand_rl.survey_audit out/results.csv 'settle-*/*.json'
python -m pytest -q (Get-ChildItem tests/test_reduced18*.py).FullName
```
