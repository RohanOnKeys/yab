"""
YAB — Yet Another Boilerplate.

Public API:

    yab.use(template_name, type="full", **params)
        Returns a ready-to-use in-memory object built from a template.
        Nothing is written to disk.

    yab.write(template_name, type="full", **params)
        Renders the template and injects the formatted source directly
        into the file or notebook cell that called it.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ._defaults import with_defaults as _with_defaults
from .core.abstraction import build as _build_abstraction
from .core.caller_resolver import ExecutionContext, resolve_caller
from .core.formatter import CodeFormatter
from .core.injector import inject as _inject
from .core.renderer import TemplateRenderer
from .core.template_registry import TemplateRegistry

__all__ = ["use", "write"]

_TEMPLATES_DIR = Path(__file__).parent / "templates"
_VALID_ABSTRACTIONS = ("full", "partial", "raw")

_registry = TemplateRegistry(_TEMPLATES_DIR)
_renderer = TemplateRenderer()
_formatter = CodeFormatter()


class InvalidAbstractionError(ValueError):
    """Raised when an unsupported `type=` value is passed to use()/write()."""

    pass


def _generate(template_name: str, abstraction: str, params: dict[str, Any]) -> str:
    """
    Look up, render, and format the requested template.

    Shared by both `use()` and `write()` since they only differ in what
    happens to the resulting source: `use()` executes it in-memory,
    `write()` injects it into the caller's file.
    """
    if abstraction not in _VALID_ABSTRACTIONS:
        raise InvalidAbstractionError(
            f"Unknown type '{abstraction}'. Expected one of: "
            f"{', '.join(_VALID_ABSTRACTIONS)}."
        )

    template_info = _registry.get(template_name)

    if abstraction not in template_info.abstractions:
        raise InvalidAbstractionError(
            f"Template '{template_name}' does not support type='{abstraction}'. "
            f"Supported types: {', '.join(template_info.abstractions)}."
        )

    template_path = template_info.directory / f"{abstraction}.py.j2"
    merged_params = _with_defaults(template_name, params)
    context = {"template_name": template_name, **merged_params}

    rendered = _renderer.render(template_path, context)
    return _formatter.format(rendered)


def use(template_name: str, type: str = "full", **params: Any) -> Any:
    """
    Build and return a ready-to-use in-memory object from a template.

    Nothing is written to disk; the generated code is executed in a
    throwaway module and only its resulting object(s) are returned.

    Args:
        template_name: Name of a registered template, e.g. "classifier".
        type: Abstraction level — "full", "partial", or "raw".
        **params: Template-specific parameters (e.g. num_classes=10).

    Returns:
        - type="full": a single object exposing train/predict/checkpoint.
        - type="partial": a tuple of major components, e.g. (model, trainer).
        - type="raw": the generated model object only.

    Raises:
        InvalidAbstractionError: If `type` or its combination with
            `template_name` isn't supported.
        TemplateNotFoundError: If `template_name` isn't registered.
        TemplateRenderError: If rendering the template fails.
    """
    source = _generate(template_name, type, params)
    return _build_abstraction(type, source, template_name)


def write(template_name: str, type: str = "full", **params: Any) -> None:
    """
    Render a template and inject the formatted source directly into the
    file or notebook cell that called `yab.write()`.

    Repeated calls for the same (template_name, type) pair update the
    previously written block in place rather than duplicating it.

    Args:
        template_name: Name of a registered template, e.g. "classifier".
        type: Abstraction level — "full", "partial", or "raw".
        **params: Template-specific parameters (e.g. num_classes=10).

    Raises:
        InvalidAbstractionError: If `type` or its combination with
            `template_name` isn't supported.
        TemplateNotFoundError: If `template_name` isn't registered.
        TemplateRenderError: If rendering the template fails.
        CallerResolutionError: If the calling file/cell can't be located.
        UnsupportedTargetError: If the caller isn't a `.py` file or a
            Jupyter notebook cell.
    """
    source = _generate(template_name, type, params)

    caller = resolve_caller(stack_offset=2)

    if caller.context == ExecutionContext.JUPYTER:
        # In Jupyter, the "file" IPython reports is the kernel connection
        # file, not the .ipynb path, so the notebook path must come from
        # the caller info itself when available.
        if caller.file_path is None:
            raise RuntimeError(
                "Could not determine the notebook file to write into."
            )
        target = caller.file_path
    else:
        if caller.file_path is None:
            raise RuntimeError("Could not determine the calling script to write into.")
        target = caller.file_path

    _inject(target, source, template_name, type)
