# La Candeur | Lower staff and shared approach control

## Source audit

The local PDF op100-888592.pdf matches SHA-256 253d9fdf707ca543804c1575b9c0d51544c9ff8fe2e34d78dabc08d5f0a68515. The source is Paris, Benoît aîné [1851], plate 410 B, BnF, IMSLP 888592, PDF page 3 (printed page 2). I read the lower staff on the full page and rechecked five enlarged staff strips from the same PDF. This is a manual transcription with a second visual pass by the same reader. The versioned la_candeur_lh_v1.json fixture stores the 23 written bars, 38 played bars with repeats and alternate endings, eighth-unit durations, simultaneous pitch order, voice, clef, rests and ties. The printed and inferred fingering fields are mutually exclusive for pitched events. The lower staff is treated as a single rhythm with stacked chords. Dynamics, slurs and tempo changes still need a performance interpretation.

* System 1 has a whole-note tie across bars 3–4.
* System 2 includes F sharp in bar 7, a tied half plus quarter and quarter rest in bar 8, then a new repeat. The four-note figures in bar 9 skip A3.
* System 3 has the stepwise A3 in bars 10 and 12, the printed 1-2-1-2 at the top, and a single half note then two simultaneous notes in bar 13.
* System 4 changes to treble before bar 15. The first ending (16) and second ending (17) differ. In bar 17 the lower ledger line and bottom line give C4 and E4, followed by a half rest. The 4 and 2 fingering is inferred for this bench. The A flat in bar 18 applies through the bar.
* System 5 returns to bass halfway through bar 21. Only G3 carries from bar 22 into the final chord.

Only bar 17 has a physical lower-staff runner here. It reads actual score pitches and uses a separate fixed ascending A2–E5 keyboard section with C4 at x=0 and E4 at +47 mm. A surveyed x position maps to the canonical projected column. The controller puts index on E4 and ring on C4, with no inversion of target MIDI numbers. At 900 ms/eighth the onsets target 1.350 s, releases 4.950 s, then rest to 8.550 s. The entire rest is simulated. Earlier right-hand and reflected drill targets remain separate. Shared positive winding is an assumption requiring real calibration. Each trial has one 18-motor arm, passive support, 7 mm setback, front rail and bed. No joint feedback, contact sensor or extra actuator was added.

## Controller

Three coherent, validated observations of the first little-finger descent at −30, −10 and +10 ms estimate a smoothed marker height. Missing, stale or implausible measurements latch an abort. The age-dependent deadband and bounded gain use calibrated millimetres and the trial clock only. This is an empirical proxy for later approach variation. It is vulnerable to a shared calibration bias. The gain freezes for the phrase and does not observe an actual key onset. Existing visual authorization and release gates remain in force.

On reference 20313300 the previous worst 44.5 ms error included a late B4 and the following dyad. Phase-only and wrist assistance failed. The smaller 55 mA load still missed timing and the 118 mA variant produced 22 contact spans for 20 notes. At 92 mA (load2) thumb M10 and M11 receive 85% and 100%, index and ring receive 100% and 48% before final scaling. A smooth request rises between −63 and −28 ms and decays from +25 to +90 ms. In the isolated chord there is no prior descent, so load2 uses fixed smaller pickups of 22% and 30% on index and ring, in addition to the existing measured approach adjustment. All are manual control settings. The original 142-note matched run used a different profile and was not rerun.

## Lower-staff outcomes

The initial fine profile passed 2/4 on 20313400–01. The two failures on 20313400 were both recovered by load1 and load2. On the frozen load2 trials 20313410–11, reference20 passed both and stackHi40 failed both. All four produced C4 and E4, two actual releases and two uninterrupted spans. Ring holds on the failures were 3579 and 3578.5 ms, below the 3580 ms floor. With only two independent mechanical seeds, these observations cannot isolate a causal effect of camera delay. The earlier unsafe abort and unloading cases remain unresolved.

The tail5 follow-up delays only the isolated ring motor's release ramp by 5 ms with unchanged score timing. Matched 20313410–11 improved to 4/4. Fresh 20313420–21 passed 1/4. Each of the three failures had a one-physics-step interruption in index contact near attack. Both 20313420 trials also split ring contact and exceeded the hold tolerance by 1 ms. The successful 20313421 reference trial had 4.5 ms maximum event error and 5.5 ms maximum hold error. Across these eight runs the peak force was 1.544 N, peak current 0.646 A or less, maximum penetration 0.686 mm or less, with zero clipping or slack. Mechanical margins and rest compliance here are simulated only. Next address contact continuity before changing release again. All 46 trials and all 318 regression test results were checked. No hardware, full accompaniment or two-arm result is implied.

## Shared phrase outcomes

For 20313300–01, each paired with reference20 and stackHi40, load2 passed 4/4 right and 4/4 reflected, versus 0/4 per side at ec0c578. Each side played 80 pairs across those four simulations. Maximum event error was 16 ms, maximum hold error 18.5 ms, peak force 2.491 N, peak current 0.6424 A, maximum pad intrusion 0.9855 mm and maximum joint excursion 0.00404 rad. The mirrored seeds here intentionally share errors.

For the independent screen, right 20313500–01 and reflected 20313510–11 sampled different geometry, spring, downweight, driver and centroid noise realizations across sides. Calibration stayed fixed and delays were still 20 and 40 ms. Each side passed 1/4 with 64 actual pairs over four runs. Both reference failures aborted at 4811 ms after four pairs on missing readiness, with no recorded post-off contact. A complete right run missed hold by 0.5 ms beyond tolerance. All three pad failures occurred on the little finger at m11 entry (1.0011, 1.0271, 1.1309 mm). No clipping or slack in either screen. The common controller needs better approach control for this transfer and a study of the fifth attack's visibility before promotion. This remains an isolated phrase test, separate from the actual left score.

## Reproduction

Run from training with unused directories and the existing MuJoCo environment. The paired comparison and original lower-staff tests use 2430935. The tail5 option was added in 2f2d9ed. A separate sparse source archive of 2430935 reproduced a success and failure for LH 20313410 exactly except runtime fields. The CSV includes all development runs and failures, including the repeat of the selected development case.

```powershell
python -m openhand_rl.candeur_duet out/match --segment phrase --seed 20313300 20313301 --base reference stackHi --shape load2
python -m openhand_rl.candeur_duet out/leftmatch --mirror --segment phrase --seed 20313300 20313301 --base reference stackHi --shape load2
python -m openhand_rl.candeur_duet out/right --segment phrase --seed 20313500 20313501 --base reference stackHi --shape load2
python -m openhand_rl.candeur_duet out/left --mirror --segment phrase --seed 20313510 20313511 --base reference stackHi --shape load2
python -m openhand_rl.candeur_duet out/score --segment lh17 --seed 20313410 20313411 --base reference stackHi --shape load2
python -m openhand_rl.candeur_duet out/tail --segment lh17 --seed 20313410 20313411 20313420 20313421 --base reference stackHi --shape tail5
python -m openhand_rl.survey_audit out/summary.csv 'pulse-*/*.json'
python -m pytest -q (Get-ChildItem tests/test_reduced18*.py).FullName
```
