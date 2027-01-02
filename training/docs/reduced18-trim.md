# Wrist payload and static M1 adjustment

Keep the original long build. This round added 36 from-start executions (16 factor runs, 12 loaded adjustments and 8 air diagnostics). The 44 rows in reduced18-trim.csv include 12 archived conditions and four repeat checks in the corresponding rows. These are matched diagnostics, with no independent qualification or controller training. The unchanged soft48 policy receives the three-view observations. No instrument or offline tension label commands a motor. The 18 motor caps, fixed 7 mm installation, rail and original score times and gates remain in force.

## Factor comparison

All four cells retain the prior base guide. Base and pair reuse the six nominal beam-fresh and six beam-pair cases. Replaying each on the two previously passing base fixtures matched all four archived contact lists, key events, motor and drive summaries, pad peaks, limits, gaps, forces and impact/threshold traces. Only the mass and compliance cells are new six-condition blocks. Each uses loads 46/50/54 g. Fixture A is 20316000 with 20 ms age, B is 20316001 with 40 ms. The age effect is inseparable from fixture here.

| Outlet change | G5 peak pad A / B mm | D5 onset error A ms | D5 onset error B ms | Strict |
|---|---|---|---|---|
| None | .978636 / .874926 | -17, 9, 68.5 | -8, 26, 124 | 2/6 |
| 1.2 g plus its inertia | 1.006443 / .890124 | -18, 7.5, 65.5 | -9.5, 24, 111.5 | 0/6 |
| Axial compliance only | .978643 / .874929 | -17, 9, 68.5 | -8, 26, 124 | 2/6 |
| Both | 1.006445 / .890126 | -18, 7.5, 65.5 | -9.5, 24, 111.5 | 0/6 |

At A the 50 g case lost its 0.02136 mm G5 margin. At B the 46 g D5 hold grew from 919 to 920.5 ms, failing by 0.5 ms. The mass-only finite differences in G5 compression are approximately 0.0232 and 0.0127 mm/g over this one increment. Compliance alone contributed under 0.000007 mm in these runs. The extra mass moved some late onsets earlier, but sacrificed both passing cases. These sensitivities are conditional on this installation, including fixed spring setup. No claim of universal linear response.

## Common preload

Remove both instrumented supports. Use the original stage2 4.4 mm spool and its existing pair of 0.75 mm/turn adjusters. Before operation, reference the same neutral digit and reel, seat both ferrules and move them equally relative to the 4.8 N CAD preload, then lock. No live resetting. Real setup would require a measured neutral jig, checking equal pull and return loads through reversals, locking against creep and verifying end clearance. Thread lead and available stroke remain assumptions.

At A each branch has series rate 1/(1/k + 1/12000), k = 1491.686 N/m. A quarter turn takes up 0.1875 mm per line and adds 0.249 N. At fixed geometry this cancels in the ideal differential reel torque. The two shared liner terms still change the nominal elbow, deviation and wrist bias magnitude by about 0.050 mNm each. Neutral elastic energy in the pair increases from 17.366 to 19.212 mJ. The friction model is phenomenological and does not automatically scale with common preload. We therefore separated ±15% drag sensitivity from ±1/8 turn setting error around +1/4 turn. Neither bound is measured production scatter.

| Turns | Drag ratio | Minimum return at reel N | D5 54 g error / hold ms |
|---|---|---|---|
| -0.125 | 1 | .163 | 66.5 / 838 |
| 0 | 1 | .289 | 68.5 / 835.5 |
| +0.125 | 1 | .414 | 68.5 / 835.5 |
| +0.250 | 1 | .538 | 68.5 / 835.5 |
| +0.375 | 1 | .663 | 68.5 / 835.5 |
| +0.250 | .85 | .632 | 65.5 / 838.5 |
| +0.250 | 1.15 | .464 | 123 / 779.5 |
| +0.125 | 1.15 | .340 | 123.5 / 779 |

All eight sampled settings were taut here. This is not a continuous tolerance guarantee. The two +0.125 cases also breached G5 pad travel (up to 1.00026 mm). Nonmonotonic small differences near the gate were retained. At stock and +0.25 the light gesture had two spans and held 927.5 ms. The medium passed both at +9 ms and 902 ms. Overall 2/12 strict and 0/8 heavy. The same presets at the bounded off-key rehearsal produced 8/8 no contacts or events, minimum sampled index clearance 4.070 mm and no slack. Air trials never count as music.

Across the 12 loaded cases M1 used 0.5 A peak of 0.675 A, about 0.1333 A RMS, 30 mNm peak modeled motor torque and up to 40.135 mNm dynamic cable reaction including rotor dynamics. This leaves only 0.365 mNm to the 40.5 mNm reference on reaction. Peak speed was 38.60 rad/s and payout 10.514 mm rounded up. M1 proximal pull reached 9.636 N and all-line peak 27.149 N. Retain the larger 29.56 N structural load basis and twice that for ideal reversal before safety factors. Maximum joint excursion 0.00338 rad, minimum finger gap 1.819 mm, maximum key force 2.817 N, no slack or clip. No hardware strength or continuous-duty inference.

The adjustment changes tension reserve more than musical timing. No tested setting met the full requirement. Do not promote, retune by weight, or spend new qualification fixtures on this preset. Preserve observed48 and time78, keep the 79 ms withdrawal concern open. Future development should isolate lower-speed earlier travel from friction in matched runs. No new spring mechanism, stock 142 replay, Eb5 or complete m13.

## Reproduction

~~~powershell
python -m openhand_rl.trim_screen factorsCopy factor
python -m openhand_rl.trim_screen loadedCopy trim
python -m openhand_rl.trim_screen airCopy air
python -m openhand_rl.trim_audit checks.csv
python -m pytest -q (Get-ChildItem tests/test_reduced18*.py).FullName
~~~

The audit reads archived groups under artifacts/reduced18. 440 tests passed. Increment prerequisite 866b9e2e3e5277b3ed58bbe25583d62ff7b56626.
