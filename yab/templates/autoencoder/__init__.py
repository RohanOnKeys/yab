"""
Reserved for the "autoencoder" template family. Not yet implemented.

This directory only exists as a placeholder in YAB's project layout
(see README.md's "Project Layout" section). It is deliberately not
registered in `yab.core.template_registry.TemplateRegistry`, so
`yab.use("autoencoder", ...)`, `yab.write("autoencoder", ...)`, and
`yab init autoencoder` all raise `TemplateNotFoundError` rather than
generating incomplete or unvalidated code.

Bringing this template online means adding, alongside the existing
`image_classifier` / `text_classifier` / `tabular_classifier` templates:

    yab/templates/autoencoder/
        metadata.yaml   Parameter schema (e.g. latent_dim, encoder/decoder
                         architecture, reconstruction loss) and version.
        README.md       Overview, use cases, and a usage snippet.
        raw.py.j2       Encoder/decoder model definition only.
        partial.py.j2   Model + Trainer, training loop hidden.
        full.py.j2      Single TemplateHandle exposing train/reconstruct.

...plus a `TemplateInfo` entry in `TemplateRegistry._register_templates`
and defaults in `yab/_defaults.py::TEMPLATE_DEFAULTS`.
"""