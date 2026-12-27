# ADR-PBML-A4: Numerical and structural runtime conformance

- **Status:** Proposed (2026-12-25)
- **Source:** PBML Migration Plan, Part II-C05/C06, V-A4
- **Owner:** TBD (process-bigraph native scheduling)

## Context

An optimized executor (compiled / Rust / distributed) may reorganize work
internally, but must not change the model's meaning. The spatial reference declares
a multi-stage tick (sense → demand → exchange → physiology → mechanics → fate →
transport) with explicit stage barriers; the runtime must preserve each stage
dependency and snapshot policy.

## Decision

Native execution must demonstrate **conformance** to the Python reference before it
replaces it:

- Preserve read-snapshot semantics, stage dependencies, commit semantics, time
  units and merge. Native intervals convert the pilot's hours consistently; do not
  simulate scheduler order by chance.
- Require **conservation, positivity, lineage, capacity and convergence** checks;
  compare **stage-level reference values before whole-trajectory** comparison.
- Separate scopes: **construction rewrites change the immutable model version;
  runtime events change dynamic state/organization** — distinct trace and version
  types; do not equate absolute and additive update.
- **Exit gate (C06):** the native Composite runs the pilot with no standalone
  scheduler in production and no hidden reinterpretation. If exact trajectory parity
  is unachievable, diagnose clock / stochastic / merge / solver differences and
  **agree on scope and tolerances before declaring conformance** — different solvers
  are not expected to match per-event.

## Consequences

- Conformance is a measured gate, not an assumption; a backend that cannot support a
  construct returns a clear unsupported condition or falls back under explicit policy.
- Performance is a *later* specialization (R5): the current native path is proven to
  executor-parity only, with a measured speedup ceiling of ≤1.4× → ~1.0× at scale
  (same provider library both paths) — see the native-execution-performance-reality
  note. Rust is not required for the core milestone.

## Related

[[adr-pbml-a1-native-executable-representation]] ·
[[adr-pbml-a5-version-and-compatibility-policy]] · backlog gates C05-C06, D01, R5
