# viva-superpowers — agent entry point

This is the Claude Code plugin that drives the [vivarium-workbench](https://github.com/vivarium-collective/vivarium-workbench) — a web UI for building and running process-bigraph simulation workspaces. Skills in this plugin read from the dashboard, write to it, and fill it out with content generated from user prompts.

## Start here

1. **Concept map: [`docs/concepts/vivarium-workbench-model.md`](plugins/viva/docs/concepts/vivarium-workbench-model.md)** — canonical vocabulary (Workspace · Study · Baseline · Variant · Intervention · Run · Visualization), the 8-section canonical `study.yaml` (Pass 7), Decide-phase follow-up proposals (Pass 8), on-disk shapes, the dashboard API surface, and which skill controls which concept. **Read this before invoking any Study/Baseline/Variant skill.**
2. **Conventions: [`docs/conventions/`](plugins/viva/docs/conventions/)** — authoritative specs for composites, composite generators, discovery, distribution, visualizations, and bespoke runner scripts.
3. **Skills catalog: [`docs/skills.md`](plugins/viva/docs/skills.md)** — all 18 user-invocable skills with one-line descriptions.
4. **README: [`README.md`](README.md)** — install + quick start for humans.

## Working preconditions

Every skill that touches the dashboard requires:
1. A workspace (a directory with `workspace.yaml` + a Python package, `viva_<pkg>/`). Create via `/workspace`.
2. The dashboard server running. Start via `/workbench start`. Skills read `.pbg/server/server-info` for the URL.

If either is missing, the skill should fail with a clear actionable error pointing the user at the missing precondition.

## Skill design conventions

- **Skill names** are kebab-case under `plugins/viva/skills/<name>/SKILL.md`. Each skill is one file with YAML front-matter (`name`, `description`, `allowed-tools`, optionally `user-invocable: true` and `argument-hint`).
- **Vocabulary:** use **Study**, not "Investigation". The legacy term is kept only in on-disk v2 paths (`investigations/<name>/spec.yaml`) and one or two API body keys for back-compat.
- **API calls:** prefer `/api/study-*` endpoints over the v2 `/api/investigation-*` aliases. New skill code targets v3.
- **Body keys:** standardize on `study:` (not `investigation:`, not `name:` when the body has a separate entry-name field). The server's `_study_name_from_body` accepts all three but new code should send `study:`.
- **Subcommands** (for skills like `/study`) use kebab-case verbs: `new`, `set-objective`, `baseline-add`, `variant-set-params`, `run-baseline`, `propose-followup`, `seed-from-followup`, etc. The `/study` subcommand surface is organized by lifecycle phase (Design → Build → Simulate → Evaluate → Decide).

## Authored-content style (prose the skills write into a Study)

Skills fill Study/Investigation fields with generated prose — `question`, `claim`, `biological_summary`, `conclusion`, `findings[].*`, verdicts, report text. Write that prose in **normal sentence case**. Do **not** use ALL-CAPS words for emphasis: it renders as shouting in the report and the dashboard. Reserve capitals for genuine acronyms (FBA, DNA, ATP, ODE), unit symbols, and enum/status values (`PASS`, `FAIL`, `MIXED`; the Design/Build/Simulate/Evaluate/Decide phases). When a word genuinely needs emphasis, use markdown *italics*, not capitals.

**Write it as a short, readable narrative, not a telegraphic label.** A human reads these. The headline fields — `findings[].statement`, a study's one-line `summary`/`purpose`, the investigation `background`/`hypothesis` — should be a natural sentence or two that carries the key numbers and direction, a little longer than a bare label but never a wall of text. Prefer flowing clauses over stacked fragments and shouted connectives. For example, write *"On FOS, B. adolescentis roughly doubles F. prausnitzii's butyrate while drawing its acetate down — the co-culture far exceeds the F. prausnitzii monoculture"* rather than "On FOS, B. adolescentis raises F. prausnitzii butyrate (co-culture >> F.p-mono) with acetate drawn down." Same facts and numbers, just readable.

The ALL-CAPS in these skills' *own* instructions (e.g. "BIAS TO EXECUTE", "HONEST OPEN QUESTION") is emphasis directed at **you, the agent** — it is not a style to copy into the content you author.

## Editing rules

- **Don't add features the plan doesn't call for.** Each skill has a tight scope; keep it.
- **One change per commit.** Rebasing/squashing later is fine; cohesive diffs are better than big PRs.
- **Tests live in `tests/`.** Most skills don't have unit tests (they're shell + curl); the Python package `viva_superpowers/` does. Run `pytest -q` before committing Python changes.
- **Don't commit secrets, credentials, or workspace data** (no `.pbg/` state, no `workspace.yaml` from real workspaces).
- **Cleanup PRs must spare `notes/` and `references/notes/` in workspaces.** Those directories hold the field records (friction logs, walkthroughs, agent transcripts, per-paper notes) that feed the next round of infrastructure improvements. A `chore(cleanup): …` PR that deletes anything under those paths is suspect — surface the deletion to the user and ask for per-file confirmation. See the scaffold's `notes/README.md` for the convention.

## Common operations cheat-sheet

| Task | Command |
|---|---|
| Survey the workspace | `/catalog` (or `/catalog list`) |
| Open dashboard | `/workbench start` (then visit the URL) |
| Create a study | `/study new <composite-id>` |
| Add a baseline composite to a study | `/study baseline-add <study> --name <n> --composite <id>` |
| Add a variant of a baseline composite | `/study variant-add <study> --name <n> --base-composite <baseline-name> --params '<json>'` |
| Run a baseline composite | `/study run-baseline <study> [--composite <name>]` |
| Run a variant | `/study run-variant <study> --variant <name>` |
| Run a bespoke runner script | `/study run-script <study> [--entry <name>]` (reads `canonical_runs:` block) |
| Run all studies in an investigation | `/investigate run <inv-slug> [--studies a,b] [--entry <name>]` (orchestrates `run-script` across members) |
| Wipe runtime output for a from-scratch rerun | `/study clean <study> [--dry-run] [--include-out-paths]` (refuses to touch git-tracked files) |
| Record a textual intervention | `/study intervention-add <study> --name <n> --description '<text>'` |
| Audit a study's Tests before locking (agentic loop) | `/tests audit <study-slug>` |
| Drive the agentic model-building loop (question → validated model) | `/model-build <study> [--autonomous]` |
| Benchmark the framework's model-building (score across variants) | `/benchmark <suite> [--variant-label] [--score-only]` |
| Add a visualization | `/viz <study> <viz-name> '<description>'` |
| Render a study report | `/report <study>` |
| Run a composite directly (no Study) | `/run <composite-id> [--steps N]` |
| Propose a Decide-phase follow-up study | `/study propose-followup <study> --id <slug> --title '<t>' --motivation '<m>'` |
| Seed a new study from a follow-up proposal | `/study seed-from-followup <parent-study> <proposal-id>` |

For the full set of skill commands, see [`docs/concepts/vivarium-workbench-model.md`](plugins/viva/docs/concepts/vivarium-workbench-model.md#skill--concept-map).

## Repo layout

The shipped Claude plugin lives in its **own subfolder** `plugins/viva/` (so the
plugin download carries only plugin content — skills, hooks, docs — and NOT the
Python package, tests, benchmarks, uv.lock, or this CLAUDE.md). The marketplace
manifest stays at the repo root and points at it (`source: "./plugins/viva"`).

```
viva-superpowers/
├── .claude-plugin/        # marketplace.json ONLY (the catalog; points at plugins/viva)
├── plugins/
│   └── viva/              # THE PLUGIN (what the marketplace installs)
│       ├── .claude-plugin/ # plugin.json + icon.png
│       ├── skills/        # user-invocable skills + `/init` (machine setup) + `/suggest` (internal callback)
│       ├── hooks/         # SessionStart hook (injects viva:orient)
│       └── docs/
│           ├── concepts/      # canonical data-model docs (THIS ENTRY POINT)
│           ├── conventions/   # authoritative spec conventions
│           └── references/     # PDF references (papers)
├── viva_superpowers/      # Python package (schemas, visualizations, helpers)
│                          #   (the wheel force-includes plugins/viva/skills here)
├── tests/                 # pytest suite for the Python package
├── benchmarks/            # model-building benchmark suites
└── scripts/               # ops scripts (audit-pbg-repo, update-scaffold-snapshot)
```

## The discovery-engine seam

The investigation/study framework and the discovery cycle were **extracted to the
standalone [`discovery-engine`](https://github.com/vivarium-collective/discovery-engine)
package** (`discovery_engine.*`). It is the single source of truth for that logic —
study audit/evaluation/verdict/status, rigor, the report linter, the
argument/knowledge/narrative/synthesis projections, post-sim steps, `viz_freshness`,
`workspace_paths`, the `discover` cycle, and more. viva-superpowers depends on it (a
hard dependency in `pyproject.toml`); discovery-engine never imports back (no circular
edge).

**The facade is gone — import `discovery_engine.<m>` directly.** The back-compat shims
that used to re-export the engine under the `viva_superpowers.<m>` name have been
**deleted**. The split is now clean: viva-superpowers = the agent plugin (skills + its
own non-engine modules); discovery-engine = the headless engine that every consumer
imports **directly**. So `from discovery_engine.card_grade import ...`,
`python -m discovery_engine.discover`, etc. — never `viva_superpowers.<engine-module>`.

The modules that genuinely belong to viva-superpowers (import these from
`viva_superpowers`) are the skills/plugin helpers: `catalog`, `feedback_import`,
`feedback_tracking`, `chart_store`, `run_params`, `loop_state`, `test_audit`, plus the
benchmarking / model-build-loop / publishing / packaging helpers. The test-authoring DSL
is still re-exported at the top level (`from viva_superpowers import check, band,
TestBuilder, grade_axis`), but it is now sourced from `discovery_engine.*`, not a shim.

**New engine logic goes into discovery-engine, not here.** Don't re-add a
`viva_superpowers.<engine-module>` re-export and don't re-implement an engine module in
this repo — that would recreate the fork the extraction removed.

## When in doubt

- **What does this concept mean?** → `plugins/viva/docs/concepts/vivarium-workbench-model.md`.
- **How is a composite/generator/etc. structured?** → `plugins/viva/docs/conventions/`.
- **What's the right endpoint to call?** → the concept map's API tables.
