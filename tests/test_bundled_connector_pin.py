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
import re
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


def test_bundled_viva_mcp_never_allows_a_connector_older_than_the_hardened_one():
    # 0.4.0 is the first viva-mcp with the connector hardening (no silent anonymous runs, downloads confined to
    # the workspace, run results tagged as untrusted data). A range whose floor is older lets uvx keep a plugin
    # user on a connector without it, which is how a stale ceiling kept them off it before.
    floor = re.search(r">=\s*([0-9]+)\.([0-9]+)", _viva_mcp_spec())
    assert floor, f"the bundled viva-mcp range has no '>=X.Y' floor: {_viva_mcp_spec()!r}"
    assert (int(floor.group(1)), int(floor.group(2))) >= (0, 4), (
        f"the bundled viva-mcp floor {floor.group(0)!r} allows a connector older than 0.4.0 (the hardened release)"
    )


def test_viva_local_bundle_entry_is_present():
    # The one-install front door bundles BOTH connectors; guard the local one too.
    servers = json.loads(_MCP_JSON.read_text())["mcpServers"]
    assert set(servers) >= {"viva-mcp", "viva-local"}
