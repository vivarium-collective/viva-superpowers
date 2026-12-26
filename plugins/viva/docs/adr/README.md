# PBML migration ADRs

Architecture Decision Records for the **Core-first PBML migration** (see
[`../plans/2026-12-25-pbml-core-migration-backlog.yaml`](../plans/2026-12-25-pbml-core-migration-backlog.yaml)).
These capture the plan's decisions **A1–A6** so downstream work has one authority to
cite. All are **Proposed** — ratify (assign an owner per ADR and per test suite)
before building R2+ on them.

| ADR | Decision |
|---|---|
| [A1](adr-pbml-a1-native-executable-representation.md) | The native typed Process Bigraph is the authoritative representation; domain DSLs are source languages that lower to it. |
| [A2](adr-pbml-a2-ownership-of-envelopes-and-semantics.md) | Layer ownership: schema = structure, process-bigraph = executable validation, viva-compiler = envelopes + lowering; the core never imports UI/compiler. |
| [A3](adr-pbml-a3-deterministic-transformation-and-receipt.md) | Transformation selection is deterministic and emits a BuildReceipt; no silent match, no partial publish on required failure. |
| [A4](adr-pbml-a4-runtime-conformance.md) | Native execution must prove stage/numerical conformance to the Python reference before replacing it; performance is a later specialization. |
| [A5](adr-pbml-a5-version-and-compatibility-policy.md) | Pin actual source + resolved graph; dual-read + migration receipts; feature-flag; deprecate only after positive+negative parity and two releases. |
| [A6](adr-pbml-a6-model-to-evidence-boundary.md) | Construction validity ≠ empirical adequacy; prediction and observation join only by exact run/measure refs; a build never makes a hypothesis true. |

> These ADRs follow the existing convention in
> [`discovery-engine/docs/adr-0001`, `adr-0002`](https://github.com/vivarium-collective/discovery-engine/tree/main/docs);
> they are numbered `A1–A6` (the plan's IDs) to avoid colliding with that series,
> since these are core-wide rather than discovery-engine-specific.
