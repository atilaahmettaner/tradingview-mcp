"""Common TAIEX aliases resolve to the Yahoo Finance symbol that works."""
from __future__ import annotations

import pytest

from tradingview_mcp.core.utils.validators import normalize_yahoo_symbol


class TestTaiwanIndexAliases:
    @pytest.mark.parametrize("raw", ["TAIEX", "TAIEX.TW", "^TWII", "TWSE:TAIEX", "TWSE:IX0001"])
    def test_taiex_aliases_resolve_to_yahoo_twii(self, raw):
        assert normalize_yahoo_symbol(raw) == "^TWII"
