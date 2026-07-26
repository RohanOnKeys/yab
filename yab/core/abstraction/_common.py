"""
Shared helpers for the abstraction layer.

Every YAB template's "full"/"partial" level executes to produce, at
module level: a Config class, a model instance, and (for full/partial)
a Trainer class whose __init__ takes only data-independent arguments
(model, criterion, optimizer, tokenizer where relevant, config) — data
loading is deferred to Trainer.fit(data_path=None), called by the user
once they have a TemplateHandle.
"""

from __future__ import annotations

import inspect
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


def find_model_instance(module: types.ModuleType) -> Any:
    """
    Find the generated model instance: the module-level object that is
    either a torch.nn.Module subclass instance defined directly in the
    generated module, or (for text_classifier's "full" level) a
    Hugging Face pretrained model, identified by exposing `.forward`
    and `.parameters` like nn.Module does.
    """
    try:
        import torch.nn as nn
    except ImportError as exc:
        raise GeneratedCodeError(
            "PyTorch is required to build models from YAB templates, but "
            "could not be imported."
        ) from exc

    candidates = [v for v in vars(module).values() if isinstance(v, nn.Module)]
    if not candidates:
        raise GeneratedCodeError(
            f"No model instance found in generated code for '{module.__file__}'."
        )
    # Prefer a model whose class is defined in the generated module
    # itself (e.g. TabularClassifier) over an imported base/pretrained
    # class, since that's almost always the "real" model the template
    # built. Falls back to the first candidate (e.g. a HF AutoModel
    # instance, whose class lives in `transformers`).
    for candidate in candidates:
        if type(candidate).__module__ == module.__name__:
            return candidate
    return candidates[0]


def find_trainer_class(module: types.ModuleType) -> Optional[Type[Any]]:
    """Find a generated `Trainer` class, if the abstraction level defines one."""
    return getattr(module, "Trainer", None)


def find_config_class(module: types.ModuleType) -> Optional[Type[Any]]:
    """Find a generated `Config` class, if the abstraction level defines one."""
    return getattr(module, "Config", None)


def resolve_constructor_args(cls: type, module: types.ModuleType, template_name: str) -> dict:
    """
    Match a class's __init__ parameters to module-level globals of the
    same name, so YAB doesn't need to hardcode each template's specific
    constructor signature (e.g. Trainer(model=..., tokenizer=..., ...)).

    Falls back to a case-insensitive match (e.g. constructor param
    `config` matching module-level `Config`) since that's the
    convention every template actually uses.
    """
    signature = inspect.signature(cls.__init__)
    kwargs = {}
    module_vars = vars(module)
    lowercase_lookup = {name.lower(): name for name in module_vars}

    for param_name, param in signature.parameters.items():
        if param_name == "self":
            continue

        if param_name in module_vars:
            kwargs[param_name] = module_vars[param_name]
        elif param_name.lower() in lowercase_lookup:
            kwargs[param_name] = module_vars[lowercase_lookup[param_name.lower()]]
        elif param.default is inspect.Parameter.empty:
            raise GeneratedCodeError(
                f"Template '{template_name}' `{cls.__name__}` requires "
                f"'{param_name}', but no module-level variable with that "
                f"name was found in the generated code."
            )

    return kwargs
