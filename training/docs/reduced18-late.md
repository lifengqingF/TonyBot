# D5 loaded travel while retaining the G5 upper voice

This is the held pair drill, not a complete score passage. The 1851 clock, 18 axes, 7 mm mount and case, stage2 reference, 4.8 N preload, coastA governor, mixed caps, split M7 and all original physics gates are fixed. Engineering acceptance also requires absolute M1 reaction <=40.5 mNm. G5 is due at 5000 ms for 3600 ms and D5 at 6800 for 900. No onset or release targets were shifted. No tuning by load, seed, contact, force, depth or future frames. Manual current shaping only.

## Identifiability

Reuse g7-fresh and g7-loads, 20316500/01 with 20 and 40 ms transport. In each matched triplet D5 first contact was identical at 6717.5–6720 ms. The travel from contact to interpolated 7.5 mm crossing was 66.889–73.764 ms at 46 g, 80.550–90.291 at 50 g and 103.718–118.012 at 54 g. Registration follows in the same half-ms tick. These are offline labels. No audio delivery test.

The observed index marker height at capture 6720 was identical across loads per condition. At 6740 the light range was 45.21–48.38 mm vs heavy 45.49–48.61. Within the 20316500/40 triplet the medium and heavy readings differed by only 0.030 mm. These observations arrive at 6760/6780. Later frames can show divergence but the 6780 frame at 40 ms arrives at the last permitted registration instant. This does not establish a general load classifier. Use only the existing visual admission, accepted approach, and a recent coherent motion observation (capture age at receipt <=45 ms, receipt age <=30 ms) to allow a scheduled envelope. No new motor observation in the music policy.

## Paired development

Additional current envelopes use smooth ramps. All start after the measured first contact in these trials, not in response to it. Local ceilings only limit the addition.

* Stock split plus coastA passed 8/12 including engineering, heavy 0/4. Those twelve rows are historical.
* Tail, +85 mA beginning 6770 with 20 ms rise, 6811 decay over 33 ms, ceiling 640 mA. 6/12 original strict, 0/12 engineering, 67 slack ticks total, maximum 42.247 mNm. Rejected. The rise-only decay edit during the last tail batch did not change the tail computation.
* Rise, +60 mA from 6755 and decay from 6790, same widths and ceiling. 11/12 original strict, 8/12 engineering, including heavy 2/4 engineering. No slack, but up to 41.142 mNm near 6801 ms. Heavy onset +14.5 to +20.5 ms.
* Arch frozen at fc25d0f prior to paired and holdout runs. Shift effort into the loaded interval after the first shaft peak but before reversal. +48 mA, rise 6745–6769, decay 6781–6814, ceiling 636 mA, stock backing. No extra release correction.

## Backing hypothesis and ablation

Inside the existing 10 mm diameter index tip, assume a recessed 6 mm diameter insert of 4 mm available axial depth behind the skin. Keep the outer envelope, mass and inertia unchanged in simulation. A possible implementation replaces an equal mass of core with a microcellular elastomer annulus and recessed firmer central plug, 0.65 mm engagement gap. Net annulus area 20 mm² over 4 mm, effective axial modulus 0.16 MPa. Plug 8 mm² over 3.35 mm, effective 0.503 MPa. These are target effective slopes from k=EA/L, not measured material constants. A combined density near 1 g/cm³ implies about 0.107 g to mass-match within the 3 g assembly. Available pocket, bonds, alignment, density, aging, large strain nonlinearity and inertia matching are unverified. This is a lumped model, not CAD validation.

Positive compression x in m gives elastic force 800x + 1200 max(0,x−0.00065) N. Retain the original 3 Ns/m damper, slider limits and surface contact law. Use a passive scalar MuJoCo fixed spring on index_compression, no added actuator. The first four late-coupon runs classified the gap as line slack from tick zero. Retain them as instrumentation failures. In late-backed the wrapper verifies the last coordinate, routing and spring, leaving all 48 original branches in the tension audit. Event arrays reproduced exactly in all four. No physical cable is exempted.

Independent coupon at 10 µs resolution with 3 g slider. The 1.2 mm, 80 ms displacement cycle has loop work 0.266 mJ both ways (same damping), peak force rises from 0.980 to 1.628 N. At 0.8 N step load, static travel 1.00 to 0.79 mm, peak 1.00 to 0.820 mm, step unloading cycle loss 0.800 to 0.632 mJ. Nominal rebound below zero <0.001 mm. Joint ±25% plug slope/damping perturbation gives peak 0.782–0.896 mm and up to 0.0304 mm return overshoot. These are sensitivity bounds, not a tolerance certificate.

On rise, matched 20316500/20 and 20316501/40 × 46/54 g. Corrected backing 4/4 original strict, only 2/4 engineering, same engineering count as bare rise on this subset. Heavy onset +19.5/+20.5 to +18.5/+19 ms. Max reaction rises to 41.68 mNm. Reject the retrofit.

## Frozen arch

Development 10/12 original and engineering, with D5 46/50/54 g passing 4/4, 4/4, 2/4. Heavy onset +14 to +21.5 ms. Light onset −14 to −10.5 ms and hold 915–918.5 ms. Peak M1 reaction 39.889 mNm. All three stock-backing envelopes were tested against the same archived split reference, not independent draws.

### Reproduction from training

Use new empty destinations for simulation and CSV. For the archived instrumentation failure use the backing implementation at 3f0c49c. All other commands use the final code. The CSV includes the twelve earlier matched controls and the four invalid instrumentation records. Do not count these as new independent tests.

```
python -m openhand_rl.index_coupon artifacts/reduced18/index-coupon.json
python -m openhand_rl.late_screen artifacts/reduced18/late-tail match tail
python -m openhand_rl.late_screen artifacts/reduced18/late-rise match rise
python -m openhand_rl.late_screen artifacts/reduced18/late-backed ablate coupon
python -m openhand_rl.late_screen artifacts/reduced18/late-arch match arch
python -m openhand_rl.late_screen artifacts/reduced18/late-fresh fresh arch
python -m openhand_rl.late_audit docs/reduced18-late.csv g7-fresh g7-loads late-tail late-rise late-coupon late-backed late-arch late-fresh
```

## Independent screen and decision

58 new from-start physics runs (36 paired current trials, 4 failed instrumentation trials and 4 corrected backing repeats, 14 holdout including friction), four separate numerical coupon cycles and 456 passing reduced18 software tests. The 70-row CSV adds twelve historical controls. Matched first contacts and G5 onsets were unchanged across all three current envelopes.

20316600/01 crossed with 20/40 ms and 46/50/54 g. These are two independent mechanical seeds. Original and engineering both 9/12 (4/4, 4/4, 1/4). Heavy D5 onset +21, +29, +15.5, +23.5 ms respectively, holds 875.5–890 ms. Heavy loaded travel 95.24–111.67 ms. G5 local 12/12, on −13 to +4.5 ms, hold 3599.5–3615.5 ms. Peak force 2.218 N, max pad overlap 0.9364 mm, minimum reported gap 1.7709 mm, reaction <=39.414 mNm. M1 peak 0.636 A. Frozen M7 still has only 2 mA worst reserve. No clipping or slack.

Separate modeled drag sensitivity, 20316600/20 heavy. At −15% D5 was 22 ms late. At +15% it was 15 ms late, original strict passed but 40.506459 mNm exceeds 40.5. Thus 1/2 original, 0/2 engineering. All 14 nominal and drag runs produced exactly 28 simulated on/off pairs and one contact span each. Registration does not imply correct timing.

No promotion. A common time translation cannot cover the observed 42 ms spread (−13 to +29 ms) inside a 40 ms window. Next measure the dynamic compliance of the existing pull path separately from the pad, including return preload, compare a shorter supported sheath section at the same neutral tension against peak reversal reaction and light-key duration. Recovering 9 ms at 50 mm/s would require roughly 0.45 mm less lost travel at the key, much more than the coupon saved at 0.55 N. This is an order-of-magnitude design target only. No new hardware, no Eb5 bridge or full bar, no new stock 142 regression. The prior ~79 ms loaded fault contact remains unresolved.
