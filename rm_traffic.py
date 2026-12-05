"""Helpers for the Caddy access-log traffic history."""

import time

# 9999-12-31 23:59:59 UTC + 1 s: later values are not a valid Postgres DATE year (4 digits).
TS_MAX_EXCLUSIVE = 253402300800


def log_day_from_ts(raw: str | None) -> str | None:
    """UTC calendar day ("YYYY-MM-DD") of a Caddy "ts" value, or None if it is unusable.

    The log regex only admits digits and dots, but a very long digit run still parses
    to a huge float (or inf) that time.gmtime() rejects with OverflowError/OSError.
    Unusable values return None so the caller falls back to the plain-text log date
    instead of aborting the whole traffic run. Years beyond 9999 (e.g. ts=1e12)
    are rejected too: gmtime accepts them, but they would land as a bogus future
    day (or a DATE error) in traffic_daily.
    """
    if not raw:
        return None
    try:
        ts = float(raw)
    except ValueError:
        return None
    if not 0 <= ts < TS_MAX_EXCLUSIVE:  # also rejects inf/nan
        return None
    try:
        return time.strftime("%Y-%m-%d", time.gmtime(ts))
    except (OverflowError, OSError):
        return None
