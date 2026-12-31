# V4.1 paired speed optimization (nominal success)
Source fbf3ee8a0e1d5f99beffe6f57302de25c5373738; 7,348 actual demonstration/recovery transitions, seed8402, 60 epochs; policy SHA256 a5272ecb66462aa7be01c7036843a1498a10363a1c49199596fd6e46a20d8a32. Archive OpenHand_V41_Speed_Training.zip SHA256 ff034e2fce28050cfe2b0f5fecbf56201af5afcf6d8a307ce4acb68083a97aae, 1,876,726 bytes.
Same preregistered nominal scenarios seed20270103 (20 matched cases), unchanged physics/goal thresholds:
| Controller | Grasp | Hold | Release | Sequence | Grasp/hold/release/sequence successful median, seconds |
|---|---:|---:|---:|---:|---|
| Fixed |20/20|11/20|20/20|11/20|2.45 / 2 / 2.05 / 6.50|
| Prior force |20/20|11/20|20/20|11/20|2.45 / 2 / 2.00 / 6.40|
| V4 |20/20|20/20|20/20|20/20|2.45 / 2 / 2.20 / 6.575|
| **V4.1** |20/20|20/20|20/20|20/20|2.45 / 2 / 2.10 / 6.45|
All zero nominal drops/unsafe. V4.1 complete sequence median 0.125s (~1.9%) faster than V4, release 0.10s (~4.5%) faster. Sequence median peak normal force rises 8.74→9.43 N, below the configured simulated 12 N failure threshold; real hardware safety unverified. No claim that V4.1 beats the older force rule on successful-only speed; rules fail most of the additional holding cases.
Matched fresh stress seed20003: V4 and V4.1 both 5/10 grasp, 2/10 hold, 4/10 release, 2/10 sequence; each had 1 release drop in standalone trials, zero sequence drops, five invalid held-start cases counted as failures. Stress gate not passed. V4.1 chosen as faster candidate in documented nominal envelope only, V4 retained.
Replay nominal_000 from seed20270103: complete sequence 129 control samples ×50ms = 6.45s. Contains 6 semantic views with two frames, force history, explicit goal/phase, learned target and motor action plus physical outcome CSV/JSONL. Peak force 10.36N in actual release, hold drift2.068mm. Stage scripted, semantic geometry simulator truth; no physical hardware validation.
Future migration: training/MIGRATION_FIVE_FINGER.md. Do not start five-finger/wrist implementation until separately requested.
