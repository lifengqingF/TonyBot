# M7 attack on the fixed long assembly

The diagnostic is the G5 held over D5 subset of bar 13, without the intervening Eb5. G5 target 5000–8600 ms, D5 6800–7700 ms, historical 1851 score clock. All runs use continuous startup, 18 motor requests, stage2 reference, 7 mm mount and rail, stock backing and 4.8 N M1 preload, direct synchronized three-view semantics, SSI inner loop, original mixed caps and coastA on D5. No sensor, fixture label or feedback from physical scoring was added. Load numbers refer to D5 only.

## What the matched replay shows

All four 50 g replays agree exactly with the previous coast-new rows outside config, including event times, contacts, motor statistics, and faults. The new g_trace samples at 0.5 ms. Columns are step start ms, M7 request A, applied control, signed surface distance mm from forward buffers, passive slider mm and key depth mm after integration, key contact N. Closing speed uses the last interval to first contact. It includes discrete sampling phase. Penetration is the model's geometric contact overlap, not measured material compression. The slider has a separate 800 N/m spring and 3 Ns/m damping.

* 20316400 first touched at 4931.5/4932.5 ms. At step 5000 the key had reached only 5.81/5.62 mm by step end. The 7.5 mm trigger and registration both occurred on the step ending 5020.5 ms. The delay lies in loaded travel, 89/88 ms from touch, despite a 20 ms change in image age. Audio delivery was not measured.
* 20316401 at 20 ms approached at 813 mm/s. Surface overlap peaked at 1.02637 mm at 4934, only 2.5 ms after first contact, with slider 0.555 mm and key 0.134 mm by step end. At 40 ms the approach was 739 mm/s and peak overlap 0.828 mm. Both were visually admitted. An image of that impact arrives too late to brake it.
* The push ablation adds up to 75 mA over 4936–4980 ms using the clock and a valid 4880 ms descent estimate. It brings the slow pair to +4/+4.5 ms but leaves the 1.02637 mm peak unchanged. Split also subtracts up to 32 mA over 4901–4939 ms at 20 ms age, fading to zero at 40 ms where the existing ramp is slower. This reduces the failing approach to 742 mm/s and overlap to 0.741 mm. The matched data support changing the approach first. No material replacement or coupon is justified yet. They do not isolate solver phase from material behavior.
* The boost ceiling 0.656 A is local, before the existing time78 contribution up to 17 mA. Peak request 0.673 A leaves only 2 mA modeled reserve against 0.675 A. Thermal feasibility and manufacturing tolerance remain unknown. Hand-shaped schedule frozen in 2ca5694 before holdout, no learned weights.

## Reproduce from training in an empty output namespace

```
python -m openhand_rl.little_screen artifacts/reduced18/g7-stock match stock
python -m openhand_rl.little_screen artifacts/reduced18/g7-match match split push
python -m openhand_rl.little_screen artifacts/reduced18/g7-fresh fresh split
python -m openhand_rl.little_screen artifacts/reduced18/g7-loads loads split
python -m openhand_rl.little_screen artifacts/reduced18/g7-control fresh stock
python -m openhand_rl.little_audit docs/reduced18-g7.csv g7-stock g7-match g7-control g7-fresh g7-loads
```

## Results

28 from-start physical simulations, including four archive replays. Strict counts below also pass the extra absolute M1 reaction screen of 40.5 mNm. No gate changed. g_local in the CSV checks G5 events, timing, span and pad only. Use engineering_pass for the entire trial.

| D5 load and sample | Original M7 | Push | Split |
|---|---:|---:|---:|
| 50 g matched 20316400/01 x 20/40 ms | 1/4 | 3/4 | 4/4 |
| 50 g new 20316500/01 x 20/40 ms | 3/4 | — | 4/4 |
| 46 g same new fixtures | — | — | 4/4 |
| 54 g same new fixtures | — | — | 0/4 |

Two new independent mechanics seeds only. Varying D5 load repeats the same four G5 approaches. Original M7 missed one new 50 g run by G5 onset +21.5 ms. Split achieved 8/12 new strict sequences, 24 registered on/off pairs and 24 single spans. All twelve G5 local checks passed, onset −4 to +7 ms, release +3 to +4 ms, hold 3597–3607 ms. Max surface overlap 0.92878 mm, force 2.1922 N, peak absolute M1 reaction 39.8891 mNm, minimum reported gap 1.8901 mm, no slack or clipping. Every heavy D5 missed both timing and duration (+24 to +36.5 ms, 865–879.5 ms hold). Earlier coastA heavy delays of +26 to +63.5 ms used different fixtures. No matched heavy improvement is inferred.

No promotion, Eb5 bridge or complete bar. Next isolate D5 loaded travel using bounded support after approach, constrained by the light onset as early as −13 ms and hold as long as 917.5 ms. Advancing the whole command by 16.5 ms would risk both. No new fault qualification (previous loaded withdrawal residual about 79 ms), stock 142 regression rerun, bilateral result or hardware claim. 450 reduced18 software tests passed separately.
