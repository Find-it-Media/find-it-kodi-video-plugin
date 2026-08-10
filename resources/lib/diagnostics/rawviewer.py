"""Reusable raw JSON presentation."""

from ..util.jsonutil import pretty_json


def render_json(payload, limit: int = 100000) -> str:
    return pretty_json(payload, limit=limit)
