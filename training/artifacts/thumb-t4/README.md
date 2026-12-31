# T4 new thumb + physical wrist/palm and cross-key mobility

25 actual actuators, CMC/MCP/IP thumb and four ordinary phalange chains,
physical palm xyz and yaw. Reachability screening tests candidate palm
poses using separate static simulator data, not live-state teleporting;
actual motion is clearance-first, distance-adaptive analytic waypoints
with measured servo settling. Physical key contacts and force feedback
are real. No numeric wrist-policy training claim: wrist planner analytic,
learned thumb depth policy adapted to mobile/mixed/short reach; original
P1 normal and short T3 normal policies chosen by reach, preserved. Original
T1 thumb independent model preserved. Mixed-color contact points calibrated
to actual lever and 10ms known black-cue preview, physical cue timestamps
not changed. Initial teacher dev 77/80 with 3 geometry reach failures
retained in thumb-t4-dev, no unattempted case counted as success. Refined
reach candidates and key positions, new physical teacher80/80, 12,552
observed applied depth-increment examples, 85 epochs, MSE
.007989→.001190. Model SHA b816d1ec4230c0f8fd41ecb21271be9c5d510c4f4cc2431fc5f5c5d6e7bb7ba1.
Final code ec0d073b8e2d1ba90d9e13ab672cfaecab8ca342. Fresh dev seed20270137
24/24; untouched test seed20270138 100/100 complete episodes, 225 groups,
525 presses+525 releases, 1050/1050 events, all32 keys 48–79, 350 white
175 black. Thumb 117 actual presses: 76 white,41 black; all five digits.
All four task families25/25, 150 simultaneous groups, max skew18ms
(white five6ms, black pairs5ms, mixed18ms). No missed/extra/wrong/nonpad
or inter-finger collision, zero 4N per-key simulated cap breach, all
rearmed. Peak per-key1.820N, total peak5.879N. Measured wrist angle at
contact -18.056° to +17.862°, minimum absolute9.190°, palm lateral span
498.053mm and longitudinal100.550mm. Loaded pose error max1.421mm,
yaw0.166°. Preparation median1.408s p95 1.543s, prior parallel P4 median
2.022s => 30.37% shorter (different hand morphology and planner; not
a same-model controlled speed experiment). After-readiness press median
107ms p95 117ms, release54/59ms. Phase bins [57,38,43,48,39].
This is still modest cross-key tempo, not continuous musical performance.
User-requested T3 adjacent underpass preserved; wider middle-key underpass
not claimed. Next T5 uninterrupted 5-min random load/sequence final
geometry, with actual travel timing and final event gates. Six-view
replays from actual held-out cases, no audio, no real hardware.
