"""
Partial abstraction level for YAB.

Executes the generated "partial" template and returns its major
components — the model and a constructed `Trainer` — while hiding the
repetitive setup (datasets, loaders, config) behind the module.
"""

from __future__ import annotations

from typing import Any, Tuple

from .._common import GeneratedCodeError, exec_generated, find_model_class, find_trainer_class
from ..full.full import FullBuildError, _resolve_constructor_args


class PartialBuildError(GeneratedCodeError):
    """Raised when partial-abstraction components cannot be built."""

    pass


def build_partial(source: str, template_name: str) -> Tuple[Any, ...]:
    """
    Execute generated "partial" source and return `(model, trainer)`.

    Args:
        source: Rendered, formatted Python source for the "partial" template.
        template_name: Name of the template that produced this source.

    Returns:
        A `(model, trainer)` tuple. `trainer` is omitted (returning just
        `(model,)`) if the template's partial level doesn't define a
        `Trainer` class.

    Raises:
        PartialBuildError: If the source can't be executed, has no
            model, or `Trainer` needs a constructor argument that isn't
            available as a module-level name.
    """
    module = exec_generated(source, template_name, "partial")

    model_cls = find_model_class(module)
    model = _find_instance(module, model_cls)

    trainer_cls = find_trainer_class(module)
    if trainer_cls is None:
        return (model,)

    try:
        kwargs = _resolve_constructor_args(trainer_cls, module, template_name)
        trainer = trainer_cls(**kwargs)
    except FullBuildError as exc:
        raise PartialBuildError(str(exc)) from exc
    except Exception as exc:
        raise PartialBuildError(
            f"Failed to construct Trainer for template '{template_name}' (partial): {exc}"
        ) from exc

    return (model, trainer)


def _find_instance(module, cls: type) -> Any:
    """Find the module-level instance of the given class (e.g. the constructed model)."""
    for value in vars(module).values():
        if isinstance(value, cls):
            return value
    raise PartialBuildError(
        f"No module-level instance of '{cls.__name__}' found in generated code."
    )