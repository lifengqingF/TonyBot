# OpenHand Model T Physics Lab — change log

The original release commits are preserved unchanged. Prior platform commits had the generic subject "Update Site source"; their verified functional scope is documented here rather than rewriting history.

| Release | Git commit | Scope | Verification at release |
| --- | --- | --- | --- |
| V2.0 (2026-12-31 AEDT) | `df7e055538e1ac62ecd2c926857c1201cf1c5294` | Official MuJoCo WASM 4.2.0; 8 passive joints, single-motor ideal fixed-tendon differential, independent lift stage, free cylinder with gravity/contact/friction, A/B experiments and CSV export. | Low/high friction outcomes, 1 ms and 2 ms checks, offset/empty/boundary cases, browser playback/CSV. |
| V2.1 (2026-12-31 AEDT) | `726c3192cfdf389aac83383016d985b050098eb6` | Front/back/left/right/top/bottom orthographic cameras; both experiments synchronized, six-view overview, optional translucent base. | All six projection bases and depth invariance; browser switch and unchanged physics regression. |

V1 remains in its independent mechanism repository at `f5b325d4dc2788db6a131a97bc3edd12e2218475`. Future model and training code belongs in this ongoing physics repository, with reproducible configs/tests and descriptive commits under [AGENTS.md](AGENTS.md). No trained SAC policy is claimed at V2.1.

## Training environment v0.1
- `7f99303291e97c18f9df60cea017e33bf7d55c06` — feat(train): add multimodal SAC training environment. Native MuJoCo Gymnasium, six camera images, force history, continuous one-motor action, randomization, baseline and SAC scripts. Website unchanged.
- See [training/artifacts/README.md](training/artifacts/README.md) for tested setup, 128-step/28-update SAC smoke and separate held-out results. No converged policy claimed.

## V2.2 — six-view semantic scene export / semantic SAC
- Pixel-based formal experiment paused by Fred: 2,560 control steps, 576 optimizer updates, three completed segments. Source `1dec36773e0f664282ed8e1aab46fb031d3320c9`; checkpoint SHA256 `5018cdcb292bf3ea8598369369dc82de7733894e9e483f87d2985548c6366f96` (model `da5ca66c354d1222b3de5df67b563d2b7d1d2c61791c4a8310786d880fc774ac`). Full replay retained separately. No convergence claim; no force-only or vision-only formal steps yet.
- V2.2 emits DOM-like `openhand.scene.v1` with all six orthographic views, world pose, projection bounds, finger landmarks, separate sensor readings and motion. Single-frame JSON and synchronous A/B trajectory JSONL, while preserving dynamics and existing views.
- Python semantic_force / semantic modes share the same 49-element-per-view geometric encoder, no pixel renderer or CNN. Two frames at six views = 588 float32 (2352 bytes); data is simulator geometric truth, not camera estimates. Hidden mass/friction and actual force/reward are excluded from semantic vector.
- Verification: JS layout/masks, cross-language numeric parity, original V2 dynamics/orthographic regressions, 15 pytest checks, browser JSON/JSONL 542 A/B frames. Semantic training is a new, separate experiment.
