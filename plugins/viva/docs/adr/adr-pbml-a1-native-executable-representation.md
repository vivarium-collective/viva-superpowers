# ADR-PBML-A1: The native typed Process Bigraph is the authoritative representation

- **Status:** Proposed (2026-12-25) — ratify before building R2+ on it
- **Source:** PBML Core & Ecosystem Migration Plan (24 Dec 2026), Parts I & V-A1
- **Owner:** TBD (core: bigraph-schema / process-bigraph / viva-compiler)

## Context

The ecosystem already has a native Process Bigraph representation and runtime
(bigraph-schema structure + process-bigraph executable graph). The migration risk
is drift: a domain DSL (PBML language, actor/blueprint YAML, expression grammars)
becoming a *second* semantic graph with its own meaning, forcing a lossy conversion
and two sources of truth.

## Decision

Retain the native Process Bigraph representation and runtime as the single
authoritative intermediate representation. A domain DSL may be a **source language
(front end) only**: its meaning must lower to the native typed graph with an
**inspectable derivation**. There is one semantic source graph — not one solver,
and not a second IR. Existing native composite documents are an admissible source
form; they never require conversion to a second graph.

## Consequences

- bigraph-schema owns low-level structure; process-bigraph owns executable
  validation; viva-compiler owns the construction/lowering pipeline (see A2).
- Every front end (Workbench, Python builder, domain DSLs, AI tools) emits or
  resolves to the same open native graph; none introduces a parallel model format.
- Representation decisions carry an explicit **representation-invariant** mapping
  and reference-path mapping, so an abstract graph never diverges from the native IR.
- A domain AST that cannot lower to the native typed graph is rejected, not
  silently reinterpreted.

## Related

[[adr-pbml-a2-ownership-of-envelopes-and-semantics]] ·
[[adr-pbml-a3-deterministic-transformation-and-receipt]] ·
backlog gates C01, C04, C05-C06
