# ADR-PBML-A2: Ownership of model envelopes, compiler and contract semantics

- **Status:** Proposed (2026-12-25)
- **Source:** PBML Migration Plan, Parts I (dependency direction) & V-A2
- **Owner:** TBD (core)

## Context

The plan's dependency invariant is that the **core must not know the user
interface**: bigraph-schema and process-bigraph must never import the compiler,
domains, workspace, AI or UI. The compiler must be reusable (depend on native APIs,
not a biological domain or a hosted service). Without explicit ownership the layers
accrete cross-imports and a second mutable dictionary model.

## Decision

Fix ownership by layer:

- **bigraph-schema** — types, assembly, reactions, native store semantics (graph
  structure). No upward imports.
- **process-bigraph** — the native executable graph, contracts, scheduling
  (executable validation). No upward imports.
- **viva-compiler** — model construction and lowering: owns serialization
  **envelopes** (Library / Model / BuildRequest / Realization / BuildReceipt /
  ExecutionPlan) and orchestration of the native algebra. Depends on native APIs,
  not a domain or a hosted service.
- **Domain packages** supply semantics by **registering** types, contracts and
  elaboration rules; solver ownership stays with the provider.
- **Applications** (Workbench, agents, Discovery Engine) consume compiler/executor
  services; the scientific engine owns only epistemic judgment.

## Consequences

- Core packages stay import-clean; a reverse edge from core → compiler/UI is a
  build-breaking violation, not a style nit.
- The artifact envelopes live in one place (viva-compiler), so every consumer reads
  the same Model/Realization/receipt rather than inventing its own.
- "AI does not live inside Workbench or compiler" — it uses the same typed protocol
  and authorization policies as any other front end.

## Related

[[adr-pbml-a1-native-executable-representation]] ·
[[adr-pbml-a5-version-and-compatibility-policy]] · backlog gates C02, C03, C04, E03, E05
