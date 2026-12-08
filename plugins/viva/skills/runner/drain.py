"""Reduce one viva-local run result into a runner-page result document.

The live runner page (from ``vwb publish-runner``) keeps a queue in its artifact
database::

    requests/<id> = {composite, short, params, steps, status: "queued", requested_at}

A connected Claude session drains that queue: it reads the queued requests with the
``mcp__claude-artifacts__db_*`` tools, marks each ``running``, runs it through one of
the workspace's MCP connectors, and writes the result back with this module's
:func:`build_result_document`. The database reads/writes are the agent's job (the
artifact tools); the run and the series->summary reduction are the code here.

**Which connector.** The run target is any ``mcpServers`` entry in the workspace's
``.mcp.json``, chosen by name and defaulting to ``viva-local``:

* ``viva-local`` (default) — the offline connector. Runs a *named workspace composite*
  with parameter overrides; this is what ``vivarium_workbench.lib.mcp_client.run_sync``
  drives (``run_simulation(composite_id=…, steps=…, params=…, wait=True)``).
* ``viva-mcp`` — the hosted connector fronting compose-api. Honest caveat: its
  ``run_simulation`` takes a composite *document path*, not a named workspace composite,
  and authenticated runs need ``COMPOSE_API_TOKEN`` (else anonymous/public). So a
  named-composite request is **not** a drop-in match for the hosted tool signature —
  see the skill's "Hosted vs local" note.

:func:`connector_config` reads the chosen ``.mcp.json`` entry and builds the config
shape ``mcp_client`` already accepts as a ``Connector`` (``_client_target`` passes a
ready-made config straight through), so the run reuses ``mcp_client.run_sync`` without
forking it.

:func:`build_result_document` is **pure** — it imports nothing from the workbench and
does no IO, so it is unit-testable with a synthetic run result. The optional CLI at
the bottom is the one place that touches the real connector (lazy import), so the pure
reducer stays importable even when the ``mcp`` extra is absent.

    python -I drain.py WORKSPACE '{"composite": "lotka-volterra", "steps": 20, "params": {"alpha": 1.3}}'
    python -I drain.py WORKSPACE '<request-json>' --connector viva-mcp

Honesty: every number in the document comes from the run result passed in. Nothing is
synthesized, extrapolated, or filled in when a run fails.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

DEFAULT_CONNECTOR = "viva-local"

MAX_POINTS = 101  # keep each document small; the artifact DB caps document size


def connector_config(workspace: str | Path, name: str = DEFAULT_CONNECTOR) -> dict[str, Any]:
    """The fastmcp ``Client`` config that launches a named ``.mcp.json`` connector.

    This generalizes ``mcp_client.connector_config`` (hardcoded to ``viva-local``) so
    the drain loop can target any ``mcpServers`` entry — e.g. the hosted ``viva-mcp``
    connector — without forking the client. The returned shape is exactly what
    ``mcp_client._client_target`` passes through as a ready-made ``Connector``, so the
    run still goes through ``mcp_client.run_sync(config, …)``.

    The full process environment is passed through (so proxies, CA bundles and PATH
    survive into the spawned server), with the entry's own ``env`` layered on top —
    that is how a hosted connector's ``COMPOSE_API_TOKEN`` in ``.mcp.json`` reaches the
    server. Raises ``KeyError`` with the available names if ``name`` is not present.
    """
    ws = Path(workspace).expanduser().resolve()
    servers = json.loads((ws / ".mcp.json").read_text()).get("mcpServers") or {}
    if name not in servers:
        raise KeyError(
            f"connector {name!r} not in {ws / '.mcp.json'}; "
            f"available: {sorted(servers)}"
        )
    entry = servers[name]
    env = {**os.environ, **(entry.get("env") or {})}
    return {"mcpServers": {name: {
        "command": entry["command"], "args": entry.get("args") or [],
        "cwd": str(ws), "env": env}}}


def downsample_indices(n: int, max_points: int = MAX_POINTS) -> list[int]:
    """Indices into a length-``n`` sequence, thinned to at most ``max_points`` and
    always keeping the first and last point."""
    if n <= 0:
        return []
    if n <= max_points:
        return list(range(n))
    step = max(1, -(-n // max_points))  # ceil(n / max_points)
    idx = list(range(0, n, step))
    if idx[-1] != n - 1:
        idx.append(n - 1)
    return idx


def _round(x: Any, ndigits: int = 6) -> Any:
    return round(x, ndigits) if isinstance(x, float) else x


def _is_numeric(series: list) -> bool:
    return all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in series)


def _summarize(series: list, time: list) -> dict[str, Any]:
    """{max, t_at_max, min, last} for one observable. ``t_at_max`` is the time at the
    argmax when time aligns with the series, else the argmax index."""
    mx, mn = max(series), min(series)
    i_max = series.index(mx)
    t_at_max = time[i_max] if i_max < len(time) else i_max
    return {"max": _round(mx), "t_at_max": _round(t_at_max),
            "min": _round(mn), "last": _round(series[-1])}


def build_result_document(run_out: dict, *, max_points: int = MAX_POINTS) -> dict:
    """Turn a viva-local run result into the runner page's result document.

    ``run_out`` is what ``vivarium_workbench.lib.mcp_client.run_sync`` returns:
    ``{run_id, status, time: [...], series: {observable: [...]}}``.

    On a completed run returns a *done* document::

        {status: "done", run_id, source: "viva-local",
         result: {time: [...], series: {observable: [...]}},   # <= max_points per series
         summary: {observable: {max, t_at_max, min, last}}}     # one entry per observable

    Otherwise returns a *failed* document ``{status: "failed", error, [run_id]}`` so the
    caller never leaves a request stuck on ``running``. Pure: no IO, no connector.
    """
    status = run_out.get("status")
    run_id = run_out.get("run_id")
    if status != "completed":
        doc: dict[str, Any] = {
            "status": "failed",
            "error": str(run_out.get("error") or f"run {status}")[:300],
        }
        if run_id:
            doc["run_id"] = run_id
        return doc

    time = list(run_out.get("time") or [])
    idx = downsample_indices(len(time), max_points)
    result_time = [_round(time[i]) for i in idx]

    result_series: dict[str, list] = {}
    summary: dict[str, dict] = {}
    for name, raw in (run_out.get("series") or {}).items():
        if name == "global_time":
            continue
        series = list(raw or [])
        if not series or not _is_numeric(series):
            continue
        sidx = idx if len(series) == len(time) else downsample_indices(len(series), max_points)
        result_series[name] = [_round(series[i]) for i in sidx]
        summary[name] = _summarize(series, time)

    return {
        "status": "done",
        "run_id": run_id,
        "source": "viva-local",
        "result": {"time": result_time, "series": result_series},
        "summary": summary,
    }


if __name__ == "__main__":  # the one impure path: run via a real MCP connector
    import argparse

    parser = argparse.ArgumentParser(description="Run one request through a workspace MCP connector.")
    parser.add_argument("workspace", help="workspace directory (holds .mcp.json)")
    parser.add_argument("request", help="request JSON: {composite, steps, params}")
    parser.add_argument(
        "--connector", default=DEFAULT_CONNECTOR,
        help=f"which .mcp.json mcpServers entry to drive (default: {DEFAULT_CONNECTOR})",
    )
    ns = parser.parse_args()

    ws = Path(ns.workspace).expanduser().resolve()
    req = json.loads(ns.request)
    try:
        from vivarium_workbench.lib import mcp_client

        # Reuse mcp_client's run loop, but select the connector here: build the config
        # for the named .mcp.json entry (mcp_client.connector_config only knows
        # viva-local) and pass it straight through as a ready-made Connector.
        connector = connector_config(ws, ns.connector)
        out = mcp_client.run_sync(
            connector, req["composite"], steps=int(req.get("steps", 20)),
            params=req.get("params") or {},
        )
        doc = build_result_document(out)
        if doc.get("status") == "done":  # label the real source honestly
            doc["source"] = ns.connector
    except Exception as exc:  # report; never leave a request stuck on "running"
        doc = {"status": "failed", "error": str(exc)[:300]}
    print(json.dumps(doc, separators=(",", ":")))
