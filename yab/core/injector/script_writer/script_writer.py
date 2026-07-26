"""
Script Writer for YAB.

Inserts generated code into an existing Python script. YAB-generated
blocks are wrapped in recognizable markers so repeated `yab.write()`
calls for the same template update the previous block in place instead
of duplicating it.
"""

from __future__ import annotations

import ast
from pathlib import Path

_MARKER_START = "# --- YAB:BEGIN [{template_name}:{abstraction}] ---"
_MARKER_END = "# --- YAB:END [{template_name}:{abstraction}] ---"


class ScriptWriteError(Exception):
    """Raised when generated code cannot be written into a script file."""

    pass


class ScriptWriter:
    """Writes/updates YAB-generated blocks inside a Python script file."""

    def write(
        self,
        file_path: Path,
        source: str,
        template_name: str,
        abstraction: str,
    ) -> None:
        """
        Insert or update a YAB-generated block in a script file.

        Args:
            file_path: Path to the target Python file.
            source: Formatted, generated Python source to insert.
            template_name: Name of the template that produced the code,
                used to identify and re-locate this block on later writes.
            abstraction: Abstraction level ("full", "partial", or "raw"),
                also part of the block identity.

        Raises:
            ScriptWriteError: If the existing file contents are not
                valid Python, or the file cannot be read/written.
        """
        start_marker = _MARKER_START.format(template_name=template_name, abstraction=abstraction)
        end_marker = _MARKER_END.format(template_name=template_name, abstraction=abstraction)
        block = f"{start_marker}\n{source.rstrip()}\n{end_marker}\n"

        existing = ""
        if file_path.exists():
            try:
                existing = file_path.read_text()
            except OSError as exc:
                raise ScriptWriteError(f"Could not read {file_path}: {exc}") from exc

            if existing.strip():
                try:
                    ast.parse(existing)
                except SyntaxError as exc:
                    raise ScriptWriteError(
                        f"{file_path} contains invalid Python and cannot be safely "
                        f"modified: {exc}"
                    ) from exc

        updated = self._replace_or_append(existing, block, start_marker, end_marker)

        try:
            file_path.write_text(updated)
        except OSError as exc:
            raise ScriptWriteError(f"Could not write {file_path}: {exc}") from exc

    def _replace_or_append(
        self, existing: str, block: str, start_marker: str, end_marker: str
    ) -> str:
        """Replace a prior YAB block with the same identity, or prepend a new one."""
        if start_marker in existing and end_marker in existing:
            start_idx = existing.index(start_marker)
            end_idx = existing.index(end_marker) + len(end_marker)
            # Consume a single trailing newline after the old block, if present,
            # so re-writes don't accumulate blank lines.
            after = existing[end_idx:]
            if after.startswith("\n"):
                after = after[1:]
            return existing[:start_idx] + block + after

        if not existing.strip():
            return block

        return block + "\n" + existing
