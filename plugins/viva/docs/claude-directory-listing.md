# Claude directory listing — submission materials

Two listings, submitted separately from the developer portal at
<https://claude.ai/directory/manage> (**Submit new**), from a claude.ai account on
a paid plan with GitHub connected:

1. **Plugin bundle** — this repository, folder `plugins/viva`.
2. **MCP connector** — the hosted viva-mcp server, once it is live at its public
   URL. A remote server is always submitted as its own connector, even though the
   plugin already references it.

Only a directory listing makes Vivarium discoverable inside Claude, and only
directory connectors are eligible for in-chat *Suggested Connectors*. Listings
elsewhere (the open MCP Registry, this README) do not reach users inside Claude.

## Before submitting

- [ ] `claude plugin validate plugins/viva` passes.
- [ ] `pytest -q tests/test_skill_manifests.py tests/test_skill_conventions.py tests/test_version_consistency.py` passes.
- [ ] Every viva-local and viva-mcp tool exercised through the MCP Inspector and as a custom connector in Claude.
- [ ] A fresh user path works end to end: install the plugin, ask "simulate predator-prey dynamics", get a run and a chart.
- [ ] vivarium-workbench release on PyPI contains run_study for canonical scripts and the run_simulation chart fix.
- [ ] The starter template's Lotka-Volterra integrates with RK4 (no forward-Euler drift).
- [ ] `install_module` installs persist (writes `--with <pkg>` into `.mcp.json` or installs into the workspace venv).
- [ ] Privacy policy URL, support contact and 512×512 icon ready (see below).

## 1. Plugin bundle

| Field | Value |
|---|---|
| Name | Vivarium |
| Plugin id | `viva` (marketplace `viva-superpowers`) |
| Repository / folder | `vivarium-collective/viva-superpowers` · `plugins/viva` |
| Tagline (≤ 80 chars) | Simulate and model biological systems, from a plain ask to a real run |
| Categories | Science & research · Developer tools |
| Homepage / docs | https://vivarium-collective.github.io/viva-docs/ |
| Use in Claude page | https://vivarium-collective.github.io/viva-docs/use-with-claude/ |
| Support | https://github.com/vivarium-collective/viva-superpowers/issues |
| Privacy policy | **TODO** — the plugin runs locally; viva-mcp sends composite documents to compose-api at compose.cam.uchc.edu. Publish a page saying what is sent, retained and public (anonymous runs are public). |

**Description (listing body)**

> Vivarium lets Claude build and run biological simulations. Ask in plain words —
> "simulate predator-prey dynamics", "model a colony growing on glucose", "show
> cells sorting by adhesion" — and Claude sets up a local workspace, runs a real
> model and brings the results back as charts in the chat. Wrap any simulator
> (ODE, SBML, dynamic FBA, particles, cellular Potts, spatial diffusion) as a
> reusable process-bigraph component, compose components into multiscale models,
> and turn a research question into a reproducible study with graded tests,
> figures and shareable reports.
>
> Includes two connectors: **viva-local** runs models in a local workspace with no
> account, and **viva-mcp** runs curated public models (BioModels, BioSimulations)
> and your own composites on the hosted compose-api service. Works in Claude
> chat, Claude Science and Claude Code (which also drives the local dashboard).

**Example prompts (for the listing and screenshots)**

1. Simulate a predator-prey system and show me how the cycle changes when prey grow faster.
2. Show me cells sorting by differential adhesion with a cellular Potts model, as a movie.
3. Run BioModels BIOMD0000000012 (the repressilator) and plot the three proteins.
4. Wrap tellurium as a process and couple an SBML model to a diffusion field.
5. Reproduce the studies in this workspace and tell me which verdicts still hold.

**Screenshots to capture** (in a fresh session, real runs only): the Lotka-Volterra
chart after a rerun; the cell-sorting snapshots and readouts; a study's
recorded-vs-rerun test table; the study browser page.

## 2. MCP connector (hosted viva-mcp)

| Field | Value |
|---|---|
| Name | Vivarium (viva-mcp) |
| Server URL | `https://compose.cam.uchc.edu/mcp` (streamable HTTP) — **confirm live before submitting** |
| Authentication | None for curated public models; bearer token (compose-api account) to run your own composites. OAuth sign-in planned (`deploy/OAUTH.md`) |
| Tagline | Run process-bigraph simulations and curated public biology models |
| Docs | https://github.com/vivarium-collective/viva-mcp#readme |
| Support | https://github.com/vivarium-collective/viva-mcp/issues |
| Privacy policy | **TODO** — same page as above, connector section |
| Icon | 512×512 PNG, transparent background |

**Description**

> Runs biological simulations on compose-api, a hosted process-bigraph
> cosimulation service. Search and run curated public models from BioModels and
> BioSimulations with no account, or submit your own composite. Results come back
> as structured data (simulation ids, status, numeric series and data files), so
> Claude can chart and compare them in the chat. Tool names match the local
> viva-local connector, so the same workflow runs locally or hosted.

**Tool annotations to check** (reviewers read them): mark read-only tools
(`orient`, `whoami`, `catalog`, `list_*`, `search_*`, `simulation_status`,
`simulation_detail`, `simulation_events`, `simulation_trace`, `fetch_results`,
`fetch_dataset`) with `readOnlyHint: true`; `run_*` create public runs when
anonymous — say so in their descriptions; `cancel_simulation` is destructive.

## 3. Links to put everywhere

- Directory listing (after approval): `https://claude.ai/directory/connectors/<slug>`
- Until then, one-click custom connector:
  `https://claude.ai/customize/connectors?modal=add-custom-connector&connectorName=Vivarium%20%28viva-mcp%29&connectorUrl=https%3A%2F%2Fcompose.cam.uchc.edu%2Fmcp`
- Plugin install (desktop app): Customize → Plugins → Add marketplace → `vivarium-collective/viva-superpowers`
- Plugin install (Claude Code): `/plugin install viva@viva-superpowers`
