# V5.1 lowering feedback comparison, V5 retained
V5.1 commit57fb2e0f9b87fa344fc1f18406ed66368259b804, seed58104, 80 sequences, 11,600 transitions, 60 epochs. SHA256 model ebbbf457266c7b9de3cb4f477f77a6427299505fdb4afbbed653b30c7f99a6cf. Archive OpenHand_V51_Five_Finger_Wrist_Training.zip SHA256 81f61250d74ee301660361ac5cda5069b390d9e27254522ab41d35a4414af178 (5,392,603 bytes).
On fresh matched 20-case nominal seed20270105:
| Controller | Grasp | Hold | Rotate | Full | Drop | Unsafe | Median full s |
|---|---:|---:|---:|---:|---:|---:|---:|
| V5.1 teacher |20|20|20|19|0|1|7.70|
| V5.1 learned|20|20|20|19|0|1|7.70|
| V5 prior learned|20|20|20|20|0|0|7.65|
V5 prior across TWO independent nominal suites 39/40 complete (1 conservative early-low-clearance failure in first suite), 40/40 rotations, zero unsafe but one drop flag. The second suite alone meets gate, do not hide first. Median rotation 0.95s mix and world angle error ~1.27deg, median local drift 1.10mm. Fresh paired stress seed20005: both full2/10, V5.1 2 drop flags, V5 3 drop flags; broad robustness gate not passed. V5.1 failure during lowering had actual floor contact and transient normal peak12.15N, over 12N configured bound. Higher force alone is not a solution.
Additional bounded development profile test (seed58106, 24 independent nominal cases not held-out): original5.5N 23/24, 6.5N+.5N correction23/24, semantic-height adaptive taper near stage ≤16mm23/24, earlier ≤19mm23/24, all 1 early-low-clearance failure. Max observed normal peaks9.81/9.87/10.59/10.55N respectively. Dynamic taper did not resolve conservative failure; do not spend more training or claim all-case robustness from it. Preserve V5 as strongest validated nominal candidate, V5.1 as experimental alternative. Next work: weighted piano finger-specific contact environment and future more anthropomorphic geometry/pose control. Do not misrepresent radial proxy as real anthropomorphic hand or validated hardware.
