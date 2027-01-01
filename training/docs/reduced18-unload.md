# M11 unloading through remaining motor groups

Local opt-in 900 ms study on a7a9ae3. Retain all 18 rotors, stock passive plant, mixed current caps, Direct three-view permissions, [base/pair/broad attack profiles](reduced18-touch.md), [SSI approximation](reduced18-local-foc.md), and [existing relief and containment audit](reduced18-group-trip.md). This is scheduled fault handling. No learning, extra motor, direct joint control, extra sensing, or runtime pose, contact or key-state feedback. The selector takes the trip ID and timestamps and snapshots the previous accepted current. Geometry, forces and shaft measurements below are evaluator-only.

## Geometry and rationale

The assembled MJCF has 5 mm reels on M9/M10/M11. M9 opposition rotates about local +Z at 8 mm effective radius. Pronation follows about local +Y through the existing soft polynomial equality, nominal ratio 0.6. M10 routes over MCP and IP about −X at 7.4 and 4 mm, with IP nominally 0.65 MCP. Neither hinge allows commanded hyperextension beyond its straight stop. M11 uses the 7 mm abduction sector about −X. With this axis unavailable the two loaded lines equalize. Frozen M9 opposition leaves the 5 mm radius thumb pad over the key. A larger opposition magnitude and subsequent finger curl reduce forward reach. Yaw countersteers the lateral component of this motion. These are effective moment arms in an idealized routing model.

Measured resting front F4 surface spans x=12.25–34.75 mm and y=0–55 mm with top z=40 mm. G4 begins at x=35.75 mm. On the development hold fault, broad relief ended at pad center (32.25, 13.27, 44.93) mm. The curl endpoint was (25.04, −21.37, 14.54) mm. This releases by passing the front edge and dropping below key height. The bench has no piano case, front rail, fall protection or mechanical stop there. It cannot qualify this path for a physical instrument. Even before ground clearance concerns, transient contacts invalidate containment.

## Bounded selection

Each stage uses cubic smoothstep between latched and target currents. A local trip on M11 leaves the original zero target and 125 µs current decay. The rejected SSI frames start 125 µs before detection. Status and delivery take 500 µs each, then the next 1 ms boundary. The first latched sample is 1.875 ms after detection. Timing is assumed, not measured. Other axes retain relief unless listed below. No channel is told to track a joint position.

* 34fcaf4 compares relief, arc, sweep, tilt and fold on stackHi 20311751, 40 ms, broad, 3317 ms injection. Arc moves M9 to −335 mA. Sweep adds M12 and M18 changes, tilt also uses M14 and M16, fold uses M10. Each reaches a zero-pressure endpoint but touches G4 en route. Arc's last contact is past 7.47 s. An endpoint sample alone is inadequate.
* ba3b013 compares guide, tuck, slowarc and early at 3167 and 3317 ms. M12 recenters while M9 withdraws, with staged M10 flexion. Repeated edge contacts persist.
* f16eeb3 freezes curl after comparing pivot, curl and glide at 3167, 3239 and 3317 ms. Each first eases M9 by +55 mA over 45 ms then moves to −335 mA over 165 ms. M12 goes to −65 mA and M18 to +224 mA over 90 ms. M10 reaches +108, +145 or +75 mA respectively over 65 ms. The other relief ramps include M13/M15/M17 at +280/+200/+120 mA over 60 ms. Curl had the fewest spans of these three on each development case, still far too many. This is the only candidate evaluated beyond selection. The extra posture only executes on an M11 trip. Under M1 trip the selector remains the original relief.

The M9 and M10 final nominal motor torques at 0.060 Nm/A are −20.1 and +8.7 mNm. Quasi-static tension differences at 5 mm are −4.02 and +1.74 N before losses, with 3 N common preload. M9 still requires holding power after the last contact. Reported interlock.target_A is the original relief vector before the staged override. For actual applied commands inspect unload_rows. Each row sampled every 5 ms after detection and on the last bin gives bin start ms, thumb pad xyz in metres, op/pronation/MCP/IP/abd rad, F4 and summed key contact N, then M9–18 accepted requests in A. The terminal driver current is separately recorded. Snapshots are not sub-bin clearance guarantees.

## Validation protocol

Run `./docs/reduced18-unload.ps1` from training with the MuJoCo environment activated and an unused output directory. It runs the real route_screen entry point, then unload_report. [Summary CSV](../artifacts/reduced18/unload-summary.csv) batch and case identify each raw JSON. The 100 runs comprise 22 development and 78 paired validation runs. Original development paths are retained. Replays with the final superset may differ in source metadata and wall time. Local reduced18 tests passed 226/226.

Matched stackHi 20311751 (40 ms) and independent reference 20312001 (20 ms) have all three waveforms. Independent stackLo 20312002 (40 ms) adds broad only. Each uses the same normal and M11 fault starts 3167, 3239, 3317 and 3394 ms for relief and curl. These are −83, −11, +67 and +144 ms from planned F4. The reference also compares four M1 faults at the corresponding G4 phases. Normal pairs repeat the same control and do not double the independent sample count. The original strict musical result is sustained. Every interruption fails music. The unchanged containment score rejects any new contact span or onset after detection, late contacts and physical faults. clear_500 is a separate endpoint diagnostic requiring no contact in the last 500 ms, no unreleased fault and summed final key pressure at most 0.010 N. A new span can be a short interruption on one geometry pair. Summed span times can overlap. Sampled front bottom is the pad center height less 5 mm where its center is at y≤0.

## Results and disposition

|M11 cohort|Final 500 ms clear|Contained|Later notes|New spans|Late records|Wrong-digit trials|
|---|---:|---:|---:|---:|---:|---:|
|Matched relief|0/12|0/12|2|38|20|4|
|Matched curl|12/12|0/12|2|374|295|0|
|Fresh relief|0/16|0/16|1|44|17|2|
|Fresh curl|16/16|0/16|1|371|259|0|

No promotion. Curl reduced terminal summed pressure from 0.07276–0.08037 N to zero across all 28 pairs, but last contact ended 638–1026 ms after detection. New spans increased from 82 to 745 even though their mean summed duration fell from 4175 to 726 ms per trial. There were three later onsets under each setting. The sampled front pad bottom dropped to z=4.82–5.91 mm versus the 40 mm resting key surface, with the center reaching 23.94–24.85 mm forward of the key edge. This relies on empty space below the front edge. A physical solution needs a way to raise the unloaded thumb while still over the key or a protected return path verified against the actual piano envelope. Sliding the pad off the keyboard is rejected.

M11 curl had no collision, slack steps, joint faults, command or limiter failures. Relief had one joint fault. Bank peak request was 0.640 A. Across the M11 pairs the minimum modeled line load was only 0.0134 N and peak 9.183 N. No material strength, creep or real slack margin is established. Mean estimated bank copper energy from trip to trial end rose from 6.246 to 7.355 J. All 28 candidate M11 latches were audited for actuation latency and disabled commands and terminal current.

The seven paired normal records and four M1 pairs were identical after excluding the posture label and wall time. Normal strict results were 3/7 per selector. The known stackHi base still split G4 contact, both shaped variants passed there. On fresh reference only base passed, with hold and timing failures on both variants. Fresh stackLo broad failed timing. M1 containment remained 3/4 with release recontact. Neither the endpoint metric nor absence of wrong-digit contacts overrides the original strict score.
