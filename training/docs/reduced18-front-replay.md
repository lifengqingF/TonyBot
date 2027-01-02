# Held G5 to front-row D5, causal controls

The actual 1851 BnF bar 13 clocks used here are G5 at 5000–8600 ms, D5 at 6800–7700 ms. Eb5 omitted. No full bar claim. Same long passive installation, fixed 7 mm setback with case and bed, 18 SSI drives, original mixed limits. Only measured three-view semantic markers, permissions and clock enter the new requests. All physical outputs below are simulator evidence. No change to softD isolation, time78 entry, stock142 or the original event, contact, drive and joint gates. No stock142 rerun or safety qualification.

## Restoration before interpretation

1843ffb implements a deliberately in-process, single-use offline check on direct, fixed-delay runs. At step 10201 (5100.5 ms) between command updates, capture mjSTATE_INTEGRATION (MuJoCo 4.2.0, mask 32767, 843 values including 87 warm-start components, no extra history entries here). Also copy MjData for the cached contact and geometry arrays. Applying mj_forward would resample state. The installation model is shared read-only. Deep-copy one connected graph with the piano latch, FOC phases, encoder and current history, thermal drive, pending request, visual controller, recognition and rail RNGs, estimator, two queued packets due at 5120 and 5140 ms, and scoring accumulators including open span aliases. The fixed delay has no random draws. Restore only in a separate diagnostic trial with the same XML, settings and code. The runner skips the prefix on restore. Snapshots stay in RAM. Recreate them with the commands below. No portable checkpoint compatibility claimed.

At every remaining 0.5 ms step before physics integration hash full integration state, all requests, effective driver currents, contact geom IDs and distances. Compare complete final rows including all event times, spans, measurements, faults and permissions, excluding only provider and elapsed wall times. Both continuous rows also match the previous archive. StackHi40, seed 20315000.

| Run | Identical suffix steps | Result from original continuous run |
|---|---:|---|
| softD index13 | 6599 | D5 strict pass |
| softD hold13 | 8399 | Wrist pull slack at 5763 ms, D5 denied, G5 on 5017.5 and off 6768 ms, little_bend2 excess at 6794 ms |

The compact checkpoint.audit files contain hashes plus 50 ms offline samples [ms, requested A, effective A, wrist pull N, yaw rad, deviation rad, optical biases A]. First front-single and front-held attempt omitted forwarding the diagnostic object. The exclusive output check refused duplicate writes. Both original continuous controls are archived. Corrected front-single2 and front-held2 are authoritative. No restart counts as a new pass.

## Matched development

The same age and pose calibration produced these differences at 6600 ms. The index marker shifted from −20.71 to −45.42 mm in X. Yaw was .0371 vs .0389 rad while wrist deviation was −.1002 vs +.0504 rad. Wrist M17 changed from −.2913 to −.4426 A and pull tension fell from .771 N to zero. M8 went from .035 to .1539 A. G5 also changes scheduled support, registration and spread. This comparison alone cannot isolate load.

freeM7 removes only the final G5 flexion request with the G5 schedule and optical loops running. It failed G5 by design. Wrist slack persisted from 5759 ms. D5 was admitted at x −20.12 mm and sounded 46 ms late. Thus wrist slack does not require G5 contact. The lateral error depends on the active little finger and closed-loop response. This is not a pure external-load perturbation.

All following development contrasts used the same stackHi40 installation. Start with 85 mA of wrist relief eased over 880 ms from 5180. Add M4 preposition from observed middle X, or yaw M12 and inward M8 from observed index X. Slew limits .15 mA/ms for extra M4 and .003/ms for normalized rotation. Existing little marker feedback stays active. No pivot constraint on G5, no command using contact or ground-truth state. The model still has real pad reaction. Tangential support independence has not been proven.

| Profile | X at 6600 mm | Min finger gap mm | D5 |
|---|---:|---:|---|
| rest17 | −45.34 | .52 | denied |
| fan4 | −45.19 | 4.35 | denied |
| turn8 | −32.78 | .58 | denied |
| both48 | −32.66 | 3.07 | denied |
| fan plus yaw12 | −41.00 | 4.38 | denied |
| fan plus fold8 | −36.61 | 4.43 | denied |
| match48 | −25.47 | 1.33 | on +4 ms, joint fail |
| digit48 | −25.47 | 1.33 | on −3 ms, strict pass |

Relief prevented slack throughout this matrix. M4 primarily opens space. M8 and M12 together move the index toward D5. match48 uses up to −64 mA yaw and −120 mA little spread with up to 29 mA middle correction from measured relative spacing. The legacy second-note permission applied an unintended −108 mA M3 and −16 mA M4 middle clearance pulse intended for Eb5. match48 exceeded the .005 rad joint tolerance at middle_bend2 (.00704 at 6672 ms). digit48 alone routes that pulse by actual assigned digit. No joint or key signal used for this correction.

Development digit48 passed 3/4 on 20315000 reference and stackHi each at 20 and 40 ms. Reference20 D5 held 924.5 ms with 1.01976 mm compression. Freeze a94f660. Peak observed branch tension 29.1502 N raises the provisional planning load to at least 29.16 N and 58.32 N at ideal reversal before safety factors. No hardware rating inferred.

## Independent continuous trials

Two fresh seeds each paired across two conditions. Each trial started from the beginning. Hardware and delay co-vary. All eight runs had both intended weighted keys on and off with one span each. No neighbor contacts. match48 0/4, every case violated middle_bend2 (.00701–.00710 rad), two also failed G5 timing. digit48 1/4. Do not promote or add the omitted Eb5.

| Seed | Condition | G5 error ms | D5 error ms | D5 hold ms | digit48 |
|---|---|---:|---:|---:|---|
|20315300|reference20|+13.5|−9|920.5|hold|
|20315300|stackHi40|+18|−1.5|913|pass|
|20315301|reference20|+20.5|−4|916|timing|
|20315301|stackHi40|+22|+1.5|910.5|timing|

Fresh digit48 maximum .98855 mm penetration, 3.032 N, .00330 rad excess, .66230 A peak, minimum modeled current reserve 12.70 mA, branch peak 29.025 N rounded up, gap at least 1.628 mm and case clearance above 9.82 mm, zero slack or clipping. A millimetre-scale gap cannot be certified from these marker estimates. The two late G5 attacks precede the new M17 ramp and cannot be fixed by changing D5 release. Unloading after loss remains unqualified.

## Calibration proposal only

With no repertoire running, use a surveyed rest plane and two spatially separated visible patches on the key front, checked against rigid case dots. Log synchronized capture/receipt and known commanded current against apparent displacement under slow rising then falling bounded ramps with separate finger and support profiles. Reject missing views, disagreement, occlusion, motion of fixed references and unexpected lateral drift. Require repeatable unloading before accepting a local displacement/current envelope. Store uncertainty and hysteresis by physical key and setup, never fixture seed. Slow response cannot by itself identify high-speed onset. Validate dynamic transfer independently before any correction. No calibrated key-motion adapter or physical stop exists here. Neither true downweight nor simulated key depth is a controller input.

## Reproduce from training with unused output paths

```
python -m openhand_rl.front_replay replayHeld hold13
python -m openhand_rl.front_replay replaySingle index13
python -m openhand_rl.descent_screen factor frontdev freeM7 rest17 fan4 turn8 both48
python -m openhand_rl.descent_screen yaw frontdev yaw12 fold8 match48
python -m openhand_rl.descent_screen dev prehold digit48
python -m openhand_rl.descent_screen fresh frontcheck match48 digit48
python -m openhand_rl.preflight_audit audit.csv front-held front-single front-held2 front-single2 front-factor front-yaw front-digit front-fresh
```

The CSV covers all 24 continuous records, including duplicates and deliberately failed controls. Final reduced18 suite 391 passed. Local increment requires 17a960d450ce7a38b3a012dce8823c546da371a9 following the previous preflight archive.
