# D4 continuity and F4 readiness at 900 ms

Baseline ease from 9057348. Opt-in dfhold from 74ef537 retains the
4.4 mm M1 drum, 18 current commands, G4 ease and rollback2. The mixed
budget remains 0.675 A for M1/3/5/7/11/12/18 and 0.5 A for the others.
These are model limits only. All acceptance and contact checks unchanged.
Changes are manually screened waveforms with no learned weights.

## Reproduction and development

Original 20311403 stackLo jitter Direct D4 and 20311402 stackLo jitter
Direct F4 replayed exactly for contacts, events, frames, motor and drive
reports. The new D4 trace mirrors the G4 evaluator, invisible to the
policy. Positive signed distance means separation.

* D4 had two contact spans with one missing 0.5 ms sample at 1453 ms.
  The largest signed gap in the 1450–1480 ms window was +0.00323 mm.
  Softening by 12 mA before gain still left a gap. Stronger reductions
  restored contact but delayed onset on a different development seed
  (20311214) to 1474–1483 ms, outside the original 20 ms tolerance.
* dfhold changes M1 only after semantic D4 permission. Before the existing
  0.88 drive gain, subtract a 24 mA pulse starting −96 ms with 25 ms rise,
  fading from −64 over 23 ms. Add a 25 mA pulse starting −40 with 19 ms
  rise, fading from −10 over 30 ms. Actual peak corrections are −21.12
  and +22 mA. They overlap briefly. Identical release clocks. At 20311403
  first closure fell from 732.4 to 682.3 mm/s, signed gap maximum became
  −0.0467 mm and onset moved from 1447 to 1451.5 ms. On 20311214 onset
  was 1469 ms, **only 1 ms inside** the late boundary.
* F4 20311402. With the final usable packet at 3104 ms, captured 3060 ms,
  the thumb was at −9.75 px Direct and −9.875 RGB against −1.7. Both
  missed the strict absolute error below 8 px. The candidate augments
  the existing optical lag correction on M9 by up to −6 mA from 260 ms
  before F4, rising over 30 ms and fading 170–120 ms before F4. Lag
  derives from the three visible inactive fingers in the accepted front
  view at 2940 ms. The full three-view semantic strike veto remains.
  Both providers then measured −9.375 px (0.325 px inside). No use of
  true joint, key, tension or contact state or relaxed permission.
* Both original failures passed the entire sustained scale with dfhold
  on both providers. Treat these as development results. Saved exploratory
  cases include unsuccessful dsoft, dpush, dfearly, dfgentle and unbalanced
  pulse timing. The earliest reports predate additive profile definitions.
  Report hashes are written at completion.

## Offline calibration

The [blank survey](../mechanical/cable_module/survey.csv) and
[usage notes](../mechanical/cable_module/survey.md) accept paired branch
gauge values, not simulated feedback. The tool checks repeated approaches
in both directions and reports repeat SD, load imbalance, directional
difference and measured common change per quarter turn. It assumes the
existing 0.75 mm pitch. No new hardware, calibration constants, gauge
readings or purchasing decisions. Only synthetic tests were run.

## Holdouts, subsequent development and scope

The first held-out comparison paired ease and dfhold on 20311500 reference
20 ms, 20311501 stackHi 40 ms, 20311502 stackLo jitter and 20311503
stackLo 40 ms with Direct and RGB. Both sustained 6/8. On 20311502
Direct, ease was 20.5 ms late at D4, dfhold 31 ms late with 136 ms hold.
That fixture then became development data. The 32 matched identity
losses per profile on 20311502/04, stackLo jitter, were 12/32 clean
for each, including 13 post-loss onsets and eight new contacts (possible
overlap). This does not show safety gains over the old 11/32 on other seeds.

Second candidate dfmix at 4bb0084 retains the F4 adjustment. It advances
the D4 rise 3 ms only after readiness and changes the positive recovery
pulse from 25 to 60 mA before gain. Peak M1 demand of 0.5368 A exceeds
the 0.5 A 2804 screening assumption. Do not transfer to that motor
without current and thermal qualification. The 20311502 development
onset came at 1468.5 ms Direct, only 1.5 ms inside tolerance. The
alternative df65 needed higher peak current for the same onset.
Preserve dfhold separately. No timing tolerance or beat changes.

## Final paired evidence

[163 trial rows including failures](../artifacts/reduced18/df-results.csv).
dfmix sustained the three former failure fixtures 20311402, 20311403 and
20311502 with both adapters. These are retests. In the independent set,
20311510 stackLo jitter, 20311511 stackHi 40 ms and 20311512 reference
20 ms, both ease and dfmix sustained 6/6. The six runs represent three
fixtures with paired providers. No evidence of higher general success
rate from this set. dfmix recorded 48 actual on/off pairs, D4 onsets
1449.5–1461 ms, F4 3255.5–3259.5 ms, minimum gap 2.721 mm, maximum
force 1.724 N and M1 reaction 38.7154 mNm. All remain simulated.

For 20311510 Direct jitter, both profiles latched all 16 losses, only
5/16 clean for each. Eight had new note-ons and five had new contacts
(overlap possible). F4 at 3196 ms produced new contact and 3239 ms a
new note. Neither caused a collision or stuck key. These data are
separate from the previous 11/32 and dfhold's 12/32. Arbitrary-phase
stopping remains unresolved. Do not promote dfmix or increase tempo.

## Reproduction

From training, use a fresh directory for each command. Mixed limits,
no extra sensor flags, no changed camera calibration.

    python -m openhand_rl.route_screen df-regFrgb --seed 20311402 --base stackLo --delay jitter --guard --budget mixed --rgb --paths dfmix
    python -m openhand_rl.route_screen df-regDrgb --seed 20311403 --base stackLo --delay jitter --guard --budget mixed --rgb --paths dfmix
    python -m openhand_rl.route_screen df-newlo --seed 20311510 --base stackLo --delay jitter --guard --budget mixed --paths ease dfmix
    python -m openhand_rl.axis_faults df-mixloss --seed 20311510 --profiles ease dfmix
    python -m openhand_rl.df_report .

The report reads df-* folders into a new df-results.csv. The F4 raw
error column is the best reported front sighting in the timing window.
The actual permission still requires tracker and multi-view coherence.
A single contact span does not imply a successful note. Use strict for
undisturbed trials, clean for deliberate losses. Loss is injected at a
real packet receipt nearest each 50 and 10 ms pre-onset target.
