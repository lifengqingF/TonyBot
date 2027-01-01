# Mechanical sensitivity of the passive 42 mm assembly

Baseline 06672da. Reproduce from training with empty output paths.

    python -m openhand_rl.reduced18_tolerance OUT --seed 20302000
    python -m openhand_rl.tolerance_report OUT report.html

All 15 profiles use the same four fresh fixtures, a 1 s beat, 0.675 A cap
and frozen clearance controller. Each seed fixes mounting offset, key gap,
driven cable stiffness and downweight across cases. These are four independent
fixtures, not 60 independent samples. Raw logs are in artifacts/reduced18/
sector-tolerance. The audit checks source consistency, matching, physical
acceptance, actual events and continuous pad contact. No threshold changed.
The profile is compiled into the mechanics only. Camera observations and
motor commands retain their existing interface.

## Interpretation of tolerances

- light and heavy use MuJoCo native fixed-tendon frictionloss of 0.01 or
  0.03 N and damping of 0.05 or 0.10 N·s/m on each of eight passive branches.
  Driven branches retain their baseline properties. This simplified loss
  law cannot predict actual capstan effects, wear or stick-slip in a guide.
  The recorded tension is the elastic component. Slack fails the drive gate.
- bias scales the three loaded joint spring references by ±1%. rate changes
  the eight coupling springs by ±10% with installed extension held fixed,
  so their nominal 2 N preload becomes 1.8 or 2.2 N. radius changes passive
  moment arms by ±5%. These errors leave the diagonal joint springs unchanged.
- low and high combine same-sign errors with heavy losses. mixed1 and mixed2
  reverse the rate relative to radius and bias with light losses. The rate
  and squared-radius product spans 0.81225–1.21275 of nominal coupled stiffness.
- yawLo and yawHi independently change both driven M12 arm coefficients
  to 39.9 or 44.1 mm. The controller still assumes 42 mm. A systematic error
  within each group does not cover branch-to-branch mismatch.

## Geometry and packaging

Two opposing branches change length by ±rθ. Differential excursion is
twice the individual travel. At a given yaw angle a 42 mm sector needs
68% more travel than a 25 mm sector. It also delivers 68% more ideal joint
torque per amp with the same 5 mm spool. At 0.675 A and 0.06 Nm/A the
ideal maximum is 0.3402 Nm versus 0.2025 Nm. The effective pitch diameter
increases from 50 to 84 mm. A partial sector may use less space than a disk.

The modeled ±5 rad rotor limit gives ±25 mm take-up. Ignoring stretch, that
permits only ±0.595 rad (34.1°) at 42 mm, short of the yaw joint's ±1 rad
limits. At 25 mm the same spool would just span ±1 rad without stretch.
Cable elasticity and preload consume additional travel under load. Do not
extrapolate this local piano result to the full arm workspace.

Only existing arm, hand and piano collision geometries are present. Constant
moment arms assume tangency, fixed winding radius, no cable interference and
no added sector inertia. Verify flanges, shaft, supports, guides, opposing
wraps and frame clearance in CAD before fabrication. No endurance or
temperature rating follows from these short simulated trials.

## Frozen results

54/60 strict passes. All isolated passive changes passed. high failed twice
on index/A4 contact around G4 release. yawHi failed all four, including two
with timing, hold and recontact faults. yawLo passed four but ring/middle
pads approached 0.985 mm. low reached 1.974 mm. Minimum thumb/index gap was
2.986 mm. All-finger clearance is sampled every 20 ms, thumb/index every
0.5 ms. Clearance warnings do not change strict gates. No 900 ms advance.

For the 52 runs with actual 42 mm sector, maximum yaw span was 0.14155 rad,
requiring up to 5.945 mm sector travel per branch (3.539 mm for the same
angles at 25 mm). Maximum actual spool span was 7.849 mm. Across all 60
including driven-radius errors, maximum sector span was 6.531 mm and spool
span 8.437 mm. Maximum absolute take-up was 8.313 mm, accumulated spool
motion 11.083 mm and peak line speed 13.47 mm/s. The logs give min, max
and accumulated absolute motion per coordinate, integrated from samples
at each 0.5 ms step. Each maximum may come from a different run.

## Motor-only correction experiments

The original profile remains the default. The opt-in spread variant uses
the same task, camera gate, support and evaluator. It applies timed shaping
currents in the existing hand group without any fixture identification.

    python -m openhand_rl.reduced18_tolerance DEV --seed 20302002 --count 2 --spread --cases high yawHi yawLo
    python -m openhand_rl.reduced18_tolerance NEW --seed 20302100 --spread --cases reference low high yawLo yawHi heavy
    python -m openhand_rl.tolerance_report NEW recheck.html

The two development fixtures had already been used in the original screen.
First attempt sector-adjust passed 4/6. The added thumb lift brought the
thumb within .521 mm of the middle finger and did not resolve the oversized
sector failures. Its exact policy is archived as reduced18_spread.py.txt
inside that run directory. Use it as openhand_rl/reduced18_spread.py in
a disposable clone for that replay. Second attempt sector-adjust-b passed
6/6 by shaping thumb opposition (+.010 A), index spread (−.021 A) and
ring spread (+.006 A). Minimum sampled gap was 1.913 mm at the little
and ring pads. Neither development set is independent validation.

The frozen second attempt passed 23/24 on the six-profile sector-recheck
with new seeds 20302100–103. The only failure was yawLo 20302101. G4
never got visual permission. The index did not strike and the sequence
failed. The ring and little pads reached 1.121 mm at 6260 ms. Minimum
thumb/index separation was 3.002 mm. All 16 runs with the 42 mm radius
passed, with minimum all-finger sampling of 2.075 mm. This is a targeted
recheck on different fixtures and fewer cases, not a paired improvement
estimate. Do not promote this policy or advance to 900 ms. Check the
effective loaded sector radius and visual G4 approach before retesting.
