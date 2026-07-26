"""
Command implementations for the YAB CLI.

Each ``cmd_*`` function corresponds to one subcommand (``yab list``,
``yab use``, ...), takes the parsed ``argparse.Namespace`` for that
subcommand, writes whatever output the user should see, and returns a
process exit code (``0`` on success, non-zero on failure).

These functions intentionally reuse the exact same registry, renderer,
and formatter instances the Python API (``yab.use`` / ``yab.write``)
already builds in ``yab/__init__.py``, so `yab use classifier` on the
command line and `yab.use("classifier")` in a script are guaranteed to
produce identical source for the same parameters.
"""

from __future__ import annotations

import re
import sys
from importlib import metadata as importlib_metadata
from pathlib import Path
from typing import Any, Dict, Optional

import yaml

import yab as _yab
from yab.core.injector import inject as _inject
from yab.core.template_registry import TemplateInfo, TemplateNotFoundError

from .params import parse_params

_YAB_BLOCK_RE = re.compile(r"# --- YAB:BEGIN \[([^:\]]+):([^\]]+)\] ---")


def _load_metadata(template_info: TemplateInfo) -> Dict[str, Any]:
    """
    Load and parse a template's ``metadata.yaml``.

    Args:
        template_info: Registry entry for the template.

    Returns:
        The parsed metadata as a dict, or an empty dict if the file is
        missing or fails to parse — metadata is descriptive only, so a
        problem here should degrade gracefully rather than crash the CLI.
    """
    try:
        with template_info.metadata_path.open("r") as fh:
            return yaml.safe_load(fh) or {}
    except (OSError, yaml.YAMLError):
        return {}


def _default_target(template_name: str) -> Path:
    """Return the conventional output path for a template with no explicit target."""
    return Path(f"{template_name}.py")


def _resolve_params(args) -> Dict[str, Any]:
    """Parse this subcommand's ``-p/--param`` flags into a params dict."""
    return parse_params(getattr(args, "param", None) or [])


def cmd_list(args) -> int:
    """
    Implement ``yab list``: print every registered template with a
    one-line description and its supported abstraction levels.
    """
    names = sorted(_yab._registry.list_templates())

    if not names:
        print("No templates are registered.")
        return 0

    print(f"Available templates ({len(names)}):\n")
    for name in names:
        info = _yab._registry.get(name)
        meta = _load_metadata(info)
        description = meta.get("description", "").strip()
        abstractions = ", ".join(info.abstractions)

        print(f"  {name}")
        if description:
            print(f"      {description}")
        print(f"      abstractions: {abstractions}")
        print()

    return 0


def cmd_types(args) -> int:
    """
    Implement ``yab types [template]``.

    With no template given, explains the three abstraction levels in
    general. With a template name, shows which of those levels that
    specific template supports.
    """
    level_docs = {
        "full": "a single object exposing training, prediction, and checkpointing",
        "partial": "the major components (e.g. model, trainer) as a tuple",
        "raw": "only the generated model, with everything else left to you",
    }

    template_name: Optional[str] = args.template

    if template_name is None:
        print("Abstraction levels (used via --type/-t, default 'full'):\n")
        for level, doc in level_docs.items():
            print(f"  {level:<8} {doc}")
        print(
            "\nRun 'yab types <template>' to see levels a specific template supports."
        )
        return 0

    try:
        info = _yab._registry.get(template_name)
    except TemplateNotFoundError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    print(f"'{template_name}' supports:\n")
    for level in info.abstractions:
        doc = level_docs.get(level, "")
        print(f"  {level:<8} {doc}")

    return 0


def cmd_version(args) -> int:
    """Implement ``yab version``: print the installed YAB package version."""
    try:
        version = importlib_metadata.version("yab")
    except importlib_metadata.PackageNotFoundError:
        version = "0.0.0+unknown (not installed via pip)"

    print(f"yab {version}")
    return 0


def cmd_use(args) -> int:
    """
    Implement ``yab use <template>``.

    Renders and formats the requested template exactly as
    ``yab.use()`` would, then either prints the resulting source to
    stdout or, if ``--output`` was given, writes it to that path
    verbatim (no YAB:BEGIN/END markers, since there is nothing to
    update in place — that's what `yab write` is for).
    """
    params = _resolve_params(args)
    source = _yab._generate(args.template, args.type, params)

    if args.output:
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(source)
        print(f"Wrote '{args.template}' ({args.type}) to {output_path}")
    else:
        print(source, end="" if source.endswith("\n") else "\n")

    return 0


def cmd_write(args) -> int:
    """
    Implement ``yab write <template> [target]``.

    Renders the template and injects it into `target` (a ``.py`` or
    ``.ipynb`` file), creating the file if it doesn't exist and
    updating the previously-written YAB block in place if it does —
    identical semantics to ``yab.write()`` in the Python API, but with
    an explicit target path since there's no calling stack frame to
    resolve from a CLI process.
    """
    params = _resolve_params(args)
    source = _yab._generate(args.template, args.type, params)

    target = Path(args.target) if args.target else _default_target(args.template)
    target.parent.mkdir(parents=True, exist_ok=True)

    _inject(target, source, args.template, args.type)
    print(f"Updated '{args.template}' ({args.type}) block in {target}")
    return 0


def cmd_init(args) -> int:
    """
    Implement ``yab init <template> [target]``.

    Scaffolds a brand-new training script from a template. Unlike
    `yab write`, `init` is meant for starting a fresh file: it refuses
    to touch a target that already exists unless ``--force`` is given,
    to avoid silently clobbering an unrelated file that happens to
    share the same name.
    """
    target = Path(args.target) if args.target else _default_target(args.template)

    if target.exists() and not args.force:
        print(
            f"error: {target} already exists. Pass --force to write into it anyway "
            f"(existing YAB blocks will be updated in place; other content is kept).",
            file=sys.stderr,
        )
        return 1

    params = _resolve_params(args)
    source = _yab._generate(args.template, args.type, params)

    target.parent.mkdir(parents=True, exist_ok=True)
    _inject(target, source, args.template, args.type)

    print(f"Initialized '{args.template}' ({args.type}) project at {target}")
    return 0


def _iter_script_blocks(content: str):
    """Yield (template_name, abstraction) for every YAB block marker in a .py file."""
    for match in _YAB_BLOCK_RE.finditer(content):
        yield match.group(1), match.group(2)


def _iter_notebook_blocks(path: Path):
    """Yield (template_name, abstraction) for every YAB-tagged cell in a notebook."""
    import nbformat

    notebook = nbformat.read(path, as_version=4)
    for cell in notebook.get("cells", []):
        yab_meta = cell.get("metadata", {}).get("yab")
        if yab_meta and "template" in yab_meta and "abstraction" in yab_meta:
            yield yab_meta["template"], yab_meta["abstraction"]


def cmd_update(args) -> int:
    """
    Implement ``yab update [target]``.

    With no target, prints the installed YAB version plus each
    registered template's version, as a quick way to check whether
    ``pip install --upgrade yab`` would pull in newer templates.

    With a target file, finds every YAB-generated block already in
    that file (by its ``# --- YAB:BEGIN [template:abstraction] ---``
    marker, or its notebook cell metadata) and re-renders each one
    against the *currently installed* template.

    Note: only default parameters are available at update time, since
    a block's original ``-p`` parameters aren't persisted anywhere in
    the file. If you generated a block with custom parameters, re-run
    `yab write` with those same parameters instead of `yab update` to
    preserve them.
    """
    if not args.target:
        cmd_version(args)
        return _print_template_versions()

    target = Path(args.target)
    if not target.exists():
        print(f"error: {target} does not exist.", file=sys.stderr)
        return 1

    if target.suffix == ".ipynb":
        blocks = list(_iter_notebook_blocks(target))
    elif target.suffix == ".py":
        blocks = list(_iter_script_blocks(target.read_text()))
    else:
        print(f"error: {target} is neither a .py nor a .ipynb file.", file=sys.stderr)
        return 1

    if not blocks:
        print(f"No YAB-generated blocks found in {target}; nothing to update.")
        return 0

    seen = set()
    for template_name, abstraction in blocks:
        if (template_name, abstraction) in seen:
            continue
        seen.add((template_name, abstraction))

        try:
            source = _yab._generate(template_name, abstraction, {})
        except Exception as exc:  # noqa: BLE001 - report and continue with other blocks
            print(f"  skipped '{template_name}:{abstraction}': {exc}", file=sys.stderr)
            continue

        _inject(target, source, template_name, abstraction)
        print(f"  updated '{template_name}' ({abstraction}) block in {target}")

    return 0


def _print_template_versions() -> int:
    """Print each registered template's version, for `yab update` with no target."""
    print("\nTemplate versions:\n")
    for name in sorted(_yab._registry.list_templates()):
        info = _yab._registry.get(name)
        meta = _load_metadata(info)
        version = meta.get("version", "unknown")
        print(f"  {name:<20} {version}")
    print("\nRun 'pip install --upgrade yab' to pull in newer templates.")
    return 0