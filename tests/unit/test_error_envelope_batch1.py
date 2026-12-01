"""exception_to_envelope: every failure becomes a structured envelope with a
stable ``code`` and an explicit ``retryable`` flag."""
from tradingview_mcp.core.errors import (
    BatchExecutionError,
    ScreenerServiceError,
    exception_to_envelope,
    is_error,
)


def test_screener_service_error_is_a_runtime_error():
    # Backward-compat pin: pre-envelope guards raised bare RuntimeError, so
    # external callers with `except RuntimeError` must keep working.
    assert issubclass(ScreenerServiceError, RuntimeError)


def test_translator_maps_batch_error_with_retryable_true():
    exc = BatchExecutionError(batches_attempted=4, batches_failed=4, first_error="x")
    env = exception_to_envelope(exc)
    assert is_error(env)
    assert env["error"]["code"] == "ALL_BATCHES_FAILED"
    assert env["error"]["retryable"] is True
    assert env["error"]["batches_attempted"] == 4


def test_translator_maps_unexpected_to_internal_error_with_context():
    env = exception_to_envelope(ValueError("boom"), context="backtest_strategy")
    assert env["error"]["code"] == "INTERNAL_ERROR"
    assert env["error"]["retryable"] is False
    assert "backtest_strategy" in env["error"]["message"]
