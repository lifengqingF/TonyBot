# Synchronized thumb visibility at 900 ms

Start in training. Use new output folders for each replay. Preserve
dcdd97d as the single-view baseline. No camera, actuator, detector or
scoring changes are enabled by default.

    python -m openhand_rl.visibility_probe OPTICS
    python -m openhand_rl.witness_pair PAIR
    python -m openhand_rl.reduced18_nine_screen FRESH --dual --seed 20306000 --count 3 --delays 20 40 jitter
    python -m openhand_rl.reduced18_nine_screen REPEAT --dual --seed 20306200 --count 4 --cases stackHi --delays 20 40 jitter
    python -m openhand_rl.reduced18_nine_screen STOP --dual --seed 20306100 --count 2 --mode cross --delays startup early press hold release
    python -m openhand_rl.witness_edge EDGE
    python -m openhand_rl.witness_report report.html

The report uses archived witness-* folders under artifacts/reduced18.
The plate fit uses six white 8 mm sphere centers at x = −60, 25 and 110 mm,
y = −18 and 62 mm, z = 40 mm on a removable keyboard-frame fixture.
Each camera renders its own reference exposure before the trial batch.
The estimated plane-to-pixel homographies have maximum in-sample residuals
0.0963 px and 0.0511 px. Reject rank loss, residual over 0.5 px, missing
centers or a center more than 1 px per coordinate from the nominal survey.
The nominal survey uses rounded simulation centroids. It is an installation
check under ideal optics, not an independent real calibration. The fits
are not used to project hidden or missing finger locations.

Both cameras use 320 × 160 RGB at 50 Hz and a 26° vertical field of view,
300 mm from the same target. Going from 48° to 63° elevation gives about
78 mm between optical centers. Real mounts must preserve these views,
exposure synchronization, scale and unobstructed sightlines. The assumed
exact common exposure and delivery times are unverified. The second view
is rendered lazily only when the primary sees exactly the four non-thumb
markers. MuJoCo does not advance between the exposures. Hardware would
need both cameras running synchronously with paired frame buffers.

Only a complete, valid five-marker second view with the same capture stamp
can keep visual tracking alive. Do not merge centroids. Backup observations
cannot set readiness or update motor alignment bias. The next primary frame
must still pass the original pixel gates. The 45 ms age guard, 30 ms stale
watchdog and 12 pixel threshold remain. Every dual-view run checks all
160 interdigit geometry pairs each 0.5 ms. No distance is sent to control.

## Optical replay

The diagnostic reproduces prior frames, aborts, contacts, faults and
events before evaluating other angles. For 20305500 at 1560 ms, the
primary view gave 11 cyan pixels versus 25 at 63°. For 20305103 at
3360 ms the figures were 7 and 22. Rendering only the thumb pad at
48° gave 100 and 101 pixels. This diagnostic removes occluders only for
a separate evaluator exposure. Never use it in the controller. Raw PPM
images preserve the full scene across eight elevations. The sweep chose
63° on these two development cases.

For the paired counterfactual, 20305103 disables the later shoulder
trim as in the original failed screen. All six original deliveries
failed identity. The dual setup kept identity on all six. Five sustained
the task. The prior jittered controller still touched G4 and recontacted
F4. The current trimmed policy passed the full 20305103 scale across all
three delivery modes (witness-full), using only the primary view. The
20305500 short crossing now also reached the release fault at 1671 ms
and stopped with no late contact (witness-replay).

## Held-out checks

The 27 paired trials on three fresh fixtures and three profiles and
the additional 12 stackHi trials on four other fixtures all sustained
the 900 ms scale. No backup was needed in those 39 trials. Those tests
exercise unmodified primary vision. All 30 fault injections cleanly
aborted in the short task under the existing nine_audit rules. All 30
failed musical completion by design. Minimum fault gap was 2.065 mm.

To exercise the actual backup on new data, witness_edge preselects the
first four seeds from 20306300–499 with mounting offset above 0.8 mm
and initial gap above 4.8 mm. All four stackHi setups used 40 ms delivery.
The single view sustained 3/4 and dual 4/4. Seed 20306420 recovered a
missing thumb at receipt 3400 ms with an exact same-capture second view.
This targeted sample is separate from the general trials.

Across the 43 fresh dual scales, all 344 on/off pairs sustained contact.
Holds ranged from 147.5 to 176.5 ms with at most 15 ms event error and
peak force 1.710 N rounded up. Minimum every-step gap was 2.383 mm
between the thumb pad and middle bone on the targeted edge cases.
This is below the 3 mm review threshold. The 43 simulations reuse
11 distinct seeds. Only one of them exercised backup acceptance.
Do not extrapolate to camera blackout, exposure blur, hardware latency,
independent mounting errors or reliable physical clearance.

    python -m openhand_rl.reduced18_nine_screen FULL --dual --seed 20305103 --cases stackHi --delays 20 40 jitter
    python -m openhand_rl.reduced18_nine_screen REPLAY --dual --seed 20305500 --cases stackHi --mode cross --delays 20 40 jitter release
