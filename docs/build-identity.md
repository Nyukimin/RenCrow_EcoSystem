# Go build identity

## Purpose and ownership

The catalog records three separate facts: component source pins, per-binary source
pins, and builds explicitly accepted for a target platform. A CI build candidate
is evidence about one build; publishing it does not adopt it or claim module
compatibility. No LLM or runtime model makes an adoption decision.
Source pins, adopted candidates, and evidence from a running deployment remain
separate facts: a source-pinned declaration does not prove which revision is
deployed or currently running.

- `components.<id>.version` remains the component repository source pin.
- `deployment.go_binaries[].version` is the source revision used for that binary.
- `deployment.go_binaries[].adopted_builds.<goos>-<goarch>` records an accepted
  candidate and its `adopted_at` UTC time and `acceptance_ref`.
- `deployment.go_binaries[].installed_path` is optional. When absent, the
  catalog declares build/runtime identity only; it does not own a managed
  installation path or a redeployment target. An empty `installed_path` is
  invalid. The existing installed-file inventory and `--apply` behavior remain
  limited to declarations that include a managed path.
- The candidate's `artifact.sha256` and `artifact.size` identify the produced
  file. They do not replace either source pin.

Each module owns the adapter that reports its own running Go build identity. The
catalog defines the shared fields and compares them; it does not add a runtime
dependency to module code. Runtime health JSON exposes a `build` object with
`schema_version`, `module`, `main_package`, `source_revision`,
`source_modified`, `build_id`, `built_at`, `goos`, `goarch`, `instance_id`, and
`started_at`. It does not report a hash of the running executable or a PID.
`instance_id` and `started_at` identify a process instance and are not part of
artifact equality.

The existing health response keeps its exact default JSON shape for strict legacy
clients. Owners expose build metadata only for an explicit
`?include_build=1` request, which the catalog records on each metadata endpoint.
This opt-in avoids changing the old health contract for other callers.

## Candidate and adoption contract

A candidate is schema version 1 JSON emitted beside one Go binary as
`<binary>.build.json`. It contains `component`, `repository`, `module`,
`main_package`, `identity_package` (the exact Go package whose linker variables
carry build ID and time), full 40-character `source_revision`,
`source_modified: false`, unique non-empty `build_id`, UTC RFC3339 `built_at`, `goos`, `goarch`,
`artifact: {name, sha256, size}`, and `ci: {run_id, run_attempt, url}`. Local
builds may set all three CI values to `null`. Optional `version` is descriptive
metadata and is not a source pin.

The fixed process is:

1. **Build** — the module's normal CI test jobs must pass before its
   `workflow_call` job emits and uploads a candidate. CI never edits the catalog.
2. **Adopt** — an operator explicitly accepts a candidate with an
   `acceptance_ref`. `register_build.py` first prints a read-only plan; only
   `--apply` writes. It requires the expected catalog file SHA-256 and rechecks
   it under a per-manifest lock before an atomic replacement. Same-build retries
   preserve the first adoption time and reference. Reusing a `build_id` with
   different candidate content is rejected.
3. **Livecheck** — `check_runtime_builds.py` makes one bounded request for each
   declared resident `http_json` endpoint. It compares the owner-reported identity
   with the adopted platform candidate. It does not inspect installed files as
   proof and never infers URLs, ports, units, or process state from names.

The checker is a direct CLI stage, for example:

```sh
python3 scripts/check_runtime_builds.py \
  --manifest ecosystem.yaml \
  --workspace ../RenCrow_Tools \
  --json
```

Use `--component <id>` to limit the check to one component. Combine it with
`--main-package <exact-import-path>` to query one declared runtime target. The
root report states that its scope comes from catalog declarations and performs
no process discovery. Adoption planning is also a direct CLI operation; without
`--apply`, `register_build.py` is read-only.

Adoption requires exact component, repository, module, and main-package matches,
a clean source tree, and a valid candidate source revision. Adoption sets that
revision as the binary's source pin and clears its prior platform adoptions if
the pin changes; the separate component source pin remains unchanged. An
`acceptance_ref` records why the candidate was accepted. It is not a claim of
compatibility, readiness, or end-to-end verification.

## Explicit build-only dispatch

Use this route only when the operator or user explicitly requests skipping CI
tests; it is not the normal build default. Dispatch the component's
`.github/workflows/build-identity.yml` on `main` with `target: darwin-arm64`
(or `all` to use its existing platform matrix). This manual workflow builds
candidate artifacts without running component CI tests. The normal
`workflow_call` path and its test dependencies are unchanged. Publishing source
with `[skip ci]` also does not represent successful test execution.

Before local adoption, verify the exact source run ID and attempt, run URL, and
head SHA. The run's head SHA must equal the candidate's `source_revision`.
Adoption sets that revision as the binary's source pin; the separate component
source pin remains unchanged. The sidecar's `ci.run_id`, `ci.run_attempt`, and
`ci.url` must match that exact run. Recompute the downloaded binary's SHA-256
and size and compare them with `artifact.sha256` and `artifact.size`. Then use
the existing local `register_build.py` flow and set `--acceptance-ref` to record
the explicit test skip and exact run URL.

`adopt-build.yml` still requires its referenced source run to be a successful
`push` to `main`; it cannot adopt a candidate from this build-only
`workflow_dispatch` run.

## Live identity results

`MATCH` means the owner endpoint returned valid identity fields equal to the
adopted source revision, clean flag, module, main package, build ID, build time,
OS, and architecture. A valid but different identity is `MISMATCH`. Missing or
invalid identity, a legacy response, an unreachable endpoint, or an undeclared
resident endpoint is `UNKNOWN`.

`runtime_identity: {kind: cli}` explicitly classifies a declared CLI artifact as
outside the resident comparison and returns `N/A`; its `--build-info` output
proves only that CLI artifact. Component `runtime_identity: {kind: source_only}`
marks standard resident runtime observation out of scope. It does not assert
that no OS process exists. A planned runtime without a declared target is also
`N/A`. An undeclared legacy resident target remains `UNKNOWN`.

The checker reads only explicitly declared per-binary
`runtime_identity: {kind: http_json, url, build_path}` values with
`include_build=1` on the metadata URL. For same-configuration instances, use
`urls` with an explicit list instead of `url`; those forms cannot be combined.
For instances with different auth, Host/SNI, or CA settings, use
`endpoints: [{url, ...options}, ...]` with each endpoint's own options. The
`endpoints` form cannot be combined with `url` or `urls`, and its options must
be declared per endpoint. It queries each declared URL once and reports each
instance separately, aggregating identity status in the order `MISMATCH`,
`UNKNOWN`, `MATCH`. Redirects and environment proxies are disabled, requests
time out after at most three seconds, and response bodies are capped. Each
instance reports expected build ID,
source revision, adoption time, live start time, `http_status`,
`health_status` (`HTTP_OK`, `HTTP_ERROR`, `UNREACHABLE`, or `UNOBSERVED`), and
`identity_status` separately: a 503 response can still carry valid owner build
evidence. A live response is owner evidence, not evidence of readiness or user
flow success. Those remain separate acceptance gates.

Optional `auth_file` or `auth_env` supplies a Bearer token from an existing
plaintext file or named environment variable; the two are exclusive. `%h/`
SourceRefs resolve under the current user's home directory, and absolute paths
are also accepted. Optional `request_host` sets the HTTP Host and HTTPS SNI
name; `ca_file` adds a CA file to a normal verifying TLS context. Missing or
invalid credential/TLS inputs return `UNKNOWN`. Authentication is allowed only
over HTTPS or HTTP to a numeric loopback address or `localhost`; the checker
also enforces this rule before sending a credential. Token contents are never
stored in the catalog or emitted in checker output.

The process exit codes are `0` for `MATCH` or `N/A`, `1` for a definite
`MISMATCH`, and `2` for `UNKNOWN` or invalid input.

## Manual adoption workflow

`.github/workflows/adopt-build.yml` is `workflow_dispatch` only. It takes the
source repository, exact run ID and attempt, artifact name, expected catalog
SHA-256, component, and acceptance reference. Before writing it verifies that
the source is the manifest-declared repository, the exact workflow run attempt
succeeded, the run head equals the candidate revision, the candidate points
back to that run, and the downloaded binary's hash and size match the candidate.
It runs `make check`, checks that the same branch still has the checkout SHA,
then uses a normal non-force push. Ordinary concurrent branch updates are
rejected by Git when the commit is no longer a fast-forward; this workflow cannot
rewrite or rewind the branch.

Private cross-repository artifact reads require an Actions-read credential for
the source repository. The catalog `GITHUB_TOKEN` is used only for catalog
contents write access; it does not grant access to another private repository's
artifacts. The workflow references a separate
`RENCROW_SOURCE_ACTIONS_READ_TOKEN` secret and fails closed if it is unavailable.
The workflow defines this secret reference; its configured state was not
checked. See GitHub's
[artifact API permissions](https://docs.github.com/en/rest/actions/artifacts?apiVersion=2022-11-28)
and [workflow reuse rules](https://docs.github.com/en/actions/how-tos/reuse-automations/reuse-workflows).
