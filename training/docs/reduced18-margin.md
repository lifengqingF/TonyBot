# Shoulder yaw reserve on the full 18-motor assembly

Run from training with python -m openhand_rl.reduced18_margin OUT scale
--beat 1200 --radius 42 --cap .675 --seed 20298200 --count 8 --workers 4
on one line with an unused output directory. Raw records in artifacts/reduced18
include normalized source hashes, actual weighted-key events and failures.
Use the exact stage commit for source hash matching.

| Run prefix yaw- | First seed | Count | Radius mm | Cap A | Strict passes |
|---|---:|---:|---:|---:|---:|
| dev (cross) |20298000|2|42|.675|2|
| reference |20298100|1|25|.75|1|
| stock |20298100|3|25|.675|0|
| long |20298100|8|42|.675|8|
| check |20298200|8|42|.675|8|

The first three long cases also serve as paired comparisons. Stock requests
exceeded the cap for 10,268 half-ms steps per trial from 4.516 s to 9.650 s.
Two completed the notes and one missed G4 preparation. All fail. This rules
out the unchanged drive law at this cap. Other 25 mm policies remain untested.

The task clock, group coordinator and finger drives stay fixed at 1200 ms.
Both yaw branches use the new moment arm in the physical tendon length law.
M12 feedforward is multiplied by 25/42. All 18 rotors have the chosen limit.
Only rendered RGB positions enter feedback. The evaluator records yaw.trace
every 10 ms as ms, request A, applied A, spare A, ideal joint reserve Nm,
rotor rad and rad/s. near_limit_s tracks less than 10% spare each physics step.
Motor reserve_Nm is rotor-side. Ideal joint reserve multiplies this by radius
over 5 mm spool radius, assuming 0.06 Nm/A and lossless transmission.

| Phase | 25 mm nominal A / joint spare Nm | 42 mm derated A / joint spare Nm |
|---|---|---|
| F4 to G4 peak 4.69–5.00 s | .7315 / .00555 | .43542 / .12075 |
| Hold from 5.29 s | .6955 / .01635 | .41399 / .13155 |

Nominal yaw runs below 10% spare from 4.516 s to the end. The larger sector
never enters this range. Both 42 mm batches sustained all 128 strikes,
152.5–176.5 ms holds, at most 15 ms event error, 1.785 N peak rounded up,
minimum interdigit clearance about 1.97 mm. M11 now has only .035 A spare.

A hypothetical .102 Nm extra yaw load would leave just .01875 Nm at peak
in a static calculation. No such load was simulated. Ideal 95% support
remains. An 84 mm effective diameter requires more cable travel and room.
Added inertia, packaging, friction, heat endurance and build tolerances
remain unverified. The cap is a sensitivity test, not a continuous rating.

## 1,000 ms experimental stage

The 1200 ms records above belong to 1f4bb9b. For the faster runs use
--beat 1000 --radius 42. Keep the 550 ms lead and the original acceptance
criteria. The thumb uses the same late visual correction window. The two
timed shoulder pulses start 150 ms after E4 and F4 respectively. To replay
earlier pilots substitute the two signed coefficients in SectorPolicy.prepare
before multiplying by 25/42. All pilots used cross, .675 A, seeds 20298300–301.

| yaw-fast- suffix | First / second contribution A before scaling | Sustained |
|---|---|---|
| dev | −.105 / −.160 | 0/2 |
| b | −.043 / −.070 | 0/2 |
| c | +.015 / −.115 | 2/2 |

The early pilots produced wrong-digit contact and missed preparation.
In the first pilot the thumb overlapped F4 and G4. Both failed versions
are retained as logs with source hashes. The final pulse pair is frozen
for all scale runs below. No tuning used these held-out fixtures.

| yaw-fast- suffix | First seed | Cap A | Sequence | Sustained | Min sampled gap |
|---|---:|---:|---:|---:|---:|
| cool |20298400|.675|8/8|8/8|.459 mm|
| normal |20298500|.75|8/8|7/8|.472 mm|
| pair (repeat) |20298500|.675|1/1|0/1|same as matched case|

The 16 unique scales had 145.5–180 ms holds, worst event error 19 ms,
peak force 1.839 N. Seed 20298500 had a missing C5 pad contact sample
at 7532 ms between contact intervals ending at 7531.5 and starting at
7532.5 ms, before key-on at 7534 ms. The paired replay reproduced every
contact and key event. Both fail sustained acceptance. The cap was never
active in these runs. Different seed sets explain the batch difference.

M12 reached .48244 A at 3.93–4.10 s, leaving .09705 Nm ideal joint
reserve under derating or .13485 Nm nominal. The former is less than
the hypothetical .102 Nm load. The minimum sampled gap occurred between
thumb pad and index at 3100 ms. No room to infer real clearance from
camera precision. Keep 1200 ms as the reference until C5 contact and
thumb clearance are more robust. No higher speed tested.

Generate the local report with python -m openhand_rl.yaw_report OUTPUT.html.
The 53 reduced18 regression tests passed. The fast peak test originally
expected the discarded .160 pulse and was corrected to the final .115.
