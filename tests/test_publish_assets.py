"""Tests for viva_superpowers.publish_assets.emit — the read-only-workbench
publish-asset templater (fills the gap that `vivarium-workbench add-dashboard`
is not a real CLI subcommand).
"""

from __future__ import annotations

import os
from pathlib import Path

from viva_superpowers.publish_assets import emit


def test_emit_writes_both_files_at_expected_relative_paths(tmp_path: Path) -> None:
    paths = emit(tmp_path, name="fenics")
    rel = {p.relative_to(tmp_path) for p in paths}
    assert Path("scripts/publish_dashboard.sh") in rel
    assert Path(".github/workflows/publish-dashboard.yml") in rel
    assert (tmp_path / "scripts" / "publish_dashboard.sh").is_file()
    assert (tmp_path / ".github" / "workflows" / "publish-dashboard.yml").is_file()


def test_script_is_executable(tmp_path: Path) -> None:
    emit(tmp_path, name="fenics")
    script = tmp_path / "scripts" / "publish_dashboard.sh"
    assert os.access(script, os.X_OK)


def test_script_contains_publish_invocation_and_default_base_path(tmp_path: Path) -> None:
    emit(tmp_path, name="fenics")
    text = (tmp_path / "scripts" / "publish_dashboard.sh").read_text()
    assert "vivarium-workbench-publish" in text
    assert "/fenics/workbench" in text
    assert "find " in text and "*.map" in text
    assert ".nojekyll" in text


def test_workflow_contains_gh_pages_publish_steps_and_default_base_path(tmp_path: Path) -> None:
    emit(tmp_path, name="fenics")
    text = (tmp_path / ".github" / "workflows" / "publish-dashboard.yml").read_text()
    assert "gh-pages" in text
    assert "vivarium-workbench" in text
    assert "/fenics/workbench" in text
    assert "scripts/publish_dashboard.sh" in text


def test_default_base_path_is_slash_name_slash_dashboard(tmp_path: Path) -> None:
    emit(tmp_path, name="foo-bar")
    text = (tmp_path / "scripts" / "publish_dashboard.sh").read_text()
    assert "/foo-bar/workbench" in text


def test_default_base_path_is_lowercased(tmp_path: Path) -> None:
    # GitHub Pages serves an uppercase-named repo (viva-Mgen) at a lowercased
    # path (…/mgen/), so the baked base-path must be lowercase or every
    # asset 404s and the SPA renders unstyled.
    emit(tmp_path, name="Mgen")
    text = (tmp_path / "scripts" / "publish_dashboard.sh").read_text()
    assert "/mgen/workbench" in text
    assert "/Mgen/workbench" not in text


def test_custom_base_path_and_interactive_url_are_honored(tmp_path: Path) -> None:
    emit(
        tmp_path,
        name="fenics",
        base_path="/custom/path",
        interactive_url="https://github.com/example/example",
    )
    script = (tmp_path / "scripts" / "publish_dashboard.sh").read_text()
    assert "/custom/path" in script
    assert "/fenics/workbench" not in script
    assert "https://github.com/example/example" in script


def test_script_honors_positional_base_path_and_interactive_url(tmp_path: Path) -> None:
    # The CI workflow passes OUT/BASE_PATH/INTERACTIVE_URL as positional args so
    # one script serves subpath AND root (hub) modes: an empty BASE_PATH must omit
    # --base-path entirely (root-served bundle), not bake the per-workspace default.
    emit(tmp_path, name="fenics", interactive_url="https://github.com/example/example")
    text = (tmp_path / "scripts" / "publish_dashboard.sh").read_text()
    # $2/$3 override the baked defaults, and use ${2-...} (no colon) so an
    # explicitly empty arg (hub publish: "serve at root") is NOT clobbered by the
    # baked default — only an UNSET arg falls back.
    assert '${2-' in text and '${2:-' not in text
    assert '${3-' in text
    # --base-path is conditional on a non-empty value, so hub mode (empty $2) omits
    # it and the bundle is served at the root instead of /<repo>/workbench.
    assert '[ -n "$BASE_PATH" ]' in text and "--base-path" in text
    assert '[ -n "$INTERACTIVE_URL" ]' in text


def test_emit_creates_parent_dirs(tmp_path: Path) -> None:
    ws = tmp_path / "nested" / "workspace"
    ws.mkdir(parents=True)
    paths = emit(ws, name="fenics")
    for p in paths:
        assert p.is_file()
