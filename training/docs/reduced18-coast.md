# Take-up, coast and sustain on the original long rig

No changes to the 18 axes, common 4.8 N M1 preload, 4.4 mm reel, 7 mm installation, rail, 1851 clock or original gates. This is the two-event held G5 / D5 diagnostic only. Each run starts from rest. The 40.5 mNm absolute M1 reaction ceiling is an additional engineering screen, reported separately from original strict scoring. Reaction includes rotor dynamics and differs from the 0.675 A current cap times 60 mNm/A. No physical hardware validation.

## Observed preparation window

The preceding pulseD heavy recordings on 20316300/01 admitted D5 at 6600 ms for the scheduled 6800 ms onset. At 6650 the actual geometric D5 gap was 26.4–27.32 mm across nominal and drag conditions. At 6690 it was 10.56–14.01 mm. The latest available fingertip observation then was already 30 or 50 ms old. Its marker height in the keyboard frame was 70.3–76.6 mm. Neither this marker height nor the projected gap guarantees clearance. Only the evaluator uses actual geometry. At +15% drag, the historical first slack at 6745 preceded the historical 6761 feedback by 16 ms. These recordings justify monitoring before 6690. They do not authorize earlier contact or establish a safe hardware window.

## Bounded manual experiment

The admitted command adds a 65 or 78 mA take-up bump (A or B), rising 6600–6628 and receding 6640–6676. A 48 mA coast reduction rises 6654–6684 and recedes 6690–6712. The existing three-view estimated height and velocity from capture 6660 are extrapolated to 6702 using real receipt age. The bounded ±10 mA compensation modifies a 70 mA support ramp beginning at 6705. The score policy adds a fixed 52 mA short push from 6753, then removes 38 mA around the second winding peak. Motor release starts 6 ms earlier than soft48. All of this requires optical admission. No driver data reach the high-level score policy. No reinforcement learning, fitting to future observations, label selection, or motor position commands.

Only the downstream limiter reads 14-bit SSI and estimated q current rounded to 1 mA. It compares the latest six delivered 1 kHz packets with 3 ms transport and checks driver validity and timestamps. It can only cut positive M1 demand by up to 45 mA, at most 4 mA per ms. It monitors 6650–6765 with an 80 to 130 mm/s soft envelope and removes its cut on deceleration. This aims to reduce recoil. It does not prevent every reversal or provide a hard speed guarantee. Invalid input latches a diagnostic rejection. No physical stop is qualified.

| Same six development conditions | Original strict | Plus reaction ceiling | Peak reaction mNm |
|---|---|---|---|
| Archived soft48 | 2/6 | 2/6 | 39.484 |
| Archived pulseD | 5/6 | 5/6 | 40.303 |
| coastA | 4/6 | 4/6 | 39.675 |
| coastB | 3/6 | 3/6 | 38.180 |

The matched conditions are 20316000/20 and 20316001/40 at each of 46/50/54 g. A had +23/+51 ms heavy onsets and B had +56.5/+69.5. B moved first contact 2–2.5 ms earlier than A but lost more time before registration. Both reduced the peak cable reaction versus pulseD. Of the two new profiles only A advanced to independent tests, frozen in 756a8c5. The historical pulseD fresh nominal result is 6/12 strict and 4/12 including the new ceiling on different fixtures. It is not a matched comparison to the next block.

## Frozen independent screen

20316400/01 crossed with camera delays 20 and 40 ms and three D5 loads gave 12 nominal trials. A further two matched 20316400/20 heavy runs scale the phenomenological drag on both routed axes to 0.85 and 1.15. This is a new two-fixture block, with correlated loads within fixture. There were 26 new physics runs total including development. See reduced18-coast-context.csv for the 12 development and 32 historical rows and reduced18-coast-new.csv for validation.

All 12 nominal runs produced two real simulated press/release pairs (24/24) and a single D5 span. Full original strict 2/12, also 2/12 including reaction. Both successes were 20316401/40, one light and one medium. No G5 timing changes were made. The six 20316400 runs already missed G5 at +20.5 ms. The three 20316401/20 runs had G5 little-pad travel 1.02637 mm at 4934 ms. Both occur before D5 admission at 6600. No D5 change can fix these nine earlier violations.

D5 light and medium onset and hold met their respective timing windows in all eight nominal cases, with no separate credit for the failed sequences. Heavy onset +45.5/+63.5/+26/+28 ms, holds 854.5/835/877/875 ms. Worst time after touch 146 ms. Under the observed 146 ms response, even arrival at the latest permitted 6820 would need touch by 6674, about 44 ms earlier than achieved. Only 74 ms would remain after permission to cover about 30 mm. Also, a common 44 ms advance would put some light events well outside tolerance. This arithmetic holds response duration fixed for diagnosis only. It is not a suggested timing change.

Neither drag variation passed. At -15% D5 was 60 ms late. At +15% D5 was 37.5 ms late and the minimum return tension was 0.213 N. All 14 fresh trials were under 40.5 mNm, maximum 40.174, with no slack or clip. The high-drag cut first acted at 6720, but this is a different fixture from the prior slack example. No causal claim of eliminating slack. Peak measured reverse speed still reached 18.22 mm/s. The governor is a soft current limiter. First intervention ranged from 6671 to 6723 ms.

Peak all-axis current 0.66241 A, minimum mixed-cap reserve 12.59 mA, M1 peak 0.632 A. Peak force below 2.385 N, joint excursion below .00334 rad and minimum digit gap 1.521 mm. These are uncalibrated simulation results. The strict evaluator remains authoritative.

## Mechanical follow-up only

Do not promote either candidate or add Eb5. First isolate G5 in the pre-D5 interval. For the little pad, compare a thin constrained viscoelastic backing within the existing mass and height budget. At 800 N/m, reducing compression by 0.0264 mm represents just 0.021 N of static force difference, while the measured violation is dynamic. Test coupon hysteresis, force and rebound before changing damping in the simulator. For the index, a smaller fixed rolling resistance at an existing guide or a larger supported bend radius would need measured travel in both directions. The lower drag trial here actually registered later. A more specific candidate is a progressive compliant index pad with a soft initial layer and a firmer backing after take-up. Measure stiffness and losses in series, compare rise time to 7.5 mm key travel at matched impact, and reject any increase past force, reaction, compression or release limits. No assumed success from a stiffer backing. Preserve original hardware and profiles. The old 79 ms loaded withdrawal is unresolved, stock 142 not replayed, full measure, both hands and complete piece remain unqualified.

## Reproduction

~~~powershell
python -m openhand_rl.pickup_screen devCopy coastA coastB
python -m openhand_rl.pickup_screen freshCopy coast coastA
python -m openhand_rl.coast_audit context.csv pickup-dev pickup-pulse pickup-fresh coast-dev
python -m openhand_rl.coast_audit check.csv coast-new
python -m pytest -q (Get-ChildItem tests/test_reduced18*.py).FullName
~~~

Audit commands read archived groups. 447 software tests passed. Increment prerequisite fa3157ded1371fa0d7e11c32bdb3d73438ca5a05.
