# Three-view fingertip observations at 900 ms

Source afaaebc51f3e481b991b1333f6370b674c89af3e. The previous dual-view and
800 ms runs remain available at fae0dcd. This exercise transfers the fixed
spacing controller to a new observation interface. No weights were trained.

## Boundary

The provider delivers tonybot.fingertips.v1 packets at 50 Hz. Each has a
receipt time and three simultaneous views (front, upper, oblique) with integer
capture time in ms. Each view reports index, middle, ring, little and thumb in
that order. Visible measurements are center relative to the image center
(right/down, px), bounding extent, area, optional elongated silhouette axis
(degrees), heuristic confidence and possible partial occlusion. The axis
does not identify joint rotation. Missing and ambiguous entries carry no
position, extent or axis and zero confidence. Both paths use the same
12-pixel minimum, 18-pixel extent cap, seeded 0.05 px RMS per-axis Gaussian
noise and 1/8 pixel quantization. These settings require hardware calibration.

Fixed 320 x 160 pinholes use azimuth/elevation (90,-48), (90,-63), (135,-58)
degrees. Each log stores origin in metres, right/down/forward basis and focal
length in px. The keyboard columns are surveyed constants. Direct uses
pigment-coded spheres to bound candidate regions and first-hit rays through
visible geometry groups. It needs no framebuffer. RGB segments three RGB8
images using paint thresholds. Shading, specular effects, lens distortion,
motion blur and real segmentation errors can cause domain mismatch. The
semantic entities cover five pads only. Links, key motion and contact are
outside this recognition model.

The policy receives calibration, task clock and packets. It rejects mixed,
out-of-order, stale, malformed and overlapping observations. The age ceiling
is 45 ms with a separate 30 ms receipt watchdog after startup. At least two
confident nonparallel sightings with positive depth and reprojection residual
at most 5 px per view support a 3D estimate. This estimate can veto a new
permission. Only the complete primary view can establish one, under the
existing alignment and timing gates. A missing front thumb with coherent
backup can maintain tracking only. The grouped controller outputs 18 currents,
limited to 0.675 A. No joint, force, tendon or true key feedback is used.
Clearance, actual weighted key events and continuous contact remain evaluator
measurements. Simulated clearance cannot be inferred from centroid accuracy.

## Reproduce from training with the native MuJoCo environment

Use new output directories. The RGB adapter needs a rendering context.

~~~powershell
python -m openhand_rl.semantic_trial out-scale --seed 20309100 --cases reference stackLo stackHi --delays 20 40 jitter --workers 6
python -m openhand_rl.semantic_trial out-fresh --seed 20309400 --count 3 --delays jitter --workers 6
python -m openhand_rl.semantic_trial out-loss --seed 20309300 --mode cross --delays mixed missing ambiguous startup early press hold release --workers 6
python -m openhand_rl.semantic_trial out-headless --providers direct --seed 20309100 --workers 1
~~~

Logs in artifacts/reduced18/semantic-* include source digests, full packets,
derived positions, arm traces, pairwise gaps, pad spans, motor margins and
events. The two pilot crossings at 20309000 preceded validation hardening and
are excluded. The Windows regression run passed 114 tests with PYTHONUTF8=1.
The legacy browser parity test failed decoding with the default CP1252.

| Test | Direct | Rendered RGB |
|---|---:|---:|
| Matched scale, one seed across 3 mechanics × 3 latencies | 9/9 | 9/9 |
| Reference, 3 additional seeds with jitter | 3/3 | 3/3 |
| Faults, clean aborts | 8/8 | 8/8 |
| Matched median observation cost per scale | 1.059 s | 12.644 s |
| Matched median simulation loop per scale | 9.460 s | 22.828 s |

The two stacks apply 0.03 N friction, 0.10 Ns/m damping, ±1% spring bias,
±10% coupling rate and ±5% coupling and yaw radii in the same direction.
Delays are 20, 40 and random 35–45 ms. These 24 full scales reuse four
distinct seeds. All 192 on/off pairs had continuous pad contact, holds
152–173 ms, worst timing error 12.5 ms, peak force 1.732 N or less and
minimum simulated interdigit gap 3.253 mm rounded. Six-worker timings include
contention and exclude report serialization. No hardware speed claim.

The fault set injects a 1 ms mismatch, missing thumb or ambiguous thumb
150 ms before F4, or 60 ms latency at startup and four F4 phases.
All 16 aborted and failed musical acceptance. The logs show no new pad
contact or note onset after abort and no contact after registered release.
These are bounded checks on a single fixture seed. Further work includes
survey error, occluding geometry, broader randomized fixtures and validating
recognition against synchronized physical cameras.

## Optical stress and separate 800 ms transfer

Source 8cbdbcbe37279d5aa7eee86fc3d19714d1008774. 116 tests passed in UTF-8.
From training, reproduce the three additional batches with these commands.

~~~powershell
python -m openhand_rl.semantic_trial out-minus --seed 20309600 --cases stackLo stackHi --delays 20 jitter --optics minus --workers 6
python -m openhand_rl.semantic_trial out-plus --seed 20309601 --cases stackLo stackHi --delays 40 jitter --optics plus --workers 6
python -m openhand_rl.semantic_trial out-eight --seed 20309700 --beat 800 --count 4 --workers 6
~~~

Each optical profile translates all camera targets in X by ±0.25 mm and
shifts elevation by ±0.1° while the controller retains nominal calibration.
Both adapters use 0.15 px centroid noise and a fixed opaque 13-column strip
across the oblique sensor (145–157 or 158–170). Only the rendered test
applies intensity gains 0.8 or 1.1 and independent Gaussian channel noise
with sigma 4 on the 8-bit scale. This simulates exposure and sensor noise.
The direct path does not reproduce photometric failures.

A yellow paint assumption on the existing proximal index capsule changes
appearance only. The optional index_link_v1 diagnostic stores capture time
and front/upper/oblique observations for a two-pixel sampling grid. The
visible shape gives a centroid, sampled extent and major axis modulo 180°.
Insufficient samples or an unclear axis yield no pose. The diagnostics stay
outside the v1 control packet. Palm shape and key recognition remain open.

| Profile | Sustained | Minimum gap | Oblique absent/ambiguous readings direct / RGB | Median observation seconds direct / RGB |
|---|---:|---:|---:|---:|
| Minus | 8/8 | 3.269 mm | 631 / 568 | 1.75 / 16.77 |
| Plus | 8/8 | 3.383 mm | 255 / 193 | 1.80 / 17.17 |

Across 4,536 paired link sightings per profile the median unsigned axis
difference was 0.2° and 0.1° respectively, with maxima 3.4° and 2.6°.
These compare separate closed-loop trajectories at matching timestamps.
They cannot establish absolute pose accuracy. The two seeds and correlated
mount errors cover only a small part of the possible installation space.

At 800 ms the unchanged Eight motion schedule with the semantic input
passed 4/4 direct and 4/4 RGB scales (same four seeds, 20 ms, reference
mechanics). The 64 registered press/release pairs held 156–175 ms with
worst event error 13.5 ms and peak force below 1.70 N. The minimum
ring/little pad gap at about 5.054 s was 2.737 mm direct versus 3.069 mm
rendered. Flag the sub-3 mm gap before advancing. No 800 ms tolerance
or fault qualification is implied. All three batches transfer fixed
controllers without reinforcement learning or changes to the gates.
