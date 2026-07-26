"""
Public exports for the abstraction package.

Dispatches a rendered template to the correct abstraction level: full,
partial, or raw.
"""

from typing import Any

from .full import FullBuildError, build_full
from .partial import PartialBuildError, build_partial
from .raw import RawBuildError, build_raw
from .handle import TemplateHandle


class UnknownAbstractionError(Exception):
    """Raised when an abstraction level has no registered builder."""

    pass


_BUILDERS = {
    "full": build_full,
    "partial": build_partial,
    "raw": build_raw,
}


def build(abstraction: str, source: str, template_name: str) -> Any:
    """
    Dispatch to the builder for the given abstraction level.

    Args:
        abstraction: One of "full", "partial", or "raw".
        source: Rendered, formatted Python source code.
        template_name: Name of the template that produced this source.

    Returns:
        - "full": a TemplateHandle (`.model`, `.get_trainer()`).
        - "partial": a `(model, TemplateHandle)` tuple.
        - "raw": the model instance only.

    Raises:
        UnknownAbstractionError: If `abstraction` has no registered builder.
    """
    builder = _BUILDERS.get(abstraction)
    if builder is None:
        raise UnknownAbstractionError(
            f"No builder registered for abstraction '{abstraction}'. "
            f"Available: {', '.join(_BUILDERS)}"
        )
    return builder(source, template_name)


__all__ = [
    "build",
    "UnknownAbstractionError",
    "TemplateHandle",
    "FullBuildError",
    "PartialBuildError",
    "RawBuildError",
    "build_full",
    "build_partial",
    "build_raw",
]
