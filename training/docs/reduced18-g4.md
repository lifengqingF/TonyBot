# G4 continuous contact, 900 ms

Keep 7703c3c, including rollback2. The new opt-in ease policy changes only
M1 after real semantic readiness for G4. It subtracts 20 mA before
4.4/5 radius scaling (17.6 mA at the shaft drive), starting 94 ms before
the beat, rising over 26 ms and fading from −58 to −30 ms. No release,
clock, camera, permission, contact, current or abort thresholds change.
The paired settle control uses the identical policy with zero correction.
Both have 18 currents and only three-view semantic feedback. No encoder,
contact truth, load or energy is sent to the policy. This is manual tuning.

## Original failure and control screen

20311301 stackHi 40 ms. The settle replay matched old Direct and RGB
events, contact spans, drive, arm, frames and per-axis records exactly.
Direct lost contact at 4162 ms for one physics step, gap +0.000132 mm
and zero force. RGB lost it at 4162.5 ms, +0.002651 mm. These are
numerical simulation distances, far below credible physical tolerances.
Both count as failures. A late boost and a combined boost/easing attempt
still failed Direct. Easing alone changed first closure from 705.6 to
665.6 mm/s and restored one continuous pad span in both adapters. The
maximum simulated signed gap in 4155–4175 ms became −0.0120 mm Direct
and −0.0117 mm RGB. Signed penetration is a model diagnostic only.

## What the energy numbers mean

The evaluator records G4 samples every 0.5 ms from 3900–4500 ms.
Contact force, signed geometry distance and tendon lengths are those of
the current MuJoCo step. Key travel, shaft and cushion energy use its
pre-integration pose. Closing speed is the backward difference of signed
gap. The M1 rotor uses 6e−6 kg m², the pad spring 800 N/m. Each of four
unilateral elastic branches stores k x²/2 with positive extension x.
For each equal-rate antagonist pair the maximum ideal release from
equalizing extensions at fixed sum is k (x1−x2)²/4. The sum over the
input and output pairs bounds differential elastic energy, assuming taut
lines, fixed common geometry and no losses. It excludes other channels,
key inertia and gravity. Neither measured electrical regeneration nor
guaranteed braking work follows from this bound.

20311400 reference Direct, identity loss times in ms. Peaks exclude the
receipt step. Instantaneous energy uses that step before integration.

|Receipt|Profile|Peak differential mJ|At loss mJ|Rotor mJ|Key speed mm/s|
|---|---|---:|---:|---:|---:|
|4100|settle|1.629|1.818|4.172|45.57|
|4100|ease|1.306|1.441|3.727|27.93|
|4140|settle|13.042|7.637|0.053|215.01|
|4140|ease|12.867|8.444|0.047|205.77|

The lower approach speed helped continuity. At late loss the eased
trajectory still stored *more* differential energy at receipt. Both
released cleanly at 4100, both fired after 4140 and recontacted.
The paired F4 losses at 3180 were clean. At 3240 F4 still sounded and
released without the former persistent contact.

## Optional instrumentation and service design

An offline best-case tactile audit assumes normal force at a single
index skin patch, a 0–4 N range, 20 mN code, 1 kHz sample rate and 2 ms
delay. It replays isolated G4 key normal load as a proxy for an ideal
patch. No key identifier or patch measurement enters control. A real
patch senses local load, including other surfaces. Characterize drift,
bandwidth, hysteresis, mass and pad stiffness before integration. On the
original failure either sampling phase misses one of the two zero-load
steps across Direct/RGB. The other phase sees the gap after contact has
already resumed. Preserve the physics gate. Do not grant strikes from
this proxy.

The existing M6 × 0.75 adjusters with locknuts and replaceable 3 mm
housing seats are the service interface. A symmetric quarter turn moves
both ends by 0.1875 mm. At the development line rate 1322.74 N/m and
12000 N/m housing stiffness, the ideal common preload change is ±0.223 N.
The two Direct checks sustained with minimum M1 line tension 0.163 N
loose and 0.610 N tight (nominal 0.386). This is a fixed setup change
in equivalent spring lengths. Unequal trim, jams, nylon creep and
seating after replacement remain untested. A future removable neutral
jig could index the shaft flat with lines unloaded. Verify tension on
both branches using an external gauge after seating, then recheck after
cycling. Avoid using the hard stop as a high-current stall reference.
No new stop is modeled or fabricated. See [cassette](../mechanical/cable_module/README.md).

## Fresh paired outcomes

See [100 full runs](../artifacts/reduced18/g4-results.csv). The primary
matrix uses 20311400 reference 20 ms, 20311401 stackHi 40 ms, 20311402
stackLo 35–45 ms jitter, each Direct and RGB. Both profiles sustained G4
6/6 and the complete scale 4/6. Both missed F4 on 20311402. In Direct
the thumb at receipt 3104 ms was −9.75 px against −1.7, outside the raw
8 px gate. It stayed unready. An additional stackLo jitter pair 20311403
tested an active F4 path. G4 improved from 0/2 to 2/2 on that pair.
D4 interrupted on both providers and both policies. Across these four
fixtures, G4 single-span on/off improved 6/8 to 8/8 while strict full
scales remained 4/8. Eased G4 registered at 4153–4156.5 ms and released
4316–4318 ms. No statistical independence assumed between adapters.

Two all-note Direct jitter screens used 20311402 and 20311403. Removing
the active digit identity in all views at the actual receipt nearest
50 and 10 ms before each scheduled note yielded 32/32 exact aborts per
profile, 11/32 clean under the existing audit, 13 with late onset and
9 with new contact (overlap possible). The two 20311402 F4 aborts were
already unready. Their clean classification does not prove active F4
containment. In 20311403 the 3196 ms loss caused new contact and 3244
ms a late note, without the former collision or persistent F4 contact.
Both G4 late losses at 4142 ms fired and recontacted. Neither profile
is suitable for arbitrary-phase stopping. Keep ease opt-in.

## Reproduction

Run from training into unused output directories. The independent mixed
limits are 0.675 A on M1/3/5/7/11/12/18 and 0.5 A on other axes. No
hardware rating is inferred.

    python -m openhand_rl.route_screen g4-dev --seed 20311301 --guard --budget mixed --base stackHi --delay 40 --paths settle ease fill blend
    python -m openhand_rl.route_screen g4-retension --seed 20311301 --guard --budget mixed --base stackHi --delay 40 --paths easeLoose easeTight
    python -m openhand_rl.route_screen g4-extrargb --seed 20311403 --guard --budget mixed --base stackLo --delay jitter --rgb --paths settle ease
    python -m openhand_rl.route_screen g4-loss --seed 20311400 --guard --budget mixed --paths settle ease --loss 3180 3240 4100 4140
    python -m openhand_rl.axis_faults g4-jitter2 --seed 20311403 --profiles settle ease
    python -m openhand_rl.settle_report .

The summary scans g4-* directories. Snapshot and peak columns for normal
runs use 4150 ms. Fault runs use the actual scheduled receipt and leave
out-of-window fields blank. Code at 6ce3ae9 retains all variants.
Some earlier run records predate the additive trim_turns fixture field.
