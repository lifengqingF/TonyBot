# CAD-informed arm inertia and hand tendon energy

Frozen 900 ms thumb14 motor profile, 18 current channels capped at 0.675 A,
36 driven and eight passive branches. Same direct three-view interface and
physical checks as the [braking study](reduced18-braking.md). No policy
training. The CAD dimensions inform inertia only. The collision capsules,
80 mm wrist assembly and finger geometry remain the simulated versions.
The present CAD finger lengths and bearing stack require further integration.

## Mechanical assumptions

Both tubes span 320 mm with 18 mm outer and 15 mm inner radii. A straight
annulus gives 99,526 mm³ per tube, about 2.3% below the supplied CAD solid
volume of 101,913 mm³. Use the analytical annulus and two assumed 10 g
thin-ring fittings at ±150 mm and radius 15 mm. The lateral inertia includes
the parallel-axis contribution of both fittings. Preserve the midpoint COM.
MuJoCo uses the explicit inertial element, with no double-counted capsule
mass. The rings stand in for connectors. Bearing, tendon routing and other
moving mass need a measured bill of materials.

| Tube density kg/m³ | Each assembly g | Home wrist vertical displacement mm |
|---|---:|---:|
| Original 150 / 120 g arm | unequal | +0.019 |
| 1200 polymer | 139.43 | −0.528 |
| 1600 composite | 179.24 | −2.087 |
| 2700 aluminum | 288.72 | −6.268 |
| Polymer with spring trim | 139.43 | +0.019 |

At seed 20310200 apply the startup motor currents for one second and
observe every physics step. The aluminum fixture touched for 1408 of 2000
steps without firing. All others avoided contact and passed the static
travel and tautness screen. This is a home check, not proof over the
workspace. Fixed trim uses only offline seed 20295400 neutral gravity
differences. Pitch and elbow spring bias change from 2.60555 and 1.43292
to 2.65832 and 1.45809 Nm. The installed springs never adapt at runtime.

## Single-factor screen at 600bce9

Each row used the same disturbance seed. All nine produced 16 key events.
Only four sustained all eight notes without faults.

| Change | Full scale | Last clean C4 / D4 detection ms |
|---|---|---|
| Original | pass | 519 / 1409 |
| Polymer | pass | unswept |
| Composite | recontact, unplanned | unswept |
| Aluminum | nonpad, wrong digit, recontact, unplanned | unswept |
| Balanced polymer | pass | 519 / 1409 |
| 15% lighter finger links | joint excursion 0.00541 rad | 512 / 1408 |
| 10% lower hand preload | 47 slack steps | none / 1409 |
| 20% higher hand stiffness | pass | 522 / 1410 |
| Balanced polymer and all three hand changes | joint, 81 slack steps | 515 / 1412 |

Forks cover −56 to −14 ms relative to the planned beat. A late clean
sample cannot rescue failed full motion or earlier failures. Finger link
mass and inertia scale together at fixed external dimensions, assuming a
lighter build with similar mass distribution. Pads retain their original
mass. Lowering preload alters unloaded lengths. Stiffness scaling holds
initial force fixed on all 22 driven hand branches. The ideal axial
relation k = EA/L gives about 9.5% larger line diameter for 20% higher
stiffness at fixed material and length. Real line stretch, pulley radius,
bend fatigue, routing friction and creep need measurement before specifying
a line. The rotational drive model and cable mass were unchanged.

At 30 ms before the beat, higher stiffness alone changed thumb cable
energy from 41.61 to 35.35 mJ and index from 23.55 to 19.55 mJ. Additional
key travel fell from 3.10 to 2.94 mm and 4.85 to 4.67 mm. The absolute
energies include opposing preload. No true position or force enters control.

## Independent combinations

At 20310201 tuned combines the trimmed polymer arm, the original finger
masses and preload, and 20% higher hand tendon stiffness. Startup remained
clear. The last clean fork shifted from 526 to 527 ms for C4 and from
1413 to 1414 ms for D4. Tuned passed stackHi but failed reference.
The thumb contacted C4 again at 718.5–721 ms following release at 710.5 ms.
Testing rate alone reproduced this exact fault. Balanced alone passed.
The stock rig passed both fixture profiles. The six actual identity losses
at 500, 520, 540, 1400, 1420 and 1440 ms contained 3/6 on stock and 2/6 on
tuned. Earlier C4 recontact is counted even for a later D4 loss.
All injections failed musical scoring.

## Reproduce in training

~~~powershell
python -m openhand_rl.mass_static home.json 20310200
python -m openhand_rl.passive_screen full --seed 20310200 --full --designs stock polymer composite aluminum balanced fingers preload rate combined
python -m openhand_rl.passive_screen forks --seed 20310200 --start -56 --end -14 --designs stock balanced fingers preload rate combined
python -m openhand_rl.mass_static check.json 20310201
python -m openhand_rl.passive_screen verify --seed 20310201 --designs stock tuned --start -54 --end -12
python -m openhand_rl.passive_screen scales --seed 20310201 --full --designs stock tuned
python -m openhand_rl.passive_screen stack --seed 20310201 --full --fixture stackHi --designs stock tuned
python -m openhand_rl.passive_screen isolate --seed 20310201 --full --designs balanced rate
python -m openhand_rl.passive_screen loss --seed 20310201 --full --designs stock tuned --loss 500 520 540 1400 1420 1440
python -m openhand_rl.passive_screen independent --seed 20310202 --full --designs stock balanced rate tuned
python -m openhand_rl.passive_screen clean --seed 20310202 --full --designs stock balanced --loss 520 540 1400 1420
python -m openhand_rl.passive_report forks verify > comparison.csv
~~~

The initial home run at 600bce9 predates the tuned entry. Current code
also includes it. Raw trials are in artifacts/reduced18/mass-*.
The [686 branch records](../artifacts/reduced18/mass-comparison.csv)
omit two already-fired thumb states in the lighter finger case. The
simulation cannot cancel a registered note. All 136 regression tests passed.

At 20310202 all four designs passed undisturbed. Stock and balanced
each contained 3/4 injected losses. Both fired and recontacted after
loss at 540 ms. Overall 12/19 strict full scales and 11/20 contained
losses across deliberately different hardware. This pooled count is an
inventory, not a reliability estimate. Retain balanced polymer as a
candidate with stock preload and rate. It sustained three matched
reference seeds, with no demonstrated safety advantage over stock.
