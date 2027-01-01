# Fixed-beat visual timing on the stock 18-motor hand

Parent bf2976e. Frozen follow policy afecbc3. This is a manually designed current waveform and optical timing correction. No neural training or claim of hardware validation. The primary comparison uses the existing open-front rig, 900 ms fixed note spacing, 160 ±20 ms holds, ±20 ms onset and off tolerances and all original physical and continuous contact gates. Three calibrated Direct semantic views supply the existing permissions. No joint, key, stiffness, downweight, evaluator timing, seed or fixture label is supplied to the policy. Current requests go to the same mixed caps and simulated local SSI/FOC, stock passive springs and 18 rotors. The dormant relief latch remains available. The rejected curl experiments are separate.

## Diagnosis and development

On 20311903 base C4 was 27 ms late with a 136 ms hold. Pair worsened these to +38.5 ms and 123 ms. F4 shifted from +13 to +25 ms, G4 from +21 to +36.5 ms. The same trial had other late notes, so thumb-only adjustment cannot restore the full scale. On 20312001 pair C4 was 22.5 ms late while base passed. On 20311751 base G4 had two contact spans despite correct note events. On 20311904 the earlier broad attack had F4 +21 ms. These four fixtures were used in development.

The first tempo and mild versions used the thumb front marker to estimate descent. Tempo reduced C4 error to +19.5 ms on 20311903 but the advanced movement biased its own later reading and other notes stayed late. Phase corrected that bias but the G4 marker landed at x=17.375 px at the last permission check against a 25.4 px target. The unchanged 8 px gate withheld G4. Follow adds a small horizontal correction before that check. The optical gates themselves never change.

Historical snapshots 6061784, 5ef4b57 and 27ef124 contain development data and a temporary timing hook in the octave source. The archived source-hash test caught that change. The final policy restores the historical file byte-for-byte and applies the ramp differences only inside Cadence.prepare. All four follow development replays preserved exact event timestamps and contact spans. 234 reduced18 tests passed after the change. Use the frozen implementation for new evaluations. Re-running old intermediate variants can differ at floating-point precision. Original records and their source digests remain in Git.

## Frozen control

After ordinary semantic validation and multiview association, use only visible front features with confidence at least 0.4 and receipt age 0–45 ms at the specified capture timestamps. Missing measurements provide no adaptive increment. Existing visual faults retain their normal abort. Let clamp(x,L) bound a quantity to [0,L].

* At capture 360 ms, thumb vertical pixel v gives C4 advance A = clamp(30(v+6.875),11) ms.
* At 540 ms, corrected vertical position is v − 0.085 A. Subsequent advance is clamp(10(2 − corrected),12) ms plus 5 ms for F4 or 8 ms for G4. These are image coordinates for this camera setup. The empirical compensation uses the requested phase lead, without measuring key motion.
* At 3800 ms, index horizontal x gives a positive M2 spread correction clamp(2(2−x),7) mA. It ramps on from 3850 to 3940 ms and off from 4060 to 4150 ms. Spread can prepare before the strike. A lateral correction never grants permission.
* For an admitted cue only, blend in the advance between −180 and −150 ms and remove it between +5 and +55 ms using cubic smoothstep. Only the preparatory and attack waveform is evaluated at shifted time. The original release schedule, score, capture, receipt and timeout clocks remain unchanged. Use the existing index redistribution with 14 mA amplitude before the 0.88 M1 gain. There is no additional thumb softening in follow.

## Protocol

From training with MuJoCo active run `./docs/reduced18-cadence.ps1` with a new output directory. The script calls route_screen, cadence_report and the separate rail probe. [Scale summary](../artifacts/reduced18/clock-summary.csv) and [note diagnostics](../artifacts/reduced18/clock-notes.csv) identify the original JSON by directory and filename. The 28 development runs include 16 comparisons, four phase trials, four first follow trials and four isolated follow replays. Do not count repeated development runs as independent. The 24 held-out trials compare base, pair and frozen follow on exactly the same eight new seeds, 20312110–17. Fixture order is reference, stackHi, stackLo, reference, stackHi, stackLo, reference, stackHi with 20 and 40 ms delays alternating. No held-out selection or subsequent fitting. Each complete trial requires eight correct weighted-key on/off pairs and eight continuous spans. Report worst error across observed onsets and releases, even in failed trials. Six optional boundary trials are excluded from these numbers.

## Results on the open-front benchmark

Follow passed 4/4 development trials. The four development event times and contact records were identical between the original and isolated follow implementation. The held-out results below use all trials including failures.

|Policy|Strict|Worst absolute event error ms|Hold range ms|Peak key force N|Line range N|
|---|---:|---:|---:|---:|---:|
|Base|6/8|25|138–171.5|1.763|0.177–9.238|
|Pair|3/8|43.5|121–167|1.731|0.127–9.240|
|Follow|7/8|23|144.5–174|1.734|0.181–9.238|

Peak requested current remained 0.640 A and there were zero slack steps for all 24 held-out cases. All 64 follow on/off pairs had one contact span each. The additional strict pass over base is a small-sample observation. No promotion or speed increase.

* Base 20312110 C4 and 20312114 D4 missed onset and hold.
* Pair failed on 20312110 (C4/F4/G4), 111 (C4/G4), 114 (C4/D4/F4/G4), 115 (C4/F4/G4) and 117 (C4/G4). Each had timing and hold faults. The CSV lists individual gate failures per note.
* Follow 20312114 at stackHi 20 ms received thumb v=−7.625 and +1.875 px and index x=+7.125 px. G4 was granted readiness with no additional spread and a 9.25 ms phase advance. D4 improved from +25 to +20 ms, but G4 went from +16.5 to +23 ms. G4 hold was 145.5 ms with off error +8.5 ms. Early phase alone does not guarantee earlier onset under changed dynamics. No retry or refit on this set.

## Boundary test and vertical return requirement

The optional --rail profile adds stationary collidable boxes in piano coordinates (mm). The front rail fills x ±225, y −36 to −6 and z 0 to 35. A lower bed fills x ±225, y −6 to 130 and z 0 to 12. These are illustrative assumed clearances. Collision bits mirror key surfaces to test hand and arm intersections, without changing the weighted key mechanism or adding body forces. The case does not model key-to-bed stops, a complete instrument, compliance of the cabinet or surveyed mounting tolerances.

Six broad 20311751 runs used relief and curl under no trip and M11 faults at 3167/3317 ms. All six failed collision including both normal controls. No bed contact occurred. The [instrumented replay](../artifacts/reduced18/rail-probe.json) identified the anonymous radius 18 mm wrist/dev capsule at 780.5 ms near y −36 and z 35 mm, well before trip. Curl then placed the thumb on the rail from 4108.5 or 3978.5 ms through the end. Both curl trips also lost visual identity. The 3317 ms replay matched all contact spans, key events, faults and sustained result. This is evidence of an installation conflict under these assumptions. The open-front success figures cannot be carried over to this installation.

Next mechanical screen should first survey the real rail, under-key and wrist envelopes and move or narrow the wrist adapter to pass normal motion without contact. A candidate vertical return is a short palm-mounted parallelogram supporting the entire thumb root with a passive upward spring, a hard travel stop and an M11-tendon-operated cam to seat it for a permitted strike. Loss of differential pull should let the carriage rise while retaining the paired line preload. Use a compliant take-up so the added path cannot make either branch slack. The linkage must avoid a self-locking cam, must not lift on a normal pressure dip and must release even when friction traps the rotor. Test a nominal 5 mm vertical stroke for a 3 mm clear gap above a fully returned 40 mm key surface (5 mm pad radius requires center z ≥48 mm). Since a depressed key can travel about 10 mm, also measure the full coupled travel as the key rises. Verify positive clearance over the key footprint throughout withdrawal, no lateral edge escape, no renewed contacts and terminal load ≤0.010 N. Keep the same mixed caps and 18 motors. At the existing 0.640 A peak, the residual M11 torque allowance is only 2.1 mNm or 0.42 N differential at the 5 mm reel before losses. Reject the linkage if its spring, latch or travel needs more headroom. This concept has not been simulated or built.
