"""
Allows YAB's CLI to be run as ``python -m yab`` in addition to the
``yab`` console script that ``pip install`` registers on PATH — handy
in environments (some CI runners, restricted shells) where the
console script entry point isn't picked up automatically.
"""

from __future__ import annotations

import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())