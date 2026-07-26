"""
Full abstraction level for YAB.

Executes the generated "full" template and returns a TemplateHandle,
matching the documented contract:

    model = yab.use(template, type="full", **params)
    trainer = model.get_trainer()
    trainer.fit(data_path=...)  # or trainer.fit()
"""

from __future__ import annotations

from typing import Any

from .._common import exec_generated, GeneratedCodeError
from ..handle import TemplateHandle


class FullBuildError(GeneratedCodeError):
    """Raised when a full-abstraction handle cannot be built from generated code."""

    pass


def build_full(source: str, template_name: str) -> TemplateHandle:
    """
    Execute generated "full" source and wrap it in a TemplateHandle.

    Args:
        source: Rendered, formatted Python source for the "full" template.
        template_name: Name of the template that produced this source.

    Returns:
        A TemplateHandle exposing `.model` and `.get_trainer()`.

    Raises:
        FullBuildError: If the source can't be executed or defines no
            model instance.
    """
    module = exec_generated(source, template_name, "full")

    try:
        return TemplateHandle(module, template_name)
    except GeneratedCodeError as exc:
        raise FullBuildError(str(exc)) from exc
