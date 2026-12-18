"""The /session skill: the strict compose-api gate lives only in the invoked skill.

These are text-contract tests. They pin the SKILL.md wording the gate depends on; they
say nothing about how the model behaves. The behaviour was checked live (claude -p with
the plugin from this branch: the goal reached the model, and whoami reported login).
"""
from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins" / "viva"
SESSION = PLUGIN / "skills" / "session" / "SKILL.md"
ORIENT = PLUGIN / "skills" / "orient" / "SKILL.md"
SESSION_START = PLUGIN / "hooks" / "session-start"

def _split(text: str) -> tuple[dict, str]:
    assert text.startswith("---\n"), "SKILL.md must start with YAML frontmatter"
    end = text.find("\n---\n", 4)
    assert end != -1, "SKILL.md frontmatter not closed"
    return yaml.safe_load(text[4:end]) or {}, text[end + 5 :]


def _section(body: str, start: str, end: str | None) -> str:
    i = body.index(start)
    return body[i:] if end is None else body[i : body.index(end)]


def test_goal_placeholder_is_once_and_after_the_sign_in_gate():
    """Falsified if the goal placeholder is dropped, duplicated, or moved before Step 3, or if
    Step 1 loses its whoami/token_source check, its 'until login' hold, its stop clause, or its
    error branch, so the goal could run before, or without, the sign-in check."""
    _, body = _split(SESSION.read_text())
    assert body.count("$ARGUMENTS") == 1, "the goal must appear exactly once"
    assert body.index("$ARGUMENTS") > body.index("## Step 3"), "the goal must come after Step 3"
    step1 = _section(body, "## Step 1", "## Step 2")
    assert "Call `whoami` on the viva-mcp server" in step1, "Step 1 must actually call whoami"
    for required in ("token_source", "login", "until", "stop", "errors"):
        assert required in step1, f"Step 1 must mention {required!r}"


def test_workspace_check_reports_and_does_not_stop_the_goal():
    """Falsified if the workspace check goes back to stopping the whole goal (a compose-api-only
    goal can run in any folder), or stops checking for both workspace.yaml and a viva_<name>/ package."""
    _, body = _split(SESSION.read_text())
    step2 = _section(body, "## Step 2", "## Authoring")
    for required in ("workspace.yaml", "viva_<name>/", "Do not stop here"):
        assert required in step2, f"Step 2 must mention {required!r}"
    assert "Stop unless" not in step2, "Step 2 must not stop the goal"


def test_authoring_says_how_to_write_a_composite_and_that_no_build_happens():
    """Falsified if the authoring section loses the manifest step, the local:<module>.<name>
    address form, the statement that this server builds no environment, or the .omex route for a model."""
    _, body = _split(SESSION.read_text())
    authoring = _section(body, "## Authoring", "## Step 3")
    for required in ("environment_manifest", "local:<module>.<name>", "does not build environments", "run_simulation", ".omex", "document_path", "check the run's status"):
        assert required in authoring, f"authoring must mention {required!r}"


def test_public_run_prohibition_is_absolute():
    """Falsified if the prohibition on public runs gains an exception ('unless ...'),
    which a goal such as 'run X and publish it' could then satisfy."""
    _, body = _split(SESSION.read_text())
    rule = next(line for line in body.splitlines() if "public run" in line)
    assert rule.startswith("- Never"), f"public-run rule must be absolute, got {rule!r}"
    assert "unless" not in rule, f"public-run rule must have no exception, got {rule!r}"


def test_user_invoked_only_and_takes_a_goal_argument():
    """Falsified if the skill becomes model-invocable (Claude could start the gate on its
    own) or loses its <goal> argument hint."""
    fm, _ = _split(SESSION.read_text())
    assert fm.get("disable-model-invocation") is True
    assert fm.get("user-invocable") is True
    assert "<goal>" in str(fm.get("argument-hint", ""))


def test_no_compose_api_gate_in_the_autoloaded_context():
    """Falsified if any part of the sign-in gate (its tool, its field, or its wording) is
    moved into the channel every session receives (orient or the SessionStart hook),
    which would reach no-account users too."""
    _, orient_body = _split(ORIENT.read_text())
    hook = SESSION_START.read_text()
    for forbidden in ("token_source", "whoami", "sign-in", "login"):
        assert forbidden not in orient_body, f"orient must not carry {forbidden!r}"
        assert forbidden not in hook, f"hooks/session-start must not carry {forbidden!r}"
