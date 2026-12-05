# RFC-0009 — A hosted MCP connector for viva (`viva-mcp`)

**Status:** Draft · additive · new standalone repo (`viva-mcp`). Does not change
any existing package; wraps an API that already ships.
**Foundation:** the live **viva-api** HTTP surface (`viva_api/api/routers/*`:
`tasks`, `simulations`, `compose`, `datasets`, `core`), its OIDC auth
(`viva_core.api.auth`, applied via `api.config.dependencies`), and the existing
Python client `vivarium-workbench-vivaapi/vivarium_workbench_sms/sms_api_client.py`
that the Workbench already uses to drive viva-api.
**Motivating need:** the `viva:` skills are *thin clients over a running Workbench*
(RFC context: `docs/concepts/vivarium-workbench-model.md`). A plain chat session or
Claude Science session cannot keep a local server alive, so today the skills that
execute or read live state are Claude Code-only (see the
[Using viva in chat](https://vivarium-collective.github.io/viva-docs/using-in-chat/)
matrix and the per-skill "Claude Code-only" markers). This RFC closes that gap
from the other side: a **hosted MCP endpoint** that gives any MCP client — chat,
Claude Science, Claude Code — `run` / `status` / `fetch` tools over viva-api
*without a local server*.

> **Scope.** This RFC designs the connector; it does not build it. It fixes the
> tool surface, the architecture, the auth model, and a phased plan, and lists the
> open questions a build must answer. It deliberately reuses viva-api's existing
> endpoints and the existing `sms_api_client` rather than adding a new backend.

---

## 1. Why MCP, and why hosted

Local MCP servers do not run inside a chat/Claude Science session, but a
**connector declared by a plugin, or a public MCP endpoint, does**. viva-api is
already a deployed, authenticated FastAPI service on GovCloud with a task/run
lifecycle and an S3-backed result store. The missing piece is not compute — it is
a **small, typed MCP façade** in front of that compute so a model can call it as
tools instead of `curl`-ing a server it cannot reach.

Two things the connector is **not**:
- Not a second backend. All compute, storage, and provenance stay in viva-api.
- Not a replacement for the Workbench. The dashboard remains the authoring and
  visualization surface; the connector covers the *execute → status → fetch* arc
  that a serverless session otherwise can't reach.

## 2. The tool surface

A deliberately small set of tools, each a thin wrapper over one viva-api route.
Names are user-facing (a modeller reads them in a chat tool list):

| MCP tool | viva-api endpoint | Notes |
|---|---|---|
| `list_capabilities` | `GET /core/capabilities` | What simulators / composites the backend can run. |
| `list_simulations` | `GET /simulations` | Browse prior runs (filter by tag/workspace). |
| `run_composite` | `POST /compose/*` (generic `run_pbg`) or `POST /tasks` | Submit a composite + config + steps; returns an id. **Detached** — see the remote-run skill for the emit/store model and the cache-provisioning gotchas. |
| `run_status` | `GET /simulations/{id}/status` · `GET /tasks/{id}/status` | Poll; the tool should summarize, not make the model poll in a loop. |
| `run_logs` | `GET /simulations/{id}/log` · `/tasks/{id}/logs` | Tail for debugging. |
| `fetch_results` | `GET /datasets/{id}/content` · run output store | Return observables / artifact references, not raw multi-GB blobs. |
| `cancel_run` | `POST /simulations/{id}/cancel` | Stop a detached run. |

Design rules for the tools:
- **Summarize, don't dump.** `fetch_results` returns the observable leaves and
  artifact URIs (a static `report.html`, a `viz.json`), not whole parquet files —
  the model publishes the report URI as an artifact for the user.
- **Detached is explicit.** `run_composite` returns `{id, status: "running"}`; the
  tool descriptions must say so, mirroring the remote-run skill's hard-won note
  that the submit response carries no observables.
- **Typed inputs.** Composite id, config JSON, steps, emit paths — validated at the
  tool boundary so a bad call fails with an actionable message, not a 422.

## 3. Architecture

```
MCP client (chat / Claude Science / Claude Code)
        │  MCP (stdio local  |  streamable-HTTP hosted)
        ▼
   viva-mcp  (FastMCP server)   ◀── new repo
        │  reuses sms_api_client  (extracted from vivarium-workbench-vivaapi)
        ▼
   viva-api  (FastAPI, GovCloud)  ── unchanged
        ▼
   workers · S3 result store · provenance
```

- **`viva-mcp` is a FastMCP server** exposing the §2 tools. It holds no state; it
  translates MCP calls into viva-api HTTP calls and shapes the responses.
- **Reuse the existing client.** Extract `sms_api_client.py` from
  `vivarium-workbench-vivaapi` into a small shared client (or depend on that
  package) so the connector and the Workbench drive viva-api through one code path
  and the API gotchas are fixed once.
- **Two transports from one codebase:**
  - **local (stdio)** — for development and for users who run it next to their own
    viva-api credentials; declarable by the `viva` plugin.
  - **hosted (streamable-HTTP)** — a public endpoint so chat/Claude Science users
    need nothing local. Same tools, different transport + an auth front.

## 4. Auth

Two independent layers — keep them separate:

1. **Connector → viva-api.** Reuse viva-api's OIDC (`viva_core.api.auth`). In the
   local transport this is the user's own token/credentials (as remote-run uses
   today). In the hosted transport the connector holds a service principal, or
   brokers the user's token through — see open question Q2.
2. **Client → hosted connector.** The MCP endpoint itself needs auth so it is not
   an open proxy to GovCloud compute. Options: a per-user API key, or OAuth on the
   MCP endpoint. **This is the gating security decision for going hosted** and must
   pass a security review before any public deployment (viva-api has *no login
   wall of its own beyond the device-flow git auth* — the reverse-proxy rule in
   `reference/install-and-deploy.md` applies here too).

## 5. Phased plan

| Phase | Deliverable | Risk |
|---|---|---|
| **P1 — local prototype** | `viva-mcp` repo; FastMCP server; `list_capabilities` + `run_composite` + `run_status` + `fetch_results` over the local/dev viva-api, via the reused client; README + smoke test. | low — no deploy, no new auth |
| **P2 — harden the tools** | `run_logs`, `cancel_run`, `list_simulations`; typed inputs; result-summarization (artifacts as URIs); error mapping. | low |
| **P3 — hosted transport** | streamable-HTTP transport; endpoint auth (Q2); K8s manifest beside viva-api; rate limits. | **high — security review required** |
| **P4 — surface it** | declare the connector in the `viva` plugin so chat/Claude Science clients pick it up; update the docs chat matrix and each skill's no-server section to prefer the connector when present. | low |

P1 is the de-risking step and is independently useful (usable from any MCP client
against a dev viva-api). P3 is the real "hosted" commitment and should not start
until P1/P2 prove the surface and a security review signs off on Q1–Q2.

## 6. Security considerations

- The hosted endpoint is a **public door to GovCloud compute and data** — it must
  authenticate every caller, rate-limit, and scope what a caller can run and fetch.
- `fetch_results` must not become an exfiltration path: return artifact URIs the
  caller is already entitled to, honoring viva-api's own authorization.
- No credentials or workspace data pass through tool descriptions or logs.
- Keep the connector stateless so there is no new store to secure.

## 7. Open questions

- **Q1 — `/compose` vs `/tasks`.** Which is the canonical run entrypoint for a
  composite submitted from outside the Workbench? (The remote-run skill uses the
  generic compose/`run_pbg` path; confirm it is the one to standardize on.)
- **Q2 — hosted auth brokering.** Does the hosted connector act as the user
  (token passthrough / on-behalf-of) or as a service principal with its own
  authorization layer? This decides the security model.
- **Q3 — client extraction.** Depend on `vivarium-workbench-vivaapi` for the
  client, or extract a standalone `viva-api-client` package both consume? The
  latter avoids pulling Workbench deps into the connector.
- **Q4 — result size policy.** The exact cut between "summarize inline" and
  "return a URI" for `fetch_results`.

---

**Next step (per the task list's #15):** build **P1** — the local `viva-mcp`
prototype — and evaluate the tool surface against a real run before committing to
the hosted phases.
