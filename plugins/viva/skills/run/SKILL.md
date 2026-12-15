---
name: run
description: Use when the user wants to smoke-test a composite from the workspace catalog directly — run it for N steps and see what observables it emits — without creating or touching a Study. Also triggers on "run this composite", "simulate it for N steps", or "what does this model emit?", and on plain asks to simulate a workspace model — "simulate predator-prey for 300 time units", "rerun with alpha = 1.6", "plot prey against predator".
user-invocable: true
allowed-tools: Bash(*) Read
argument-hint: <composite-id> [--steps N] [--emit p1,p2,...]
---

# /run

> **Stage:** Experiment (local execute) · **Service:** — · **Lifecycle:** Simulate. Cross-walk: [`docs/concepts/skills-and-the-discovery-cycle.md`](../../docs/concepts/skills-and-the-discovery-cycle.md).

Run a composite (spec or generator) for `N` steps and print a summary of
the emitted observables. Wraps `/api/composite-test-run`.

## Where this sits in the arc

The **Experiment** stage (Simulate), in its fast, ad-hoc form: smoke-test one
composite outside any study — the local sibling to `/study`'s `run-baseline` /
`run-variant`, with `/remote-run` the viva-api (GovCloud) sibling. What a run emits
is an *Observation*; turning it into a *Finding* belongs to a study, not here.

<!-- Cross-skill house rule from a study-feedback friction review. General. -->
## House rule: bias to execute

Once a plan or design is approved, **run it** and return the emitted results — not
a description of what you would run, an observer, or a stub. When this run is part
of a study, recording `runs[].outcomes`, running the study's behavior tests, and
reporting are owned by `/study` (see its "bias to execute" house rule).

## Inputs

- `<composite-id>` (required) — the dotted reference
  (e.g. `spatio_flux.composites.metabolism.monod_kinetics`). Use
  `/catalog list` to find IDs.
- `--steps N` (optional) — amount of simulated time to run (time units, not
  output rows). Default `5`. How many points get emitted depends on the
  composite's `interval` (e.g. `interval: 0.01` over `--steps 100` emits ~10,000
  points), so keep `--steps` small for a quick smoke-test.
- `--emit p1,p2,...` (optional) — store paths to emit. Paths use `/` as
  separator (e.g. `stores/fields`). Cascades to descendants. Defaults to
  "emit everything" if omitted.

## Steps

1. Walk up from cwd to find `workspace.yaml`.
2. Read `.pbg/server/server-info` for the dashboard URL.
3. POST to `<url>/api/composite-test-run` with `{"id": "<composite-id>", "steps": <N>, "emit_paths": [...]}` (`emit_paths` optional). **The run is DETACHED** — the POST returns `202 {"run_id": "...", "status": "running"}`, NOT the observables. Do **not** try to read `simulation_id`/`observables` off this response (it doesn't have them; doing so silently reports "0 observables").
4. **Poll** `GET <url>/api/composite-run/<run_id>/status` until `status` is `completed` (or `failed`). Then read the emitted observables from the run directory `.pbg/runs/<run_id>/observables.json` (the observables are **top-level keys**, e.g. `{"global_time": 30.0, "vitals/blood_volume_mL": ...}` — not nested under a `fields` key), plus any `report.html` / `viz.json` there. Print the run_id, final status, and the observables (first 20).
5. Suggest follow-ups:
   - `/workbench open --composite <composite-id>` to inspect in the dashboard
   - `/catalog list` if the composite ID was wrong

**Native-engine composites.** If the run fails with a missing-engine import, the
composite wraps a compiled engine kept in an opt-in `[engine]` extra (base install
compiles nothing — the native-engine packaging contract). To actually run it,
install `viva-<x>[engine]` into the workspace venv **and** the engine's system
libraries first. The wrapper's `[tool.viva.engine]` manifest lists them — `extra`
names the group, `system_apt` / `system_brew` / `conda` the OS packages (e.g.
pymem3dg needs `netcdf` / `netcdf-cxx4`). Surface that list to the user rather than
silently assuming a source build will succeed.

## Implementation outline

```bash
#!/usr/bin/env bash
set -euo pipefail

CID=""; STEPS="5"; EMIT=""
while [ $# -gt 0 ]; do
  case "$1" in
    --steps) STEPS="$2"; shift 2 ;;
    --emit)  EMIT="$2";  shift 2 ;;
    -*)      echo "unknown flag: $1" >&2; exit 1 ;;
    *)       CID="$1";   shift ;;
  esac
done
[ -n "$CID" ] || { echo "Usage: /run <composite-id> [--steps N] [--emit p1,p2,...]"; exit 1; }

DIR="$PWD"
while [ "$DIR" != "/" ] && [ ! -f "$DIR/workspace.yaml" ]; do
  DIR="$(dirname "$DIR")"
done
cd "$DIR"
URL="$(python3 -c "import json; print(json.load(open('.pbg/server/server-info'))['url'])")"
python3 -m discovery_engine.integration.server_preflight --url "$URL" || true  # version-skew preflight (warns; never fails)

EMIT_JSON='null'
if [ -n "$EMIT" ]; then
  EMIT_JSON=$(python3 -c "import json,sys; print(json.dumps(sys.argv[1].split(',')))" "$EMIT")
fi
BODY=$(python3 -c "
import json, sys
cid, steps, emit = sys.argv[1], int(sys.argv[2]), sys.argv[3]
b = {'id': cid, 'steps': steps}
if emit != 'null':
    b['emit_paths'] = json.loads(emit)
print(json.dumps(b))
" "$CID" "$STEPS" "$EMIT_JSON")

# composite-test-run is DETACHED: POST returns 202 {run_id, status:"running"}.
RUN_ID=$(curl -s -X POST -H "Content-Type: application/json" -d "$BODY" "$URL/api/composite-test-run" \
  | python3 -c "import json,sys; r=json.load(sys.stdin); (sys.stderr.write('ERROR: '+r['error']+'\n'), sys.exit(1)) if 'error' in r else print(r.get('run_id',''))")
[ -n "$RUN_ID" ] || { echo "no run_id returned from composite-test-run" >&2; exit 1; }
echo "run_id: $RUN_ID  (detached; polling status…)"

# Poll the detached run to completion.
ST="running"
for _ in $(seq 1 120); do
  ST=$(curl -s "$URL/api/composite-run/$RUN_ID/status" | python3 -c "import json,sys; print(json.load(sys.stdin).get('status','?'))")
  [ "$ST" = "completed" ] && break
  [ "$ST" = "failed" ] && { echo "run failed — see .pbg/runs/$RUN_ID/" >&2; exit 1; }
  sleep 2
done

# The detached runner writes results into the run dir; read observables from there.
python3 -c "
import json, os, sys
run_id, status = sys.argv[1], sys.argv[2]
path = os.path.join('.pbg', 'runs', run_id, 'observables.json')
print('status: ' + status)
if not os.path.exists(path):
    print('(no observables.json at ' + path + ' — check the run dir)'); sys.exit(0)
# The workbench writes observables as TOP-LEVEL keys in observables.json
# (e.g. {"global_time": 30.0, "vitals/blood_volume_mL": ...}), not nested
# under a "fields" key. Read the mapping directly.
obs = json.load(open(path)) or {}
print('observables (' + str(len(obs)) + '):')
for k, v in list(obs.items())[:20]:
    print('  - ' + str(k) + ' = ' + str(v))
if len(obs) > 20:
    print('  ... +' + str(len(obs) - 20) + ' more')
" "$RUN_ID" "$ST"
echo
echo "Next: /workbench open --composite $CID  to inspect in the dashboard"
```

## Example

```text
/run viva_chromosome_rep1.composites.dnaa-binding --steps 10 --emit stores/dnaa
```

Output:

```text
run_id: viva_chromosome_rep1.composites.dnaa-binding__1786129177__354faf  (detached; polling status…)
status: completed
observables (3):
  - glucose = 9.595111
  - biomass = 0.147911
  - acetate = 0.075864

Next: /workbench open --composite viva_chromosome_rep1.composites.dnaa-binding  to inspect in the dashboard
```
## In a chat session (Claude Science — no running server)

This skill normally talks to a running Workbench (via `.pbg/server/server-info`),
which a plain chat session can't keep alive. With no server reachable, don't give
up — take the library / no-server path:

- **Install as a library, and self-install if missing.** These skills run from the
  package-tool environment, which keeps the work in the session's notebook and
  export trail. If Claude Science's package tool is available and the packages
  aren't already present, add them yourself — `uv`, `vivarium-workbench`,
  `viva-superpowers`, `process-bigraph`, `bigraph-schema`, and the workspace's own
  package — **without asking the user**. `uv` is required (scaffolding with
  `vwb scaffold-workspace` and running a composite shell out to it). A separate
  `uv sync` of the workspace's own `.venv` is **optional** — runs work from the
  package-tool environment. Use plain `pip` only if no package tool exists.
- **Operate on files directly.** `study.yaml` and the rest of the workspace are
  plain files — read and edit them directly instead of through the dashboard API.
- **Run and render headless.** Use the Workbench CLI against the workspace rather
  than the server: `vwb run` / `vwb smoke` to execute, and
  `vivarium-workbench-publish --workspace . --out <dir>` to render a static HTML
  report bundle. Publish that HTML as an artifact for the user.
- If none of that is available, say so plainly and point the user at Claude Code
  with `viva:workbench start`.

## Reference docs

Background and current reference for this skill in the Vivarium Users Guide:

- [Composites & wiring](https://vivarium-collective.github.io/viva-docs/compute/composites-and-wiring/)
- [Emitters](https://vivarium-collective.github.io/viva-docs/compute/emitters/)
