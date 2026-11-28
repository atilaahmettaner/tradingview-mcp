"""stock_prices reads bare US tickers and Yahoo spellings, and one bad ticker no
longer fails the call.

On the hosted server, in the 30 days to 2026-11-28, 17 of the 20 failed
stock_prices calls listed bare US tickers (NVDA, VOO, GLD …) or Yahoo spellings
(0700.HK, ^VIX), and a single one of them made the whole list an
INVALID_PARAMETER. The scanner is a fake that knows a fixed set of tickers; no
network.
"""
import asyncio
from types import SimpleNamespace

import pytest

from tradingview_mcp import server
from tradingview_mcp.core.errors import is_error
from tradingview_mcp.core.services import stock_screener_service as sss

KNOWN = {
    "NASDAQ:NVDA", "NASDAQ:QQQM", "NASDAQ:GOOGL", "NASDAQ:AAPL", "AMEX:VOO",
    "NASDAQ:TSLA", "NASDAQ:SOXX", "NASDAQ:AMZN", "NASDAQ:MSFT", "NYSE:KO",
    "NYSE:LLY", "AMEX:GLD", "HKEX:700", "BIST:THYAO", "KRX:005930",
    "NYSE:BRK.B", "NASDAQ:DUAL", "NYSE:DUAL",
}


@pytest.fixture
def scanner(monkeypatch):
    """A fake tradingview_screener Query; records each request's tickers."""
    requests = []

    class FakeQuery:
        def set_tickers(self, *tickers):
            self.tickers = list(tickers)
            requests.append(self.tickers)
            return self

        def select(self, *columns):
            return self

        def limit(self, n):
            self.n = n
            return self

        def get_scanner_data(self, timeout=None):
            assert self.n == len(self.tickers)
            rows = [
                {"ticker": t, "name": t.split(":")[1], "description": "", "exchange": t.split(":")[0],
                 "open": 1.0, "high": 2.0, "low": 0.5, "close": 100.0, "currency": "USD", "change": 1.5}
                for t in self.tickers if t in KNOWN
            ]
            return len(rows), SimpleNamespace(to_dict=lambda orient: rows)

    monkeypatch.setattr(sss, "Query", FakeQuery)
    monkeypatch.setattr(sss, "_AVAILABLE", True)
    return requests


def test_the_prod_list_of_bare_us_tickers_is_priced_in_one_request(scanner):
    out = sss.fetch_stock_prices("NVDA,QQQM,GOOGL,AAPL,VOO,TSLA,SOXX,AMZN,MSFT,KO,LLY,GLD")
    assert len(scanner) == 1, "bare tickers ride in the same scanner request"
    assert out["returned"] == 12 and out["not_found"] == []
    assert out["resolved"]["VOO"] == "AMEX:VOO"
    assert out["resolved"]["KO"] == "NYSE:KO"
    assert out["resolved"]["NVDA"] == "NASDAQ:NVDA"
    assert [r["ticker"] for r in out["rows"]][:2] == ["NASDAQ:NVDA", "NASDAQ:QQQM"]
    assert "invalid" not in out


def test_yahoo_exchange_suffixes_are_converted(scanner):
    out = sss.fetch_stock_prices("0700.HK, THYAO.IS, 005930.KS")
    assert scanner == [["HKEX:700", "BIST:THYAO", "KRX:005930"]]
    assert out["resolved"] == {"0700.HK": "HKEX:700", "THYAO.IS": "BIST:THYAO", "005930.KS": "KRX:005930"}
    assert out["returned"] == 3


def test_indices_futures_and_fx_are_listed_not_fatal(scanner):
    out = sss.fetch_stock_prices("NVDA,^VIX,GC=F,0700.HK,^HSI")
    assert out["returned"] == 2
    assert [i["ticker"] for i in out["invalid"]] == ["^VIX", "GC=F", "^HSI"]
    assert all("yahoo_price" in i["reason"] for i in out["invalid"])
    assert not is_error(out)


def test_a_call_with_no_readable_ticker_is_still_an_error(scanner):
    with pytest.raises(ValueError) as exc_info:
        sss.fetch_stock_prices("^VIX,^TNX,DX-Y.NYB")
    assert str(exc_info.value).startswith("tickers must be EXCHANGE:SYMBOL")
    assert scanner == []


def test_prefixed_tickers_are_asked_for_unchanged(scanner):
    out = sss.fetch_stock_prices("NASDAQ:NVDA, KRX:005930")
    assert scanner == [["NASDAQ:NVDA", "KRX:005930"]]
    assert "resolved" not in out and out["returned"] == 2


def test_a_bare_ticker_on_no_us_venue_is_not_found(scanner):
    out = sss.fetch_stock_prices("ZZZZ,NVDA")
    assert out["not_found"] == ["ZZZZ"] and out["returned"] == 1


def test_nasdaq_wins_when_a_bare_ticker_is_on_two_venues(scanner):
    assert sss.fetch_stock_prices("DUAL")["resolved"] == {"DUAL": "NASDAQ:DUAL"}


def test_class_shares_keep_their_dot(scanner):
    assert sss.fetch_stock_prices("BRK.B")["resolved"] == {"BRK.B": "NYSE:BRK.B"}


def test_the_same_stock_asked_twice_is_one_row(scanner):
    out = sss.fetch_stock_prices("NVDA, NASDAQ:NVDA, nvda")
    assert out["returned"] == 1 and len(out["rows"]) == 1


def test_bare_ticker_expansion_respects_the_cap(scanner, monkeypatch):
    monkeypatch.setattr(sss, "MAX_PRICE_TICKERS", 5)
    with pytest.raises(ValueError) as exc_info:
        sss.fetch_stock_prices("AAA,BBB")  # 2 bare tickers -> 6 candidates
    assert "US venues" in str(exc_info.value)
    assert scanner == []


def test_the_tool_returns_a_partial_answer_not_an_envelope(scanner):
    out = asyncio.run(server.stock_prices(tickers="NVDA,^VIX"))
    assert not is_error(out)
    assert out["returned"] == 1 and out["invalid"][0]["ticker"] == "^VIX"


def test_the_tool_still_errors_when_nothing_is_readable(scanner):
    out = asyncio.run(server.stock_prices(tickers="^VIX"))
    assert is_error(out) and out["error"]["code"] == "INVALID_PARAMETER"
