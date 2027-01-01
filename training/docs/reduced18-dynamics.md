# H · Reduced18 dynamic benches

Branch model/reduced18-dynamics starts at f99fea5. Isolated MuJoCo experiments only.
No 44-spool, carriage, browser or monitor changes. Run from training with Python 3.12,
NumPy and MuJoCo 4.2.0. Use a new output filename each time.

## M1–2 index benchmark

```
python -m openhand_rl.reduced18_train tune tune.json
python -m openhand_rl.reduced18_train dev dev.json --frozen tune.json
python -m openhand_rl.reduced18_train test test.json --frozen tune.json
python -m pytest -q tests/test_reduced18_digit.py tests/test_reduced18.py
```

Saved reports in artifacts/reduced18/{tune,dev,test}-v1.json include all rows, source hashes
(LF normalized), frozen policy and errors. No neural weights. Pilot estimates mean timing
correction for each amplitude then ranks on separate training fixtures by fault count,
timing, peak load and slack. Training 20290100–107 retained 29/39 passes including
10 failures (7 hold, 4 timing, 3 sequence labels overlap). First failure reproduced.
Frozen 0.7 rad flex target, ramp starts 172 and 379.5 ms. Development 20290200–207
8/8. Fresh 20290300–319 20/20, hold 148.5–170.5 ms, worst event error 9.5 ms,
peak 1.576 N, 0.418 A, 0.0251 Nm, 12.64 rad/s, 2.424 V, branches 0.902–6.099 N,
no sampled slack. Single C4 on B3–D4, not strict scale qualification.
Exactly one C4 press/release at 300/460 ms ±20 ms, hold 140–180 ms,
4 N cap, no wrong key force or nonpad contact, rearmed and unloaded by 700 ms.
Slack is diagnostic. Seed varies known signed fixture offset 12–17 mm, hidden gap
3.5–4.5 mm, weight 46–54 g and cable stiffness 1300–1500 N/m.
Spread aligns to the known offset. Other fingers and arm absent.

## Mechanical and controller contract

Use reduced18_digit.bench(seed) and Drive(model,data). Call Drive.apply(current_A)
before each 0.5 ms Piano.step() with no external key forces. The model exposes
rotor motors only. Direct ctrl writes bypass electrical protection. Each fixed
tendon spring has a slack deadband from −1.5 m (unreachable) to −P/k.
Opposite signed routes produce equal payout. Flex radii 15/7.5/3 mm and spread
7 mm, passive preload 3.5/1.5 N, full finger gravity. Joint and bearing damping,
pure elastic lines (profile cable damping omitted). No independent return control.
5 mm direct-drive rotor, ±5 rad, 12 V, 0.75 A, 0.06 Nm/A, 5 ohm equivalent.
Ideal current loop clipped by back EMF, current and lumped thermal derating.
No measured motor curve, inductance, creep, friction in routing or winding buildup.
Verify tension, current convention, packaging and heat on hardware before use.

Servo.command gets quantized rotor encoders, branch tensions and summed normal
force at 1 kHz plus clocked target. Speed from encoder differences. Force is a
proxy for a summed load sensor, including any wrong contacts. No policy access
to key position, event truth, anatomical angles or hidden randomization.
Ideal sensors except quantization and sample timing. No real sensor latency test.
The evaluator alone checks geometry, key events and force limits. This bench
does not implement the complete R4 independent I/O or strict trial gates.
Next test adjacent digit collisions, offsets outside training and sensor delay.

## M9–11 thumb and M12–18 arm

```
python -m openhand_rl.reduced18_reach thumb thumb.json
python -m openhand_rl.reduced18_reach arm arm.json
python -m pytest -q tests/test_reduced18_reach.py
```

Deterministic reach screens, no split, seed or trained weights. See artifacts/reduced18/*-dyn-v2.json.
v1 preserved the same thumb outcomes and a pre-trial XML name error. v2 separates the
elbow hinge from the rotor. Each bench starts at rest. Offline nominal inverse statics
generates spool goals from specified poses, independent of the live plant. Only the servo
samples live sensors. Travel, current, slack, cumulative joint travel, endpoint error,
local X direction relative to the commanded pose and settling are evaluated separately.
Screen tolerances 5 mm, 5 degrees, 0.1 rad/s over last 200 ms, 0.005 rad joint
overshoot, no slack or spool overtravel, feasible nominal statics. No collision model
or key contact on reach benches. No optimization over redundant postures yet.

Thumb uses passive 0.6 pronation and 0.65 IP linkages with 3 N branch preload.
3/4 reach targets passed. Zero palm shift missed by 10.52 mm. With a 23.5 mm
shift the miss fell to 0.39 mm. No physical shift actuator was simulated here.

Seven arm drives use a fixed shoulder, two 320 mm links, wrist centre B and a
300 g surrogate hand extending 80 mm. Ideal per-link gravity compensation is a
hypothesis, not a spring design. Plan assumes 95% even under disturbance.
0/13 passed. All had slack with the static preload design. At 95%, 300–500 mm
reaches missed by 0.81–3.01 mm, 600 mm by 17.60 mm. The off-plane case missed
by 11.83 mm. At 90% and 80% every pose failed position. Next screen increased
fixed mechanical preload and slower ramps, preserving saturation and slack gates.

## Slower arm with increased fixed preload

```
python -m openhand_rl.reduced18_reach arm-slow slow.json
python -m openhand_rl.reduced18_reach arm-check check.json
```

M12–18 mechanical preload in N is 2.5, 4.5, 2.5, 3.5, 2.5, 2.5, 2.5.
2.8 s ramp within a 5 s simulation. Both changes tested together, no attribution
to either alone. v3 preserved a CLI dispatch failure. v4 emitted a solver warning.
v5 repeats the grid with explicit physics warning rejection and four extra targets.
See artifacts/reduced18/arm-{slow,check}-v5.json and arm-solver.txt. At 95% ideal
balance 5/5 passed (0.14–2.76 mm), then 4/4 additional in-plane reaches at
330/425/475/550 mm (0.19–1.20 mm). At 90% and 80% each scored 0/4.
Discard quantitative accuracy of the 80% 300 mm case due to a MuJoCo solver
warning at 3.149 s. Retain it as failed. No physical spring mechanism yet.
This speed cannot establish piano performance. Next measure achievable support
and cable losses, then test simultaneous wrist motion and striking with all digits.
M3–8 remain reserved. Neither arm nor thumb is attached to the index bench yet.

## Current D10 index entry point · vision and motor commands only

All earlier servo trials above use feedback outside D10. Their results are historical
comparisons. The physical bench and scoring thresholds remain unchanged.

```
python -m openhand_rl.reduced18_visual replay.json --seed 20290600 --count 20 --policy .34 .17 .355
python -m pytest -q tests/test_reduced18_visual.py
```

Requires MuJoCo rendering with a working OpenGL context (Windows GLFW tested).
VisualPolicy receives only a clock and rendered 160×120 RGB images at 50 Hz
delayed one frame (20 ms). It locates green paint on the index pad relative to
a camera calibrated to centre C4. Image displacement sets the spread current
and corrects it during motion. Flexion is a timed current waveform. Missing
paint commands zero current, which cannot guarantee a mechanically safe pose.
No force sensors installed in this model. No numerical geometry, encoder or
contact observations. Drive.apply uses internal speed and temperature only for
electrical limits and records diagnostics outside the controller. Passive dynamics
and key contact determine motion. Test the arm and thumb under D10 separately.

H · artifacts/reduced18/vision-*.json preserve all attempts, input hashes and
tracks. Manually tuned after 0/2 late pilots (20290500–501, one hold failure),
5/5 development (20290510–514), 20/20 frozen tests (20290600–619).
Holds 152.5–165 ms, worst event error 10 ms, peak 2.062 N rounded up,
no sampled slack. Check real camera calibration, jitter, occlusion, lighting,
marker visibility and driver response before transferring. No multi-digit claim.
