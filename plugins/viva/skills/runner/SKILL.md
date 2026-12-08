---
name: runner
description: Use when a published live-runner page (from `vwb publish-runner`) has visitor-queued simulation requests waiting in its artifact database — drain that `requests/` queue by running each composite through the workspace's viva-local MCP connector and writing the real results back. Also triggers on "drain the runner queue", "process the queued runs", or keeping a runner page answered under /loop.
user-invocable: true
allowed-tools: Bash(*) Read mcp__claude-artifacts__db_list mcp__claude-artifacts__db_query mcp__claude-artifacts__db_get mcp__claude-artifacts__db_write mcp__claude-artifacts__db_str_replace
argument-hint: <runner-page-slug-or-url> [--once] [--workspace .]
---

# /runner

> **Stage:** Experiment (local execute) · **Service:** artifact-DB runner page · **Lifecycle:** Simulate.

Drain a **live-runner page's** request queue. A companion workbench feature,
`vwb publish-runner`, publishes a claude.ai **artifact-DB runner page**: visitors
queue simulation requests into its `requests/` collection, and a connected Claude
session (this skill) must run each one through the workspace's **viva-local** MCP
connector and write the results back into the same database. This skill is that
drain loop. It is the general form of the Lotka-Volterra `process_queue.py`
prototype from the Claude-Science kit.

## Preconditions

1. **A published runner page and its artifact database.** Created by
   `vwb publish-runner` from a workspace; you have its slug or claude.ai URL, and the
   page declares a database (`catalog/` + `requests/` collections). Use the
   `mcp__claude-artifacts__db_*` tools against it.
2. **The workspace's viva-local connector is reachable.** The workspace has a
   `.mcp.json` with a `viva-local` entry (from `vwb mcp --workspace .`), the `mcp`
   extra is installed, and `vwb mcp call list_composites --workspace .` works. Runs
   come **only** from this real connector.

If either is missing, stop and say which — do not fabricate results.

## The database contract (match it exactly)

The canonical schema is the runner template's `db-schema.md`. In short:

- `catalog/<short>` — `{id, short, workspace, description, parameters}`, written once
  by the page owner. Read-only here.
- `requests/<id>` — visitors write `{composite, short, params, steps, status: "queued", requested_at}`.
  This loop advances `status: queued → running → done | failed` and, on success, adds:
  - `run_id`, `source: "viva-local"`
  - `result: {time: [...], series: {observable: [...]}}` — **≤ ~101 points** per series
  - `summary: {observable: {max, t_at_max, min, last}}` — one entry per observable
  - on failure instead: `error: "<message>"` (never leave a request on `running`).

`result.series` is keyed by the observable name the composite emits; the page overlays
every numeric series. No composite-specific names are baked into the page.

## One pass (the algorithm)

For a single drain pass over the page's database:

1. **List queued.** `db_query` / `db_list` the `requests/` collection for
   `status == "queued"`. Nothing queued → report "queue empty" and stop.
2. **Claim it.** For each queued request, `db_str_replace` (or `db_write`) its
   `status` to `"running"` first, so a second drainer does not double-run it.
3. **Run it for real** via viva-local. Reuse the shipped client — do **not** vendor a
   new one:

   ```bash
   # Preferred: the pure reducer + the real connector, in one shot.
   python -I plugins/viva/skills/runner/drain.py <workspace> \
       '{"composite": "<composite-or-short>", "steps": <n>, "params": <json>}'
   # → prints the {status, run_id, source, result, summary} document (or {status:"failed", error}).
   ```

   The CLI calls `vivarium_workbench.lib.mcp_client.run_sync(ws, composite, steps=…, params=…)`
   (the merged kit client) and feeds its result through `build_result_document`. If you
   already have a run result dict in hand, call `build_result_document(run_out)` directly
   (`from drain import build_result_document`). The CLI alternative with no extra deps is
   `vwb mcp call run_simulation composite_id=<id> steps=<n> params='<json>' --workspace .`,
   then reduce its `{time, series}` with `build_result_document`.
4. **Write the result doc.** `db_write` (or `db_str_replace`) the request with the
   fields from step 3: on success `status: "done"` + `run_id` + `source` + `result` +
   `summary`; on failure `status: "failed"` + `error`. Match the contract field names
   exactly.
5. Next request. One pass ends when no `queued` requests remain.

`drain.py` does the series→summary reduction: it downsamples each numeric series to
≤101 points (keeping first + last), builds `result.series` keyed by observable, and
computes `summary[obs] = {max, t_at_max, min, last}`.

## Continuous mode

A runner page is answered by running this skill repeatedly. For a page that keeps
receiving requests, run under `/loop`:

```
/loop 2m /runner <runner-page-slug>
```

Each tick is one drain pass (step 1–5). `--once` forces a single pass and exits.

## <HARD-GATE> Honesty — real runs only

Every `result.series` point and every `summary` number comes from a **real viva-local
run** of the requested composite. Never hand-write, estimate, interpolate, or
"plausibly fill" a series or summary. If a run fails or the connector is unreachable,
write `status: "failed"` with the real error — a failed request is an honest outcome; a
fabricated one is not. The letter is the spirit: do not route around this by
"reconstructing" a result from the composite's expected behavior.
