"""
Default parameter values for YAB templates.

Each template's .j2 files reference specific Jinja placeholders (e.g.
{{ scheduler }}, {{ checkpoint_dir }}). The examples in this repo only
ever pass a handful of kwargs explicitly (num_classes, batch_size,
epochs, lr, ...), so any placeholder they don't mention needs a
sensible default here or template rendering fails with an "undefined"
Jinja error.

These mirror the "default:" values already documented in each
template's metadata.yaml, flattened to match the flat variable names
the .j2 files actually use.
"""

from __future__ import annotations

from typing import Any, Dict

TABULAR_CLASSIFIER_DEFAULTS: Dict[str, Any] = {
    "hidden_dims": [128, 64],
    "dropout": 0.3,
    "batch_size": 64,
    "epochs": 100,
    "seed": 42,
    "lr": 0.001,
    "weight_decay": 0.0,
    "scheduler": None,
    "checkpoint_dir": "checkpoints",
    "save_best": True,
    "mixed_precision": False,
}

IMAGE_CLASSIFIER_DEFAULTS: Dict[str, Any] = {
    "input_channels": 3,
    "image_size": [224, 224],
    "batch_size": 32,
    "shuffle": True,
    "num_workers": 4,
    "pin_memory": True,
    "epochs": 20,
    "lr": 0.001,
    "scheduler": None,
    "weight_decay": 0.0,
    "mixed_precision": False,
    "checkpoint_dir": "checkpoints",
    "save_best": True,
    "seed": 42,
}

TEXT_CLASSIFIER_DEFAULTS: Dict[str, Any] = {
    "model_name": "bert-base-uncased",
    "max_length": 128,
    "padding": "max_length",
    "truncation": True,
    "batch_size": 16,
    "shuffle": True,
    "num_workers": 4,
    "pin_memory": True,
    "epochs": 3,
    "lr": 2e-5,
    "scheduler": "linear",
    "weight_decay": 0.01,
    "mixed_precision": False,
    "checkpoint_dir": "checkpoints",
    "save_best": True,
    "seed": 42,
}

TEMPLATE_DEFAULTS: Dict[str, Dict[str, Any]] = {
    "tabular_classifier": TABULAR_CLASSIFIER_DEFAULTS,
    "image_classifier": IMAGE_CLASSIFIER_DEFAULTS,
    "text_classifier": TEXT_CLASSIFIER_DEFAULTS,
}


def with_defaults(template_name: str, params: Dict[str, Any]) -> Dict[str, Any]:
    """
    Merge user-supplied params over this template's defaults.

    Args:
        template_name: Name of the registered template.
        params: Explicit kwargs passed to use()/write().

    Returns:
        A new dict with defaults filled in for anything the caller
        didn't specify. Unrecognized template names get no defaults
        (an empty dict), so callers must supply every required param
        explicitly for templates not listed above.
    """
    defaults = TEMPLATE_DEFAULTS.get(template_name, {})
    merged = dict(defaults)
    merged.update(params)
    return merged
