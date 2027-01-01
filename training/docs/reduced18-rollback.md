# F4 rollback and stored energy, 900 ms

Keep the 05ad404 lateral controller and the 4.4 mm M1 insert as reference.
Opt-in rollback2 is an F4 fault mitigation candidate. No safe-stop claim.
No speed increase. The model still has 18 current outputs, three-view
semantic input, no additional encoder or force inputs. Timing, clearance,
continuous contact, loss and release gates are unchanged. All late
contacts and onsets remain failures, including in the diagnostic cases.

## Failure and change

The original retract saved prepare(t) during the attack. At 3240 ms in
20311212, the stored support target still contained +114/81/38 mA on
M13/M15/M17. The thumb corrections were added to an endpoint changing
with the attack phase. The original thumb pressed F4 again after release
and later reached G4. The original 3195 ms loss instead collided with the
middle finger after a new F4 touch.

rollback_1 uses a 50 ms smooth current transition from the previous
command toward −24 mA thumb flexion and −180 mA thumb abduction, with
support currents fading to zero. M9/M4/M2 receive relative offsets
−31/−69/−17 mA and M3 adds 15 mA lift. The latched receipt phase
selects this response only in the final 95 ms before planned F4.
rollback2_1 changes the transition to 27 ms for losses more than 60 ms
before F4 within that window. This concerns the thumb and support group.
The rejected M1 fast stop stays disabled. No pose or contact feedback.

The 50 ms version removed collision and stuck contact on both old cases,
yet the 3195 loss touched F4 at 3207 and the 3240 loss triggered F4 at
3254, then released at 3325.5 ms. Both failed. On 20311300 Direct at
3160/3180/3200/3220/3240 ms the original contained 1/5, 50 ms contained
2/5 and introduced a new 3180 touch. Width selection on the first two
phases restored both in the full trials (back-width). These are development
data. The fork search is only an early rejector. Its diagnostic mode tracks
what happens after a first touch, which cannot earn a strict pass. The
full evaluator is authoritative.

## Energy screen

All three stiffness cases use the same 20311212 stackLo jitter stream and
original rollback. Perturb only six ideal thumb line rates at fixed
3/3/4.5 N paired preloads. This is a sensitivity test of a potential line
or series spring change. No identified materials, real thumb housing route,
hysteresis or durability model. Each nominal run sustained, all three
3240 losses still sounded and left residual contact.

|Rate factor|Line energy mJ|Above neutral mJ|F4 depth mm|Down speed mm/s|
|---|---:|---:|---:|---:|
|0.90|52.822|20.941|4.211|211.3|
|1.00|46.313|17.620|4.299|208.9|
|1.10|41.197|15.112|4.322|205.0|

Evaluator samples before integration every 0.5 ms from 3100 through
3500 ms. Line energy sums k times positive extension squared divided
by two. Excess subtracts the neutral preload energy. At nominal 3240 ms
the pad stores 0.266 mJ and three thumb rotors have 0.005 mJ kinetic
energy using the assumed rotor inertia. The key already moves downward.
This partial inventory cannot establish how much energy reaches the key.
Neither changing stiffness nor correcting the terminal currents prevented
the late note. The 4.4 mm reel and 820 mm M1 housing remain unchanged.
See [reel](reduced18-reel.md) and [current limits](reduced18-axis.md).

## Fresh checks

[78 full outcomes](../artifacts/reduced18/back-results.csv) include the
development cases. Mixed caps 0.675 A for M1/3/5/7/11/12/18, 0.5 A for
the rest. No hardware qualification. All aborts failed musical acceptance.

* 20311301 stackHi 40 ms, Direct, five F4 receipts from 3160 to 3240
  in 20 ms steps. Baseline 1/5 clean, rollback2 3/5. Collision cases
  fell from one to zero and unreleased cases from three to zero. Both
  new failures count: touch after 3200 and note after 3240. Matched RGB
  at 3180 and 3240 gave 1/2 clean for each. The new version released the
  late key and avoided recontact, yet still sounded F4.
* 20311302 stackLo jitter 35–45 ms Direct, two actual receipts per note
  closest to 50 and 10 ms before onset. Original and rollback_1 each
  7/16 clean and eight post-loss onsets. Cases with new contact fell from
  three to two. The one collision and one unreleased case disappeared.
  F4 receipts 3200/3237 lie in the identical 50 ms branch of both variants.
  The full matrix ran rollback_1, not a second independent rollback2 run.
* No-loss rollbackbase_1 and rollback_1 were paired with Direct and RGB
  on 20311300 reference 20 ms, 20311301 stackHi 40 ms and 20311302
  stackLo jitter. All 6/6 per profile registered the sequence and passed
  timing, but only 4/6 sustained. G4 had a missing contact step at 4162 ms
  Direct and 4162.5 ms RGB on stackHi. The rollback change runs only
  after an abort. Preserve this nominal failure for the next round.

## Reproduction

From training, use new output directories for every invocation.

    python -m openhand_rl.route_screen back-widthfresh --seed 20311301 --base stackHi --delay 40 --guard --budget mixed --paths rollbackbase_1 rollback2_1 --loss 3160 3180 3200 3220 3240
    python -m openhand_rl.route_screen back-faultrgb --seed 20311301 --base stackHi --delay 40 --guard --budget mixed --rgb --paths rollbackbase_1 rollback2_1 --loss 3180 3240
    python -m openhand_rl.route_screen back-normal --seed 20311212 --base stackLo --delay jitter --guard --budget mixed --paths rollbackbase_1 rollbackbase_0.9 rollbackbase_1.1
    python -m openhand_rl.axis_faults back-jitter --seed 20311302 --profiles rollbackbase_1 rollback_1
    python -m openhand_rl.rollback_report .

The reporter reads back-* folders and requires a fresh output CSV.
rollback_forks takes an output JSON path followed by strict, diagnostic,
peek, slow, neutral, fixed or width. Early fork arrays predate the extra
first-touch field. Forks omit full electrical and sustained checks. Full
reports retain module hashes as recorded at completion during additive
development. Source 05dde57 includes the experimental profiles.
