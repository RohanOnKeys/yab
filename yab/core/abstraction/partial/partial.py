"""
Partial abstraction level for YAB.

Executes the generated "partial" template and returns `(model, handle)`,
where `handle.get_trainer()` lazily constructs the Trainer just like
the "full" level does.
"""

from __future__ import annotations

from typing import Any, Tuple

from .._common import exec_generated, GeneratedCodeError
from ..handle import TemplateHandle


class PartialBuildError(GeneratedCodeError):
    """Raised when partial-abstraction components cannot be built."""

    pass


def build_partial(source: str, template_name: str) -> Tuple[Any, TemplateHandle]:
    """
    Execute generated "partial" source and return `(model, handle)`.

    Args:
        source: Rendered, formatted Python source for the "partial" template.
        template_name: Name of the template that produced this source.

    Returns:
        A `(model, handle)` tuple. `handle.get_trainer()` builds the
        Trainer without loading any data; call `.fit()` on the result
        to actually train.

    Raises:
        PartialBuildError: If the source can't be executed or defines
            no model instance.
    """
    module = exec_generated(source, template_name, "partial")

    try:
        handle = TemplateHandle(module, template_name)
    except GeneratedCodeError as exc:
        raise PartialBuildError(str(exc)) from exc

    return (handle.model, handle)
