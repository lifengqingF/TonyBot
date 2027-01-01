# Shoulder and elbow differential | 18-current reach study

The original arm is default. No live registration change, key displacement, direct pose actuator, sensor shortcut or relaxed contact gate. Every long trial uses the same 7 mm setback, case, 42 mm forward / 19 mm up indexed neutral and .105 rad palm dip. Same pitch regions from the 1851 Paris Benoît aîné BnF fixture. G5 at 5 s follows a motion drill, isolated Eb5 and F#5 start at 1.35 s. Only entry13 includes the original two-voice overlap. Camera input is direct synchronized projected semantics. Radial clearance, q, passive loads, Jacobians and events are offline evaluation. This is manual control development.

## Diagnosis

The old 25 mm sectors, 5 mm drum, .060 Nm/A assumed motor constant and .5 A limit give at most .150 Nm at either pitch axis before loss. Nominal effective stiffness near 65/42 Nm/rad leaves only .00231/.00357 rad isolated quasi-static deflection. At a neutral middle pad this gives under 1 mm displacement magnitude along Y from the two axes. Opposite extremes therefore give order 1–2 mm travel, consistent with the earlier slow sweep. M17 has little longitudinal leverage near horizontal and mainly adjusts height.

Each row below gives ∂Y and ∂Z in mm/rad for M13/M15/M17 joint coordinates. Y increases into the keyboard. The 6.5 mm ordinary pad requires centre Y ≥61.5 for full depth over a raised key, versus ≤48.5 in front. This conservative projection is a diagnostic, not a replacement for actual contact. Front margin uses the appropriate sign. Separate X margin is for centre only, and height is pad bottom relative to the undepressed key. Actual collisions and key press/release are tested directly.

| State | Y derivatives | Z derivatives |
|---|---|---|
| Stock neutral middle | 55.98, −194.69, −14.00 | 631.02, 432.11, 168.00 |
| Stock held G5 little 3 s | 82.80, −166.62, 17.34 | 621.03, 420.69, 158.93 |
| Indexed neutral middle | 46.28, −173.13, −4.70 | 674.01, 441.07, 168.98 |
| Long held G5 little 6 s | 81.89, −154.31, 26.31 | 631.70, 415.93, 151.87 |

Stock middle front margin −28.5 mm becomes +14.48 at indexed neutral, but lateral centring still required. With pitch ≈−.68 elbow, indexed middle moves about −205 mm/rad in Y and −17 in Z. A local 27 mm return calls for about .132 rad elbow and −.090 rad shoulder. At the actual long rail2 hold the G5 front margin is +12.99 mm and X centre margin +6.84 mm. Finite difference tested independently at neutral.

## Fixed mechanism and tradeoffs

Replace the existing passive pitch/elbow pair with two opposed linear tension-only spring routes. Nominal effective radii 60/40.8 mm on long, 12.5 N/mm stiffness and 1.6 mm initial extension each (20 N). Thus the main stiffness is 90 Nm/rad along the combination pitch + .68 elbow, low along its null direction. Passive routes retain fixture tolerance multipliers. Separate torsion rates 1.55/1.15 Nm/rad keep the earlier bias torque by setting spring references once before integration. This implies substantial angular preload, about 2 rad at shoulder. Differential driven branches use 4.5 N each side and unchanged unilateral stiffness, paired 55 mm sectors with the existing 5 mm drum. M17 routing unchanged. The .5 A ideal torque ceiling rises to .330 Nm, costing 2.2× joint-side cable travel per radian. Alternate link uses 42 mm, 1.9/1.5 and .65 ratio. Softarm uses 55 mm, 1.25/.75 and .70. Not a one-factor comparison.

Matched draw2, 20313820 reference, optically measured reversal (peak rear Y in 2.6–3.4 s minus minimum in 1.4–2.05 s) was 12.53/16.36/16.44 mm on link/long/softarm. All failed G5. With active reversal and bounded marker trim long rail2 measured 27.78 mm, peak sampled excursions .0836/.1260/.0092 rad. Shoulder/elbow joint payouts 4.60/6.93 mm and sampled rotor cable travel from zero 6.31/8.34 mm including compliance. Peak sampled 50 ms mean rotor speeds 2.74/2.42/1.20 rad/s respectively. These are not instantaneous peaks. At 6 s passive paired spring tensions 23.58/16.42 N provide approximately −.429/−.292 Nm. Logged spring torques 2.424/1.220/.140 Nm include all elastic terms including powered lines. Minimum line tension .163 N, peak 23.94 N, minimum case gap 9.85 mm. Bench ratings and physical packaging unknown. The 110 and 120 mm diameter sectors need lateral packaging beyond the arm tubes. No sector mass, fairlead interference, routing friction beyond the existing fixture, or long-term heat qualification. A steel spring and short low-stretch cable are assumed for the high-rate pair. Do not assume a long nylon path supplies this stiffness.

## Verification

Matched development seed 20313820 reference20 passed three isolated tasks under long rail2. Exact sparse replay of G5 rail2 success and rail3 contact failure from f997493 excluding runtime. Frozen 4707772 rail2 on seeds 20314010/11 × reference20 and stackHi40 gave 8/8 isolated black passes, 0/4 white. Two reference G5 runs narrowly exceeded joint or compression limits. Stress added F#5 brushes. Both conditions accepted only fresh camera packets. Settling variants use an additional bounded 45 mA feed-forward trim from earlier observed middle depth, plus a slower G5 ramp and lateral spread. No feedback from event truth.

The 4 overlap tests (f997493) began G5 at 5001.5 ms, then aborted at 5761 ms before planned Eb5 at 5900 ms. Upper release at 5864–5866 instead of 8600 ms. Last visual middle Y improves from 50.5 to 63.3 mm, X worsens from −30.4 to −32.7 mm against −11.75 mm. All missed permission. Two retained residual contact, three showed post-off contact. The next mechanical issue is relative digit spread and forward reach under load, not gross arm depth alone. No safe stop or successful polyphony claim.

Frozen 686f84e settle17 on 20314020/21 × reference20 and stackHi40 gave 11/12 (G5 3/4, Eb5 4/4, F#5 4/4). Each trial is a separate simulation using identical mechanical settings and one profile. The G5 trials include a 24.30–27.96 mm optically measured longitudinal return before retraction and strike. No pre-approach contacts, unwanted spans, slack or clipping. Worst absolute event error 17 ms, peak normal load 2.377 N, joint excursion .004888 rad, minimum case clearance 9.994 mm and finger gap 3.066 mm. Peak all-motor current .540 A within mixed caps, maximum recorded bank speed 39.34 rad/s, peak modeled temperature 25.50 °C in these short tests, line range .143–25.989 N. The failed 20314021 stackHi G5 had 1.001104 mm pad compression, still a failure under the unchanged 1 mm gate. That difference is smaller than practical physical calibration uncertainty. Only two new seeds. Do not infer general reliability.

## Replay

Run from training in an environment with MuJoCo. Each command requires a new directory. CSV summarizes the archived link-* files. Fault cases are preserved, including unsafe aborts. 343 tests passed. Sparse archive of 4707772 with default arm reproduced the historical 20312711 stackHi frame-link case with all 284 events and 142 contact spans exactly equal. This is a stock regression, not transfer of the entire piece to long. Of 56 archived trials 27 passed across heterogeneous tasks and development fixtures, not a success-rate estimate. The old mount is still default. These comparisons use the same direct semantic provider. No raw framebuffer, external hardware or learning claims.

```powershell
python -m openhand_rl.candeur_duet old --seed 20313820 --segment whiteG probe --shape voice2
python -m openhand_rl.candeur_duet ref --pose arc --seed 20313820 --segment probe --shape arcA
python -m openhand_rl.candeur_duet small --pose link --seed 20313820 --segment probe --shape draw2 draw3
python -m openhand_rl.candeur_duet soft --pose softarm --seed 20313820 --segment probe --shape draw2 draw3
python -m openhand_rl.candeur_duet long --pose long --seed 20313820 --segment probe --shape draw1 draw2 draw3
python -m openhand_rl.candeur_duet scan --pose long --seed 20313820 --segment probe --shape slide1 slide2 slide3
python -m openhand_rl.candeur_duet dark --pose long --seed 20313820 --segment flatE sharpF --shape slide1 rail2
python -m openhand_rl.candeur_duet tune --pose long --seed 20313820 --segment probe --shape rail1 rail2 rail3 rail4
python -m openhand_rl.candeur_duet fresh --pose long --seed 20314010 20314011 --base reference stackHi --segment probe flatE sharpF --shape rail2
python -m openhand_rl.candeur_duet entry --pose long --seed 20313820 --segment entry13 --shape duo0 duo1 duo2 duo3
python -m openhand_rl.candeur_duet calm --pose long --seed 20314011 --base reference stackHi --segment probe --shape settleA settleB settleC
python -m openhand_rl.candeur_duet final --pose long --seed 20314020 20314021 --base reference stackHi --segment probe flatE sharpF --shape settle17
python -m openhand_rl.candeur_duet guard --seed 20312711 --base stackHi --segment complete --shape return
python -m openhand_rl.link_audit replay.csv
```
