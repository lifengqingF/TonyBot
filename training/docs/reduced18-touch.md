# Lower momentum touchdown at 900 ms

This opt-in current waveform experiment starts at 7ce6e58 and retains the stock 4.5 N M11 line pair, 0.040 Nm/rad hinge, 18 rotors, 4.4 mm M1 reel, passive support, mixed current caps, SSI, stage2 permission checks, relief interlock and strict scoring. No new hardware, learned weights, force input or change of tempo. The controller uses existing Direct three-view semantic permissions and task time only. Neither the metrics nor the simulated angles, key events or contact forces enter the policy. Local drive telemetry stays behind the driver boundary. See [trip behavior](reduced18-group-trip.md) and [spring screen](reduced18-thumb-return.md).

## Reproduction and boundaries

Use `./docs/reduced18-touch.ps1` from training with the MuJoCo environment active and an unused destination. The script invokes the native route_screen entry point and touch_report. [Trials](../artifacts/reduced18/touch-summary.csv) and [key metrics](../artifacts/reduced18/touch-notes.csv) index the matching raw batch/case JSON. All 72 trials retained, including six initial single-group comparisons at e29ae2b, 18 normal and 48 interrupted scales at e1e2f46. The initial screen preceded secondary M9/M10 and thumb depth instrumentation. These fields are blank in that subset. 213 reduced18 tests passed. No hardware timing, motor thermal, optical RGB or real cable validation.

## Frozen waveforms

At 1 ms command intervals a smoothstep S(t,a,w) rises from zero at a to one at a+w. No offset until the original semantic gate admits the note. The clock references 466 and 3206 ms for C4 and F4 and 4098 ms for G4 are fixed from earlier development observations. They never follow the actual impact time. For thumb time relative to the reference in ms, set A=S(t,−60,24), B=S(t,−34,28), C=S(t,1,28). M11 gets E(A−B) − L(B−C) mA. M10 receives a fraction of that signal. Pair uses E=40, L=55, fraction 0.25 and scales M9 by 1−0.02(A−C). Broad uses 55, 65 and 0.46 with no opposition change. Both add 20 mA times S(t,−70,30) − 2S(t,−40,32) + S(t,3,32) on the G4 channel before the existing 0.88 reel gain. The current is redistributed around the approach with no change to hold or release clock. Only already permitted movements are shaped. The existing abort path and downstream fault selector take precedence.

The signed shaft speed and energy sample is one 0.5 ms bin before each real pad contact. For a taut equal-stiffness pair the differential component is (Tpull−Treturn)²/(4k). M1 sums the proximal and distal pair components. Common is the remainder of total line energy. Rotor kinetic energy is Jω²/2. These are limited energy components. The actual key event velocity can differ from pre-contact shaft speed. Raw index_touch columns are ms, shaft rad/s, total line, differential and rotor mJ, depth mm and contact N. thumb_touch columns are ms, depth mm, M9 and M10 shaft rad/s, M9 and M10 differential mJ and contact N. Key event depths and timings come directly from the piano evaluator. A missing touch has no pre-touch metric. The original pressure, contact, onset, timing and actuator tests remain in force.

## Normal trials

Two known fixtures (20311751 stackHi 40 ms and 20311752 stackLo 20 ms) and four new fixtures (20311901 reference 20 ms, 20311902 stackHi 40 ms, 20311903 stackLo 40 ms, 20311904 reference 40 ms) use identical seeds across variants. The known stackHi case was used for tuning. Keep it separate from the independent set.

|Profile|Known strict|Fresh strict|Combined|
|---|---:|---:|---:|
|Base|1/2|3/4|4/6|
|Pair|2/2|3/4|5/6|
|Broad|2/2|2/4|4/6|

The original G4 interruption (20311751) was reproduced. Both combinations restored one continuous span. The gain on the combined set comes from this development case. All variants missed timing and hold on 20311903. Pair moved C4 onset error from +27 to +38.5 ms and G4 from +21 to +36.5 ms there. Broad added C4 recontact from 720 to 722 ms after release at 710.5 ms. On 20311904 broad F4 arrived 21 ms late. The strict threshold stays 20 ms. Peak bank request remained 0.640 A. Small differences in subsequent visual corrections changed individual requests, with a maximum observed positive peak change under 0.8 mA across the six normal fixtures. No claim of identical per-axis currents.

Mean over six matched normal fixtures, including failures. M11 is the primary axis for C4 and F4, M1 for G4.

|Note / waveform|Shaft rad/s|Differential mJ|Rotor mJ|Key velocity at onset mm/s|On error ms|Off error ms|Hold ms|Window peak depth mm|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|C4 base|18.99|1.303|1.082|132.1|−0.7|2.1|162.8|10.115|
|C4 pair|10.95|0.283|0.360|130.2|16.4|1.6|145.2|10.132|
|C4 broad|8.15|0.154|0.199|130.6|17.1|0.9|143.8|10.115|
|F4 base|20.13|2.030|1.216|219.9|7.3|2.0|154.8|10.193|
|F4 pair|12.66|0.630|0.481|213.7|16.3|4.3|148.1|10.193|
|F4 broad|9.93|0.405|0.296|210.8|20.7|5.6|144.9|10.196|
|G4 base|33.58|1.052|3.386|167.0|7.6|7.1|159.5|10.106|
|G4 pair|30.94|0.831|2.873|131.8|15.8|7.4|151.7|10.080|
|G4 broad|30.94|0.831|2.873|131.8|15.8|7.4|151.7|10.087|

## Local encoder trip comparison

Existing eight-frame loss and relief on 20311751 and 20311901 at −83, −11, +67 and +144 ms relative to F4 for M11 or G4 for M1. Every interruption failed music. No slack steps across all 72 runs. Peak estimated current 0.640 A. Counts below retain post-trip contacts including repeated and wrong-digit spans.

|Axis and profile|Contained|Later notes|New spans|Terminal F4 load N|
|---|---:|---:|---:|---:|
|M11 base|0/8|2|22|0.0728–0.0745|
|M11 pair|0/8|1|22|0.0734–0.0751|
|M11 broad|0/8|0|23|0.0733–0.0746|
|M1 base|4/8|2|2|0|
|M1 pair|5/8|1|2|0|
|M1 broad|5/8|1|2|0|

M11 broad stopped all subsequent onsets in this set, but every case retained pad load above 0.010 N. Lower approach energy cannot supply the missing static lift in these experiments. Pair preserves more timing margin than broad, yet fresh musical success stayed at 3/4. Keep both opt-in and retain the reference. A separate passive unloading path and more timing headroom require validation. No evidence here establishes that all 900 ms strategies must fail.
