from db import fetch_rows

MAX_LIMIT = 1000


def export(limit):
    if limit > MAX_LIMIT:
        raise ValueError("limit too large")  # not caught: the framework answers 500
    return fetch_rows(limit)
