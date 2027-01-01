# Capture clock and camera calibration at 1,000 ms

Baseline b389888 remains available. Use b1f4f1c for the first full
screen. From training, run each command on one line with new directories.

    python -m openhand_rl.reduced18_tolerance RUN20 --capture --delay 20 --seed 20304000 --count 4 --cases reference yawLo yawHi stackLo stackHi low high heavy
    python -m openhand_rl.reduced18_tolerance RUN40 --capture --delay 40 --seed 20304000 --count 4 --cases reference yawLo yawHi stackLo stackHi low high heavy
    python -m openhand_rl.capture_report RUN20 RUN40 results.html
    python -m openhand_rl.capture_diagnostic FRAMES

MuJoCo renders RGB at 50 Hz. A FIFO delivers complete image detections one
or two frames later. Only the 340 ms late F4 accumulation window uses the
validated packet capture time at effective gain .00025 A/pixel. Integration
and the unmodified 140–210 ms readiness window still use receipt time and
absolute raw error below eight pixels. No predictor. Invalid observations
latch the original abort. Camera cadence and fixed latency are assumed.
These runs do not qualify jitter, 60 ms delivery or longer outages.

The opt-in capture policy averages the middle, ring and little horizontal
centroids at 750 and 1510 ms after E4. Empirical references of 10.4 and
41.8 pixels are specific to this camera and motion. The first adjusts thumb
opposition. The second trims shoulder yaw and index spread. A timed middle
spread pulse clears the departing thumb and a little-finger pulse gives
the ring more room. Only motor currents change. Joint-side cable travel,
rotor take-up and all reported clearances are evaluator-only. A calibrated
centroid is not a measurement of physical clearance.

All tests use the original passive assembly, 18 motors, .675 A cap and
unchanged strict gates. See [mechanical profiles](reduced18-tolerance.md).
stackLo and stackHi combine the low and high errors respectively with
the corresponding ±5% driven yaw error. Seeds are matched across both
delays and all profiles. The four seeds represent four independent fixtures.

## Failure history and paired results

Raw directories under artifacts/reduced18 have prefix capture-. Initial
dev20 and dev40 replayed 20302101 on reference, low, high, yawLo and
yawHi, all 10 passed. Pilot added every-step ring/little measurement and
a middle pulse. Four of five passed at 40 ms, with nonpad E4 contact and
missed G4 in stackLo. Pilot-b reversed the middle pulse and added early
camera-based thumb correction. All five passed. These are development.

Fresh20 passed 31/32 and fresh40 passed 30/32. Both stackHi 20304002
runs aborted after the thumb pigment fell to nine pixels at 3660 ms.
The threshold is still 12 pixels. The exact 20 ms replay and five raw
RGB frames are in capture-frame. The other failure was a 181 ms G4 hold
on yawLo 20304003 with 40 ms latency. The G4 visual permission failure
from b389888 did not recur in any completed crossing. Minimum sampled
all-finger gaps were 2.404 and 2.246 mm respectively, below 3 mm.
The paired report checks exact frame ages and corroborates raw readiness
from rounded centroids. Only archived rounding uses a half-last-digit
allowance. The simulated controller still uses strict raw pixels.

Across the first screen the minimum every-step ring/little gaps were
3.309 mm at 20 ms and 2.529 mm at 40 ms. The thumb/index minima were
2.989 mm at both delays. These measurements come from geometry after
simulation and cannot be inferred to that accuracy from these RGB views.

## Follow-up approach policy

    python -m openhand_rl.reduced18_tolerance DEV --approach --delay 40 --seed 20304002 --count 2 --cases reference stackHi yawLo
    python -m openhand_rl.reduced18_tolerance CHECK20 --approach --delay 20 --seed 20304100 --count 3 --cases reference yawLo yawHi stackLo stackHi heavy low high
    python -m openhand_rl.reduced18_tolerance CHECK40 --approach --delay 40 --seed 20304100 --count 3 --cases reference yawLo yawHi stackLo stackHi heavy low high
    python -m openhand_rl.capture_report CHECK20 CHECK40 check.html

The opt-in approach policy changes thumb opposition only for a rightward
marker offset, delays G4 current onset by four ms and trims index spread
when the camera indicates excess rightward shift. Visual permission, the
release clock, actual contacts and the strict 140–180 ms hold are unchanged.
Development used two previously screened fixtures at 40 ms. adjust40 passed
4/6, losing the thumb twice. adjust-b40 and adjust-c40 passed 5/6 each,
with a stray index/A4 contact in each. Exact earlier policies are archived
as policy.txt under those directories. With the spread correction adjust-d40
passed 6/6. The follow-up check uses three new fixtures across eight profiles.
The isolated low and high cases ran as a second batch with the same seeds,
source and policy. Keep the initial failures separate from the follow-up.

All 24 runs per delay passed independently audited sustained contact
(384 press/release pairs across 48 simulations). Holds were 150.5–177 ms,
worst event error 15.5 ms and peak force 1.740 N rounded up. Thumb/index
minimum 2.987 mm. Ring/little reached 3.144 mm at 20 ms and 2.468 mm at
40 ms. All-finger sampled minimum was 2.251 mm between ring and middle.
Flag the sub-3 mm clearances. The trial count does not establish robustness
to untested fixtures, camera jitter, actual construction or rapid playing.

## Separate 900 ms feasibility experiment

    python -m openhand_rl.reduced18_margin NINE scale --profile nine --beat 900 --cap .675 --radius 42 --seed 20304400 --count 8 --workers 4

This is a separate nominal 20 ms model using the passive springs, fixed
900 ms clock, captured thumb window, current pulses and native visual
corrections. It does not transfer the two calibrated 1000 ms image samples
to different movement phases. No claim about delayed or perturbed operation.

Three development crossings starting at 20304200 failed raw G4 readiness
(nine-cross). Earlier index spread restored the three crossings (nine-cross-b)
and four full scales (nine-scale, 20304300). Their minimum sampled full-scale
gap was only 1.239 mm. Increasing the first index lift from .026 to .046 A
gave three sustained crossings (nine-cross-c) with every-step thumb/index
minimum 2.257 mm. The final test also increased the second lift from .012 to
.021 A. Each earlier crossing directory archives its policy.txt for replay.

Nine-check sustained 8/8 fresh nominal scales, 64 actual simulated presses
and releases, 143.5–175.5 ms holds, 18.5 ms worst error, 1.729 N peak.
Every-step thumb/index and ring/little minima were 3.247 and 5.340 mm.
All-finger sampled minimum was 2.916 mm (middle/index), a sub-3 mm warning.
This is nominal feasibility only. Keep the 1000 ms approach policy for
matched tolerance and 40 ms tests. No physical safety margin is established.
