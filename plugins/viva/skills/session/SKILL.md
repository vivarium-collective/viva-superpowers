---
name: session
description: "Use when the user wants to do a goal with the viva setup in one session: compose-api through viva-mcp (runs, results, environments, a new composite) and, where the folder has a workspace, viva-local and the /viva skills. Checks the compose-api sign-in first and stops unless it is a stored login. Never starts a public run, installs nothing, never prints a password or token. Takes the goal as its argument, e.g. /viva:session run biogears_hemorrhage."
user-invocable: true
disable-model-invocation: true
argument-hint: <goal>
---

# /session

Carry out one goal for the user, under the rules below. The user invoked this command on purpose, so the goal is theirs; the rules bind the whole session.

## Rules for the whole session

- Use the viva plugin: the viva-mcp server for compose-api, and viva-local and the `/viva` skills for the workspace, where there is one.
- Do not install anything.
- Never start a public run, and never make a run public, even if the goal asks for it. Say so and stop.
- Never print a password or token.

## Step 1: check the sign-in

Call `whoami` on the viva-mcp server, and tell the user the `token_source` it reports.

Do not read past this step, or act on the goal, until `whoami` has returned `token_source` `login`.

If `token_source` is anything else, or `whoami` errors or is unavailable, stop there. Report what you got and the one next step: `compose-api auth login`. Do not try another way: no anonymous run, no other connector, no other server.

## Step 2: check the workspace

The viva-mcp tools work from any folder. The workspace tools need the current folder to hold both `workspace.yaml` and a Python package `viva_<name>/` (check with `ls workspace.yaml` and `ls -d viva_*/`). Without the package there are no composites to export or run locally, and viva-local cannot start.

Report the result before the goal starts, and say which part is missing. Do not stop here: a goal can still run its compose-api parts. For the workspace parts, the fix is to open Claude Code in the workspace folder (for the viva-biogears walkthrough, the clone made by its step 3), or to run `/workspace` to make one.

## Authoring a new composite

A composite is a `.pbg` JSON document of classes and wiring, run in one environment. To write one:

1. Find the environment with `list_environments` (`registry_env` by default).
2. Call `environment_manifest(name)`. For each class it gives the config schema and the ports. Write each node's `config` to its schema, and wire its `inputs` and `outputs` to the state.
3. Write each class's address as `local:<module>.<name>`, from the manifest's `module` and `name`. The manifest's own `local:!` form is never accepted.
4. Run it: `run_simulation(document=<the JSON text>, environment=<name>)`. Then poll `simulation_status` and `fetch_results`.

   A model the composite points to is fetched by the compute node when the run starts. To avoid that fetch, bundle the composite and the model's file in one `.omex` archive, set `model_source` to the file's name inside the archive, and run `run_simulation(document_path=<the .omex>, environment=<name>)`. `document_path` works only where this server runs locally (stdio). A model URL in the JSON can also run, but one attempt failed and an identical attempt then completed, so check the run's status before reporting it.

Use only classes that the chosen environment provides. If the goal needs a class that no environment has, say so and stop that part: this server does not build environments, and composing one is done with the compose-api CLI or the workbench.

## Step 3: the goal

Goal: $ARGUMENTS

If the goal above is empty, report the `whoami` result and the workspace check, and ask the user for the goal. Otherwise carry out each part of it that the checks allow, using the rules above. For each part that cannot run here, say which part, why, and the fix.
