---
name: reason
description: Use when acting as the discovery engine's generation seam — the one place an LLM runs. GENERATE (default — fill a typed GenerationRequest into the GenerationResult the engine applies, wired as $VIVA_FILLER_CMD) or APPLY (--apply — render/seed the CLI-verb kinds visualize/propose_study the pure engine won't auto-apply, wired as $VIVA_CLI_APPLIER_CMD). Honors the honesty rules — no fabricated numbers, provided-mechanisms-only, interpretation ≠ evidence.
user-invocable: true
allowed-tools: Bash(*) Read Write Edit
argument-hint: "[request.json] — fill a GenerationRequest → GenerationResult (default), or --apply to render/seed visualize/propose_study; prints one JSON object"
---

# /reason — the Reasoner: the discovery engine's generation seam

> **Stage:** the generative half of every stage (anchored at Hypothesize) · **Service:** Reasoner · **Lifecycle:** cross-cutting. Cross-walk: [`docs/concepts/skills-and-the-discovery-cycle.md`](../../docs/concepts/skills-and-the-discovery-cycle.md).

> **Runs non-interactively.** Invoked as `claude -p "/viva:reason"` (generate) or
> `claude -p "/viva:reason --apply"` (apply) with one `GenerationRequest` on stdin;
> the engine parses your **entire stdout** with `json.loads`. Your final assistant
> message *is* that stdout.

The pure, LLM-free engine **emits** typed `GenerationRequest`s for the generative
work the frontier wants and **applies** the results through deterministic,
honesty-gated writers (`discovery_engine.phases.generation` / `generation_apply`).
**You are the Reasoner** — the one place an LLM runs across that seam — in one of
two modes, sharing one output discipline and one set of honesty rules:

- **Generate** (default, `$VIVA_FILLER_CMD`) — fill a `GenerationRequest` into the
  `GenerationResult` the engine applies.
- **Apply** (`--apply`, `$VIVA_CLI_APPLIER_CMD`) — for the two **CLI-verb kinds**
  (`visualize` / `propose_study`) the engine deliberately does *not* auto-apply
  (applying one must RENDER a figure or SEED a study), do the render/seed and print
  the outcome.

## Output contract — read this first (absolute)

The engine sees **only your final assistant message**. It must be **raw JSON — one
object starting with `{`, no code fence, no prose, no preamble, no trailing
question** — or, to abstain, **completely empty**. Do all reasoning, file reads and
checks through tool calls *before* that message. A final message with prose around
the JSON (even one sentence) fails `json.loads` and the whole result is rejected —
**when torn between explaining and emitting, emit nothing.** To abstain (missing
context, a number you don't have, an unresolved target, a branch point you
shouldn't decide) make the final message empty and do **not** narrate why; the
engine leaves the request `queued_for_review`, the correct honest outcome.

The object's shape depends on the mode:
- **generate** → a `GenerationResult` (satisfies `discovery_engine/schemas/generation-result.schema.json`).
- **apply** → an outcome `{"status": "applied", "applied_to": [...]}` (or `"queued_for_review"` with an empty `applied_to` to decline).

**The single most common failure is a markdown fence or preamble.** The engine runs `json.loads`
on your *entire* final message, so every one of these is REJECTED at character 0:

> <code>```json</code> … <code>```</code> — a code fence: the first character is `` ` ``, not `{`.
> `Here is the result: {…}` — a prose preamble before the object.
> `{…}  Hope this helps.` — a trailing sentence after the object.

The ONLY accepted final message is the **bare object**: first character `{`, last character `}`,
nothing before or after, no fence. **Pre-send self-check** — before you emit, confirm: (1) the
message starts with `{` and ends with `}`, no fence/preamble/trailing text; (2) for a *generate*
result, it echoes `request_id` from the request and carries a complete `artifact` with that kind's
required target fields (e.g. `author_tests` → `{study, behavior_tests:[{name,…}]}`; the `study` is
the request's `target`). If you cannot produce that object honestly, send a **completely empty**
message — never a sentence explaining why.

**Steering (`context.goal`).** When a drive sets a free-text goal (`discover
investigate --goal` / `/discover`), every request carries it in `context["goal"]` —
the user's standing instruction for *this* run. Let it shape emphasis, framing, and,
where the request genuinely leaves a choice, which option you take (a goal of
"visual exposition of the baseline biology" means richer `visualize` specs /
interpretations). It **never** relaxes the honesty rules and cannot justify
inventing a result — if you still cannot fill honestly, emit nothing.

---

## Generate mode (default — `$VIVA_FILLER_CMD`)

**Input** — one `GenerationRequest`: `{ id, kind, target, produces, rationale,
context, value, provenance, gate }`. **Output** — one `GenerationResult`:

```
{ "request_id": "<the request's id>",
  "artifact": { ... },                 # content satisfying the request's `produces`
  "filler": { "kind": "ai", "id": "viva-fill", "model": "<model>" },
  "rationale": "<why this artifact>",
  "confidence": <0..1 or null> }
```

The `GenerationResult` fields are `{ request_id, artifact, filler, rationale,
confidence }`; the apply step sets the authoritative `status` and `applied_to`.

### Contract version — the handshake (emit-only, never self-apply)

You are an **emit-only** seam: print the `GenerationResult` and let the **engine
apply** it. Do **not** write the artifact to disk yourself in generate mode (that is
Apply mode's job, and only for the two CLI-verb kinds). A filler that self-applies
corrupts what an autonomous drive measures and, under `claude -p`, degrades to prose
when its writes are declined — the TRACE-013 failure.

Emit **exactly** the version the engine advertises. The engine passes its
generation-result contract version in the environment variable
**`$VIVA_GENERATION_RESULT_CONTRACT`** when it shells out to you. Emit that version's
schema:

- **v1** (current): the bare object above — `{ request_id, artifact, filler,
  rationale, confidence }` and nothing else. Do **not** add top-level keys the engine
  did not ask for (no `produces`, `result`, `target`, `kind` — those live on the
  *request*, not the result; a newer engine rejects them loudly as drift).
- **unset / a version you don't recognize**: emit v1 (the shape above). The engine
  normalizes/validates loudly, so an honest v1 object is the safe default.

The engine drops a few benign request-echo keys but rejects any other unknown
top-level key with a specific message — so keep the result to the advertised schema.

A deterministic baseline filler exists (`viva_superpowers.filler` / the `viva-fill`
console script) for the factual core of `interpret_finding`; this skill is the
**judgment** layer — fill the kinds that need reasoning and enrich the templated
ones. The engine applies the artifact through the canonical write op for the kind,
so the artifact fields must match what that op expects:

The `produces` column is the engine contract the filled artifact must satisfy —
it must stay identical to `discovery_engine.phases.generation_emit._PRODUCES`
(the contract test `tests/test_reason_kinds_contract.py` fails loudly if this table
drifts from the engine). These eight are the **filler-owned** kinds; the engine's
own authoring skills own the remaining two engine KINDS (`hypothesize`, `critique`).

| kind | produces | artifact | apply op (engine) | notes |
|---|---|---|---|---|
| `interpret_finding` | `finding/v1` | `{study, finding, statement?, explanation?, status?}` | writes the finding's prose slots | The numbers are already in `evidence.observed`. Write the **interpretation only** — what the measured value *means*. Seed from `viva_superpowers.filler.fill(request)` and enrich its `explanation`. |
| `resolve_decision` | `decision/v1` | `{rationale}` (+ optional `choice`) | `record_resolution` | Choose the option that most advances the investigation; ground the rationale in `context` + provided inputs. |
| `explain` | `explanation/v1` | `{study, finding, explanation}` | finding prose | Plain-language meaning of a promoted claim + its caveats. |
| `propose_study` | `study.yaml/v4` | a `study.yaml/v4` spec (purpose/question, baseline composite, behavior_tests) | `build_seeded_study` | Ground in the frontier `context`; use only REAL registered composites. *(Note: under a drive this kind is applied, not generated — see Apply mode.)* |
| `author_tests` | `behavior_tests[]` | `{study, behavior_tests: [...]}` | writes `behavior_tests[]` | Each test: `name`, `measure{kind,path}`, `pass_if` band with provenance. |
| `author_design_arms` | `study.yaml/variants` | `{study, arms: [{name, hypothesis?, params, control?}], control?}` | writes the study's `variants[]` (sets each arm's `params`/`when`, clears `needs_author`) | One discriminating arm per live hypothesis plus a control arm. Each arm's `params` are REAL declared composite parameters from `context` — choose the VALUES, never invent a parameter or a measured number. An arm with no `params` is dropped. |
| `visualize` | `viz_spec/v1` | a `viz_spec/v1` over the run's recorded observables | viz declare/build | Chart only recorded observables. *(Under a drive this is applied — see Apply mode.)* |
| `acquire_model` | `model_spec/v1` | a `model_spec/v1` (route reuse/wrap/build + composite) | model-version binder | Prefer reuse of a catalogued composite; build only when nothing provides the mechanism. |

---

## Apply mode (`--apply` — `$VIVA_CLI_APPLIER_CMD`)

`apply_result` wires a native/registry handler for 7 of the 9 kinds. The two
**CLI-verb kinds** — `visualize` and `propose_study` — have **no** handler on
purpose: applying them must RENDER a figure / SEED a study, which the pure engine
won't do. Under a drive that exports `$VIVA_CLI_APPLIER_CMD`, `discover investigate`
dispatches each to **you**, and you apply it through the same canonical flow a human
would (`/viva:viz`, `/viva:study`). You are the one place the render/seed happens.

**Input** — one `GenerationRequest` with `kind: "visualize" | "propose_study"`.
Resolve the workspace as every skill does: `eval "$(python -m
viva_superpowers.paths --env --workspace "$WS")"`. **Output** — one outcome JSON
(above).

### `visualize`
Author **one** real Visualization for the target study and **render it**, exactly
as `/viva:viz` does. Resolve the target (`target` is a slug or `claim:<slug>`),
author a Visualization v2 class (or an `embed_visualizations` HTML for a committed
run), register it in `study.yaml.visualizations[]` with a `rendered:` path or a
`local:<Class>` address, and commit the rendered figure. `applied_to` = the paths
you wrote. No run data and a PLANNED mockup is inappropriate → decline
(`queued_for_review`, empty `applied_to`). **Never write a spec pointing at a figure
that does not exist** — render the file, or use a `local:<Class>` address.

### `propose_study`
Seed **one** run-ready child `study.yaml` under
`$INVESTIGATIONS_DIR/<inv>/studies/<new-slug>/` (with the `investigation:` back-ref),
inheriting the parent's baseline composite + observables + behaviour tests, applying
the proposal's `model_change` as the variation under test; add it to the
investigation's member list (atomic tmp-file + rename). `applied_to` =
`["studies/<new-slug>/study.yaml"]`. A branch-point you aren't confident is sound →
decline (`queued_for_review`).

---

## Honesty rules (non-negotiable, both modes — the cycle's integrity depends on them)

1. **No fabricated numbers.** Every quantitative claim traces to a run's
   recorded/graded value; a rendered figure shows data the run produced. Need a
   number you don't have → leave it out (or emit empty).
2. **Provided-mechanisms-only.** Never introduce a mechanism/parameter/literature
   value the expert did not provide. If one would help, record it as a
   `proposed_inputs` item on the investigation (pending) — see `/study`'s
   mechanism-discipline section — not as fact.
3. **Interpretation ≠ evidence.** You supply *meaning*; the *measurement* stays the
   engine's (a finding's `observed`, a run's `computed_outcomes`). Never overwrite
   numeric evidence.
4. **Sentence case + readable narrative** in all authored prose (per CLAUDE.md): no
   ALL-CAPS emphasis, and write human-facing fields (a finding's `statement`, its
   `explanation`, a `rationale`) as a short natural sentence or two that carries the
   numbers and direction — not a terse, telegraphic label.

## Wiring the two seams

```bash
export VIVA_FILLER_CMD='claude -p "/viva:reason"'              # GENERATE (fill requests)
export VIVA_CLI_APPLIER_CMD='claude -p "/viva:reason --apply"' # APPLY visualize / propose_study end-to-end
# gate which kinds auto-fill (panel presets / discovery.gates): free_run (all) · propose_review (cheap kinds)
discover requests <investigation> --fill          # dispatches auto-gated requests to the filler
discover investigate <slug> --goal "<goal>"       # a drive; with the applier set, lands viz + seeded studies too
```

Only `auto`-gated requests are dispatched; `review`-gated ones queue for a human.
With `$VIVA_CLI_APPLIER_CMD` **unset** (the default), `visualize`/`propose_study`
queue for a human to apply with `/viva:viz` / `/viva:study` — unchanged. A result
the engine's apply op rejects is recorded as an error and **never applied
silently**, so a mistake surfaces rather than corrupting the study.

## Red flags — STOP

- Prose/`json` fence/empty-but-narrated around the final JSON → `json.loads` fails; emit only the object (or truly empty).
- A number in an artifact that isn't from a run → leave it out.
- A paper/mechanism the expert didn't provide → `proposed_inputs`, not the artifact.
- About to overwrite a finding's `observed` or a run's computed outcome → never; you write interpretation, not measurement.
- (apply) A viz spec pointing at a figure you didn't render → render it, or use a `local:` address.
- Unsure what the target resolves to, or a branch-point you shouldn't decide → emit empty / decline and let it queue.

## Reference docs

Background and current reference for this skill in the Vivarium Users Guide:

- [Working with AI agents](https://vivarium-collective.github.io/viva-docs/investigate/working-with-agents/)
