# RenCrow_Music integration record

RenCrow_Music was omitted from the catalog because the prior adoption traversal at EcoSystem commit `4252173` started from registered repositories and did not visit this unregistered repository. The omission was an inventory gap, not an intentional product exclusion. This document records the correction; the historical adoption snapshot remains unchanged. The corrected catalog contains 30 implemented components/runtime profiles, including Music.

## Registered source state

At the `2026-11-08T12:49Z` observation, the confirmed source commits were:

| Owner | Commit | Immutable owner documentation |
| --- | --- | --- |
| Music | `df8a133317ae9814a6af214e23713df620dc5d45` | [CORE integration contract](https://github.com/Nyukimin/RenCrow_Music/blob/df8a133317ae9814a6af214e23713df620dc5d45/docs/core-integration.md), [requirements ledger](https://github.com/Nyukimin/RenCrow_Music/blob/df8a133317ae9814a6af214e23713df620dc5d45/docs/requirements.v1.0.json) |
| CORE | `2add4beac208c454a4c8625e1c7da1d0b61134d1` | [CORE functional specification](https://github.com/Nyukimin/RenCrow_CORE/blob/2add4beac208c454a4c8625e1c7da1d0b61134d1/docs/02_%E6%A9%9F%E8%83%BD%E4%BB%95%E6%A7%98.md) |
| CMD | `be2881c922e5871a45de58ee30d3f7289d684a34` | [CMD owner README](https://github.com/Nyukimin/RenCrow_CMD/blob/be2881c922e5871a45de58ee30d3f7289d684a34/README.md) |

The catalog records Music as optional and source-pinned. Its primary is the Go `rencrow-music` development artifact. YuE2-Studio and its model/runtime resources are optional, unbundled external compute, required only for a configured generation profile. Catalog registration does not install or deploy either runtime. Music activation remains disabled unless explicitly configured by the operator; registration itself does not enable a route or claim a port.

CORE owns Actor authorization and Task identity. Music owns projects, production plans, generation jobs, and audio artifacts. YuE2 performs external generation behind the Music boundary. The catalog does not copy owner schemas or infer a deployment contract.

## Evidence and limits

The owner integration record documents one isolated CPU acceptance slice: one 20-second Japanese song generated through a separately running YuE2-Studio 3.8.5 MCP instance, followed by an interval gain edit with the protected PCM interval checked. This evidence is limited to that configured CPU path and edit. It does not establish production/GPU readiness, browser workflow acceptance, broad remix capability, full-system orchestration, or backup/restore acceptance. The full owner acceptance ledger remains incomplete; the `component_requirements` entry is coverage obligation, not evidence of passing guarantees.

No Music runtime has been deployed from this catalog snapshot, so no Workspace payload update was made. The owner repository has no `test-local.ps1`, `plan`, or `config/checks/runtime.json`; no owner-side check or deployment claim is added here.

The source CI at the observed commits was not uniformly green: Music CI run `42470584636` and CMD CI run `42469993845` passed. CORE CI run `42470404805` had an Ubuntu failure in `action-store-snapshot-default` at `TestUtteranceRecorderBackoffIsInterruptedByTheFlushDeadline` (`the worker did not start`, 4.05s), and a macOS failure from the existing Coder `Task.ModuleRoot` `Tmp/tmp` mismatch. These failures are recorded as current limitations; they do not change the Music registration or imply that full integration passed.

## Catalog validation

The canonical pin synchronizer updated CORE and CMD to the revisions above.
Manifest/workspace validation passed, including managed-file hashes, and all
133 catalog tests passed through `scripts/test-local.ps1`. `git diff --check`
passed. Governance validation still fails first at BOARD's missing
`scripts/test-local.plan.json`; the existing gaps recorded in the earlier
[source snapshot](source-snapshot-2026-11-08.md) remain. Music's missing owner
runner/check manifest is an additional outstanding governance/orchestration
requirement. No check was suppressed and compatibility remains `source-pinned`.
