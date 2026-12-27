# ADR-PBML-A3: Deterministic transformation selection and a build receipt

- **Status:** Proposed (2026-12-25)
- **Source:** PBML Migration Plan, Parts I (artifact model), II-C01/C05, V-A3
- **Owner:** TBD (bigraph-schema contextual reaction + viva-compiler build)

## Context

Construction applies rewrites/reactions (contextual reaction, sorted fill,
compose/tensor). If selection among admissible matches is ambiguous or implicit,
builds are non-reproducible and a changed interface can be silently absorbed
without a mechanistic justification.

## Decision

Every construction transformation is **deterministic and receipted**:

- A contextual reaction selection includes the **source digest, path and complete
  match key map**; the match, frame preservation, link hygiene and instantiation
  are verified against the native rule. No silent selection of one assignment.
- Normal-form reduction runs **ordered, bounded passes**; each fired rule records a
  pre/post digest; quiescence, no-match, ambiguity and budget exhaustion are
  distinguished; unresolved abstract types are detected.
- The build emits a **BuildReceipt**: resolved / blocked / rejected, with the trace,
  actual rule matches and obligation results. **No partial runtime publication on a
  required failure.**
- A handler swap that preserves wiring is **not** automatically a mechanistic
  substitute; the contract may require new assumptions or a new scientific claim
  (see A6). All abbreviated placeholders must resolve to immutable pins, and a
  changed interface requires a dedicated export delta.

## Consequences

- Rebuilding the same BuildRequest yields the same Realization id (content-addressed).
- Reviewers can read *why* a model compiled the way it did, not just that it did.
- Ambiguous or stale matches fail closed with a counterexample, feeding the C01/C02
  negative-test suites.

## Related

[[adr-pbml-a1-native-executable-representation]] ·
[[adr-pbml-a6-model-to-evidence-boundary]] · backlog gates C01, C04-C05
