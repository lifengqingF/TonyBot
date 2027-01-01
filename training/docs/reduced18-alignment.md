# Left alignment, solver sensitivity and right bar 13

Frozen 490703a profiles, 61011a3 instrumentation. Direct calibrated three-view observations, 18 current requests, existing mixed caps and SSI approximation. Same 7 mm setback, case, rail, key geometry, 900 ms/eighth. Manually parameterized, no weight training. No hardware, RGB or safe stop qualification. Keep strict ±20 ms event and hold errors, 20 ms chord skew, uninterrupted spans, 4 N, 1 mm, .005 rad, all drive and collision gates.

## Triads

Inferred 5-4-2 and 5-3-1. In canonical coordinates C3 is 47 mm from surveyed E3. From 1020 to 1460 ms the controller compares the triangulated little marker with this lateral target and extrapolates the last 20 ms velocity over measured packet age plus 20 ms. It limits velocity to ±.12 m/s, M8 change to 4 mA/sample and trim to 12 or 24 mA. The M11 approach sheds up to 39 mA and M7/M3 release ramps extend from 146 to 178 ms. These changes were tested together. Marker position is a proxy for pad centre. The approach retains the original individual vertical velocity correction.

Matched reference 20313700 eliminated m1 D3 touches for both trims but left 30 spans. M2 thumb return slack persisted. Freeze smaller trim8. Two new seeds 20313800/01 crossed with reference20 and stackHi40 (mechanics and latency co-vary). Each run produced three physical pairs. Each profile 0/8 strict. For padA → trim8, wrong-key contacts 3 → 1, joint violations 3 → 0. M1 trim8 had 9–12 spans, m2 4–8. All eight trim8 trials missed event timing and hold despite a previous different padA sample meeting m1 timing. Worst 185.5 ms, 3.093 N rounded up, .645 A, .897 mm pad, .004801 rad joint, 6.744 mm finger clearance and 2.504 mm case clearance rounded down. No slack in these fresh triads. No linked attempt.

## Resolution

Identical applied current at every .5 ms control tick replayed on independent MuJoCo plants through 1650 ms. The .5 ms shadow matched original qpos exactly. Count only intended front-surface pairs during 1050–1650 ms. The finer plants hold each current through two or four steps and tighten solver tolerance from 1e-8 to 1e-12. Their trajectories can diverge. These shadows do not affect decisions and cannot earn passes.

| ms | padA spans | max gap µm | trim8 spans | max gap µm |
|---|---|---|---|---|
| .5 | 28 | 19.10 | 30 | 15.83 |
| .25 | 44 | 7.42 | 45 | 6.05 |
| .125 | 71 | 5.26 | 85 | 5.73 |

Positive geometric gaps persist in simulation, but shrink and split more often. This does not establish physical bounce or convergence. Further isolate contact regularization and sample resolution. No debounce applied.

## Repeated C3

Retain the optical return gate and 190 ms conservative release audit, including its flags for separate intended contacts. Compared to watch/short the second M7 pickup changes from 59 ms plus 42 mA to 95 ms plus 12 mA. The optional higher preload changes both linear branch rest lengths from −4.8/k to −5.2/k m. No active co-contraction. Unmeasured linear springs. No change in scheduled onset. Only articulated variants target a first release 100 ms early. 20313710 development, 20313810 fresh in reference20 / stackHi40 order.

| Shape | OFF → next C3 span ms | Second onset error ms | Peak C3 normal load N | Slack steps |
|---|---|---|---|---|
| watch |100.5 /119.5|109 /129.5|3.381 /2.831|38 /36|
| slow |112 /131.5|129.5 /150|2.101 /2.160|0 /0|
| short (articulated) |100.5 /119.5|9 /29|3.248 /2.782|38 /37|
| gapSlow and gapHigh (articulated) |112 /131.5|29 /49|2.069 /2.251|0 /0|

Evaluator sums normal force on C3 from next contact through 8950 ms. Pressure per area is unknown. Slower profiles trade line tension margin for extra delay and discontinuity. Higher preload gave no useful improvement. All stress runs brushed D3. No safe minimum established. Even with alternative timing only reference short passed the musical check and it failed mechanics.

## Two voices

Isolated RH m13 from the same 1851 Paris Benoît aîné BnF scan fixture (plate 410 B, IMSLP 888592), source 0846555. Load both voices in absolute onset order including the two eighth rests in the lower line. Upper G5 and F#5 each require 3600 ms, lower Eb5 D5 C5 each 900 ms twice. The first 5 is printed, other fingers inferred. Black-key columns use piano geometry. Require existing raw lateral permission and measured marker y at least the raised key front (55 mm), a necessary planning proxy only. No privileged key state. Three development approaches on 20313820 each produced G5 only. Voice1 also brushed F5. Voice2 and voice3 landed G5 15.5 ms early but aborted at 2111 ms and held for only 878.5 ms. At last observation Eb5 marker y was 31.82–32.11 mm. The shoulder/elbow experiment 6fcad7c adds a scheduled M15 −70/−130 mA with M13 +82% of its magnitude while holding G5.

Fresh 20313821 paired reference20 and stackHi40 produced final y 31.76/31.77 mm on voice2 and 31.93/31.95 on the larger correction. At most .18 mm indicated movement is below practical optical uncertainty. All six failed readiness, each with just one G5 pair and no lower note. This is a measured planning shortfall of about 23 mm, not a bound on every possible pose. Next evaluate a bent-arm neutral registration with forward travel and matched passive support while checking the rail and white-key reach before attempting the coupled gesture. Prior RH 142-note benchmark remains separate.

## Reproduction

44 trials including the two instrumented m1 repeats, 92 actual key pairs and 0 strict. Independent sparse Git archive of 61011a3 training/openhand_rl and dist reproduced both solver rows exactly except elapsed/provider times. 330 reduced18 tests passed. Run from training with unused output paths. CSV reads archived align-* directories only.

```powershell
python -m openhand_rl.candeur_duet dev --seed 20313700 --segment lhA lhB --shape trim8 trim16
python -m openhand_rl.candeur_duet c3 --seed 20313710 --segment lhCC --shape slow gapSlow gapHigh
python -m openhand_rl.candeur_duet solver --seed 20313700 --segment lhA --shape padA trim8 --resolution
python -m openhand_rl.candeur_duet pair --seed 20313800 20313801 --base reference stackHi --segment lhA lhB --shape padA trim8
python -m openhand_rl.candeur_duet resetstudy --seed 20313810 --base reference stackHi --segment lhCC --shape watch short slow gapSlow gapHigh
python -m openhand_rl.candeur_duet voices --seed 20313820 --segment voices --shape voice1 voice2 voice3
python -m openhand_rl.candeur_duet reach --seed 20313821 --base reference stackHi --segment voices --shape voice2 reach13a reach13b
python -m openhand_rl.align_audit replay.csv
```
