# Isolated D5, physical approach and settling

This study follows reduced18-rebound.md. That report's time78 overlap passed 4/4 development and 8/8 fresh (tied pairedG on the fresh set). The earlier isolated d5q passed only 1/16 among the development profiles, then 0/4 held-out. Those fixtures now serve as development only. This study uses index13, the actual D5 target of right-hand measure 13 of the 1851 BnF fixture. Scheduled on at 6800 ms, off at 7700 ms. The missing upper/lower notes are deliberate omissions from this drill. No claim of playing them concurrently.

## Control boundary

Same long differential, passive mechanics and 7 mm mount, case/bed present, no reindexing, same 18 physical motor-current requests. No exact key, joint, tendon, contact, force or plant pose inputs. Fixed projected image recognition semantics from the direct three-view simulator, temporal checks and visibility gates unchanged. Raw optical permission must pass before these trims. The measured index marker must be at y ≤46 mm, z ≥64 mm on admission. All original timing (±20 ms), hold (±20 ms), span, wrong-pad, compression (1 mm), force (4 N), joint (.005 rad), slack and current gates remain in force.

Index velocity uses two observations 40 ms apart. Bound velocity to ±100, ±200 and −750 to +250 mm/s in x, y and z. Extrapolate to receipt plus 2 ms assumed actuation allowance. This is not a claim of hardware WCET. M2 tracks the −23.5 mm surveyed column with a 3.4 mm offset that fades through flexion. Maximum request slew for this extra command is 0.23 mA per ms. Oldest accepted capture-to-receipt delay 45 ms, lateral request target decays after 30 ms without a new receipt. The previous approach to the stackHi40 target drifted as far as x ≈−28.7 mm during hold. Contact with C5 was a pad brush without a C5 event.

A 6620 ms marker capture sets a bounded short M1 pulse scaled by estimated height above the 40 mm key plane and downward motion. Estimated depth scales M17 support through the strike. Both pulse starts are constrained by the actual receipt and a 2 ms allowance. At 6620 the marker is still close to stationary. The two second-stage profiles use an additional 6660 exposure for up to ±6 mA correction as the finger starts descending. At 20/40 ms delay this is actionable at 6682/6702 ms, only about 32/12 ms before typical maximum pad penetration. No true contact clock is used. All currents are manual profiles. No new learned weights.

## Development

At 7c0627d, seed 20314900 crossed with reference/stackHi and 20/40 ms, d5q 0/4. The additional 12 mA M2-only aimD screen removed the earlier C5 brush but was still 41.5–57.5 ms late, 0/4. loadD (36 mA M1 plus 18 mA M17 nominal magnitudes) passed both 40 ms fixtures but 20 ms cases reached 1.023 and 1.009 mm penetration. driveD at 58/30 mA failed all four with split spans, slack and excess holds. Independent sparse 7c0627d replay of loadD reference matched both the failed 20 ms and passing 40 ms trials except for runtime.

At 9628d50, repeat both seeds 20314900/01 under reference and stackHi with 20/40 ms, holding the given mechanics and noise fixed across delays. Four d5q replays of the first screen are intentionally repeated, not additional independent evidence. d5q 0/8, softD 6/8, firmD 6/8. Both candidates removed both C5 brushes. SoftD uses nominal M2/M1/M17 adjustment limits 14/24/16 mA before the height multiplier and small speed correction. FirmD changes only the nominal M1 pulse to 30 mA. SoftD chosen for the smaller maximum penetration (1.0162 versus 1.0368 mm) and hold error (11 versus 19 ms). SoftD worst case onset +17.5 ms, peak force 2.368 N, M1 peak .500 A, RMS .140 A. Neither trial group clipped or went slack. The softD failures were both reference 20314900, with 1.0112 and 1.0162 mm at 6715 and 6715.5 ms. Both are real failures under strict scoring. A 1.429 mm simulated index-middle pad gap at 6545 ms on stackHi40 is a caution for manufacturing and cannot be verified by a marker centre alone.

## Reproduction

Native Python environment from training. Main screen uses 7c0627d, cross 9628d50, frozen transfer ad36842. Existing outputs are exclusive. Read the archived results with index_audit. Each archived record includes calibrated projections, trial metadata, actual events, contact spans, drive peaks and gate labels. The summary CSV reports every run. Tests check actual M1/M2/M17 changes, optical authorization and delayed speed activation, plus prior case and overlap coverage.

```
python -m openhand_rl.descent_screen screen dtest d5q aimD loadD driveD
python -m openhand_rl.descent_screen cross dcross d5q softD firmD
python -m openhand_rl.descent_screen transfer dfresh d5q softD
python -m openhand_rl.index_audit index-summary.csv
```

## Independent transfer

At ad36842 two unused seeds 20315000/01 were crossed with reference and stackHi mechanics and 20/40 ms delay. Each cell uses identical mechanics and detector noise for the two controller comparisons. There are two independent seeds, not eight. Separate sparse replay of the earlier softD 20314900 20 ms reference failure and stackHi pass reproduced both records exactly except runtime. All 379 reduced18 unit tests passed.

|Control|Strict|C5 touches|D5 physical pairs|Worst absolute onset / hold error|Peak force|Peak compression|
|---|---:|---:|---:|---:|---:|---:|
|d5q|0/8|2/8|8|64 / 51 ms|2.034 N|.908 mm|
|softD|6/8|0/8|8|22 / 17.5 ms|2.340 N|1.00925 mm|

Every softD run had one continuous intended pad span, zero clipping and zero slack. Peak M1/M2/M17 .500/.068/.3586 A, M1 RMS at most .140 A, peak M1 margin .175 A to its model cap. Peak line 26.765 N, below the existing 28.54 N planning load case. Max joint excess .001954 rad. Case gap ≥10.477 mm. Smallest finger gap .9723 mm between middle and index at 6535.5 ms on stackHi40 seed 20315000. This is before optical admission and before the extra M2 trim, also present on d5q. Do not infer reliable sub-mm clearance from camera estimates. No physical hardware qualification.

Both softD failures are seed 20315000 reference. At 20 ms D5 triggered 20.5 ms late and pad compression peaked at 1.00925 mm at 6714.5 ms. At 40 ms D5 triggered 22 ms late with .9905 mm peak compression at 6715 ms. The latter 6660 capture became actionable at 6702, only 13 ms before maximum compression. Even a full 18 ms speed correction ramp would finish after the peak. The failure at lower latency also rules out transport delay as the sole explanation. Calibrate earlier hand height and improve preflight separation before increasing pickup. No lowered gates or timing forgiveness.

Keep the unmodified time78 benchmark and the prior exact stock142 evidence under reduced18-rebound.md. Neither full sequence was rerun this round. The D5 result does not qualify the loaded G5+D5 or the full bar. The prior camera-loss residual touch remains unresolved. This 56-record study includes the four repeated d5q controls and all rejected profiles. No new hardware, live registration change, transfer or deployment.
