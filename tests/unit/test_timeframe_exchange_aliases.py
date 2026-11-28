""""24h" reads as 1D, and a bare EURONEXT finds its market from the symbol.

On the hosted server, in the 30 days to 2026-11-28, top_gainers got
timeframe="24h" 7 times (INVALID_TIMEFRAME every time) and coin_analysis got
exchange="EURONEXT" for CSG, an Amsterdam listing (INVALID_EXCHANGE). Pure
validator assertions, no network.
"""
import pytest

from tradingview_mcp.core.errors import ScreenerServiceError
from tradingview_mcp.core.services.coinlist import load_symbols
from tradingview_mcp.core.utils.validators import (
    get_market_type,
    is_stock_exchange,
    normalize_tradingview_symbol,
    resolve_screener_for_symbol,
    validate_exchange,
    validate_timeframe,
)


@pytest.mark.parametrize("raw", ["24h", "24H", " 24h "])
def test_24h_reads_as_the_daily_candle(raw):
    assert validate_timeframe(raw, "15m") == "1D"


@pytest.mark.parametrize("raw", ["30m", "2h", "12h", "48h"])
def test_intervals_the_server_does_not_serve_still_fail(raw):
    with pytest.raises(ScreenerServiceError):
        validate_timeframe(raw, "15m")


def test_bare_euronext_is_a_valid_stock_exchange():
    assert validate_exchange("EURONEXT", "KUCOIN") == "euronext"
    assert is_stock_exchange("euronext")
    assert normalize_tradingview_symbol("CSG", "EURONEXT") == "EURONEXT:CSG"


@pytest.mark.parametrize("ticker,market", [
    ("CSG", "netherlands"),  # the prod case: listed in Amsterdam
    ("MC", "france"),        # LVMH, Paris
])
def test_bare_euronext_finds_the_market_from_the_symbol(ticker, market):
    assert resolve_screener_for_symbol(f"EURONEXT:{ticker}", "euronext") == market


def test_bare_euronext_symbol_on_no_list_defaults_to_paris():
    assert resolve_screener_for_symbol("EURONEXT:ZZZNOTLISTED", "euronext") == "france"


def test_a_named_euronext_venue_still_decides():
    assert resolve_screener_for_symbol("EURONEXT:CSG", "epa") == "france"
    assert resolve_screener_for_symbol("EURONEXT:MC", "ams") == "netherlands"


def test_a_non_euronext_venue_also_finds_the_market():
    # Was always Paris, so an Amsterdam listing failed before falling back.
    assert resolve_screener_for_symbol("EURONEXT:CSG", "kucoin") == "netherlands"
    assert resolve_screener_for_symbol("EURONEXT:MC", "kucoin") == "france"


def test_bare_euronext_scans_read_the_paris_list():
    assert load_symbols("euronext") == load_symbols("epa")
    assert get_market_type("euronext") == "france"
