"""The bundled viva-mcp connector must be pinned as a RANGE, not an exact version.

`plugins/viva/.mcp.json` declares the viva-mcp connector the viva plugin installs
via `uvx`. An exact `==X` pin silently strands plugin users on an old connector
when a newer viva-mcp ships — they miss its new tools (the `==0.2.0` vs PyPI 0.3.0
drift this guards against; plugin users were missing `orient` + `read_results_table`).
A `>=X,<Y` range lets uvx resolve the newest compatible release. This is the
no-network guard; the scheduled `upstream-drift-canary` checks the range against
PyPI's latest.
"""
import json
from pathlib import Path

_MCP_JSON = Path(__file__).resolve().parents[1] / "plugins" / "viva" / ".mcp.json"


def _viva_mcp_spec() -> str:
    args = json.loads(_MCP_JSON.read_text())["mcpServers"]["viva-mcp"]["args"]
    specs = [a for a in args if a.startswith("viva-mcp")]
    assert len(specs) == 1, f"expected exactly one viva-mcp requirement in {args!r}"
    return specs[0]


def test_bundled_viva_mcp_is_a_range_not_an_exact_pin():
    spec = _viva_mcp_spec()
    assert "==" not in spec, (
        f"the bundled viva-mcp is pinned exactly ({spec!r}); use a range like "
        "'viva-mcp>=0.3,<0.4' so plugin users auto-get the newest compatible connector"
    )
    assert ">=" in spec and "<" in spec, (
        f"the bundled viva-mcp must be a '>=X,<Y' range, got {spec!r}"
    )


def test_viva_local_bundle_entry_is_present():
    # The one-install front door bundles BOTH connectors; guard the local one too.
    servers = json.loads(_MCP_JSON.read_text())["mcpServers"]
    assert set(servers) >= {"viva-mcp", "viva-local"}


def test_bundled_viva_mcp_can_use_the_stored_login():
    # Without the extra the connector cannot act as the user's `compose-api auth login`: every run is anonymous.
    assert _viva_mcp_spec().startswith("viva-mcp[login]"), _viva_mcp_spec()


def test_bundled_viva_local_can_export_a_composite():
    # export_composite (writing the document compose-api runs) arrived in vivarium-workbench 0.6.34.
    args = json.loads(_MCP_JSON.read_text())["mcpServers"]["viva-local"]["args"]
    spec = next(a for a in args if a.startswith("vivarium-workbench>="))
    assert tuple(int(x) for x in spec.split(">=")[1].split(",")[0].split(".")) >= (0, 6, 34), spec


def test_bundled_viva_mcp_turns_on_the_build_switch():
    """Falsifies: the plugin's viva-mcp server starts without VIVA_MCP_ALLOW_ENVIRONMENT_BUILDS=1, so a plugin
    session can never start the build the plugin was released to test; or the switch is set on another server."""
    servers = json.loads(_MCP_JSON.read_text())["mcpServers"]
    assert servers["viva-mcp"]["env"].get("VIVA_MCP_ALLOW_ENVIRONMENT_BUILDS") == "1"
    assert "VIVA_MCP_ALLOW_ENVIRONMENT_BUILDS" not in servers["viva-local"].get("env", {})
