"""Unit tests for the viva:runner drain helper's series->summary reduction.

The helper lives in the skill directory (shipped with the skill), not the Python
package, so it is loaded by path. It must stay pure (no workbench/MCP import at
module import time) for these tests to run without the `mcp` extra.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
DRAIN = REPO / "plugins" / "viva" / "skills" / "runner" / "drain.py"


def _load():
    spec = importlib.util.spec_from_file_location("runner_drain", DRAIN)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


drain = _load()


def test_downsample_keeps_first_and_last_and_caps():
    idx = drain.downsample_indices(1000, max_points=101)
    assert len(idx) <= 101
    assert idx[0] == 0
    assert idx[-1] == 999


def test_downsample_short_series_untouched():
    assert drain.downsample_indices(5, max_points=101) == [0, 1, 2, 3, 4]
    assert drain.downsample_indices(0) == []


def test_build_result_document_done():
    # Synthetic run result in the shape mcp_client.run_sync returns.
    time = [float(i) for i in range(500)]
    prey = [float(i % 10) for i in range(500)]       # max 9 first at index 9 -> t=9.0
    predator = [float(100 - i) for i in range(500)]  # max 100 at index 0 -> t=0.0, last=-399
    run_out = {
        "run_id": "run-123",
        "status": "completed",
        "time": time,
        "series": {"stores.prey": prey, "stores.predator": predator, "global_time": time},
    }

    doc = drain.build_result_document(run_out, max_points=101)

    assert doc["status"] == "done"
    assert doc["run_id"] == "run-123"
    assert doc["source"] == "viva-local"

    # result.series is keyed by observable; global_time is dropped.
    series = doc["result"]["series"]
    assert set(series) == {"stores.prey", "stores.predator"}
    # downsample <= 101 points, first + last preserved.
    for name, s in series.items():
        assert len(s) <= 101
    assert doc["result"]["time"][0] == 0.0
    assert doc["result"]["time"][-1] == 499.0
    assert series["stores.prey"][-1] == prey[-1]
    assert series["stores.predator"][0] == predator[0]

    # summary: one entry per observable with max / t_at_max / min / last.
    summ = doc["summary"]
    assert set(summ) == {"stores.prey", "stores.predator"}
    assert summ["stores.prey"] == {"max": 9.0, "t_at_max": 9.0, "min": 0.0, "last": 9.0}
    assert summ["stores.predator"]["max"] == 100.0
    assert summ["stores.predator"]["t_at_max"] == 0.0
    assert summ["stores.predator"]["min"] == -399.0
    assert summ["stores.predator"]["last"] == -399.0


def test_non_numeric_series_skipped():
    run_out = {
        "run_id": "r",
        "status": "completed",
        "time": [0.0, 1.0, 2.0],
        "series": {"x": [1.0, 2.0, 3.0], "label": ["a", "b", "c"]},
    }
    doc = drain.build_result_document(run_out)
    assert set(doc["result"]["series"]) == {"x"}
    assert set(doc["summary"]) == {"x"}


@pytest.mark.parametrize("status", ["failed", "cancelled", "orphaned"])
def test_failed_run_yields_failure_document(status):
    doc = drain.build_result_document({"run_id": "r9", "status": status})
    assert doc["status"] == "failed"
    assert doc["run_id"] == "r9"
    assert "error" in doc and doc["error"]
    assert "result" not in doc and "summary" not in doc


def test_explicit_error_message_preserved():
    doc = drain.build_result_document(
        {"status": "failed", "error": "connector unreachable"}
    )
    assert doc["status"] == "failed"
    assert doc["error"] == "connector unreachable"
    assert "run_id" not in doc


# --- connector selection (no live MCP call; the SELECTION logic only) --------- #

def _workspace_with_mcp(tmp_path) -> Path:
    """A fake workspace whose .mcp.json has both a local and a hosted entry."""
    (tmp_path / ".mcp.json").write_text(json.dumps({"mcpServers": {
        "viva-local": {"command": "vwb", "args": ["mcp", "--workspace", "."]},
        "viva-mcp": {
            "command": "viva-mcp",
            "args": ["serve"],
            "env": {"COMPOSE_API_TOKEN": "tok-123"},
        },
    }}))
    return tmp_path


def test_connector_default_is_viva_local(tmp_path):
    cfg = drain.connector_config(_workspace_with_mcp(tmp_path))
    assert set(cfg["mcpServers"]) == {"viva-local"}
    entry = cfg["mcpServers"]["viva-local"]
    assert entry["command"] == "vwb"
    assert entry["args"] == ["mcp", "--workspace", "."]
    assert entry["cwd"] == str(tmp_path.resolve())


def test_connector_selects_named_hosted_entry(tmp_path):
    cfg = drain.connector_config(_workspace_with_mcp(tmp_path), "viva-mcp")
    assert set(cfg["mcpServers"]) == {"viva-mcp"}
    entry = cfg["mcpServers"]["viva-mcp"]
    assert entry["command"] == "viva-mcp"
    assert entry["args"] == ["serve"]
    # The entry's own env (the hosted token) is layered on top of os.environ.
    assert entry["env"]["COMPOSE_API_TOKEN"] == "tok-123"
    assert "PATH" in entry["env"]  # process environment still passes through


def test_connector_unknown_name_raises_with_choices(tmp_path):
    with pytest.raises(KeyError) as exc:
        drain.connector_config(_workspace_with_mcp(tmp_path), "nope")
    msg = str(exc.value)
    assert "viva-local" in msg and "viva-mcp" in msg
