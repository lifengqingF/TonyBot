# M6–7 lateral settling and G4 • 900 ms per eighth

Base 6f92b75. Only the [1851 Benoît aîné plate 410 B, BnF scan, p. 3](https://s9.imslp.org/files/imglnks/usimg/3/3f/IMSLP888592-PMLP7983-burgmuller_25_etudes_op.100.pdf#page=3) and its unchanged versioned fixture. One fixed installation throughout, 7 mm setback, illustrative rail and bed, three calibrated cameras centered at x = 0 from initialization, 18 current requests with previous mixed caps and SSI model. Geometric semantic adapter, no RGB stress here. No new sensors, conditional truth access, safety limits or learning. All note, continuous-contact, release, collision, pad and drive gates unchanged. This is detached right-hand practice with 160 ms target even on the last G4. The simulation continues through the remaining quarter and rest.

## Controller

At B4 minus 190 and 150 ms by capture timestamp, triangulate the visible idle index, ring and little markers. Their projected positions in the surveyed keyboard frame should approach the A4, C5 and D5 columns (−94, −47, −23.5 mm relative to E5). Take the median signed lateral error of the three. Difference over 40 ms estimates common velocity. Predict 50 ms from the last exposure to the fixed start of the shoulder trim. The existing 45 ms transport limit leaves at least 5 ms. Scale the yaw-current reduction by clamp((2 − predicted mm)/4, 0, 1), then ramp over 160 ms on M12. Never issue a strike on this estimate. Original instantaneous visual permissions still apply. Missing estimates latch a fault after delivery deadline. Assumes 50 Hz capture phase and known camera-to-key transform. This feedforward/feedback experiment is not a fault-stop test.

The reference 20312520 and stacked 20312521 isolated m5–8 failures at 6f92b75 are development comparisons. Reference originally had G4s up to 22.5 ms late and 138 ms hold. StackHi 40 ms originally gave 332 spans including 301 adjacent-key spans and two split A4 attacks. Both contained all 29 key pairs. The repeated contacts were short contact intervals, not extra registered notes.

At 03808ca, shortened thumb rise from 125 to 120 ms and moved the release ramp 2 ms later. Reference with sense passed with 15.5 ms worst error. On the stacked failure the projected median error reached −2.67 mm at trim start (velocity −0.122 mm/ms). Neither sense (32 mA bound, 31 spans) nor nudge (22 mA, 30 spans) contacted the neighbors. Both still failed A4 continuity. Freeze align at 37a7efd with 26 mA bound, 25 mA pre-scale dip and 15 mA less follow-through on A4, 6 ms later initial B4 pulse and 3 ms earlier thumb release ramp on the two m3–4 C5 returns. Same clock and score. All tuning is manual.

## Matched and fresh align

The two previous failures now passed. Reference 20312520 and stackHi 20312521 each had 29 actual pairs, 29 continuous spans, holds 147–175 ms combined, worst absolute event error 16 ms, peak 1.946 N, finger gap ≥5.21 mm and case clearance ≥4.05 mm. Yaw correction 6.3 and 26 mA. G4 onset errors +15/+15.5 and 0/−0.5 ms respectively. These two retests do not establish generalization.

The first matched integrated cohort used two new seeds 20312600–01, paired with reference20 and stackHi40. All four failed. Both reference runs registered all 61 pairs. The former had 66 spans (B4 #49 and A4 #50/56 interruptions, B4 timing misses #55/58, worst 21.5 ms). The latter had 63 spans (#50/56 split). Three later A4 variants quiet/glove/slide failed both A4 attacks in isolated 20312600 (35 spans, 29 pairs).

The original stackHi jobs exited on the provider's calibrated ROI exception before writing rows (land-stack). A launcher typo in land-check rejected delay parsing before any trial. The replacement land-guard reruns treat that exact exception as a missing synchronized exposure, then deliver at the configured time, preserving every subsequent physics step. The marker-size check, raw permission and identity thresholds are unchanged. StackHi first invalid captures 10540/10520 ms latched at 10580/10560 ms in F5, yielding only 12 pairs each. No new note after latch, yet 3/6 post-off records respectively and a wrong-digit brush on 20312601. No claim of safe release. The last valid little-finger centroid was near +153 px at the image edge. No perfect state used to substitute. Trials that were running during edits can include later file hashes calculated on completion. Align reference ran from 37a7efd, fail-closed replays use ae192ba.

## Second freeze

The later motor tests use a 34 mA initial middle pulse reduction on #49 and delay later B4 attacks 6 ms. The 24-note m5–7 screen on 20312600 kept 24 spans in all four trials. Little braking was needed for A4. float (35 mA) and down (60 mA) passed, brisk and taper failed timing. These are extra M1 dips before the 0.88 scaling. On 20312601 stackHi the 16-note screen parked inactive ring and little fingers 11 and 23 mA inward during the two F5 pulses. No missing exposure, yet adjacent G5 thumb contact at both F5s, so this still failed.

Freeze settleLeft a284e41. Keep the measured landing correction, select 40 mA late A4 dip with 18 mA earlier dip and 25 mA follow-through. After raw F5 permission only, use the measured thumb offset from that packet to request a smooth M9 opposition trim of 4 mA per pixel beyond +1 px, capped at 24 mA. The marker geometry in all views is used by the existing triangulator, never hidden joint state or true contact. Sensor envelope errors still fail closed. No site or monitor changes.

### settleLeft outcomes

On earlier 20312600 reference all 61 pairs and spans passed. Earlier 20312601 stacked no longer aborted, but missed C6 #13 and G5 #17 with wrong-key contact on #14, 59 pairs and 124 spans. Fresh 20312610–11 gave 1/2 reference, 0/2 stacked. Reference 20312610 passed. Stacked 20312610 missed #13 and #17, had 115 spans, little/ring gap 1.452 mm and thumb G4 penetration 1.006 mm. In both 20312611 cases all 61 pairs and spans occurred, but A4 onsets #50/56 were late by up to 23 ms. Peak 2.067 N across the four. No post-off, slack or clipping in the six runs.

### Last bounded candidate

Freeze paired at c701aa9 before any 20312620–21 runs. At 9300 ms capture observe inactive middle and ring lateral deviations from the surveyed A5/B5 columns. A 2.5 mm lead allowance based on development observations is included before scaling the average by 5.6 mA/mm and clipping to 0–30 mA. Reduce the rightward yaw current over 260 ms starting at 9360 ms, fade from 14140 over 320 ms. The paired profile requires both observations by 9345 ms. Retain the raw key permission gate. Advance the index A4 waveform by 6 ms, with the release ramp offset restored. G4 rise 122 ms. Profiles and controller files remain in local Git. Exact conditions for each run are in the raw JSON and the [trace index](reduced18-landing-results.csv). Only registered matching pairs contribute to error and hold summaries. Missing cues remain failures.

### Paired results

Both earlier failed fixtures (20312611 reference, 20312610 stackHi) passed, 61 pairs and 61 contacts each. Their worst event error was 19 ms, peak 2.028 N and the tightest finger gap was just 1.452 mm (little/ring at 7940.5 ms), an unresolved physical tolerance risk. The latter run reached 0.988 mm pad penetration against a 1 mm gate. Keep these separate from fresh results.

| Fresh seed | Transport and mechanics | Pairs / spans | Hold ms | Max error ms | Peak N | Digit gap mm | Case gap mm |
|---|---|---|---|---|---|---|---|
|20312620|reference 20|61/61|144–166.5|18.5|1.971|4.374|3.484|
|20312621|reference 20|61/61|160.5–176|18|1.875|4.899|3.283|
|20312620|stackHi 40|61/61|149–167.5|15|1.952|2.512|3.599|
|20312621|stackHi 40|61/61|161.5–178|18|1.771|2.790|3.467|

Four strict passes on two unique randomized fixtures. 244 actual key-on/off pairs, no wrong key, late contact, collision, clipping or slack. Peak current 0.640 A. Final G4 onset errors range −6.5 to +18.5 ms. A small screen with limited timing margin. Not validated for real cameras, physical tolerances, static unloading or faster tempo.

## Start of first repeat

At 2dd72c6 extend the written m8 repeat only through the first repeated m1. Original score and fingerings unchanged. Cue 61 G4 at 54.55 s, target detached off at 54.71 s. A smooth 1.52 s current return begins at 55.05 s on M12, M18 and thumb M11. The quarter-note slot and following quarter rest occupy the full 3.6 s, with cue 62 G5 scheduled at 58.15 s. Every repeated note needs its own permission. The 69-note model runs to 65.15 s. No resets, artificial translation, pace change or skipped rests. No claim of playing the entire repeat or study.

| Seed | Condition | Strict | Pairs / spans | Worst error ms | Hold ms | Peak N | Finger / case gap mm |
|---|---|---|---|---|---|---|---|
|20312620 reused|reference|pass|69/69|18.5|144–166.5|1.971|4.374 / 3.484|
|20312620 reused|stackHi|pass|69/69|15|149–167.5|1.952|2.512 / 3.599|
|20312630 fresh|reference|fail|69/69|29.5|133–165|1.782|3.386 / 3.530|
|20312630 fresh|stackHi|fail|69/69|29.5|133–166|1.943|1.975 / 3.668|

All four had 69 single uninterrupted touches, peak current 0.640 A, no slack, clipping, collisions, recontacts or adjacent strikes. The wrist moved from −62 to −63 mm at 55.04 s to +0.68–0.74 mm at 58.14 s (sampled evaluator displacement from home). First repeated G5 errors +2.5 to +5.5 ms. All eight returned notes met timing and hold gates in every run, but the fresh fixture missed timing on A4 #50/#56 and G4 #57/#61 before the return. Both #61 holds were only 133 ms. The 2/4 overall result includes **zero full passes on the new repeat fixture**. This also shows the preceding 4/4 eight-bar screen does not generalize to all fixtures. Keep the existing 900 ms clock. Next measure approach variation from camera trajectories before the final A4 and G4. Keep vertical unload and contact containment open, especially after marker loss.

## Reproduction

Run in training using new directories and the existing MuJoCo environment. Archived paths use the land- prefix. The stack rerun is land-guard, repeat1 is land-repeat. The archive covers 33 runs including all available failures. Do not pool shorter screens with full trials.

```powershell
$rig = @("--centered","--setback-mm","7","--rail","--policy","lead")
$stress = @("--base","stackHi","--delay","40")
python -m openhand_rl.semantic_candeur dev @rig --seed 20312520 --start 5 --count 29 --touch sense
python -m openhand_rl.semantic_candeur edge @rig @stress --seed 20312521 --start 5 --count 29 --touch sense nudge
python -m openhand_rl.semantic_candeur match @rig --seed 20312520 --start 5 --count 29 --touch align
python -m openhand_rl.semantic_candeur matchstack @rig @stress --seed 20312521 --start 5 --count 29 --touch align
python -m openhand_rl.semantic_candeur ref @rig --seed 20312600 20312601 --count 61 --touch align
python -m openhand_rl.semantic_candeur stack @rig @stress --seed 20312600 20312601 --count 61 --touch align
python -m openhand_rl.semantic_candeur soft @rig --seed 20312600 --start 5 --count 29 --touch quiet glove slide
python -m openhand_rl.semantic_candeur taper @rig --seed 20312600 --start 5 --count 24 --touch down brisk taper float
python -m openhand_rl.semantic_candeur park @rig @stress --seed 20312601 --count 16 --touch down
python -m openhand_rl.semantic_candeur late @rig --seed 20312600 20312610 20312611 --count 61 --touch settleLeft
python -m openhand_rl.semantic_candeur heavy @rig @stress --seed 20312601 20312610 20312611 --count 61 --touch settleLeft
python -m openhand_rl.semantic_candeur repeat1 @rig --seed 20312620 20312630 --count 69 --touch paired --repeat
python -m openhand_rl.semantic_candeur repeatstack @rig @stress --seed 20312620 20312630 --count 69 --touch paired --repeat
python -m openhand_rl.candeur_audit dev edge match matchstack ref stack soft taper park late heavy normal stress repeat1 repeatstack
python -m pytest -q (Get-ChildItem tests/test_reduced18*.py).FullName
```
