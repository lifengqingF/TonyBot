# Weighted piano keyboard feasibility model

A reduced-order, silent MuJoCo piano-key action for finger-control research.
The 88-key layout spans MIDI 21 (A0)–108 (C8), with 52 white and 36 black keys.
White fronts use 23.5 mm pitch, a 1 mm nominal gap, and shaped/narrowed backs
around raised 12.8 mm-wide black keys. Actual black/white key top, reference
press, pivot, and component box positions are exported in the geometry manifest.
These are prototype dimensions, not a named piano manufacturer's measured action.

## Physics assumptions

Each key is an independently hinged lever with its own front mass and a real
rear counterweight acting through gravity. At the reference point the target
downweight is 50 g (0.4905 N), and return/upweight is 25 g (0.24525 N). The
balance and friction equivalents are respectively

- balance = (downweight + upweight)/2 = 37.5 g (0.367875 N);
- friction = (downweight - upweight)/2 = 12.5 g (0.122625 N).

The rear mass is chosen to provide the balance moment at rest, accounting for
the front mass distribution; hinge frictionloss provides the static friction
torque. A small return stiffness (0.005 N·m/rad) and viscous damping
(0.0015 N·m·s/rad) stabilize dynamics. Hard-ish elastic joint limits encode
10 mm nominal dip measured at the reference contact location. Micrometer-level
limit compliance is possible. The model is integrated with MuJoCo implicitfast,
Newton solver, and a 1 ms physics step. Static breakaway force is calibrated
near rest, actual dynamic load depends on key inertia, stroke, and contact.

This is not a full hammer-weighted acoustic action: escapement/let-off, actual
hammer leverage/weight, repetition lever, dampers, strings, measured graded
bass/treble touchweight and sound are not modeled. Real-key calibration is
needed before transferring any learned hand model to hardware. The simulator
does not generate or play music; key_on/key_off are isolated event telemetry.

## Native and WASM export

| Profile | Key range | Probes | Generalized DOFs |
|---|---|---:|---:|
| piano_88.xml | A0–C8 | 0 | 88 |
| piano_local_13.xml | C4–C5 inclusive | 0 | 13 |
| piano_local_13_5probes.xml | C4–C5 inclusive | C4,D4,E4,F4,G4 | 18 |
| piano_weighted.xml | A0–C8 | C4,E4 | 90 |

Each XML uses the same key generator and plain, portable MJCF. The corresponding
geometry JSON includes key dimensions, joint/body/site names and numerical
indices, qpos/DOF addresses, actual hinge angle limits, rear masses and static
weight parameters; numerical addresses belong to that exact XML model (when
grafting into a hand model, resolve by names again).

At reference lever length `L = lever_m` and local top offset
`z = point_z_m`, positive hinge angle q presses down:

```
depth_m = L*sin(q) + z*(1-cos(q))
velocity_m_s = (L*cos(q)+z*sin(q))*qvel_rad_s
qfrc_applied_Nm = downward_force_N*(L*cos(q)+z*sin(q))
```

The Python calibration path actually applies the force at the current physical
reference site through mj_applyFT. The optional probes are independent force-
controlled vertical slide bodies with spherical pads; they contact keys through
the real MuJoCo collision solver. No adjacent key/keyboard self-collisions are
modeled, but fingertips can contact neighboring keys. To attach a robot into the
same worldbody, call `append_piano(...,origin_m,prefix)` and assign finger pad
collision type including bit 2 and affinity including bit 1 (keys use
contype=1/conaffinity=2). The noncolliding decorative cabinet is not a hand
collision obstacle.

Telemetry schema `openhand.piano.trace.v1` describes key reference position (m),
depth (mm), velocity (mm/s), hinge angle (rad), requested external downward
force (N), actual contact normal force (N), pressed state, probe travel, and
threshold events. Press is 7.5 mm; release hysteresis is 3 mm. A 1–127 key-on
velocity estimate is a bounded heuristic from crossing speed, not real hammer
speed or sound intensity. Retain absolute force, depth and timestamp in training.

## Validation and reproduction

From training folder:

```sh
python -m openhand_rl.piano --out artifacts/piano-dev --export-profiles
python -m pytest -q tests/test_piano.py
```

From repository root: `node test-piano.mjs` uses the project's bundled MuJoCo
WASM. Native and browser-WASM full/local/5-probe models were loaded and tested.
The native test suite covers exact note geometry, both white/black touchweight,
adjustable weights/dip, actual probe contacts, independent adjacent keys, limits,
and error handling. Browser-WASM calibration trace for C4:
49 g -> 0.00199 mm, 51 g -> 10.00027 mm, 26 g load after press -> 9.99868 mm,
24 g load -> near 0 mm; all other keys rest. The probe demonstration generates
exactly four events (two key-on and two key-off, including overlap), not a song.
Performance telemetry in demo trace is measured locally and is not a real-time
guarantee. 
