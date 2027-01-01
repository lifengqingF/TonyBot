# Driver-trip interlock on the 900 ms stage2 rig

Base 98f99bd, opt-in source fd3695b. No new policy feedback, learning, motor, camera faults, altered strike permission or revised physical thresholds. [Baseline drive model](reduced18-local-foc.md) still applies. Run `./docs/reduced18-group-trip.ps1` from training with the MuJoCo environment activated and an unused destination. It calls the actual route_screen entry point and trip_report. [Scores](../artifacts/reduced18/trip-summary.csv) link by batch and case to the corresponding JSON files in artifacts/reduced18. All native trials run to 7550 ms, including failures.

## Fault path

The planner still observes only Direct three-view semantics. It continues to produce background motor requests. A separate final selector latches on a local driver status message. It sees the motor ID, timestamps and last accepted commands. The evaluator never feeds it. Each injection corrupts eight successive SSI decoder flags at the chosen millisecond. With the previous sample held, the 160 µs age watchdog trips on the third rejected frame (+125 µs). The affected rotor immediately loses the current target and retains the same 125 µs modeled current decay, gearing, inertia, tension and external loading. No reverse drive on that motor is available. A start of zero denotes no injection.

* Single keeps other axes running. Lost withholds status entirely. Group and relief model 500 µs status plus 500 µs delivery, then the next 1 ms setpoint boundary. The latch starts 1.875 ms after detection. Lag uses the relief destinations with 8 ms plus 4 ms, hence 12.875 ms. Split delivers relief to the hand only. M12–18 continue their live requests. These are artificial timing budgets with no bus or firmware timing guarantee.
* Healthy recipients hold spread, opposition, yaw and deviation, preserve inactive finger lift and use a 60 ms cubic smoothstep to unload flexion and support. Ordinary flex targets are at most −50 mA, available thumb abduction at most −180 mA. Group sends shoulder pitch, elbow and wrist pitch to zero and thumb flex to −60 mA on M11 loss or −12 mA otherwise. Relief uses +280/+200/+120 mA and −12 mA. Targets persist through the trial. This costs holding power. Bounded interpolation on receiving channels limits slope to 1.5 times the current change divided by 60 ms. The original mixed caps and thermal, torque and voltage checks remain. The failed channel's zero entry in the recorded ramp is a disabled command, not its instantaneous current.
* Development used seed 20311601. Single at 4140 and 3240 ms exactly matched the previous M1 and M11 fault runs in every non-config field and per-axis tracking. Smaller lift (+140/+100/+47 mA) left the thumb touching in 4/4. Larger raise (+420/+320/+380 mA) produced slack in all eight. These failed variants are retained. Development files were captured while adding the variants, so their source digests can differ from the final superset.

## Independent audit

Every trip adds encoder_trip and fails musical acceptance. Camera scoring is unchanged. Containment requires no new key-on or new contact span after detection, no late contact, and no fault except the mandatory trip and interrupted score flags (sequence, unready, no_under, timing, hold). An already active contact may release. Unreleased keys or residual pressure fail. The score is a post-trip screen, not validation of earlier musical continuity. Contact starts use the native 0.5 ms bin start, so ordering inside the trip bin is unresolved. New spans include collisions and repeated contacts. repeat_prior counts new spans matching geometry pairs already seen by trip. Raw events retain key and time. Blank notification or application means no delivery. Drive peaks and slack steps cover the entire run. Peak tendon force is reported without inventing a material breaking load.

Copper energy sums R I² and signed shaft work sums Kt Iq ω at 62.5 µs from detection, with pre-step shaft speed and the driver's projected current. These omit inverter losses and supply/regeneration dynamics. Snapshots give physics-step time in µs, modeled tendon spring energy in mJ including preload (sum T²/2k), minimum and maximum tension in N, affected and peak absolute group current in A at the last subslot. The first snapshot spans the trip interval and uses cached plant lengths. Subsequent snapshots are 10 ms apart. These are offline diagnostics, not a full energy balance or physical sensor readings.

## Matched evaluation

Two fresh fixtures use stackHi 20311751 with 40 ms and stackLo 20311752 with 20 ms. For each motor, inject at −83, −11, +67 and +144 ms relative to scheduled F4 (M11) or G4 (M1). The timing sweep uses the first fixture at −11 and +67 ms. Link variants use the same underlying sensor noise. Repeated control runs are not independent trials.

94 runs total (28 development, 6 matched no-trip, 48 matched trips, 12 additional communication faults). Normal strict scales passed on one of two fixtures per mode. All three stackHi controls played all notes but split G4 contact into steps 8199–8319 and 8321–8539. All three stackLo controls passed. No promotion.

|Mode|Contained M1|Contained M11|Later ons|New spans|Repeat prior pair|Late records|Slack steps|
|---|---:|---:|---:|---:|---:|---:|---:|
|Single|0/8|0/8|56|935|658|641|71|
|Group|2/8|0/8|4|23|18|15|0|
|Relief|4/8|0/8|4|25|19|15|0|

All 48 interruptions failed musically. Both coordinated variants suppressed later planned notes, but each −11 ms injection produced the incoming note after notification and application. Relief contained both M1 early and hold cases per fixture. Release still bounced. M11 stayed loaded in all eight relief cases with two wrong-digit cases and one joint excursion failure. Group had four M11 joint failures. The single-axis comparator had four M11 collisions. Neither coordinated variant collided in these trials. Peak modeled line load was 9.183 N coordinated versus 9.560 N single. No breaking-strength inference.

Post-trip relief peak current was at most 0.520 A on M1 runs and 0.492 A on M11 runs across the entire bank. M1 runs dissipated 9.525–11.327 J copper versus 7.390–9.041 J for group. M11 runs dissipated 6.064–6.433 J versus 3.403–3.625 J. Signed relief shaft work ranged from −0.005 to +0.009 J. These totals include sustained holding until the fixed end, so compare matched phases.

On the four stackHi delay cases, relief and lag each contained 1/4, split and lost 0/4. At 3239.125 ms detection, lag applied at 3252 ms and F4 sounded at 3254.5 ms. At 4139.125 ms detection, lag applied at 4152 ms and G4 sounded at 4152.5 ms. Split produced 30 and 38 new M11 spans. A missed status allowed subsequent planned notes. Faster messaging alone did not fix contact already in progress.

197 reduced18 tests passed. The controller still needs a passive return or independently demonstrated unloading path for the disabled thumb and a lower energy approach before the last stoppable instant. No bench validation, communication guarantee, thermal soak, continuous-fault recovery or hardware safety claim.
