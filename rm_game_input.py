"""Input parsing for the game score endpoint (pure, no DB access)."""
from __future__ import annotations


def json_int(value: object) -> int | None:
    """int() of a JSON value, None if it is not convertible.

    json.loads turns 1e999 and Infinity into float('inf'); int() of that raises
    OverflowError, which previously escaped the request handler.
    """
    try:
        return int(value)  # type: ignore[arg-type]
    except (TypeError, ValueError, OverflowError):
        return None
