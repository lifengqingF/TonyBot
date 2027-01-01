# TonyBot 18-axis cable drive cassette · prototype A

Dimensions in mm. A parametric fit study for a stationary motor bank.
No motor, line, bearings or fasteners have been selected. No load rating.
The simulator still uses a 5 mm constant pitch radius and lumped inertia.

![Single channel](cassette.svg)

## Fixed interfaces

* bank.step repeats one cassette on 54 mm lateral pitch, 6 wide × 3
  tiers at 64 mm pitch. Bounding box 320 × 134 × 180 mm including
  Ø32 × 26 motor envelopes. Each motor envelope ends at the plate
  underside. Allow 1.5 mm radial clearance to the 7 mm rails.
  This excludes leads, connectors, shaft bearings, cooling, rack uprights
  and all 36 outgoing housings. Allocate separate paths before fabrication.
* A 50 × 98 × 4 deck has Ø10 central relief and four Ø3.4 clearance
  holes on a 16 × 16 square. They assume an adapter or a motor matching
  that pattern. Two rails per deck at x = ±21 with M3 taps at y = −15
  and 68. End taps at −34 and 88 take crossmembers outside the envelope.
  Rails are 7 × 134 × 8. The deck starts at y = −22, motor axis at (0,0).
  The bridge attaches from below with four M3 screws, x = ±14 and
  y = 48 or 60. Model Ø2.5 pilot holes as M3 × 0.5 after machining.
* Material candidates include machined aluminum deck and rails, a machined
  acetal drum and an aluminum bridge. The 18 decks alone at 2.7 g/cm³
  weigh about 916 g. This is base mass. It is not part of the moving arm.
  Optimize pockets only after deflection checks under simultaneous cable loads.
  The Ø32 motor cylinders in bank.step are planning envelopes, not 2804 CAD.

## Reel and line ends

![Opposed winding reel](drum.svg)

* Drum Ø13.6 × 19, z = 5 to 24. Two 2.5-turn helical tracks at z = 11
  and 19, 1.2 pitch, 0.46 cutter radius, 4.60 root radius. For 0.8 core
  nominal center radius is 5.00, developed length 31.439 per turn.
  Wind from the two outer ends toward the middle in opposite directions
  on same-handed tracks. At center stroke leave 1.25 turns per side.
  ±5 rad uses ±0.796 turns or ±25.02 mm. At least 0.454 turns remain,
  so the line ends must carry tension independently of wrap friction.
  The helical payout radius is 5.0036 mm. A groove error of 0.05 mm
  corresponds to about 1% length error. Verify the loaded line diameter.
* End holes Ø1.2 and Ø2.3 × 1.9 counterbores accept a trial swaged or
  molded stop. Verify pullout, edge radius and creep before use. A lead-in
  blend is required where the tail enters the helix. Its final contour
  depends on the termination. No sharp edge should bear the nylon.
  Test the 12.5:1 pitch-diameter/line-diameter ratio for fatigue.
* A Ø4.06 D bore with flat 1.65 from center and an M3 radial set-screw tap
  assumes a supported D stub, at least 24 mm from the motor face. Verify
  shaft fit, locking, overhang, bearings and set-screw access on a real
  adapter. Do not assume a stock gimbal motor provides this shaft.
  Opposed 2.5 N preload adds about 5 N radial load. The M1 4.8 N pair
  gives about 9.6 N before dynamics. Check vector sum and bearing moment.
* CAD drum volume 1859 mm³. At assumed 1.4 g/cm³ its mass is 2.60 g
  and polar inertia about 5.69e-8 kg m² (excluding screws and line).
  The simulated rotor inertia is 6e-6 kg m². Extra shaft and adapter
  inertia have not been identified or added to the drive.

## Take-up and guide

The lines leave at x = +5, z = 11 and x = −5, z = 19 toward +Y.
A nominal 40 mm free run gives approximately 1.37° fleet angle at full
stroke (0.955 mm axial traverse). Two M6 × 0.75 adjusters in a 20 mm
bridge have Ø1.30 through-bores with flared inlets and Ø3.20 × 7 seats
for finished 3 mm OD housing ends. Fit positive end stops and check
ferrule OD. The indicated thread envelopes require tapped holes, thread
relief and edge finishing in the process drawing. Threads are cosmetic
major-diameter envelopes, not printable threads.

Use ±2.5 mm fine adjustment with the 3 mm locknut engaged. A quarter-turn
changes length by 0.1875 mm. Set gross length and preload before anchoring,
then fine tune under a measured load with the output centered. For a
1300–1500 N/m core in series with a 12000 N/m casing, neutral extension
is 1.88–2.13 mm at 2.5 N and 3.60–4.09 mm at 4.8 N. A quarter-turn
would change tension by roughly 0.22–0.25 N with fixed ends. Adjust
both sides equally for common preload and oppositely for centering.
Lock, cycle and remeasure both sides. The simulation uses no live tension
feedback. An assembly force gauge is separate instrumentation.

The cassette outlets have 10 mm lateral spacing and 8 mm height difference.
The earlier Bowden layout used 60 mm base spacing. A split mounting or
an intermediate fan-out and sufficient additional housing length must be
designed and rechecked. The modeled rack does not directly implement that
earlier routing envelope. Do not stack an 820 mm line assumption on top
of a new base location without rerouting.

## Files and checks

Run build.py with CadQuery 2.8.0. The seven cassette solids were checked
pairwise for overlapping volume. Reimport validated seven cassette solids
and 180 bank solids. The bank includes 126 cassette parts, 36 rails and
18 placeholder motors. Standard fasteners and mating frame are omitted.
Individual STEP parts are included. SVGs are projections for inspection.
No structural, thermal, bearing-life or manufacturing qualification.

## Experimental M1 insert and housing distribution

Run reel44.py for M1-44.step. The separate solid has an effective 4.4 mm
developed radius at 1.2 mm pitch (line center 4.39585, groove root 3.99585).
It retains the shaft flat and moves the tail counterbores inward. With a
2.03 mm bore radius and 1.15 mm stop counterbore radius, nominal intervening
wall at the stop is only 1.216 mm. Check bearing stress, creep, line entry,
retention and fatigue at this smaller bend. Offset the guides inward by
0.604 mm per side or verify fleet angle with the existing ±5 mm outlets.
The validated STEP import checks topology only. The original bank and
assembly files still use prototype A.

fanout.py writes the data shown in fanout.json to stdout. It screens
a possible static section *beyond* the existing rack. Start the section
on a clear plane past fasteners, aligned with the 36 adjusters. End it
250 mm downstream at a 12 × 3 comb on 5 mm pitch, preserving outlet order.
Cubic paths have axial end tangents. Use split templates along the path
and a supported comb with strain relief. Housing envelope at the comb
is 58 × 13 mm before the frame. This cannot enter a 30 mm ID arm tube
as a single flat array. A second transition or external routing is needed.

For exact centerlines and 3 mm OD the analytical surface gap lower bound
is 0.955 mm and the tightest radius is 80.79 mm. These exclude errors,
sag, supports, ferrules and installation access. Arc lengths 250.95–286.22
mm total 9.645 m. Up to 1.317 rad of absolute bend is added per housing.
If appended ahead of the 820 mm route, installed lengths would exceed
1.07 m and stiffness, friction, moving core mass and trim must be remeasured.
No combined bank-to-hand dynamics or 36-line routing clearance is implied.
