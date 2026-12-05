"""Helpers for the Caddy access-log traffic history."""

import time


def log_day_from_ts(raw: str | None) -> str | None:
    """UTC calendar day ("YYYY-MM-DD") of a Caddy "ts" value, or None if it is unusable.

    The log regex only admits digits and dots, but a very long digit run still parses
    to a huge float (or inf) that time.gmtime() rejects with OverflowError/OSError.
    Unusable values return None so the caller falls back to the plain-text log date
    instead of aborting the whole traffic run.
    """
    if not raw:
        return None
    try:
        return time.strftime("%Y-%m-%d", time.gmtime(float(raw)))
    except (ValueError, OverflowError, OSError):
        return None
