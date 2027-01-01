# Fixed registration, two voices in measure 13

Source is the existing 1851 Paris Benoît aîné BnF public-domain fixture, plate 410 B, IMSLP 888592 page 3. The upper G5 uses printed 5. Middle on E flat is an ergonomic assumption. At 900 ms per eighth, the lower voice rests one eighth under the upper note before entering. The two-note probe keeps both written lengths and omits the rest of the bar. Time zero includes a slow approach. All development was manual current shaping. No weights were learned.

## Reach diagnosis

For duo3 at 5750 ms while little holds G5, observed middle x/y were about −32.7/63.34 mm. The offline pad centre was −32.94/63.01/77.66 mm. The target centreline is −11.75 mm, with the raised region starting at y=55 mm. This gives 21.19 mm missing laterally despite 8.01 mm inside the depth boundary. Little was at x/y=44.60/43.85 mm. See pitch_audit in the JSONs for signed region and joint data. No evaluator pose or contact is sent to the controller.

Relative middle minus little Jacobian in mm/rad, local to this loaded pose. These are free geometric derivatives, before contact reaction.

|coordinate|yaw|forearm turn|wrist deviation|middle spread|little spread|
|---|---:|---:|---:|---:|---:|
|X|−19.17|22.48|−38.81|87.73|−66.66|
|Y|−77.54|−40.65|−62.5|1.44|26.03|
|Z|0|64.09|−46.02|6.68|−6.82|

M4 locally needs +0.2415 rad from 0.0854 to 0.3269 rad within 0.52 rad. At 7 mm radius that is 1.69 mm per branch and 0.00966 Nm extra spring torque at 0.04 Nm/rad, about 0.115 A ideal static increment with a 5 mm reel and 0.06 Nm/A. It moves the middle about +0.35 mm in Y and +1.61 in Z. Little has zero direct M4 derivative but the palm reacts under load. M8 has only 0.04685 rad positive travel left. Large forearm turn would change height. Instead clear4 coordinates M4/M8, M6 ring clearance, M12 yaw and M18 deviation with the fixed long balance, M13/15 return brake and M17 support. Estimated motion from the three synchronized views trims approach. Actual optical permissions remain mandatory. No mid-run mounting, preload or key changes. Sampled 4.8–7 s M4/M8 joint-side travel in the passing clear4 was 1.31/1.92 mm, which excludes stretch and is not total spool stroke.

## Strict results

All 18 current channels and mixed limits, 7 mm installation with rail/bed, ±20 ms clock and hold, continuous contact, 4 N, 1 mm pad, 0.005 rad joint excess, drive and clearance checks retained. Each folder under artifacts/reduced18/span-* preserves full successes and failures. CSV is an evaluator summary. Timing of matched events alone does not score missing or wrong notes.

* Development 2/28 across variants on one reference fixture 20313820. Only clear4 and clear5 passed. Frozen clear4 on e2a6614 had G5 5001.5–8601.5 ms and E flat 5911.5–6796 ms, one contact span each. Optical authorizations at 4800 and 5700 ms. Peak 2.340 N, 0.54 A, 0.907 mm pad and 0.00467 rad joint excess. No clip or slack. Minimum digit and case gaps 6.979 and 10.057 mm. Drive tension 0.163–25.896 N. Independent sparse source replay of clear3 failure and clear4 pass reproduced the records except runtime.
* Frozen clear4 fresh 0/4, two new seeds 20314100/101 each under reference20 and stackHi40. All eight intended on/off pairs registered but little touched F5 in all four and F sharp in three. One G5 split, three timing/hold failures, worst G5 onset 336.5 ms late, one 1.031 mm pad excursion. Peak 2.750 N, 0.54 A, no clipping or slack, minimum case 9.55 mm, finger 6.78 mm. Peak line 28.36 N exceeds the preliminary 26 N load case. At 28.36 N use at least 56.72 N per ideal reversal before any design factors.
* Original default 3a5120c sparse replay 20312711 stackHi return matched frame-link exactly on 284 events and 142 spans with the case present. Opening 122 detached pulses and 20 subsequent written notes. This does not validate the complete piece on the experimental hardware.
* Full measure transfer b2e8525 failed. Index authorized for D5 at 6600 ms. Last measured x/y at capture 6680 was −23.94/68.14 mm, behind the black front. Actual C sharp at 6788–7336.5 ms, G5 off early at 7662.5, no D5. Peak 5.259 N, pad 1.078 mm and 33 slack steps. No credit for planned events. The next revision requires a visible D5 marker at least 9 mm forward of the black front on the permission frame. This provisional reserve assumes a 6.5 mm pad radius plus 2.5 mm allowance and cannot guarantee subsequent trajectory clearance.
* Guarded d4bd443 denied D5, no C sharp event. E flat off 6760.5 ms, G5 off 6928.5 ms. Little remained on both F sharp and G sharp through step 25799. Peak 2.551 N, no slack. Abort is unsafe. Neither full-bar trial passed. Next address lateral regulation of the loaded little finger, front-row approach for index and real vertical unloading before repeating. Do not promote this profile.

## Packaging envelope only

The nominal drive radii for M13 and M15 are 55 mm. The balancing pair uses 60 and 40.8 mm at shoulder and elbow respectively. These are pitch radii, not housing diameters. A planning allowance of 3 mm retaining flange and 2 mm guard clearance outside each pitch circle gives minimum radial envelopes of 65 and 60 mm. Two such full discs on the 320 mm links leave 195 mm between guard envelopes along a straight segment. This says nothing about swept clearance to other axes. A 36 mm OD tube cannot contain these sectors.

One packaging option places a two-groove driven sector and a separate passive two-groove sector outboard of each hinge on a bearing-supported hub. Assuming four 3 mm lanes, 2 mm separator, two 2 mm side cheeks and 2 mm guard gap gives 20 mm additional axial stack before bearings and fasteners. Use separate tangential fairleads in each plane, independently locked tension adjusters and a removable cover. Keep drive and balance strands separate. Aim for an initial fleet angle below 2° as a design assumption. With 2 mm lateral offset, a straight run of at least 57.3 mm follows from 2/tan(2°). Moving the guides with the adjacent link needs explicit routing and stroke checks through all coupled rotations.

At an assumed 26 N branch load, an ideal direction change of 90° produces 36.8 N at a fairlead and 180° produces 52 N. Two coincident reversals could put 104 N on a support. At 20 mm cantilever that is 2.08 Nm bending before shock, wear or safety factor. A single 60 mm pitch line can transmit 1.56 Nm about the hub. Do not confuse it with net opposed torque. Each passive branch begins at 20 N (12.5 N/mm × 1.6 mm), or 16 mJ. At 26 N, 2.08 mm extension stores 27 mJ. Require measured line strength including termination efficiency and bend fatigue, sector root and bearing sizing, creepage, retension access and an actual swept-volume CAD check. No material or safety rating follows from these values. Sector inertia, bearings, cable exits and guide contacts are absent from the simplified dynamics. The 26 N basis is a load case, not a component specification.

## Reproduction

Run from training with the native MuJoCo environment. Choose fresh output directories. The unguarded bar needs b2e8525, the guarded one d4bd443. The pre-guard CSV covers 34 records and reduced18-span-final.csv includes all 35. The reduced18 pytest suite passed 349 tests.

```
python -m openhand_rl.candeur_duet replay_pair --pose long --seed 20313820 --segment entry13 --shape clear3 clear4
python -m openhand_rl.candeur_duet replay_new --pose long --seed 20314100 20314101 --base reference stackHi --segment entry13 --shape clear4
python -m openhand_rl.candeur_duet replay_bar --pose long --seed 20313820 --segment bar13 --shape clear4
python -m openhand_rl.candeur_duet replay_stock --seed 20312711 --base stackHi --segment complete --shape return
python -m openhand_rl.span_audit replay.csv
```
