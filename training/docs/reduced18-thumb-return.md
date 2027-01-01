# M11 passive return and energy screen

Parent 42cc9b8, initial eight-case screen 80cfd6d, terminal load and energy metrics b9a009c. Native 18-motor 900 ms stage2, opt-in SSI and relief from [the previous interlock experiment](reduced18-group-trip.md). Preserve its caps, active controller, all gates and the original G4 interruption. Only the requested static current trim changes healthy M11 commands. The task policy receives the same Direct three-view semantics. No force, angle, contact or diagnostic trace feeds control. The safety selector only sees the existing fault status, timing and command history. Trip removes M11 torque authority with its original current decay. Interrupted trials always fail music.

## Mechanical interpretation

The actual full model has abduction hinge abd on local −X, limits −0.75 to +1.25 rad, zero-rest passive torsion 0.040 Nm/rad, damping 0.002 Nm·s/rad. Positive rotation lowers the thumb in neutral. Opposition precedes this hinge and pronation follows. M11 has a 5 mm reel and effective 7 mm joint sector. Its branches have 4.5 N each in the full hand, distinct from isolated template settings. Linear stiffness k is seeded 1300–1500 N/m. Effective extension relative to the common stretch is x = 0.005 θ − 0.007 q in metres. Pull and return each carry max(0, preload ± kx). The net moment is 0.007 times their difference. A free rotor can unwind until these loads equalize. Common preload alone supplies no static return moment.

The candidate re-indexes the existing passive spring seat. A coaxial torsion bar could run inside a hollow abduction pin, one indexed end keyed to the opposition yoke and the other to the rotating abduction carrier ahead of pronation. Bearings would carry bending. A 5 mm tang radius transfers 1.68 mNm at 0.336 N for the small offset at neutral. The spring uses direct 1:1 rotation. The 7 mm sector remains the tendon moment arm. No extra motor, gear or body force. The existing spring law becomes −0.04(q + offset) with unchanged damping. For a dimensional check only, G = 75 GPa assumed, 0.60 mm solid round bar and free length Gπd⁴/(32K) ≈ 23.86 mm. Small offset 0.042 rad (2.41°) gives a full theoretical twist range −0.708 to 1.292 rad and ~1.22 GPa peak nominal shear at the positive stop. That stress, axial space through the multi-axis yoke, indexed clamps, actual clearance, fatigue and material allowables are unqualified. The simulated co-located hinges have no bearing or bar solids. This is an equivalent passive law, not fabrication approval. Damping, mass, routing compliance and friction remain as modeled. No new damper or verified CAD fit.

## Load and scope

Open-loop feedforward trim = K offset × 0.005/(0.007 Kt) with assumed Kt = 0.060 Nm/A. It offsets the added constant spring moment while powered. No q enters the calculation. With an existing 0.640 A peak and 0.675 A cap, the additional quasi-static joint budget is 2.94 mNm at most. This ignores dynamic tracking error. Cases are fixed before execution.

|Case|Seat offset rad|Each line N|Trim mA|
|---|---:|---:|---:|
|stock|0|4.50|0|
|light / loose|0|4.10 / 3.70|0|
|raw|0.0672|4.50|0|
|small / edge|0.042|4.50 / 4.46|20|
|seat / lean|0.0672|4.50 / 4.10|32|
|over|0.126|4.50|60|

Stock and small passed the initial stackLo normal screen. Raw collided. Light, loose, seat, lean and over produced slack. Over requested 0.700 A, hitting request and limiter gates. All eight M11 hold faults left residual contact. The raw JSON records include all failures. The first screen predates final F4 load logging. Missing pressure cells are unmeasured.

## Evaluator

The [CSV](../artifacts/reduced18/seat-summary.csv) indexes raw JSON by batch and case. M11 trace columns are ms, q rad, θ rad, shaft rad/s, pull and return N, line, joint and rotor mJ, tendon and spring mNm, accepted A and tracked A. The last two fields refer to the setpoint and previous current boundary. The latch enforces decay independently. The evaluator samples every 0.5 ms around C4/F4, every 20 ms otherwise and the last step. It computes the tension extrema on every step. Terminal F4 load and depth are read after stepping only.

Pre-contact metrics use one full 0.5 ms bin before first real thumb pad touch. The subtotal sums (Tpull² + Treturn²)/(2k), K(q + offset)²/2 and Jω²/2 with J = 6×10⁻⁶ kg m². Subtracting preload²/k removes the constant common energy for a taut pair. The residual includes joint and rotor energy. Neither quantity equals energy delivered into the key. Other motors, dynamics and dissipation matter.

On stackLo, stock F4 subtotal was 17.914 mJ, with 3.196 mJ above common. Light lowered total to 15.414 mJ while leaving 3.196 mJ above common and 1.264 mJ rotor kinetic energy. Small increased total to 18.230 mJ and residual to 3.511 mJ. Lowering preload therefore removes mostly common energy. The tested torque bias increases the differential load.

## Paired outcomes and decision

73 runs total. The 16-run screen reused stackLo. The matched study compares stock, small and edge. Normal controls use 20311751 stackHi 40 ms, 20311752 stackLo 20 ms, fresh 20311861 reference 20 ms and fresh 20311862 stackHi 40 ms. The first three fixtures also inject eight invalid SSI frames on M11 at −83, −11, +67 and +144 ms around scheduled F4. Reference also tests M1 at −83, +67 and +144 ms around G4. All ten matched stock cases on the two original fixtures reproduced 42cc9b8 in every non-config field.

|Measure|Stock|Small|Edge|
|---|---:|---:|---:|
|Strict normal|3/4|3/4|3/4|
|M11 contained|0/12|0/12|0/12|
|M11 later onsets / new spans|3 / 33|3 / 37|3 / 37|
|M11 joint excursion faults|2|0|0|
|M11 end F4 load N|0.0728–0.0805|0.0541–0.0604|0.0541–0.0604|
|Minimum M11 branch tension N|0.177|0.056|0.016|
|M1 contained|2/3|2/3|2/3|

The initial stackHi G4 interruption persisted in every paired normal variant despite eight on/off pairs. Both fresh normal controls passed for each variant. M1 release recontact persisted. The three −11 ms M11 injections per variant still sounded F4. Each variant had two wrong-digit M11 cases. Every M11 interruption left the thumb loaded at the end. F4 depth was within 0.001 mm of rest, but pressure exceeded the original 0.010 N release gate. The last acting pair differential was below 0.0004 N in magnitude after shutdown. Recontact matters even if the key is up.

For the three +67 ms cases, linearly extrapolating only the measured stock-to-small pressure slope to 0.010 N suggests 69–70 mA extra trim, or roughly 0.710 A peak for this waveform. This exceeds 0.675 A. This local extrapolation cannot predict clearance across a contact transition. The experimental over case already violated the cap at 0.700 A.

Edge reduced small's common energy but remained 0.041–0.088 mJ above stock in F4 subtotal across the four normal fixtures. Its 0.016 N worst tension margin corresponds to only about 11 µm at 1.4 N/mm. Real line routing tolerance, creep and hysteresis remain unknown. No variant earns promotion. Priority for another experiment is reducing shaft speed and line differential in the rise before touchdown, with the same current, contact and timing gates. This study does not establish feasibility for a differently shaped spring or different transmission.

## Reproduction

From training with the native MuJoCo environment activated run `./docs/reduced18-thumb-return.ps1` with an unused output directory. It invokes route_screen then seat_report. The final version also supplies terminal force and depth when replaying the initial screen. Run `python -m pytest -q (Get-ChildItem tests/test_reduced18*.py).FullName` in PowerShell. 202 reduced18 tests passed locally. No fabrication, bench calibration or motor qualification.
