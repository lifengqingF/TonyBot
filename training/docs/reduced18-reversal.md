# Can off-key travel diagnose return preload?

Keep UNKNOWN. No new runtime probe, sensor-driven support, actuator, deployment or hardware purchase. The 18-current long rig retains its 7 mm installation and physical case. This study contains 52 offline direction-change runs and 16 matched instrumented playback attempts. Preserve observed48 and time78. The old stock 142, full m13, Eb5 and physical loaded stop were not tested here. The 79 ms residual concern remains.

## Air movement

Each run starts normally. At 1250 ms the last 18 current requests are held, with only M1 then varied. No state is set to a desired pose. Half-cosine ramps of 300 ms start at 1600, 2050, 2500 and 2950 ms, with 1 mA/ms slew bound. A camera fault requests a bounded M1 return. No notes are scheduled in this diagnostic window. The ordinary evaluator still records unready, sequence and contact_count as well as offline_reversal, so these cannot score as music.

Initial -50 to +100 mA passed the no-touch check on four development trials but brushed C#5 on 6/16 crossed trials. Those traces are rejected. Commit ed2c801 freezes +68 mA. Reusing 20316100/01 gave 16/16 contact-free, then 20316200/01 gave 16/16 independently. Each fixture crosses 20 and 40 ms camera latency with normal, -0.55 and -3 turns preload and 1.5x drag. No contact, key event, clipping or slack in those 32 runs. Minimum sampled index-to-key geometry distance 3.640 mm matched and 3.665 mm fresh. Identical M1 request traces within each block. No claim of safe use on hardware.

Packets use the existing SSI 14-bit angle with local timestamps, 4.4 mm effective radius, 1 kHz telemetry, 3 ms delivery, tracked q current with 2 mA RMS synthetic noise and 1 mA rounding. Camera capture is at 50 Hz with 0.125 pixel quantization and 0.05 pixel noise. We look for two consecutive captures at least 1 mm in the requested direction from the pre-turn median of index height minus middle height. The onset column uses the first qualifying capture, the confirmation column the second receipt. Encoder travel is retrospectively aligned to the first qualifying frame. No hidden joint data enters this estimate.

In 16 independent runs all 1696 expected image sets in [1300,3420) contained both markers in the survey, with index visible in each view. Yet only 16/16, 3/16, 14/16 and 6/16 respective transitions cleared the rule. Only 8/32 cycles yielded both directions. For the first descent, signed payout 0.300–0.471 mm overlapped across conditions. At 20316201/20, normal and partial preload both measured 0.2075 mm more on return than forward. Missing or ambiguous movement stays UNKNOWN. No classification by seed. See reduced18-air.csv and reduced18-air-deltas.csv (return delta_mm minus forward delta_mm within each cycle, blank if incomplete). Air severe-preload proximal return stayed above 1.61 N on fresh tests. Earlier loaded heavy trials at 20316000/01 with severe backoff went slack. Those use different fixtures and motion, so this comparison only warns against extrapolation.

## Axial outlet sensitivity

Instead of another pulley, hypothesize an axially floating 3 mm housing ferrule seated against two 5 by 2 by 1.2 mm steel beams in parallel at the forearm outlet. Fixed to the forearm at (275,28,-12) mm, 45 mm axially before the wrist, envelope 10 by 18 by 10 mm, 1.2 g total incremental budget including gauges and wires. The added mass and inertia are in the model. No new rotating core inertia is assumed. The beams alone at 7.8 g/cm³ weigh about 0.187 g. Full ferrule, wiring, isolation from surrounding housings and axial alignment remain unverified. Envelope is not a collision solid. No claim of CAD fit.

Nominal 200 GPa material gives 1.3824 MN/m combined stiffness in series with the return outlet. At 29.56 N, estimated deflection 21.38 micrometres and root stress 154 MPa. Proposed 40 N range is not a fatigue rating. Sensor plant approximates housing compression by local return reaction with ±0.06 N motion-dependent bias plus 4% of the signed line differential. This assumes the housing can float without unknown clamp reactions. No actual conduit stress solution. Apply 1 microstrain play, 1 ms lag (159 Hz), ±3% gain, ±0.06 N zero offset, 0.025 N RMS noise and 0.02 N quantization at 1 kHz, 3 ms receipt. Existing base bridge has 2 ms receipt. Neither gate reads true tension. Installed two-direction calibration under joint motion and external pulls would be required.

Offline 20 ms samples of the two heavy normal runs gave 930 poses. Reconstruct the 0.82 m cubic Bowden envelope using the long rig. Minimum centerline radius 68.49 mm, maximum bow 92.90 mm and minimum modeled tube-to-forearm-shell gap 10.96 mm. Wrist-axis distance 54.34 mm and peak additional shoulder gravitational moment 5.62 mNm. These are a single line and limited poses. They omit exit-to-hand articulation, 35 other lines and real constraints on the free bow. At 0.8 mm core diameter nominal outer fibre strain d/(2R) is about 0.58% on that curve. A tighter outlet, wear, creep and cycle life require actual material and bend tests. No new idler or fatigue claim.

## Shadow decisions on matched loaded trials

Reuse 20316000/20 and 20316001/40 including all 16 beam-screen cases. The shadow rules were explored on these matched traces, without independent qualification. They latch on either stream missing, late or saturated. Flat floors are 0.15 N base and 0.25 N outlet. Rate mode projects recent four-ms decreases 4 and 5 ms forward. The unchanged cushion detector supplies only a first-engagement cue. Truth is used offline to count actual slack ticks between 6600 and 7800 ms.

Flat permission missed 5/6 slack cases for 15 half-ms ticks. Rate mode had zero false slack ticks but allowed both partial fixtures at first contact before latching 3.5 and 5.5 ms before slack. It also blocked 3/6 nominal trajectories before 6900 ms. Only 3/6 maintained eligibility to release. Neither qualifies. Six separate packet corruption checks at 6729 ms (two ends times loss, stale or saturation) each stopped 14/14 otherwise open traces. The other two were already blocked. No physical stop actuation.

Nominal music fell from the archived 2/6 base result to 0/6 with the new mass and compliance. All six produced actual G5 and D5 pairs. At 20 ms the little finger reached 1.00645 mm penetration. At 40 ms light D5 held 920.5 ms, medium was 24 ms late. Heavy was 65.5 and 111.5 ms late. Do not adopt this installation. Isolate mass from compliance before considering any mechanical change.

## Reproduction

~~~powershell
python -m openhand_rl.reverse_screen devCopy dev
python -m openhand_rl.reverse_screen initialCopy fresh
python -m openhand_rl.reverse_screen matchCopy matched
python -m openhand_rl.reverse_screen verifyCopy check
python -m openhand_rl.reverse_audit air.csv air-dev air-fresh air-matched air-check
python -m openhand_rl.beam_screen pairCopy pair
python -m openhand_rl.outlet_audit outlet.csv
python -m openhand_rl.outlet_sweep sweep.csv
python -m pytest -q (Get-ChildItem tests/test_reduced18*.py).FullName
~~~

Audit scripts read retained inputs under artifacts/reduced18. The original air-dev preceded the nearest-gap logger. Local incremental prerequisite 69015785d8e46f6a77873bf62820e28494ffd169.
