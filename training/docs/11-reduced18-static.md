# 11 · Reduced 18 motor feasibility screens (H)

Standalone mechanical hypotheses based on Tony's allocation handoff. The local
base is 683d710 plus the planning note d1f586b. The v59 layout and weights
were unavailable here. Do not substitute these screens for a strict trial.

| Fixed-base motors | Differential excursions |
| --- | --- |
| M1–8 | Index, middle, ring, little in order, flex then spread per digit |
| M9–11 | Thumb opposition, coupled flex, ab/adduction |
| M12–14 | Shoulder yaw, pitch, roll |
| M15–16 | Elbow flex, forearm roll |
| M17–18 | Wrist pitch, deviation |

All joints are passive. Each rotor pays out exactly what it winds. For signed
route excursion h and spool angle θ the two tensions are max(0, P ± k(rθ−h)).
P is a fixed mechanical adjustment. At |ΔT| ≥ 2P one branch unloads.
The motor supplies rΔT, including at rest. Positive preload alone cannot hold
a differential load without motor torque. Only θ is commanded per pair.
The solver computes required θ from equilibrium, not a second tension command.
Angles, branch forces and reach errors are design diagnostics. No controller
reads simulator state. No runtime, policy weights or scoring rules changed.

## Three separate screens

- Ordinary digit uses 45/25/18 mm links, straight rest and independent passive
  hinge springs. One cable pair spans MCP/PIP/DIP. The second supplies spread
  for 23.5 mm lateral offset. Constant vertical dead load approximates key
  reaction with gravity balanced. At 10/5/2 mm moment arms, a 0.4905 N load
  permits 10 mm dip but loses return tension at 0.3 N preload. At 1 N only
  2.68 mm is possible at the 0.045 Nm cap. At 15/7.5/3 mm and 3.5 N preload
  both loads reach 10 mm with both lines taut. At 1 N this demands 0.032 Nm
  and approximately 6.70/0.30 N. Test pulley clearance, bearing loads, creep,
  lateral drift and full-range spool travel before adopting higher preload.
- Thumb uses 36/25/20 mm links. Opposition couples yaw and pronation at 1:0.6,
  flex couples MCP/IP at 1:0.65, abduction rotates the base about its transverse
  axis. Unloaded grid, gravity balanced. With the thumb root aligned laterally
  to C4 and a target 50 mm forward and 30 mm down, F4 is 70.5 mm to the side.
  Its distance exceeds total link length by 10.5 mm. One key pitch of lateral
  palm motion yields a sampled error of 0.38 mm. This is one endpoint, not a
  collision-free thumb-under path. Sweep the full movement with the index present.
- Arm isolates M13 and M15 in a vertical plane. Two 320 mm links, 150/120 g
  link masses, 300 g wrist load, 25 mm moment arms. Wrist is 100 mm below A,
  300–600 mm forward in 100 mm increments. Ideal gravity compensation of
  80/90/95 percent gives 0/3/4 poses within static torque, joint and travel
  limits out of four each. Even at 95 percent both pairs have a slack branch
  in all four poses at nominal preload. No taut-return success yet. Next test
  a passive take-up mechanism and realizable spring torque curve. Wrist direction
  and minimum-motion optimization remain for the later spatial benchmark.

## Reproduce

From training run `python -m openhand_rl.reduced18` and
`python -m pytest -q tests/test_reduced18.py`. Deterministic grid, no random
seed or train/test split. Windows Python 3.12, NumPy 2.3.5. Four tests passed.
[Raw results and normalized source/profile hashes](../artifacts/reduced18/static-v1.json).
No contact dynamics, closed-loop stability, wear, thermal qualification, full
hand interactions or hardware tests. Keep the 44-spool and carriage comparison.

## H · Fixed preload across the arm grid

Run `python -m openhand_rl.reduced18_preload` from training. The [grid](../artifacts/reduced18/preload-v1.json)
uses the same hypotheses as static-v1. Per-axis fixed preload equals half the
largest absolute tension difference plus a 0.3 N reserve. This is a design
calculation over four poses, never a feedback input. At 95% ideal balance,
2.795 N shoulder and 1.417 N elbow preloads retain the reserve on both pairs
through all four poses. Peak branch tension is 5.29 N. At 90% only 3/4 meet
the torque and travel constraints, and at 80% none do. More preload cannot
recover missing motor torque. Check creep, slack during reversals, bearing
loads and achievable gravity compensation on a bench before selecting springs.
