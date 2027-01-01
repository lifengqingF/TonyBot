# 900 ms grouped controller under camera and mechanical variation

The nominal e437234 profile and 1000 ms approach remain separate.
Run from training with fresh output paths. All use 42 mm controller
calibration, 0.675 A caps and the 18-motor passive plant.

    python -m openhand_rl.reduced18_nine_screen FIXED --seed 20305100 --count 4
    python -m openhand_rl.reduced18_nine_screen JITTER --seed 20305100 --count 4 --delays jitter
    python -m openhand_rl.reduced18_nine_screen FAULT --seed 20305200 --count 2 --mode cross --delays startup early press hold release
    python -m openhand_rl.nine_audit FIXED

The screen pairs nominal mechanics with stackLo and stackHi, as defined
in [capture tests](reduced18-capture.md). Both combine ±1% bias, ±10%
passive spring rate, ±5% coupling radii, ±5% driven yaw radius, 0.03 N
friction and 0.10 N·s/m damping on each of eight passive branches. This
uses coherent same-sign errors, not independent component tolerances.
Repeated seeds across profiles and delays are paired observations.

## Control and evaluation

Only RGB marker centroids, capture times, receipt times and task timing
are available to control. The controller advances thumb opposition by
32 ms, raises index lift and drives an earlier shoulder yaw pulse. It
averages middle, ring and little marker columns at E4 + 1410 ms and
clips the difference from 42.6 pixels to ±4 pixels. The common shift
adjusts yaw and index/middle spread. A brief three-finger spread before
G4 lets the index reach the target while keeping the middle away. A
little-finger pulse increases space for the ring. All gestures are
currents on existing motors. The visual reference assumes a fixed view
and 50 Hz cadence. Survey keyboard corners and fixed frame fiducials
before applying any pixel calibration on hardware. No runtime joint
position, spool angle, force or contact state reaches the controller.

Each frame actually renders at 20 ms intervals. The queue delivers at
integer milliseconds. Jitter uses independent discrete uniform ages from
35 through 45 ms per frame with RNG seed fixture + 200000. The age latch
rejects packets older than 45 ms. A separate receipt gap over 30 ms after
initialization still latches stale. Startup permits 80 ms to first image.
Fault tests use 60 ms from startup or step from 40 to 60 ms on the first
capture at or after F4 offsets −150, −30, +90 and +160 ms. These run
the short E4/F4/G4 task to its scheduled end. A clean abort must fail
musically, have no later key-on or new contact, no pad contact after
key-off and no physical violation. The deadline is measured from the
latched abort. This is a bounded simulation check only.

Record all contact spans at 0.5 ms per step. Report the minimum across
20 ms all-digit distances and every-step thumb/index, middle/index,
middle/ring and ring/little distances. Distances below 3 mm warrant
review and do not change any gate. Camera precision cannot certify them.
The JSON includes actual key times in seconds, frame times and wrist
tracks in milliseconds, spool and sector travel and all fault labels.

## Development

All artifacts have prefix screen-. Seeds 20305000–01 are development
only. first retained the old motor waveforms and failed ten of twelve
full scales. G4 misses and adjacent A4 touches accompanied F4 visual
misses. b, c and d used the shorter crossing. b introduced collisions,
c removed those collisions but missed G4 four times and d missed twice.
The final spread pulse in e passed twelve full development scales.
Earlier policy.txt files preserve the source of each failed version.
