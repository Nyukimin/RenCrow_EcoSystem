# Source snapshot — 2026-11-08

This development snapshot adopts the remote `main` revisions observed from
09:48:32 through 09:51:39 UTC on 2026-11-08. The adjacent
[revision record](source-snapshot-2026-11-08.json) records the observation time,
repository, full SHA and previous pin for all 29 implemented components and
runtime profiles. The three `planned` entries remain planned; no uncommitted
Music work is included.

The snapshot was assembled in an independent clean catalog root with clean
child checkouts. Existing dirty working trees, the Music worktree and running
services were preserved. This updates reproducible source references, not the
ordinary working trees or deployed binaries. `source-pinned` does not mean
integration compatibility, operational acceptance or `verified`.

## Generation and validation

- Canonical `scripts/sync_workspace_pins.py --workspace <snapshot-root> --json`
  reported seven updates; the same command with `--apply` generated them.
- CORE, BOARD, CMD, LLM, TTS, Roblox and Switch_Core pins changed. Module source,
  deployment routes, managed-file hashes and compatibility status did not change.
- `scripts/test-local.ps1`: 133 catalog tests passed.
- `scripts/validate_ecosystem.py ecosystem.yaml --check-workspace`: passed,
  including declared source revisions and managed-file content hashes.
- `git diff --check`: passed.
- Workspace backup from the authoritative host207 runtime completed through
  `bin/rencrow-workspace backup`. Git content remained identical to Workspace
  `7cafa7f83101948b153d251b796ba27ac064a99f`; no empty commit was created.
  The SystemPrompt responsibility test passed. A subsequent dry-run showed
  only file timestamp differences. Workspace's distributed AGENTS snapshot and
  the catalog canonical Git blob are identical; their LF bytes were also checked.

## Known failed checks

`--check-workspace --check-governance` failed because BOARD lacks
`scripts/test-local.plan.json`. That file is also absent from the previous
BOARD pin. Supplemental inspection using the validator's required-file lists
identified the following existing gaps:

| Owner | Missing governance artifacts |
| --- | --- |
| BOARD | `scripts/test-local.plan.json` |
| Bench | Windows runner, local test plan, CI workflow |
| Roblox | `AGENTS.md`, Windows runner, local test plan, CI workflow |
| Switch_Core | Windows runner and local test plan |

This record does not waive or mark the governance check successful. Owner
remediation and subsequent governance validation remain outstanding. No module
implementation was changed to conceal these failures.

CORE `60e13b2d` has successful build, documentation guard, direct-chat,
Ubuntu canonical and Windows canonical CI. Its
[canonical CI run](https://github.com/Nyukimin/RenCrow_CORE/actions/runs/42464195185)
failed on macOS Go regression: Coder task-root validation compared `Tmp` with
`tmp` and rejected the test worktree root. For example,
`TestBeginCoderTaskExecutionRequiresTaskRootAndExactIdentity` and
`TestCoderLoopTerminalPersistsFailedTaskAndRun` failed for that path mismatch.
This is an existing platform-validation limitation, not a claim of a fully
accepted cross-OS release. No runtime deployment or unrelated fix is included.
