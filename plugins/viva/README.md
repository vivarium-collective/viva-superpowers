# viva — build and validate multiscale simulation models with Claude

**viva** (the [Vivarium Collective](https://github.com/vivarium-collective) plugin)
turns a research question into a gated, reproducible simulation study. Wrap any
simulator — **ODE, FBA, spatial, or agent-based** — as a reusable
[process-bigraph](https://github.com/vivarium-collective/process-bigraph) component,
compose components into larger models, and generate figures and a shareable report.
The schema, packaging, registry, and report boilerplate is written for you.

It is richest in **Claude Code** (it drives a local
[vivarium-workbench](https://github.com/vivarium-collective/vivarium-workbench)
dashboard); the modeling and authoring skills also work in a plain chat session and
in **Claude Science**.

## Use with Claude Science

In a Claude Science (claude.ai) chat, install the plugin, then try a prompt like:

- *"Scaffold a vivarium workspace, build a Lotka–Volterra predator–prey composite,
  run it for 100 steps, and show the trajectory."*
- *"Wrap this SBML model as a process-bigraph step and run a time course."*
- *"Compare two parameterizations of my model as a gated study and publish a report."*

The authoring and run skills work from the package-tool environment, so the work
stays in Claude Science's notebook and export trail. See
[Using viva in chat](https://vivarium-collective.github.io/viva-docs/using-in-chat/)
for the end-to-end workflow.

## Who it's for

Systems biologists and modelers who want to build, compose, and validate simulation
models — whole-cell, metabolic (FBA), ODE, agent-based, or spatial — with an agent
doing the boilerplate.

## Install

- **Claude Code:** `/plugin install viva@viva-superpowers`
- **Claude app:** Customize → Plugins → Add → Add from a repository →
  `vivarium-collective/viva-superpowers`

## Docs

- Full documentation: https://vivarium-collective.github.io/viva-docs/
- Using viva in chat / Claude Science:
  https://vivarium-collective.github.io/viva-docs/using-in-chat/
