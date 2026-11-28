"""
Stock Screener Service — share-type (common/preferred) stock screening and
direct multi-symbol price lookups via tradingview_screener.

The discriminator mirrors TradingView's own symbol-search filter and was
verified against the live scanner (2026-07-13, tradingview-screener==3.0.0,
the version pinned in pyproject.toml): a "Common stock" / "Preferred stock"
row in the UI corresponds to ``col('type') == 'stock'`` plus
``col('typespecs').has(['common'])`` / ``(['preferred'])``. Measured then:
market 'america' returned 10,974 common / 676 preferred rows; 'korea' 2,637
common (KRX, prices in KRW).

IMPORTANT: do NOT add an ``is_primary`` filter to the preferred query —
preferred shares are almost never the primary listing, so the scan silently
returns 0 rows (america preferred: 676 without the filter, 0 with it). See
also futures_service._futures_query() for why bumping tradingview-screener
past 3.0.0 would inject exactly that kind of preset by default.
"""
from __future__ import annotations

import re
from typing import Any

try:
    from tradingview_screener import Query, col
    _AVAILABLE = True
except ImportError:
    _AVAILABLE = False

STOCK_TYPES = ("common", "preferred")

# Not exhaustive — any market name tradingview_screener accepts works. This
# list only feeds error messages so a caller who typos a country sees
# known-good options instead of a bare upstream error.
EXAMPLE_MARKETS = (
    "america", "korea", "germany", "brazil", "japan", "uk",
    "india", "turkey", "canada", "australia", "france", "hongkong",
)

_SCREEN_COLUMNS = (
    "name", "description", "exchange", "open", "high", "low", "close",
    "currency", "change", "dividends_yield_current", "market_cap_basic",
)

_PRICE_COLUMNS = (
    "name", "description", "exchange", "open", "high", "low", "close",
    "currency", "change",
)

MAX_SCREEN_LIMIT = 2000
MAX_PRICE_TICKERS = 2000

# sort_by -> scanner column. Every entry must also be in _SCREEN_COLUMNS.
# Field-tested motivation: without a server-side sort, "top dividend payers"
# can only be computed inside the market-cap-ranked window the caller pulled —
# the real leaders in the long tail stay invisible.
SORT_FIELDS = {
    "market_cap": "market_cap_basic",
    "dividend_yield": "dividends_yield_current",
    "change": "change",
    "price": "close",
}


def _clean(value: Any) -> Any:
    """NaN -> None so rows serialize to JSON cleanly."""
    try:
        if value != value:  # noqa: PLR0124 — NaN is the only x != x
            return None
    except Exception:
        pass
    return value


def _require_available() -> None:
    if not _AVAILABLE:
        raise RuntimeError("tradingview_screener not installed")


def screen_stocks(
    country: str = "america",
    stock_type: str = "common",
    limit: int = 50,
    exclude_otc: bool = True,
    compact: bool = False,
    sort_by: str = "market_cap",
) -> dict[str, Any]:
    """Screen stocks of one share type for a country market.

    Returns an envelope: total_matches is the market-wide count, rows are the
    top-N by sort_by (market_cap | dividend_yield | change | price — always
    descending, server-side, so the ranking covers the WHOLE market, not just
    the window the caller happened to pull).

    exclude_otc (default True): TradingView's 'america' market means "trades
    on a US venue", not "is a US company" — without this filter ~1/3 of the
    top-100 is OTC foreign listings (Tencent, Roche, Nestlé...). Field-tested
    on day one: a user asking for "the biggest 100 US stocks" got 29 OTC rows.
    Pass exclude_otc=False to include them.

    compact (default False): True trims rows to ticker/symbol/price/currency/
    change_percent — for price-feed consumers pulling 1,000+ rows where the
    full envelope is mostly dead weight.

    Deliberately NOT deduplicated across share classes (GOOG/GOOGL, BRK.A/
    BRK.B): those are distinct instruments with distinct real prices, and
    which one is "canonical" is a consumer-side decision, not a data-layer one.
    Known limitation in the same family: exchange-specific quotation lines
    (e.g. ASX deferred-settlement tickers like MTSCD next to MTS) carry
    type=stock + typespecs=[common] and are indistinguishable in scanner
    fields — filtering them by ticker-suffix heuristics would risk false
    positives on real symbols, so they are passed through as-is.

    change_percent can be null (fresh listings before their first full
    session, e.g. SKHY on IPO day). Deliberately NOT defaulted to 0 — "no
    change data" and "0% change" are different facts; null-check downstream.
    """
    _require_available()
    stock_type = (stock_type or "common").strip().lower()
    if stock_type not in STOCK_TYPES:
        raise ValueError(
            f"stock_type must be one of {list(STOCK_TYPES)}, got {stock_type!r}"
        )
    country = (country or "america").strip().lower()
    limit = max(1, min(int(limit), MAX_SCREEN_LIMIT))
    sort_col = SORT_FIELDS.get((sort_by or "market_cap").strip().lower())
    if not sort_col:
        raise ValueError(
            f"sort_by must be one of {list(SORT_FIELDS)}, got {sort_by!r}"
        )

    filters = [col("type") == "stock", col("typespecs").has([stock_type])]
    if exclude_otc:
        filters.append(col("exchange") != "OTC")
    query = (
        Query()
        .set_markets(country)
        .select(*_SCREEN_COLUMNS)
        .where(*filters)
        .order_by(sort_col, ascending=False)
        .limit(limit)
    )
    # get_scanner_data forwards kwargs to requests.post, which has no default
    # timeout — a stalled endpoint would hang the worker thread forever.
    total, df = query.get_scanner_data(timeout=20)
    rows = [
        {
            "ticker": _clean(r.get("ticker")),
            "symbol": _clean(r.get("name")),
            "description": _clean(r.get("description")),
            "exchange": _clean(r.get("exchange")),
            "price": _clean(r.get("close")),
            "open": _clean(r.get("open")),
            "high": _clean(r.get("high")),
            "low": _clean(r.get("low")),
            "currency": _clean(r.get("currency")),
            "change_percent": _clean(r.get("change")),
            "dividend_yield": _clean(r.get("dividends_yield_current")),
            "market_cap": _clean(r.get("market_cap_basic")),
        }
        for r in df.to_dict("records")
    ]
    if compact:
        keep = ("ticker", "symbol", "price", "currency", "change_percent")
        rows = [{k: r[k] for k in keep} for r in rows]
    return {
        "country": country,
        "stock_type": stock_type,
        "exclude_otc": exclude_otc,
        "sort_by": sort_by,
        "total_matches": total,
        "returned": len(rows),
        "rows": rows,
    }


# Yahoo Finance's exchange suffixes, for the 0700.HK / THYAO.IS spellings AI
# clients copy from Yahoo, mapped to TradingView's exchange prefixes.
_YAHOO_SUFFIX_EXCHANGE = {
    "HK": "HKEX", "T": "TSE", "L": "LSE", "IS": "BIST", "NS": "NSE", "BO": "BSE",
    "DE": "XETR", "PA": "EURONEXT", "AS": "EURONEXT", "BR": "EURONEXT",
    "LS": "EURONEXT", "TO": "TSX", "V": "TSXV", "AX": "ASX", "KS": "KRX",
    "SS": "SSE", "SZ": "SZSE", "SR": "TADAWUL", "KL": "MYX", "TW": "TWSE",
    "TWO": "TPEX", "CA": "EGX", "JK": "IDX", "SW": "SIX", "MI": "MIL", "MC": "BME",
}
# A ticker without an exchange is looked up on the US venues, preferred in
# this order. NYSE Arca listings, most ETFs (VOO, GLD, SPY), are AMEX on
# TradingView.
_US_VENUES = ("NASDAQ", "NYSE", "AMEX")
_BARE_TICKER = re.compile(r"^[A-Z][A-Z0-9.]{0,9}$")
_NOT_A_STOCK = (
    "an index, future or FX rate, not a stock ticker; yahoo_price quotes those "
    "(^VIX, GC=F, EURUSD=X)"
)
_UNREADABLE = (
    "expected EXCHANGE:SYMBOL (NASDAQ:NVDA, KRX:005930), a US ticker (NVDA) or "
    "a Yahoo symbol with an exchange suffix (0700.HK)"
)


def _price_candidates(raw: str) -> tuple[list[str], str | None]:
    """The TradingView tickers to ask for one requested symbol, or why there
    are none."""
    if ":" in raw:
        return [raw], None
    if raw.startswith("^") or "=" in raw:
        return [], _NOT_A_STOCK
    base, dot, suffix = raw.rpartition(".")
    if dot and base and suffix in _YAHOO_SUFFIX_EXCHANGE:
        exchange = _YAHOO_SUFFIX_EXCHANGE[suffix]
        if exchange == "HKEX":
            base = base.lstrip("0") or "0"  # Yahoo 0700.HK is HKEX:700
        return [f"{exchange}:{base}"], None
    if _BARE_TICKER.match(raw):
        return [f"{venue}:{raw}" for venue in _US_VENUES], None
    return [], _UNREADABLE


def fetch_stock_prices(tickers: str) -> dict[str, Any]:
    """Current price + daily % change for specific symbols.

    ``tickers`` is a comma-separated list. ``EXCHANGE:SYMBOL`` (``NASDAQ:NVDA``,
    ``KRX:005930``) is asked for as is. A bare US ticker (``NVDA``, ``VOO``) is
    asked for on NASDAQ, NYSE and AMEX in the same request, and Yahoo's
    exchange-suffix spelling (``0700.HK``, ``THYAO.IS``) is converted. The
    result names how such inputs were read (``resolved``). Inputs that can't be
    read as a stock ticker (``^VIX``, ``GC=F``) are listed under ``invalid``
    with the reason, and the rest are still priced; only a call with no
    readable ticker at all is an error.

    On the hosted server, in the 30 days to 2026-11-28, 17 of the 20 failed
    calls listed bare US tickers (an AI asking for NVDA, VOO, GLD … without
    exchanges) or Yahoo spellings, and one such ticker failed the whole list.
    """
    _require_available()
    parsed = [t.strip().upper() for t in (tickers or "").split(",") if t.strip()]
    if not parsed:
        raise ValueError(
            "tickers required — comma-separated EXCHANGE:SYMBOL, "
            "e.g. 'NASDAQ:NVDA, KRX:005930'"
        )
    if len(parsed) > MAX_PRICE_TICKERS:
        raise ValueError(f"max {MAX_PRICE_TICKERS} tickers per call, got {len(parsed)}")

    plan: dict[str, list[str]] = {}
    invalid: list[dict[str, str]] = []
    for raw in dict.fromkeys(parsed):  # de-duplicated, in the order asked
        candidates, reason = _price_candidates(raw)
        if candidates:
            plan[raw] = candidates
        else:
            invalid.append({"ticker": raw, "reason": reason})
    if not plan:
        raise ValueError(
            f"tickers must be EXCHANGE:SYMBOL (e.g. NASDAQ:NVDA, KRX:005930), a US "
            f"ticker or a Yahoo symbol with an exchange suffix (0700.HK); "
            f"invalid: {[i['ticker'] for i in invalid]}"
        )
    asked = list(dict.fromkeys(t for candidates in plan.values() for t in candidates))
    if len(asked) > MAX_PRICE_TICKERS:
        raise ValueError(
            f"max {MAX_PRICE_TICKERS} tickers per call once bare tickers are looked "
            f"up on {len(_US_VENUES)} US venues, got {len(asked)}"
        )

    # .limit() is load-bearing: the scanner's default page size is 50, so
    # without it a 1,000-ticker request silently returns only 50 rows
    # (measured live 2026-07-14). With it, 1,000 prices come back in one
    # HTTP request in ~0.5s. Bare tickers ride in the same request.
    query = Query().set_tickers(*asked).select(*_PRICE_COLUMNS).limit(len(asked))
    _total, df = query.get_scanner_data(timeout=20)  # requests has no default timeout
    found: dict[str, dict[str, Any]] = {}
    for r in df.to_dict("records"):
        row = {
            "ticker": _clean(r.get("ticker")),
            "symbol": _clean(r.get("name")),
            "description": _clean(r.get("description")),
            "exchange": _clean(r.get("exchange")),
            "price": _clean(r.get("close")),
            "open": _clean(r.get("open")),
            "high": _clean(r.get("high")),
            "low": _clean(r.get("low")),
            "currency": _clean(r.get("currency")),
            "change_percent": _clean(r.get("change")),
        }
        if row["ticker"]:
            found[str(row["ticker"]).upper()] = row

    rows: list[dict[str, Any]] = []
    shown: set[str] = set()
    resolved: dict[str, str] = {}
    missing: list[str] = []
    for raw, candidates in plan.items():
        hit = next((c for c in candidates if c in found), None)
        if hit is None:
            missing.append(raw)
            continue
        if hit != raw:
            resolved[raw] = hit
        if hit not in shown:
            shown.add(hit)
            rows.append(found[hit])
    out: dict[str, Any] = {
        "requested": len(parsed),
        "returned": len(rows),
        "rows": rows,
        # Surface misses explicitly — a silent drop reads as "price service
        # is broken" to the caller, a named miss reads as "typo in my list".
        "not_found": missing,
    }
    if resolved:
        out["resolved"] = resolved
    if invalid:
        out["invalid"] = invalid
    return out
