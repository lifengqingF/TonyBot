# La Candeur • m10 release into m11

Source and score audit are unchanged from [the written duet bench](reduced18-la-candeur-duet.md). The isolated m10 starts at 1.35 s. The four-bar run starts with m9 at 1.35 s and changes from the C5/E5 whole notes to F5 at 15.75 s. The same single fixed installation uses the 7 mm setback, front case and key bed. Targets remain 900 ms per eighth and 7200 ms per whole note. Onset, release and duration must each be within 20 ms and the two onsets and releases each within 20 ms of one another. One continuous span per intended pad, no stray contacts or recontacts. Existing joint tolerance 0.005 rad, 1 mm penetration, 3.1 mm cushion, 4 N summed load, slack and drive checks are unchanged. No target-clock, score, sensor, permission or collision edits.

## Mechanism and information boundary

In the c005b81 reference trace 20312820 the little marker fell from 60.34 to 40.94 mm between 15.700 and 15.740 s. Over the same exposures the ring marker rose from 37.72 to 55.26 mm, reaching 75.49 at 15.780 s. The original evaluator recorded ring_bend2 peak excursion near 15.773 s. At 40 ms delay the second image arrives after the transition. It cannot support a decision before the F5 attack.

The opt-in controller takes a 40 ms secant from calibrated three-view semantic marker positions at 15.600 and 15.640 s. For h = little minus middle height, compute v = (first h − last h)/40 in mm/ms. With s = little minus ring height in mm at the last sample, the fractional trim is clip(4(v − 0.025) + 0.04(s − 38), −0.20, 0.20). It modulates a short M7 dip beginning 64 ms before F5. Even the 45 ms maximum accepted delay leaves the packet available before this dip. Missing measurements at the deadline latch the existing halt. The estimates describe marker geometry with uncertain optical errors. They do not reconstruct joint angles or certify clearances.

The return pulse briefly reapplies positive M5 flex current during extension. Its ramp starts 41 ms before scheduled release, peaks 4 ms after, fades from +40 through +145 ms. Strong 75–100 mA pulses caused physical recontact on isolated probes. Later candidates use 33 mA and shift the descending edge of M5 and M1 by 5 and 2 ms respectively in the phrase. These are requested waveform offsets only. M17 transiently reduces downward support while a new pad approaches. The M7 scheduled dip is 39 mA with an additional bounded ±7.8 mA optical correction. The thumb uses an M11 dip plus a small lead and a delayed release edge before the chord.

An isolated chord has no previous B4. The probe averages index minus middle marker height at 1240 and 1260 ms, scales by clip((mean + 21.8)/0.85, 0, 1) and uses it for a short M1 pulse beginning at 1306 ms. Index commands also use the existing 0.88 scale. The sub-mm coefficient is a fitted simulation hypothesis sensitive to real measurement noise. Neither probe grants permission or operates on a failed packet. Both rely on existing per-finger alignment, synchronized captures, identity and stale checks.

All 18 channels remain limited to 0.675 A on M1/3/5/7/11/12/18 and 0.5 A elsewhere. No extra actuator or feedback from the evaluator. Per-pad compression maxima, first slack, joint excursions and individual events are logged only after physical simulation steps. The direct provider approximates recognized features. These are manual current experiments without learned weights, physical camera verification, guaranteed fault unloading or real piano qualification.

## Reproduction

Run from training with the existing native dependencies. Append the listed arguments to python -m openhand_rl.candeur_duet followed by a fresh directory name. Default condition is reference20 and stackHi selects 40 ms. [Per-run measurements](reduced18-handoff-results.csv) link to raw records with absolute timestamps, approvals, fault labels and measured key events. Paired conditions on one seed share a fixture. Only strict counts as passing.

| Directory | Revision | Arguments |
|---|---|---|
| shift-try | 06b96ce | --seed 20312820 --segment phrase --shape lift yield float |
| shift-chord | 06b96ce | --seed 20312810 20312811 --segment chord --shape lift yield float |
| shift-ease | 792fc85 | --seed 20312820 --segment phrase --shape glide drift brake |
| shift-rest | 792fc85 | --seed 20312810 20312811 --segment chord --shape glide drift brake |
| shift-probe | abd0454 | --seed 20312820 --segment phrase --shape p1 p2 p3 |
| shift-optic | abd0454 | --seed 20312810 20312811 --segment chord --shape p1 p2 p3 |
| shift-curves | 697554c | --seed 20312820 --segment phrase --shape curve1 curve2 curve3 |
| shift-iso | 697554c | --seed 20312810 20312811 --segment chord --shape curve1 --base reference stackHi |
| shift-lead | ea3ddee | --seed 20312820 --segment phrase --shape lead1 lead2 lead3 |
| shift-adjust | ea3ddee | --seed 20312810 20312811 --segment chord --shape lead1 --base reference stackHi |
| shift-isomatch | 4008a5b | --seed 20312810 20312811 --segment chord --shape handoff --base reference stackHi |
| shift-match | 4008a5b | --seed 20312820 20312821 --segment phrase --shape handoff --base reference stackHi |
| shift-isofresh | 4008a5b | --seed 20312900 20312901 --segment chord --shape handoff --base reference stackHi |
| shift-fresh | 4008a5b | --seed 20312900 20312901 --segment phrase --shape handoff --base reference stackHi |
| shift-bridge | 9c25fe8 | --seed 20312711 --segment bridge --shape handoff --base stackHi |

## Results

Initial screens on seed 20312820 identified the primary load transfer. Ring return current eliminated the original ring_bend2 excursion on all three first probes, but the two stronger approaches introduced tendon slack and the largest brake caused an extra E5 contact. Temporary wrist relief reduced penetration at first, then worsened it on the little finger. The second slew variant finally achieved a 0.937 mm maximum across all pads but B4 was up to 28 ms late. The thumb approach was advanced before freezing the candidate. Trials are retained even where all keys sounded despite a physical failure.

The frozen handoff at 4008a5b combines lead3 phrase timing with lead1 isolated gain. Thumb and little rises are extended by 20 and 24 ms. The thumb adds 24 ms of lead relative to curve2. Isolated-only correction uses the earlier normalized value divided by 0.20 and saturated again before a 75 mA pulse (66 mA after M1 scaling). This makes the active interpolation range only 0.17 mm. The screen exposes why that is overly sensitive.

* Reused isolated fixtures 20312810/811 recovered 4/4 from 0/4 at c005b81. Independent 20312900/901 isolated runs failed 4/4 despite two single contact spans each. C5 arrived 21/49/53.5/70 ms late (reference then stress for each seed). Estimated gain in these four rows varied from 0 to 0.855. This probe cannot be recommended for general use.
* Reused full phrases 20312820/821 recovered 1/4 from 0/4. All had 20 physical on/off pairs and exactly 20 spans. All four met timing, hold, synchrony and joint limits. The 820 reference passed with 0.941 mm peak penetration. The others failed only pad travel at 1.004 mm (index), 1.025 mm and 1.121 mm (little). All comparisons retain the original 1 mm limit.
* Fresh phrases 20312900/901 passed 1/4. The 900 stress run passed with 0.968 mm penetration. Its reference counterpart reached 1.175 mm at the little pad. Both 901 runs exceeded penetration (1.042 and 1.077 mm), event timing, hold and onset skew. Maximum event error reached 24.5 ms and onset skew 25 ms, while maximum release skew was 3 ms. Minimum holds were 877.5 ms for eighths and 7177.5 ms for whole notes. Peak force 2.843 N rounded up, maximum requested current 0.5544 A, minimum finger and case clearance 1.752 and 3.656 mm.
* All eight frozen phrases yielded exactly 160 matching physical pairs with 160 spans and no joint fault, wrong pad, case collision, recontact, slack or clipping. Across them the worst joint excursion fell to 0.004211 rad, below 0.005. Minimum gap 1.703 mm still leaves little manufacturing clearance. No broad robustness claim follows from two fresh fixtures, or from the single new stress pass.
* All 291 reduced18 tests passed. A sparse git archive at 4008a5b with training/openhand_rl and dist independently reproduced the matched 20312820 reference success and stress failure. The entire row matched apart from provider_s and elapsed_s. Exports contain no additional checkout or full training history. Source inventories in traces enumerate the working directory at serialization time and can include unrelated modules being staged separately. The bridge is selected only in the subsequent bridge run.

## Opening bridge

One extra development run uses the previous opening fixture 20312711 stackHi40 and 9c25fe8. Use --seed 20312711 --segment bridge --shape handoff --base stackHi. The first 122 attacks retain the detached 160 ms practice pulses and repeat order. The last G4 at 112.15 s is followed by the entire 3.6 s onset interval into m9. The base remains fixed. Current ramps rehome from 112.65 to 114.17 s, then the next group takes over at 114.4 s and starts the m9 approach at 114.49 s. It has a separate empty permission set, shares the tracker and uses absolute timestamps with no simulated state reset. Abort remains latched. Each of the eight m9 keys has the full 900 ms target. This does not include the m10 chord. Recreate the CSV with python -m openhand_rl.handoff_audit new-results.csv and run python -m pytest -q (Get-ChildItem tests/test_reduced18*.py).FullName in PowerShell.

The bridge failed 0/1 strict despite all 130 physical pairs, 130 permissions and 130 single spans. The first 244 events and 122 contact intervals exactly matched the archived time-fullstack run. Opening holds 158–173 ms, m9 holds 892.5–896.5 ms, maximum event error 14 ms. Peak load 2.278 N, peak current 0.640 A, no slack, clipping, collision or late contacts. Minimum finger gap 1.618 mm, minimum case gap 3.557 mm. Only the index C5 at 117.513 s exceeded pad penetration, reaching 1.019477 mm. Investigate measured M1 approach and real pad compliance before any speed increase. This single trial does not establish dependable playing. The full archive retains 58 trials with 23 strict passes across different stages and repeated fixtures. This mixed count is not a reliability estimate.
