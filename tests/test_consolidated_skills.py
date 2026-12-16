"""Smoke tests for the v0.9 skill consolidation (catalog + model --lightweight).

The skills themselves are SKILL.md-driven bash (no Python module), so the
unit-test surface is the SKILL.md contract: required sections present, the
v0.8 trio subcommands surfaced under the new merged front door, and the
model skill documents both heavy and lightweight modes.
"""
from __future__ import annotations
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
SKILLS = REPO_ROOT / "plugins" / "viva" / "skills"


def _read(skill: str) -> str:
    # A skill's documented contract is SKILL.md + its optional reference.md
    # (heavy detail is split into reference.md per the obra "supporting file"
    # pattern). Read both so content-presence checks survive the split.
    d = SKILLS / skill
    text = (d / "SKILL.md").read_text()
    ref = d / "reference.md"
    if ref.exists():
        text += "\n" + ref.read_text()
    return text


# ---------------------------------------------------------------- catalog merge


def test_pbg_catalog_skill_exists():
    assert (SKILLS / "catalog" / "SKILL.md").exists(), (
        "catalog skill dir is the consolidated home for the v0.8 trio "
        "(/pbg-list, /pbg-install, /pbg-uninstall) — it must be present."
    )


@pytest.mark.parametrize("subcmd", ["list", "install", "uninstall"])
def test_pbg_catalog_documents_subcommand(subcmd):
    text = _read("catalog")
    assert subcmd in text, f"catalog SKILL.md must document the '{subcmd}' subcommand"


@pytest.mark.parametrize("endpoint", [
    "/api/workspace-manifest",
    "/api/catalog-install",
    "/api/catalog-uninstall",
])
def test_pbg_catalog_wraps_dashboard_endpoint(endpoint):
    text = _read("catalog")
    assert endpoint in text, (
        f"catalog must wrap {endpoint} to keep parity with the v0.8 skill it replaces"
    )


@pytest.mark.parametrize("removed", ["pbg-list", "pbg-install", "pbg-uninstall"])
def test_v08_trio_skill_dirs_are_gone(removed):
    assert not (SKILLS / removed).exists(), (
        f"{removed} was merged into /catalog in v0.9 and its skill dir must be removed"
    )


# ----------------------------------------------------------- model lightweight


def test_pbg_model_documents_lightweight_mode():
    text = _read("model")
    assert "--lightweight" in text, (
        "model must document --lightweight (replaces the v0.8 /pbg-wrapper and /pbg-composer)"
    )
    assert "Lightweight Mode" in text or "lightweight mode" in text.lower(), (
        "model must have a dedicated Lightweight Mode section"
    )


def test_pbg_model_lightweight_covers_single_and_composite():
    text = _read("model")
    # Single-tool lightweight form
    assert "single-tool form" in text.lower() or "Lightweight single-tool" in text, (
        "Lightweight Mode must document the single-tool form (replaces /pbg-wrapper)"
    )
    # Composite lightweight form
    assert "composite form" in text.lower() or "Lightweight composite" in text, (
        "Lightweight Mode must document the composite form (replaces /pbg-composer)"
    )


def test_pbg_model_documents_lightweight_output_layout():
    """Lightweight mode should still write into viva_<slug>/{processes,composites}/."""
    text = _read("model")
    assert "viva_<slug>/processes/" in text, "single-tool lightweight writes processes/<tool>.py"
    assert "viva_<slug>/composites/" in text, "composite lightweight writes composites/<name>.py"


@pytest.mark.parametrize("removed", ["pbg-wrapper", "pbg-composer"])
def test_v08_wrap_compose_skill_dirs_are_gone(removed):
    assert not (SKILLS / removed).exists(), (
        f"{removed} was folded into /model --lightweight in v0.9; its skill dir must be removed"
    )


# ---------------------------------------------------------- package -> script


def test_audit_pbg_repo_script_exists():
    script = REPO_ROOT / "scripts" / "audit-pbg-repo.py"
    assert script.exists(), (
        "scripts/audit-pbg-repo.py is the maintainer-facing entry point that replaces the "
        "v0.8 /pbg-package skill"
    )


def test_audit_pbg_repo_script_wraps_package_audit():
    script = REPO_ROOT / "scripts" / "audit-pbg-repo.py"
    text = script.read_text()
    assert "from viva_superpowers.package_audit import main" in text, (
        "audit-pbg-repo.py should reuse viva_superpowers.package_audit — do not duplicate logic"
    )


def test_pbg_package_skill_dir_is_gone():
    assert not (SKILLS / "pbg-package").exists(), (
        "/pbg-package skill was removed in v0.9; the maintainer audit lives at "
        "scripts/audit-pbg-repo.py and the import surface still works via viva_superpowers.package_audit"
    )


# ----------------------------------------------------------- status delegation


def test_pbg_status_reports_server_liveness():
    """status was folded into /explore as a subcommand
    ("### Subcommand: status") from the standalone /status skill."""
    text = _read("explore")
    assert ".pbg/server/server-info" in text, (
        "explore's status subcommand must probe the workbench server-info "
        "for its server-liveness section (the report-mirror /server was retired)"
    )


# ----------------------------------------------- suggest stays for callback


def test_pbg_suggest_remains_for_dashboard_callback():
    """suggest is invoked by the vivarium-workbench 'Suggest' button.

    Removing it would break the dashboard's repo-name/PR-title/PR-body suggest flow,
    so v0.9 keeps the skill registered but flags it as internal-only.
    """
    assert (SKILLS / "suggest" / "SKILL.md").exists(), (
        "suggest must remain installed for the vivarium-workbench Suggest callback"
    )
    text = _read("suggest")
    assert "internal" in text.lower(), (
        "suggest frontmatter/body should flag it as an internal dashboard callback"
    )


# -------------------------------------- command-free skills carry no shell access


def _front_matter(skill: str) -> str:
    text = (SKILLS / skill / "SKILL.md").read_text()
    assert text.startswith("---\n"), f"{skill}: SKILL.md must open with YAML front-matter"
    end = text.find("\n---\n", 4)
    assert end != -1, f"{skill}: front-matter not closed"
    return text[4:end]


@pytest.mark.parametrize("skill", ["orient", "suggest"])
def test_read_only_skills_have_no_command_access(skill):
    """Security audit 15 Dec 2026, finding #8 / step 9: a skill that only reads must not be able to
    run shell commands, so a tampered copy can't execute where a compose-api sign-in is stored.
    orient (auto-injected every session) and suggest (an internal dashboard callback that only reads
    a request file and writes a response) need no commands; both must pin allowed-tools without Bash.
    """
    fm = _front_matter(skill)
    allowed = next((ln for ln in fm.splitlines() if ln.strip().startswith("allowed-tools:")), None)
    assert allowed is not None, f"{skill}: must declare allowed-tools (least privilege), not inherit every tool"
    assert "Bash" not in allowed, f"{skill}: a command-free skill must not grant Bash — {allowed!r}"
