"""
Full abstraction level for YAB.

Executes the generated "full" template and returns a single, ready-to-use
object exposing training, prediction, and checkpointing — the module's
`Trainer` instance, constructed from the same module-level components
(model, data loaders, optimizer, etc.) that the template's own `main()`
would use, without starting training.
"""

from __future__ import annotations

import inspect
from typing import Any

from .._common import (
    GeneratedCodeError,
    exec_generated,
    find_model_class,
    find_trainer_class,
)


class FullBuildError(GeneratedCodeError):
    """Raised when a full-abstraction object cannot be built from generated code."""

    pass


def build_full(source: str, template_name: str) -> Any:
    """
    Execute generated "full" source and return a constructed `Trainer`.

    Args:
        source: Rendered, formatted Python source for the "full" template.
        template_name: Name of the template that produced this source.

    Returns:
        An instance of the generated module's `Trainer` class, built from
        the module-level components (model, loaders, optimizer, etc.)
        the template defines. Training is not started automatically —
        call `.fit()` (or the equivalent) on the returned object.

    Raises:
        FullBuildError: If the source can't be executed, has no model or
            `Trainer` class, or `Trainer` needs a constructor argument
            that isn't available as a module-level name.
    """
    module = exec_generated(source, template_name, "full")

    find_model_class(module)  # validates a model is present; raises otherwise

    trainer_cls = find_trainer_class(module)
    if trainer_cls is None:
        raise FullBuildError(
            f"Template '{template_name}' (full) does not define a `Trainer` class."
        )

    kwargs = _resolve_constructor_args(trainer_cls, module, template_name)

    try:
        return trainer_cls(**kwargs)
    except Exception as exc:
        raise FullBuildError(
            f"Failed to construct Trainer for template '{template_name}' (full): {exc}"
        ) from exc


def _resolve_constructor_args(trainer_cls: type, module, template_name: str) -> dict:
    """
    Match `Trainer.__init__` parameters to module-level globals of the
    same name, so YAB doesn't need to hardcode each template's specific
    Trainer signature.
    """
    signature = inspect.signature(trainer_cls.__init__)
    kwargs = {}

    for param_name, param in signature.parameters.items():
        if param_name == "self":
            continue

        if param_name in vars(module):
            kwargs[param_name] = vars(module)[param_name]
        elif param.default is inspect.Parameter.empty:
            raise FullBuildError(
                f"Template '{template_name}' (full) `Trainer` requires "
                f"'{param_name}', but no module-level variable with that "
                f"name was found."
            )

    return kwargs