---
name: session
description: "Use when the user wants to do a goal with the full viva setup: compose-api through the viva-mcp server, and the workspace through viva-local and the /viva skills, in one session. Checks that the user is signed in to compose-api before anything else and stops unless the sign-in is a stored login. Never starts a public run, installs nothing, and never prints a password or token. Takes the goal as its argument, for example /viva:session run biogears_hemorrhage and read its results."
user-invocable: true
disable-model-invocation: true
argument-hint: <goal>
---

# /session

Carry out one goal for the user, under the rules below. The user invoked this command on purpose, so the goal is theirs; the rules bind the whole session.

## Rules for the whole session

- Use the viva plugin: the viva-mcp server for compose-api, and viva-local and the `/viva` skills for this workspace.
- Do not install anything.
- Never start a public run, and never make a run public, even if the goal asks for it. Say so and stop.
- Never print a password or token.

## Step 1: check the sign-in

Call `whoami` on the viva-mcp server, and tell the user the `token_source` it reports.

Do not read past this step, or act on the goal, until `whoami` has returned `token_source` `login`.

If `token_source` is anything else, or `whoami` errors or is unavailable, stop there. Report what you got and the one next step: `compose-api auth login`. Do not try another way: no anonymous run, no other connector, no other server.

Then check the workspace: the current folder must hold both `workspace.yaml` and a Python package `viva_<name>/` (for example `ls workspace.yaml` and `ls -d viva_*/`). A folder with `workspace.yaml` but no package has no composites to run, and the export fails. If either is missing, tell the user before the goal starts, and say which one is missing. viva-local and the `/viva` skills cannot find the workspace's composites without them. Stop unless the goal is only compose-api work through viva-mcp. The fix is to open Claude Code in the workspace folder (for the viva-biogears walkthrough, the clone made by its step 3), or to run `/workspace` to make one.

## Step 2: the goal

Goal: $ARGUMENTS

If the goal above is empty, report the `whoami` result and ask the user for the goal. Otherwise carry the goal out, using the rules above.
