"""
Bundled YAB templates.

Each subdirectory here is one template family. A template is
"registered" (usable via `yab.use()`, `yab.write()`, and the `yab` CLI)
once it's added to `yab.core.template_registry.TemplateRegistry`, which
currently covers:

    image_classifier    Image classification with torchvision models.
    text_classifier     Text classification with pretrained transformers.
    tabular_classifier  Feed-forward classification on tabular/CSV data.

A registered template directory always has this shape:

    <name>/
        metadata.yaml   Parameter schema, version, and task description.
        README.md       Human-readable overview and usage snippet.
        raw.py.j2       Renders the "raw" abstraction (model only).
        partial.py.j2   Renders the "partial" abstraction (components).
        full.py.j2      Renders the "full" abstraction (single handle).

`autoencoder/`, `gan/`, and `transformer_finetune/` are reserved
directories for template families that don't have their Jinja sources
or metadata written yet — see the docstring in each for details. They
are intentionally not registered, so requesting them raises
`TemplateNotFoundError` rather than generating incomplete code.
"""