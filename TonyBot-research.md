# TonyBot | What to learn before building the hand

Working goal: a robotic hand that can hold an object gently and recover when it starts to move. The first experiment isolates one finger, one contact surface and one actuator. No hardware tests have been run yet.

## Evidence and design decisions

| Source | What the team showed | Implication for TonyBot |
|---|---|---|
| [ORCA v1, sections III A–E](https://arxiv.org/html/2504.04259v1) | Repeated grasping exposed broken sensor wires near moving joints after roughly 4,500–7,000 cycles. A gap under one worn fingertip raised its contact threshold to 6.38 N. | Route replaceable leads with strain relief. Test the complete fingertip assembly after cycling. Count sensor failures separately from mechanical failures. |
| [ORCA v2 build guide](https://www.orcahand.com/getting-started) and [hardware](https://github.com/orcahand/orcahand_hardware) | V2 changed the spool support and assembly. The public print files include a touch variant. The vendor keeps the tactile module proprietary. | Inspect the finger geometry and cable paths first. Verify sensor fit with a removable pad before printing the full hand. Preserve attribution for adapted CC BY 4.0 files. |
| [Alvipe Dextra](https://github.com/Alvipe/Dextra) | Four fingers share a modular actuator design with encoder feedback and PID position control. | Use a repeatable test fixture. Compare commanded position, measured motion and actual contact force. Check GPLv3 code and CC BY-SA 4.0 design terms before reuse. |
| [Touch Dexterity](https://touchdexterity.github.io/) | A learned controller used 16 binary contact sensors distributed over an Allegro hand to rotate unfamiliar objects without vision. | Record analog values and derive binary contact in software. Compare both using identical trials. A saturated contact signal can persist while an object slides. |
| [DLR-HIT II](https://elib.dlr.de/80498/1/05649356.pdf) | A distributed DSP/FPGA system implemented compliant control with joint torque feedback. | Measure command timing and mechanical response separately. Evaluate Zynq acceleration only after identifying the limiting stage. |
| [Shadow Hand](https://shadowrobot.com/dexterous--hand--series/) and [OpenAI Dactyl](https://openai.com/index/solving-rubiks-cube/) | The commercial platform offers extensive sensing. Dactyl trained manipulation in varied simulated conditions and reported 20% success on the hardest 26-turn scramble. | Separate planning from motion execution. Score both individual actions and complete sequences. Test on unseen conditions. |

## Experiment 01 | Can one finger detect and correct slip?

1. Mount one movable finger opposite a fixed pad. Use a soft test object over a tray, independent force measurement, a physical stop and a power cutoff. Set conservative travel and current limits based on the actual hardware. Keep hands clear of the pinch point.
2. With a fixed camera and marker, measure object motion independently of the touch sensor. Synchronize video with control logs. Label slip onset by sustained displacement above measured camera noise. Record timing uncertainty.
3. On a separate calibration object, measure the unloaded signal, contact threshold and release threshold. Repeat after remounting the skin. Freeze thresholds before testing.
4. Compare fixed position, binary contact feedback and continuous pressure feedback. Keep actuator limits and initial grasp conditions identical. Apply the same measured downward load change each time. Include trials without a load change to measure false corrections.
5. Suggested pilot: three held-out surfaces × three controllers × ten repetitions = 90 trials. Randomize order within each surface. Split each group evenly between perturbed and unperturbed trials. Report counts by condition. This pilot is exploratory.
6. Log timestamp, trial ID, control mode, surface, load, commanded and measured position, raw touch, measured force, object displacement, command time, first force response, drop and cutoff status.
7. Compare drops, maximum displacement, peak force, unnecessary tightening and missed slips. Separate time to detect, time to issue a command and time for grip force to change. Record missed responses explicitly.

## Decisions after the pilot

- If slip occurs with no reliable signal change, evaluate a shear, vibration or optical sensor before training a model.
- If the signal is reliable but varies with wear, improve the skin and wiring and repeat calibration after cycling.
- If commands arrive promptly but force rises late, investigate actuator speed, backlash and tendon slack.
- If sampling or command timing dominates, benchmark the same loop on the Zynq ARM processor and FPGA fabric.
- If a simple controller meets the task, retain it as the baseline. Train a learned controller only against a measured shortcoming.

The earlier 1 kHz loop and 5 ms response figures are hypotheses. A 1 ms sample interval alone cannot establish the time to restore grip.
