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


def test_wrapped_tool_forwards_keyword_arguments_and_returns_the_result(monkeypatch):
    # FastMCP calls tools with keyword arguments only. backtest_strategy is a
    # sync tool with parameters: the wrapper must pass them on and hand back
    # its result.
    calls = []
    result = {"symbol": "AAPL", "strategy": "rsi", "total_return_pct": 1.5}

    def fake_run_backtest(*args, **kwargs):
        calls.append((args, kwargs))
        return result

    monkeypatch.setattr(server, "run_backtest", fake_run_backtest)
    tool = next(t for t in _tools() if t.name == "backtest_strategy")
    out = asyncio.run(tool.fn(symbol="AAPL", strategy="rsi", period="6mo"))
    assert len(calls) == 1
    args, kwargs = calls[0]
    assert args[:3] == ("AAPL", "rsi", "6mo")
    # The handler passes the rest on by position, with the defaults declared
    # in server.py: initial_capital, commission_pct, slippage_pct, interval,
    # include_trade_log, include_equity_curve.
    assert args[3:] == (10000.0, 0.1, 0.05, "1d", False, False)
    assert kwargs == {}
    assert out == result


def test_offload_preserves_annotations_and_metadata():
    for t in _tools():
        assert t.annotations is not None and t.annotations.title
        assert t.annotations.readOnlyHint is True
        assert t.fn_metadata is not None  # validation schema still from the original signature
