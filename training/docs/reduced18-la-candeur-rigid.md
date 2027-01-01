# La Candeur | Rigid front-rail survey and chord loading

## What worked once

The earlier 20312711 stackHi40 installation played all 142 right-hand attacks in one uninterrupted simulation with the experimental return profile. The same fixture stopped at 132 pairs with the 77b152f survey. Both runs have identical first 244 events and 122 contact spans. The new run has 284 weighted-key events, 142 spans, zero late contacts, zero slack steps and zero clipped requests. The two opening traversals use detached 160 ms targets (158–173 ms observed) on a 900 ms eighth clock. Bars 9 and 11 have 887–896.5 ms holds. The two C5/E5 dyads measured 7197.5/7191 and 7198.5/7192 ms. Both onset skews were 4.5 ms and both release skews 2 ms. The source remains the 1851 Paris Benoît aîné edition, plate 410 B, BnF scan IMSLP 888592 p.3. No score changes or resets.

The maximum absolute event error was 14 ms against 20 ms. Peak force was 2.4815 N against 4 N and peak current 0.640 A with unchanged per-axis limits. Joint excursion past the modeled limit reached 0.004394 rad against 0.005. The little pad at 130124 ms reached 0.993016 mm penetration against 1 mm. Only 0.006984 mm remained. Minimum inter-finger gap was 1.618 mm and minimum case gap 3.557 mm. These margins depend on uncalibrated simulation parameters. This is a reused development fixture. Full legato, the rest of the piece, safe stopping and hardware performance remain open.

## Physical and observation assumptions

The same 7 mm mount, front rail and bed, 18 current requests, local driver, strict scoring and fixed three-view calibration remain. Eight painted disks of diameter 11 mm sit on the existing flat 35 mm-high rail, 5 mm below nominal key rest. Centers are at x = −115, −92, 84, 111 mm and y = −14 and −28 mm. The 30 mm deep face leaves at least 2.5 mm at its edges and 3 mm between rows. This assumes a rigid, surveyed rail with negligible paint thickness. Independent per-dot XY registration error is uniform within ±0.08 mm per axis for the run. Shared camera or rail survey bias can escape these checks. A flexing keyboard, lighting, paint identification and actual camera noise need bench validation.

Only the direct semantic provider consults opaque geometry to test first-hit visibility of every sampled disk pixel. It drops partial disks and returns measured centroids with 0.08 native pixel standard deviation and 1/8 native pixel quantization. The fine variant samples rail regions at 640×320 in the same field of view and preserves the 320×160 fingertip stream. It needs 96 pixels per dot versus 24, with coordinates converted to the original calibration units. No hidden key state or plant geometry enters the control law.

Each eligible center needs at least two views. Both banks need at least two reconstructed dots each, with both rows represented overall. Checks include nominal position within 1.5 projected pixels, reprojection within 1 pixel, 2 mm point position, 1.5 mm height range and 1.5 mm pair distance agreement. All eligible points participate. At capture 130020 ms the old observations had a 1.76672 mm height range and still fail the original estimator. The new run observes 8+8+2 centers there. Unit tests cover a valid old capture, original rejection, bank loss, row loss, and distance/height disagreement.

| Static projected layouts, 300 each | All views | Without oblique | One mark hidden |
|---|---|---|---|
| Original | 294 / 0.913 | 284 / 0.913 | 298 / 1.081 |
| Eight disks | 294 / 0.378 | 276 / 0.573 | 294 / 0.497 |
| Eight disks, fine | 300 / 0.240 | 300 / 0.249 | 300 / 0.254 |

Cells show accepted count and largest absolute rest-height error in mm among accepted estimates. Masks reuse each layout. The static projection audit excludes moving occluders. Dynamic trials use the physical first-hit test.

## Controller and failure records

The scheduled approach estimator uses timestamped, filtered marker observations. In each long chord, both preceding observed index approaches contribute trim divided by one plus estimated error. Their sum adjusts the current shaping amplitude by at most ±15%. The return profile reduces M1 approach by a nominal 30 mA and adds 25 mA to M5 loading before downstream scaling. This is manual control design. The isolated chord lacks the preceding approaches. On the matched 20312711 stackHi phrase the rigid, relay and return settings produced 22, 21 and 20 spans for 20 pairs respectively. Only return passed. A sparse Git archive at d6f5cc1 independently reproduced the rigid failure and return success exactly apart from two runtime fields.

Fault injection obscures a bank at −130, −110 and −90 ms relative to m11 entry in the isolated phrase. All nine runs fail musical acceptance. With no additional lift all three produced B4 recontact, including 25 ms in the matched phase. Ramping an additional negative M11 request over 75 ms removed that thumb recontact at both 85 and 60 mA. At −110 ms the 85 mA option caused ring bend 2 excursion of 0.005097 rad. The 60 mA maximum was 0.004763 rad. At −90 ms a little-finger F5 contact still occurred at 15722–15753 ms after the 15700 ms abort with no new onset. The integrated success used return with its rejected 85 mA fault branch dormant. Fine uses the 60 mA alternative. Neither qualifies for safe unloading.

## Paired tests

Each four-run row uses two unique seeds under reference20 and stackHi40. The 142-note trial is separate. Independent here refers to held-out fixtures, with the same simulator and scoring code.

| Profile | Fixtures | Isolated chord | Bars 9–12 |
|---|---|---|---|
| return | matched 20313000–01 | 2/4 | 0/4 |
| return | fresh 20313100–01 | 0/4 | 0/4 |
| fine | matched 20313000–01 | untested | 2/4 |
| fine | fresh 20313210–11 | untested | 0/4 |

At 320×160 the matched 20313000 phrases aborted after 10 and 12 pairs on survey faults. Both passed at higher resolution. Both 20313001 high-resolution runs still failed timing, holds and synchrony with up to 51.5 ms onset error. Fresh return phrases had 4, 20, 20 and 12 pairs including visual readiness, extra contacts, penetration, late timing and survey failures. Fresh fine phrases all produced 20 pairs, with 20, 21, 22 and 22 spans. All failed at m11 little F5, penetration 1.006–1.036 mm at 15723–15724 ms. The next control experiment should address M7 approach energy before m11 entry and index contact splitting while tracking B4 and chord delay separately. No profile promoted.

## Reproduction

Run from training with the existing MuJoCo environment and unused output paths. Source d6f5cc1 for the initial controller and 5a79be7 for fine. All 37 records including nine injected failures are indexed in reduced18-rigid-results.csv. The 301 reduced18 regression tests passed.

```powershell
python -m openhand_rl.candeur_duet out/link --seed 20312711 --segment complete --base stackHi --shape return
python -m openhand_rl.candeur_duet out/test --seed 20312711 --segment phrase --base stackHi --shape rigid relay return
python -m openhand_rl.candeur_duet out/match --seed 20313000 20313001 --segment phrase --base reference stackHi --shape return fine
python -m openhand_rl.candeur_duet out/key --seed 20313000 20313001 --segment chord --base reference stackHi --shape return
python -m openhand_rl.candeur_duet out/new --seed 20313100 20313101 --segment phrase --base reference stackHi --shape return
python -m openhand_rl.candeur_duet out/fresh --seed 20313100 20313101 --segment chord --base reference stackHi --shape return
python -m openhand_rl.candeur_duet out/extra --seed 20313210 20313211 --segment phrase --base reference stackHi --shape fine
python -m openhand_rl.candeur_fault out/abort --phase -130 -110 -90 --lift 0 85 60
python -m openhand_rl.rail_audit out/fine.json
python -m openhand_rl.survey_audit out/results.csv 'frame-*/**/*.json'
python -m pytest -q (Get-ChildItem tests/test_reduced18*.py).FullName
```
