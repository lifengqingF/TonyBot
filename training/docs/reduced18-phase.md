# 800 ms approach and abort screen

Keep the 900 ms semantic reference. No 800 ms qualification. These are
manual fixed policy experiments on the same 18 motor, 0.675 A passive
spring rig. No CAD geometry, learned weights or actuator capacity changed.
No true key or joint state enters control.

The optional Guard requires a second front alignment within 8 px backed
by multiple views 100–135 ms before the beat. At 99 ms remaining it can
veto an existing attack. Some preparation and flexion already began by
then. For C4 delay the rising thumb and arm currents by 8 ms with a 12 ms
pre-onset abort fade. Spread the idle little finger by 12 mA at A4 release.
Use the last valid measured packet delay before 300 ms to select a
delayed-camera thumb/index preparation adjustment. This does not adapt
to latency changes later in the trial.

At 5a4efac compare phase-old and phase-dev with --seed 20309701 --notes 0
--offsets -110 -50 -30 -10 (add --base for old). Clean C4 aborts rose from
1/4 to 3/4. At 540 ms the old policy had already sounded the key. The new
one produced a late onset at 546 ms. No general stop guarantee follows.
Runs phase-gap, phase-shoulder (ae9702e), phase-advance (e4fbc63) and
phase-opposition (7628472) retain failed attempts. At ff5d027 the direct
phase-lag screen passed 3/3 with --seed 20309701 --delays 20 40 jitter.
Ring/little clearance at 20 ms improved from 2.737 to 3.97 mm. Overall
minimum under delay fell to 2.41 mm.

## Reproduce at ff5d027 from training

~~~powershell
python -m openhand_rl.semantic_phase all --seed 20309900 --offsets -150 -70 -10 30 110 170 --workers 8
python -m openhand_rl.semantic_phase minus --seed 20309901 --optics minus --cases stackLo stackHi --delays 20 jitter --providers direct rgb
python -m openhand_rl.semantic_phase plus --seed 20309902 --optics plus --cases stackLo stackHi --delays 40 jitter --providers direct rgb
python -m openhand_rl.reduced_phase_report all minus plus
~~~

The combined optical/fixture tests sustained 2/16. Twelve trials aborted
at the second G4 check. Physical contact faults occurred even after some
vetoes. All records remain in artifacts/reduced18/phase-*.

In each of 48 direct trials one observed identity was removed from all
three views at one packet receipt on the same fixture. This tests the
recognizer interface independently of lighting. All 48 latched at receipt
and failed musical acceptance. A physically clean abort also requires no
new contact or onset after abort, no contact after registered key-off,
and no collision, unreleased key or actuator violation through trial end.

| Receipt relative to beat (ms) | Clean / 8 | New key-on | New contact |
|---:|---:|---:|---:|
| -150 | 8 | 0 | 0 |
| -70 | 6 | 0 | 2 |
| -10 | 0 | 8 | 2 |
| +30 | 6 | 0 | 2 |
| +110 | 1 | 0 | 7 |
| +170 | 8 | 0 | 0 |

At -70 ms F4 the thumb contacted the key 2 ms later and then collided
with the middle finger. A camera verdict cannot remove stored kinetic
or elastic energy. Measure loaded travel, pad compliance, passive return
and stopping distance on a single coupled digit before specifying a
hardware cancellation deadline. No evidence yet for a reliable last instant stop.

## Release candidate

On a latched loss during the falling phase, finish the remaining normalized
decreasing flexion and support ramps from the last command toward retract.
Add 35 mA of thumb lift during ordinary-finger aborts from -80 to +150 ms.
The latter also affects other phases, so repeat the full phase matrix
before considering adoption. Only the +110 ms slice was retested.

~~~powershell
python -m openhand_rl.semantic_phase release --seed 20309900 --offsets 110
python -m openhand_rl.semantic_phase fresh --seed 20309903 --offsets 110
python -m openhand_rl.reduced_phase_report release fresh
~~~

Both sets achieved 8/8 physical containment and 0/8 musical acceptance.
All 118 regression tests passed in UTF-8. This candidate remains opt-in.
