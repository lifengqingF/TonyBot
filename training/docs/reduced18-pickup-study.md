# Held G5 with earlier low-impact D5 preparation

The stock long mechanical profile, stock preload, 7 mm case mount, 18 current outputs and mixed caps remain unchanged. Each simulation starts from rest. The historic 1851 fixture supplies the timing for the two-event exercise only. G5 targets 5000–8600 ms and D5 6800–7700 ms. Actual contact and key travel are evaluation only. No audio timing changes, no identity or resistance inferred from test labels, no extra sensors. We did not replay the stock 142, attempt the Eb5 bridge, complete measure 13 or qualify either hand for the whole piece.

## Clocks and observations

The baseline on reused 20316000/reference20 and 20316001/reference40 first admits D5 at 6600 ms from 6580 or 6560 captures. No flexion advance precedes this permission. The measured index marker and the pad-to-key distance are different quantities. Offline gaps at permission are about 30.0 and 29.8 mm. Available pre-touch travel lasts 120.5/119.5 ms with soft48 and 119/116.5 ms with pulseD. By 6690 the original reel has paid out about 2.66/2.78 mm since permission, versus 3.93/4.04 mm with pulseD. This describes the tested paths, not a guaranteed collision-free workspace or permission to land earlier.

The three-view position estimator uses coherent index captures, with the existing bounded velocity extrapolation to receipt plus 2 ms. It takes a 6660 ms capture and projects it to a common 6702 ms clock. The accepted packet affects sustained support from 6705 ms. The local simulated FOC logger samples the existing 14-bit angle with modelled INL and SSI timestamp plus estimated q current rounded to 1 mA. A packet at t carries the last driver code in the half-ms physics interval and mean estimated current over that interval. It arrives at t+3 ms. The 6761 ms regulator uses only delivered samples from 6735–6758, requires valid driver timestamps and 0.39–0.675 A tracked current through updates, and requires D5 authorization without a visual fault. Shaft payout is the 4.4 mm effective radius times unwrapped angle. No exact rotor position or tendon force is fed back.

## Development trajectory

This was manual, physics-guided current shaping. No neural weights or reinforcement learning. Development comparisons use the same six fixtures with two correlated sets of three weights. All original scoring gates apply.

| Profile | Strict | Main finding |
|---|---|---|
| soft48 | 2/6 | D5 heavy onset +68.5/+124 ms. One split light contact. |
| stageD | 0/6 | Early 65 mA take-up and 58 mA braking reduced energy too far. Both heavy events missing. |
| curveD | 3/6 | End 48 mA braking earlier and use 70 mA support with ±10 mA visual correction. Heavy +27/+42 ms. |
| recoilD | 4/6 | Proportional support plus 6 ms earlier motor release. Heavy +13/+21.5 ms, but return slack for 39/33 ticks. Rejected. |
| pulseD | 5/6 | Taper the same correction before the next winding peak. Heavy +19.5/+40 ms, holds 886/865.5 ms. No slack on these six. |

The correction is twice the measured drop from the local payout peak above 0.082 mm, clipped to 0–75 mA. The short profile attenuates and then briefly reverses this correction over 6774–6836 ms. This is not a touch detector, line-health check or safety mechanism. The base trajectory is not an automatic fault stop. The previous 79 ms loaded withdrawal remains unresolved.

Soft48 relative pad speed at first touch was 766/733 mm/s vs 564/532 mm/s on pulseD. First-touch M1 rotor energy dropped from 4.276/4.253 to 2.797/2.809 mJ. The heavy touch-to-registration interval fell from 148/204 to 100.5/123.5 ms. Light and medium contacts stayed single. Independent tests use the frozen 3579e45 rule.

## Independent paired study

Two fresh mechanical fixtures 20316300/01 crossed with 20/40 ms delay and 46/50/54 g yielded 12 conditions per policy. There are two independent mechanical draws, not twelve. An additional pair per policy varies modeled housing friction on both routed axes by ±15% for 20316300/20 heavy. Every trial starts independently. No outcome determined which parameters a trial used.

| Profile | Light | Medium | Heavy | Strict | Actual key on/off pairs |
|---|---|---|---|---|---|
| soft48 | 2/4 | 2/4 | 0/4 | 4/12 | 22/24 |
| pulseD | 2/4 | 4/4 | 0/4 | 6/12 | 24/24 |

There were two 0.5 ms breaks in D5 contact on pulseD light at 20 ms camera age, one per fixture. One hold was also 920.5 ms. Heavy errors were +30.5/+32/+20.5/+32 ms with holds 874.5/871/885/871.5 ms. The two baseline heavy misses at 40 ms now registered but failed timing. G5 stayed held 3603.5–3612.5 ms. No strict improvement on heavy. This cohort is distinct from the prior observed48 cohort.

Nominal pulseD first contact relative speed 530–573 mm/s vs 723–771 mm/s baseline. Energy 2.83–3.06 mJ vs 4.23–4.45 mJ. Index compression max 0.718 mm vs 0.876 mm. Peak all pads 0.967 mm, peak force 2.254 N, joint excursion below 0.0034 rad, gap at least 1.819 mm. No nominal clip or slack. M1 peak 0.602 A, maximum across all channels 0.663 A, minimum cap reserve 12.1 mA. Minimum M1 return 0.056 N vs 0.304 N baseline. Dynamic reel reaction reached 41.55 mNm, exceeding the 40.5 mNm design reference despite commanded current remaining under its cap. The strict counts use the unchanged evaluator, not a claim of mechanical qualification.

Crucially the added recoil correction was zero for ten of the twelve fresh nominal trials. At 20 ms it was zero for all weights. The two 40 ms heavy trials reached only 21 and 25 mA. Their results do not establish that feedback alone improved the pass rate. With reduced drag pulseD was 42 ms late vs baseline 77.5. With increased drag it registered at +12 ms instead of missing but lost return tension at 6745 for 26 half-ms ticks before the recoil correction could start. Both profiles failed both friction tests.

Do not promote. The longer preparation moved more cable early but reduced final travel time by only a few ms. Next separate take-up, coast and sustain. Use the 6650–6690 encoder payout and optical downward trajectory to limit pre-contact acceleration and avoid winding into a slack return before 6761. Compare a longer low-current take-up on a verified collision-free preflight path with flexion still behind visual permission. Keep the narrow little-finger compression margin and the limited cable reaction reserve explicit. No blind increase in force, new hardware or further speed stage.

## Reproduction

The original 58 rows are in reduced18-pickup-study.csv. In training use unique output directories. The CSV generator reads the retained artifact folders.

~~~powershell
python -m openhand_rl.pickup_screen devCopy soft48 stageD
python -m openhand_rl.pickup_screen curveCopy curveD
python -m openhand_rl.pickup_screen recoilCopy recoilD
python -m openhand_rl.pickup_screen pulseCopy pulseD
python -m openhand_rl.pickup_screen freshCopy fresh pulseD
python -m openhand_rl.pickup_screen referenceCopy fresh soft48
python -m openhand_rl.held_index_audit checks.csv pickup-dev pickup-curve pickup-recoil pickup-pulse pickup-fresh pickup-reference
python -m pytest -q (Get-ChildItem tests/test_reduced18*.py).FullName
~~~

444 tests passed. Local incremental prerequisite 418be6e740ea9dca49183958e815fa4e0f28d74d.
