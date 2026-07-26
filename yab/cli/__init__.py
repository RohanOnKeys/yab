"""
YAB command-line interface.

Installing this package registers a ``yab`` console script (see the
``[project.scripts]`` table in ``pyproject.toml``), backed by `main()`
in this package. It exposes the same template generation the Python
API provides, without requiring a Python session:

    yab use classifier                 # print rendered source to stdout
    yab write classifier train.py      # inject/update a block in a file
    yab init classifier train.py       # scaffold a brand-new file
    yab list                           # show every registered template
    yab types [classifier]             # show abstraction levels
    yab update [train.py]              # refresh existing YAB blocks
    yab version                        # print the installed YAB version

Run ``yab <command> --help`` for a given subcommand's full options.
"""

from __future__ import annotations

from .main import build_parser, main

__all__ = ["main", "build_parser"]