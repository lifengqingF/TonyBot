# V2.2 semantic + force SAC pilot, 2026-12-31

Pinned source `cdcb662d563fc306c78267b6a317d10d25b72db3`. Config SHA256
`1e3d89ddc4508c0bf631968eb38716465677163cdf4467207ffadf65a9ee55fa`.
10 x 5,000 CPU control steps, 12,436 optimizer updates, training segment seeds
42–51, optimizer and replay resumed, fresh episode at segment boundaries.
Final model SHA256 `6abde7edc362207ead4d3181ba4febe3dc278239c1467fa6b38b1cdc3e9eb381`.
Archive OpenHand_Semantic_Training_Checkpoint.zip SHA256
`cd41c5a82f02f4192a4627cea063f762a256e2d6f102ae31a08978e63f122457` (3,812,537 bytes).

Held-out seed 10001, four fixtures and six randomized cases, unchanged success criteria:

| Controller | Successful | Failure reason | Median peak normal force (N) |
|---|---:|---|---:|
| Fixed | 1/10 | 7 hold drift, 2 no lift/ground support | 4.75 |
| Force heuristic | 1/10 | 7 hold drift, 2 no lift/ground support | 4.74 |
| No-op | 0/10 | 10 no lift/ground support | 0 |
| Semantic + force SAC | 0/10 | 10 no lift/ground support | 0 |

The SAC evaluation exactly matches no-op mean reward and no contact, indicating a collapsed deterministic policy. No grasp competence is demonstrated. One training seed, ten test cases; no statistical ranking or hardware validation. The policy outputs only a bounded tendon-drive increment; the stage lift is scripted. This environment did not include release or explicit commanded goals. Semantic input is simulator geometry truth, not a real vision detector. Pixel training remains paused.

Next experiment uses explicit grasp/hold/release commands, feasible start states, demonstrated successful transitions before learning, success/stability-oriented reward and completion time. Keep this baseline immutable; evaluate a separately versioned environment without claiming direct improvement across changed task definitions.
