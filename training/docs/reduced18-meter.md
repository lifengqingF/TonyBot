# Does a load indication justify extra M1 current?

No. Both detectors reported real index engagement during severe return-line slack. Keep all sensing offline, with no new support waveform or calibration authority. Preserve the existing 18 current outputs, long 7 mm installation, piano case, mixed caps, 900 ms eighth clock and all original gates. D5 is scheduled at 6800 during held G5. No Eb5 or complete bar, no stock 142 rerun, no audio claim. The prior loaded stop with 79 ms residual contact is still unqualified.

## Physical hypothesis and signal limits

The index cushion already slides on the distal link axis. It has 3 g moving mass, 13 mm outer diameter, 800 N/m passive stiffness, 3 Ns/m damping and -0.2 to +3 mm travel. A possible noncontact measurement is an axially magnetized 2 mm diameter by 1 mm pellet embedded in the moving backing with a wired linear Hall element on the fixed distal cap. Assume a 3 by 3 by 1 mm board, approximately 4.5 mm initial face gap shrinking to 1.5 mm, flex exiting dorsally, screened from motors. At assumed density 7.5 g/cm³ the pellet alone weighs about 24 mg. Target less than 0.2 g fixed board and wiring. These are packaging budgets, not parts selected or checked against CAD. The simulation preserves the original mass and spring by assuming equal material substitution, no moving wire and negligible magnetic interaction. No verified strength, field linearity, temperature, cable routing, cost or manufacturing fit. Calibration would require a jig at measured axial displacements, both directions and multiple loads, rest zero before each run, then independent installed dynamic testing. Compression includes inertial motion, internal damping and off-axis loading. It cannot establish normal force or which key was hit.

Only the sensor adapter projects the relative backing and distal body transforms onto the sensing axis. It applies a 12 micrometre play half-width, ±5% gain, ±35 micrometre offset, 1.5 ms first-order lag (about 106 Hz), 12 micrometre RMS Gaussian noise and 10 micrometre quantization. Position is the most recent kinematic cache, up to one additional 0.5 ms physics step old. No contact, key depth, tendon tension or joint coordinates enter the observer.

Each 1 ms packet at t has receipt t+3 ms. Columns in config.pad_meter.rows are t, receipt, filtered mm, existing 14-bit SSI code, tracked q current A, requested A, SSI timestamp in microseconds and trip-free flag. The SSI model uses ±1.5 degree sinusoidal INL, nominal 29 microseconds M1 age with ±2 microseconds jitter at the last of eight driver intervals, giving 2.590–2.593 ms age at delivery. The tracked q current averages the first 0.5 ms of each ms, with simulated 2 mA Gaussian noise and 1 mA resolution. These are synthetic driver estimates, no full switching or real shunt characterization.

Two causal comparators frozen at c9854ba require two consecutive samples during the approach, positive command and current above 0.20 A and wrapped three-ms shaft velocity between 8 and 65 rad/s. Shaft comparator requires a drop exceeding 2 rad/s from the prior seven estimates. Cushion comparator requires more than 0.18 mm above the 6400–6599 ms median. This is displacement, not a force threshold. Timestamps and driver validity are checked. The observer is offline, does not implement a hardware watchdog and cannot enable current. Only the evaluator checks actual contact afterwards.

## Matched evidence

Seven development simulations used 20315800 at 20 ms. Two fresh fixtures 20315900 at 20 ms and 20315901 at 40 ms each used seven conditions. Camera age is confounded with fixture here. All use soft48 from the beginning, without a range head. Three nominal loads are 46, 50 and 54 g. Additional 54 g diagnostics include 1.5x Bowden drag on both routed axes, three turns less M1 preload (2.25 mm total adjuster change), early withdrawal at 6650 at 5 mA/ms and a separate recessed test fixture. The latter retains D5 mass and hinge but uses a 2 mm cap at 24 mm top instead of 10 mm at 40 mm. Neither negative control can score music. All other collision geometry stays live.

The recessed key unexpectedly made contact at 6741–6742.5 ms. Use its earlier interval as the matched unloaded comparison, never count it as a complete negative. The nominal and recessed heavy M1 requests and sampled currents were identical through 6739 ms on both fresh fixtures. At the nominal cushion detection receipts 6728 and 6726 ms, nominal vs recessed readings were 0.30 vs 0.01 and 0.26 vs -0.03 mm, while encoder codes differed by just two counts. Current alone did not separate the cases. Earlier withdrawal yielded two fully negative fresh runs, with different commands.

| Fresh cases | Shaft detection delay | Cushion detection delay |
|---|---|---|
| Six nominal | 11.5–12.5 ms | 6.5 ms |
| Two higher drag | 11.5–12.5 ms | 7.5 ms |
| Two loose | 16–16.5 ms | 6.5–7 ms |
| Two recessed | 10.5–12 ms | 7–7.5 ms |

Both comparators detected the first contact on an actual D5 span in 12/12 fresh positive runs, with zero early detections and 0/2 false positives on withdrawal. Development was 6/6 and 0/1 respectively. These counts cover only the first event. The six nominal fresh cases had 72–74 ms remaining until scheduled onset for cushion and 66–69 ms for shaft, before any further actuator lag.

Neither comparator is an integrity check. In fresh loose fixtures the return branch first went slack at 6714.5 and 6715.5 ms, before contact. Both detectors fired in both runs. One exceeded the 1 mm penetration limit at 1.0174 mm. The recessed fixtures had later slack too. Both high-drag cases registered no D5 event. Strict fresh nominal music was 2/6 with light 1/2, medium 1/2 and heavy 0/2 (79.5 and 110 ms late). Development nominal was 1/3. No sensor is promoted. Before additional loading, consider an independently measured return-line preload at the base fairlead and validate it under both liner friction and slack. Proximal tension alone cannot guarantee distal engagement.

## Reproduce from training

~~~powershell
python -m openhand_rl.meter_screen devCopy dev
python -m openhand_rl.meter_screen negativeCopy negative
python -m openhand_rl.meter_screen freshCopy fresh
python -m openhand_rl.meter_audit audit.csv meter-dev meter-negative meter-fresh
python -m pytest -q (Get-ChildItem tests/test_reduced18*.py).FullName
~~~

The audit reads retained originals under artifacts/reduced18. See reduced18-meter.csv for every outcome. Increment prerequisite e0ceb37267517254d600b00303575bff045690d1.
