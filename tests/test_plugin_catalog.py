"""Tests for the canonical plugin catalog (viva_superpowers.catalog plugins)."""
from __future__ import annotations

import json

from viva_superpowers.catalog import (
    canonical_plugins,
    load_plugins,
)

# Fields every catalog plugin entry must carry (the schema the workbench,
# the /viva-catalog skill, and viva-docs all read).
_REQUIRED = {"name", "display_name", "description", "repo", "package", "entry_point", "status"}


def test_canonical_plugins_loads_as_package_resource():
    plugins = canonical_plugins()
    assert isinstance(plugins, list) and len(plugins) >= 3
    for p in plugins:
        assert isinstance(p, dict)
        missing = _REQUIRED - set(p)
        assert not missing, f"{p.get('name')} missing fields: {missing}"
        # entry_point is "module.path:Class"
        assert ":" in p["entry_point"]
        # list-shaped fields are lists when present
        for k in ("adds", "requires", "tags"):
            assert isinstance(p.get(k, []), list)


def test_canonical_plugins_has_known_plugins():
    names = {p["name"] for p in canonical_plugins()}
    assert {"knowledge-layer", "viva-wholecell-explorer", "blueprint-studio"} <= names


def test_load_plugins_without_workspace_is_canonical():
    assert load_plugins() == canonical_plugins()
    assert load_plugins(None) == canonical_plugins()


def test_overlay_appends_new_plugin(tmp_path):
    (tmp_path / "scripts" / "_catalog").mkdir(parents=True)
    (tmp_path / "scripts" / "_catalog" / "plugins_overlay.json").write_text(
        json.dumps([{"name": "local-plugin", "description": "local"}])
    )
    names = {p["name"] for p in load_plugins(tmp_path)}
    assert "local-plugin" in names
    assert names >= {p["name"] for p in canonical_plugins()}


def test_overlay_overrides_canonical_plugin_in_place(tmp_path):
    canon = canonical_plugins()
    target = canon[0]["name"]
    (tmp_path / "scripts" / "_catalog").mkdir(parents=True)
    (tmp_path / "scripts" / "_catalog" / "plugins_overlay.json").write_text(
        json.dumps([{"name": target, "description": "OVERRIDDEN"}])
    )
    merged = load_plugins(tmp_path)
    assert len(merged) == len(canon)
    hit = next(p for p in merged if p["name"] == target)
    assert hit["description"] == "OVERRIDDEN"


def test_malformed_overlay_is_ignored(tmp_path):
    (tmp_path / "scripts" / "_catalog").mkdir(parents=True)
    (tmp_path / "scripts" / "_catalog" / "plugins_overlay.json").write_text("{ not json")
    assert load_plugins(tmp_path) == canonical_plugins()
