# TonyBot — OpenHand-inspired robotic hand simulation
An independent educational pilot based on Yale OpenHand Model T's flexure–flexure design, not a calibrated digital twin. V1 is unchanged.
## Run locally (offline)
Unzip the folder, open a terminal in it and run:
```sh
python3 -m http.server 8000 --directory dist
```
Open http://localhost:8000/ in a modern browser. MuJoCo WASM and all JavaScript/CSS assets are included; no package installation or internet is required. A server is needed (do not double-click index.html because browsers restrict local ES modules/WASM).
## Views (V2.1)
Select front, back, left, right, top, or bottom orthographic projection, or a simultaneous six-view overview for both experiments. The cameras share the same world coordinate definitions and time cursor. The optional translucent base on top/bottom renders the underlying fingers more clearly; this is display-only.

## Run regression checks
With Node.js 24:
```sh
node test.mjs
node test-views.mjs
```
Results for the checked release are included in tests.jsonl.
## Engine and model
- Official MuJoCo JavaScript/WASM bindings 4.2.0 (Apache-2.0 license in dist/vendor/LICENSE.txt).
- The actual engine integrates eight hinge joints with return springs and damping, the free cylindrical rigid body, ground and finger contact, gravity, friction and an independent external lift stage. A single fixed tendon is the ideal mean branch displacement; only one grip motor applies force through its Jacobian.
- Adjustable friction A/B, mass, radius, offset, command, and 1/2 ms timestep. 20 ms sample interval. Each experiment closes, raises 80 mm, settles, and holds for two simulated seconds.
- Tests compare the same mass and command with different friction, repeat at half timestep, exercise asymmetry/empty gripper and parameter boundaries.
- Holding result applies only to the stated pilot tolerances. Geometry, spring stiffnesses, cap tension and friction are assumed and not validated on hardware. Does not establish payload rating.
- Edit dist/physics.mjs to adjust geometry and create the MJCF string; dist/main.mjs controls simulation sampling and display.
## References
[Yale Model T](https://www.eng.yale.edu/grablab/openhand/model_t.html) · [2013 design paper](https://www.eng.yale.edu/grablab/pubs/Ma_ICRA2013.pdf) · [MuJoCo official JavaScript bindings](https://github.com/google-deepmind/mujoco/tree/main/wasm)

## Git history
See [CHANGELOG.md](CHANGELOG.md) for release commits and [AGENTS.md](AGENTS.md) for rules covering the simulator, physical model, future training code, experimental results and commits. After cloning, enable the tracked message guard: `git config core.hooksPath .githooks`. Verify the current commit with `git log -5 --oneline`.

## Robot learning
See [training/README.md](training/README.md) for the Python Gymnasium + MuJoCo SAC training environment, six fixed camera observations and simulated force feedback, reproducible configs, baselines, tests and artifact provenance. The training model is exported from the same canonical MJCF generator; the online Physics Lab is unchanged.

### Piano audio monitor
Open `dist/piano.html` on the Site or a static HTTP server; click **开启声音**.
Real-time sound comes only from MuJoCo's thresholded note_on/note_off events in either keyboard mode.
The MIDI pitch is exact; strike velocity is a key-speed heuristic, not calibrated hammer acoustics.
The synthesized harmonic/decay model is a monitor, not a recorded concert piano.
**听实际音阶回放** plays the 16 recorded key events from independent trial 0, seed 20270300
(C4–C5, 600 ms target interval), preserving simulated event timing and velocity.
The replay is historical, not a live training stream. Turning off sound, resetting,
changing models or hiding the page releases voices. Real-time pressing takes priority over replay.
Audio is not fed to the learning policy; training physics and reward are unchanged.

Checks: `node test-piano-audio.mjs`, `node test-piano-ui.mjs`, `node test-piano.mjs`, `npm test`.

## TonyBot 2804 tendon experiment

Open [the 2804 bench](dist/piano.html?mode=2804) through the local HTTP server at
`/piano.html?mode=2804`. Use the two-key test and compare 5 mm at 0.75 A with
15 mm at 0.1 A. Changing drive settings starts a fresh run. JSON snapshots contain
per-key drive state, including signed current, angle, tension, travel stops, heat
and energy. Millimetres on each motor are signed spool take-up relative to the
unstretched reference. The chart shows key contact force separately.

The browser uses two independent rotors per translating probe. Tendons only pull.
Their extension is spool take-up minus signed probe travel times 25/50.
Each step integrates inertia against motor torque, cable reaction and viscous drag.
The pair's tension difference times 25/50 drives the actual MuJoCo probe.
The browser sums copper loss and positive shaft work without regeneration or
driver overhead. It has no common bus power cap or power-off brake.

The native scale simulator retains its articulated joint moment arms and separate
carriage and wrist roll. Append `--stress --motor-profile 2804` to an existing
`openhand_rl.piano_spool_scale` command with trained weights. The default remains
`baseline`. The new profile fixes the common rotor and tendon parameters during
stress sampling. Native bus limiting, motor efficiency and thermal derating remain
active. From training run `python -m openhand_rl.test_2804` for a 250-step plant
smoke test with a constant wrist command, independent of trained policies.
From the repository root run `node test-2804.mjs` for browser physics regression.

Both read `dist/drive2804.json`. The assumed 12 V, 0.06 Nm/A, effective 5 ohm,
0.75 A limit (0.045 Nm), rotor inertia, thermal constants and nylon stiffness
are exploratory. Measure the actual winding, spool and line before sizing hardware.
The simplified torque-speed envelope omits switching and phase dynamics.
Neither simulator includes long-term nylon creep or fatigue.

## Local contact monitor

Run `node monitor-server.mjs` or double-click `Start-TonyBot-Monitor.cmd` on
Windows with Node 24 installed. Open http://127.0.0.1:8765/monitor.html in
a Chromium browser. Keep this tab visible while recording. Ctrl+C stops the
loopback-only server. Do not run another service on that port simultaneously.

Choose a view and click **录制 3 秒单键测试** to record a single physical probe
command. For longer sessions click **开始录制**, use **单键轻触** and then
**停止录制**. Recordings stop on tab hide or at 120 seconds. The server stores
unique WebM files in runs/monitor. The download links retain the last clip and
a JSON event log until another capture or reload. No microphone is requested.

This separate browser experiment projects live MuJoCo key and pad geometry
from the five-probe 2804 model onto a canvas. It uses the existing piano audio
monitor only on measured key threshold events. No planned notes or prerecorded
scale feed the recorder. MediaRecorder uses wall time and JSON uses simulation
time. Rendering stalls can introduce timing differences. Native R5 camera
transport and the reduced 18-motor mechanical experiment are separate.
Run `node test-monitor.mjs` to check motion and physical event gating.
