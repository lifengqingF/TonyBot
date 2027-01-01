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

## First frozen screen

Commit 2f4540b contains the controller and fixed-delay cases. 1941a26
also contains jitter and fault results. Seeds 20305100–103 passed 22/24
fixed-delay and 11/12 jitter trials. The high-side fixture 20305103
lost the thumb marker on all three deliveries. With jitter the thumb
also touched G4 and returned to F4 after key-off. The first injected fault
batch (20305200–201) contained 24/30 clean aborts. All six early switches
produced thumb/middle contact following the abort. Keep these failures
even if the corrected controller replays the same fixture successfully.

## Camera trim and retraction follow-up

For a rightward image shift at E4 + 650 ms, reduce shoulder yaw effort
by up to 0.024 A around F4. The input is the same three unused markers,
with a reference of 11.8 pixels and a 1 pixel correction range. For the
specific abort window 50–160 ms before F4, the middle spread command
moves away from the retracting thumb over 75 ms. Other aborts retain the
existing response. This finite-horizon policy has no hardware shutdown
or post-trial hold guarantee.

The trim replay of 20305103 stackHi sustained all three delivery modes.
The retract replay of six early transitions at 0.033 A had no physical
faults but a gap as small as 1.291 mm. The next variant used 0.057 A.
The source of the 0.033 A pilot is archived under screen-retract.

    python -m openhand_rl.reduced18_nine_screen CHECK --seed 20305300 --count 3 --delays 20 40 jitter
    python -m openhand_rl.reduced18_nine_screen STOP --seed 20305400 --count 2 --mode cross --delays startup early press hold release
    python -m openhand_rl.nine_audit CHECK
    python -m openhand_rl.nine_audit STOP
    python -m openhand_rl.nine_report results.html CHECK STOP

Raw full-scale logs have 7.55 s scheduled duration. The crossing lasts
3.05 s. Fault tests run through that end even after a latched fault.
The diagnostic audit corroborates readiness from rounded frame logs
with a half-last-digit rounding allowance. Raw control still requires
strict error below 8 pixels. No speed beyond 900 ms was attempted.

The fresh matched screen sustained 27/27 scales across three independent
fixtures, three mechanical profiles and three deliveries. All 216 on/off
pairs passed. Holds were 156.5–171 ms, worst event error 10.5 ms, peak
force 1.731 N rounded up and peak commanded current 0.64 A. Every-step
minimum thumb/index gap was 3.501 mm. Minimum ring/little was 3.390 mm.
Middle and its neighbors reached 2.870 mm at the index. The 20 ms
all-finger minimum was 2.182 mm at thumb/middle on stackHi. Report both
sub-3 mm warnings. Maximum spans were 6.165 mm at the sector and 7.857 mm
at the spool. These paired runs are a small screen, not 27 independent
hardware trials or an estimate of deployment reliability.

The 0.057 A middle-only opening in screen-stop avoided the thumb but
caused middle/index collisions on all six early cases, leaving 24/30
clean aborts. Its policy.txt applies to screen-check and screen-stop.
Only the early-abort branch changed subsequently. Replaying the early
cases with paired middle/index shifts of −.055/−.027 A (screen-retract2)
and −.067/−.033 A (screen-retract3) gave 6/6 clean each, but sampled
minimum gaps were 1.654 and 1.837 mm. The final pair uses −.082/−.045 A.
These are bounded gestures for the tested early F4 window only.

    python -m openhand_rl.reduced18_nine_screen FINAL --seed 20305500 --count 2 --mode cross --delays startup early press hold release
    python -m openhand_rl.nine_audit FINAL

Final fault screen: 29/30 reached the intended age/stale guard and were
physically clean. Minimum sampled gap 2.032 mm, early minimum 2.044 mm.
No new post-abort key-on, later contact, collision or post-key-off contact
was observed in the remaining case either, but it failed the intended test.
StackHi seed 20305500 lost thumb identity at receipt 1600 ms (capture 1560)
before the +160 ms release perturbation could take effect at 1610 ms.
The constant 40 ms screen-counter replay produced the identical abort
time, events and contacts. Keep this as a visual failure. The additional
release-only batch screen-release (20305600–601) passed all six injected
tests. This does not replace the missing original case. All 30 interrupted
musical trials failed intentionally or through early marker loss.

    python -m openhand_rl.reduced18_nine_screen COUNTER --seed 20305500 --mode cross --delays 40 --cases stackHi
    python -m openhand_rl.reduced18_nine_screen RELEASE --seed 20305600 --count 2 --mode cross --delays release

Keep 900 ms experimental. Verify thumb visibility against surveyed
references across the workspace before assuming robust performance.
