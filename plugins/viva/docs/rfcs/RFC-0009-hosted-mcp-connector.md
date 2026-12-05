# RFC-0009 — A hosted MCP connector for viva (`viva-mcp`)

**Status:** Draft · additive · new standalone repo (`viva-mcp`). Wraps an API that
already ships; adds no backend.
**Foundation (revised):** [`biosimulations/compose-api`](https://github.com/biosimulations/compose-api)
— a deployed FastAPI "API server for reproducible biological workflows and
cosimulations," already hosted at **`https://compose.cam.uchc.edu`** with **Auth0**
auth, running the **same `process-bigraph==1.11.2` / `bigraph-schema==1.8.4`
runtime as viva** (so it executes viva composites natively), and shipping a
complete typed client + CLI, **`compose-api-client`** (PyPI), that "covers every
operation in the API." viva-api remains a possible secondary backend.
**Motivating need:** the `viva:` skills are *thin clients over a running Workbench*
(`docs/concepts/vivarium-workbench-model.md`). A plain chat / Claude Science session
cannot keep a local server alive, so the execute/status/fetch skills are Claude
Code-only today (see the
[Using viva in chat](https://vivarium-collective.github.io/viva-docs/using-in-chat/)
matrix). A hosted MCP endpoint closes that gap without a local server.

> **Scope.** This RFC designs the connector; it does not build it. An earlier draft
> targeted viva-api (GovCloud) and carried the hosted-auth problem as its biggest
> open question. This revision **retargets the backend to compose-api**, which is
> already hosted, already Auth0-authed, already runs the viva runtime, and already
> has a typed client — collapsing most of the hard parts. The connector becomes a
> thin FastMCP layer over `compose-api-client`.

---

## 1. Why MCP, and why compose-api

Local MCP servers do not run inside a chat/Claude Science session, but a connector
declared by a plugin — or a public MCP endpoint — does. The missing piece was never
compute; it is a small, typed MCP façade so a model can call *run / status / fetch*
as tools instead of `curl`-ing a server it cannot reach.

**compose-api is that compute, already stood up.** It is a deployed cosimulation API
at UCHC with Auth0, a run/results lifecycle, a dataset/registry surface, and the viva
`process-bigraph` runtime. Choosing it over viva-api removes the two things that made
the connector expensive:

| Concern | viva-api (earlier draft) | compose-api (this revision) |
|---|---|---|
| Hosting | would need a new public deploy | **already at `compose.cam.uchc.edu`** |
| Auth | hosted-auth brokering unsolved (open question) | **Auth0 already in place** (native public client, roles, private/public runs) |
| Client | extract one from `vivarium-workbench-vivaapi` | **`compose-api-client` on PyPI, typed, covers every op** |
| Runtime fit | viva composites via compose/run_pbg | **same pb 1.11.2 / bigraph-schema 1.8.4** |
| OpenAPI | — | **generated spec checked in** (`openapi_3_1_0_generated.yaml`) |

The connector is still net-new (compose-api has no MCP layer today), but it is now a
thin wrapper, not a platform.

## 2. The tool surface

A small set of tools, each a thin call through `compose-api-client`. compose-api
operationIds in parentheses:

| MCP tool | compose-api operation |
|---|---|
| `list_simulators` | `get-simulator-list` (`/core/simulator/list`), `list-simulators` (`/registry/simulators`) |
| `list_processes` | `get-processes-list` / `get-steps-list` (`/core/processes|steps/list`) |
| `run_simulation` | `run-simulation` (`POST /simulation/run`); curated shortcuts `run-copasi` / `run-tellurium` |
| `simulation_status` | `get-simulation-status` (`/results/simulation/status`); batch `get-simulations-status-batch` |
| `fetch_results` | `get-simulation-results-file` (`/results/simulation/results/file`); `get-dataset-content` (`/datasets/{id}/content`) |
| `simulation_trace` / `events` | `get-simulation-trace` / `get-simulation-events` |
| `list_simulations` | `list-simulations` (`/simulations`); `get-simulation`, `cancel-simulation` |

Design rules:
- **Summarize, don't dump.** `fetch_results` returns observable leaves and artifact
  references (a results file URI), not whole blobs; the model publishes the artifact
  for the user.
- **Detached is explicit.** `run_simulation` returns an id + status; status/results
  are separate calls. Tool descriptions say so.
- **Generate from the spec.** Validate the tools against the checked-in OpenAPI
  (`openapi_3_1_0_generated.yaml`) so they stay in step as compose-api evolves.

## 3. Architecture

```
MCP client (chat / Claude Science / Claude Code)
        │  MCP (stdio local  |  streamable-HTTP hosted)
        ▼
   viva-mcp  (FastMCP server)          ◀── new repo, thin
        │  depends on compose-api-client  (PyPI; [auth] extra = Auth0/keyring)
        ▼
   compose-api  (FastAPI @ compose.cam.uchc.edu)  ── unchanged, already hosted
        ▼
   workers · result store · registry · process-bigraph runtime
```

- **`viva-mcp` holds no state.** It maps MCP calls to `compose-api-client` calls and
  shapes the responses.
- **Two transports, one codebase:** **local (stdio)** for development and for users
  with their own compose-api session; **hosted (streamable-HTTP)** so chat/Claude
  Science users need nothing local.

## 4. Auth

compose-api's Auth0 does the heavy lifting; two layers remain, both light:

1. **Connector → compose-api.** Reuse `compose-api-client`'s `[auth]` session layer
   (Auth0 device/native flow, token in the OS keyring). Local transport = the user's
   own session or a `COMPOSE_API_TOKEN` automation token (already supported). No new
   auth code.
2. **Client → hosted connector.** Only the hosted transport needs its own front-door
   auth so the MCP endpoint is not an open proxy. Simplest: pass the caller's
   compose-api token straight through (the connector stays stateless and authorizes
   *as the user*, inheriting compose-api's private/public and role checks). This is
   the recommended model and sidesteps a separate authorization system.

## 5. Phased plan

| Phase | Deliverable | Risk |
|---|---|---|
| **P1 — local prototype** | `viva-mcp` repo; FastMCP server over `compose-api-client`; `run_simulation` + `simulation_status` + `fetch_results` + `list_simulators` against `compose.cam.uchc.edu`; README + smoke test. | low |
| **P2 — complete the surface** | `list_simulations` / `cancel`, `trace`/`events`, datasets, registry; typed inputs; result-summarization; map tools from the OpenAPI spec. | low |
| **P3 — hosted transport** | streamable-HTTP transport; token-passthrough front door; small deploy (reuse compose-api's `kustomize`/K8s patterns) or co-host. | medium — token-passthrough review, not a new auth system |
| **P4 — surface it** | declare the connector in the `viva` plugin so clients pick it up; update the docs chat matrix and each skill's no-server section to prefer the connector when present. **Shipped for stdio (Claude Code + Cowork) via `plugins/viva/.mcp.json` → `uvx viva-mcp`; claude.ai Chat picks it up only after P3 (hosted HTTP).** | low |

P1 is independently useful (works from any MCP client against the live service) and
de-risks the surface. Because compose-api is already hosted and authed, P3 is far
smaller than the viva-api draft assumed.

## 6. Security considerations

- Token-passthrough keeps the connector stateless and authorizing **as the user**,
  so it inherits compose-api's visibility (private/public) and role checks — no new
  authorization surface to get wrong.
- `fetch_results` returns only artifacts the caller is entitled to; never an
  exfiltration path around compose-api's own checks.
- No credentials or workspace data in tool descriptions or logs.
- Rate-limit the hosted endpoint; it fronts real compute.

## 7. Open questions

- **Q1 — run entrypoint.** Standardize on `run-simulation` (`/simulation/run`) for
  arbitrary viva composites, with `run-copasi`/`run-tellurium` as curated shortcuts?
  Confirm `/simulation/run` accepts a full process-bigraph composite document.
- **Q2 — composite submission shape.** How a viva workspace composite is serialized
  for `run-simulation` (document form, and how emit paths / steps are expressed).
- **Q3 — viva-api coexistence.** Keep viva-api as a second backend behind the same
  tools (config-selected), or make compose-api the sole target? (GovCloud-only
  workloads may still need viva-api.)
- **Q4 — result size policy.** The cut between "summarize inline" and "return a URI"
  for `fetch_results`.

---

**Next step (task list #15):** build **P1** — the local `viva-mcp` prototype over
`compose-api-client` against `compose.cam.uchc.edu` — and validate the tool surface
with a real run before the hosted phases. Coordinate Q1–Q2 with compose-api's
authors (Jim Schaff, Alex Patrie).
