"""Every ``[project.scripts]`` console-script target must actually resolve.

Guards against the drift in #428: when engine modules moved under subpackages
(``discovery_engine.migrate_nested`` -> ``discovery_engine.migrations.nested``,
``study_evaluator`` -> ``study.evaluator.cli``, ``study_outcomes`` ->
``study.outcomes``, ``study_canonicalize`` -> ``study.canonicalize``), five
installed scripts kept pointing at the old paths and died with
``ModuleNotFoundError`` on invocation. Nothing imported those targets at test
time, so the drift was invisible. This parametrizes over the declared scripts
and imports each ``module:attr``, so a stale target fails loudly here.
"""
from __future__ import annotations

import importlib
import pathlib
import tomllib

import pytest

_PYPROJECT = pathlib.Path(__file__).resolve().parent.parent / "pyproject.toml"


def _console_scripts() -> dict[str, str]:
    data = tomllib.loads(_PYPROJECT.read_text(encoding="utf-8"))
    return dict(data.get("project", {}).get("scripts", {}) or {})


def test_has_console_scripts():
    # Sanity: the table is non-empty, so a parse/section rename can't make the
    # parametrized test below silently pass with zero cases.
    assert _console_scripts(), "no [project.scripts] found in pyproject.toml"


@pytest.mark.parametrize(
    ("name", "target"),
    sorted(_console_scripts().items()),
    ids=lambda v: v if ":" not in str(v) else "",
)
def test_console_script_target_resolves(name: str, target: str):
    """Each ``console-script = "module.path:attr"`` must import and expose attr."""
    assert ":" in target, f"{name}: target {target!r} is not 'module:attr'"
    module_path, _, attr = target.partition(":")
    try:
        module = importlib.import_module(module_path)
    except ModuleNotFoundError as e:  # the #428 failure mode
        pytest.fail(f"{name} = {target!r}: module {module_path!r} not importable ({e})")
    assert hasattr(module, attr), (
        f"{name} = {target!r}: {module_path!r} has no attribute {attr!r}"
    )
