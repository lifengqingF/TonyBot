# Passive damping at 900 ms

Retain the stock assembly. Neither pad damping nor added rotor drag
consistently extended the time available to stop. No hardware validation.
Use the [braking protocol](reduced18-braking.md) and frozen thumb14 current
policy throughout. Every controller gets the same three-view semantic
interface. Only the evaluator sees velocities, contact or solver forces.

## Hardware assumptions

Replace the compliant inserts under the thumb and index pads while retaining
the 3 g slider, shape, contact material and 3 mm nominal stroke. A guided
spring and parallel miniature viscous damper, or a characterized viscoelastic
insert, would approximate these effective linear parameters over a limited
stroke. The stock spring stores 3.6 mJ at 3 mm. Actual hysteresis, added
packaging mass and temperature dependence require measurement.

| Insert | Spring N/m | Damping Ns/m |
|---|---:|---:|
| stock | 800 | 3 |
| dashpot | 800 | 6 |
| firm | 950 | 5 |
| soft | 700 | 5 |

The separate rotor variant retains stock pads. Model a sealed rotary
viscous damper on each of the index flexion, thumb flexion and thumb
abduction spools at the base. Each adds 0.000030 Nm s/rad to the
existing 0.000060, 0.00010 Nm bearing/seal friction and 0.2e-6 kg m² of
rotating inertia to 6e-6. The latter equals a 4 g thin ring at about
7.1 mm radius. At 60 rad/s added drag is about 1.9 mNm including seal
friction, consuming about 4.7% of the 40.5 mNm current-limited torque.
These are design assumptions. No component selection or clearance claim.
Eighteen motors, 44 branches, 0.675 A, all collisions and gates unchanged.

## Results

632 millisecond forks, two loaded digits on the full assembly. First batch
covers -55 to -15 ms relative to each beat, second -52 to -16 ms. Each
branch runs 320 ms. Last clean detection times below are absolute ms.
Clean includes quiet, no new contact and physical limits. The onsets use
the simulated 7.5 mm threshold. The 1 ms resolution limits interpretation.

| Hardware | Reference C4 / D4 | stackHi C4 / D4 |
|---|---|---|
| stock | 521 / 1413 | 531 / 1418 |
| dashpot | 521 / 1413 | untested |
| firm | 521 / 1413 | untested |
| soft | 521 / 1413 | 531 / 1418 |
| rotor | 521 / 1412 | 531 / 1420 |

For reference D4 detected at 1420 ms, the rotor variant increased
shaft viscous energy during loading from 2.025 to 2.899 mJ and during
stopping from 2.321 to 2.997 mJ. Seal friction added 0.155 and 0.220 mJ.
Digit tendon energy at detection rose from 23.955 to 24.517 mJ. Remaining
key travel rose from 4.344 to 4.533 mm. The soft insert reduced travel to
4.325 mm and peak upward key speed from 291.3 to 288.1 mm/s. More energy
dissipated at the motor did not ensure an earlier reversal at the key.

The loading ledger starts 160 ms before the beat and ends at unperturbed
onset. It overlaps the independent stop ledger that starts at detection.
Do not add them. Integrate b times speed squared at 0.5 ms steps and
negative solver friction torque times velocity. Peak kinetic energies use
shaft inertia including armature or the relative pad slide mass. They
exclude whole-arm inertia and muscle analogues outside the specified axes.

All eight undisturbed full scales sustained. At stackHi, remove an identity
on actual 20 ms packet receipts at 520, 540, 1400 and 1420 ms. Stock and
soft each contained 2/4. Rotor contained 3/4 including 1420 ms. All failed
C4 at 540 ms and all 12 correctly failed musical acceptance. The additional
D4 stop is fixture dependent. Preserve the 800 ms failure history.

## Reproduce in training

~~~powershell
python -m openhand_rl.passive_screen load --seed 20310100
python -m openhand_rl.passive_screen finish --seed 20310100 --full
python -m openhand_rl.passive_screen repeat --seed 20310104 --fixture stackHi --start -52 --end -16 --designs stock soft rotor
python -m openhand_rl.passive_screen scale --seed 20310104 --fixture stackHi --designs stock soft rotor --full
python -m openhand_rl.passive_screen loss --seed 20310104 --fixture stackHi --designs stock soft rotor --full --loss 520 540 1400 1420
python -m openhand_rl.passive_report load repeat > comparison.csv
~~~

Logs under artifacts/reduced18/passive-*. Exclude two one-point pilot
rows. The first load batch predates adding a yaw property for the full
trial geometry report. That initial reporting exception produced no scored
full-scale rows. The corrected run is passive-finish. Rotor losses are
archived separately. The [comparison CSV](../artifacts/reduced18/passive-comparison.csv)
contains all 632 main branches. The regression suite passed 127 tests.
