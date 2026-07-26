import pytest
import nbformat
from pathlib import Path

from yab.core.injector.notebook_writer import NotebookWriter, NotebookWriteError


@pytest.fixture
def writer() -> NotebookWriter:
    """Fixture providing a fresh NotebookWriter instance."""
    return NotebookWriter()


def test_inject_into_new_notebook(writer: NotebookWriter, tmp_path: Path):
    """Test injecting code into a new notebook."""
    file_path = tmp_path / "new_notebook.ipynb"

    writer.write(file_path, "print('hello new notebook')", "test_template", "full")

    notebook = nbformat.read(file_path, as_version=4)
    assert len(notebook.cells) == 1
    assert notebook.cells[0].source == "print('hello new notebook')"
    assert notebook.cells[0].metadata.yab.template == "test_template"
    assert notebook.cells[0].metadata.yab.abstraction == "full"


def test_update_existing_yab_cell(writer: NotebookWriter, tmp_path: Path):
    """Test updating an existing YAB cell in a notebook."""
    file_path = tmp_path / "update_notebook.ipynb"

    # First write
    writer.write(file_path, "print('first')", "test_template", "full")

    # Second write
    writer.write(file_path, "print('second')", "test_template", "full")

    notebook = nbformat.read(file_path, as_version=4)
    assert len(notebook.cells) == 1
    assert notebook.cells[0].source == "print('second')"


def test_preserve_user_created_cells(writer: NotebookWriter, tmp_path: Path):
    """Test preserving user-created cells alongside the injected cell."""
    file_path = tmp_path / "preserve_cells.ipynb"

    # Create a notebook with a user cell
    nb = nbformat.v4.new_notebook()
    nb.cells.append(nbformat.v4.new_code_cell(source="x = 10"))
    nbformat.write(nb, file_path)

    # Inject YAB cell
    writer.write(file_path, "print('yab')", "test_template", "full")

    notebook = nbformat.read(file_path, as_version=4)
    assert len(notebook.cells) == 2
    # The new cell should be prepended
    assert notebook.cells[0].source == "print('yab')"
    assert notebook.cells[1].source == "x = 10"


def test_preserve_notebook_metadata(writer: NotebookWriter, tmp_path: Path):
    """Test that existing notebook metadata is preserved."""
    file_path = tmp_path / "preserve_metadata.ipynb"

    nb = nbformat.v4.new_notebook()
    nb.metadata["custom_user_meta"] = "metadata_value"
    nbformat.write(nb, file_path)

    writer.write(file_path, "print('yab')", "test_template", "full")

    notebook = nbformat.read(file_path, as_version=4)
    assert notebook.metadata.get("custom_user_meta") == "metadata_value"


def test_invalid_notebook_structure(writer: NotebookWriter, tmp_path: Path):
    """Test handling of invalid notebook structure."""
    file_path = tmp_path / "invalid.ipynb"
    file_path.write_text("invalid json")

    with pytest.raises(NotebookWriteError, match="Could not read notebook"):
        writer.write(file_path, "print('hello')", "test_template", "full")


def test_permission_error_when_writing(writer: NotebookWriter, tmp_path: Path, monkeypatch):
    """Test handling of write permission errors."""
    file_path = tmp_path / "permission.ipynb"

    def mock_write(*args, **kwargs):
        raise OSError("Permission denied")

    monkeypatch.setattr(nbformat, "write", mock_write)

    with pytest.raises(NotebookWriteError, match="Could not write notebook"):
        writer.write(file_path, "print('hello')", "test_template", "full")


def test_missing_target_file_directory_error(writer: NotebookWriter, tmp_path: Path):
    """Test error handling when writing to a non-existent directory."""
    file_path = tmp_path / "missing_dir" / "test.ipynb"

    with pytest.raises(NotebookWriteError, match="Could not write notebook"):
        writer.write(file_path, "print('hello')", "test_template", "full")
