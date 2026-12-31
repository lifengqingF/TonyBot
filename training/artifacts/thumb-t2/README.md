# T2 actual thumb-index learned force pinch: passed

Actual 25-axis opposed-thumb hand, 3D object free joint, gravity, dynamic
contact, tabletop support. Independent small low-profile rectangular
blocks (width/depth 11–13mm, height 6.6–7.8mm, mass7–15g, friction .8–1.0,
initial xy variation). No weld, teleport or direct object actuation. The
thumb is in a physically actuated opposed/rolled posture, independent
learned index-gap feedback receives both pad forces and semantic state,
palm lift/lower and thumb opening follow analytical control; neither
end-to-end autonomous grasp planning nor real hardware is claimed.
The narrower low-profile block family intentionally isolates pad-only
pinching; larger cube prototype had nonpad DIP contact and is NOT a
validated grasp. Full hand/table/object contact filtering remains enabled.
Prototype failures preserved in thumb-t2-dev.

Final source 0fceec13f9dcf6f0c8fcc2c71a7694c36dbeb61b, 100/100 physical
teacher episodes, 74000 actual observations/applied gap increments,
70 epochs, MSE .0009571→.0003741. Separate pinch model SHA256
06d559e49da1877947102a505a3e17a6ccc7ba7a5f4488d18cb17ad77a9346ac. Train seed20270126; fresh dev seed20270127 24/24;
independent held-out seed20270128 100/100 complete pinch-lift-hold-lower-
release, actual lift minimum28.546mm, median28.798mm. Hold600/600
physics samples in every test, max object/palm relative drift1.335mm;
object returned stable to support and both pads released each time.
Median acquisition215ms, p95 241ms. Peak contact .819N per pad, 1.439N
pair sum; zero wrong object, finger-finger or hand-table contacts, no
force breach. 1ms physics, 5ms learned gap control; each test full3.7s.
Physical thresholds fixed before test. No claim for arbitrary shapes,
unseen grasp poses or real force safety. Training model, actual demos,
held-out results and six-view physical replay in archive. Existing
normal-digit P1 and independent T1 thumb key policy unchanged.

Additional independent archived-replay support audit: 60 recorded samples
of unsupported hold have maximum tabletop support 0N, minimum thumb/index
pad force 0.57617/0.57267N, minimum actual lift27.548mm. Final 15 release
samples have minimum support0.14573N and zero pad force. This checks
actual physical support from the archived held-out trace, not a claim
of general 3D wrench resistance.
