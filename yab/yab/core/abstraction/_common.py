"""
Shared helpers for the abstraction layer.

YAB templates are self-contained scripts, not libraries with a fixed
factory function. Rather than requiring every template to define a
`build()`-style entrypoint, the abstraction layer executes the generated
module and introspects it for the classes each template level is known
to define:

    - An `nn.Module` subclass: the model.
    - A `Trainer` class (full/partial only): the training loop wrapper.
    - A `Config` class: hyperparameters used to construct the above.

This keeps `use()` working with the existing templates as written,
without forcing template authors into a particular factory convention.
"""

from __future__ import annotations

import types
from typing import Any, Optional, Type


class GeneratedCodeError(Exception):
    """Raised when generated code cannot be executed or is missing an
    expected class for the requested abstraction level."""

    pass


def exec_generated(source: str, template_name: str, abstraction: str) -> types.ModuleType:
    """
    Execute generated source in a fresh module namespace.

    Args:
        source: Rendered, formatted Python source.
        template_name: Name of the originating template (for error messages).
        abstraction: Abstraction level (for error messages).

    Returns:
        The populated module object.

    Raises:
        GeneratedCodeError: If executing the source raises.
    """
    module = types.ModuleType(f"yab_generated_{template_name}_{abstraction}")
    module.__file__ = f"<yab:{template_name}:{abstraction}>"

    try:
        exec(
            compile(source, filename=module.__file__, mode="exec"),
            module.__dict__,
        )
    except Exception as exc:
        raise GeneratedCodeError(
            f"Failed to execute generated '{abstraction}' code for template "
            f"'{template_name}': {exc}"
        ) from exc

    return module


def find_model_class(module: types.ModuleType) -> Type[Any]:
    """
    Find the generated model class: a torch.nn.Module subclass defined
    directly in the generated module (not an imported base class).
    """
    try:
        import torch.nn as nn
    except ImportError as exc:
        raise GeneratedCodeError(
            "PyTorch is required to build models from YAB templates, but "
            "could not be imported."
        ) from exc

    for name, obj in vars(module).items():
        if (
            isinstance(obj, type)
            and issubclass(obj, nn.Module)
            and obj.__module__ == module.__name__
            and obj is not nn.Module
        ):
            return obj

    raise GeneratedCodeError(
        f"No nn.Module subclass found in generated code for '{module.__file__}'."
    )


def find_trainer_class(module: types.ModuleType) -> Optional[Type[Any]]:
    """Find a generated `Trainer` class, if the abstraction level defines one."""
    return getattr(module, "Trainer", None)


def find_config_class(module: types.ModuleType) -> Optional[Type[Any]]:
    """Find a generated `Config` class, if the abstraction level defines one."""
    return getattr(module, "Config", None)