# La Candeur • measuring approach and playing the first repeat

This is a right-hand detached drill from the unchanged 1851 Benoît aîné Paris edition (plate 410 B, BnF scan IMSLP 888592, PDF page 3), fixture la_candeur_v1.json. Each eighth takes 900 ms. The 160 ms pulse target applies even to longer written notes. Onset, release and duration each have a 20 ms tolerance. See [installation and earlier landing trials](reduced18-la-candeur-landing.md). No claim of printed tempo, articulation, left hand, learned weights or hardware validation.

## Observations and intervention

In the earlier 69-note reference runs 20312620 and 20312630, the first A4 approach heights 90 ms before onset were about 59.5 and 59.4 mm. The first low G4 heights were about 51.1 and 51.2 mm. Later observations have little useful lead after 40 ms transport. The m7 opening B4 provides an earlier local probe. We take the middle fingertip marker at 43,740 and 43,760 ms relative to the traversal, 10 ms either side of the planned B4 attack. The marker can be observed during contact. No key event, contact flag, body state, depth, seed or fixture identifier enters the controller.

The existing calibrated three-view semantic pipeline checks packet order, visibility, identity and freshness. The direct provider computes visible observations from the scene. This experiment uses neither RGB replay nor physical camera measurements. With z in mm at the second exposure and v the 20 ms downward secant in mm/ms, multiply clip((z−38.5)/3.5) by clip((0.34−v)/0.15), clipping each factor to [0,1]. This hand-selected estimate of common lag assumes related responses across different keys and fingers. It may fail with uneven regulation, optical bias or different dynamics. Both captures must arrive within 45 ms. Missing evidence trips the existing halt after the deadline. ROI rejection remains fail-closed. Detection cannot guarantee unloading an already loaded key.

At eabfe2d multiply this weight by 14 ms. At f3e29c0 the thumb also receives up to 4 ms more, increasing linearly over the final 10–14 ms of estimated lag. Only A4 attacks 50/56 and G4 attacks 57/61 in each traversal use the phase advance. Fresh normal strike permissions are still required. The advance tapers to zero from −12 to +40 ms relative to the target. Release uses the original clock. These are bounded changes in waveform timing with the same 18 current outputs and simulated local drive limits. The arm support pulse follows the same phase. No new actuator or safety override.

The 122-attack option verifies the written play order, adds 57.6 seconds to the same 61 cues and preserves the 3.6 s onset interval across the last quarter and rest. The terminal rest is simulated as well. The arm returns under current commands starting at 55.05 s. No plant, tracker, driver, camera, time or permission reset. Stroke indices, samples and permissions stay absolute. Each traversal has separate approach estimates with local times in the log. The second origin is 57,600 ms. The fixed 7 mm installation, modeled rail and bed, centered cameras, original contact and release checks and mixed caps remain in force. Vertical escape after a fault remains unresolved.

## Reproduction

Run from training in a native MuJoCo environment with fresh output directories. Use eabfe2d for the first two commands and f3e29c0 or the final tree for the last two. Each output file contains one physical run including observations, permissions, currents summary, contact spans and key events.

```powershell
$rig = @('--centered','--touch','paired','--repeat','--adaptive','--rail','--setback-mm','7','--policy','lead')
$stress = @('--base','stackHi','--delay','40')
python -m openhand_rl.semantic_candeur time-ref @rig --count 69 --seed 20312630 20312700 20312701
python -m openhand_rl.semantic_candeur time-stack @rig @stress --count 69 --seed 20312630 20312700 20312701
python -m openhand_rl.semantic_candeur time-full @rig --count 122 --seed 20312630 20312710 20312711
python -m openhand_rl.semantic_candeur time-fullstack @rig @stress --count 122 --seed 20312630 20312710 20312711
python -m openhand_rl.candeur_audit time-ref time-stack time-full time-fullstack
python -m pytest -q (Get-ChildItem tests/test_reduced18*.py).FullName
```

## Evidence

See [run-by-run audit](reduced18-approach-results.csv) and raw artifacts/reduced18/time-* records. The reference and stackHi cases of each seed are paired. Only two distinct fresh seeds per stage. Independent reruns check reproducibility and do not add fixtures.

The previous 20312630 matched 69-note case at 1784081 failed both conditions. At eabfe2d stackHi40 passed and reference20 missed attack 61 by 1 ms beyond the limit. Both new fixtures 20312700/701 passed both conditions (4/4). The six trials each generated 69 matching pairs and 69 contact spans. The reference failure motivated the bounded extra thumb lead. It remains in the record.

At f3e29c0 the full uninterrupted 115.75 s drill passed both paired conditions on the reused 20312630 and all four conditions on the two new 20312710/711 fixtures. All six runs recorded 122 permissions, 122 single continuous intended pad spans and 122 ordered weighted-key on/off pairs each (732 pairs in total). No wrong contact, body collision, late recontact, slack or current clipping. Worst event error 17.5 ms, hold 145.5–173 ms, peak 1.981 N and 0.640 A. Caps are 0.675 A on M1/3/5/7/11/12/18 and 0.5 A elsewhere. Minimum surveyed case clearance 3.408 mm. Little/ring gap fell to 1.618 mm on stackHi40 seed 20312711 at 7.941 s and 1.972 mm on the matched stress run at 65.542 s. These simulation margins are small and provide no manufacturing tolerance guarantee. No broad reliability estimate follows from two independent fixtures.

All 272 reduced18 tests passed. Independent git archive export of eabfe2d including training/openhand_rl and dist reproduced both reference20 69-note records for 20312630 (failure) and 20312700 (pass). The full row matched except elapsed_s and provider_s under semantic. An initial export without dist lacked drive2804.json and did not run. The 122-note cohort is a first evaluation, still awaiting independent replication.
