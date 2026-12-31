# OpenHand Model T — project Git rules

Fred requested on 2026-12-31 that every simulator implementation, model-building and training change be managed with Git and retain its commit information.

- Begin by checking the correct repository, current branch, Git status and recent log. Synchronize the remote without overwriting uncommitted work.
- Keep changes small and logical. Track simulator code, physics/model definitions (MJCF/URDF, geometry and parameter assumptions), training environments, policies/architectures, configurations, reward definitions, seeds, scripts, tests and documentation.
- Run relevant tests through the actual entry point. Include the commands/results and any unverified limitations in the commit body or release notes.
- Use a descriptive Conventional Commit-style subject in English: `feat(view): add orthographic cameras`, `model(tendon): revise spring parameters`, `train(sac): add force-vision observations`, `fix(contact): correct force telemetry`. Never use a generic "Update Site source" as the only description of a new change.
- Enable the tracked commit-message guard with `git config core.hooksPath .githooks`. A clone does not carry repository-local config. Do not bypass the guard for normal development.
- Commit the intended tested changes explicitly before the Site source packaging helper (its fallback commit message is generic). Confirm the worktree is clean; after pushing, record and verify the remote commit SHA. Deploy the exact tested commit when site behavior changed. For documentation-only changes, a source push is sufficient.
- Preserve existing commits/releases. Do not amend published history, force-push, squash previous released commits, or overwrite a previous offline artifact.
- Do not commit secrets or large generated data/checkpoints blindly. Track exact data/model artifact paths or IDs, checksums, training configuration, seed, metrics and corresponding source commit; use suitable artifact storage/Git LFS only when configured. Record experimental results honestly, including failures and not-yet-run tests.
- Report the short SHA and subject of each delivered change, together with test results and repository/online release where appropriate.
