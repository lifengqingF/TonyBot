# Little-finger stabilization and separate D5 landing drills

## Setup

Public-domain 1851 Paris BnF score, same measure 13 and 900 ms per eighth. G5 5000–8600 ms, E flat 5900–6800, D5 6800–7700. Index alone and G5 with D5 are separate drills omitting E flat. No substitution in the full bar. Original 7 mm setback, rail/bed and fixed long differential, 18 current requests with the existing .5/.675 A mixed caps, delayed synchronized projected observations only. No measured key or contact, motor encoder or ground truth to the policy. Manual parameter screens. The earlier white-key profile remains default.

## Paired diagnosis

At seed 20314100 clear4 reference20, little touched G5 at 4943 ms, separated for one solver step between spans ending at step 9981 and starting 9983, then brushed F5 at 7621.5 ms. StackHi40 first touched F sharp at 4930.5 ms and G5 onset was 5124.5 ms. Both runs had the intended four events but failed. In free13 we retain arm support, score, spread, readiness and clock, replacing only M7 flexion by its inactive −50 mA request. Physical coupling changes subsequent observations. No pass is possible without G5. The two controls produced no notes, both lost E-flat permission and reference touched B flat after abort. Middle X at the same 5660 ms capture moved from −6.61 to +13.31 mm in reference, −5.65 to +6.53 mm in stackHi. This is evidence of a large load-dependent displacement. A calibration without the upper note cannot be transferred blindly.

## Controller and limits

The last three accepted synchronized frames give a bounded 40 ms secant in x/y (max 100 mm/s per component). Prediction stops at receipt for track and glide. Keep that estimate for up to 30 ms between accepted receipts, rejecting capture-to-receipt age above 45 ms. This retains the original transport watchdog. Earlier lock and aim implementations decayed the trim during most of each 40 ms latency cycle because they tested age at command time. The optical strike test stays mandatory. M8 trims toward a moving little marker target. M12 and M18 assistance on C variants uses the same lateral error and scales M18 by depth. Sampled variants limit correction change to 0.45 mA per 1 ms command. No added pose servo. In the CSV the reported velocities are unclipped secants, not policy values. Marker-centre distances do not certify physical clearance.

At 20314100 trackB reduced stackHi G5 onset error from +124.5 ms to about −4 ms. Reference avoided the neighbor but retained a split. StackHi grazed F sharp in the middle of the hold and reached 1.030 mm compression. Both stayed failures. Sparse f559786 source replay reproduced the two trackB results apart from runtime.

## Index and abort

The opt-in D5 drills require projected X authorization plus visible y ≤46 mm and z ≥64 mm. These planning margins assume a fixed surveyed keyboard and are not real-world metrology. landA/B reached D5 with G5 held but index collided with middle. Joint excess 0.00708/0.00697 rad, pad 1.079/1.189 mm, slack 4609/5016 steps. landB also exceeded requests. Both isolated runs denied D5. The lane series reduces spread and separates middle. The initial lane batch stopped because an endpoint passed outside the old rail-corner diagnostic domain. Two completed records were kept. The replacement uses exact sphere-to-box signed distance for the wrist endpoint. Full per-geometry MuJoCo rail distances and all collision gates remain active. All missing cases were scheduled again.

With D5 denied in the full bar, preserve lateral requests from the last command, unload flexion over 90 ms and transition M13/15/17 over 240 ms. The two support hypotheses use +180/+120/+120 or +240/−180/+270 mA. The latter adds 44 mA little extension. No feedback from force or simulated pose. The two land variants duplicate this same abort in the full bar, not independent evidence.

## Packaging update

The 28.36 N observed branch peak replaces 26 N as a minimum load case. Allow at least 56.72 N per reversal, 113.44 N for coincident reversals and 2.27 Nm at 20 mm cantilever before shock or safety factors. At 60 mm pitch this represents 1.70 Nm per branch. A 12.5 N/mm spring at this load extends 2.27 mm, storing about 32.2 mJ compared with 16 mJ at 20 N preload. Retain separate tangential fairleads for the 110/120 mm pitch diameter sectors, guarded outboard hub, axial lane allowance and retension access as described in reduced18-span.md. Actual routing through a moving elbow, sector inertia, nylon creep, bend fatigue, bearing and bracket sizing remain unqualified. No manufacturing recommendation.

The failed hold13 landB measured 28.530022 N in the drive, above even that previous load case. For the next layout round upward to at least 28.54 N and 57.08 N per reversal before factors (114.16 N for two, 2.284 Nm support bending and 1.713 Nm pitch torque). This load and the 20 N passive preload are different quantities.

## Matched and fresh results

The development sweeps lockA–C, aimA–C, trackA–C and glideG–I on seed 20314100 each covered reference20 and stackHi40. All 24 failed strict scoring. The two free13 controls are deliberately incomplete. GlideH removed the wrong-key touches on both conditions, yet each had a 0.5 ms G5 contact gap and stress reached 1.026 mm penetration. The effective pickup width remained 126 ms for all these profiles. The trial width assignments nested inside the separate CALM branch did not activate for these lateral variants. Attribute the observed difference to lateral control only.

Freeze at c6e4e2e, glideH uses M8 6 mA/mm with 6 mm positive and 3 mm negative error caps and adds 2.8 mm to the marker reference over the loaded interval. No new M12/M18 corrections on this candidate beyond the clear4 schedule. Paired independent fixtures 20314200/01 crossed with reference20 and stackHi40, two independent seeds total. Every run below registered two weighted on/off pairs. No additional plant or scoring changes.

|policy|strict|wrong-key contact trials|worst onset error|peak pad|peak force|
|---|---:|---:|---:|---:|---:|
|clear4|0/4|3/4|69 ms|1.239 mm|2.991 N|
|glideH|1/4|0/4|35.5 ms|1.108 mm|2.607 N|

GlideH had two spans per run, max joint excess 0.00489 rad, 0.54 A peak, no clip or slack. Digit gap ≥6.97 mm, case ≥9.48 mm. Reference seed 20314200 exceeded 1 mm pad travel. Its paired stress trial passed with G5 5009.5–8602 ms and E flat 5914–6795.5 ms. Both seed 20314201 trials were late and missed holds. Worst hold error 32.5 ms. Independent sparse c6e4e2e replay of both 20314200 glideH records matched apart from elapsed times. Small transfer study only. Retain the original default.

Index alone 0/5, D5 registered in laneB/C only. Both had contact gaps and 1790/1772 slack steps. While holding G5, 0/5 with D5 registered in landA/B only. All three lane variants denied D5 when loaded. No stable isolated or loaded D5. Full bar 0/3. With D5 denied, landA/B ended on F sharp, laneA returned to G5 at 9832 ms and still had contact at 12899.5 ms. No certified stop. Neither early G5 release nor these residual contacts may be ignored. Continue with vertical clearance and contact dynamics before attempting another complete phrase.

## Reproduce from training

Use the installed native Python environment. Each command writes a new directory. For the historical lane interruption use f559786. For retained final behavior use c6e4e2e. Old span-fresh files are included as paired controls in the CSV, not counted again. Raw events, permissions, proxy clearance and per-step contact intervals reside in artifacts/reduced18/steady-*.

```
python -m openhand_rl.candeur_duet lateral --pose long --seed 20314100 --base reference stackHi --segment entry13 --shape free13 lockA lockB lockC aimA aimB aimC trackA trackB trackC glideG glideH glideI
python -m openhand_rl.candeur_duet paired --pose long --seed 20314200 20314201 --base reference stackHi --segment entry13 --shape glideH clear4
python -m openhand_rl.candeur_duet front --pose long --seed 20313820 --segment index13 hold13 --shape landA landB laneA laneB laneC
python -m openhand_rl.candeur_duet stop --pose long --seed 20313820 --segment bar13 --shape landA landB laneA
python -m openhand_rl.candeur_duet regression --seed 20312711 --base stackHi --segment complete --shape return
python -m openhand_rl.steady_audit new-summary.csv
```

## Pickup timing follow-up

Stock complete on 20312711 stackHi replayed at c6e4e2e with all 284 events, 142 contact spans and installation records exactly equal to span-guard. This covers the 122 detached opening attacks and 20 subsequent held notes on the original installation. The installation unit checks also cover the earlier neutral corner geometry, body dimensions and collision masks. No transfer of that sequence to long is claimed.

The new command assertion caught the inactive pickup profiles at 902217e. Keep steady-rise as six null comparisons, excluded from evidence of ramp changes. At 3502e28 the actual rise durations 154/174/194 ms applied to M7 only. All six steady-pickup repetitions on 20314100 had two continuous spans and no wrong key but G5 was 21–67 ms late. Retain all failures. At a53dfff the 154 and 174 ms versions start 18 and 31 ms earlier respectively, conditional on prior optical admission. No timing gate or release has moved. Only leadG reference passed of four development trials. Its loaded pad reached 0.998 mm. Both stackHi variants touched F sharp. The 0.005 rad, 1 mm, 4 N and ±20 ms limits were unchanged. Freeze leadG for a second paired screen against glideH.

```
python -m openhand_rl.candeur_duet rise --pose long --seed 20314100 --base reference stackHi --segment entry13 --shape riseA riseB riseC leadG leadH
python -m openhand_rl.candeur_duet second --pose long --seed 20314300 20314301 --base reference stackHi --segment entry13 --shape leadG glideH
```

Both policies failed all four second-screen trials. Every run had two spans, two physical pairs, no neighbors, clipping or slack. LeadG reduced worst pad excursion from 1.152 mm to 1.009 mm but delayed G5 by up to 58.5 ms. Reject promotion. Across both fresh sets glideH therefore scored 1/8 on four seeds, 16 physical pairs, peak 2.7732 N, 0.54 A, 28.117 N line, 0.004891 rad joint excess, worst onset 35.5 ms and 1.152 mm penetration. No evidence of robust two-voice play. Next measure descent speed and earlier load ramp against projected approach height, then test on new independent fixtures.

358 reduced18 tests passed. The final CSV has 76 records including four historical controls. Of 72 current records six are null comparisons, two deliberately disable the upper note, and one is the stock regression. Only that regression, glideH fresh stress 20314200 and leadG development reference 20314100 passed. Never pool them as equivalent performance trials.
