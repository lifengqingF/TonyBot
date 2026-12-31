# T0 articulated thumb variant

User requested replacing one of the five parallel fingers with a thumb.
The default P4 parallel model remains unchanged. The opposed-thumb variant
has 25 controlled axes: shared physical palm xyz+yaw (4), 4 normal digits
with splay+MCP/PIP/DIP (16), and left thumb with CMC opposition/yaw,
CMC flex, CMC axial roll, MCP flex, and IP flex (5). The thumb has a
separate rearward/lateral CMC root, 36mm metacarpal, 25mm proximal
phalange, 20mm distal phalange and asymmetrically shaped ellipsoid pad.
This is an anthropomorphic-inspired rigid-link model, not medically
calibrated human anatomy. CMC opposition limits +/-54.4 degrees, roll
+/-34.4 degrees; piano IK initially parks roll at zero. Dynamic contact
and key mechanics are the same physical plant, with cross-digit collision
enabled. Existing four normal finger P1 learned model retained.

Source e359bbf3fb51e2412477f2261bb7192f6ee386d1. Lifted-hand gesture:
actual thumb opening, then CMC opposition and independent axial roll,
index approaching to 24/18/14mm measured tip-center gap, then reopening;
no unintended key or finger contact. No object contact or pinch success
claimed yet (T2). Development key reach proof: 8/8 isolated thumb presses
and releases using transferred P1 model, 4 white/4 black, at varied
nonzero wrist yaw, no force/collision fault. This is not T1 independent
thumb training or final three velocity band assessment. Five white
simultaneous at +/-0.16rad succeeded in exploratory tests, larger
+0.25rad failed thumb reach; replan in T3, do not claim broad coordination.
T1 next: calibrate and independently train thumb-specific low-level
controller, preserve others. T2 object pinch, T3 coordination,
T4 mobile/wrist, T5 long-run. MJCF and actual gesture trace/replay provided.
