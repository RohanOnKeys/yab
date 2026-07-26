"""
Reserved for the "gan" template family. Not yet implemented.

Mirrors the situation described in
`yab.templates.autoencoder`'s docstring: this directory is a
placeholder from YAB's project layout and is deliberately not
registered, so requesting it raises `TemplateNotFoundError` instead of
generating incomplete code.

Bringing this template online means adding a generator/discriminator
pair (`metadata.yaml`, `README.md`, `raw.py.j2`, `partial.py.j2`,
`full.py.j2`) following the same shape as the registered templates in
`yab/templates/`, plus a `TemplateInfo` entry in
`TemplateRegistry._register_templates` and defaults in
`yab/_defaults.py::TEMPLATE_DEFAULTS`.
"""