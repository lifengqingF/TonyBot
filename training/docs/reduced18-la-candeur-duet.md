# La Candeur • opening replication and written right-hand dyads

## Score and scope

I visually checked the local op100-p3.png rendering of page 3 (printed 2), the 1851 Paris Benoît aîné plate 410 B BnF scan, IMSLP 888592. The last bar of system two and second bar of system three are m9 and m11. Each has F5 D5 C5 B4 twice in eighths. Only the first 5 in each is printed. The fixture infers 3 2 1 then 5 3 2 1. System three bars one and three (m10 and m12) show vertically aligned whole notes C5 and E5, marked 2 below and 4 above. These are chords for the right hand while the other hand moves. An independent upper voice in m13 falls outside this study. The historical fixture is unchanged.

This isolated experiment starts at 1.35 s to allow the arm to move left using shoulder yaw and wrist deviation. The hand uses the previous absolute key layout, centered cameras, 7 mm mounting, front case and bed. The 900 ms eighth is a practice tempo. m9 and m11 now target 900 ms of actual hold, m10 and m12 7,200 ms per key. No shortened substitute pulses. For a complete phrase the first dyad starts at 8.55 s, releases at 15.75 s as m11 starts, and the second starts at 22.95 s and releases at 30.15 s. This checks written times, not artistic legato, dynamics, tempo or a connection from m8.

## Boundaries and evaluation

The opt-in duet policy groups equal onsets and uses maximum shared support to avoid summing two arm commands. Lateral correction uses the calibrated projection of a visible pad. Both fingers must pass the individual <8 px alignment test on one accepted exposure in the original preparation window, with triangulated observations and original order, identity, 45 ms age and 30 ms stream checks. A missed deadline latches the existing halt. The direct three-view semantic path uses neither key/contact truth nor joint feedback in policy. SSI driver measurements stay inside the drive. Nominal current limits remain 0.675 A on M1,3,5,7,11,12,18 and 0.5 A elsewhere. Trials are manual waveform and parameter screens. No learned model, RGB equivalence test or physical qualification here.

A separate score audit associates each physical key event uniquely by pitch, type and occurrence. Its 400 ms search radius supports diagnosing late attacks, never acceptance. Each on, off and hold must individually meet 20 ms. Simultaneous notes also require at most 20 ms between physical attacks and between releases, one semantic frame period. Either within-chord ordering is valid. A duplicate, missing or extra event fails. The contact window retains 190 ms pre-onset and 90 ms after intended release, now relative to the written duration. Exactly one intended pad span per attack and no extra spans, late recontacts, collisions, excess joint excursion, pad travel, force, slack, clipping or unready fingers. The original detached evaluator is separate. Faulted release and vertical unloading remain unresolved.

## Reproduction

Use training as the working directory. The raw records include source digests, permissions, events, contact intervals, force and drive summaries. Audit rows in [CSV](reduced18-duet-results.csv) count identifiable physical pairs, including out-of-time pairs. Only strict indicates a complete pass. Seeds tested with two conditions are paired, never two independent mechanical samples.

Opening replication used the existing independently restored verify-964d63a worktree. The 20312711 stackHi40 122-attack run yielded 244 events and passed. The complete row compared equal after excluding semantic elapsed_s and provider_s. This seed was previously held out. The rerun is not new statistical evidence.

```powershell
python -m openhand_rl.semantic_candeur replay --touch paired --centered --seed 20312711 --rail --setback-mm 7 --policy lead --base stackHi --delay 40 --count 122 --repeat --adaptive
python -m pytest -q (Get-ChildItem tests/test_reduced18*.py).FullName
```

The table gives arguments after python -m openhand_rl.candeur_duet and a new output directory. Use the indicated revision for the original source and logging schema.

| Output | Commit | Arguments |
|---|---|---|
| du-first | ed4ccf0 | --seed 20312800 --segment chord line --base reference stackHi |
| du-seat | ee26a8f | --seed 20312800 --segment chord --shape seat ease firm level |
| du-glide | ebd1062 | --seed 20312800 --segment chord --shape arc soft press even low |
| du-balance | 65e3644 | --seed 20312800 --segment chord --shape dual dual2 dual3 dual4 dual5 |
| du-stage | 1f6ca64 | --seed 20312800 --segment chord --shape pad1 pad2 pad3 pad4 pad5 |
| du-push | 0b970d1 | --seed 20312800 --segment chord --shape push1 push2 push3 push4 push5 |
| du-cue | 574bd7c | --seed 20312800 --segment chord --shape cue1 cue2 cue3 --base reference stackHi |
| du-held | 574bd7c | --seed 20312810 20312811 --segment chord --shape cue3 --base reference stackHi |
| du-line | dce7981 | --seed 20312800 --segment line --shape song1 song2 song3 song4 |
| du-shared | 2b88363 | --seed 20312800 --segment line chord --shape set1 set2 set3 set4 |
| du-reach | 33917fb | --seed 20312800 --segment line --shape reach1 reach2 reach3 |
| du-match | 33917fb | --seed 20312810 20312811 --segment chord --shape reach2 --base reference stackHi |
| du-phrase | 33917fb | --seed 20312800 --segment phrase --shape reach3 --base reference stackHi |
| du-transition | f6e048b | --seed 20312800 --segment phrase --shape pass2 --base reference stackHi |
| du-load | f6e048b | --seed 20312810 20312811 --segment chord --shape pass1 pass2 pass3 |
| du-key | 210d5cf | --seed 20312820 20312821 --segment chord --shape written --base reference stackHi |
| du-final | 210d5cf | --seed 20312820 20312821 --segment phrase --shape written --base reference stackHi |
| du-recheck | 210d5cf | --seed 20312810 20312811 --segment chord --shape written --base reference stackHi |

## Results and failure history

The stock chord timed both keys on 20312800 but produced 19 and 17 contact spans, a joint limit fault and ring drift onto D5. The early line had slack and excess pad travel. The support, glide, balance, stage and push screens show that more drive can induce contact interruption. The staged approach first preserved contact while missing timing. Advancing the approach then passed six development trials across three settings on a single fixture. The narrowest gap on the previous opening was 1.618 mm. Early chord development was worse at roughly 0.72 mm.

The first frozen cue3 failed 4/4 new runs on 20312810 and 811. The lighter case split ring contact by one simulation step. The other case missed C5 timing and exceeded joint tolerance. The shared family bounds lateral corrections to 16 mA for index and ring, improving the measured gap but initially blocking the next little finger. Reach3 allows 36 and 40 mA for little and thumb and completed isolated m9 once on 20312800. The two reach3 phrase runs stopped before m10 with missing permission. Pass2 reached 20 physical pairs on stackHi40, with 24 spans, excessive pad travel, joint and timing failures. Reference20 stopped at eight pairs.

The written candidate retains the staged rise, limits common support, uses optical spread correction throughout the hold, and starts the isolated chord 52 ms earlier in the waveform with 24 mA follow-through before index scaling. The preceding B4 changes loading in the phrase. It uses 22 and 41 ms advances for index and ring with up to 44 mA alignment trim. Selection is by scheduled context only. No change to target event times.

## Frozen evaluation at 210d5cf

* Isolated m10 dyad on 20312820 and 821, each reference20 and stackHi40, passed 4/4. Each produced two actual on/off pairs with just two continuous intended spans. Hold 7181.5–7191 ms. Worst individual event error 19 ms, maximum onset skew 8 ms and release skew 6 ms. Peak summed load 1.4911 N, peak current 0.549 A, minimum finger and case gaps 7.256 and 3.325 mm. No slack or clipping. The worst joint excursion is 0.004924 rad against 0.005 rad. Margins are narrow.
* Same frozen isolated policy on the earlier 810 and 811 fixtures passed 0/4. Both 810 cases split contact, both 811 cases missed timing and duration with up to 28 ms event error. The new pair of fixtures cannot establish robustness.
* The independent four-bar phrase used the same two new fixtures as the isolated experiment. Each of four trials generated 20 ordered physical pairs and 20 spans, 80 pairs in total, without extra keys, post-off contacts, slack, clipping or case collisions. **0/4 strict**. All exceeded the 1 mm pad penetration criterion (1.054–1.280 mm). Three exceeded the 0.005 rad joint criterion (up to 0.005600). Two missed timing and duration and one also missed synchrony. Eighth holds 881.5–901.5 ms, whole holds 7174–7204.5 ms. Worst individual error 21.5 ms, onset skew 21 ms, release skew 7 ms. Peak summed force 3.167 N rounded up, peak current 0.5544 A. Minimum ring/middle gap 1.704 mm, case gap 3.361 mm.
* Inspect the m10 release into m11 before integrating with the opening. Three maximum penetrations were the arriving little pad on F5 around 15.718 s. The other was the thumb on B4 at 18.405 s. Every failing joint peak involved ring_bend2 around 15.773 s. These are offline diagnostics only. Explore unloading the departing ring earlier within the timing gate and smoothing little-finger approach while preserving the other held key.

The 79 original records include 14 strict passes across different tasks and parameter searches. Pooling them would not estimate a deployment success rate. All 280 reduced18 tests passed. No connection to the opening, hardware safety validation or deployment.

A separate export of 210d5cf containing only training/openhand_rl and dist reproduced the reference20 isolated pass on 20312820 and contact failure on 20312810. All row data matched except provider and elapsed time. No extra full worktree was created.
