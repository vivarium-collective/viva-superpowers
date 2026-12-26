"""Flat -> nested study migration (investigation-centric structure, Phase 1)."""
import subprocess

import yaml

from discovery_engine.migrations.nested import plan_migration, migrate


# A workspace.yaml that explicitly sets layout.studies and carries a comment +
# an em-dash scalar, so the rewrite's format preservation can be asserted.
_WS_YAML = (
    "name: demo\n"
    "# human-authored comment — keep me\n"
    "imports:\n"
    "  foo:\n"
    '    description: "a value — with an em dash"\n'
    "layout:\n"
    "  studies: studies\n"
)


def _init_git(tmp):
    subprocess.run(["git", "init", "-q"], cwd=tmp, check=True)
    subprocess.run(["git", "config", "user.email", "t@t"], cwd=tmp, check=True)
    subprocess.run(["git", "config", "user.name", "t"], cwd=tmp, check=True)


def _flat_ws(tmp, *, with_orphan=True):
    _init_git(tmp)
    (tmp / "workspace.yaml").write_text(_WS_YAML, encoding="utf-8")
    inv = tmp / "investigations" / "inv-a"
    inv.mkdir(parents=True)
    (inv / "investigation.yaml").write_text(
        "name: inv-a\nstudies:\n  - s1\n  - s2\n", encoding="utf-8")
    for s in ("s1", "s2"):
        d = tmp / "studies" / s
        d.mkdir(parents=True)
        (d / "study.yaml").write_text(f"name: {s}\ninvestigation: inv-a\n", encoding="utf-8")
    if with_orphan:
        # an orphan study not owned by any investigation -> stays flat
        d = tmp / "studies" / "orphan"
        d.mkdir(parents=True)
        (d / "study.yaml").write_text("name: orphan\n", encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=tmp, check=True)
    subprocess.run(["git", "commit", "-qm", "init"], cwd=tmp, check=True)
    return tmp


def test_plan_maps_studies_to_owning_investigation(tmp_path):
    ws = _flat_ws(tmp_path)
    plan = plan_migration(ws)
    moves = {m["slug"]: m["dest"] for m in plan["moves"]}
    assert moves["s1"].endswith("investigations/inv-a/studies/s1")
    assert moves["s2"].endswith("investigations/inv-a/studies/s2")
    assert "orphan" in [o["slug"] for o in plan["orphans"]]


def _layout(ws):
    return (yaml.safe_load((ws / "workspace.yaml").read_text()) or {}).get("layout", {})


def test_migrate_moves_and_is_idempotent(tmp_path):
    ws = _flat_ws(tmp_path)
    migrate(ws)
    assert (ws / "investigations" / "inv-a" / "studies" / "s1" / "study.yaml").is_file()
    assert not (ws / "studies" / "s1").exists()
    assert (ws / "studies" / "orphan").exists()  # orphan left in place
    res2 = migrate(ws)  # idempotent
    assert res2["moves"] == []


def test_layout_studies_kept_while_orphan_remains_flat(tmp_path):
    """Issue #310: an orphan is still flat after the move, so layout.studies must
    survive — dropping it falls back to the default studies/ and un-resolves it."""
    ws = _flat_ws(tmp_path, with_orphan=True)
    migrate(ws)
    layout = _layout(ws)
    assert layout.get("studies") == "studies"      # preserved for the still-flat orphan
    assert layout.get("investigations") == "investigations"


def test_layout_studies_dropped_when_no_flat_study_remains(tmp_path):
    """Once every study is nested, the flat key is redundant and is dropped."""
    ws = _flat_ws(tmp_path, with_orphan=False)
    migrate(ws)
    assert not (ws / "studies" / "s1").exists()
    assert not (ws / "studies" / "s2").exists()
    layout = _layout(ws)
    assert "studies" not in layout                 # nothing left under it
    assert layout.get("investigations") == "investigations"


def test_rewrite_preserves_comments_and_scalars(tmp_path):
    """The layout rewrite touches only the changed key — it must not reflow the
    file or re-encode unrelated scalars (the em-dash round-trip noted in #310)."""
    ws = _flat_ws(tmp_path, with_orphan=False)
    migrate(ws)
    text = (ws / "workspace.yaml").read_text(encoding="utf-8")
    assert "# human-authored comment — keep me" in text
    assert '"a value — with an em dash"' in text


def test_migrate_preserves_git_history(tmp_path):
    ws = _flat_ws(tmp_path)
    migrate(ws)
    subprocess.run(["git", "add", "-A"], cwd=ws, check=True)
    subprocess.run(["git", "commit", "-qm", "migrate"], cwd=ws, check=True)
    log = subprocess.run(
        ["git", "log", "--follow", "--oneline",
         "investigations/inv-a/studies/s1/study.yaml"],
        cwd=ws, capture_output=True, text=True).stdout
    assert "init" in log  # history followed across the move


def test_soft_orphan_when_owning_investigation_absent(tmp_path):
    """A study whose back-ref names an investigation with no investigation.yaml
    in this checkout is a soft-orphan (not moved), not a silent mis-move."""
    import subprocess as sp
    sp.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    sp.run(["git", "config", "user.email", "t@t"], cwd=tmp_path, check=True)
    sp.run(["git", "config", "user.name", "t"], cwd=tmp_path, check=True)
    (tmp_path / "workspace.yaml").write_text("name: demo\n", encoding="utf-8")
    inv = tmp_path / "investigations" / "inv-a"; inv.mkdir(parents=True)
    (inv / "investigation.yaml").write_text("name: inv-a\nstudies:\n  - s1\n", encoding="utf-8")
    for slug, owner in [("s1", "inv-a"), ("foreign", "inv-elsewhere")]:
        d = tmp_path / "studies" / slug; d.mkdir(parents=True)
        (d / "study.yaml").write_text(f"name: {slug}\ninvestigation: {owner}\n", encoding="utf-8")
    sp.run(["git", "add", "-A"], cwd=tmp_path, check=True)
    sp.run(["git", "commit", "-qm", "init"], cwd=tmp_path, check=True)
    plan = plan_migration(tmp_path)
    assert [m["slug"] for m in plan["moves"]] == ["s1"]          # only the present-owner study
    orph = {o["slug"]: o for o in plan["orphans"]}
    assert "foreign" in orph
    assert "inv-elsewhere" in orph["foreign"].get("reason", "")  # explains why
