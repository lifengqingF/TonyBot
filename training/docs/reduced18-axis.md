# Independent current limits and optical approach, 900 ms

Retain c04f8b6 and fa47049. Use the initial Bowden pair with a 4.4 mm M1
drum and trim25 retract. Never promote stop25. All 18 command channels
are motor currents. The policy uses the existing three-view semantic
permissions and clock, with no contact, encoder, force or future state
input. Changes are manual motor waveform trials.

## Ratings and hardware boundary

The 2804 seller figures supplied by Tony (0.5 A and 30 mNm) are screening
assumptions. For this stress test 0.5 A is a hard instantaneous cap.
Real continuous versus peak current, RMS versus phase convention, bus,
thermal duty and stall protection need bench measurement. All motors still
use the model's 0.06 Nm/A. The 2806 seller torque of 60 mNm gives no
verified current or Kt. None of these runs identifies or qualifies a 2806.

The all-0.5 A test on 20311200 failed both the 5 mm and 4.4 mm drums
(request, limiter, hold and timing). Measured times above cap refer to
requested current on the **limited** trajectory. Actual current is clamped.
The mixed screen allows 0.675 A on M1/3/5/7/11/12/18, 0.5 A elsewhere.
The split screen uses the independent caps below as a drive requirement,
without selecting parts. Peak demand on the mixed lateral runs and example
reserve on the split limits are in amperes.

|Axis|Peak|Split limit|Reserve|Requested above 0.5 A, ms on rated 4.4 mm|
|---|---:|---:|---:|---:|
|M1|.506|.565|.059|27|
|M3|.550|.620|.070|232|
|M5|.550|.620|.070|111|
|M7|.5555|.620|.0645|114|
|M11|.640|.675|.035|256|
|M12|.4973|.560|.0627|0|
|M18|.520|.580|.060|3686|

Other axes keep 0.5 A. M12 has only 2.7 mA spare at 0.5 A. M11 has
just 5.2% spare even at 0.675 A. M18's prolonged load is a duty concern.
M14/M16 idle on this path, so their ratings remain untested. The
[per-axis CSV](../artifacts/reduced18/axis-loads.csv) includes requests,
actual peaks, trial RMS, time over budget and reserves. Current, bus and
thermal clipping continue to fail acceptance.

M1 uses signed 15/7.5/3 mm ideal distal arms, direct winding, ±22 mm
payout, 3 mm housing, 0.8 mm core. The [insert and stationary fanout](../mechanical/cable_module/README.md)
are separate mechanical studies. Additional 251–286 mm of stationary
routing, friction and drum fatigue remain outside the 820 mm plant.
Changing a motor or the MCP mechanism requires new inertia, Kt and
routing measurements.

## G4 and D4

On the old 20311102 stackLo RGB jitter failure the raw horizontal
coordinate at receipt 3998 ms was 17.25 px against target 25.4. The
unaltered gate requires absolute error below 8. A shoulder pulse passed
but drove M12 to 0.5093 A. Negative spread failed. Lateral instead uses
+5 mA on M2 during preparation, ramping from 560 to 450 ms before G4,
then fading from 280 to 130 ms before G4. Observed position became
18.25 px and the strict scale passed. No inferred readiness.

Fresh comparisons (axis-final0/1/2 and RGB) pair 20311210 reference
20 ms, 20311211 stackHi 40 ms and 20311212 stackLo 35–45 ms jitter.
trim25 sustained 5/6 with an RGB G4 miss. Lateral sustained 6/6 with
peak M1 reaction 39.395 mNm and minimum gap 2.71 mm. Three fixtures,
each observed twice. Split caps passed Direct and RGB on 20311214.
These results support further simulation only.

## Fault conclusion

The [110-run ledger](../artifacts/reduced18/axis-scores.csv) includes
development failures. A clean abort requires exact identity failure at
receipt plus the existing semantic_phase.audit. Every aborted scale is
a musical failure. No abort receives credit for a later contact.

For 20311212 stackLo Direct, identity is removed in all three views on
the actual jittered packet closest to 50 or 10 ms before each note.
Both trim25 and lateral latched 16/16, clean only 5/16. Each had eight
post-loss note-ons and six cases with new contact (overlap possible).
At 538 and 2340 ms, onset followed by just 0.5 ms. The 3195 ms loss
caused thumb/middle collision and the 3240 ms loss left an unreleased
key. Worst gap −2.332 mm. No safe arbitrary-phase claim is possible.

The D4 approach trials redistributed current before compression, leaving
the 28 ms stop disabled. soft11 improved clean stops from 2/7 to 3/7
on 20311210 early losses and 0/3 to 2/3 on 20311211, but strict normal
scales fell to 2/6. soft7 reuses the 50 ms slow-index retract earlier.
It passed 20311210 but failed the 20311214 D4 onset by arriving 26 ms
late, despite improving clean aborts from 1/4 to 2/4 on that seed.
Reject both. Keep lateral as an opt-in preparation candidate only.
Next isolate F4 rollback geometry and measure passive pre-onset energy.
No changes to the comparator, strike permissions, contact or abort gates.

## Reproduction from training

    python -m openhand_rl.route_screen check --seed 20311212 --guard --base stackLo --delay jitter --rgb --budget mixed --paths reel_4.4_1_trim25 reel_4.4_1_lateral reel_4.4_1_soft11
    python -m openhand_rl.route_screen split --seed 20311214 --guard --caps .565 .5 .62 .5 .62 .5 .62 .5 .5 .5 .675 .56 .5 .5 .5 .5 .5 .58 --paths reel_4.4_1_lateral
    python -m openhand_rl.route_screen rated --seed 20311200 --guard --budget rated --paths reel_5_1_stock reel_4.4_1_trim25
    python -m openhand_rl.axis_faults axis-jitter --seed 20311212
    python -m openhand_rl.axis_report .

Output folders must be fresh. The report scans axis-* folders. Early
development ran alongside additive profile edits. Saved module hashes
are taken at report time. The final source retains each named variant.
