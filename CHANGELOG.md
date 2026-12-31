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
