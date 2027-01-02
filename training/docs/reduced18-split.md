# D5 response classes under held G5

Use the same long transmission, 7 mm setback, real simulated rail, 18 motor currents, 900 ms eighth clock, held G5 from 5000 to 8600 ms and D5 from 6800 to 7700 ms. No extra note or score change. Original ±20 ms, 1 mm pad, 4 N, .005 rad, single span, neighbor, drive, slack, contact and current gates apply. No sensor was added to the performance controller. The two-stage range head and quantized local tracked q-axis current are commissioning-only assumptions. There is no independent audio delivery measurement.

## Before playback

20315700 reference20 was reused for development. Six new runs changed only one M1 phase each, comparing with previously archived sustain-fresh. Gentle48 uses the soft48 timing and raises the optically scaled brake coefficient from 45 to 58 mA. The 46 g touch moved from 6721 to 6722.5 ms, rotor energy 4.402 to 4.156 mJ, two pad spans to one, onset -8.5 ms and hold 919 ms. This profile passed only the light case. Continuous48 retains the same soft pickup and adds 25 mA over 6728 to 6760, fading from 6841 over 60 ms. This is a universal control arm across all fixtures. Only the medium case passed. The heavy onset was still 32 ms late. No candidate tunes by load label.

20315800 and 20315801 are two new mechanical fixtures. Each has D5 downweight varied independently of the other parameters in a matched simulation, crossed with camera receipt ages of 20 and 40 ms. The same noise stream within a fixture and repeated tests at different delays are correlated. The head still has its own 8 ms transport. All 12 commissioning runs had one pad span and zero key events. The frozen 078ccbd displacement rule separated early, delayed and unresolved in 4 cases each. For resolved motion, high means at least two guard bands on the relevant side of the 0.25 mm boundary, limited means less separation. This confidence convention describes margin only. Two early responses were limited. Unresolved always has low confidence. All calibration attempts are excluded from music scoring.

Only response and confidence appear on each card. The harness checks provenance and physical eligibility externally. The policy cannot see fixture, seed, load, raw range, true motion, or the offline veto. The branch frozen in c4ee54a uses gentle48 for early, sustain48 for high-confidence delayed and soft48 for unresolved or limited delayed. Invalid input aborts selection. The fallback never escalates current because a lack of optical motion might reflect missed engagement. Each performance restarts from the beginning without the range head. This is a manually specified test, with no learned parameters.

## Fresh paired results

| Control | 46 g | 50 g | 54 g | Strict | Actual pairs |
|---|---|---|---|---|---|
| sustain48 | 2/4 | 4/4 | 0/4 | 6/12 | 24/24 |
| continuous48 | 2/4 | 4/4 | 0/4 | 6/12 | 24/24 |
| observed48 | 4/4 | 4/4 | 0/4 | 8/12 | 22/24 |

Early-response braking lowered first-touch rotor energy from 4.10–4.31 to 3.82–4.06 mJ. Touch occurred at 6720.5–6722.5 ms. Light D5 onset errors were -5.5, +2, -6 and +11 ms with holds 899.5–916.5 ms. Both fixed controls had two long holds, one also split contact. Medium observed48 reused the sustain48 action in separate runs, reaching +20 ms at worst. G5 onset errors ranged from -3 to +6 ms.

The unresolved fallback gave heavy D5 errors of +78 and +96.5 ms at 20 ms camera age, and two misses at 40 ms (7.35 and 7.45 mm peak vs 7.5 mm threshold). Fixed continuous support advanced heavy registration from +50/+80.5/+65/+77 to +36.5/+66/+50/+63 ms without changing approach energy. Holds remained too short at 839.5–871 ms. The extra observed passes came at the cost of two missing events. Reject deployment and preserve existing profiles. A future check should establish mechanical engagement independently before any resistance-specific escalation. A candidate measurement is the differential deflection between two upstream and downstream markers on a calibrated compliant segment. This would need verified load-deflection and hysteresis, resolution and time response before use. No new encoder or tactile authority was assumed.

Across 36 trials maximum pad compression 0.906 mm rounded up, force 2.777 N rounded up, current 0.6624 A with minimum mixed-axis headroom 12.63 mA, joint excursion below .00336 rad, zero slack or clipping, minimum finger gap 1.576 mm rounded down and wrist-to-rail clearance above 10.07 mm. Stop safety remains unresolved from prior 79 ms loaded withdrawal. No fault retest, Eb5, complete m13, hardware validation or stock 142 replay here.

## Audit and reproduction

During the first paired batch the card report occupied the same output field as the installation survey after simulation. The original files are retained. Commit 32b5a87 separates those fields and validates the measured card at pairing. All 12 card runs were repeated with the corrected logger. Exact equality held for event and contact lists, motor and drive summaries, gate results, gap, peak force and penetration, joint limit, threshold chain, performed notes, impact samples and permissions. The paired CSV uses the replay wrist gaps for these rows. This is a summary and trace comparison, not a per-tick current log. All production runs lacked a commissioning patch. Total 66 executions including 12 probes, six development, 36 fresh and 12 diagnostic repeats. 412 tests passed.

Use new directories in a scratch output location. The card harness reads the archived cross-probe and cross-cards directories under artifacts/reduced18. To regenerate those inputs use a clean local evidence root with the same names. All prior records remain local.

~~~powershell
python -m openhand_rl.descent_screen probeCopy crossProbe shortA_46 shortA_50 shortA_54
python -m openhand_rl.response_class probeCopy cardCopy
python -m openhand_rl.descent_screen devCopy blindPlay gentle48_46 gentle48_50 gentle48_54 continuous48_46 continuous48_50 continuous48_54
python -m openhand_rl.card_screen freshCopy
python -m openhand_rl.card_screen replayCopy --cards-only
python -m openhand_rl.card_audit audited.csv
python -m openhand_rl.probe_audit probes.csv cross-probe
python -m openhand_rl.impact_audit development.csv split-dev
python -m pytest -q (Get-ChildItem tests/test_reduced18*.py).FullName
~~~

Local incremental prerequisite b89d8f26a5b0177c102cd68001dbda9cd2eba021.
