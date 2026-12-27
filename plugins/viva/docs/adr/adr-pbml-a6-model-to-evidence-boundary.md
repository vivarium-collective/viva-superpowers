# ADR-PBML-A6: The exact model-to-evidence boundary

- **Status:** Proposed (2026-12-25)
- **Source:** PBML Migration Plan, Parts I & IV-E08, V-A6
- **Owner:** TBD (discovery-engine + viva-compiler)

## Context

The most dangerous failure in a model-building system is **false scientific
closure**: treating a successful compile or a green smoke run as empirical support.
The plan's recurring invariant — "compilation validity is not empirical adequacy;
no status field or successful smoke run makes a scientific hypothesis true."

## Decision

Keep model construction and scientific evidence on **separate, explicitly joined**
tracks:

- A **Realization / BuildReceipt** (status: resolved/blocked/rejected) is a
  statement about *construction*, never about *truth*. There is no model field whose
  value asserts empirical adequacy.
- Candidate **prediction** and independent **observation** are kept separate and
  joined only by **exact run / measurement references**. Evaluate per-arm
  Observations against exact run/measure refs; reconcile comparability and
  uncertainty; **compiler success does not resolve a scientific anomaly**.
- The Discovery Engine's six operations (Question → Hypothesize → Model → Experiment
  → Evaluate → Synthesize) route reuse/wrap/build/revision through the compiler and
  persist exact pins and blocked obligations, but owns only **epistemic judgment**.
- A **source kind cannot be promoted by compilation** (a scaffold/synthetic source
  is not promoted to validated by building cleanly); failed or missing arms remain
  unresolved.

## Consequences

- **Gate E08:** two complete discovery cycles on independent or sealed synthetic
  reference evidence; demonstrate localized mechanism revision, a retained failed
  prediction and a new question; replay earlier anomaly-misresolution tests; do not
  claim the old failures persist unchanged. Negative outcomes are accepted, not
  compiled away.
- Reports and dashboards may not infer proof from the success of a smoke test;
  backward compatibility and numerical reproducibility are testable requirements,
  but scientific adequacy remains a separate investigation outcome.

## Related

[[adr-pbml-a3-deterministic-transformation-and-receipt]] ·
[[adr-pbml-a4-runtime-conformance]] · backlog gates E08, R6, T7
