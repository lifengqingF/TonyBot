# C4, F4 and G4 latched loss, 900 ms

Base d34119b, opt-in observe reproduces dfmix. Stage2 is a partial
mitigation of repeat contact during release. Neither stage2 nor the
shorter G4 trials qualify for general stopping. This is manual control
tuning, with the same 18 currents and original acceptance checks.
No abort is a musical success.

## Physical observations

On 20311510 stackLo Direct with 35–45 ms jitter, all six original
identity failures replayed exactly for physical events, contacts, drive,
frames and motor summaries using thumb identity for C4/F4 and index for
G4. The initial route_screen pilot masked the thumb even on G4. Its
G4 physical outputs matched but the missing identity differed. The
halt-index rerun explicitly masks the index. Both are retained. New
stop_screen trials use the intended active digit.

|Receipt ms|Key|Depth mm|Down mm/s|Differential mJ|Rotor mJ|Outcome with dfmix|
|---|---|---:|---:|---:|---:|---|
|495|C4|1.264|64.50|12.74|.039|released without onset|
|543|C4|5.954|117.42|13.58|.021|on 556.5, off 614.5|
|3196|F4|≈0|0|1.80|1.083|new contact 3206.5|
|3239|F4|3.554|171.74|15.08|.004|on 3260, off 3329.5|
|4100|G4|.048|30.44|1.53|3.662|released without onset|
|4141|G4|4.420|177.81|7.21|.051|on 4161, off 4249, new contact 4329|

The evaluator logs 0.5 ms samples from 100 ms before receipt through
380 ms after. Contacts and events span the full trial. Key position,
velocity, pad and rotor energy are pre-step. Contact load and line
geometry refer to that step. Current columns are M1/2/3/4/9/10/11/13/15/17.
The CSV distinguishes contact on the prior step, contact in the receipt
step, a key already registered down, subsequent contact, onset and off.
A contact starting exactly at receipt is flagged in contact_step. The
existing clean criterion checks later starts and later onsets. The last
complete front sighting is a diagnostic, not a new strike permission.

Differential energy sums k times squared extension difference divided
by four over equal-rate paired elastic elements. It bounds the ideal
reduction at fixed common extension for taut lines. Includes M9–11 for
C4/F4 or the proximal and distal M1 pairs for G4. Rotor estimate uses
6e−6 kg m² each. These exclude key and link inertia, support springs
and dissipation. Compare within each channel. No inference of recoverable
electrical energy. No energy, key or simulator state enters the policy.

## Control changes and paired checks

The latch uses the existing semantic fault, task clock, stored commands
and permission set. The model assumes local current tracking throughout
a visual fault. It does not simulate interruption of drive power, dropped
motor commands or a jam. Independent 0.675 A limits on M1/3/5/7/11/12/18,
0.5 A on all others, no new sensor, motor or joint actuator.

Stage1 added excessive G4 lift (joint failures at 4100 and 4260), and
extending the F4 fixed posture into an ongoing release caused collision
at 3360. Rejected. Stage2 preserves F4 rollback2. During C4 hold with
a last M11 command above 0.35 A, add up to 35 mA of lift from 40 to
110 ms after loss. Near G4 onset, only above 0.445 A previous M1,
add 24 mA of lift from 60 to 150 ms. If G4 release is underway, finish
the decreasing command envelope from the stored command rather than
restart a 75 ms fade. Nominal no-fault waveforms are unchanged.

|Paired Direct trials|dfmix clean|stage2 clean|Later onsets both|Post-off contact cases old → new|
|---|---:|---:|---:|---:|
|20311600 stackLo jitter|6/12|8/12|3|3 → 0|
|20311601 stackHi 40 ms|5/9|7/9|2|2 → 0|

All 21 losses per profile latched at the intended packet. No collisions.
New contact cases fell from seven to two. Overlap prevents adding fault
counts. The four gains were after scheduled onset. Pre-onset clean stops
remained 3/9. One C4 case sounded 1.5 ms after detection. These focused
trials are separate from the previous all-note screens. Matched RGB
20311601 hold losses at C4 580 and G4 4260 improved from 0/2 to 2/2.
Uninterrupted 20311601 sustained in both profiles with Direct and RGB.

## Narrow pre-onset experiment

At G4 receipt −30 ms, if the last output exceeded 0.445 A, fade50
uses a 50 ms M1 transition toward the same retract target, with stage2
lift unchanged. The branch covers −45 through just before −20 ms. It
keeps the rejected earlier 28 ms D4 stop disabled. On 20311601 both 50
and 60 ms still fired. On 20311603 reference Direct peak key travel
fell from 8.115 to 7.361 mm with 50 ms and to 7.678 mm with 60 ms.
Only the 50 ms version remained below the 7.5 mm threshold. RGB on
that fixture reproduced 7.362 mm. The margin is just 0.138 mm.

Three additional Direct fixtures 20311604–06 (reference 20, stackLo 40,
stackHi 40) gave 1/3 clean stage2 and 2/3 fade50. On 20311604 even
fade50 reached 8.212 mm and fired. Do not treat this small sample as a
guarantee, or substitute its outcome into the stage2 matrix.

[All 104 runs](../artifacts/reduced18/halt-all.csv) include pilots,
repeated controls and failures. halt-results.csv is the earlier 96-row
snapshot. Last four paired checks are included in halt-all.csv.
The new CLI --identity overrides the historical route_screen default.
Preliminary trials were collected while adding separate opt-in profiles.
Full JSON files retain the hashes recorded at completion.

## Replay from training

    python -m openhand_rl.stop_screen halt-fresh --seed 20311600 --delay jitter --base stackLo
    python -m openhand_rl.stop_screen halt-high --seed 20311601 --delay 40 --base stackHi --phases -30 30 110
    python -m openhand_rl.route_screen halt-rgbG --seed 20311601 --base stackHi --delay 40 --guard --budget mixed --paths observe stage2 --loss 4260 --identity index --rgb
    python -m openhand_rl.route_screen halt-f50b --seed 20311605 --base stackLo --delay 40 --guard --budget mixed --paths stage2 fade50 --loss 4120 --identity index
    python -m openhand_rl.stop_report . halt-all.csv

Use unused output paths. The CSV reports signed key velocity maxima in
the 100 ms prior to receipt and the 380 ms following it. Energy estimates
remain uncalibrated. No drive changes, purchases or remote operations.
