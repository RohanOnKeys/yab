"""
Raw abstraction level for YAB.

Executes the generated "raw" template and returns only the constructed
model instance, leaving datasets, training loop, and everything else
entirely under caller control.
"""

from __future__ import annotations

from typing import Any

from .._common import GeneratedCodeError, exec_generated, find_model_class


class RawBuildError(GeneratedCodeError):
    """Raised when the raw-abstraction model cannot be built."""

    pass


def build_raw(source: str, template_name: str) -> Any:
    """
    Execute generated "raw" source and return the constructed model.

    Args:
        source: Rendered, formatted Python source for the "raw" template.
        template_name: Name of the template that produced this source.

    Returns:
        The module-level model instance (an `nn.Module`).

    Raises:
        RawBuildError: If the source can't be executed or defines no
            model instance.
    """
    module = exec_generated(source, template_name, "raw")
    model_cls = find_model_class(module)

    for value in vars(module).values():
        if isinstance(value, model_cls):
            return value

    raise RawBuildError(
        f"Template '{template_name}' (raw) defines a '{model_cls.__name__}' "
        f"class but no module-level instance of it."
    )