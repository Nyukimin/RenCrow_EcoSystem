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

## Local audio-studio and Movie conversation acceptance — 2026-11-28

The local production `audio-studio` profile is now explicitly enabled through
CORE for the authenticated CMD chat and native Viewer Private Mio conversation.
Use `/ops` to request execution. CORE continues to own actor authorization,
attachment references, task identity, and protected media delivery; Music owns
imported audio and analysis, and Movie owns rendering. The retired Muse gateway
configuration was removed without moving KAT or Laguna roles.

The catalog pins CORE source `c315173bc821fdde48b4e26c1ef6e91fccdb7fa3`
and its deployed binary revision `9fb65782946be9b528c96e414454b77e1c8a2639`;
the source difference is documentation only. Music source and binary are
`7c9306f58e8ed2758144232b9774a58662bf55d8`. Movie source remains
`92d3d0fbd51005d81538a71d0c19def48430fe5c` and the binary/renderer revision
remains `e6576a6b87d257dd05b019def4388f99665cd85f`.

Both production conversation paths imported the owned eight-second FLAC,
produced beat and Japanese caption analyses, and rendered an H.264/AAC MP4 at
640×360, 30 fps, 240 frames. CMD completed job
`job_5OclIhvm56XgEGlaZcCTXR0E51vgQ7K2` (SHA-256
`16110c278c9fd1ebb33983b2ae020f2c5cc7fb762559a018a93d8c4192ee94e8`);
Viewer completed job `job_EO8FACWm9uqz4WnxWUsmRLJXeusKvexK` (SHA-256
`08d125fd181172fdfdee1e0c6579b85458488543d23c0273e13ba36ff0677461`).
Protected CORE downloads returned 200 and byte ranges returned 206. The Viewer
loaded the eight-second video as a private Blob and logout removed its private
UI and revoked that Blob URL. A separate read-only Viewer check played the saved
video past 0.25 seconds with readyState 4 and 640×360 decoded dimensions.
After clean Movie and Music service restarts,
both jobs and all four successful analyses remained available; downloaded hashes
were identical and both complete MP4 files decoded without errors.

This was a recoverable, multi-request acceptance run. The first CMD caption
analysis exposed a nullable-BPM result parser bug, fixed in the pinned Music
revision; its failed analysis was retained. The first Viewer task reached the
existing five-minute execution deadline after analysis/import; a new authenticated
request reused those saved IDs and completed rendering. This does not establish
that a cold, combined analysis/render request always finishes within that deadline.

Music CI run `46120322410` passed its three-OS checks and Ubuntu FFmpeg behavior
check. CORE build run `46117479118` supplied the verified native artifact. CORE's
full test run `46117479113` still has a pre-existing macOS concurrent AgentOps
terminal-write/fence failure; no check was suppressed and full CI is not claimed
green. Viewer acceptance also counted console errors without page exceptions.
The read-only playback check observed existing resource failures on Image options
(502/404), IdleChat endpoints (404), and evidence summary (503); these separate
surfaces remain unresolved and a clean browser console is not claimed.

YuE2 generation and GPU acceptance are not part of this deployment. The broader
product acceptance/governance gaps above remain open; this bounded conversation
bridge does not promote the whole ecosystem to verified status. Owner contracts
and usage are maintained in [CORE configuration documentation](https://github.com/Nyukimin/RenCrow_CORE/blob/c315173bc821fdde48b4e26c1ef6e91fccdb7fa3/docs/05_%E8%A8%AD%E5%AE%9A%E3%83%AA%E3%83%95%E3%82%A1%E3%83%AC%E3%83%B3%E3%82%B9.md)
and [Music's integration contract](https://github.com/Nyukimin/RenCrow_Music/blob/7c9306f58e8ed2758144232b9774a58662bf55d8/docs/core-integration.md).
