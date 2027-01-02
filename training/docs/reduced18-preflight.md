# D5 spacing and held G5 load study

## Scope and limits

This follows reduced18-index.md. The opt-in long transmission and passive balance, 7 mm mounting, physical case/bed, mixed 18 SSI motor caps and three-view direct semantic observations are unchanged. No changes to the 1851 BnF score fixture, physical contacts or evaluator. D5 is scheduled at 6800–7700 ms. The separate loaded drill schedules G5 at 5000–8600 ms and omits Eb5. Times refer to modeled weighted key events. Original ±20 ms event and hold tolerances, 1 mm pad, 4 N force, .005 rad joint excess, single continuous span, no wrong contact, clipping, slack or collision still apply. All profiles here are hand-designed and unvalidated on hardware.

## Optical approach

Before D5 permission use three consecutive synchronized survey frames 20 ms apart. Difference the middle-minus-index 3D marker vectors over 40 ms. Limit each relative velocity component to ±0.1 mm/ms. Forecast separation at receipt plus 45 ms. M4 spread increases smoothly over 22 to 16 mm predicted spacing, capped at 19 mA extra and 0.27 mA/ms slew. A stale cue decays the spread correction. This is a marker target, not a physical guarantee of clearance. Raw image permission and existing index depth and height checks still gate flexion. No plant signals are used for feedback.

spaceD retains softD attack. earlyD adds up to 5 ms lead from the 6540 ms observed height, descent and fore-aft position. The initial pickup and fall exposures move from 6620/6660 to 6600/6640. easeD adds extra speed braking. phaseD and rollD also advance the existing 55 mA settling ramp by up to 10 or 18 ms respectively, gated by the fall estimate. At 40 ms transport the 6640 observation plus 2 ms allowance is actionable at 6682, 30 ms before reference peak compression in the development rollD run. The change to settling acts later than the first compression. The M1 peak remains 0.50 A. Peak alone does not bound heating.

## Paired development and first freeze

20315000 crossed reference and stackHi with 20 and 40 ms. Previous softD 2/4. spaceD, earlyD and easeD each 2/4. phaseD 4/4 but up to +19.5 ms onset error. rollD 4/4, +7 to +10.5 ms and 902.5–906.5 ms holds. Minimum interdigit gap .9723 to 2.638 mm. Frozen at 797d31d before new seeds 20315100/01. These are two independent seeds with four conditions per seed.

| First fresh screen | Strict | Onset error ms | Actual hold ms | Worst pad mm | Min gap mm |
|---|---:|---:|---:|---:|---:|
| softD | 5/8 | +4.5 to +22 | 891.5–908.5 | 1.01252 | 1.431 |
| rollD | 5/8 | −12 to +13.5 | 900–924.5 | 1.00316 | 3.324 |

softD failed two late and one penetration case. rollD failed three holds, one also above pad limit. Both had eight actual D5 pairs. Sparse git archive replay of 797d31d using training/openhand_rl and dist matched complete trial rows except elapsed_s and provider_s for 20315100 reference 20 (pass) and 40 (fail). Three legacy spacing tests initially shared the new suite filename. dc6808b restores them unchanged alongside the new independent tests.

## Held upper voice

Development only, same 20315000 matrix. Use time78 G5 alignment, pickup and return plus the softD front lane. This changes both applied loads and support/registration timing. It cannot identify pure mechanical displacement from load alone. At 6540 ms observed index x was −45.22 to −43.37 mm against the −23.5 mm target. Each G5 press occurred at 5014–5019 ms. The index was denied on every trial. Withdrawal released G5 at 6767.5–6768 ms, well before 8600. No D5 onset or wrong note. All four had wrist pull slack beginning at 5762–5763 ms and joint excess up to .006342 rad.

carryD adds up to 100 mA wrist relief and up to 52 mA optical M2 correction with 0.15 mA/ms slew, plus M4 spacing. Slack disappeared. At 6540 ms x was still −38.97 to −37.04 mm. Index and middle pads collided in all four before admission (worst overlap .1142 mm). Joint excess reached .006362 rad. G5 again ended early. Reject both 0/4 drills. Do not proceed to three-note entry. Next investigate coordinated palm yaw and M4 prepositioning well before 6.3 s. The load path needs to shift both fingers without using the held little finger as a pivot against the key. Safety after optical abort remains unresolved.

## Second freeze

exitD was fixed at d9bdca4. It advances only the M1 release ramp by 8 ms to offset the observed +12.5 to +13.5 ms release delay. No target clock change. The 20315100/01 runs are now development. New seeds 20315200/01 are reserved for the second paired comparison.

exitD passed 7/8 reused cases. Reference40 seed 20315100 still reached 1.00316 mm. Independent second screen rollD 0/8 and exitD 0/8. Both reached actual D5 on and off in every trial, with onset 16–32 ms early, six onset violations and five cases with interrupted spans per profile. In 20315200 reference20 two missing 0.5 ms steps at ticks 13516 and 13527 split the contact into three before the single onset at 6768 ms. No debounce. Release errors fell from +12 to +12.5 ms to +4.5 to +5 ms. Holds shortened from 928–944 ms to 921–936.5 ms, still all too long. Worst exitD compression .97883 mm, peak 2.248 N rounded up, joint excess below .00196 rad, peak M1 .50 A, M1 RMS below .141 A, minimum all-axis modeled current reserve 17.14 mA. Minimum gap 2.9466 mm, case clearance above 10.36 mm. No clip or slack.

The 20315101 and 20315200 reference20 rollD trials have projected index positions (−23.78,45.56,32.97) and (−23.80,45.76,33.07) mm relative to the surveyed plane at the 6640 cue, with descent 17 and 11 mm/s. Yet onsets differ by 45.5 ms. Offline downweights are 52.24 and 46.30 g with different stiffness and offsets. This is an association across fixtures. The optical cue alone does not separate key resistance, line elasticity and local geometry. Next test low-speed calibration of the actual installation using visible key movement relative to fixed reference dots under a known bounded current ramp. Keep any estimated response separate from the hidden simulator parameters. Do not use a seed lookup.

Original softD on the same second screen passed 4/8, all 20315201. Worst early onset 24 ms, minimum gap 1.160 mm. Across the two independent screens softD passed 9/16 versus rollD 5/16. Retain the baseline. Separate preflight spacing from the attack advance in future tests. Across 76 trials there were 68 simulated D5 pairs and eight interrupted G5 pairs, zero wrong-key spans, four interdigit collision trials. The 35 strict successes include reused fixtures and development variants. They are not a reliability estimate. Final reduced18 suite 386 passed.

## Reproduction and archive chain

From training, supply unused output directories. The CSV includes all trials including development failures. The pre-held run used the hold13 composition before adding isolated spacing and timing profiles. Source digests are in each raw JSON. No changed time78 entry13 settings or stock white-key defaults. Prior exact 142-pair stock and case regression remains documented in reduced18-rebound.md. No new 142-pair run on either installation. No simulation evidence of full bar 13 or hardware safety.

```
python -m openhand_rl.descent_screen held prehold softD
python -m openhand_rl.descent_screen spacing pre spaceD earlyD easeD
python -m openhand_rl.descent_screen phase pre phaseD rollD
python -m openhand_rl.descent_screen carry prehold carryD
python -m openhand_rl.descent_screen paired preval softD rollD
python -m openhand_rl.descent_screen release preval exitD
python -m openhand_rl.descent_screen independent preexit rollD exitD softD
python -m openhand_rl.preflight_audit report.csv pre-held index-space index-phase pre-carry index-verify index-release index-exit index-exitref
```

Use existing d34119b history plus TonyBot-index-from-d34119b-3c2fa00.bundle (SHA256 2F0820F968F9C6A216BAB1F863ABE2905F05EEDD85E4FBEAFA85E67510CC365C), followed by this round's preflight increment requiring 3c2fa00d7fb554430c6f33b563898e89f260d150. No duplicated cumulative archive.
