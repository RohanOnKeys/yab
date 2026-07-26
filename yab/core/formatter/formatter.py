"""
Code Formatter for YAB.

This module provides the CodeFormatter class, which cleans up generated
source strings using Black and Ruff before they reach the caller or are
written to disk.
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

import black


class FormattingError(Exception):
    """Raised when generated code cannot be formatted."""

    pass


class CodeFormatter:
    """Formats generated Python source using Black and Ruff."""

    def __init__(self, line_length: int = 88):
        """
        Initialize the code formatter.

        Args:
            line_length: Maximum line length to pass to Black.
        """
        self.line_length = line_length
        self._black_mode = black.Mode(line_length=line_length)

    def format(self, source: str) -> str:
        """
        Format a Python source string.

        Runs Black first for consistent styling, then Ruff with --fix
        for import sorting and lint-level cleanups. If either tool is
        unavailable or fails, the best available version of the source
        is returned rather than raising, since formatting is a
        best-effort polish step and should never block code generation.

        Args:
            source: Raw, unformatted Python source code.

        Returns:
            Formatted Python source code as a string.
        """
        formatted = self._run_black(source)
        formatted = self._run_ruff(formatted)
        return formatted

    def _run_black(self, source: str) -> str:
        """Run Black on the source string, falling back to the input on failure."""
        try:
            return black.format_str(source, mode=self._black_mode)
        except Exception:
            return source

    def _run_ruff(self, source: str) -> str:
        """Run `ruff check --fix` on the source via a temp file."""
        try:
            with tempfile.TemporaryDirectory() as tmp_dir:
                tmp_path = Path(tmp_dir) / "generated.py"
                tmp_path.write_text(source)

                subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "ruff",
                        "check",
                        "--fix",
                        "--exit-zero",
                        "--line-length",
                        str(self.line_length),
                        str(tmp_path),
                    ],
                    capture_output=True,
                    timeout=15,
                )

                return tmp_path.read_text()
        except Exception:
            return source
