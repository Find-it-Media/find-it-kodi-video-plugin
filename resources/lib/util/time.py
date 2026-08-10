"""Clock helpers isolated for deterministic repository tests."""

import time as _time


def now() -> int:
    return int(_time.time())
