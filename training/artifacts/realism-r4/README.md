# R4 development: strict input/output boundary
First development seed20275100, 1.25s note interval, 4 trials: 3/4 strict passed (actual full 8 notes in 3, zero wrong/nonpad/interdigit/force breaches). First trial aborted at cross because measured index near mechanical joint stop produced a requested reference just outside declared range. Original failure trace preserved. Subsequent bounded command gateway explicitly counts small reference clipping while rejecting larger violations; actual contact, event and force gates remain unchanged. Not yet an independent 40-trial release. See training/docs/03-io-contract.md for design and remaining hardware limitations.

Boundary regression: frozen delivered frame with hidden truth perturbation, nominal parameter isolation, future timestamp rejection, delayed key switch, requested command range checks and measured soft-stop clipping are tested (tests/test_piano_physical_io.py). The test does not yet constitute an independent end-to-end causal replay of all controller actions. Six relevant checks passed.

New independent development seed20275200, 1250ms, command bounds updated: 4/4 strict with all eight physical notes each, zero wrong/nonpad/interdigit/over-force, worst event 12ms. Frozen policy weights unchanged. This is a small development result, not released independent validation. Full forty-trial test with new seed20275300 is next; all strict physical gates unchanged.

## Independent R4 validation
First complete 40-trial holdout at 1250ms, seed20275300, c43dc44, **35/40 strict**, 315/320 actual note-ons and corresponding releases, zero physical contact faults, worst event 25ms, holds133–180ms, all rearmed. Five failure rows: F65 missing in 0,6,31; C60 missing in 6,33; all eight notes in 27 but F hold137ms. All five had lower true cable stiffness 1937–2110 N/m versus nominal 2400 and no contact fault. Some estimated depth threshold state reported note events when actual keyboard monitor did not: measured noise near threshold must not count toward acceptance. Nominal parameters were deliberately isolated, not restored from hidden true parameters. First interrupted executor run lost its report; complete fresh rerun of the originally reserved seed is preserved here. Next design: measured tension closed-loop compensation, not hidden cable stiffness; adjust thumb strike depth with bounded measured feedback and maintain actual independent gates.

Measured thumb tension compensation gain .7 and thumb depth margin2.5mm: fresh development seed20275400 8/8 strict, 64 actual on/off each, no contact faults, worst event13ms; controller uses only delayed tension, correction clipped ±.12rad. Six regression tests pass. This is not the release holdout; test independent forty-case seed20275500 at fixed 1250ms next, preserve original hold and timing gates.

Measured tension gain .7, margin2.5 independent seed20275500: **34/40 strict, 320/320 real key-ons** (all 40 full note sequences). Three real F4 thumb pad overforce events (4.365–4.686N) and three C4 holds181–182ms (target max180); all six had higher actual stiffness 2538–2773 N/m. No wrong/nonpad/interdigit contacts. Hold148–182ms. The correction retrieved previously missing keys but is too aggressive on higher stiffness; do not release as a fully validated improvement. Next: estimate cable effective stiffness from delayed local spool/joint encoder and measured tension at quasi-static phases, constrain per-cable correction using sensor uncertainty, monitor key force/depth and predicted velocity, recalibrate C release lead from development data only. Keep physical caps fixed; no actual stiffness oracle. Use new independent seeds after changes.

R4 effective stiffness inference from delivered local encoder and tension measurements, thumb guard, feedback gain .25, depth margin2.0mm: development seed20275600 8/8 strict, 64 real on/off, no contact fault, worst abs event11ms. All seven selected regressions pass including estimator pure measurement and dynamic/slack gates. No true stiffness used for control. Independent new holdout seed20275700 is reserved next.

## First complete strict-I/O milestone (1250 ms)
Independent seed20275700, source4689e4d: 40/40 strictly passed, 320/320 physical on and 320/320 off, held145–179ms, worst absolute event16ms, zero wrong/nonpad/interdigit/overforce and 40/40 rearmed. Peak actual key force1.591N, fixed cap4N. Estimated effective thumb cable stiffness vs independent simulator truth across 400 cables: median absolute error2.39 N/m, p95 8.96 N/m, maximum16.75 N/m; actual randomized range1926–2897 N/m. Estimation uses delivered local encoders, assumed calibrated reference, nominal geometry and measured cable tension, not actual hidden stiffness. Hardware sensor existence, zero-length reference, noise, route friction, nonlinear elasticity, spool slip, and calibration must still be demonstrated. This is a simulation result, not real device performance. 32 bounded command range clips counted; no actual command outside declared actuator range. All seven regression tests pass.

Speed development: unchanged strict adaptive controller, 1150ms interval, cross .40s/recovery .35s, seed20275800 8/8 strict (64 on/off), worst event12ms, zero contact faults. Next fresh independent40 seed20275900.

Independent 1150ms seed20275900: 40/40 strict, 320/320 actual on and off, zero wrong/nonpad/interdigit/force breach, unchanged acceptance and adaptive sensor-only control. Source5d5a2b8. The 1150ms interval is 8% shorter than the first strict 1250ms baseline. Reproduce with the documented estimator and thumb guard along with cross .40, recover .35 and the same physical stress/local I/O profile, hold tolerance20ms. Next develop a 1050ms interval; faster runs are not passing milestones unless independent40 complete without faults.

1050ms development seed20276000 cross .35 recovery .31, unchanged estimator/guard, 8/8 strict with 64 true ons/offs, max event15ms and zero contact faults. Reserve new independent40 seed20276100.

1050ms independent seed20276100 source7c9244a: 40/40 strict, 320 real on and off; zero wrong/nonpad/interdigit/overforce, all rearmed. Current fastest strict 1050ms, 16% less interval than1250ms. Original forces/timing/hold/cross/rearm unchanged. Next 950ms development using cross .30 recovery .27.

950ms development seed20276200 cross .30/recover .27, 6/8 strict, all64 real presses/releases, zero key force/assignment faults. Two trials failed actual inter-digit contact: index MCP vs middle PIP and thumb CMC vs index MCP during crossover/early F approach. This is not a speed milestone. Preserve exact raw evidence; next use estimated CAD clearance and predicted closure to guide parked index posture, not true simulator contact feedback.

950ms predictive clearance guard v1 seed20276300: 0/8 strict despite all64 key events. It optimized only two previously offending pairs, shifting the index into the middle MCP pair omitted from objective (all eight fail). Preserve raw report and correct to consider every index vs adjacent finger geometry and conservative offsets/rate; do not reuse holdout as acceptance.

950ms guard v2 all index geometry pairs, smaller correction, seed20276400 0/8 strict; still 3–7 short collision samples per trial, all index MCP/middle MCP during faster cross. Dynamic correction is not a proven safe solution. Guard remains opt-in and off for validated 1050ms. Re-plan nominal geometric crossover waypoints before motion with uncertainty-aware worst-clearance scoring.

950ms robust nominal cross waypoint search v1, seed20276500: 0/8 strict but all64 notes and zero interdigit/assignment contact, unlike residual guard. All eight selected a different higher/shorter reach F waypoint; F pad impact4.290–7.202N, F hold195–199ms and max event27–32ms. Need measured pre-contact approach speed limit and timing recalibration exclusively from dev sets before a new holdout. No relaxing force or hold limits.

950ms robust nominal waypoint search + measured pre-contact approach speed limit, seed20276600 8/8 strict, no collision/overforce, 64 true on/off, max event15ms. Previous collision-free but excessive-impact waypoint now constrained through measured fingertip depth feedback. New independent40 reserved seed20276700; do not declare a release before it passes.

950ms independent seed20276700 source930f5a3: 40/40 strictly passed, 320/320 physical on and 320/320 off, zero contact/force violations, all rearmed. Robust nominal waypoint clearance search + measured approach guard overcame both interdigit collision and excessive F impact; the older dynamic index clearance guard remains disabled. Same hold/force/event/cross/rearm acceptance; first subsecond strict baseline. Full raw and summary here. Exact repeat command and frozen weight hashes in training/docs/07-reproduction.md.

850ms development seed20276800 cross .26/recovery .23, robust waypoint and measured approach guard unchanged: 8/8 strict all64 real on/off, no contact faults, max14ms. Independent candidate test seed20276900.

850ms independent seed20276900: 37/40 strict. One F preparation missed deadline by ~13ms (settling after E release), two brief actual F pad contacts during recovery (4+10 samples); no interdigit faults or overforce. Keep 950ms as fastest fully validated. Separate early verified E release handoff from F recovery: F requires measured tip clearance before lateral motion, and retain actual strict contact/rearm gates.

850ms quick measured E handoff, F3mm release clearance and extra1.5mm release target, dev seed20277000 6/8 strict. All notes present and no missed deadline; remaining two real F thumb touches during later recovery (1 and6 samples). Clearance at motion start is insufficient; guide final recovery hover up independently of active task, not relax contact score.

850ms dev seed20277100, verified release plus higher inactive thumb recovery hover/retreat6mm (was3mm), 8/8 strict, all64 notes, no actual contacts or deadline failure, max13ms. Independent40 seed20277200 reserved.

850ms independent seed20277200 source9641305: 40/40 strict with 320 actual ons and 320 actual offs, all rearmed, zero wrong/nonpad/interdigit/force. Measured release guard + increased recovery hover6mm solved the wrong F contacts and preparation deadline without relaxing acceptance. Seven regression tests pass. Fastest strict baseline now850ms (32% shorter interval vs1250ms). Exact repeat: documented950 command, gap.85, cross.26, recover.23, seed20277200, retreat6, append --quick --f-release-clearance 3 --release-extra 1.5. 

750ms development seed20277300, cross .20 recovery .19, 6/8 strict. Two F preparation deadline misses (7/13ms), zero recorded wrong/nonpad/interdigit/force in all eight. Six complete development trials had F median onset early8ms and release late3ms; fit lead calibration only (target beat and160ms hold unchanged). See r4_750_dev_leads.json; no use of new independent holdout to fit parameters. Further dev seed20277400.

750ms retimed F dev seed20277400 6/8 strict, no recorded contacts; remaining two F preparation deadlines missed. Timing calibration alone insufficient. Continue by moving wrist earlier during verified E hold with world-space finger feedback (physical overlap), not change the intended note clocks or acceptance. Current validated baseline remains850ms.

750ms E-hold overlap dev seed20277500, earlier start .015s, duration .10s, larger early shift16mm: 0/8 strict caused physical wrong-key contacts during altered simultaneous hand preparation; one deadline still missed. Don't adopt. Develop a feedback-gated safe preparatory trajectory using estimated per-digit FK/key clearance and actual key sensor release, bounded horizontal/vertical shift with enough lift and sufficient settling; evaluate at 800ms to bracket proven 850ms vs failed750ms and avoid adjusting real acceptance.

800ms dev seed20277600 cross .23/recover .21, 6/8 strict; one actual pinky C5 contact during recovery plus missed G prep, one C4 hold181ms. C4 and F4 command lead calibration from six successful dev trials only (actual target/hold unchanged). Next isolate recovery pitch and lift inactive fingers to reduce contact and settling.

800ms recovery pitch .05 and group hover3mm, dev seed20277700: all64 real notes, zero physical faults, but 5/8 strict because increased hover delayed G–C5 onset and shortened holds. Return group hover2; keep additional hover only pinky (previous recovery contact culprit); fit C4/F4/C5 timing using eight complete dev traces, fixed cues unchanged.

800ms dev targeted pinky hover +1mm (group hover2mm), recovery pitch .05, C/F/C5 calibrated dev leads, seed20277800 8/8 strict, all64 on/off, no contact faults, worst11ms. Fresh independent40 seed20277900 reserved.

800ms independent seed20277900: 38/40 strict, 320 actual ons/offs. Two scenarios had brief G and B pad contact before their cues in recovery: late recovery descent/settling overshoot across fingers, not erroneous pinky-only target. All timing/hold and other gates pass. Existing 850ms remains fully validated. Need measured velocity/clearance cushioning during recovery settling, not permanent increased hover for all.

800ms measured Jacobian recovery velocity governor gain .015s, development seed20278000: 8/8 strict all64 notes, no contacts/force faults, max13ms. Reserve independent40 seed20278100. No oracle, physical key and note gates unchanged.

800ms independent seed20278100 sourcee9622d2, **40/40 strict**, 320 actual on/off, no wrong/nonpad/interdigit/force contact, all rearmed. Measured velocity damping eliminated recovery touchdown without relaxing gate. Same frozen weights; precise command in docs/07-reproduction.md. Next 750ms with these constraints.

750ms with 800ms validated recovery damping (seed20278200), 5/8 strict. Three F prep deadline failures 6–12ms late, no physical contact faults. Actual cross pitch peaks .117–.146rad and delayed settle; try smaller cross pitch reference while retaining robust clearance planner and fixed note clocks. Recovery pitch remains .05.

750ms smaller crossover pitch reference .07, dev seed20278300 7/8 strict, one F preparation deadline missed20ms; no actual contact faults. Actual final residual small but measured pitch velocity settling can delay start. Next permit overlapping F preparation only if bounded measured pose and short nominal CAD prediction prove a collision-free approach; fixed command deadline/note clocks and true contact/force gates remain unchanged.

750ms predictive F handoff nominal clearance forecast, cross pitch .07 and stabilized recovery, dev seed20278400 8/8 strict. All64 notes, no actual contact faults, worst event14ms. Independent new seed20278500 reserved, no physical acceptance change.

750ms independent seed20278500: 37/40 strict, **320/320 true on/off**, no missed prep, all interdigit/force gates pass, 3 trials brief G/B pad contacts during recovery (2/8/7 samples). Nominal predictive crossover accepted 8 measured handoffs; timing bottleneck cleared, recovery settling is remaining. Try earlier/larger but bounded measured vertical damping with independently estimated fingertip velocity, retaining identical true gates. Fastest fully passing remains800ms.

750ms increased sensor-based recovery brake gain .022s, lookahead .025s, max correction4.5mm, dev seed20278600 8/8 strict and zero faults. Fresh independent40 seed20278700. Revert only if actual strict failure, keep candidate separate.

750ms stronger recovery braking independent seed20278700: 38/40 strict, no physical contacts or force faults, two G preparation deadlines missed 13ms and2ms; 312/320 actual notes. All successful cases meet fixed gates. Extend the same kinematically predicted safe handoff from F crossover to G recovery, require all inactive pads remain above their keys in forecast, no truth/readout or verdict relaxation.

750ms G predicted handoff with all five pad clearance, dev seed20278800 8/8 strict, no contacts/force faults, max13ms. Independent seed20278900 reserved.

750ms independent seed20278900: 39/40 strict, only one G prep deadline 2ms late, no actual contact faults. G lead median dev error +0.5ms, so no target or lead manipulation to hide deadline. Lower recovery pitch reference to .035 to reduce physical settling while retaining measured brake and prediction; development seed20279000.

750ms recovery pitch .035, dev seed20279000 8/8 strict all64 on/off, no actual fault, max9ms; fresh independent40 seed20279100 reserved.

750ms lower recovery pitch .035 independent seed20279100: 39/40 strict, all320 note events, all deadlines and interdigit/force passed. One index G pad briefly touched during recovery (two samples 0.145/0.064N); not a released strict milestone. Complement measured fingertip brake with recovery carriage vertical approach damping to suppress small wrist-Z overshoot, preserving finger targets and physical constraints.

750ms measured wrist-Z brake .02s (max2.5mm), dev seed20279200 8/8 strict, all64 actual notes, no physical faults, max10ms. Independent40 seed20279300 reserved.

750ms independent seed20279300 source0a1da26: **40/40 strict**, all320 physical on/offs, zero wrong/nonpad/interdigit/overforce, all rearmed and 7 regression tests passed. Combined estimated velocity damping for fingers and carriage plus safe short-horizon predicted handoffs resolved earlier recovery contact/deadline failures. The interval is now40% shorter than first strict1250ms. Original physical acceptance unchanged; hardware assumptions still unvalidated.

700ms dev seed20279400 cross .175/recovery .165 with 750ms validated controls: 5/8 strict, no physical contact/force faults, 3 preparation deadlines missed (one F, two G). Faster interpolation alone does not produce faster measured settling. Next use estimated time-to-go/deadline planner and coordinated preposition of nonplaying fingers (without moving E fingertip off its held key or F before release), or targeted wrist actuator reference shaping; validate with new dev seeds. Fastest strict remains750ms.

700ms dev predictive early inactive preparation advance12ms, seed20279500 5/8, three prep deadline failures but zero physical contacts. This approach alone did not improve reliability. Instrument estimated deadline-window residual/velocities to identify exact actuator bottleneck (without accessing actual state in controller), then adjust physical motion reference shaping. Keep new candidate optional.

700ms measured deadline diagnostics seed20279600: 3/8 strict, zero actual contact faults. Three F failures measured pitch negative overshoot -.033 to -.049rad and returning velocity .79–.92rad/s at immutable deadline; palm residual<.4mm, fingers<.04rad. Two G failures measured ring/pinky residual .08–.102rad despite all fingertip estimated clearance≥7mm. Do not loosen thresholds. Shape wrist pitch to return earlier during cross, and complete inactive finger motion earlier during recovery with unchanged physical final goals and nominal path screening.

700ms reference phase shaping cross pitch return72%, recovery fingers86% (seed20279700): 5/8 strict, all G handoffs passed on executed sequences, but three F deadlines remained. At F deadline pitch -0.036 to -0.048rad, velocity returning .80-.87rad/s despite palm/fingers ready; no contact faults. Increase measured local wrist velocity damping (not physical actuator limits or scoring), test fresh development.

700ms higher pitch velocity damping .75 (previous .45), with reference shaping, dev seed20279800 6/8 strict, cleared all preparation deadlines with 64 actual ons/offs, two actual wrong-key contact cases. This is only a candidate, not release; next correct transient recovery clearance with measured feedback and measured-safe path/reference shaping, no raw actual state. Validated baseline stays750ms.

700ms cross-specific thumb approach damping: when inactive during crossover after 35% of the reference path, and in settling, the same nominal Jacobian/encoder velocity clearance brake is applied only to thumb, with separately recorded count and peak correction. It stops before the press controller; no actual contact signal or scoring change. Gain bounded 0–.05s, shared prediction horizon and position correction bounds. Candidate, not validated.

700ms crossover thumb brake .022s, seed20279900 sourcec6c5087, 7/8 strict with zero physical contacts or force faults; one F preparation deadline failed as estimated pitch still -.037rad at deadline, returning at .779rad/s. The seven regression tests pass. Next reduce pitch reference peak and advance its return slightly, leaving identical gates and measured thumb brake active.

700ms reduced crossover pitch .06rad and earlier return fraction .65 with inactive thumb brake .022s, seed20280000 sourcea386bdf: 8/8 strict, all64 actual note ons/offs, zero physical faults; max event13ms. Candidate only, independent40 reserved seed20280100. No scoring or note timing adjustment.

700ms independent seed20280100, source359eb12, 33/40 strict: zero wrong/nonpad/interdigit/overforce in all40; six G and one F preparation deadline failures, 291/320 actual notes (33 full + 6×4 + 1×3). G failure estimated clearance at deadline≥6.38mm but ring/pinky residual .085–.112rad; wrist pitch sometimes .027rad. F residual -.029rad returning .745rad/s. We retain all gates, and shape recovery pitch and finger references to finish earlier, rather than changing acceptance or controller readiness thresholds.

700ms recovered earlier finger/pitch reference .75/.75, crossover .055rad/.60, recovery pitch .025rad, seed20280200 source d5c2d88: 7/8 strict; zero physical faults, one F deadline, all executed G handoffs passed. Regression7/7. Next address F wrist oscillation with measured early-stage feedforward damping, or preserve .06 clearance and check a bounded phase-specific reference correction.

700ms measured crossover wrist pitch brake gain .018s (max .025rad, only inactive crossover return) seed20280300 sourcef9cb651: 8/8 strict, all 64 actual ons/offs, zero physical faults, max18ms. Fresh independent40 reserved seed20280400, unchanged physical gates.

700ms independent seed20280400 sourcef6bc933: 38/40 strict, 312/320 true notes, no physical contact/force faults anywhere. Two G prep deadline misses; zero F prep failures. Stronger recovery coordination now needed. Existing fully validated750ms unchanged; retain actual gates.

700ms screened ring/pinky F-hold preparation fraction .22, seed20280500 sourcefe6167a: 7/8 strict, all executed recovery phases pass, no actual physical faults, one unrelated F crossover preparation deadline failure before any new preparation. No moving palm or active thumb during this new preparation. Next measure failed F pitch transient and consider higher bounded measured pitch brake; maintain fixed acceptance.

700ms with measured crossover pitch brake .033s, screened inactive preparation fraction .22 and same shaped references, seed20280600 sourcecb7c233: 8/8 strict all64 actual on/off, no faults, worst17ms, seven regression tests pass. Reserve fresh independent40 seed20280700.

700ms independent seed20280700 source395495c: 39/40 strict, 316/320 actual on/off, zero actual wrong/nonpad/interdigit/overforce, all F preparations met. One G preparation deadline missed: investigate measured late inactive finger residual and safe preposition fraction. Do not label as fully validated. Seven regressions passed.

Remaining 20280700 trial7 G deadline measured pitch .026rad, velocity .0207rad/s with finger residual≤.0583 and tips≥8.31mm. All 40 accepted 1,305 nominal ring/pinky preparation updates, no rejects. Reduce recovery pitch reference from .025 to .015 and completion fraction .75 to .65; dev seed20280800 source619c3c7 8/8 strict with zero actual contact/force failures, all64 physical note ons/offs and worst16ms. Fresh independent40 reserved seed20280900.

700ms independent seed20280900 source0759a9b: 39/40 strict, 315/320 actual note ons/offs, no physical contact or force faults. All executed G preparation deadlines passed; one F deadline before the recovery phase. A smaller recovery-pitch reference is not implicated in the F failure. Next use existing nominal-route measured tension wrist reaction compensation (currently gain0) to reduce actual cross-wrist cable reaction on pitch during rapid finger motion, never use hidden perturbed geometry or change gates.

700ms existing unfiltered measured wrist reaction gain .5, seed20281000 source9a586a2: 2/8 strict, six F prep deadline failures, zero contact faults. This gain is NOT adopted. Need design phase-specific filtered reaction compensation or phase lead preserving physical drives, not additional blind gain sweeps.

700ms candidate measured neutral-return pitch residual gain .45, seed20281100 sourcef5ab535, 8/8 strict, all64 physical ons/offs, no physical faults, max15ms; seven regressions passed. Reserve new 40 seed20281200. Hardware stage uncalibrated and explicitly documented; no relaxed gates.

**700ms strict milestone** seed20281200 sourcec6fc5f5, 40/40 independent, all320 physical ons and offs, no actual contact/force faults and all rearmed. Measured signed neutral-return pitch feedback eliminated the remaining F preparation settling issue while retaining screened inactive ring/pinky preposition, true fixed cues and all acceptance gates. 7 regression tests passed. Active carriage Z is used and physical stage is uncalibrated (not hand-only). Exact summary and command committed. Next shorten to650ms with unchanged gates.

650ms initial dev seed20281300, 0/8 strict, zero actual contact faults; 4 F and 4 G deadline misses. At F measured wrist pitch -.026 to -.028rad, 4–16ms late, other residual ready; at G active index residual .100–.118rad and wrist velocity up to1.02rad/s, 12–22ms late. Need overlap inactive index preparation within F hold while preserving its thumb-clearance, and cross return correction. Baseline700 retained.

650ms screened inactive index fraction .22 plus higher cross residual .65, seed20281400 source2c60537: 0/8, actual interdigit contacts in three cases and one actuator range rejection. Nominal short position segment clearance did not reliably predict dynamic finger motion. Do NOT adopt or relax safety constraints. Need dynamic predicted clearance including measured velocity and bounded incremental index reference, or different stage/trajectory planning. Next bracket 675ms with validated 700ms controls, no index preparation.

675ms bracket, seed20281500, validated700 control stack and shorter transition durations .165/.155, 4/8 strict, all F passes, four G readiness deadlines missed, zero contact faults. Diagnose measured recovery residual and improve without unsafe index preposition.

675ms separate G index reference fraction .60, measured wrist residual .35 during recovery, seed20281600 source db6fe43: 3/8 strict; three F and two G deadlines missed, zero actual physical faults. 7 regressions pass. Next evaluate predictive handoff based on observed full-state position/velocity: require forecast convergence to the *same* readiness envelope and conservative nominal clearance, rather than waiting for all settled residuals to be currently within envelope. Fixed actual cue, hold, contact and force gates remain unchanged; no index prep during F.

675ms measured convergence forecast handoff with unchanged pose envelope, seed20281700 source6887270: 8/8 strict, all64 actual ons/offs, no physical faults, worst13ms. New independent40 seed20281800 reserved. Controller uses encoder-only forecast, physical gate unchanged.

675ms independent seed20281800 source0c6cf0a: 36/40 strict, zero contact/force faults; three F, one G preparation deadline misses. Forecast helped but did not provide full reliability; preserve 700ms validated. Next instrument exact forecast rejection reason and measured state velocities, redesign instead of widening forecast safety margins.

675ms filtered nominal-route measured tension compensation gain .20, tau12ms, bounded torque request ±.020Nm, seed20281900 source97a3c5d: 8/8 strict, all64 actual ons/offs, zero contacts, max17ms. Fresh40 reserved20282000. Must not use randomized true route as feedback.

675ms independent seed20282000 source6025552: filtered reaction gain .20 candidate 33/40 strict, F preparations all met; seven G preparation fails, four of these show actual wrong-key contacts during recovery. Do not release. Filtered compensation appears useful in crossover but not recovery; test explicit controller-requested phase-gated crossover compensation while restoring prior measured recovery controller. Preserve all physical acceptance gates.

675ms crossover-only filtered reaction mode (explicit delayed controller command, fade6ms) seed20282100 source663accd: 7/8 strict, all F deadlines and zero physical contacts, one G readiness deadline miss. This removes the actual recovery-contact problem seen under always-on reaction compensation in development; independent acceptance still pending. Next focus recovery phase.

675ms earlier G index fraction .50 (versus .60) and recovery pitch residual .45 (versus .35), crossover-only reaction mode, dev seed20282200: 5/8 strict, three G prep failures, no contact faults; not better. Next separate measured G index control from other digits in recovery using bounded position/velocity anticipatory shaping based on local encoder response, or identify the actual phase and compare matched development seeds; do not simply relax readiness or acceptance. 700ms remains verified40/40.
