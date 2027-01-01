# C4 and D4 braking on the 900 ms semantic rig

The original 900 ms controller remains the reference. Preserve the [800 ms
2/16 tolerance result and phase failures](reduced18-phase.md). No hardware
qualification, policy learning, or CAD changes in this experiment.

## Two different clocks

At every millisecond of approach, after any scheduled packet and before
computing motor currents, fork the complete loaded MuJoCo state, key event
latches, motor temperature, controller and last command. Latch a hypothetical
immediate identity fault in the fork. Integrate the same actuators, unilateral
tendons, collisions and weighted keys for 320 ms at 0.5 ms steps. Only
the evaluator sees these states. This measures a response envelope for an
ideal fault detector. Real cameras cannot signal at every fork time.

The second experiment removes a real semantic identity at a packet receipt
instead, before acceptance, and runs the full remaining trial. A fork at
a packet boundary has already seen that packet. Its trusted timestamp can
differ from the actual loss experiment by one frame. Both use 50 Hz and
20 ms delivery. Missing the current packet leaves the last valid image
40 ms old. Every injected loss fails musical acceptance.

Quiet means no new key event. Clean additionally excludes new contact
(including a first touch after the stop), other contacts, unsettled keys,
overtravel, >1 mm penetration, drive faults, clipping and >4 N contact.
Rows retain disconnected intervals. No inference of continuous safety
between observations. First changed current is measured against the last
applied vector. Reversal and rebound refer to the key. Model time starts
at zero. Key firing threshold is 7.5 mm. Preload energy includes the
residual opposing preload, so it cannot all do work on the key.

## Direct reference fixture 20310100

| Digit and ramp | Contact / unimpeded onset ms | Last quiet detection ms | Depth + remaining travel mm | Last clean detection ms |
|---|---:|---:|---:|---:|
| C4 thumb 75 ms | 468 / 544 | 504 | 2.42 + 5.02 | 504 |
| C4 thumb 14 ms | 468 / 544 | 521 | 4.51 + 2.91 | 521 |
| D4 index 75 ms | 1373.5 / 1450 | 1413 | 3.45 + 3.96 | 1413 |
| D4 index 14 ms | 1373.5 / 1450 | 1428 | 5.27 + 2.16 | 1351 |
| D4 index 40 ms | 1373.5 / 1450 | 1420 | 4.36 + 3.12 | 1413 |

At the last clean 14 ms thumb fork, trusted capture was 500 ms, detection
521 ms, first changed command 522 ms, downward key speed 130.52 mm/s,
digit cable energy 42.12 mJ, pad energy 0.24 mJ and peak upward rebound
279.61 mm/s. The 7.41 mm maximum leaves about 0.09 mm below firing.
For the original index at 1413 ms the capture was 1380 ms, changed command
1414 ms, speed 135.8 mm/s, cable 24.74 mJ and pad 0.33 mJ. Tendon energies
use one half stiffness times positive extension squared per branch of the
digit. Cushion energy uses the actual 800 N/m slide spring. No motor current
is computed from these quantities.

At stackHi seed 20310101 the thumb quiet boundary moved from 497 to
513 ms, unimpeded onset 536.5 ms. The fast index had 76 joint violations
in 90 forks. The 40 ms index also failed travel checks on both fixtures
tested. Neither index alternative was selected. The gentle ramp delayed
C4 to 587 ms on reference. Even the smaller soft change delayed it to
584 ms on stackLo, outside the 550 ±20 ms target. A slower current rise
does not reliably reduce key speed. No relaxation of timing or travel.

The only retained candidate thumb14 applies the 14 ms fade for aborts
from 410 ms inclusive to 550 ms exclusive. Other commands match the
original. Even this profile cannot guarantee silence at arbitrary phase.

## Reproduction from training

~~~powershell
python -m openhand_rl.semantic_braking matrix --seed 20310100
python -m openhand_rl.semantic_braking fresh --seed 20310101 --start -100 --fixture stackHi
python -m openhand_rl.semantic_braking split --seed 20310100 --profiles split soft
python -m openhand_rl.semantic_braking check --seed 20310102 --profiles split soft --fixture stackLo
python -m openhand_rl.brake_report matrix fresh split check
python -m openhand_rl.semantic_phase packets --seed 20310100 --braking thumb14 --notes 0 1 --offsets -110 -70 -50 -30 -10
python -m openhand_rl.semantic_phase real --seed 20310103 --braking thumb14 --notes 0 --offsets -50 -30 -10 --providers direct rgb
python -m openhand_rl.semantic_phase nominal --seed 20310103 --braking thumb14 --cases reference stackLo stackHi
python -m openhand_rl.reduced_phase_report packets real nominal
~~~

Full histories in artifacts/reduced18/brake-*. Initial pilot before cushion
audit is excluded. Matrix and fresh source ef0dbbf, split and check 5cfd907.
The label real means actual packet timing in simulation. No physical camera
or real motor was used.

## Full trial checks and hardware implications

At 20310100 the actual C4 identity losses at 440, 480, 500 and 520 ms
stopped cleanly. At 540 ms the key crossed threshold at 544 ms. D4 losses
at 1380 and 1400 ms stopped cleanly. At 1340 ms a new contact occurred
at 1392.5 ms without firing. At 1420 and 1440 ms it fired at 1451.5 and
1450 ms respectively. At 20310103 direct and RGB both stopped C4 cleanly
at 500 and 520 ms and fired at 551 ms after loss at 540 ms. Therefore
10/16 actual fault trials contained, all 16 rejected musically. The
three undisturbed fixture runs sustained the entire scale. Results are
from JSON rows. An initial CLI summary used the profile instead of the
drop when printing the last field on nominal runs, corrected afterward.

A 14 ms fade is a motor current request. The model limits thermal current,
bus voltage and back EMF but does not identify real phase inductance,
controller latency, tendon creep, mount compliance or key hysteresis.
Real qualification needs simultaneous current, loaded payout, contact
and key-travel measurements on a single coupled digit and separate thumb.
Measure brake energy and passive return before sizing any physical stop.
The 20 ms sample interval exceeds the observed 16–17 ms thumb gain.
Additional visual confirmation cannot recall energy already transferred
to a moving key. Retain the failed cases as release blockers.
