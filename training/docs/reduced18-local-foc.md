# Local angle and torque sensitivity at 900 ms

Opt-in experiment on d454d52, implementation 885f186. Keep stage2, dfmix, the older failure archive and Tony's v31 reference unchanged. One reused stackHi fixture (20311601, 40 ms Direct three-view semantics), 18 trials, no learning or independent statistical qualification. See [scores](../artifacts/reduced18/foc-summary.csv) and [axis estimates](../artifacts/reduced18/foc-axes.csv). Each case has its own JSON in the matching batch directory. Ideal reproduces all non-config fields of halt-nominal/stage2-None.json.

## Scope and timing

Only semantic observations reach the existing planner and groups. They request currents. The local driver simulates the rotor sensor from motor shaft motion and applies mean torque-producing current over each 500 µs MuJoCo interval. No encoder, phase current, trip telemetry, keyboard state or contact is sent to the policy. Motion between physics boundaries uses linear interpolation of previous steps and constant velocity within the pending step. Startup assumes a stationary prior shaft. All channels have valid prehistory before fault injection.

[MT6701 Rev 1.5](https://uploadcdn.oneyac.com/attachments/files/brand_pdf/magntek/F3/CA/MT6701QT-STD.pdf) pp. 6 and 24 inform the 14-bit angle, ±1.5° mechanical INL envelope, 5 µs typical delay and 24-bit SSI framing including CRC. Here INL is a seeded second harmonic, zero offset is independently signed 0.25° per shaft, and nearest-code quantization wraps. Seven pole pairs assumed. The bias stress uses ±2° offset. Aligned zeros both offset and INL. [NXP AN15273](https://www.nxp.com/docs/en/application-note/AN15273.pdf#page=4) offers a sensorless timing reference only. We assume 16 kHz, five parallel groups of 4/4/4/4/2 with four reserved serial slots each, 4 MHz and 6 µs per frame. Ages at latch are 29/23/17/11 µs plus independent uniform ±2 µs jitter. Midpoint projection adds 31.25 µs. The aged stress adds 500 µs with a dedicated 700 µs timeout to isolate tracking degradation. It does not validate multiplexed I2C. Pin routing, processing and bus overhead, scheduling, DMA, electrical integrity and worst-case timing are unmeasured.

The simulated signed current follows the accepted command with a 125 µs first-order time constant. Eight midpoint samples per step use Kt I cos(7 × mechanical angle error). This approximates a regulated current loop. There is no switching inverter, sampled phase shunt model, saturation dynamics, inductance, saliency, bus regeneration or measured motor response. Mixed caps are 0.675 A for M1/3/5/7/11/12/18 and 0.5 A elsewhere, with existing thermal and command limits. Additional peak current and |Ke ω| + R |I| checks use 12 V, 5 Ω and Kt = Ke = 0.06 in SI. These are provisional design assumptions. Verify continuous current and thermal ratings before building. Heat uses simulated mean square current. Legacy drive fields represent accepted commands. config.inner.axes estimates actual response. Trace fields are time µs, sample age µs, electrical error degrees, setpoint A, tracked A, projected A.

## Fault separation and evidence

Local sensor transport faults are injected at decoder output. A bad CRC flag, missing frame or frozen local acquisition stamp holds the last valid code and timestamp. The simulation assumes decoder flags, with no CRC bitstream or CAN/RS485 fault simulation. A repeated angle with a fresh timestamp can evade detection. For the injected axis a sample older than 160 µs latches a zero target until trial end. Current decays. Other axes continue. Any such trip fails the trial in addition to all existing gates. Maximum reported ages include time after trip.

* Ideal, aligned, SSI and aged each passed one strict scale with 8 actual on/off pairs. Bias lost identity at 3400 ms and stopped after four pairs. Nominal SSI peak electrical error was 12.93°, worst axis RMS torque error 0.209 mNm, angle-only RMS 0.204 mNm, peak transient error 6.794 mNm and peak estimated voltage 4.144 V. M11 reached 0.640 A. This supports testing on a bench under the assumed current budget. The small RMS hides substantial transient error.
* One rejected M1 frame at 4140 ms passed. Eight CRC failures, stale stamps and absent frames each tripped M1 at 4140.125 ms with pad contact underway. G4 sounded at 4154.5 ms and three more notes followed. Timing and hold failed even though all eight pairs were present. The three injections exercise the same hold behavior.
* Eight CRC failures on M11 at 3240 ms tripped at 3240.125 ms. F4 sounded at 3257 ms. There were 36 slack steps, 143 late contact records and wrong-digit and unreleased faults. These are records, not necessarily distinct impacts. Single-axis shutdown cannot guarantee a physical stop.
* Camera identity drops at 580, 3240 and 4260 ms (thumb) and 4260 ms (index) gave 3/4 clean aborts each for ideal and SSI. All eight correctly failed musical acceptance. Both failed containment at 3240 ms. SSI produced F4 at 3256 ms and released at 3326 ms. Camera clean scoring applies only to commanded camera drops. Blank cells mean inapplicable.

## Reproduce from training with a fresh output directory

```powershell
$common = @('--seed','20311601','--base','stackHi','--delay','40','--guard','--budget','mixed','--paths','stage2')
python -m openhand_rl.route_screen scratch/foc-normal @common --inner ideal aligned ssi bias aged
python -m openhand_rl.route_screen scratch/foc-sensor @common --inner crc1 crc8 stale missing thumb
python -m openhand_rl.route_screen scratch/foc-camera @common --inner ideal ssi --loss 580 3240 4260
python -m openhand_rl.route_screen scratch/foc-index @common --inner ideal ssi --loss 4260 --identity index
python -m openhand_rl.foc_report scratch
python -m pytest -q (Get-ChildItem tests/test_reduced18*.py).FullName
```

193 reduced18 tests passed locally. Raw captures preceded extraction of decoder flag handling into a unit-tested helper. Compare physical records excluding semantic wall-clock timings. Hardware priorities are timestamped shaft and phase-current measurements against known loads, measured disable decay and a coordinated fault path tested under preload before relying on a stop.
