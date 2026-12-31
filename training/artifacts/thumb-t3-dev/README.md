T3 development: directly crossing thumb from home to middle-finger key at
fixed palm caused true inter-finger contacts; one initial case aborted
unreachable, and a shorter reach=.037 still caused ~1743–1905 finger
contacts and 1939–2416 wrong contacts. Adjacent index target initially
also collided (947 records, thumb CMC/MCP versus index MCP). Raising all
ordinary digits with increased clearance splay -0.40-yaw resolved
adjacent-index crossing at fixed palm and produced all 8 correct
press/release events with no collisions. The stronger middle-key crossing
remains outside T3 validated scope; preserve limits and collision masks.

First formal dev seed20270129: 28/30 full, 1358/1368 events; all 6 actual
adjacent undercrossings passed, as did all random single/mixed and
five-repeat firm fixtures. Two soft-variable-speed episodes failed
normal-digit timing/thresholds at shortened fixed-palm reach, not force
or collision: max skew43ms and 10 missing events. P1 model trained at
different reach requires deeper physical target and adaptation/preview.
Do not discard soft cases or tune on final seed.

First adapted independent hold-out seed20270130: 122/125 complete
(97.6%, below 98% episode gate), all 2850 presses+releases and all
5700/5700 events correct, zero collision/force/missed/extra, max
simultaneous skew17ms. 25/25 actual adjacent undercrossings and event
sets, but three violated predeclared <=25ms irregular onset interval
error (26–28ms) due slower thumb home press vs crossed/normal press.
Preserve actual failure. Use a 10ms preview for known home-thumb cue only,
preserve original cue timestamps and thresholds, then fresh development
and independent held-out seed; no test cherry-picking.
