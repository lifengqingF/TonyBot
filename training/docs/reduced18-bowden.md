# Paired Bowden prototype for wrist pitch

Use the fitted M17 route only as a bench candidate. The selected housing
geometry reduces the modeled common excursion substantially within the
piano workspace. The M1 extension failed and should remain disabled.
No hardware validation. Compare [the spatial sheave study](reduced18-routing.md).

## Build assumptions

* Give each opposing M17 line its own compression-resistant wound casing,
  nominal 3 mm OD, 1.0 mm bore and 0.8 mm core. Use ferrules with positive
  shoulders, lined entrances and threaded take-up at the base. At neutral
  set each line to 2.5 N. Check both under load after bedding in.
* Base ferrule centers in world axes relative to shoulder center are
  (±30, −110, 0) mm pointing along +Y. At the forearm, centers in local
  coordinates relative to elbow are (275, ∓28, ±12) mm pointing along +X.
  Each housing is 820 mm between ferrules. Aim the tails tangentially at
  two 12 mm pitch sectors fixed to the pitch member before wrist deviation.
  The proximal end uses 5 mm opposite winding radii. Sector shafts, local
  guides, ferrule brackets, termination strength and clearances at the
  pitch member remain to be engineered. The fixed sector coefficients are
  local assumptions. The previous spatial crank is not present here.
* Offline two cubic segments share an elbow tangent. Solve the bow height
  for constant length at each sampled pose, without moving the ferrules.
  Zero lateral exit offset intersected the forearm envelope by up to 17.09
  mm. With 28 mm lateral offset at 378 sampled poses × two lines, minimum
  sampled bend radius was 67.06 mm, integrated absolute bend 3.50–3.70 rad,
  bow 83–88 mm and sampled tube clearances at least 42.00 mm upper and
  8.72 mm forearm. These are tube checks only. No line-to-line, shoulder,
  keybed, table, housing stability or minimum manufacturer radius validation.
  The curve is a possible envelope, not a dynamical solution for the casing.
* Assign 9 g per link per cable pair at its center, plus 1.5 g effective
  translating inertia per core. M1 adds another pair and 5 g at the wrist.
  Fixed spring trim uses the CAD neutral gravity difference at seed 20295400.
  No active gravity, sensor change or additional motor. Core coordinates
  are independent passive sliders along a horizontal generalized axis.
  Their inertia excludes the weight of a second duplicate physical line.
  The mass distribution, including connector allowances, needs weighing.

## Force transmission

Each old branch becomes two tensile elements sharing a passive core slip
coordinate s. Proximal extension is signed spool payout minus s plus bend
residual. Distal extension is s minus signed joint take-up. Each has its
own neutral stretch. Use half-line stiffness 2k, where k is the existing
fixture line stiffness. Put 12,000 N/m housing compression in series with
the distal half, giving 1/k_eff = 1/k + 1/12000. Housing compression is
inferred from distal tension. The housing has no separate vibration mode.
The 0.35 Ns/m slider damper and regularized MuJoCo friction loss allow
different port tensions. Nominal friction bounds are 0.20 N per M17
branch and 0.48 N per M1 branch with double-bound sensitivity runs.
At 2.5 N and 3.6 rad, 0.20 N corresponds roughly to a capstan coefficient
of log(1.08)/3.6 = 0.021. These are constant force approximations, not
an identified load-dependent friction law. No extra arbitrary dead zone.
Free lash after loss of preload, creep, sheath bending reaction, axial
waves, ferrule rocking and cable fatigue are unmodeled. Slack fails scoring.

Under tension the core can follow the inside of the liner. Multiply the
change in bend angle by −0.10 mm radial clearance. The fitted plant uses
fixed derivatives of the offline neutral layout in the tendon Jacobian,
including reaction torques. It never reads pose into the controller or
changes a rest length online. The full measured-pose layout predicts a
maximum change of 0.00413 mm relative to neutral from this effect.
The fitted dynamics predicted up to 0.0036 mm over the three scale runs.
The local elbow coefficients are −0.046 and −0.042 mm/rad versus +6
mm/rad per sheave branch. A 0.5 rad change would mean about 0.023 and
0.021 mm in a linear extrapolation versus 3 mm for each sheave. The
fitted route was not qualified at that larger angle. Housing compression
and reversal error remain after compensating common geometric change.

M1 is an exploratory transmission model with a forearm-to-palm extension
and retained 15/7.5/3 mm finger sectors. Assume a palm ferrule before
the first bending hinge and 4.8 N preload. Its residual uses the sum of
elbow, wrist and deviation angles with the same clearance. No validated
M1 housing shape or palm packaging. Do not use the M17 envelope for M1.

## Evidence

900 ms per note, balanced tubes, thumb14, fixed 18 current channels,
0.675 A and the original three-view semantic gates. Reference, stackHi
and stackLo use the same seeds as the original comparison. Each injected
loss counts as a musical failure. No learned weights were changed.

| Design | Sustained scales | Physically contained losses |
|---|---:|---:|
| Fixed M17 | 3/3 | 4/6 |
| 6 mm sheave with spring trim | 3/3 | 4/6 |
| M17 initial linear bend assumption | 3/3 | 4/6 |
| M17 fitted casing | 3/3 | 4/6 |
| M17 fitted, double friction bound | 3/3 | untested |
| Initial M17 plus M1 | 0/3 | 1/6 |

Fitted M17 produced 1.358–3.644 N at the motor and 1.510–3.491 N at the
joint, 0.126–0.291 mm housing compression (rounded), peak absolute core
speed 14.43 mm/s, shaft speed below 4.12 rad/s, 0.150 A peak or 9 mNm
against a 40.5 mNm cap. No new note-on after any of the six aborts,
but 540 ms gave a later contact and 3180 ms produced interdigit collision.
M1 reference had 0.193 mm thumb-pad/index-distal overlap at 2801 ms despite
only 0.55 A peak. Its pull-side housing compressed up to 0.727 mm.
Double drag M1 also produced wrong contact and sequence failure.

In the open-loop reversal screen at 350 and 870 ms, both at commanded
baseline current, M17 shaft payout changed by about 0.065 mm on the
initial liner versus 0.0003 mm on ideal. M1 changed by 0.186 mm versus
0.128 mm on ideal. This is a dynamic return discrepancy including plant
motion. It is not a static free-play measurement. All eight bench runs
had no contact, clipping or slack. Friction bounds need direct pull tests.

## Reproduce from training

Use new output directories. Initial source 981418f. For reference comparisons
use the committed route-ref, route-hi, route-lo, route-reel* and route-loss
logs. The initial liner used elbow-only bend, with liner denoting no trim
and bowden denoting trim. Archive paths use bowden-* for initial runs and
sleeve-* for fitted runs. Earlier trace column names differ.

~~~powershell
python -m openhand_rl.bowden_bench cycle.json pair
python -m openhand_rl.route_screen ref --seed 20310300 --paths ideal trim liner bowden rough pair pairrough fitted fittedrough
python -m openhand_rl.route_screen hi --seed 20310301 --base stackHi --paths ideal trim bowden rough pair fitted fittedrough
python -m openhand_rl.route_screen lo --seed 20310302 --base stackLo --paths ideal trim bowden rough pair fitted fittedrough
python -m openhand_rl.route_screen loss --seed 20310300 --paths ideal trim bowden pair fitted --loss 520 540 1400 1420 3180 3360
python -m openhand_rl.reduced_phase_report loss
python -m openhand_rl.bowden_layout ref/fitted-None.json layout.json
~~~

146 tests passed including core isolation, preload, compliance, bend
derivatives and earlier physics/semantic regressions. Before selecting
a casing, measure hysteresis and compression under preload and stroke
at representative bend angles, then verify ferrule strength and full CAD
clearance. Preserve the fixed reference until these gaps are closed.
