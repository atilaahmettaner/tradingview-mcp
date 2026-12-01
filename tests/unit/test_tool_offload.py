"""Every tool must be non-blocking (issue #77).

mcp 1.12.x runs sync tool functions bare on the event loop, so any sync tool
stalls every concurrent session for its full duration. server.py wraps every
still-sync tool in asyncio.to_thread at import time; these tests pin that
blanket guarantee so a future tool can't silently reintroduce a blocker.
"""
import asyncio
import inspect

from tradingview_mcp import server
from tradingview_mcp.server import mcp


def _tools():
    return mcp._tool_manager.list_tools()


def test_every_tool_is_async_after_offload():
    still_sync = [t.name for t in _tools() if not t.is_async or not inspect.iscoroutinefunction(t.fn)]
    assert still_sync == [], f"tools still blocking the event loop: {still_sync}"
    assert server._OFFLOADED_TOOL_COUNT >= 10  # the sync tools at import time


def test_wrapped_tool_still_returns_the_original_result(monkeypatch):
    # market_snapshot is a sync tool: the wrapper must hand back its result.
    snapshot = {"indices": [{"symbol": "X", "price": 1.0}]}
    monkeypatch.setattr(server, "get_market_snapshot", lambda: snapshot)
    tool = next(t for t in _tools() if t.name == "market_snapshot")
    out = asyncio.run(tool.fn())
    assert out == snapshot


def test_offload_preserves_annotations_and_metadata():
    for t in _tools():
        assert t.annotations is not None and t.annotations.title
        assert t.annotations.readOnlyHint is True
        assert t.fn_metadata is not None  # validation schema still from the original signature
