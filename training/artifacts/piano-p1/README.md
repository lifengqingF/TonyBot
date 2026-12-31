# P1 single articulated finger: passed nominal held-out gate

Fixed palm, 3 physical phalanges with MCP/PIP/DIP hinges and position
servos; sagittal MCP/PIP targets vary while DIP holds 0.25 rad for P1.
The small neural policy predicts 5 ms vertical fingertip increments from
14 semantic/proprioceptive/contact features (14→48→48→1 MLP, 100 epochs).
IK and capped position servos are analytical low-level components. The
learned action is constrained to requested speed and travel; contact force
soft guard is retained. The policy is not an end-to-end joint torque RL
controller, image policy, or actual human hand. Key threshold-crossing speed
is a mechanical velocity proxy, not modeled real piano loudness.

Teacher source 3a07ac47c6eba8cc626ed2dac2626b2ef00c5714, training 90/90
teacher episodes, 19,487 examples, MSE .009763→.002019 (mm-increment target).
First prototype dev 48/48 event success but 21/48 speed-band success;
see separate prototype artifact. Bounded inference source
be989fb3cc15806c6bb0a7f2a647bb8acd89f2cf; fresh dev seed20270110 48/48.
Independent held-out seed20270109, 100 isolated trials per velocity
level, all 300/300 complete with speed in original frozen bands. The
physical key weights vary (down 47.5–52.5g, up 23.75–26.25g), palm fixed
per episode with ±0.7 mm initial placement variation, event phase/hold
randomized; one white key only, no cross-key or real hardware validation.
1ms physics, 5ms control. No missed/extra events, 600/600 matched; zero
wrong/nonpad contacts or cap breaches, all rearmed, max 1.6803N (4N
simulation cap). p50/p95 press 116.48/196.34ms, release 52.44/54.97ms.

| Level | Passed | Key speed median mm/s | Range mm/s |
|---|---:|---:|---:|
| light | 100/100 | 66.54 | 61.37–70.71 |
| medium | 100/100 | 110.55 | 105.13–115.03 |
| firm | 100/100 | 151.74 | 144.19–166.00 |

45 project pytest passed. Policy SHA256
37eeb2b86cbde1fbef8826588a5af9ceddf7987348a15614a90a96272999a863.
Full learned weights and actual six-orthographic-view semantic replay
exported separately. Next P2: two articulated fingers on one fixed palm,
alternating/simultaneous/repeated key events at 4/s; preserve current
single-finger gate and distinguish learned policy transfer from coordination.
