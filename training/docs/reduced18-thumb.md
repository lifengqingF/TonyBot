# H · M9–11 camera thumb

From training with GLFW and MuJoCo 4.2.0 use a fresh output filename.

```
python -m openhand_rl.reduced18_thumb_bench thumb.json --seed 20291300 --count 20 --policy .35 .64 .28 .44 --stress
python -m openhand_rl.reduced18_thumb_bench loss.json --seed 20291400 --count 6 --policy .35 .64 .28 .44 --loss
python -m pytest -q tests/test_reduced18_thumb.py
```

D10 applies. Three direct rotor currents, one differential pair each.
Existing passive pronation and IP linkages, 3/3/4.5 N fixed preload, 5 mm
painted pad, narrower 3 mm bones and redistributed distal mass. A fixed
200×120 camera looks at C4. Only delayed green pixel positions and clock
reach control. Visual opposition corrects the 9–14 mm signed lateral offset.
Flexion and abduction follow timed currents only after visual readiness.
Initial lift and abort use −0.012/−0.145 A, separately tuned for thumb.
A post-release clearance pulse reduces bounce. No joint sensors.

See artifacts/reduced18/thumb-{pilot1..3,dev1..5,test,loss}.json with normalized
hashes, policies, hidden fixture draws, outcomes and failures. Manual tuning
used seeds 20291100–108 and disjoint batches from 20291200–233 and 240–243.
Early pilots missed timing, readiness and prestrike contact. Dev5 added
post-release recontact rejection after inspecting contact intervals.
C4 target 380/540 ms ±20 ms, hold 160 ±20 ms, peak ≤4 N, no slack,
wrong or nonpad contact, unplanned contact outside the stroke window,
overtravel, physics warnings or missing release. Contact intervals are
inclusive half-millisecond step indices. No full scale or hardware claim.

Frozen 20291300–319, 50 Hz camera, delivery delays 20/40/60/80 ms cycled,
5/5 at each delay. Hold 149–157.5 ms, peak 2.682 N. Startup waits ≤80 ms
under lift. Receipt age over 30 ms latches abort with last opposition.
20291400–405 stopped arrivals at 160/440 ms, all six failed as required.
One mid-hold abort had slack. Test a slew-limited abort before reuse.
The terminal abort is bounded by trial duration. No general safety claim.
