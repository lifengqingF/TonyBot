# Held G5 and D5 timing transfer

Development source 3259763. Fixed long passive installation with 7 mm setback, case and bed, 18 mixed-cap SSI current commands and synchronized three-view direct semantics. Clocks unchanged from the historical 1851 BnF bar 13 fixture. G5 at 5000 to 8600 ms, D5 at 6800 to 7700 ms. Eb5 omitted. Every trial starts continuously from setup. Prior 142-note stock record not rerun. No diagnostic resume or new learned weights.

## Timing ablations

Use digit48, including optical admission by digit. pick48 advances only the rising M7 ramp by 4 ms plus at most ±1 ms from bounded little-finger speed relative to .065 mm/ms, attenuated by uncertainty. Activation fades in after the 4880 ms exposure, actual receipt and 2 ms allowance. Preserve the brake, plateau, release and time78 age correction. off48 starts M1 unloading 6 ms earlier on the existing task clock. clock48 combines them. No true key state is a controller input.

Reused 20315300/01 paired reference20 and stackHi40. All four digit48 evaluator rows reproduced exactly except timing cost. Original digit48 1/4, pick48 3/4, off48 2/4, clock48 4/4. Every run had one continuous contact per intended note and both real simulated key pairs. G5 onset moved from 13.5–22 ms late to 6.5–20 ms late. D5 release moved from 11.5–12 ms late to 5.5–6 ms late. Combined D5 holds 904.5–914.5 ms. Maximum pad penetration .98898 mm. This fixes these examples only.

## New continuous block

Two independent seeds 20315400 and 20315401, each with reference and stackHi crossed against both 20 and 40 ms delay. No reassignment or excluded trials. digit48 0/8, clock48 0/8. For both profiles every G5 and D5 registered one actual on and off. No wrong-key contact. Every D5 had 3–4 pad spans with missing half-ms steps. Every G5 had one. No filtering. D5 onsets were 29.5–33 ms early. Earlier release reduced holds from 940–944 to 934–938 ms. Penetration violations affected 3/8 baseline and 4/8 combined. G5 phase compensation moved some already early G5 strikes earlier, with worst onset −14.5 ms. Retain digit48 as comparison. No three-event progression.

Peak combined force 3.166 N, pad 1.04922 mm, current .66302 A with 11.98 mA reserve, joint excursion .00327 rad, minimum gap 1.5947 mm and case margin 9.72 mm. No slack, current clipping or collisions. Branch peak across both profiles 29.555 N. Plan at least 29.56 N and 59.12 N ideal reversal before design factors. No hardware validation.

Offline downweights for the two new seeds both round to 46.3 g vs 52.6 and 53.1 g in the reused block. Other mechanical and optical parameters vary. This does not isolate the causal effect of downweight. It motivates measuring response rather than selecting currents by seed.

## Optical commissioning experiment

No calibration values enter repertoire commands. Separate D5-only test with softD existing approach, permission, support and return. Replace M1 with a bounded ramp from −.05 to .40 A over 400 ms starting 6630 ms, hold to 7170, ramp back over 400 ms. Limit requested changes to 2 mA per 1 ms. This is a slow current ramp, not a guarantee of slow key motion. All records are deliberately tagged commissioning and cannot pass music. Never use commissioning on a real mechanism without independent fault stops.

The direct adapter generates image centroids for two painted 6 mm dots at ±5 mm across D5, using the moving key transform only to create images. Every modeled pixel ray must hit the intended key first. Equivalent 640×320 sampling, .08 native pixel Gaussian centroid noise and 1/8 native pixel quantization. The estimator uses only three pairs of synchronized 2D measurements and surveyed rail observations, requiring all six centers, ≤1 px reprojection in the 320×160 coordinate convention, two-dot geometry and frame consistency. Track in 20 ms capture intervals. Reject missing or inconsistent patches, late/out-of-order transport or implausible excursion. Latch M1 return on rejection, retaining existing optical fault handling. No contact or force input. Trials use 20 ms delivery. Archive each capture, receipt, commanded M1, apparent displacement, acceptance flag, dots and rail centers. A and B vary survey and patch noise on the same mechanical fixture. Loss removes one centroid at 6960 ms. No synthetic completion of hidden patches.

At 6765aac the original optical mount and 15 mm setback failed visibility in all six attempts. At e8894ae moving the dots to 6 mm setback still failed all six. All rejected at 6320 before probing with zero physical strikes. The injected 6960 loss in these cases was therefore not an independent stop test.

At 453a6cf and f84e27e the two auxiliary cameras were registered before the run at (245°,−65°) and respectively (300°,−63°) or (230°,−54°) with unchanged primary. These are separate assumed calibration installations, no mid-run change. In both cases five of six dot projections were visible on the first observation. The third view missed the second dot. All 12 rejected before probing.

At bf7a953 the elevated third view (253°,−71°) instead lost the first mark on all six. All five preceding mount/placement screens therefore produced 30 withheld probes. A separate static survey at capture 6300 used 95 candidate orientations, none delivered to control. Of those 48 could see both center rays on the correct surface but only 17 saw both complete disks. Blockers included index and middle bones and finger pads. The underlying continuous rearA run matched its archived row apart from runtime. See patch-survey/mount.audit.

With the third view at (340°,−55°), all six continuous side runs accepted the first 27 frames. The second dot was lost in that view at capture 6840. By receipt at 6860 ms contact had begun at 6859 ms. The subsequent bounded withdrawal produced repeated contact through 6956–6956.5 ms (6 or 9 spans total), maximum 1.029 N, .547 mm penetration rounded up. No note, slack or clip. No failed run reacquired authority. The deliberately injected loss at 6960 was too late to independently test interruption. No usable response under load or successful ramp. No transfer test or production calibration update is justified. The next optical survey should cover the entire descending and withdrawing finger envelope, with an independently verified early return strategy. Static visibility cannot qualify this measurement. Separate camera registrations are simulation assumptions. The original repertoire mounting was unchanged.

Final suite 395 tests passed. The 37 commissioning records include one survey control and do not count toward the 32 music trials.

## Reproduction

Run from training into unused directories. First patch command requires historical 6765aac to reproduce the 15 mm placement. Later code uses 6 mm. All 32 score trials and their failures are in reduced18-clock48.csv. Commissioning records are separate in reduced18-key-patch.csv. Raw traces contain the underlying centroids, current samples and full physical evaluator summaries.

```
python -m openhand_rl.descent_screen old frontcheck digit48 pick48 off48 clock48
python -m openhand_rl.descent_screen new frontnew digit48 clock48
python -m openhand_rl.descent_screen initial patch patchA patchB patchLoss
python -m openhand_rl.descent_screen front patch patchA patchB patchLoss
python -m openhand_rl.descent_screen rear patch rearA rearB rearLoss
python -m openhand_rl.descent_screen pair patch pairA pairB pairLoss
python -m openhand_rl.descent_screen high patch highA highB highLoss
python -m openhand_rl.patch_survey survey
python -m openhand_rl.descent_screen side patch sideA sideB sideLoss
python -m openhand_rl.preflight_audit music.csv clock-factor clock-new
python -m openhand_rl.patch_audit calibration.csv patch-probe patch-front patch-rear patch-pair patch-high patch-survey patch-side
```

Original motor caps, all strict musical gates and legacy replay restrictions preserved. These are simulation experiments. No physical driver timing, optical sensor installation, emergency stop or hardware safety has been qualified. Local incremental prerequisite ef81265b865715860a47db384a25c37f2d07040e.
