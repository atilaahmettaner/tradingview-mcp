"""A PartialDataError must reach the caller as a PARTIAL_DATA envelope that
still carries the rows collected before the abort."""
from __future__ import annotations

from tradingview_mcp.core.errors import PartialDataError, exception_to_envelope


def test_envelope_carries_rows_and_partial_code():
    exc = PartialDataError(
        rows=[{"symbol": "X"}], batches_attempted=2, total_batches=8,
        aborted_reason="wall-clock budget (30s) exhausted",
    )
    env = exception_to_envelope(exc, context="scan")
    assert env["error"]["code"] == "PARTIAL_DATA"
    assert env["error"]["retryable"] is True
    assert env["rows"] == [{"symbol": "X"}]
