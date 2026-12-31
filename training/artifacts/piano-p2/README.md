# P2 independent two-finger transfer: passed fixed-palm held-out gate

Two articulated 3-hinge fingers attached to one shared fixed palm, targeting
adjacent white keys 62/64. Cross-finger collision masks enabled; same-finger
link collisions disabled. P1 neural weights transferred unchanged (same
policy SHA256 37eeb2b86cbde1fbef8826588a5af9ceddf7987348a15614a90a96272999a863).
The high-level cue scheduler is deterministic, not a newly trained
coordination model. Each finger has independent learned depth control
and IK/position servos at 5 ms, with 1 ms physical contact simulation.
This is still a simplified parallel-finger geometry with fixed palm.

Implementation 9e936ea2fd72dda52fa543c796f7e3e8f31adf90; fresh dev
seed20270111 32/32. Independent held-out seed20270112, 25 episodes per mode:
alternate, left-only repeat, right-only repeat, simultaneous (aggregate
4 press events/sec). Each episode has 8 individual presses, grouped
simultaneous pairs at 2 groups/sec; all others repeated/alternated at 4Hz.
Random cue onset, hold .152–.168s, speed .1536–.1664m/s, key down/upweight
47.5–52.5/23.75–26.25g, fixed per-episode palm offsets ±0.7mm.
All frozen tolerances unchanged: 250ms event match, simulated 4N cap,
interval error <=25ms and simultaneous skew <=20ms.
100/100 full episodes, 800 presses+800 releases, 1600/1600 events matched,
zero missing/extra/wrong/nonpad contacts, zero inter-finger collision or
force breach, all keys rearmed. Peak 1.68094N, actual onset interval error
max 1ms, simultaneous skew max 1ms (physics timestamp resolution).
Press p50/p95 83.39/88.38ms, release 51.37/53.76ms. No long continuous
sequence, arbitrary key reach, acoustic, or real hardware claim.
All 4 six-view actual learned replays exported; tests dev/test preserved.
Next P3 five individually controlled phalange rigs, random key sequences
and chord-like simultaneous numeric cues; fixed palm and cross-collision.

## Off-grid and repeated-key audit
Actual policy clock is 5ms, not 50ms. In held-out testing all five integer-ms
bins of start phase modulo 5ms were covered in each mode (25 episodes):
alternate [7,4,9,2,3]; left repeat [6,3,8,3,5]; right repeat [5,4,5,7,4];
simultaneous [4,7,7,5,2]. Fractional start offsets were randomized; within
a regularly spaced episode the phase is intentionally held constant.
Timestamped at 1ms physics; max simultaneous skew 1ms alone does not
imply zero absolute cue latency. For the 100 simultaneous presses per
finger, actual on latency 80.358–87.699ms on both, medians 83.577ms (62)
and 83.612ms (64). Matching same-key releases (3mm threshold) occurred at
least 30.416ms before the following same-key cue for left repeat, 32.770ms
for right repeat. All keys rearmed at end; no claim of full physical
rest between every repetition. Thus both on-grid/off-grid behavior and
cue latency/rearm are explicitly checked without changing the gate.
