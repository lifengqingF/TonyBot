# Optional live camera for physical piano-training tasks

The training runner observes its actual current MuJoCo model/data after
each step. Camera control is a loopback-only HTTP MJPEG monitor; it is
NOT a prerecorded replay. Rendering is OFF by default. The local UI
button toggles rendering, selecting an oblique/front/back/left/right/
top/bottom view. Renderer is lazily created and throttled (default 10 fps)
and closed on the physics thread when switched off. Pixel frames are
never sent to the neural policy. No external upload/audio.

Run on the training computer:
```sh
python -m openhand_rl.piano_camera_demo --p1 <normal_digit_policy.pt> --short <normal_short_reach_policy.pt> --thumb <thumb_mobile_policy.pt> --port 8765 --groups 160 --wait 120
```
Open http://127.0.0.1:8765/ in that computer's browser, then press
Turn camera on/off at any time. The process waits for first enable for
up to requested seconds, then proceeds; toggling rendering does not
pause or restart simulation. This is a live demo of actual trained key
control on random numeric targets, not an independent scored test.
For the T5 validation process itself, existing CLI optionally accepts
`--camera-port 8765 --camera-wait 120`. The frozen T5 holdout seeds
started before this feature and did not use rendering. On Linux
headless set MUJOCO_GL=egl if supported; on desktop default GLFW.
The server accepts loopback only, not public remote access.

Verified during development on actual MuJoCo opposed-thumb model:
OFF default 0 rendered frames; ON actual JPEG multipart stream 
(image/jpeg start bytes verified), 7 frames at 640x360; OFF again
no new frames, renderer closed. Server uses same actual physical
state, no model or training observations changed. HTTP state unit test.
