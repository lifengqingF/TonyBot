P4 first development sweeps (before formal test): single digit physical white
and black at yaw ±0.22 rad passed; five-digit rig selected digit0 white60 then
digit4 black63 likewise passed, no faults. All-five white at ±0.16rad had
10/10 actual events, no contacts wrong or inter-finger collision, but failed
loaded palm pose gate (4.49–4.51mm deflection under concurrent load vs
2.5mm goal). At +0.25rad, extended far digit hit PIP lower limit and aborted.
No further gate or collision relaxation: increase palm position servo
stiffness and reduce group nominal horizontal reach to accommodate yaw.

Formal independent development seed 20270115 on 6545185: 11/16 full,
168/168 events, but one cross-single episode had actual inter-finger contact
(292 records, 0.845 N peak) and all mixed-pair episodes had unintended
key contacts (156 records). No threshold/force breach. Mixed pair by
itself was physically reachable. Correct clearance-first transitions and
park digit geometry before further testing; do not evaluate test seed yet.
