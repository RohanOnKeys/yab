"""
Argument parsing and entry point for the ``yab`` command-line tool.

This module wires up the subcommands documented in the project README:

    yab use classifier
    yab write classifier
    yab list
    yab types
    yab init classifier
    yab update
    yab version

Building the parser is kept separate from executing a command so that
tests can call `build_parser().parse_args([...])` directly without
going through `sys.argv` or spawning a subprocess.
"""

from __future__ import annotations

import argparse
import sys
from typing import Optional, Sequence

import yab as _yab
from yab.core.injector import (
    NotebookWriteError,
    ScriptWriteError,
    UnsupportedTargetError,
)
from yab.core.renderer import TemplateRenderError
from yab.core.template_registry import TemplateNotFoundError

from . import commands
from .params import ParamParseError

# Exceptions any subcommand can raise that should be reported as a
# clean "error: ..." message rather than a Python traceback.
_HANDLED_EXCEPTIONS = (
    ParamParseError,
    TemplateNotFoundError,
    _yab.InvalidAbstractionError,
    TemplateRenderError,
    UnsupportedTargetError,
    ScriptWriteError,
    NotebookWriteError,
)


def _add_type_argument(subparser: argparse.ArgumentParser) -> None:
    """Attach the shared ``--type/-t`` flag to a subcommand parser."""
    subparser.add_argument(
        "-t",
        "--type",
        dest="type",
        choices=("full", "partial", "raw"),
        default="full",
        help="Abstraction level to generate (default: full).",
    )


def _add_param_argument(subparser: argparse.ArgumentParser) -> None:
    """Attach the shared, repeatable ``-p/--param key=value`` flag."""
    subparser.add_argument(
        "-p",
        "--param",
        dest="param",
        action="append",
        metavar="key=value",
        help="Template parameter, e.g. -p num_classes=10. Repeatable.",
    )


def build_parser() -> argparse.ArgumentParser:
    """
    Construct the top-level ``yab`` argument parser and its subcommands.

    Returns:
        A fully configured `argparse.ArgumentParser` with one subparser
        per command (`use`, `write`, `init`, `list`, `types`, `update`,
        `version`), each with a `func` default set to its handler in
        `yab.cli.commands`.
    """
    parser = argparse.ArgumentParser(
        prog="yab",
        description="Generate and inject PyTorch training boilerplate from templates.",
    )
    subparsers = parser.add_subparsers(dest="command", metavar="command")

    # yab use <template> [-t TYPE] [-p key=value ...] [-o PATH]
    use_parser = subparsers.add_parser(
        "use",
        help="Render a template and print the generated source (or save it with -o).",
    )
    use_parser.add_argument(
        "template", help="Registered template name, e.g. classifier."
    )
    _add_type_argument(use_parser)
    _add_param_argument(use_parser)
    use_parser.add_argument(
        "-o",
        "--output",
        dest="output",
        default=None,
        help="Write the rendered source to this path instead of stdout.",
    )
    use_parser.set_defaults(func=commands.cmd_use)

    # yab write <template> [target] [-t TYPE] [-p key=value ...]
    write_parser = subparsers.add_parser(
        "write",
        help="Render a template and inject/update it in a target .py or .ipynb file.",
    )
    write_parser.add_argument(
        "template", help="Registered template name, e.g. classifier."
    )
    write_parser.add_argument(
        "target",
        nargs="?",
        default=None,
        help="File to write into (default: <template>.py in the current directory).",
    )
    _add_type_argument(write_parser)
    _add_param_argument(write_parser)
    write_parser.set_defaults(func=commands.cmd_write)

    # yab init <template> [target] [-t TYPE] [-p key=value ...] [--force]
    init_parser = subparsers.add_parser(
        "init",
        help="Scaffold a new training script from a template.",
    )
    init_parser.add_argument(
        "template", help="Registered template name, e.g. classifier."
    )
    init_parser.add_argument(
        "target",
        nargs="?",
        default=None,
        help="File to create (default: <template>.py in the current directory).",
    )
    _add_type_argument(init_parser)
    _add_param_argument(init_parser)
    init_parser.add_argument(
        "--force",
        action="store_true",
        help="Write into the target even if it already exists.",
    )
    init_parser.set_defaults(func=commands.cmd_init)

    # yab list
    list_parser = subparsers.add_parser("list", help="List every registered template.")
    list_parser.set_defaults(func=commands.cmd_list)

    # yab types [template]
    types_parser = subparsers.add_parser(
        "types",
        help="Show abstraction levels in general, or for one template.",
    )
    types_parser.add_argument(
        "template", nargs="?", default=None, help="Template name (optional)."
    )
    types_parser.set_defaults(func=commands.cmd_types)

    # yab update [target]
    update_parser = subparsers.add_parser(
        "update",
        help="Re-render existing YAB blocks in a file against current templates.",
    )
    update_parser.add_argument(
        "target",
        nargs="?",
        default=None,
        help="File containing YAB blocks to refresh (omit to check versions instead).",
    )
    update_parser.set_defaults(func=commands.cmd_update)

    # yab version
    version_parser = subparsers.add_parser(
        "version", help="Print the installed YAB version."
    )
    version_parser.set_defaults(func=commands.cmd_version)

    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    """
    Entry point for the ``yab`` console script (and ``python -m yab``).

    Args:
        argv: Command-line arguments, excluding the program name.
            Defaults to `sys.argv[1:]` when `None`.

    Returns:
        A process exit code: 0 on success, 1 on a handled YAB error or
        bad input, 2 if no subcommand was given (matching argparse's
        own convention for usage errors), or 130 on Ctrl-C.
    """
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)

    if not getattr(args, "command", None):
        parser.print_help()
        return 2

    try:
        return args.func(args)
    except _HANDLED_EXCEPTIONS as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\naborted.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())