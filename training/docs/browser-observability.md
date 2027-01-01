# Strict-scale browser observability

Open [Tony’s native monitor](http://127.0.0.1:8766/) for live controls. This dedicated endpoint is assumed to serve the experimental 44-spool 2804 simulation. Its status response does not identify the model or source revision. Keep the [single-key probe](http://127.0.0.1:8765/monitor.html) separate. Neither qualifies reduced18 or physical hardware.

## Review a completed run

From the repository root with Node 24, run `node strict-report.mjs` and open the printed HTML path under runs/. Each file is a static snapshot. The script reads /status and /av from loopback only. It never configures the service, plays audio or starts a trial. It checks run consistency and contiguous event sequences, pairs by MIDI key, retains missing releases and shows the native evaluator verdict unchanged. A held key retrigger leaves the earlier press unpaired. The report contains timing data only. Use native recording for video and sound.

Windows run 1 returned PASS, 7.679 seconds, 154 frames, frame_seq 155 and 16 events with eight paired holds of 161–169 ms rounded. Camera and recording were disabled at inspection. This readback used Tony’s existing result. No new trial or recording was made.

## Live browser integration boundary

- Keep camera, audio and recording off by default. Link to native controls from local tools. Keep public pages disconnected from loopback. A future embedded client should be served by the same trusted local origin.
- On attach or reconnect, use GET /status to initialize run, event_count and frame_seq. Skip historical sound. Poll GET /av?run=N&after=M&frame=K serially. M is the last consumed sequence and K is the frame cursor, independent of rendered frame count.
- A different run or an excessive event cursor can return full history. Release voices and reset the simulation clock on run change. Deduplicate by run and sequence. Silence on gaps, errors or disconnects and resynchronize before resuming. Schedule only measured key_on and key_off using time_s, midi and velocity_0_127. Keep observers outside control.
- Display new JPEGs only with camera enabled. Use frame_time for image age. Dropped intermediate images do not imply lost key events. Leave POST /config and capture ownership with the native UI. Change recording only while idle or complete.
