# Cable module A and semantic guard at 900 ms

See [mounts, materials, tensioning and STEP](../mechanical/cable_module/README.md)
and [two-port simulation assumptions](reduced18-bowden.md). No real motor
or cable has been qualified. Keep the existing baseline selectable.

## Installation screen

Use one opposed drum per motor, 18 fixed modules, two locked adjusters per
module. Set the lines independently with an external tension gauge at neutral,
cycle in both directions and recheck. A quarter turn advances 0.1875 mm,
roughly 0.22–0.25 N under the assumed compliance. Measure the actual reversal
deadband, housing seating and nylon creep before adjusting the neutral.
Neither a certified bend limit nor a measured friction loop is available.

cassette_audit.py checks one revised outlet pair at x ±5, z offsets ∓4,
y −110 mm, 820 mm housing. Across 378 poses and 756 line samples the
smallest modeled bend radius was 66.56 mm, upper/forearm gaps 32.59/8.72 mm,
elbow bow 83.78–86.28 mm and total bend 3.51–3.69 rad. This offline check
does not resolve 36-line fanout. Dynamics still use the prior path derivatives,
5 mm drum and lumped rotor inertia. Estimated drum inertia 5.69e-8 kg m²
is excluded from the 6e-6 rotor assumption. Check cable stop pullout and
small drum bending fatigue separately from housing bend radius.

## Loads

artifacts/reduced18/cassette-load.json samples the pre-G4 revision at
10 ms intervals on seed 20310300. Peaks between samples can be larger.
The fitted M17 and initial M17 plus M1 pair are separate plants.

|Channel|Common compression mm|Max differential mm|Max port mismatch N|Peak summed line load N|Peak drum reaction mNm|Distal moments mNm|
|---|---:|---:|---:|---:|---:|---|
|M17 fitted|0.208|0.164|0.222|5.002|11.35|wrist 23.63|
|M1 pair|0.398–0.400|0.653|0.554|9.605|44.11|MCP/PIP/DIP 117.62/58.81/23.52|

At 1410 ms M1 opposing loads about 9.21 and 0.388 N give 44.11 mNm
reaction, above the modeled continuous command ceiling 0.675 A × 0.06
Nm/A = 40.5 mNm. Command was 0.512 A. Speed fell from 32.19 through
10.81 to −7.44 rad/s across 1400–1420 ms. Check reversal shock and
bearing load physically before committing to a shaft or motor. A transient
reaction cannot be assumed continuously available from the drive.

## Guard and evidence

Run from training with a fresh output directory per call.

    python -m openhand_rl.route_screen out --seed 20310420 --paths fitted pair --guard
    python -m openhand_rl.route_screen stops --seed 20310411 --paths fitted pair --guard --loss 520 540 1400 1420 3180 3360
    python -m openhand_rl.route_screen image --seed 20310400 --paths pair --guard --rgb

Omit --guard for the original control. Only semantic sighting and schedule
feed the guard. It latches visible index lag near D4, alters index lift,
release and arm support, and selects timed retract profiles on abort.
The controller still commands 18 currents. No tension or evaluator signal
enters the policy. This is manual tuning with unchanged physical gates.
The guard search artifacts retain joint-limit, slack and collision failures.

At e8d82f3 the matched 20310300/301/302 ref/stackHi/stackLo cases
(cassette-test/hi/lo) sustained 3/3 per plant, previously 3/3 fitted
and 0/3 pair. On 20310300 clean aborts rose from 4/6 and 1/6 to 6/6
each (cassette-fault). The 3180 ms abort approached 0.92 mm clearance.
On 20310411 (cassette-abort) fitted achieved 5/6 and pair 4/6.
Both sounded C4 after the 540 ms loss and pair sounded D4 after 1420 ms.
Every deliberate abort fails musical acceptance. Arbitrary-phase stopping
remains unresolved. These trials precede the later G4-only edit.

At the same checkpoint 20310400 pair broke G4 pad contact with both
Direct and RGB. Both plants passed 20310410 with both providers.
Extra pressure alone failed at 27 and 52 mA (pressure-dev/retest).
The final slow-index and ready-only G4 adjustment reduces approach by up
to 32 mA then adds up to 25 mA. Pair sustained all six Direct runs
(pressure-ref/hi/lo/soft/new/final) and both matched RGB checks
(pressure-rgb/newrgb, 20310400/410), minimum gap 2.606 mm. Only
20310420 was new for this edit. Both plants sustained that Direct run.
No general robustness inference from repeated seeds. Next measure the
pre-onset stopping window and reduce passive stored energy before speedup.
