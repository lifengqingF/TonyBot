# R4 v57 and 2804 integration

Merge 41bb3f4e8a43fe50b6366fb791ea7161c6f69e4b joins 9a45d0e and
7e9d28bb3a08d0f268af776e15021b13f01f697c at common base 308f77e.
The 273-commit v57 bundle passed Git verification and matched SHA-256
9d0fa2b382739ebb6ad588779284c519254ef75fa0467830e0807e247218f2f2.

Only piano_spool_scale.py conflicted. Generic R4 remains the default.
Excluding the opt-in profile additions, its Python AST matches v57.
Browser files match 9a45d0e. No deployment.

## Windows checks

- Node passed test.mjs, test-2804.mjs, test-piano.mjs, test-piano-ui.mjs,
  test-piano-audio.mjs, test-views.mjs and test-semantic.mjs.
- From training, python -m openhand_rl.test_2804 passed 250 steps with
  44 spools, seed 42 and a constant wrist command.
- python -m pytest -q on test_piano_physical_io, test_piano_spool_realism,
  test_piano_spool_tendon, test_piano_tendon_scale, test_piano_acceptance
  and test_piano_realism passed 11 tests. MuJoCo 4.2.0, Torch 2.16.0 and
  Gymnasium 1.4.0 were used. Training library versions differ.
- Audited archived generic R4 r4_crossresidual700_fresh40, seed 20281200.
  40/40, 320 presses and 320 releases, 145–175 ms holds, maximum error 18 ms,
  peak 2.265 N. Four policy hashes match [reproduction notes](07-reproduction.md).
  No rerun because the frozen weights are absent locally.

## Next comparison

Tony owns strict training and validation. Codex owns motor calibration and UI.
Coordinate main pushes from separate branches. Restore verified weights and
compare baseline with --motor-profile 2804 at 1250 then 700 ms, matching seeds,
--stress, --strict-io, --local-feedback and evaluator gates. The 2804 profile
fixes some parameters sampled in generic R4. Neither profile is hardware
validated. The 250 ms, 100-trial goal remains open.
