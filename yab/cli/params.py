"""
Parameter parsing for YAB's CLI.

Template parameters are passed on the command line as repeated
``-p key=value`` flags (e.g. ``-p num_classes=10 -p hidden_dims=[128,64]``).
This module turns that list of raw ``"key=value"`` strings into a
properly-typed ``dict`` that can be handed straight to the same
``_generate()`` machinery the Python API (``yab.use`` / ``yab.write``)
uses internally.

Values are coerced using a small set of unambiguous rules rather than
a full schema-aware parser, since the CLI has no guaranteed access to
a template's ``metadata.yaml`` type hints at the point parsing happens:

    "true" / "false"        -> bool
    "none" / "null"         -> None
    "10"                    -> int
    "0.001"                 -> float
    "[128, 64]" / '{"a":1}' -> list / dict, via json.loads
    anything else           -> left as a string

This mirrors what a user would have typed as a Python literal, so
``-p num_classes=10`` behaves the same as ``num_classes=10`` in
``yab.use("classifier", num_classes=10)``.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List, Tuple


class ParamParseError(ValueError):
    """Raised when a ``-p key=value`` argument can't be parsed."""

    pass


def coerce_value(raw: str) -> Any:
    """
    Convert a raw string value into the Python type it most likely means.

    Args:
        raw: The right-hand side of a ``key=value`` CLI argument, still
            as a plain string (e.g. ``"10"``, ``"true"``, ``"[1, 2]"``).

    Returns:
        The value converted to ``bool``, ``None``, ``int``, ``float``,
        a ``list``/``dict`` (via JSON), or left as ``str`` if nothing
        else matches.
    """
    stripped = raw.strip()
    lowered = stripped.lower()

    if lowered in ("true", "false"):
        return lowered == "true"

    if lowered in ("none", "null"):
        return None

    if stripped and (stripped[0] in "[{" or stripped[0] in "\"'"):
        try:
            return json.loads(stripped)
        except (json.JSONDecodeError, ValueError):
            pass

    try:
        return int(stripped)
    except ValueError:
        pass

    try:
        return float(stripped)
    except ValueError:
        pass

    return stripped


def parse_param(raw: str) -> Tuple[str, Any]:
    """
    Split and coerce a single ``"key=value"`` CLI argument.

    Args:
        raw: The full ``"key=value"`` string, e.g. ``"num_classes=10"``.

    Returns:
        A ``(key, value)`` tuple with ``value`` already coerced to its
        likely Python type.

    Raises:
        ParamParseError: If `raw` doesn't contain an ``=``, or the key
            portion is empty.
    """
    if "=" not in raw:
        raise ParamParseError(
            f"Invalid parameter '{raw}'. Expected the form key=value, "
            f"e.g. num_classes=10."
        )

    key, _, value = raw.partition("=")
    key = key.strip()

    if not key:
        raise ParamParseError(f"Invalid parameter '{raw}': missing a parameter name.")

    return key, coerce_value(value)


def parse_params(raw_params: List[str]) -> Dict[str, Any]:
    """
    Parse a list of repeated ``-p key=value`` CLI arguments into a dict.

    Args:
        raw_params: Raw ``"key=value"`` strings, one per ``-p``/``--param``
            flag the user passed. May be empty.

    Returns:
        A dict mapping parameter names to their coerced values, suitable
        for passing as ``**params`` to YAB's template generation.

    Raises:
        ParamParseError: If any entry in `raw_params` is malformed.
    """
    parsed: Dict[str, Any] = {}
    for raw in raw_params:
        key, value = parse_param(raw)
        parsed[key] = value
    return parsed