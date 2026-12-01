"""Tests for the async tool handlers.

Verifies:
- The async tool handlers are ``async def`` (so FastMCP awaits them
  cooperatively instead of blocking the event loop).
- ``asyncio.gather`` over many parallel handler calls actually overlaps —
  total time is bounded by the slowest single call, not their sum.
- True-async (``yahoo_price`` / ``stock_extended_hours``) and
  threadpool-async (``financial_news``) both unblock the event loop.

The tests stub every upstream call so they never hit the network.
"""
from __future__ import annotations

import asyncio
import inspect
import time
from unittest import mock

import pytest

from tradingview_mcp import server


# Any regression that flips one of these back to a bare ``def`` should fail
# this immediately.
ASYNC_HANDLERS = [
    "financial_news",
    "yahoo_price",
    "stock_extended_hours",
]


# ---------------------------------------------------------------------------
# Signatures
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("name", ASYNC_HANDLERS)
def test_handler_is_async(name: str) -> None:
    fn = getattr(server, name)
    assert inspect.iscoroutinefunction(fn), (
        f"{name} must be `async def` so FastMCP awaits it cooperatively; "
        f"reverting to sync def would block the event loop for the full "
        f"call duration and stall every concurrent tool call."
    )


# ---------------------------------------------------------------------------
# yahoo_price — true async via httpx
# ---------------------------------------------------------------------------


async def test_yahoo_price_returns_formatted_quote(monkeypatch):
    """End-to-end shape check using a stubbed httpx response."""
    async def fake_get_price(symbol: str) -> dict:
        return {
            "symbol": symbol,
            "price": 100.0,
            "previous_close": 95.0,
            "change": 5.0,
            "change_pct": 5.26,
            "currency": "USD",
            "exchange": "NMS",
            "market_state": "REGULAR",
            "52w_high": 120.0,
            "52w_low": 80.0,
            "source": "Yahoo Finance",
            "timestamp": "2026-05-27T00:00:00Z",
        }

    monkeypatch.setattr(server, "get_price_async", fake_get_price)

    result = await server.yahoo_price("AAPL")
    assert result["symbol"] == "AAPL"
    assert result["price"] == 100.0
    assert result["source"] == "Yahoo Finance"


async def test_yahoo_price_propagates_errors_as_envelope(monkeypatch):
    async def fake_get_price(symbol: str) -> dict:
        return {"symbol": symbol, "error": "boom", "source": "Yahoo Finance"}

    monkeypatch.setattr(server, "get_price_async", fake_get_price)

    result = await server.yahoo_price("AAPL")
    assert result["error"] == "boom"


# ---------------------------------------------------------------------------
# Parallelism — the actual win we're shipping
# ---------------------------------------------------------------------------


async def test_yahoo_price_runs_in_parallel(monkeypatch):
    """20 concurrent yahoo_price calls should finish in roughly the time of
    one call, not 20x. This proves the event loop isn't being blocked.

    Uses a stubbed ``get_price_async`` that sleeps 100ms per call. If the
    handler were sync (or if we wrapped a sync call without to_thread), the
    total wall-clock would be ~2s. Async gives ~100-200ms.
    """
    async def slow_price(symbol: str) -> dict:
        await asyncio.sleep(0.1)
        return {"symbol": symbol, "price": 1.0}

    monkeypatch.setattr(server, "get_price_async", slow_price)

    start = time.perf_counter()
    results = await asyncio.gather(*(server.yahoo_price(f"S{i}") for i in range(20)))
    elapsed = time.perf_counter() - start

    assert len(results) == 20
    # Generous bound — 1 second is still 20x faster than serialized 2s,
    # and gives CI loaded machines plenty of slack.
    assert elapsed < 1.0, (
        f"20 parallel yahoo_price calls took {elapsed:.2f}s; expected ~0.1s "
        f"if the event loop is truly free. Either the handler is no longer "
        f"async or the underlying call is blocking."
    )


async def test_financial_news_offloads_feedparser(monkeypatch):
    """feedparser.parse() is sync. The handler must offload it so the loop
    stays free."""
    calls = {"n": 0}

    def fake_summary(symbol, category, limit):
        time.sleep(0.2)
        calls["n"] += 1
        return {"symbol": symbol, "category": category, "count": 0,
                "feedparser_available": True, "items": [], "timestamp": "x"}

    monkeypatch.setattr(server, "fetch_news_summary", fake_summary)

    start = time.perf_counter()
    results = await asyncio.gather(
        server.financial_news(symbol="AAPL", category="stocks", limit=10),
        server.financial_news(symbol="MSFT", category="stocks", limit=10),
        server.financial_news(symbol="GOOG", category="stocks", limit=10),
    )
    elapsed = time.perf_counter() - start

    assert len(results) == 3
    assert calls["n"] == 3
    # 3 parallel × 200ms sleep should finish near 200ms, not 600ms.
    assert elapsed < 0.42, (
        f"3 parallel financial_news calls took {elapsed:.2f}s; expected ~0.2s. "
        f"feedparser must be offloaded via asyncio.to_thread."
    )


# ---------------------------------------------------------------------------
# yahoo_finance_service unit tests
# ---------------------------------------------------------------------------


async def test_get_price_async_uses_format_helper(monkeypatch):
    """The async fetch path must produce the same dict shape as the sync
    path — same _format_quote helper feeds both."""
    from tradingview_mcp.core.services import yahoo_finance_service as yf

    sample_chart = {
        "meta": {
            "regularMarketPrice": 200.0,
            "previousClose": 195.0,
            "currency": "USD",
            "exchangeName": "NMS",
            "marketState": "REGULAR",
            "fiftyTwoWeekHigh": 250.0,
            "fiftyTwoWeekLow": 100.0,
        },
        "indicators": {"quote": [{"close": [195.0, 200.0]}]},
    }

    class _FakeResp:
        def raise_for_status(self):  # pragma: no cover - trivial
            return None

        def json(self):
            return {"chart": {"result": [sample_chart]}}

    class _FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def get(self, url):
            return _FakeResp()

    monkeypatch.setattr(yf.httpx, "AsyncClient", _FakeClient)

    result = await yf.get_price_async("aapl")
    assert result["symbol"] == "AAPL"
    assert result["price"] == 200.0
    assert result["previous_close"] == 195.0
    assert result["change_pct"] == pytest.approx(2.56, rel=0.01)
    assert "timestamp" in result


async def test_get_extended_hours_price_async(monkeypatch):
    from tradingview_mcp.core.services import extended_hours_service as eh

    sample_data = {
        "chart": {
            "result": [{
                "meta": {
                    "regularMarketPrice": 150.0,
                    "previousClose": 148.0,
                    "currency": "USD",
                    "exchangeName": "NMS",
                    "marketState": "POST",
                    "currentTradingPeriod": {
                        "regular": {"start": 1716800000, "end": 1716823400},
                    },
                    "regularMarketTime": 1716823400,
                },
                "timestamp": [1716780000, 1716810000, 1716830000],
                "indicators": {"quote": [{"close": [149.0, 150.0, 151.5]}]},
            }]
        }
    }

    class _FakeResp:
        def raise_for_status(self):  # pragma: no cover - trivial
            return None

        def json(self):
            return sample_data

    class _FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def get(self, url):
            return _FakeResp()

    monkeypatch.setattr(eh.httpx, "AsyncClient", _FakeClient)

    result = await eh.get_extended_hours_price_async("AAPL")
    assert result["symbol"] == "AAPL"
    assert result["pre_market"] is not None
    assert result["post_market"] is not None
    assert result["regular"]["price"] == 150.0
