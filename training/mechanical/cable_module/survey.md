# Offline tensioner repeatability survey

This is a data interface for a future fixture. No measurements or parts
are claimed. It neither chooses a hardware set point nor writes controls.

Use one run ID per motor, line batch, temperature and installed routing.
With a stationary supported assembly and motor electrically isolated,
use a removable neutral reference and independently calibrated gauges
on both branches. Record gauge IDs, measurement location, zero checks,
uncertainty, routing, temperature and settling time in the run notes.
Avoid altering the effective free length when installing the gauges.
Use a bench fixture with appropriate rated restraints. Do not rely on
motor stall to locate the reference.

Copy survey.csv to a new file. Record one row per observation.

|Column|Meaning|
|---|---|
|run|One nonempty identifier for this file|
|cycle|Positive integer identifying one complete repeat|
|turns|Signed turns of **each** adjuster relative to the same marked zero|
|direction|up for approaching from less travel, down for approaching from more|
|pull_N, return_N|Simultaneous nonnegative branch gauge readings in newtons|

The script expects common adjustment with the nominal 0.75 mm pitch.
Record zero and at least two other repeatable settings, both approaches
and at least two cycles. Use identical cycle IDs across settings and
directions. Do not exceed the actual fixture's characterized limits.
The parser's ±2.5 mm check only reflects the CAD travel envelope.
For separate branch trim or unequal pitches use a different analysis.

From training run

    python -m openhand_rl.tension_survey path/to/measurements.csv

Output is JSON. The arithmetic mean of the two loads gives common tension.
The report gives mean signed branch difference, sample SD of common load,
lowest gauge reading, largest matched directional difference and a least
squares slope across settings in N/mm. Quarter-turn change is 0.1875 mm
times that slope. Repeat SD is not total calibration uncertainty.
Direction differences include seating, gauge and friction effects. Check
raw records for creep, slack or nonlinear behavior before using slopes.
The model uses no live gauge or calibration table. The unit-test numbers
are synthetic and deliberately separate from the blank template.
