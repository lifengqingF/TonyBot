# 800 ms nominal feasibility

The 900 ms [spacing controller](reduced18-spacing.md) is the tolerance
reference. This independent experiment uses the same physical 18 motors,
passive assembly, 42 mm yaw sector, 0.675 A limit, 20 ms camera delivery
and synchronized backup. Each seed still varies the ordinary fixture
offset, gap, driven cable stiffness and key downweight. No extra stack
errors, camera placement changes or injected delays were applied.

Run from training with unused output paths.

    python -m openhand_rl.eight_trial CROSS cross --seed 20308400 --count 3
    python -m openhand_rl.eight_trial REPLAY scale --seed 20308500 --count 3
    python -m openhand_rl.eight_trial HELD scale --seed 20308600 --count 8
    python -m openhand_rl.tempo_audit HELD

The score starts at 550 ms and ends on C5 at 6150 ms. Full simulation
duration is 6850 ms. This variant keeps real-time visual approval and the
late capture-clock window but uses its own timed yaw and finger spread
gestures. The 900 ms image samples are specific to that trajectory and
are not assumed valid here. Mechanical truth and contact scoring stay in
the evaluator. The feature does not change the CAD or simulate a new
transmission. The inherited local attack functions now use the configured
beat to offset F4 and G4 without scaling hold time.

## Development logs under artifacts/reduced18

All prefixes below start with eight-. The archived policy.txt within a
prior run supplies its exact earlier reduced18_eight.py. The first pilot
predates the extra worst-joint name and timestamp log.

- dev missed readiness on all three crossings and exceeded the .005 joint
  excursion gate. b reduced index lift and moved shoulder yaw earlier.
  Two of three passed but little/ring reached 1.198 mm. The largest joint
  excursion was at index_bend2.
- c passed three but thumb/middle narrowed to 1.513 mm. Reversing the
  early middle spread pulse in d sustained three with gaps above 3 mm.
- nominal (20308500–507) sustained 7/8. Seed 20308501 played D4 21.5 ms
  late. Worst hold across the batch was 140.5 ms and minimum separation
  2.871 mm at little/ring.
- The revised policy advances D4 attack by 5 ms and B4/C5 by 4 ms, after
  visual approval. The release clock and task gates do not change. The
  late little-finger spread pulse increases by .004 A. retime reuses the
  first three development fixtures. held uses fresh fixtures.

Retime fixed 20308501 but D4 lasted 180.5 ms on 20308502, so only
2/3 passed. The held batch sustained 8/8, 150.5–179 ms holds, worst
14.5 ms event error and 3.274 mm minimum gap. Retain the known failure.

Use 3ac0f08 for the first retime and held runs. Final D4 attack lead
is 2.5 ms. Run the same scale commands with seeds 20308500 (count 3)
and 20308700 (count 8) for confirm and fresh. Both sustained all trials.
Fresh holds 144.5–172 ms, worst event error exactly 20 ms, minimum gap
2.687 mm at ring/little. Keep this as a nominal comparison only.
