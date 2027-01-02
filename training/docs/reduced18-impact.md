# D5 impact and resistance ambiguity

## Isolate impact from activation

Retain digit48 loaded G5 and D5 setup. No Eb5, no score remapping. 1851 BnF clocks 5000–8600 and 6800–7700 ms. Unchanged long differential, passive balance, rail, bed, 7 mm setback, mixed 18 SSI limits, M4/M8 and yaw positioning. A successful trial still needs full uninterrupted intended contact, ±20 ms events and holds, pad ≤1 mm, force ≤4 N, joint excess ≤.005 rad, no wrong touches, slack or clipping. Controller sees the measured index marker after optical permission, not key depth, true pad velocity, force or fixture data. No encoder supplied to the policy. Current tracking remains in the driver.

Development on the 20315500 matched pair. Start a negative M1 trim after the 6620 ms index exposure and actual receipt +2 ms, no earlier than 6650. Ramp over 33 ms. Amplitude scaled by projected height and vertical speed, bounded to .88–1.12 of 22 mA (coast48) or 45 mA (soft48). Recover over 44 ms starting 6710. A separate easeIn48 attempt keeps the 45 mA brake, restores over 23 ms and moves the existing 55 mA settling ramp 15 ms earlier. All leave the score clock fixed. No changes to M7 pickup or D5 release.

The impact audit samples each .5 ms from 6600 through 6850, never passed to control. On the first pad-contact tick, shaft speed and rotor kinetic energy (6e−6 kg m²) are pre-step values. Closing speed is a backward gap difference, including deformation and key motion. Differential spring energy assumes fixed total extension in each opposed pair with no friction or stroke loss. It is not measured energy recoverable on hardware. Full spring energy includes common preload. Use M1 speed, closing, rotor and differential estimates in reduced18-impact.csv. The inherited pad_mJ trace is only a nominal spring proxy. Timing cost and extra diagnostic fields aside, digit48 reproduced both previous head-transfer evaluator outputs.

| Brake | First touch ms | Closing mm/s | Rotor mJ | Differential mJ | D5 spans 46 / 54 | D5 onset error ms 46 / 54 | Max D5 pad mm | Strict |
|---|---:|---:|---:|---:|---|---|---:|---:|
| digit48 | 6715 | 836 | 5.357 | 2.610 | 4 / 1 | −33 / +11.5 | 1.0043 | 0/2 |
| coast48 | 6717.5 | 797 | 4.851 | 2.489 | 3 / 1 | −25.5 / +47.5 | .9870 | 0/2 |
| soft48 | 6720 | 757 | 4.330 | 2.332 | 1 / 1 | −8 / missed | .7603 | 1/2 |
| easeIn48 | 6720 | 757 | 4.446 | 2.351 | 4 / 1 | −24.5 / +24 | .7616 | 0/2 |

A gentle first contact and subsequent continuous loading are distinct problems. The early plateau brought the heavy key back but brought back the four light-key spans too. The old 46 g soft48 pass is a development result only.

## Calibration before playback

Commissioning probes on new 20315600 reference mechanics, separately registered D5 downweights 46, 50 and 54 g with identical other parameters. Repeat at 20 and 40 ms camera delay. The external head has fixed 8 ms latency and is removed for dynamic runs. All six probes finished with 426 valid captures, one contact and no note. Keeping the installed optics and dynamics fixed across the pairs is a controlled test, not hardware validation.

The frozen 2691c4b rule is unchanged. Installation JSON files contain only delta, noise scale, residual, uncertainty margin and predicted relative class. Each is named by its content digest. The separate provenance.audit maps source paths and hashes for the evaluator only. No seed, target class, downweight or raw trace enters the configuration. Estimates are quarantined. No policy consumes them. Timed trials for this comparison use the same digit48 or soft48 controller across all three loads.

| D5 g | Optical difference mm 20 / 40 | Frozen output | digit48 onset ms 20 / 40 |
|---|---|---|---|
|46|+.902 / +.960|earlier|−31 / −32|
|50|−.022 / −.019|later|−19.5 / −23.5|
|54|−.012 / −.011|later|+24 / +16|

The rule predicts relative order between 46 and the other two. It does not resolve 50 vs 54. Noise scale .028 mm and allowance ±.100 mm exceed that pair's differences (.010 and .008 mm). No automatic abstention fired, since both lie well below the existing .20 mm boundary. Yet their dynamic response differs by 43.5 and 39.5 ms and the error signs disagree. Reject signature-guided timing. A larger active probe would require new fault and clearance validation. No conversion from millimetres to timing gain is supported.

Both new dynamic groups 0/6 strict. With digit48 there were six D5 pairs, but only two continuous index spans out of six trials. soft48 reached five continuous contacts with four actual D5 note pairs, missing both 54 g note-ons. At 46 g and 20/40 ms the D5 onset errors were −12/+0.5 ms, at 50 g +22/+39.5 ms. At 40 ms G5 was already 23.5 ms late before D5 control. In these six matched cases maximum D5 pad travel fell from 1.034 to .831 mm, whole-run maximum to .987 mm, and peak force from 3.155 to 2.627 N. M1 peak .500 A, all-axis minimum modeled current reserve .0126 A, gap ≥1.588 mm. No clip or slack. On the separate prior 20315300/01 reference20 and stackHi40 conditions, soft48 passed 0/4 and triggered 43.5–68 ms late. These old samples used the standard evaluator without extra energy traces. Their baseline digit48 was 1/4 in the previous front-fresh screen.

Keep digit48 and time78 as references. Low impact alone cannot supply the heavy-key follow-through, and a single low-current probe cannot discriminate near-static responses at the 50/54 g boundary. Next consider a second bounded commissioning load with a separately checked reversal and measured displacement envelope before any change to the controller. Previous loaded trip contact persisted for ~73 ms. No new stop claim. The optical head is simulated and only for commissioning. Earlier stock142 verification was not repeated.

## Record and reproduce

24 scored continuous trials (one development success, no transfer success) plus six commissioning records, all retained. 403 reduced18 tests passed. Use new paths from training. The 50 g override is confined to the D5 physical fixture. The optPlay runs do not instantiate the commissioning head. The previously recorded held runs are not fresh samples.

```
python -m openhand_rl.descent_screen development impact digit48_46 digit48_54 coast48_46 coast48_54 soft48_46 soft48_54
python -m openhand_rl.descent_screen recovery impact easeIn48_46 easeIn48_54
python -m openhand_rl.descent_screen probes optProbe headA_46 headA_50 headA_54
python -m openhand_rl.installation_signature probes estimates
python -m openhand_rl.descent_screen baseline optPlay digit48_46 digit48_50 digit48_54
python -m openhand_rl.descent_screen gentle optPlay soft48_46 soft48_50 soft48_54
python -m openhand_rl.descent_screen old frontcheck soft48
python -m openhand_rl.impact_audit scored.csv impact-dev impact-ease impact-old opt-speed opt-soft
python -m openhand_rl.probe_audit probes.csv opt-probe
```

Local incremental prerequisite 019363f0bdedcbc0317da72bddd0456839731db7.
