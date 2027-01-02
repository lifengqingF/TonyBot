# Crossed age and survey study on the fixed long hand

Scope is the isolated first two attacks in measure 13, 1851 Paris BnF public-domain fixture. G5 with the little finger at 5000–8600 ms, E flat with middle at 5900–6800 ms, with no transposition. Same 18 motor channels, 7 mm fixed rail/bed configuration and long spring differential. The controller receives three-view semantic marker measurements and timestamps. Ground-truth event, pad, force, line and joint values remain scoring only. No allowance changes to ±20 ms timing and hold, single continuous span, 4 N, 1 mm, .005 rad, drive or collision gates. This is simulated calibration with manually selected parameters. No new learned weights or physical safety qualification.

## Isolation

Every seed runs both 20 and 40 ms packet delay with identical mechanics and image-noise seed at fixed 20 ms capture intervals. Even seeds use reference, odd stackHi. Randomized registration, gap, stiffness and key downweight are shared across each matched pair. Distinct seeds still combine mechanics with detector noise. Differences between seeds do not identify a pure mechanical effect. After the first changed command, physical state and later observations can diverge.

Each stress has separate records. The first seed of each batch has ±0.35 mm vertical translation of all receiver calibration origins relative to the surveyed 40 mm key plane. The real projection, silhouette, occlusion and raw pixel permission are untouched. This models a coherent survey error, not an independent noisy dot or a physical move. The first two seeds receive an additional 35–45 ms integer uniform jitter sequence with real per-frame capture and receipt times, and separately one missing little feature in all three views at capture 4880, receipt 4920. This is a synthetic recognition dropout with the original identity guard. No model of real transport or lighting was verified. The unrelated C4/F4/G4 debug window is not meaningful for this score and is omitted here. Events and contacts are still evaluated through the end of the trial.

## Previous evidence and calibration

Earlier two-voice probe 2/28 on one development fixture, then clear4 0/4 fresh. GlideH 1/8 across the two earlier sets, leadG 0/4 on its transfer set. FlowB 2/2 development and 0/6 transfer versus glideH 1/6. PhaseG earlier 1/4 reused and 4/4 new versus glideH 2/4 new. Those earlier 20 and 40 ms conditions also changed the mechanical stack. These are different cohorts with overlapping development records. Do not pool them or interpret the four passes as reliability. See reduced18-span.md, reduced18-steady.md and reduced18-descent.md for all screens and rejected variants.

New calibration batch at 16d2712, seeds 20314600–03. Strict fixed passes were glideH 2/8, phaseG 1/8. Both had two spans and two real pairs throughout the fixed batch. Peak M7 / worst trial RMS .540/.29349 A and .648/.29556 A respectively. Peak force 2.719/2.428 N, worst pad 1.1425/1.0234 mm, max event error 47/29.5 ms, max hold error 44/36.5 ms. No clip or slack. The first glideH reference exceeded the joint gate at .005011 rad.

Changing phaseG delay from 20 to 40 ms shifted G5 onset by +12, +10.5, +18.5, +12.5 ms. Across fixtures at fixed 20 ms the range was 27.5 ms. The entire ±0.35 mm bias sweep on 20314600 moved onset by at most .5 ms. A constant offset cancels in the velocity difference. The weak height correction is not equivalent to the old mixed-ramp regression. This limited bias alone cannot explain the between-fixture variation. E-flat onset moved 0–1.5 ms across delays but 15–16.5 ms across fixtures. Its actual hold was as short as 863.5 ms. GlideH and phaseG both failed 4/4 bias trials, jitter passed 1/2 and 0/2 respectively. All four loss trials failed musically with zero note events. All still touched G5 after detection, first touch 4932–4945 ms. This is not clean containment.

## Causal estimates and ablation

For medianG, compare the median of the five precursor heights at 4780–4860 ms to the height at 4880 ms. The descent feature is the difference divided by 20 ms, assuming a level precursor. It is not a measured instantaneous velocity. This rejects a single precursor outlier but cannot remove an outlier on the newest observation. Reject missing, irregular or late frames and large precursor dispersion. The MAD-based allowance attenuates the bounded speed trim. The height projection is diagnostic within this profile. No time prediction from the earlier mixed-width fit is used. Preserve the 174 ms M7 rise and fixed release. Nominal advance/boost are 25 ms and 90 mA scaled by .87 to 1.17 with delay plus a speed adjustment bounded by .035. Brake magnitude is also bounded. The safety gates operate independently.

PairedG uses exactly this M7 policy and advances only the authorized M3 loading ramp by 9 ms and delays its unloading ramp by 7 ms. This is a clock-based correction motivated by the short E-flat holds, separate from marker filtering. It changes neither the target nor permission. Equal-command tests check the non-M3 channels. The archived commands, event and contact evidence remain subject to the same independent scoring.

Same-fixture ablation at 9f4ab47 delivered 2/8 medianG and 5/8 pairedG on 20314600–03. Both had identical G5 onsets and 40 minus 20 ms differences of +12, +6, +12, +6 ms. The M3 schedule moved E-flat onset by about 10 ms and kept its measured duration in 886–901 ms. All three failed pairedG cases were G5 timing misses, one with a hold miss. The largest passing joint excursion, 0.00499845 rad, leaves only about 0.00000155 rad of numerical margin. MedianG hit 0.00500314 rad on a failed sample. The evaluator uses unrounded values.

Freeze pairedG at 84ea116 before opening 20314700–03. Reference sparse Git archive replay of the same stackHi 20314601 at 20 and 40 ms reproduced the pass and failed 20.5 ms G5 delay exactly except runtime. The original 142-pair stock reference was left untouched. The previous exact case regression remains archived under steady-guard. Installation geometry tests are part of the 368 reduced18 tests, all passed. No fresh stock 142-note run this iteration. Initial load case remains ≥28.54 N and ideal reversal ≥57.08 N before factors. No increase to M7 .675 A modeled cap. RMS here covers the complete simulated trial, not a continuous thermal rating.

## Cohort results

All event and hold errors below are absolute maximum milliseconds among available matched events. Missing notes never pass. Peak and RMS are the largest M7 values in amperes across trials. Force is total simulated key force in N. Compression is in mm. Joint is maximum excess in radians. Line is max modeled tension in N. Spans counts the maximum contact intervals per trial. Includes all fixed, biased, jitter and missing-marker runs. Each bias group reuses a single seed. No pooled success rate.

|Batch|Condition|Controller|Strict|Event|Hold|Peak|RMS|Force|Pad|Joint|Line|Spans|
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|cal|fixed|glideH|2/8|47.0|44.0|0.54000|0.29349|2.71908|1.14249|0.00501|28.08095|2|
|cal|fixed|phaseG|1/8|29.5|36.5|0.64800|0.29556|2.42769|1.02336|0.00500|28.08974|2|
|cal|bias|glideH|0/4|19.0|20.5|0.54000|0.29349|2.46935|1.02333|0.00501|25.91793|2|
|cal|bias|phaseG|0/4|16.5|20.5|0.64800|0.29556|2.42708|0.81952|0.00474|25.92499|2|
|cal|jitter|glideH|1/2|35.0|33.0|0.54000|0.29349|2.45919|0.97744|0.00478|27.92105|2|
|cal|jitter|phaseG|0/2|22.5|27.5|0.64489|0.29551|2.43484|0.94625|0.00479|27.92494|2|
|cal|loss|glideH|0/2|n/a|n/a|0.21694|0.05150|1.88459|0.85826|0.00483|24.20961|1|
|cal|loss|phaseG|0/2|n/a|n/a|0.23686|0.05211|1.94616|0.87453|0.00415|24.66576|1|
|tune|fixed|medianG|2/8|29.0|36.5|0.64574|0.29549|2.42768|0.95321|0.00500|28.08712|2|
|tune|fixed|pairedG|5/8|29.0|26.0|0.64574|0.29549|2.42832|0.95321|0.00500|28.12736|2|
|new|fixed|pairedG|5/8|23.5|21.0|0.64500|0.29547|2.49642|0.96167|0.00509|28.11288|10|
|new|fixed|phaseG|3/8|23.5|28.0|0.64671|0.29553|2.49424|1.05156|0.00507|28.07270|11|
|new|bias|pairedG|4/4|8.5|10.5|0.64488|0.29547|2.49642|0.94072|0.00478|26.07104|2|
|new|bias|phaseG|4/4|11.5|16.0|0.64469|0.29549|2.49433|0.81984|0.00479|25.91354|2|
|new|jitter|pairedG|2/2|7.5|5.5|0.64249|0.29546|2.40393|0.93927|0.00479|27.89630|2|
|new|jitter|phaseG|2/2|15.0|19.0|0.64487|0.29556|2.39719|0.94245|0.00478|27.84501|2|
|new|loss|pairedG|0/2|n/a|n/a|0.23686|0.05211|1.99675|0.90713|0.00417|24.61806|1|
|new|loss|phaseG|0/2|n/a|n/a|0.23686|0.05211|1.99675|0.90713|0.00417|24.61806|1|

## Held-out findings

PairedG passed 5/8 versus phaseG 3/8 on the new fixed cohort. All 16 trials produced both intended pairs. PairedG recovered two trials and lost none of the three phaseG successes. Both recoveries were on 20 ms trials. This is a small matched result, not general qualification. Relative to the .675 A cap, pairedG peak margin was about .030 A with worst trial RMS .29547 A (.37953 A below cap, not thermal headroom). No clipped commands or line slack observed across the 80 simulations.

Both policies exceeded little_bend2 travel at 8628.5 ms after release on 20314702 at both delays. PairedG reached .005086 and .005065 rad versus .005 allowed. On 20314703 stackHi40, G5 was 23.5 ms late with 3579 ms hold. Little touched F sharp starting at 6141 ms, eight extra spans in total but no extra note event. Keep these failures. The first priorities are M7 release slew and sideways clearance under load, not further D5 trials.

For pairedG delay added 13.5, 8.5, 10 and 13 ms to G5 onset. Across the four matched builds and image-noise seeds, onset spanned 19 ms at 20 ms and 18.5 ms at 40 ms. The common calibration perturbation on seed 20314700 left the G5 onset unchanged. Both controllers passed the four bias tests and both jitter trials on this batch. The same injected missing frame caused no new onsets, but pairedG little touched G5 at 4932.5 and 4933 ms after the 4920 ms notification, through 4967.5 ms. Strict failure in both. No safe-stop claim.

The separate offline sensitivity CSV holds each fixed trajectory constant. It perturbs the little marker height by ±.35 mm over all six frames, at 4860 alone, or at 4880 alone, then evaluates only the M7 request over −120 to +60 ms in 1 ms steps. These are 96 command comparisons, not additional simulations. Maximum absolute changes were .62/10.98/10.62 mA for phaseG and 0/1.06/3.57 mA for pairedG in that order. The anchor improves local command stability but does not address the remaining physical failures. A real marker placement error may also affect X/Y, silhouette and visibility. These results cannot be extended to such changes.

## Reproduction from training

Use a fresh output directory for each simulator invocation. Production of the two CSVs reads the committed datum-* results only. The screen module delegates to the same native physical trial used by candeur_duet. It explicitly records the seed, hardware fixture, camera timing, survey offset and dropout separately from policy inputs.

```
python -m openhand_rl.descent_screen cal-output cal phaseG glideH
python -m openhand_rl.descent_screen tune-output tune medianG pairedG
python -m openhand_rl.descent_screen new-output new pairedG phaseG
python -m openhand_rl.datum_audit audit.csv
python -m openhand_rl.datum_sensitivity sensitivity.csv
```
