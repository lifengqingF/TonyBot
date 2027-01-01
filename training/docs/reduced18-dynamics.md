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
