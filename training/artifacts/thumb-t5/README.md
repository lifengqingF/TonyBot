# T5 final validation

All three fresh independent 160-group trials passed at frozen clean source `51b4175`. The original first-protocol development and three held-out runs, including a thumb reach failure and a floating timestamp false reject, remain in `../thumb-t5-initial/`. The v2 planner screens additional thumb flex headroom under load and measures physical sync via integer 1 ms ticks. No acceptance threshold was relaxed. No new neural model was trained in T5 (uses T4 thumb, P1 normal and T3 short-reach weights). Physical clock is continuous within each run, no reset, 32 independently randomized weighted keys.

- 1,097 presses and 2,194 exact on/off events; zero missed/extra, unintended contacts, force breach, all keys rearmed.
- 333.234, 336.417, 331.940 simulated seconds; total 1,001.591 s.
- Worst skew 18 ms, per-key peak 1.8405 N and loaded palm position error 1.411 mm.
- Initial desktop source `56f3343` independently passed 367/367 presses; not counted in the v2 totals.
- Simulation-only: not real hardware, not music repertoire, not all possible hand motions.
