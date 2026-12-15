"""The native-engine packaging check: a compiled, wheel-less engine must be an opt-in
[engine] extra + lazily imported, never a base dependency."""
from pathlib import Path
from viva_superpowers.package_audit import (
    _native_engine_findings,
    read_engine_manifest,
    SDIST_ONLY_ENGINES,
)


def _pkg(tmp_path: Path, name: str, body: str) -> list[Path]:
    d = tmp_path / name
    d.mkdir()
    (d / "__init__.py").write_text("")
    (d / "processes.py").write_text(body)
    return [d]


def test_flags_native_engine_in_base_deps(tmp_path):
    dirs = _pkg(tmp_path, "viva_mem3dg", "def build(self):\n    import pymem3dg\n")
    found = _native_engine_findings(dirs, base_dep_names={"numpy", "pymem3dg"},
                                    dep_names={"numpy", "pymem3dg"})
    assert ("pymem3dg", "base-dep", None) in found


def test_flags_module_level_import(tmp_path):
    # top-level (column 0) import is eager — the anti-pattern
    dirs = _pkg(tmp_path, "viva_mem3dg", "import pymem3dg\n\ndef build(self): ...\n")
    found = _native_engine_findings(dirs, base_dep_names=set(), dep_names={"pymem3dg"})
    assert ("pymem3dg", "eager-import", "processes.py") in found


def test_lazy_import_in_method_is_not_flagged(tmp_path):
    # indented import inside a method is lazy — compliant
    dirs = _pkg(tmp_path, "viva_mem3dg",
                "class P:\n    def update(self, x):\n        import pymem3dg\n        return pymem3dg.run(x)\n")
    found = _native_engine_findings(dirs, base_dep_names=set(), dep_names={"pymem3dg"})
    assert ("pymem3dg", "ok", None) in found
    assert not any(k == "eager-import" for _, k, _ in found)


def test_from_import_at_module_level_is_eager(tmp_path):
    dirs = _pkg(tmp_path, "viva_mem3dg", "from pymem3dg import System\n")
    found = _native_engine_findings(dirs, base_dep_names=set(), dep_names={"pymem3dg"})
    assert ("pymem3dg", "eager-import", "processes.py") in found


def test_compliant_extra_only_is_ok(tmp_path):
    # engine declared as an extra (in dep_names), imported lazily → PASS shape
    dirs = _pkg(tmp_path, "viva_mem3dg",
                "def build(self):\n    import pymem3dg\n    return pymem3dg\n")
    found = _native_engine_findings(dirs, base_dep_names={"numpy"}, dep_names={"numpy", "pymem3dg"})
    assert found == [("pymem3dg", "ok", None)]


def test_unrelated_package_is_silent(tmp_path):
    # a package that references no native engine yields nothing
    dirs = _pkg(tmp_path, "viva_cobra", "import cobra\nimport numpy\n")
    assert _native_engine_findings(dirs, base_dep_names={"cobra", "numpy"},
                                   dep_names={"cobra", "numpy"}) == []


def test_pymem3dg_is_tracked():
    assert "pymem3dg" in SDIST_ONLY_ENGINES


def test_read_engine_manifest_present():
    pyproject = {
        "tool": {"viva": {"engine": {
            "extra": "engine",
            "system_apt": ["libnetcdf-dev", "libnetcdf-c++4-dev"],
        }}}
    }
    m = read_engine_manifest(pyproject)
    assert m is not None
    assert m["extra"] == "engine"
    assert m["system_apt"] == ["libnetcdf-dev", "libnetcdf-c++4-dev"]


def test_read_engine_manifest_absent():
    assert read_engine_manifest({"tool": {"viva": {"kind": "simulator"}}}) is None
    assert read_engine_manifest({}) is None
    # a non-table value is not a manifest
    assert read_engine_manifest({"tool": {"viva": {"engine": "yes"}}}) is None
