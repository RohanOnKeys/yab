"""
Notebook Writer for YAB.

Inserts generated code into a Jupyter notebook as a new cell, using the
notebook's own JSON model (via nbformat) rather than text patching.
YAB-generated cells carry metadata identifying their template and
abstraction, so repeated `yab.write()` calls update the matching cell
instead of duplicating it.
"""

from __future__ import annotations

from pathlib import Path

import nbformat


class NotebookWriteError(Exception):
    """Raised when generated code cannot be written into a notebook."""

    pass


class NotebookWriter:
    """Writes/updates YAB-generated cells inside a Jupyter notebook."""

    def write(
        self,
        file_path: Path,
        source: str,
        template_name: str,
        abstraction: str,
    ) -> None:
        """
        Insert or update a YAB-generated code cell in a notebook.

        Args:
            file_path: Path to the target .ipynb file.
            source: Formatted, generated Python source to insert.
            template_name: Name of the template that produced the code,
                used to identify and re-locate this cell on later writes.
            abstraction: Abstraction level ("full", "partial", or "raw"),
                also part of the cell identity.

        Raises:
            NotebookWriteError: If the notebook cannot be read/parsed
                or written back to disk.
        """
        if file_path.exists():
            try:
                notebook = nbformat.read(file_path, as_version=4)
            except Exception as exc:
                raise NotebookWriteError(
                    f"Could not read notebook {file_path}: {exc}"
                ) from exc
        else:
            notebook = nbformat.v4.new_notebook()

        new_cell = nbformat.v4.new_code_cell(source=source.rstrip())
        new_cell["metadata"]["yab"] = {
            "template": template_name,
            "abstraction": abstraction,
        }

        existing_index = self._find_existing_cell(notebook, template_name, abstraction)

        if existing_index is not None:
            notebook["cells"][existing_index] = new_cell
        else:
            notebook["cells"].insert(0, new_cell)

        try:
            nbformat.write(notebook, file_path)
        except Exception as exc:
            raise NotebookWriteError(
                f"Could not write notebook {file_path}: {exc}"
            ) from exc

    def _find_existing_cell(
        self, notebook, template_name: str, abstraction: str
    ) -> int | None:
        """Return the index of a previously-written YAB cell with matching identity, if any."""
        for index, cell in enumerate(notebook.get("cells", [])):
            yab_meta = cell.get("metadata", {}).get("yab")
            if (
                yab_meta
                and yab_meta.get("template") == template_name
                and yab_meta.get("abstraction") == abstraction
            ):
                return index
        return None
