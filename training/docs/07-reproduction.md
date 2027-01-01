# 07 Reproducing strict R4 benchmarks

## Controller weights
Restore the four original trusted frozen weights into `runs/scale` before running. They are intentionally not committed (runs/ ignored); the repository alone is not a complete restore of the learned controllers. Check each SHA256 against the table. Do not substitute arbitrary weights. The separately retained original weight snapshot includes these exact files; its archive SHA256 is 7d2d46b8d542e6571e2bdf69c36d2f8cf47da9006abf9e7c0fcbb11f3fb80c95. In a real deployment, do not deserialize untrusted models.

| File | SHA256 |
|---|---|
| normal_digit_policy.pt | 37eeb2b86cbde1fbef8826588a5af9ceddf7987348a15614a90a96272999a863 |
| normal_short_reach_policy.pt | c76853f9400380249f234f47eda942b74de991ba796e160acb0f37fb330276b7 |
| thumb_mobile_policy.pt | b816d1ec4230c0f8fd41ecb21271be9c5d510c4f4cc2431fc5f5c5d6e7bb7ba1 |
| wrist_policy.pt | 9fc30cf034d1c765e571ddb8fcde15b3b54160e0d234fd0bd6152e1fda361e67 |

Verified Linux environment Python3.12.16, MuJoCo4.2.0, Gymnasium1.2.3, SB3 2.7.1, Torch2.9.1+cpu, NumPy2.6.0, TensorBoard2.22.0. See training/requirements.txt and root README for install. Restore in a new checkout, confirm hashes, install dependencies then run selected regression tests and benchmark from training directory. The browser's historic 600ms replay is not strict R4 and is not actual hardware evidence.

## 950ms strict milestone
Use clean source 930f5a3 or the later containing the exact same runtime implementation. In training/:

```bash
../.venv/bin/python -u -m openhand_rl.piano_spool_scale \
 --p1 ../runs/scale/normal_digit_policy.pt \
 --short ../runs/scale/normal_short_reach_policy.pt \
 --thumb ../runs/scale/thumb_mobile_policy.pt \
 --wrist ../runs/scale/wrist_policy.pt \
 --out ../runs/strict_reproduce_950.json --seed 20276700 --count 40 --gap .95 \
 --retreat 3 --cross .30 --recover .27 --cross-arch .028 --early 12 \
 --margin 1 --thumb-margin 2.0 --thumb-force-ff .45 --pitch-lift .10 \
 --route-radius .005 --route-jitter .15 --payout --stress --local-feedback \
 --lead-on .174 --thumb-lead .172 --lead-off .091 --pitch-kp .30 --pitch-kd .45 \
 --pre-hover 2 --cross-hover 2 --recovery-hover 2 --cross-lead-extra .016 \
 --recovery-lead-extra .016 --note-leads artifacts/realism-r3/r3_calibrated_leads.json \
 --hold-tol 20 --index-lift -.545 --strict-io --thumb-tension-gain .25 \
 --estimate-stiffness --thumb-guard --cross-robust --cross-search 32 --approach-guard --workers 8
```

For the 1150ms pinned benchmark (source 5d5a2b8, seed20275900), change output, gap1.15, cross.40, recover.35, remove --cross-robust --cross-search 32 --approach-guard. For 1050ms (source7c9244a seed20276100), gap1.05, cross.35, recover.31, same removals. For 1250ms (source4689e4d seed20275700), gap1.25, cross.45, recover.40, same removals. Rerunning a released seed is regression only, not fresh validation. Preserve actual independent score with strict gates; no privileged input allowed.

For the faster 850ms milestone (source9641305, seed20277200) use the 950ms command with gap .85, cross .26, recover .23, retreat6, and append --quick --f-release-clearance 3 --release-extra 1.5. Unchanged weights and strict actual event, force, hold and contact gates.

For 800ms milestone sourcee9622d2, seed20278100: start from 850ms command, --gap .8 --cross .23 --recover .21 --recovery-pitch .05 --recovery-hover 2 --recovery-pinky-hover 1 --recovery-brake .015 --note-leads artifacts/realism-r4/r4_800_targeted_leads.json. Unchanged physical acceptance and all four weights hashes.

750ms milestone source0a1da26 seed20279300: use 800ms command and change --gap .75 --cross .20 --recover .19 --pitch-lift .07 --recovery-pitch .035 --recovery-brake .022, append --recovery-brake-horizon .025 --recovery-brake-cap-mm 4.5 --recovery-palm-brake .02 --predictive-handoff. Same fixed cue/hold scoring and measured constraints.

700ms candidate (not a released milestone; source0759a9b seed20280900, 39/40): use the 750ms command with --gap .70 --cross .175 --recover .165 --pitch-lift .055 --recovery-pitch .015 --pitch-kd .75 --cross-thumb-brake .022 --cross-pitch-brake .033 --pitch-return-fraction .60 --recovery-pitch-return-fraction .65 --recovery-finger-fraction .75 --inactive-prep --prep .22. Existing --reaction-gain remains zero. Independent score and failure raw R4 report preserved; don't count this as fully passed.

Hardware scope of 750ms baseline and 700ms candidates: active encoder-backed carriage Z is used, separate from anatomical pitch; actual stage hardware remains uncalibrated. The 750ms report records 1,465 carriage-brake command interventions; not an isolated causal measurement. A fixed-mount hand-only configuration requires separate validation. See 05-hardware-validation.md.

700ms released strict milestone sourcec6fc5f5 seed20281200: use the 700ms candidate command above, append --cross-pitch-residual .45; all four frozen weight hashes unchanged. 40/40 independent, active Z carriage used; physical stage remains uncalibrated. Earlier candidate results not overwritten.
