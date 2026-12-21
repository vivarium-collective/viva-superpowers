# Where skills run — probe capabilities, don't name the surface

These skills run in different places — Claude Code on a laptop, a machine
connected through Claude Science Compute, or a hosted chat sandbox. You rarely
need to know *which* one. What changes between them is **what you can do**, and
that you can detect directly. So don't branch on a surface name or on
undocumented environment variables — **probe the capability you're about to rely
on, then adapt.** Probing is self-correcting; guessing the surface is not.

## The four probes

| Probe | How | What it means |
|---|---|---|
| **Server reachable?** | `.pbg/server/server-info` exists and its URL answers | Yes → the full dashboard skills work. No → `/workbench start`; if it won't stay up, use the headless path below. |
| **Package tool?** | a package tool answers — in **Claude Science**, Claude's own **packages** tool; otherwise `uv --version` | Yes → you can install/sync and run composites. No → wheel-only `pip`; expect a sandbox. |
| **Editable checkouts?** | `python -c "import vivarium_workbench as w; print(w.__file__)"` (repeat for `viva_superpowers`, `discovery_engine`) | A path under `site-packages` is a **pinned** install; a path in a working tree is **editable**. |
| **Can host a long-lived server?** | after `/workbench start`, `server-info` appears and answers | Yes → the live dashboard (`/explore`, `/viz`). No → the **headless library path**. |

## Adapt from the probes, not a guess

- **Editable checkouts present** → iterate on the framework in place, and you may
  edit it; **don't clobber it** with a PyPI install over the top.
- **Installing in Claude Science** → use Claude's own **packages** tool first: it
  records the install in the session, so the environment stays reproducible. Fall
  back to `uv` (or wheel-only `pip` in a sandbox) when that tool isn't available.
- **No server and no package tool** (a hosted sandbox) → use the **headless
  library path**: run with `vwb run` / `vivarium-workbench-publish` and publish the
  report as an artifact. The live-dashboard skills (`/explore`, `/viz`) aren't
  available there.
- **A server is reachable** → the full skill set works; drive the live dashboard.
- **Private repositories, or genuinely offline** → a hosted backend can't reach
  them. Use a **connected machine** (Claude Science Compute), or Claude Code with
  the local **`viva-local`** connector — see vivarium-workbench's *Run Vivarium
  locally*.

The point: a skill doesn't need to know "am I in Claude Science?" — it needs to
know "is a server here, can I install, are these checkouts editable?" Those are
answerable on the spot, and they're what actually decide how a skill should run.

## No dashboard: drive the workspace through a connector (Claude Science / MCP)

The `viva:` skills' default path is Claude Code with a running workbench, where
they drive the dashboard's HTTP API. In **Claude Science** (claude.ai) or any
other MCP client there is **no local dashboard**, so you use an **MCP connector**.
The plugin bundles two, and they do different jobs:

| | **viva-local** | **viva-mcp** |
|---|---|---|
| Runs on | a machine that holds a workspace (stdio) | the person's computer (stdio, as the plugin ships it); a hosted version at `https://mcp.compose.cam.uchc.edu/mcp` is not live yet |
| Simulations execute | locally, in the workspace's environment | on the compose-api cluster |
| Account | none | the person's compose-api login |
| Tools | composites, studies, investigations, the discovery loop | runs, status, results, environments and the catalog; **no** study, investigation or discovery tools |

- **viva-local** never talks to compose-api. The workspace ships a `.mcp.json`
  that declares it. To add it by hand (e.g. in Claude Code):
  `claude mcp add viva-local -- vwb mcp --workspace .`.
- **viva-mcp** is the route to compose-api from a session. See `/remote-run`.

Connect one, then call its **`orient`** tool **first** — it returns the
connector's full playbook, the MCP counterpart of the `viva:orient` skill.

viva-local's tools are the MCP equivalents of the dashboard skills:

| Capability (dashboard skill) | viva-local tools |
|---|---|
| Run a composite (`/run`) | `list_composites` · `run_simulation` · `fetch_results` |
| Studies & investigations (`/study`, `/investigate`) | `list_studies` · `study_detail` · `study_results` · `run_study` · `list_investigations` · `investigation_detail` · `run_investigation` |
| The discovery loop (`/discover`) | `discovery_status` · `discovery_next` · `discovery_apply` — subject to the same honesty rules (no fabricated numbers, provided-mechanisms-only, interpretation is not evidence) |

Studies are planned to move to compose-api, so viva-mcp can offer them too. The
discovery loop's generative steps will still run in the session (no agents run on
compose-api); until those routes ship, studies and discovery are viva-local's.

**The branch, restated:** workbench running → the dashboard skills (`/explore`,
`/viz`, `/study`, …); no dashboard → viva-local + its `orient` tool for a local
workspace, viva-mcp for runs on compose-api. Full guide:
<https://github.com/vivarium-collective/vivarium-workbench/blob/main/docs/claude-science.md>.
