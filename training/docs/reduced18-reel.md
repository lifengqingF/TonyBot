# M1 reversal study, 900 ms

Decision: preserve c04f8b6. The 4.4 mm insert plus trimmed approach is
a load-reduction candidate. Reject the fast stop. No arbitrary-phase
containment or hardware validation. All 91 simulated runs, including
development failures, are indexed in [the CSV](../artifacts/reduced18/reel-results.csv).

## Interface for Tony

Use the initial two-port M17 + M1 pair, not the separately fitted M17.
M1 differential transmission still requires MCP/PIP/DIP effective arms
15/7.5/3 mm with opposite branch signs. At 4.4 mm the ideal joint to
shaft torque ratios are 3.409/1.705/0.682 before losses for the same
differential tension (5 mm original 3/1.5/0.6). Output torques are
coupled. No physical MCP sector has been substituted. Match signed excursion
and losses across the whole motion before adopting a compact mechanism.

The M1 motor drives the drum directly. Both proximal spring coefficients
change sign-symmetrically. All M1 commands scale by r/5 for nominal equal
static line force. Rotor inertia, damping, 0.675 A cap, voltage limits,
preload and housing are fixed. The stock profile includes that gain.
trim25 subtracts up to 25 mA before radius scaling on already permitted
D4/G4 approaches (22 mA at the motor), starting 87 ms before the beat
and ending 16 ms before it. stop25 adds a 28 ms D4 retract after loss in
the final 115 ms. Commands depend on schedule and existing three-view
semantic gates only. The 18 current outputs and all evaluator gates remain.
This is parameter screening, with no learned weights or force feedback.

Every 0.5 ms ReelTrace pairs pre-step velocity, current and shaft position
with the same step's proximal spring force difference times radius.
The 40.5 mNm comparison uses the model's electromagnetic command ceiling.
Reaction includes rotor dynamics and is not a motor rating or command.
Earlier cassette figures used decimated samples. Liner friction, compliance,
inertia, material fatigue, phase current bandwidth and real cameras remain
uncalibrated. See [hardware](../mechanical/cable_module/README.md) for
the separate STEP insert and stationary fanout excluded from dynamics.

## Evidence

Development seed 20310400. At 5 mm, reducing line stiffness to 80% at
fixed preload still produced 44.22 mNm and interrupted pad contact.
Smaller reels alone and aggressive easing also failed contact or timing.
The first paired screen (20311000–02, reel-held*) exposed timing loss.
A shorter trim was selected using 20311000. The later matched ablation
on 20311100 Direct gave the following results.

|Radius mm|Approach|Peak mNm|Sustained|
|---|---|---:|---|
|5|stock|44.091|yes|
|4.4|stock|40.624|no|
|5|trim25|41.920|yes|
|4.4|trim25 waveform in stop25|38.805|yes|

Fresh reel-fresh0/1/2 and rgb counterparts, paired by seed across plants
and adapters. 20311100 reference 20 ms and 20311101 stackHi 40 ms both
sustained in both adapters. 20311102 stackLo with 35–45 ms jitter passed
Direct, failed RGB in both plants with no G4 readiness or G4 event. Thus
5/6 per plant, only three independent fixtures. No gate changes.

|Maximum across six including failures|5 mm stock|4.4 mm stop25|
|---|---:|---:|
|Reaction mNm|44.756|39.318|
|Motor torque mNm|34.50|30.36|
|Current A|0.575|0.506|
|Shaft rad|1.755|2.029|
|Speed rad/s|37.860|39.367|
|Payout mm|8.774|8.928|
|Payout speed mm/s|189.30|173.22|
|Pull tension N|9.274|9.267|

Peak reaction falls 12.2%, yet pull tension barely changes. Measure stop
retention at full load. Margin to the comparison ceiling is just 1.18 mNm.
The modeled ±5 rad excursion gives ±22 mm travel at 4.4 mm.

## Faults

20311111 reference, 20 ms. Identity loss injected at receipt 480, 520,
540, 1340, 1380, 1400, 1420 and 1440 ms. Existing semantic_phase.audit
plus exact receipt matching scored stock 4/8 and stop25 3/8 clean.
Both produced a new contact at 1380 loss and new notes after 540, 1420
and 1440 loss. RGB repeated both late failures at 540 and 1440.
stop25 also violated joint limits at 1400 and 1420 (0.011 and 0.0053 rad).
Returning to trim25 with the previous retract cleared those joint faults
but added contact after 1420 and still fired. On 20311010 trim25 avoided
the baseline 1440 delayed strike, a result that did not transfer.
Preserve all musical failures. Next resolve the stored energy and contact
before onset, and the RGB G4 alignment margin, before accelerating.

## Reproduce from training

    python -m openhand_rl.route_screen review --seed 20311100 --guard --paths reel_5_1_stock reel_4.4_1_stop25
    python -m openhand_rl.route_screen reviewrgb --seed 20311102 --base stackLo --delay jitter --rgb --guard --paths reel_5_1_stock reel_4.4_1_stop25
    python -m openhand_rl.route_screen faults --seed 20311111 --guard --paths reel_5_1_stock reel_4.4_1_stop25 --loss 480 520 540 1340 1380 1400 1420 1440
    python -m pytest -q tests/test_reduced18_semantic.py

Run python -m openhand_rl.reel_report on a directory containing reel-*
trial folders with no existing reel-results.csv. Per-run hashes include
semantic modules at report generation. Early screens overlapped additive
profile edits. The final branch retains the screened definitions.
