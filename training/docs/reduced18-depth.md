# Indexed neutral arm and raised-key reach

## Scope and restoration

Default assembly remains original. All alternative builds are opt-in fixed neutral registrations for an entire trial. No pose switch, carriage, joint servo, gravity cancellation or simulated state input. A fixture change requires mechanical re-indexing and spring adjustment before running. The 18 current requests retain stage2, SSI approximation, .5/.675 A mixed limits, tri-view semantic observation and absolute event scoring. No hardware, thermal soak or autonomous switching demonstrated. The source is the previously audited 1851 Paris Benoît aîné plate 410 B, BnF scan IMSLP 888592. Single-note drills preserve register, digit and written duration but start each isolated attack at 1350 ms. They are not m13 performance.

## Mechanics

Base coordinates, 7 mm setback, 320 mm arm links, 80 mm adapter, 18 mm shell radius, rail, bed, and keyboard are unchanged. With nominal upper angle −.9 and elbow 1.5 rad, solve planar two-link geometry for a fixed endpoint shift. Counter-index wrist pitch so the adapter remains horizontal, then incline the palm. Keep the physical yaw axis vertical. At assembly, use differences in unloaded CAD gravity moments to set fixed torsion spring rest offsets, Δangle = Δmoment / stiffness. This is done before integration only. The upper and forearm drive pairs retain 25 mm leverage and their nominal 2.795 and 1.417 N antagonistic preloads, wrist deviation 12 mm and 5 N. Existing eight passive cable branches and spring coupling remain. Assumes new termination lengths and wrap registration can keep neutral wire extension. Routing, packaging, spring fatigue, and mounting tolerances remain unvalidated. No mid-run correction of tendon length.

The wrist endpoint now extends over the rail. The survey computes distance to its top in that region and to the corner before it. Full collision shells and exact geom-pair distances remain active. A CAD coding error in 0000907 dropped the palm quarter turn. Three early identity aborts in depth-near are retained. Fixed at 30df7b8. An initial probe failed before reporting because tuple-valued positions had no tolist method. Fixed at bfe0d1c.

| Build | Forward / up mm | Palm dip rad | Middle marker observed x / y / z range mm |
|---|---|---|---|
| original | 0 / 0 | 0 | −32…−3 / 32.5…33.8 / 62.4…65.6 |
| near | 30 / 14 | .080 | −33…−3 / 63.4…64.8 / 69.7…72.6 |
| mid | 34 / 17 | .070 | −34…−3 / 67.2…68.9 / 73.5…76.6 |
| high | 42 / 19 | .105 | −34…−3 / 75.6…77.0 / 72.2…75.7 |

These are optical samples of limited unloaded current sweeps from 800–4300 ms, not guaranteed workspace limits. M13/M15 move in opposition and together, then M12 sweeps laterally. Half-cosine ramps last 500 ms. The following scheduled G5 trials failed. Early near and mid trials also produced wrong contacts. Deep (38 / 16, dip .10) reached both black keys but the thumb brushed C#5. High feather30 passed both at 20313821 and 4/8 on paired 20313900/01 where stock reached neither (0/8). A sparse archive replay of 254ba04 reproduced both development rows excluding elapsed and provider runtimes.

## Results

Arc keeps the high posture (upper −.755505, elbow 1.309803 rad) and reduces wrist deviation torsion to .155 Nm/rad, retaining neutral bias. Main CAD preload changes are +.25310 Nm shoulder pitch and +.03879 Nm elbow. ArcA advances the 175 ms black pickup by 42 ms and advances release by 7 ms. The black front is at y=55 mm. Both native pixel permission and apparent marker depth remain required. Baseline never crossed this boundary in isolated drills.

Fresh 20313910/11 crossed with reference20 and stackHi40 gave 8/8 strictly sustained single-note trials (two unique mechanical/noise seeds, two combined conditions, two notes). Eb5 holds 896–910 ms and F#5 holds 3588–3610.5 ms. Worst event error 11.5 ms, peak 1.281 N and .450 A, max pad compression .677 mm and joint excursion .00399 rad. Minimum case clearance 13.225 mm and minimum finger gap 2.987 mm. No wrong contacts, slack, clips or extra spans. Markers cannot certify millimetre clearance. Two stackHi trials reproduced from a 7be2dad sparse archive with exact records except runtime. Arc did not preserve isolated white G5. Several trials brushed neighbours and two remained loaded on abort. Additional staged lift also failed.

Level reorients the existing deviation pin from a tilted axis to vertical at neutral. Light also reduces its torsion rate to .095 Nm/rad. These are separate assembly assumptions. Both reached both black keys in development. A 13 mm pad cannot fit cleanly between 12.8 mm wide black keys spaced 23.5 mm apart at their narrowest section. G5 must be approached in front or by an appropriate angled path. Avoid transferring isolated success across assemblies.

The matched M12/M18 screen used depth_screen.py and the existing duet.run plant. The closest optical G5 approach in center1 reached x=46.7 mm for target x=47 but flexion carried the pad across F#5 and F5. Later steering reduced onset delay to 234 ms at best, still over 20 ms and with pad compression over 1 mm. No activation of the two-voice m13 passage or combined claim. Next investigate a depth-selective transmission with more longitudinal motion independent of wrist yaw. A measured 1–2 mm range under the tested slow pitch/elbow ramps is far below the 23 mm original shortfall. A locked change of registration is only suitable for separate drills. Do not use it as a live move or infer a physical minimum from the screen.

## White regression and accounting

Stock assembly on the modified code (depth-guard) matched the historical frame-link 20312711 stackHi 142-pair run exactly for all events and 142 contact spans. Sparse 9a9e23f control (depth-white) also matched. These are replays of one successful fixture, not independent successes. Opening 122 are detached pulses, subsequent 20 include written durations. The original 20311752 stackLo stage2 white scale matched all eight pairs and contact records. No new profile is default. 81 records including repeats, development and failed mount. The 23 passing rows across different tasks are not a qualification rate. See reduced18-depth.csv.

## Reproduction

From training with the native Python environment, use fresh output directories. The depth_audit CSV reads all archived depth-* folders. Frame commands use physical marker estimates, no qpos or key state. Raw sources and faults are retained even for the three incorrect-frame runs, the two stock complete replays and development cases. The regression suite passed 338 tests.

```powershell
python -m openhand_rl.candeur_duet stock --seed 20313821 --segment probe flatE sharpF --shape voice2
python -m openhand_rl.candeur_duet near --pose near --seed 20313821 --segment probe flatE sharpF --shape key1
python -m openhand_rl.candeur_duet mid --pose mid --seed 20313821 --segment probe flatE sharpF --shape key1
python -m openhand_rl.candeur_duet high --pose high --seed 20313821 --segment probe flatE sharpF --shape key1
python -m openhand_rl.candeur_duet deep --pose deep --seed 20313821 --segment flatE sharpF --shape voice2
python -m openhand_rl.candeur_duet soft --pose high --seed 20313821 --segment flatE sharpF --shape feather velvet evenK
python -m openhand_rl.candeur_duet fit --pose high --seed 20313821 --segment flatE sharpF whiteG --shape feather30
python -m openhand_rl.candeur_duet original --seed 20313900 20313901 --base reference stackHi --segment flatE sharpF --shape feather30
python -m openhand_rl.candeur_duet fresh --pose high --seed 20313900 20313901 --base reference stackHi --segment flatE sharpF --shape feather30
python -m openhand_rl.candeur_duet arcnew --pose arc --seed 20313910 20313911 --base reference stackHi --segment flatE sharpF --shape arcA
python -m openhand_rl.candeur_duet arc --pose arc --seed 20313821 --segment whiteG --shape arcA arcB arcC back1 back2 back3
python -m openhand_rl.candeur_duet arcblack --pose arc --seed 20313821 --segment flatE sharpF --shape arcA
python -m openhand_rl.candeur_duet level --pose level --seed 20313821 --segment whiteG --shape axis1 axis2 axis3 axis4
python -m openhand_rl.candeur_duet levelb --pose level --seed 20313821 --segment flatE sharpF --shape axis1
python -m openhand_rl.candeur_duet light --pose light --seed 20313821 --segment whiteG --shape pin1 pin2 pin3
python -m openhand_rl.candeur_duet lightb --pose light --seed 20313821 --segment flatE sharpF --shape pin1
python depth_screen.py steering
python -m openhand_rl.candeur_duet guard --seed 20312711 --base stackHi --segment complete --shape return
python -m openhand_rl.route_screen scale --seed 20311752 --base stackLo --delay 20 --guard --budget mixed --paths stage2 --inner ssi --links single --trip-motor 1 --at 0
python -m openhand_rl.depth_audit replay.csv
```
