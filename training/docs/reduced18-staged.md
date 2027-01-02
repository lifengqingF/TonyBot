# What happens between first touch and D5 registration?

The fixed long assembly held G5 during the D5 exercise. The 18 current commands, fixed 7 mm installation, physical rail, mixed caps, three-view semantics, 1851 score clock and strict gates remain unchanged. Each trial started from the beginning. The optical probe ran on a separate isolated key exercise only. No motion policy reads depth, contact, fixture ID, weight, probe result or nominal hardware torque as a measurement.

## Chain audit

The D5 targets were 6800 and 7700 ms. In the 20315500 digit48 replay, first touch was 6715 ms at both loads. At 46 g the first 7.5 mm crossing interpolates to 6766.501 ms and the 0.5 ms physics tick registered at 6767. At 54 g it was 6811.347 and 6811.5. Thus 52 versus 96.5 ms elapsed after touch. The four light spans and single heavy span both ended at 7661.5 (last inclusive contact sample). The 3 mm return crossings were 7710.465 and 7708.158. Key-off and latch reset occurred on the same ticks at 7710.5 and 7708.5. Both trials exceeded 1 mm compression. Soft48 at 54 g reached only 7.296 mm, with no press, release or rearm edge.

See reduced18-stage-chain.csv for all 14 runs. Threshold brackets, endpoints and latch values are in config.chain. Interpolation is diagnostic only. All 13 observed D5 presses and releases registered on the crossing tick. No separate audio timestamp exists. Nothing advances sound or edits recorded times.

## Two-stage commissioning

The removable range head from reduced18-dynamic-aperture.md measures five rays on the key and five on a fixed rail reference every 4 ms with 8 ms latency, 0.05 mm simulated noise and quantization. The simulated M1 tracked q current is averaged locally and rounded to 1 mA every 0.5 ms. Neither sensing chain has hardware verification. The base ramp from -50 to 365 mA spans 6630 to 7020 ms. The second step adds 25 mA over 7070 to 7170. Nominal return starts at 7240 over 300 ms. Invalid observations or travel above 2.5 mm or projected 32 ms travel above 3.5 mm latch withdrawal. The first 46 g trial tripped at 7408 while returning. Retain this failure. ShortReturn starts a 4 mA/ms withdrawal as soon as the last five readings have median above 0.30 mm from 7216 onward. Fault withdrawal is bounded at 5 mA/ms.

Frozen at 078ccbd before 20315700. The signature subtracts the resting median and uses a provisional guard of max(0.1 mm, three robust rest sigmas). This is no population confidence interval. Classify early if the 7170 to 7212 median clears 0.25 mm with margin. When clearly below, compare the 7170 to 7550 five-frame median peak with that same boundary for delayed versus unresolved motion. Abstain inside the band. A trip or invalid trace yields no estimate. The separate offline veto screens physical faults and spans. A false veto flag alone does not authorize an estimate. Raw files and hashes are provenance only. The three slope entries fit measured displacement vs tracked current on 180 to 300 mA rising, the 25 mA second ramp, and 300 to 180 mA falling. Loop is falling minus rising median over that current band. Rate uses a 20 ms difference after five-frame smoothing. These include inertia and control history. They cannot identify static spring properties.

ShortReturn development 3/3 and independent 6/6 nominal probes had one contact each and no note, travel trip or physical fault. The latter are one new fixture, three matched loads and two range noise streams per load at reference20. Measured filtered peaks in mm were 1.509/1.518 early, 0.648/0.647 delayed and 0.028/0.044 unresolved. The second ramp slope alone could not distinguish the latter two. Apparent loop differences were about 1.39, 0.56 to 0.59 and -0.04 to -0.03 mm. Unresolved motion could also indicate missed mechanical engagement in hardware. No conversion to timing or adaptive policy is justified.

Across original, shortened and fresh shortened dropout runs, 3/3 pre-contact faults had no contact. All three loaded faults at receipt 7208 ms had no new contact or note but 0/3 achieved immediate release. Measured current fell from +386 to +336 mA after 10 ms, first went negative at 7286, and last contact was 7287. Two of these trials reuse the same fixture. No safe stop claim. See reduced18-stage-probes.csv and reduced18-stage-signatures.json.

## Fixed support comparison

Sustain48 keeps soft48 pickup and adds up to 15 mA on authorized M1 from 6730 over 40 ms, fading at 6841 over 60 ms. First-contact rotor energy was unchanged within each pair (4.330 mJ development, 4.402 mJ fresh). This is a clocked experiment, independent of the removable head.

| Fixture | Profile | D5 onset errors at 46 / 50 / 54 g in ms | Strict G5 and D5 |
|---|---|---|---|
| 20315500 | soft48 | -8 / +26 / missing | 1/3 |
| 20315500 | sustain48 | -9.5 / +19.5 / +83 | 2/3 |
| 20315700 | soft48 | -17.5 / +9.5 / +67 | 1/3 |
| 20315700 | sustain48 | -18 / +5 / +41 | 1/3 |

Fresh light trials missed one contact tick between 6773 and 6774 with 928 and 928.5 ms holds. Heavy holds were 837.5 and 866 ms. All six fresh runs stayed within 0.909 mm pad compression, 2.806 N, 0.00330 rad excursion and 0.617 A, minimum mixed-cap reserve 17.14 mA, minimum gap 2.017 mm, zero slack or clipping. See reduced18-stage-music.csv. No promotion. Next isolate pre-contact velocity on light keys and sustained travel on heavy keys with more independent fixtures before considering a calibration-based rule. Keep digit48 and time78. No Eb5 addition or complete bar 13. Stock 142 was not replayed.

## Reproduction

From training with native MuJoCo, choose new output paths. The original directories under artifacts/reduced18 are immutable evidence.

~~~powershell
python -m openhand_rl.descent_screen chainReplay impact digit48_46 digit48_54 soft48_46 soft48_54
python -m openhand_rl.descent_screen devReplay impact sustain48_46 sustain48_50 sustain48_54 soft48_50
python -m openhand_rl.descent_screen firstReplay twoProbe stageA_46 stageA_50 stageA_54 stagePre_46 stageLoad_46
python -m openhand_rl.descent_screen trimReplay twoProbe shortA_46 shortA_50 shortA_54 shortPre_46 shortLoad_46
python -m openhand_rl.descent_screen blindReplay blindProbe shortA_46 shortA_50 shortA_54 shortPre_46 shortLoad_46 shortB_46 shortB_50 shortB_54
python -m openhand_rl.descent_screen playReplay blindPlay soft48_46 soft48_50 soft48_54 sustain48_46 sustain48_50 sustain48_54
python -m openhand_rl.key_chain_audit chain.csv chain-dev sustain-dev sustain-fresh
python -m openhand_rl.impact_audit music.csv chain-dev sustain-dev sustain-fresh
python -m openhand_rl.probe_audit probes.csv two-dev two-trim two-blind
python -m openhand_rl.staged_signature signatures.json two-dev two-trim two-blind
python -m pytest -q (Get-ChildItem tests/test_reduced18*.py).FullName
~~~

408 tests passed. Local incremental prerequisite 437bd39c0558cfbacfc145e0aca1803982e01b91.
