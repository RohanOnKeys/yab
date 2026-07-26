"""
Public exports for the injector package.

Dispatches a generated code block to the correct writer based on
whether the calling file is a Python script or a Jupyter notebook.
"""

from pathlib import Path

from .notebook_writer import NotebookWriteError, NotebookWriter
from .script_writer import ScriptWriteError, ScriptWriter


class UnsupportedTargetError(Exception):
    """Raised when the target file type has no registered injector."""

    pass


_script_writer = ScriptWriter()
_notebook_writer = NotebookWriter()


def inject(
    file_path: Path,
    source: str,
    template_name: str,
    abstraction: str,
) -> None:
    """
    Write generated source into the target file, choosing a script or
    notebook writer based on the file extension.

    Args:
        file_path: Path to the target .py or .ipynb file.
        source: Formatted, generated Python source to insert.
        template_name: Name of the template that produced the code.
        abstraction: Abstraction level ("full", "partial", or "raw").

    Raises:
        UnsupportedTargetError: If the file extension is neither
            `.py` nor `.ipynb`.
        ScriptWriteError: If writing to a `.py` file fails.
        NotebookWriteError: If writing to a `.ipynb` file fails.
    """
    suffix = file_path.suffix

    if suffix == ".ipynb":
        _notebook_writer.write(file_path, source, template_name, abstraction)
    elif suffix == ".py":
        _script_writer.write(file_path, source, template_name, abstraction)
    else:
        raise UnsupportedTargetError(
            f"Cannot inject generated code into '{file_path}': unsupported "
            f"file type '{suffix}'. Expected '.py' or '.ipynb'."
        )


__all__ = [
    "inject",
    "UnsupportedTargetError",
    "ScriptWriteError",
    "ScriptWriter",
    "NotebookWriteError",
    "NotebookWriter",
]
