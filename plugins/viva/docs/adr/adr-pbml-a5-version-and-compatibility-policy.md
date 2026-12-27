# ADR-PBML-A5: Version, registry and compatibility policy

- **Status:** Proposed (2026-12-25)
- **Source:** PBML Migration Plan, Parts I (identity & reuse), IV-E02/E03, V-A5 & compatibility protocol
- **Owner:** TBD (viva-catalog / viva-core / viva-compiler)

## Context

Reuse and reproducibility require pinning the *actual* source and resolved graph,
not just module/class names. A user-visible alias is not a version. The ecosystem
must not fork a second registry or silently change deployed artifact IDs.

## Decision

- **Identity:** pin the actual source/version and the resolved graph. Hash a
  canonical versioned representation with deterministic generated names and
  dependency closure. Execution-plan and run keys add numeric policy, seed,
  condition and measurement scope. Reuse existing environment/result fingerprint
  tools through a **documented translation**, never by silently changing deployed IDs.
- **Registry vs catalog cooperate, not compete:** the native registry binds types
  and implementations at execution; the catalog indexes descriptions and pins.
  Distinguish declared capability from exercised evidence and from unresolved metadata.
- **Compatibility protocol:** add new formats and optional fields first; establish
  **dual-read** and explicit migration receipts; new builds may write new artifacts
  while historical studies remain immutable. **Feature-flag** the new compiler by
  workspace/provider and permit rollback to a pinned legacy path.
- **Deprecation:** retire a duplicate responsibility only after **positive and
  negative parity**, a documented successor, user notice, and at least **two
  supported releases**. Do not delete old model revisions or regenerate prior
  evidence in place; archive legacy code/adapters when retirement gates pass.

## Consequences

- A compatibility matrix of core-schema / process-bigraph / compiler / provider /
  study versions is maintained; dependent production changes are never merged against
  unreleased moving branches.
- Migrations are reversible and auditable; no "big-bang" cutover.

## Related

[[adr-pbml-a2-ownership-of-envelopes-and-semantics]] · backlog gates B00, E02, E03, R4
