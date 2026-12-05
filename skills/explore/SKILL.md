---
name: explore
description: Use when you need read-only answers about the workspace knowledge graph without running anything — the engine's closure/crank readout (the 5 closure states + the ranked frontier of what needs a decision next), the AC→study gating matrix and unlinked-AC gaps, which studies cite a source, which findings measure an observable, a study's prerequisite DAG, the ranked "decisions needed" list for an investigation, or a quick workspace/server/git status check. Also triggers on "what's the status?", "what needs deciding next?", or "show me the graph".
user-invocable: true
allowed-tools: Bash(*) Read
argument-hint: status | closure <inv> | decisions <inv> | ac-gaps <inv> | source <key> | finding-by-observable | dag <inv> | observable <tok> | composite <id>
---

# /explore

> **Stage:** Question (the read side — surfaces the computed frontier) · **Service:** Strategist (the ranked "decisions needed") · **Lifecycle:** read-only, any phase. Cross-walk: [`docs/concepts/skills-and-the-discovery-cycle.md`](../../docs/concepts/skills-and-the-discovery-cycle.md).

Transversal, **read-only** skill. Queries the workspace **linkage index** — a
derived, ephemeral knowledge graph over the YAML (studies ↔ composites ↔
observables ↔ sources ↔ findings ↔ acceptance ↔ study-DAG). It NEVER writes to
YAML and adds NO AI judgment: it surfaces the deterministic index the
dashboard computes server-side so you don't have to grep.

**Lead with `closure <inv>`.** When you arrive at an investigation, the first
question is "what kind of done is this, and what needs a decision next?" — so run
the **closure/crank readout** first. It is the engine's primary state projection:
the five explicit closure states (which *kind* of done the investigation is) plus
the deterministic ranked frontier (`{priority, op, kind, target}`) and the single
`next` action. It makes no new judgment — it is a pure projection the engine
computes. Then `decisions <inv>` aggregates the divergences/gaps the linkage index
already computes into one ranked list, and the remaining subcommands answer the
follow-up "where does this link?" questions.

`closure` reads the engine directly (an engine CLI call); `decisions` and the rest
hit the dashboard's linkage index. Both are deterministic and AI-free — `explore`
only *surfaces* the frontier; closing an item is `/harden`'s job, never this skill's.

Most subcommands call the dashboard: `GET /api/linkage-index` (the linkage +
navigate queries, param-dispatched) or `GET /api/needs-attention` (the
decisions-needed scan) — the same deterministic derive the old in-process
helpers computed, now TTL-cached server-side. This requires the dashboard
server to be running (see preamble below). The exceptions are `status` (degrades
gracefully with no server) and `closure`, which calls the **engine CLI**
(`python -m discovery_engine.discover … crank`) instead of the dashboard, so it
needs `discovery_engine` importable in the workspace venv rather than a live server.

## Subcommands

| Form | What it does |
|---|---|
| `/explore status` | Quick "is this a pbg workspace?" status check — workspace detection, server liveness, study count, git state. |
| `/explore closure <inv>` | Closure/crank readout — the 5 closure states + the ranked frontier + the single next action. Engine CLI: `discover … crank <inv>`. |
| `/explore decisions <inv>` | Ranked decisions-needed scan. `GET /api/needs-attention?investigation=<inv>`. |
| `/explore ac-gaps <inv>` | AC→study gating matrix + unlinked-AC gaps. `GET /api/linkage-index?investigation=<inv>` → `ac_matrix`. |
| `/explore source <bib_key>` | Studies that cite a bibliography key. `GET /api/linkage-index?source=<bib_key>` → `studies`. |
| `/explore finding-by-observable <token>` | Findings that measure an observable token. `GET /api/linkage-index?observable=<token>` → `findings`. |
| `/explore dag <inv>` | Study prerequisite DAG for an investigation. `GET /api/linkage-index?investigation=<inv>` → `dag`. |
| `/explore observable <token>` | Cross-study observable registry (which composites emit it, which studies use them). `GET /api/linkage-index?observable_registry=<token>` → `studies`, `composites`. |
| `/explore composite <id>` | What a composite emits + which studies use it. `GET /api/linkage-index?composite=<id>` → `emits`, `used_by_studies`. |

## Common preamble (all subcommands)

```bash
# Walk up to workspace root.
DIR="$PWD"
while [ "$DIR" != "/" ] && [ ! -f "$DIR/workspace.yaml" ]; do
  DIR="$(dirname "$DIR")"
done
[ -f "$DIR/workspace.yaml" ] || { echo "ERROR: not inside a pbg workspace"; exit 1; }
cd "$DIR"

INFO=".pbg/server/server-info"
[ -f "$INFO" ] || { echo "ERROR: dashboard server not running. Run /workbench start"; exit 1; }
URL="$(python3 -c "import json; print(json.load(open('$INFO'))['url'])")"
```

### Subcommand: status

Read-only diagnostic. Detects the nearest pbg workspace, checks the
dashboard server, reports study counts, and prints git state.  Works even
when the server is not running — API endpoints are best-effort additions.
Unlike the other subcommands above, `status` does **not** require the
dashboard server to be up (it degrades gracefully) and has its own preamble
below rather than using the "Common preamble" shared by the linkage-index
subcommands.

#### Inputs

None. (Optional: `--path <dir>` to check a specific directory instead of cwd.)

#### Steps

##### 1. Workspace detection

Walk up from cwd (or `--path`) looking for `workspace.yaml`:

```bash
DIR="$PWD"
while [ "$DIR" != "/" ] && [ ! -f "$DIR/workspace.yaml" ]; do
  DIR="$(dirname "$DIR")"
done
```

**If found:**

```
✓ workspace: <name>
  path:         <absolute path to workspace root>
  package:      <package_path>
  schema_ver:   <schema_version>
  imports:      <N imports listed>
  expert_docs:  <N expert docs>
```

**If NOT found:**

```
✗ no workspace.yaml in /path/to/cwd or any ancestor directory
  -> this directory is not a pbg workspace.
```

Then check `~/.pbg/workspaces.json` for registered workspaces and print them:

```
catalog (~/.pbg/workspaces.json): 3 registered workspaces:
  - v2ecoli-workspace  /Users/you/code/v2ecoli-workspace  (last_opened: 2026-05-15)
  - viva-munk          /Users/you/code/munk          (last_opened: 2026-05-15)
  - viva-biomodels     /Users/you/code/biomodels
next:
  /workspace <name> --upstream <repo>   # scaffold a sibling workspace
  /workspace <name> --in-place          # turn this existing checkout into a workspace
  cd <path>                                 # open an existing workspace
```

If `~/.pbg/workspaces.json` is absent or empty, print `catalog: no registered workspaces`.

##### 2. Dashboard server liveness

Probe the running **vivarium-workbench** server directly (the inline check
below): read `<workspace_root>/.pbg/server/server-info` (written by
`/workbench start`) and TCP-probe its URL. Prefix the result with
`server: ` so the consolidated status block stays a one-screen summary.

If `<workspace_root>/.pbg/server/server-info` is absent, print
`server:  not running` and skip the API-endpoint best-effort calls below.

If workspace was not found but cwd has a stale
`.pbg/server/server-info`, surface that as a separate one-liner:

```
stale .pbg/server/server-info in cwd: yes (pid=<N> not running — safe to delete)
```

When the server is alive, hit the three best-effort API endpoints to
enrich the rest of the status output:

- `GET /api/work-status`
- `GET /api/dirty-status`
- `GET /api/workspace-manifest`

Render workstream / dirty-files info as the existing implementation
outline below shows.

##### 3. Git state

From the workspace root (or cwd if no workspace found):

```bash
git rev-parse --abbrev-ref HEAD        # branch name
git status --short --porcelain         # dirty-file count
```

Print:

```
git:     branch=<name>  dirty=<N> files
```

##### 4. Studies

Glob `<workspace_root>/studies/*/study.yaml` **and** `<workspace_root>/investigations/*/studies/*/study.yaml` (flat or nested layout). For each, read `status:` field.
Print:

```
studies: <N> total  (draft: <n>, in-progress: <n>, completed: <n>)
```

If no `studies/` directory: `studies: none`.

> **Implementation:** build the probe from the step specs above — walk up to
> `workspace.yaml`, read `.pbg/server/server-info` for server liveness (a plain TCP
> probe; no separate server skill needed), then git state + `studies/`. No separate
> copy of the script is kept here; the step specs and the example outputs below are
> the contract.

#### Example output (workspace found, server dead)

```text
✓ workspace: v2ecoli
  path:         /Users/you/code/v2ecoli
  package:      v2ecoli
  schema_ver:   2
  imports:      0
  expert_docs:  2
server:  http://127.0.0.1:61341  pid=60307  [DEAD — safe to delete .pbg/server/server-info]
git:     branch=dnaa-replication-studies  dirty=3 files
studies: 6 total  (draft: 6)
```

#### Example output (no workspace found)

```text
✗ no workspace.yaml in /Users/you/code/v2ecoli or any ancestor directory
  -> this directory is not a pbg workspace.
catalog (~/.pbg/workspaces.json): 3 registered workspaces:
  - v2ecoli-workspace      /Users/you/code/v2ecoli-workspace  (last_opened: 2026-05-15)
  - viva-munk              /Users/you/code/munk          (last_opened: 2026-05-15)
  - viva-biomodels         /Users/you/code/biomodels
next:
  /workspace <name> --upstream <repo>   # scaffold a sibling workspace
  /workspace <name> --in-place          # promote this checkout into a workspace
stale .pbg/server/server-info in cwd: yes (pid=60307 not running — safe to delete)
```

---

## closure

**Lead with this.** Print the engine's **closure/crank readout** — its primary
state projection for an investigation. Unlike the other subcommands (which hit the
dashboard's linkage index), this calls the engine CLI directly and prints what it
emits. Read-only: it surfaces the frontier; it never runs an op (that is `/harden`).

```bash
INV="${1:?Usage: /explore closure <inv>}"
python -m discovery_engine.discover --workspace "$DIR" crank "$INV"
```

(`$DIR` is the workspace root from the preamble. No dashboard server is needed, but
`discovery_engine` must be importable in the workspace venv — if `python -m
discovery_engine.discover --help` fails, the install is stale; see
[`docs/conventions/discovery-crank.md`](../../docs/conventions/discovery-crank.md)'s
precondition check. This is the same crank [`/harden`](../harden/SKILL.md) drives off.)

The readout has three parts:

**1. The five closure states** (`states:` line, each `✓`/`✗`). The single
`closure: CLOSED/OPEN` boolean collapses "is it settled?"; these five say *which kind
of done* it is (`discovery_engine/projection/closure_states.py`):

| state | ✓ means |
|---|---|
| `workflow complete` | no open operational items — criteria met, gaps filled |
| `evidence sufficient` | no claim rests on provisional-only evidence |
| `model adequate` | no claim fails its model-adequacy gate (a declared `requires` mechanism is established) |
| `scientifically resolved` | no open challenge, no inadequate claim, no provisional-only claim |
| `discovery active` | a discovery is in progress (a pending finding candidate) |

> The crank's `states:` line is the closure-derived view: `workflow complete` and
> `scientifically resolved` are exact, while the evidence-dependent axes
> (`evidence sufficient` / `model adequate` / `discovery active`) are refined from the
> evidence state in the persisted `cycle_state` (`closure_states_from_cycle`).

**2. The `next` action** — the single highest-value item `[op] kind on target — rationale`.

**3. The ranked `top frontier`** — up to 8 items, each `priority [op] kind target`.
The `op` names what *kind* of work the item needs; read-only, you only interpret it
(point the user at `/harden` to actually close it):

| `op` | what the item needs |
|---|---|
| `branch` | a new study (unaddressed acceptance criterion) or prose for a bare narrative gap |
| `test` | run / evaluate an open question or a run-ready gate |
| `synthesize` | adjudicate an open challenge into a finding |
| `reconcile` | reconcile a divergence across studies |
| `revise_model` | a proposed revision / model disagreement / anomaly on a model version |
| `steer` | an open decision — an expert hand-back, not engine-actionable work |

A whole frontier of one `op` suggests a systematic cause (e.g. every item `steer`
→ the investigation is waiting on expert input, not on more runs). The full crank
contract, verbs, and convergence rule live in
[`docs/conventions/discovery-crank.md`](../../docs/conventions/discovery-crank.md).

Example output:

```text
closure: OPEN  (unaddressed criteria 3, open gaps 0, open challenges 0, frontier 73)
states: ✗ workflow complete · ✓ evidence sufficient · ✓ model adequate · ✓ scientifically resolved · ✗ discovery active
next: [branch] unaddressed_criterion on mw-s1-wall-rupture-deformability-tradeoff  — acceptance criterion '…' not met (behavior: PENDING, verdict: unassessed)
suggested studies: 9 (0 ready, 9 awaiting expert input) — run `discover suggest`
top frontier:
   90  [    branch] unaddressed_criterion  mw-s1-wall-rupture-deformability-tradeoff
   90  [    branch] unaddressed_criterion  mw-s3-emergent-capability-vs-additive-benefit
   60  [     steer] open_decision          Which initial ecology is the primary scenario for S2 …
   58  [revise_model] revision_proposed      rp:s3-protrusions-to-enclosure:…
   50  [ reconcile] divergence             claim:study-bidirectional-syntrophy
```

## decisions

Print the ranked **decisions-needed scan** for an
investigation: every divergence/gap SP1–SP4 computed, gathered + ranked by
severity (high → medium → low). One line per item:
`kind · study/ref · action_hint`. Pure deterministic aggregation, AI-free, no
writes — the output is ephemeral.

The signals: `uncovered_ac` (high), `verdict_divergence` (high), `param_drift`
(high), `hard_gate` (high — a hard-severity report-card axis making the study's
severity gate FAIL; one item per axis in the gate's `gated_by`),
`test_regression` (high when an axis **broke** pass→fail, medium when it
**regressed** — margin fell — since the last run; from the cross-iteration test
diff), `phantom_observable` (high, **build-gated/optional** — only when an
`observables_for_ref` build callable is injected; the server supplies its
cached one when enabled), `open_feedback` (medium), `stale_finding` (low).

```bash
INV="${1:?Usage: /explore decisions <inv>}"
curl -sf "$URL/api/needs-attention?investigation=$INV" | python3 -c '
import json, sys
d = json.load(sys.stdin)
order = {"high": 0, "medium": 1, "low": 2}
last = None
for it in d["items"]:
    if it["severity"] != last:
        last = it["severity"]
        print(f"\n[{last.upper()}]")
    ref = f"{it[\"study\"]}/{it[\"ref\"]}" if it["study"] else it["ref"]
    print(f"  {it[\"kind\"]} · {ref} · {it[\"action_hint\"]}")
s = d["summary"]["by_severity"]
print(f"\n{s[\"high\"]} high / {s[\"medium\"]} medium / {s[\"low\"]} low "
      f"({d[\"summary\"][\"total\"]} total).")
'
```

## ac-gaps

Print the **AC→study gating matrix** for an investigation: one row per
acceptance criterion with its linked `study`, computed `result`, and a **gap**
flag when the criterion has NO `study:` link. Unlinked criteria are the gaps —
they make the report claim coverage that nothing actually gates (e.g.
`chromosome-cycle-calibration` has 5 acceptance criteria with no `study:`).

```bash
INV="${1:?Usage: /explore ac-gaps <inv>}"
curl -sf "$URL/api/linkage-index?investigation=$INV" | python3 -c '
import json, sys
d = json.load(sys.stdin)
m = d["ac_matrix"]
for r in m["criteria"]:
    flag = "  ⚠ GAP (no study linked)" if r["gap"] else ""
    print(f"- {r[\"behavior\"]:50s} study={r[\"study\"] or \"—\"} result={r[\"result\"]}{flag}")
print(f"\n{len(m[\"gaps\"])} unlinked acceptance criteria (gaps).")
'
```

## source

Print which studies cite a bibliography key (study-level `cites[]` + per-band
cites on tests/readouts).

```bash
KEY="${1:?Usage: /explore source <bib_key>}"
curl -sf "$URL/api/linkage-index?source=$KEY" | python3 -c '
import json, sys
d = json.load(sys.stdin)
print("\n".join(d["studies"]) or "(no studies cite this key)")
'
```

## finding-by-observable

Print which findings measure an observable token (resolved through the
finding's `evidence.from_test` → the test's `measure.{path,field}`).

```bash
TOKEN="${1:?Usage: /explore finding-by-observable <token>}"
curl -sf "$URL/api/linkage-index?observable=$TOKEN" | python3 -c '
import json, sys
d = json.load(sys.stdin)
for f in d["findings"]:
    print(f"- {f[\"finding\"]}  (study {f[\"study\"]})")
'
```

## dag

Print an investigation's study prerequisite DAG (nodes + prerequisite/enables
edges from each study's `pipeline_gate`).

```bash
INV="${1:?Usage: /explore dag <inv>}"
curl -sf "$URL/api/linkage-index?investigation=$INV" | python3 -c '
import json, sys
d = json.load(sys.stdin)
for e in d["dag"]["edges"]:
    print(f"{e[\"from\"]} → {e[\"to\"]}")
'
```

## observable

The **cross-study observable registry**: which composites *emit* an observable
`<token>` and which studies use those composites. Unlike `finding-by-observable`
(which resolves through finding evidence in the YAML), this answers "which
composites actually *emit* this observable, and which studies use those
composites" — so it needs the real composite build behind the server's
`observables_for_ref` callable. Matching reconciles the bulk dialects (a query
for `bulk.ATP[c]` finds a composite leaf `bulk[ATP[c]]`).

> **Triggers a composite build** the first time (cached, ~3s); subsequent
> calls are cheap. The server supplies the build callable — there is no
> client-side equivalent.

```bash
TOKEN="${1:?Usage: /explore observable <token>}"
curl -sf "$URL/api/linkage-index?observable_registry=$TOKEN" | python3 -c '
import json, sys
d = json.load(sys.stdin)
print("studies:   ", ", ".join(d["studies"]) or "(none)")
print("composites:", ", ".join(d["composites"]) or "(none)")
'
```

(Note the distinct `observable_registry=` param — `observable=` is the SP4a
finding-by-observable query above, which returns `findings`.)

## composite

What a composite **emits** + which studies **use** it. Also triggers a
composite build (cached).

```bash
ID="${1:?Usage: /explore composite <id>}"
curl -sf "$URL/api/linkage-index?composite=$ID" | python3 -c '
import json, sys
d = json.load(sys.stdin)
print("emits:", ", ".join(d["emits"]) or "(none)")
print("used by studies:", ", ".join(d["used_by_studies"]) or "(none)")
'
```

## Examples

```text
/explore status
/explore closure chromosome-cycle-calibration
/explore decisions chromosome-cycle-calibration
/explore ac-gaps chromosome-cycle-calibration
/explore source agmon-2022
/explore finding-by-observable bulk.ATP[c]
/explore dag chromosome-cycle-calibration
/explore observable bulk.ATP[c]
/explore composite viva_chromosome_rep1.composites.dnaa-binding
```

## Notes

- **Pure query, AI-free.** Every subcommand prints a deterministic result — the
  linkage-index ones hit `/api/linkage-index` or `/api/needs-attention`; `closure`
  calls the engine crank. No model judgment, no writes. `explore` only *surfaces*
  the frontier/graph; closing a frontier item is `/harden`'s job, never this skill's.
- **Requires the dashboard server** for the linkage-index subcommands — if
  `.pbg/server/server-info` is missing, run `/workbench start` first. Two
  exceptions: `status`, which degrades gracefully when the server (or the workspace)
  is missing, and `closure`, which needs no server but requires `discovery_engine`
  importable in the workspace venv (a stale install fails the crank — see
  `docs/conventions/discovery-crank.md`).
- Run from the workspace root (the preamble walks up to find it).

## Reference docs

Background and current reference for this skill in the Vivarium Users Guide:

- [Workspaces & the Workbench](https://vivarium-collective.github.io/viva-docs/investigate/workspaces-and-workbench/)
