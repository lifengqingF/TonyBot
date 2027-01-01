# Fixed installation screen • La Candeur m1–4

The reference remains 76dbdb6. Run the frozen lead controller, 18 current commands, original mixed limits, SSI approximation, camera-derived three-view semantics and detached 900 ms eighth clock. Same [historical score and fingering](reduced18-la-candeur-return.md). No new learning or feedback. Only the opt-in --setback-mm flag enables installation names and telemetry. Positive moves the shoulder toward the player along −Y once before reset. Install the entire base and motor pack at this registration. Height, pitch and all relative dimensions are unchanged. The simplified transmission has no installation-dependent connector or harness loads.

### Geometry and evidence

World coordinates in mm. White key front y=0, top z=40, pitch 23.5. The original illustrative rail occupies x ±225, y −36 to −6, z 0 to 35. Bed covers x ±225, y −6 to 130, z 0 to 12. Preserve all masks, contact laws and key positions. Newly named capsules have radius 18 and unchanged density-derived inertias. Upper_arm_shell and forearm_shell each have 320 between sphere centres (356 overall), masses 150 and 120 g. Wrist_adapter is 80 between centres (116 overall), 300 g lumped mass. Lowercase names in telemetry. These envelopes omit detailed bearings, fasteners, palm shell, clothing, cabling and bracketry.

At neutral the wrist capsule spans y −128 to −48 between centres. In the original open-front 20312320 trajectory the front end sweeps into the hypothetical rail by 1.311 at 1731 ms. For distal centre (x,y,z) above and in front of the rail, distance to its corner is hypot(−36−y,z−35). Subtract 18 for clearance. Required additional rearward displacement for tangency is max(0, sqrt(max(0,18²−(z−35)²))−(−36−y)). Peak 1.807 mm for this frozen trajectory only. Tangency leaves no manufacturing allowance and moving the base changes key leverage and trajectory.

With the original rail enabled at zero setback, the wrist contacts the front rail in 22 intervals totalling 773.5 ms. Maximum compliant penetration 0.199 mm at 20580.5 ms. The rail already deflects the arm so this understates the interference on the open trajectory. Bed minimum 18.165 mm. No other rail contacts. Only 30 pairs. Unobstructed zero-setback row matches all non-config results of the previous lead run.

Each 29.15 s rail run checks 23 robot geometries against both solids at every 0.5 ms physics step. Installation distances are evaluator-only. All retained tests use fixed dimensions. Removing the case is restricted to the separate open control.

| Development 20312320 | Pairs | Wrist gap mm | Thumb middle link gap mm | Strict |
|---|---|---|---|---|
| 0 mm | 30 | −0.199 | 5.952 | fail |
| 3 mm | 32 | 0.914 | 4.895 | pass |
| 5 mm | 32 | 2.510 | 4.213 | pass |
| 7 mm | 32 | 4.172 | 3.560 | pass |

Select 7 mm at 7a7e231 for the best minimum clearance tested. Thumb_bone1, a 3 mm radius capsule with 25 mm between centres, becomes limiting at 10462.5 ms. Further setback moves the thumb closer to the front. This selection is discrete and local. No optimized or certified installation tolerance.

## Held-out 7 mm results

Use the same seeds in each condition. Reference open versus enclosed produced identical rows except config in both cases. A 200 ms diagnostic sample puts the nearest pad centre at y=12.71 mm (thumb, radius 5). This sample alone cannot establish continuous edge clearance. Keys and pivots stay fixed. The controller uses the same projected marker targets, no privilege or state reset.

| Fixture | Seed | Pairs / spans | Min case gap mm | Strict |
|---|---|---|---|---|
| reference 20, rail | 20312400 | 32/32 | 3.435 | pass |
| reference 20, rail | 20312401 | 32/32 | 3.450 | pass |
| stackHi 40, rail | 20312400 | 32/33 | 3.530 | fail |
| stackHi 40, rail | 20312401 | 32/32 | 3.565 | pass |

Minimum bed gap 17.500 mm. Min finger gap 2.04 mm in the failed trial. Peak 1.764 N, maximum event error 11.5 ms, hold 158.5–171.5 ms, peak 0.640 A, no slack, clipping or case collision. Note 13 C6 little finger had spans 22569–22668 and 22670–22914 in half-ms indices. The missing 22669 contact sample fails continuity. No change to gates.


## Placement sensitivity

At 6 mm the original stackHi seed 20312400 passed. Fresh 20312410 and 20312411 passed 1/2 at reference, both with and without the rail, and 0/2 stacked with the rail. Open and enclosed non-config rows again matched exactly. All registered 32 pairs. Seed 20312410 split little-finger contact at both C6 attacks (notes 9 and 13), yielding 36 spans nominal and 37 stacked. Seed 20312411 split only note 13 when stacked (33 spans). Minimum enclosed clearance 3.157 mm. Peak 1.823 N, 158–179 ms holds, worst error 17.5 ms, no slack or clipping. The 6 and 7 mm fresh cohorts differ, so simple pass-rate differences cannot establish superiority.

At 5 mm the previous stacked 20312400 passed, while 20312410 still split both C6 contacts at reference and stackHi (35 and 36 spans respectively). Fresh 20312420 and 20312421 passed 2/2 reference and 1/2 stacked with rail. In stacked 20312421 both C6 spans split and cue 17 G5 had no permission (31 pairs, 33 spans). Minimum case gap 2.059 mm, peak 1.820 N, holds 152–178.5 ms and worst registered error 16.5 ms across the seven 5 mm follow-ups. No clipping, slack or case impacts.

Keep 7 mm as the clearance candidate only. Across 19 enclosed nonzero runs (3 initial, 4 at 7 mm, 5 at 6 mm, 7 at 5 mm), no case collisions occurred. This does not qualify the playing policy. Next isolate the two little-finger contacts under matched key loads before advancing.

## Reproduction

Use the existing MuJoCo environment in training. New output directories only. For automated summaries read config.installation.gaps_mm_ms as signed distance and time of minimum. With no case, only the analytic corner diagnostic is available.

```powershell
python -m openhand_rl.semantic_candeur free0 --policy lead --count 32 --seed 20312320 --setback-mm 0
python -m openhand_rl.semantic_candeur dev --policy lead --count 32 --seed 20312320 --setback-mm 0 3 5 7 --rail
python -m openhand_rl.semantic_candeur free7 --policy lead --count 32 --seed 20312400 20312401 --setback-mm 7
python -m openhand_rl.semantic_candeur normal7 --policy lead --count 32 --seed 20312400 20312401 --setback-mm 7 --rail
python -m openhand_rl.semantic_candeur stack7 --policy lead --count 32 --seed 20312400 20312401 --setback-mm 7 --rail --base stackHi --delay 40
python -m openhand_rl.semantic_candeur free6 --policy lead --count 32 --seed 20312410 20312411 --setback-mm 6
python -m openhand_rl.semantic_candeur normal6 --policy lead --count 32 --seed 20312410 20312411 --setback-mm 6 --rail
python -m openhand_rl.semantic_candeur stack6 --policy lead --count 32 --seed 20312400 20312410 20312411 --setback-mm 6 --rail --base stackHi --delay 40
python -m openhand_rl.semantic_candeur normal5 --policy lead --count 32 --seed 20312410 20312420 20312421 --setback-mm 5 --rail
python -m openhand_rl.semantic_candeur stack5 --policy lead --count 32 --seed 20312400 20312410 20312420 20312421 --setback-mm 5 --rail --base stackHi --delay 40
python -m openhand_rl.candeur_audit normal5 stack5 dev normal7 stack7 normal6 stack6
python -m pytest -q (Get-ChildItem tests/test_reduced18*.py).FullName
```

## Installation limits

A possible fixture is a rigid base plate indexed against a surveyed key front using fixed hole patterns or dowels and clamped before actuation. No sliding stage during play. Recheck the keyboard origin and camera extrinsics without moving the keys. Measure actual rail height and width, shoulder datum, structural deflection under load, cable routing and joint housing envelopes. No plate thickness, fastener strength, stiffness, assembly accuracy, real sensor calibration or fatigue life validated. The small open-loop rebound after release is sensitive to placement and key load. A successful play trial provides no proof of a safe de-energized hold or vertical withdrawal following a failed drive. Do not withdraw laterally under the keyboard. No new fault tests, tempo, score or legato claims.
