# La Candeur • return to m3 and m4

Source remains the [Benoît aîné historical edition, plate 410 B, printed page 2](https://s9.imslp.org/files/imglnks/usimg/3/3f/IMSLP888592-PMLP7983-burgmuller_25_etudes_op.100.pdf#page=3). Re-read the two rightmost measures of system one at enlargement. Unchanged la_candeur_v1.json. All entries below are eighths. Parentheses indicate inferred fingering.

| Measure | Treble staff | Fingers |
| --- | --- | --- |
| 3 | G5 E5 D5 C5 B4 C5 E5 F5 | 5 (3) (2) 1 2 1 3 (4) |
| 4 | G5 E5 D5 C5 B4 C5 D5 E5 | 5 (3) (2) 1 2 1 (2) (3) |

The index plays the lower B4 between two thumb C5s. The detached drill translates the whole hand left and back after release. This demonstrates pitch order and fingering only. It does not establish a physical overpass with simultaneous finger overlap, legato, dynamics or full-tempo playing. Prior octave thumb-under scoring is untouched.

## Frozen track policy c95759e

Single fixed C4–G6 layout with no reset. 900 ms/eighth, 160 ms detached target, same ±20 ms timing and hold checks, release audit and continuous contact. Same 18 motor requests and mixed caps, stage2 transmission, SSI model. No learning update. The arm uses timed shoulder yaw and wrist deviation ramps with extra thumb lift during return. A 220 mA shoulder pulse with counter-pulse and wrist motion makes the B4 excursion. Bound lateral trim at B4 and returning C5 to 12 mA. No joint or key measurement enters the policy.

For the first C6 and returning G5 the controller uses coherent triangulation for marker availability and the primary view for signed horizontal pixels. At capture 7540 and 14720 ms it estimates little-finger velocity over the preceding 40 ms and projects through packet age plus 40 ms. A maximum 28 mA M8 correction plus up to 140 mA M18 braking limits D6 overtravel. A bounded −10 to +14 mA M8 correction helps the return. Raw strike readiness stays mandatory. The 50 Hz aligned clock and calibrated view are assumptions. Missing scheduled estimates latch a fault past 45 ms. This is no guarantee of physical stop. Raw config.capture_feedback maps capture ms to receipt ms, x pixels, pixels/ms, projected pixels.

Development folders rt-cross, adjust and flat retain overshoot into A4, identity loss, collisions and missed C5 permission. rt-back hit F5 and an unwanted thumb contact. rt-flatback completed 18 with only 0.55 mm minimum modeled gap. rt-edge hit D6, rt-stop added wrist braking. rt-level passed 2/3 on m3. Some development runs overlapped file edits, so source digests taken at completion are insufficient to identify their loaded revision. Use the frozen track cohort for replay. rt-isolated m3–4 passed 16/16 pairs. rt-severe revisited two earlier stackHi 40 ms fixtures through note nine, both passed. These were development cases. rt-four seed 20312300 passed 32 pairs. Sampled wrist x went from +66.0 mm at 14.0 s to +7.0 at 14.9 s and −21.4 at 18.5 s, then +1.4 at 19.4 s. Evaluator only.

### Fresh track (open front unless specified)

| Seed | Fixture and delay | Correct pairs / contact spans | Missed cue numbers | Hold ms | Worst event ms | Peak N | Min gap mm |
|---|---|---|---|---|---|---|---|
|20312310|reference 20|32/32|none|148.5–164|14.5|1.700|5.36|
|20312311|reference 20|30/30|22,30|157.5–170|8|1.676|4.90|
|20312310|stackHi 40|31/31|17|149.5–164.5|13.5|1.753|3.51|
|20312311|stackHi 40|27/27|17,21,22,29,30|159–170|8.5|1.682|3.13|
|20312310|reference 20 with rail|32/56|collision|146–164|16.5|1.717|5.72|

Elapsed error and hold summarize registered pairs only. Every missing cue failed visual readiness. Cue 17 is returning G5, 21/29 are B4 and 22/30 the following C5. Worst stacked seed had horizontal errors of 18.0, 14.5 and 11.3 pixels in the G5 gate. No D6 contact in these trials. All five peaked at 0.640 A without clipping or slack. Both stackHi cases failed. The assumed front case caused 24 extra contact intervals. Physical clearance of the case, static lift and safe vertical unloading remain required. No under-edge escape or fault qualification.

### Opt-in lead bd64305

Same visual brake, with additional timed pulses of up to 118 mA on wrist return, 55 mA on B4 approach and 31 mA of thumb opposition as C5 approaches. No acceptance change. 20312311 is now development data. Fresh 20312320–21 reserved separately. Both earlier 20312311 failures passed on replay with lead. Separate fresh results follow. Same two seeds paired across conditions, so four runs span just two unique physical randomizations.

| Seed | Fixture and delay | Pairs / spans | Holds ms | Worst error ms | Peak N | Gap mm |
|---|---|---|---|---|---|---|
|20312320|reference 20|32/32|146.5–160.5|17|1.676|5.32|
|20312321|reference 20|32/32|160.5–174|12.5|1.793|4.99|
|20312320|stackHi 40|32/32|147–160.5|16.5|1.806|3.64|
|20312321|stackHi 40|32/32|161–174.5|12|1.630|3.09|

All four trials passed the existing gates with no collision, D6 brush, line slack or clipping. Peak 0.640 A. Small paired feasibility result only. No speed increase. Check a wider set of key loads and camera offsets before proceeding to m5–8.

Separate lead rail test 20312320 failed. 30 pairs, 52 total spans, rail collisions, missing C5 cues 22 and 30, peak 1.710 N, worst registered error 17.5 ms, holds 144.5–160.5 ms, zero slack and clipping. No claim about real case dimensions.

### Reproduce

Run in training, using unused directories. The summary helper counts matching key pairs in each cue window separately from total contact spans and reads the original strict verdict.

```powershell
python -m openhand_rl.semantic_candeur isolated --start 3 --count 16 --policy track --seed 20312300
python -m openhand_rl.semantic_candeur four --count 32 --policy track --seed 20312300 20312310 20312311
python -m openhand_rl.semantic_candeur stack --count 32 --policy track --seed 20312310 20312311 --base stackHi --delay 40
python -m openhand_rl.semantic_candeur rail --count 32 --policy track --seed 20312310 --rail
python -m openhand_rl.semantic_candeur next --count 32 --policy lead --seed 20312311 20312320 20312321
python -m openhand_rl.semantic_candeur nextstack --count 32 --policy lead --seed 20312311 20312320 20312321 --base stackHi --delay 40
python -m openhand_rl.semantic_candeur leadrail --count 32 --policy lead --seed 20312320 --rail
python -m openhand_rl.candeur_audit isolated four stack rail next nextstack
python -m pytest -q (Get-ChildItem tests/test_reduced18*.py).FullName
```
