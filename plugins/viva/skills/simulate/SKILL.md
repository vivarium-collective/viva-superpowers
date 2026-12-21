---
name: simulate
description: Use when someone asks to simulate or model a biological system in plain words and no Vivarium workspace is set up yet — "simulate predator-prey dynamics", "model a bacterial colony on glucose", "run a cellular Potts / agent-based / dynamic FBA / SBML / diffusion simulation", "show me how cells sort", "can Claude run Vivarium?" — or asks which simulators exist. Gets a first real run and chart in the chat.
user-invocable: true
allowed-tools: Bash(*) Read Write
argument-hint: "[what to simulate, in plain words]"
---

# /simulate

> **Stage:** Experiment (first contact) · **Service:** viva-local MCP · **Lifecycle:** Simulate.

The front door for people who have never used Vivarium. Take a plain-language
request ("simulate a predator-prey system", "show cells sorting by adhesion"),
get a local workspace and its **viva-local** connector running, run a real
model, and bring the results back into the chat as a chart, table or movie.
Hand off to `/model`, `/study` or `/catalog` once the person wants more than a
first run.

## 1. Make sure a connector is reachable

- If `viva-local` tools are already loaded (`whoami`, `list_composites`,
  `run_simulation`, …), call `orient` and go to step 2.
- Otherwise set up a workspace in a new folder (no account, no server):

  ```bash
  uvx vivarium-workbench local init --pypi    # writes workspace + .mcp.json (viva-local)
  ```

  In a session that cannot load a new MCP server mid-chat (Claude Science cells,
  CI), call the same tools one-shot: `uvx vivarium-workbench mcp call <tool> k=v --workspace .`.
- The **viva-mcp** connector (bundled with the plugin; it runs on the person's
  computer and signs in with their compose-api login) runs curated public models
  (BioModels, BioSimulations) and composites on the compose-api cluster, with no
  workspace; prefer it for "run BIOMD0000000012" style asks. It has no study or
  discovery tools: those are viva-local's.

## 2. Run something real, then show it

1. `list_composites` — pick the composite closest to the request; say which and why.
2. `run_simulation(composite_id, steps=N, params={...}, wait=true)`.
3. `fetch_results(run_id, points=P)` — choose `P` so a cycle or front gets at
   least **20 points**; 101 points across 30 cycles draws noise, not dynamics.
4. Draw from the numeric series (the connector returns data, not pictures).
   Label units and what was held fixed.
5. Offer one next step: change a parameter (`rerun(run_id, params={...})`),
   compare runs, or make it a study (`/study`).

Never report a number, trend or figure that a tool did not return.

## 3. Bring in another simulator

`catalog` lists the module catalog and the one-step installable set
(`install_module`: tellurium, munk, cpm, spatio-flux). An install made inside an
ephemeral `uv run --with` connector does **not** persist — add
`--with <package>` to the workspace `.mcp.json` server args (or install into the
workspace venv) so the next call still has it. If the module ships no runnable
composite, wrap its engine with `/model` (one Process, typed config, scalar
readouts) and register it in the workspace core.

Spatial simulators (cellular Potts, COMETS, particles): emit scalar readouts for
`fetch_results`, and write lattice/field frames to `.pbg/` for pictures or a
movie until the connector serves frames itself.

## 4. Believability checks before showing anyone

- **Integrator.** A Process that returns `rate * interval` once per interval is
  forward Euler; on oscillators it gains energy and populations go negative.
  Integrate inside `update` (RK4 sub-steps, or the solver's own adaptive step).
- **Coupled processes.** Processes sharing a store add their deltas once per
  interval, so the coupled system is first-order in the interval; shrink the
  interval or integrate the combined right-hand side for tight agreement.
- **Sampling.** Plot at least ~20 points per oscillation or feature.
- **Sanity anchor.** Compare against something known (a fixed point, a conserved
  quantity, a published curve) and state the comparison.

## 5. Where to run

Small models run in seconds in a cloud chat (2 cores, ~7 GB). Large spatial or
whole-cell runs belong on the person's own machine (Claude Science **Add
compute**) or a cluster; say so before starting a run that will not fit.
