# viva-superpowers — agent gateway (harness-neutral)

This file is the entry point for coding agents that read `AGENTS.md` (Codex,
Cursor, and others). It plays the same role as the `viva-orient` skill, which
Claude Code auto-injects at session start via `hooks/session-start` — on harnesses
without that hook, **this file is the gateway.**

viva-superpowers builds **process-bigraph research workspaces** — wrapping
simulators as typed Processes, composing them, and running studies through the
**vivarium-workbench** dashboard. The capabilities are documented as skills in
`skills/<name>/SKILL.md`; the backend is the `viva_superpowers` Python CLI plus the
workbench HTTP API. **The workbench is the backend — most skills do nothing useful
without it.**

## How to use a skill on this harness

There is no `/plugin` marketplace, no "Skill tool", and no slash-command runner
here — those are Claude Code mechanisms. Instead: **when a `viva:` skill fits the
task, open its `skills/<name>/SKILL.md` and follow it before acting.** A `/x`
name in this file or in a skill body names the file `skills/x/SKILL.md`; read
it. Ignore Claude-only frontmatter (`allowed-tools`, `argument-hint`). For the full
idiom map — subagent dispatch, `superpowers:` composition, tool names — see
[`references/codex-tools.md`](references/codex-tools.md).

## The Rule

**If there is even a 1% chance a `viva:` skill fits what you are about to do,
open its `SKILL.md` and follow it BEFORE acting** — before reading YAML, exploring
the workspace, writing a script, or calling the API by hand. The skills encode this
workspace's conventions (canonical `study.yaml`, the AI-free/dashboard split,
provenance); hand-rolling around them silently drifts the workspace. This is not
negotiable; you cannot rationalize your way out of it. If a skill turns out wrong
for the situation you don't have to use it — but you must check first. When you do,
announce **"Using /X to …"**.

## Where are you? Route by observable state (check top to bottom)

| State you can observe | Route to |
|---|---|
| No `workspace.yaml` in cwd/ancestors, and the user wants to model something | `/workspace <name>` **first** — never wrap tools or write models into a bare directory |
| Workspace exists, but `.pbg/server/` is missing/stale (no dashboard) | `/workbench start` |
| "wrap X" / "use simulator X" / "add a solver" | `/model` (default bridges the REAL tool; `--lightweight` for in-workspace) |
| "is X true?" / "compare A vs B" / any research question | `/study new` (group several under `/investigate`) |
| "run this composite" / "what does it emit?" | `/run` (local) · `/remote-run` (viva-api / GovCloud) |
| new, no workspace yet / "just simulate X" in plain words | `/simulate` (sets up viva-local, runs a real model, charts it) |
| "what's here?" / lost / just arrived | `/explore status`, then `/catalog` |

**First session, from nothing:** `/workspace my-model` → `/workbench start`
→ then wrap a tool (`/model`) or design a study (`/study`). "Model X"
always means **workspace first**.

## Skill map

| Group | Skills |
|---|---|
| **Wrap & compose** | `/model` (wrap a simulator as a Process, or compose several) |
| **Workspace lifecycle** | `/workspace` (scaffold), `/workbench` (dashboard server), `/init` (machine setup) |
| **First run** | `/simulate` (plain-language ask → local workspace + viva-local → a real run and chart in chat; the front door for newcomers) |
| **Studies & runs** | `/study` (design→build→simulate→evaluate→decide), `/tests` (author/enrich/run graded tests → margin + diff feedback; also `audit` — Tests sufficiency before pre-registration lock — `cite-bands` — acceptance-band provenance — and `biology-forward` — author finding numbers + mechanism prose), `/model-build` (autonomous loop: question → author Tests → audit → lock → build/run/evaluate → iterate model until pass), `/benchmark` (run a suite through the loop → process-quality rubric → report diff-able across framework variants), `/run`, `/investigate`, `/report`, `/viz` |
| **Navigate & status** | `/catalog`, `/explore` (read-only graph queries + "decisions needed"; also `status`) |
| **Evidence & rigor** | `/harden` (verify source · triage the load-bearing gap · root-cause failing gates; biology-forward finding authoring is now `/tests biology-forward`), `/consolidate` (merge settled probe-studies → one multi-arm study; destructive, non-reversible) |

Each names `skills/<name>/SKILL.md`. Vocabulary and on-disk shapes:
`docs/concepts/vivarium-workbench-model.md`.

## Red flags — STOP, you're rationalizing

| Thought | Reality |
|---|---|
| "I'll just read the study YAML and edit it directly" | `/study` — direct edits skip canonicalization + provenance. |
| "I'll write a quick script to run the composite" | `/run` (or `/study run-*`) already does this correctly. |
| "The API call is simple, I'll curl it" | The skill knows the right endpoint and the AI-free/dashboard split. |
| "I'll wrap the tool here, no workspace needed" | Wrapping into a bare dir strands the code — `/workspace` first. |
| "The server's probably up, I'll start" | Verify `.pbg/server/` first, or `/workbench start`. |

---

_Cross-harness support is a spike — see [`docs/cross-harness.md`](docs/cross-harness.md)
for what's portable, what each harness needs, and current limitations. The routing
table and Rule above are kept in sync with `skills/orient/SKILL.md` by
`tests/test_cross_harness.py`._
