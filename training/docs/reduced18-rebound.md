# M7 return and M8 lateral clearance, right-hand measure 13

A bounded, manual control screen on the same long 18-current simulator. G5 little 5000–8600 ms, E flat middle 5900–6800 ms, historical 1851 Paris BnF score, 900 ms per eighth, isolated overlap only. Fixed shoulder, 7 mm installation, passive balance, actual simulated weighted keys, rail and bed. Native synchronized camera semantics only. All existing gates retained including ±20 ms events and holds, one continuous pad span per attack, 4 N force, 1 mm compression, 0.005 rad limit tolerance, no wrong contact, no clipping and no slack. No physical qualification or new training weights.

## Separation on the previously failed fixtures

Seeds 20314702 reference and 20314703 stackHi crossed with delays 20/40 ms. All four pairedG runs exactly reproduce the original datum-new events, spans, faults, drive summary and worst joint excess. At e68785e, sparse independent source replay of 20314702 at 20 ms reproduced the pairedG failure and guard78 success apart from runtime. Read-only rebound samples every 0.5 ms in the approach and release windows are [time ms, requested M7 A, applied M7 A, little_bend2 signed distance from lower joint bound in rad, joint velocity rad/s, generalized passive Nm, generalized constraint Nm]. The last two are total simulator contributions on this coordinate. They do not identify a single spring or pure stop force, and are never policy observations.

|Profile|M7 extension relief|Extra M8 trim limit|Strict|Worst little lower-bound excess during release|Spans on 20314703 at 40 ms|
|---|---:|---:|---:|---:|---:|
|pairedG|0|0|1/4|0.005086 rad|10|
|ease7|42 mA|0|3/4|0.003259 rad|10|
|guide8|0|12 mA|1/4|0.005086 rad|2|
|guard78|42 mA|12 mA|3/4|0.003262 rad|2|
|brake78|68 mA|18 mA|3/4|0.001888 rad|2|

The sign convention is positive flexion. Add a smooth M7 pulse starting 31 ms before the scheduled end, rising in 43 ms, fading from +24 to +129 ms. At 20314702 reference20 the original minimum was −0.005086 rad at 8628.5 ms under −50 mA. With ease7 it became about −0.00326 at 8630.5 ms with about −8.4 mA. In 8600–8655 ms the peak positive rebound velocity fell from 1.875 to 1.240 rad/s on the full 0.5 ms sample grid. Maximum positive constraint torque fell from 4.96 to 3.05 mNm. The original G5 off at 8602 ms was preserved. The stronger relief briefly reverses into net flexion, with a later small excursion as it returns to inactive drive. No requirement to add a motor or change a spring.

M8 uses the last coherent little-marker pair 40 ms apart, component speed clipped to ±.06 mm/ms extrapolated only to receipt. Capture age must be ≤45 ms, receipt age ≤30 ms. During 5500–6990 ms a small outward bias and a larger correction toward the surveyed white centre are weighted by rearward depth and low visible height. Extra trim changes at most 0.22 mA per 1 ms request. On 20314703 stackHi40, first F sharp touch at 6141 ms and seven subsequent spans disappeared under guide8 and both combined profiles. Little marker X at 6200 ms went from 45.79 to about 46.00 mm. That small observed difference is below any defensible physical clearance guarantee. All five still had a 23.5 ms late onset and a 21 ms hold shortfall on this fixture.

## Delayed pickup and loss

time78 starts from guard78. With confirmed optical admission and valid pairedG descent cue it adds up to 17 mA for a delayed approach, smooth from age 20 to 40 ms. It starts 72 ms before onset, after receipt plus 2 ms, rises in 18 ms and fades from −2 to +41 ms. No change to the score or off waveform. Matched development 4/4, worst event 18 ms, hold error 15.5 ms. Peak .66198 A leaves .01302 A before the modeled .675 A cap. RMS .29573 A is for the full simulated run only.

The two faults remove the little marker in all three views at 4840 and 4880 ms, detected 40 ms later. No touch means no contact interval at or beyond detection, including an interval already underway. No onset is counted separately. Every interruption is a musical failure. No pose, contact, force or future state in withdrawal. Use the latched last commands. In guard78/brake78 M7 goes to −120/−190 mA over 18 ms, returning to −50 mA from 36 to 104 ms. Preserve arm currents for 35 ms then taper over 150 ms. time78 instead reaches −25 mA in 50 ms, then −50 mA from 75 to 195 ms with a 75 ms support fade. None assumes active gravity cancellation. All use the existing driver.

All 16 loss trials had zero onsets. At detection 4880 ms, all eight avoided physical touch, but brake78 exceeded joint tolerance once. At detection 4920 ms all eight touched G5, first contact 11.5–12 ms later. Both aggressive variants exceeded joint tolerance on both late trials, worst .011116 rad. Baseline exceeded it once. time78 had zero joint failures across four loss trials, but late G5 contact lasted about 33 ms. It does not deliver a safe stop. Do not infer an exact last stoppable instant from two detection points.

## Frozen fresh results

Freeze time78 at 6c3a68e with no subsequent overlap tuning. Compare on identical seeds 20314800–03, alternating reference and stackHi, each at both 20 and 40 ms. These are four independent fixture seeds. Both controllers passed all eight trials each. Each controller produced 16 physical press/release pairs with 16 spans. No wrong contacts, recontacts, command clips, line slack or case strikes. This is a tie on strict success. The improved release margins come at a cost in peak current.

|Controller|Worst event/hold error ms|M7 peak / max trial RMS A|Joint excess rad|Little lower excess rad|Pad mm|Peak force N|Min digit/case mm|
|---|---|---|---|---|---|---|---|
|pairedG|12.5 / 10.5|.64545 / .29548|.004759|.004759|.9522|2.461|6.872 / 9.865|
|time78|8 / 9.5|.66245 / .29575|.003979|.003284|.9522|2.447|6.866 / 9.955|

The new peak leaves only 12.55 mA before the assumed .675 A limit. It is not justified as a hardware rating. Keep original default. The monitored line peak <28.54 N here does not reduce the earlier planning basis of 28.54 N per branch and 57.08 N per ideal reversal before design factors. The previous unrelated 142-pair stock fixture ran from e68785e with 284 events, 142 spans and the complete installation report identical to steady-guard. File digests are collected on output, after later opt-in code was added during the stock run. Use e68785e for the loaded stock code. No claim that the new assembly has played all 142.

## Reproduction

The 56-row CSV covers the overlapping notes and loss trials, not stock or D5. Only the five-profile development comparison and two aggressive reversal trials use e68785e. All others use 901eb15 or newer. Raw archives include all outcomes. Endpoints of contact intervals are inclusive 0.5 ms solver ticks. Use unique output directories with the native environment from training.

```
python -m openhand_rl.descent_screen dev return pairedG ease7 guide8 guard78 brake78
python -m openhand_rl.descent_screen earlier abort pairedG guard78 brake78
python -m openhand_rl.descent_screen timed return time78
python -m openhand_rl.descent_screen shallow abort time78
python -m openhand_rl.descent_screen fresh check pairedG time78
python -m openhand_rl.candeur_duet stock --seed 20312711 --base stackHi --segment complete --shape return
python -m openhand_rl.rebound_audit audit.csv
python -m openhand_rl.candeur_duet front --pose long --seed 20313820 --segment index13 --shape laneC d5a d5b d5c d5d
```

Independent sparse replay from 6c3a68e reproduced both fresh 20314803 stackHi40 records exactly apart from runtime counters. The mechanical changes here are zero. All benefits come from current scheduling on the existing experimental assembly.

## Separate index D5 drill

Seed 20313820 reference20. Fixed surveyed D5 at 6800–7700 ms. No simultaneous upper voice and no credit for a complete bar. Native index13 optical authorization, y ≤46 mm and z ≥64 mm retained. laneC showed 1772 slack steps starting at wrist pitch pull and four pad spans. d5a/b applied +65/100 mA of wrist drive relief after permission. Both had 51 slack steps starting at the index flex return, three spans and excess pad compression. d5c/d broadened the index pickup to 154 ms and reduced slack to 33 steps each, with penetration .954/.941 mm, but six spans and 922 ms holds. Counts are raw solver steps, not necessarily one continuous stretch. d5e–h retained +100 mA wrist relief, reduced flexion gain to .46–.495 A, used 154 or 178 ms ramps and began the release ramp 10 ms earlier. These change actuator scheduling only.

```
python -m openhand_rl.candeur_duet frontLow --pose long --seed 20313820 --segment index13 --shape d5e d5f d5g d5h
```

All four low-load runs avoided slack. d5e was on time but had one missing 0.5 ms solver sample at step 13626. d5f/g were late. d5h produced no note. d5i/j/k/m keep d5g and add 26–55 mA transient settling support after the initial approach. All four registered one pair with a single contact interval, no slack and 0.785 mm maximum penetration, but were 38.5–48 ms late. Finally d5n/p/q schedule d5m pickup and the start of settling 19/26/33 ms earlier, always conditional on actual optical readiness. Restore the original release ramp. No command occurs before permission.

```
python -m openhand_rl.candeur_duet frontSettle --pose long --seed 20313820 --segment index13 --shape d5i d5j d5k d5m
python -m openhand_rl.candeur_duet frontClock --pose long --seed 20313820 --segment index13 --shape d5n d5p d5q
```

At 9f1cd3d only d5q passed among the 16 development cases, with onset +16.5 ms, off +12 ms, hold 895.5 ms, one continuous span, peak force 1.823 N and compression .7808 mm. Sparse replay of d5p timing failure and d5q success matched apart from runtime. Frozen d5q on two previously unused seeds 20314900/01 paired reference20 and stackHi40 was 0/4. Each had one D5 press and release with no slack. Onset delays 25–61.5 ms, holds 850.5–887.5 ms. Both stress runs also touched C5 with the index without sounding it. These four cases do not isolate latency from mechanics. Do not promote. The next step is loaded index centering and descent variation, not a full-bar claim. Use reduced18-rebound-d5-final.csv for all 20 D5 records. The full 375-test reduced18 suite passed.

```
python -m openhand_rl.candeur_duet frontFresh --pose long --seed 20314900 20314901 --base reference stackHi --segment index13 --shape d5q
```
