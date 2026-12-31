# V3 demonstration-guided semantic-force goal controller, 2026-12-31
Source 4eaab4355462f00500366dc964b61902f285d4ed, 50k steps, 12,372 optimizer updates, seeds 60–69; 54 physical successful demonstration trajectories, 2,322 observations/actions. BC MSE 0.1709→0.00343 (training loss).
Checkpoint OpenHand_Goal_Training_Checkpoint.zip version10 SHA256 db35eb260bd1b25d912e021f6a0823721f894679326f7cfd9e327ffeb13a2fa1. Final model SHA256 89fb8be647ca6b41c93210e7a0e69276c71b318b1b76fec68223efd1001ffb4d, BC SHA256 33dc649c5996af1449a06b02f4a9f9dfdc9df081f1a06d18375824412be11827.
Matched stress holdout seed 10001 (10 cases per task):
| Method | GRASP | HOLD | RELEASE | SEQUENCE |
|---|---:|---:|---:|---:|
| Fixed | 8/10 | 1/10 | 5/10 | 1/10 |
| Force rule | 7/10 | 1/10 | 5/10 | 1/10 |
| Pure BC | 6/10 | 0/10 | 4/10 | 0/10 |
| Goal SAC | 8/10 | 0/10 | 5/10 | 0/10 |
SAC grasp successful median 2.45s, release 2.10s. Fixed grasp 2.35s, release 2.05s. No measured speed superiority. Eight of ten SAC hold cases drift beyond 3mm, two invalid prepared starts; sequence hold drift eight, no lift one, slip one. Three release drops. This is not validated full-task competence. No real hardware.
Nominal preregistered suite seed 20270101: 20 fresh scenarios using same specified easy-envelope distribution, 16/20 success per task incl sequence and zero drops/unsafe for pass; full stress suite remains separate. `python -m openhand_rl.goal_nominal --run ../runs/formal-goal-20261231 --out ../runs/goal-nominal-20270101`. Use distinct dev seeds for improvements, no test tuning.

Nominal suite results (20 each, seed 20270101; no drop/unsafe in any nominal test):
| Method | GRASP | HOLD | RELEASE | SEQUENCE |
|---|---:|---:|---:|---:|
| Fixed | 20/20 | 11/20 | 20/20 | 11/20 |
| Force rule | 20/20 | 10/20 | 20/20 | 11/20 |
| Pure BC | 20/20 | 4/20 | 20/20 | 6/20 |
| Goal SAC | 20/20 | 6/20 | 20/20 | 6/20 |
All fail the preregistered gate (16/20 each). Goal SAC successful grasp median 2.45s, release 2.10s, sequence 6.475s. Improvement must use separate development seeds and maintain goal thresholds.
