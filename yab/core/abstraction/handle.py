"""
TemplateHandle for YAB's "full" and "partial" abstraction levels.

yab.use(template, type="full", **params) returns a TemplateHandle
rather than a bare Trainer, matching the contract shown in this
project's examples:

    model = yab.use("image_classifier", type="full", num_classes=5, ...)
    trainer = model.get_trainer()
    trainer.fit(data_path="path/to/your/images")  # or trainer.fit()

Building the handle only executes the model/config/optimizer
construction in the generated module — nothing data-dependent runs
until .get_trainer().fit(...) is actually called.
"""

from __future__ import annotations

from typing import Any, Optional

from ._common import (
    GeneratedCodeError,
    find_config_class,
    find_model_instance,
    find_trainer_class,
    resolve_constructor_args,
)


class TemplateHandle:
    """
    Lightweight wrapper around a rendered-and-executed YAB template.

    Exposes the generated model directly (`.model`), plus `.get_trainer()`
    to lazily construct the generated Trainer without touching any
    dataset — data loading happens only when `.fit()` is later called.
    """

    def __init__(self, module: Any, template_name: str):
        self._module = module
        self._template_name = template_name
        self.model = find_model_instance(module)
        self.config = find_config_class(module)

    def get_trainer(self) -> Any:
        """
        Construct and return this template's `Trainer`.

        Returns:
            A `Trainer` instance, built from whatever data-independent
            module-level globals its `__init__` asks for (model,
            criterion, optimizer, tokenizer, config, ...). No dataset
            is loaded yet — call `.fit()` or `.fit(data_path=...)` on
            the result to actually train.

        Raises:
            GeneratedCodeError: If this template has no `Trainer` class
                (e.g. it only supports type="raw"), or `Trainer`
                requires a constructor argument that isn't available
                as a module-level name.
        """
        trainer_cls = find_trainer_class(self._module)
        if trainer_cls is None:
            raise GeneratedCodeError(
                f"Template '{self._template_name}' does not define a "
                f"`Trainer` class for this abstraction level."
            )

        kwargs = resolve_constructor_args(trainer_cls, self._module, self._template_name)

        try:
            return trainer_cls(**kwargs)
        except Exception as exc:
            raise GeneratedCodeError(
                f"Failed to construct Trainer for template "
                f"'{self._template_name}': {exc}"
            ) from exc

    def __repr__(self) -> str:
        return f"TemplateHandle(template={self._template_name!r}, model={self.model!r})"
