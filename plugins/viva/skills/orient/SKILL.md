---
name: orient
description: "Use at the start of any Vivarium / process-bigraph work, and whenever the user mentions Vivarium, process-bigraph, bigraph-schema, a composite, or a Study — or asks to build, wrap, compose, or run a simulation model (a cell, tissue, colony or ecosystem). Orients you to the viva: skills and the two preconditions every skill assumes. Auto-injected in Claude Code; in a plain chat session the session-start hook does not run, so invoke it yourself."
allowed-tools: Read
---

<SUBAGENT-STOP>
If you were dispatched as a subagent to execute a specific task, ignore this skill and do that task.
</SUBAGENT-STOP>

# Orienting in a viva-superpowers workspace

viva-superpowers turns a **research question into a validated, gated simulation
study** — wrapping real simulators as typed Processes, composing them, and
iterating a model against pre-registered tests until it passes a severity gate,
through the **vivarium-workbench** dashboard. The `viva:` skills are thin clients
over the `viva_superpowers` helpers and the workbench API. **The workbench is the
backend — most skills do nothing without it.**

Each skill serves a stage of the **six-stage discovery cycle** (Question →
Hypothesize → Model → Experiment → Evaluate → Synthesize); full cross-walk:
[`skills-and-the-discovery-cycle.md`](../../docs/concepts/skills-and-the-discovery-cycle.md).

## The Rule

If there is even a 1% chance a `viva:` skill fits what you're about to do, invoke
it BEFORE acting — before reading YAML, exploring, scripting, or curling the API.
The skills encode this workspace's conventions (canonical `study.yaml`, provenance,
pre-registered gates); hand-rolling silently drifts the workspace. Not negotiable;
if a skill turns out wrong you needn't use it, but check first and announce
**"Using /X to …"**.

## Preconditions (every dashboard skill assumes both)

1. A **workspace** (`workspace.yaml` + a `viva_<pkg>/` package). None? → `/workspace`.
2. The **workbench running** (`.pbg/server/`). Not up? → `/workbench start`.

**No local dashboard (Claude Science / any MCP client)?** Drive the workspace
through the **viva-local** connector + its `orient` tool; runs on compose-api go
through **viva-mcp** (runs only, no studies) — see
[`where-skills-run.md`](../../docs/concepts/where-skills-run.md).

## Where am I running?

Don't assume the surface (Claude Code, a connected machine, a hosted sandbox) or
trust env vars — **probe what you can do** (server reachable? `uv`? editable
checkouts?) and adapt: [`where-skills-run.md`](../../docs/concepts/where-skills-run.md).

## The arc — a research question → generated study content

A question does **not** go straight to hand-authored YAML. It runs through the
**agentic model-building loop**, which *generates* the study's content and iterates
it to a gate:

```
question → /model-build <study>          (creates the study if needed)
  AUTHOR tests    /study + /tests
  SELECT model    /catalog + /model (wrap the REAL tool)
  BUILD→RUN→GRADE  iterate the MODEL (never the locked tests) to the severity gate
  DECIDE  pass → findings · verdicts · report GENERATED from the run
                 else → iterate, or GIVE_UP honestly
then  /investigate (group studies) · /harden (rigor)
      · /consolidate (merge settled probes → one multi-arm study)
      · /report (publish) · /benchmark (score the loop)
```

## Route by observable state

| State | Route to |
|---|---|
| No `workspace.yaml`, want to model | `/workspace` **first** |
| Workspace but no `.pbg/server/` | `/workbench start` |
| "wrap X" / "use simulator X" | `/model` |
| any research question ("is X true?", "compare A/B") | `/model-build` (drives the loop; creates the study) |
| run one composite / "what does it emit?" | `/run` (local) · `/remote-run` (compose-api) |
| new, no workspace yet | `/simulate`; lost: `/explore status`, `/catalog` |

Full skill catalog: `docs/skills.md`. Vocabulary + on-disk shapes:
`docs/concepts/vivarium-workbench-model.md`. Rigor conventions:
`docs/conventions/rigor-checklist.md`.

## Red flags — STOP

| Thought | Reality |
|---|---|
| "research question → I'll create a study and fill it in" | `/model-build` — the loop authors tests, sources the model, and generates the content, gated. |
| "I'll hand-write the findings / verdict / result" | They're DERIVED from the run — generate them (`findings --auto`, `set-verdicts`), don't paraphrase. |
| "I'll read/edit the study YAML directly" / "I'll curl the API" | Use the skill — direct edits skip canonicalization, provenance, and the right endpoint. |
| "The server's probably up" | Verify `.pbg/server/` first, or `/workbench start`. |
