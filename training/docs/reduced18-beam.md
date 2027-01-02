# Return-line integrity at the M1 base

Decision: neither shadow monitor qualifies for current authority. A proximal reading can remain positive after the distal return has gone slack. A larger guard blocks too many otherwise taut movements. No extra current, no card-directed actuation, no Eb5 and no stock 142 rerun. The original 79 ms residual contact on loaded withdrawal remains unresolved.

## Transducer hypothesis

Assume an existing fixed 90 degree turn between the 4.4 mm reel and Bowden entrance. Replace its support with a bonded strain bridge on a short rectangular cantilever, sensing the bisector reaction. A 12 mm pitch diameter rolling idler with an approximately 16 mm flange envelope, 5 mm width and a 25 by 20 by 12 mm base pocket is a layout target for one line only. The existing scalar routing model does not prove a suitable turn, cable fatigue radius, anchorage or clearance for a bank of guides.

Equal leg tensions T give sqrt(2) T radial load. A beam of length 8 mm, width 8 mm, thickness 2 mm and assumed E 200 GPa has ideal end stiffness 6.25 MN/m. Each newton gives 7.5 microstrain at the root. Virtual work adds 2/K compliance in series with the return spring. Preserve its nominal installed preload by static adjustment before simulation. At 29.56 N line load, ideal reaction is 41.8 N, displacement 6.69 micrometres and bending stress 62.7 MPa. The proposed 60 N radial ADC span covers that ideal 90 degree case. At 180 degrees the reaction would be 59.12 N with almost no headroom, and the bridge axis and compliance model would change. No proof of overload survival, fastener strength or fatigue. Measured M1 full-trial maxima across 24 runs were 5.491 N return and 10.109 N pull rounded up. Do not size other axes from M1.

Base attachment adds no moving arm mass. At assumed density 7.8 g/cm³ the beam is about 1 g. An illustrative 1 g IDLER with mass at radius 6 mm would reflect another 1 g at the line, comparable to the 1.5 g moving core. Only a support substitution with unchanged rolling hardware is assumed. Added rolling inertia, stiction, changing wrap, bearing torque, off-axis forces and gauge wiring remain unvalidated. Unequal leg tensions would measure an average instead of a single tension. The only modeled mechanical change is series compliance. The first launch hit the previous equal-stiffness energy assertion before any trial could be saved. The separate unequal-pair diagnostic now uses (ka xa - kb xb)^2 / (2 (ka + kb)) for the recoverable energy with fixed extension sum. Original equal-pair evaluation remains default.

The offline sensor plant converts the full-rate physical proximal spring reaction into beam strain. The packet decoder never receives simulator forces, pose, line lengths or distal readings. A 0.4 microstrain play half-width, 0.8 ms first-order response (about 199 Hz), ±1% gain, ±0.025 N radial zero offset, 0.025 N RMS noise and 0.02 N radial steps precede 1 kHz packet delivery with 2 ms transport. No material or sensor has been bench validated. Required calibration includes installed tare, ascending and descending known loads, bearing reversal, warm-up and timestamped dynamic pulls instrumented at both ends. Short noisy trials cannot establish a worst-case error bound.

## Trials

A reused development fixture 20315800 and two fresh fixtures 20316000 at 20 ms camera age and 20316001 at 40 ms each ran eight conditions. Age and fixture are confounded. Each set includes three nominal weights, 54 g with -0.55 or -3 adjuster turns (0.4125 or 2.25 mm backoff), 1.5x housing drag, recessed D5 and early withdrawal. Soft48 held G5 and approached D5 with 18 limited currents and the 7 mm rail fixture. Recessed and withdrawal runs cannot count as music. Use the original c9854ba cushion detector on delivered packets, with no optical or force-policy changes.

The comparators were frozen at 72cb0a8. Both latch off for any missing, stale or clipped packet. Low threshold requires a measured return above 0.15 N. The margin comparator adds 0.80 N friction allowance and four milliseconds times the positive rate of decline from a three-ms difference. This is a diagnostic sensitivity test, without a proven load bound. Both are passive observations of the unmodified current program. No test trial issues support on these indications.

The offline evaluator checks proximal and distal return every 0.5 ms over [6600,7800) ms. Zero on either side counts as actual slack. Each delivered line decision is held for two samples. The cushion cue is a one-time indication of first touch. After-cue results are a conservative audit of how long the line gate could remain open, not a persistent tactile permission. See reduced18-beam.csv.

| Fresh measurement | Low threshold | Margin |
|---|---:|---:|
| Trials permitting any slack tick out of six slack trials | 5 | 0 |
| Slack ticks with apparent permission | 16 | 0 |
| Such ticks after cushion cue | 13 | 0 |
| Taut ticks rejected, including latched stops | 11051 | 26213 |
| Nominal trials continuously accepted after cue | 6/6 | 0/6 |

Partial slack first occurred at 6735.5 and 6738 ms. The low gate tripped 1.5 and 1 ms late. The margin gate tripped 7.5 and 10 ms early, but still allowed both partial fixtures at the 6727 ms cue for one ms. It also denied all nominal fixtures within 3–4 ms of that cue, rejecting 12834/14400 taut nominal ticks. The low gate falsely rejected one of two high-drag trajectories despite positive tension. Margin lead for severe loosening was 33.5 and 29.5 ms, and for the recessed key 6 and 7 ms. On the severe cases the distal end was at zero while the proximal end was positive for 12 half-ms samples in total on release, up to 0.6974 N proximal. High-drag runs had up to 0.7562 N overestimate and 0.7919 N underestimate from using the physical base reaction alone. Neither high-drag run actually went slack. No inference that high drag alone caused the distal zeros.

Loss, stale stamp and saturation were separately injected at 6729 ms on recorded bridge packets. For each, 12/12 previously eligible and otherwise still-open cases latched immediately. Four others were already blocked. No fault injection commanded physical withdrawal. Fresh nominal music passed 2/6, including 0/2 heavy. No heavy retry with extra current was justified.

## Next measurement

A wrist-side fixed Bowden exit support could be instrumented with a second bridge on an existing turn. A 1 g beam plus a 1 g idler alone at 0.64 m would add up to 0.0126 Nm shoulder gravity load before wires and mount. It would also add line compliance and moving inertia. No such distal part has been installed or simulated as a perfect sensor. Verify elbow and wrist sweep, line packaging, bend fatigue, gravity margin and cross-load rejection before relying on it. Independent physical measurements of both ends during return reversal are the priority.

## Reproduction from training

~~~powershell
python -m openhand_rl.beam_screen devCopy dev
python -m openhand_rl.beam_screen freshCopy fresh
python -m openhand_rl.beam_audit audit.csv beam-dev2 beam-fresh
python -m pytest -q (Get-ChildItem tests/test_reduced18*.py).FullName
~~~

The audit reads archived inputs from artifacts/reduced18. 427 tests passed. Increment prerequisite b6034cf2ab48ad147c3e7576e7cce11e380872e3.
