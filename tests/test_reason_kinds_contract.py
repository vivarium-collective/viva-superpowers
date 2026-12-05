"""Contract-drift guard: the /reason skill's generation-kind table must stay
equal to the discovery engine's generation contract.

The `/reason` skill (`skills/reason/SKILL.md`) is the generation seam — it documents,
for each generative act it fills, the engine `produces` contract the artifact must
satisfy, plus the `GenerationRequest` / `GenerationResult` field shapes. Nothing but
this test keeps that documentation equal to the engine; if the engine renames a
`produces` token, adds a filler-owned kind, or renames a dataclass field, the skill
would silently document the stale shape and a filler would emit the wrong artifact.

This test parses the skill's `produces` table + its documented request/result field
lists and asserts them against the engine constants in
`discovery_engine.phases.generation` / `generation_emit`. It fails loudly (naming the
drift) rather than weakening, so the fix is to update the skill table, not the test.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

from discovery_engine.phases import generation as _gen
from discovery_engine.phases import generation_emit as _emit

_SKILL = Path(__file__).resolve().parents[1] / "plugins" / "viva" / "skills" / "reason" / "SKILL.md"


@pytest.fixture
def skill_text() -> str:
    return _SKILL.read_text(encoding="utf-8")


def _filler_kinds() -> set[str]:
    """The engine KINDS the /reason filler owns = all KINDS minus the kinds the
    engine authors with its OWN skills (derived from `_KIND_TO_SKILL`: a kind whose
    skill slug equals the kind name is engine-native — currently hypothesize/critique)."""
    engine_native = {k for k, v in _gen._KIND_TO_SKILL.items() if v == k}
    return set(_gen.KINDS) - engine_native


def _parse_produces_table(text: str) -> dict[str, str]:
    """Rows of the generate-mode table whose first two cells are backticked:
    `| `<kind>` | `<produces>` | ...` -> {kind: produces}."""
    rows: dict[str, str] = {}
    row_re = re.compile(r"^\|\s*`([a-z_]+)`\s*\|\s*`([^`]+)`\s*\|")
    for line in text.splitlines():
        m = row_re.match(line)
        if m:
            rows[m.group(1)] = m.group(2)
    return rows


def _parse_field_list(text: str, dataclass_name: str, intro: str) -> list[str]:
    """Pull the flat `{ a, b, c }` field list documented right after `intro`."""
    m = re.search(re.escape(intro) + r"\s*`\{([^}]*)\}`", text, re.DOTALL)
    assert m, f"{dataclass_name} field list not found after {intro!r} in the skill"
    return [f.strip() for f in m.group(1).split(",") if f.strip()]


def test_skill_file_exists():
    assert _SKILL.is_file(), "skills/reason/SKILL.md must exist"


def test_produces_table_covers_exactly_the_filler_kinds(skill_text):
    """The documented kinds == the engine's filler-owned KINDS. Catches a new
    filler kind the skill forgot, or a stale kind the engine dropped."""
    documented = set(_parse_produces_table(skill_text))
    expected = _filler_kinds()
    assert documented == expected, (
        "reason skill produces-table kinds drifted from the engine's filler-owned "
        f"KINDS.\n  documented: {sorted(documented)}\n  engine:     {sorted(expected)}\n"
        f"  missing from skill: {sorted(expected - documented)}\n"
        f"  stale in skill:     {sorted(documented - expected)}"
    )


def test_each_documented_produces_matches_engine(skill_text):
    """Every `produces` string in the skill table == engine `_PRODUCES[kind]`."""
    table = _parse_produces_table(skill_text)
    for kind, produces in sorted(table.items()):
        assert kind in _emit._PRODUCES, f"{kind!r} is not an engine KIND"
        assert produces == _emit._PRODUCES[kind], (
            f"produces drift for {kind!r}: skill documents {produces!r}, "
            f"engine _PRODUCES says {_emit._PRODUCES[kind]!r}"
        )


def test_documented_kinds_are_engine_kinds(skill_text):
    """No documented kind is unknown to the engine KINDS tuple."""
    for kind in _parse_produces_table(skill_text):
        assert kind in _gen.KINDS, f"skill documents kind {kind!r} not in engine KINDS"


def test_request_field_list_matches_dataclass(skill_text):
    """Every field the skill documents for a GenerationRequest is a real dataclass
    field, and the load-bearing ones are present."""
    documented = _parse_field_list(skill_text, "GenerationRequest",
                                   "one `GenerationRequest`:")
    actual = {f.name for f in __import__("dataclasses").fields(_gen.GenerationRequest)}
    stale = [f for f in documented if f not in actual]
    assert not stale, (
        f"reason skill documents GenerationRequest field(s) {stale} not on the "
        f"dataclass {sorted(actual)}"
    )
    for required in ("kind", "target", "produces"):
        assert required in documented, f"GenerationRequest field {required!r} undocumented"


def test_result_field_list_matches_dataclass(skill_text):
    """Every field the skill documents for a GenerationResult is a real dataclass
    field, and the load-bearing ones are present."""
    documented = _parse_field_list(skill_text, "GenerationResult",
                                   "`GenerationResult` fields are")
    actual = {f.name for f in __import__("dataclasses").fields(_gen.GenerationResult)}
    stale = [f for f in documented if f not in actual]
    assert not stale, (
        f"reason skill documents GenerationResult field(s) {stale} not on the "
        f"dataclass {sorted(actual)}"
    )
    for required in ("request_id", "artifact"):
        assert required in documented, f"GenerationResult field {required!r} undocumented"
