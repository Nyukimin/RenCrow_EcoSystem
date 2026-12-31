# Runtime build: explicitly identified resident deployments

## Specification

A single Go source main package may be used by separate resident services on
different revisions. A catalog pin represents the actual resident deployment
rather than a guessed package or a family's newest revision.

* Existing single package declarations, artifact identity, candidate metadata
  and legacy URL arrays remain unchanged.
* Separate pins for the same main package require a stable
  `deployment_instance` slug on **every** member, unique within the
  component, distinct exact `observed_path` values, and nonoverlapping HTTP
  identity URLs. The path only observes the existing binary; it does not
  declare install ownership or authorize deployment. An actual managed
  installed_path may coexist only when it names the same file.
* A package-only selection with more than one pin is ambiguous and stops; use
  `--deployment-instance` with the exact component and main package.
  Unscoped runtime comparison still lists all instances independently.
* Build adoption requires an explicit target selector for an instance pin;
  the sidecar cannot assign a deployment role. Keep compare-and-swap,
  candidate uniqueness, identity/hash checks, and no-force push.
* Deployed binary inspection selects by explicit observed executable path
  rather than package order. Unknown paths for a split package are mismatch,
  and never automatic repair candidates. Presence of observed_path alone must
  not grant managed install/restart authority.

## Implementation and acceptance

The optional fields extend the schema-4 Go binary declaration; the
existing candidate schema remains unchanged. Validation binds the selector,
path and HTTP endpoints; runtime and deployed-file checks and artifact
adoption use the same exact selection. CI adoption accepts the same
optional selector without changing the candidate download/authentication
path or workflow permissions.

Tests: exact separate pins accepted; missing/duplicate selectors, paths,
URLs and unmanaged path ambiguity rejected; two independent runtime
identities compared; package-only single legacy selection unchanged;
explicit build adoption changes only the selected pin and cannot reuse
another pin's build ID; observed-only files never become deployable.
Synthetic tests contain no real credential or document content.
