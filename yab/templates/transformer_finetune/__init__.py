"""
Reserved for the "transformer_finetune" template family. Not yet
implemented.

Mirrors the situation described in
`yab.templates.autoencoder`'s docstring: this directory is a
placeholder from YAB's project layout and is deliberately not
registered, so requesting it raises `TemplateNotFoundError` instead of
generating incomplete code.

This template would differ from `text_classifier` by fine-tuning a
pretrained transformer end-to-end on a downstream task rather than
training a classification head from scratch — needing its own
`metadata.yaml` (base model, task head, freezing strategy, LR
schedule), `README.md`, and `raw.py.j2` / `partial.py.j2` / `full.py.j2`
trio, plus a `TemplateInfo` entry in
`TemplateRegistry._register_templates` and defaults in
`yab/_defaults.py::TEMPLATE_DEFAULTS`.
"""