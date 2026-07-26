import pytest
from pathlib import Path

from yab.core.injector.script_writer import ScriptWriter, ScriptWriteError


@pytest.fixture
def writer() -> ScriptWriter:
    """Fixture providing a fresh ScriptWriter instance."""
    return ScriptWriter()


def test_inject_into_empty_file(writer: ScriptWriter, tmp_path: Path):
    """Test injecting into a non-existent or empty script file."""
    file_path = tmp_path / "empty.py"
    writer.write(file_path, "print('hello, world')", "test_template", "full")

    content = file_path.read_text()
    assert "# --- YAB:BEGIN [test_template:full] ---" in content
    assert "print('hello, world')" in content
    assert "# --- YAB:END [test_template:full] ---" in content


def test_inject_into_existing_valid_python_file(writer: ScriptWriter, tmp_path: Path):
    """Test injecting into a valid Python file containing existing code."""
    file_path = tmp_path / "existing.py"
    file_path.write_text("x = 42\n")

    writer.write(file_path, "print('injected')", "test_template", "full")

    content = file_path.read_text()
    assert "x = 42" in content
    assert "print('injected')" in content
    assert content.startswith("print('injected')", content.find("# --- YAB:BEGIN") + 41)


def test_replace_existing_yab_block(writer: ScriptWriter, tmp_path: Path):
    """Test replacing an existing YAB block instead of duplicating it."""
    file_path = tmp_path / "replace.py"

    # First write
    writer.write(file_path, "print('first')", "test_template", "full")
    # Second write with the same template and abstraction
    writer.write(file_path, "print('second')", "test_template", "full")

    content = file_path.read_text()
    assert "print('second')" in content
    assert "print('first')" not in content
    assert content.count("# --- YAB:BEGIN [test_template:full] ---") == 1


def test_preserve_non_yab_user_code(writer: ScriptWriter, tmp_path: Path):
    """Test that existing non-YAB user code is preserved unchanged."""
    file_path = tmp_path / "preserve.py"
    initial_code = "def my_func():\n    return 42\n"
    file_path.write_text(initial_code)

    writer.write(file_path, "print('yab code')", "test_template", "full")

    content = file_path.read_text()
    assert initial_code in content
    assert "print('yab code')" in content


def test_reject_invalid_python_source(writer: ScriptWriter, tmp_path: Path):
    """Test rejecting invalid Python source before injection."""
    file_path = tmp_path / "invalid.py"
    file_path.write_text("def invalid_syntax(\n")

    with pytest.raises(ScriptWriteError, match="contains invalid Python"):
        writer.write(file_path, "print('yab code')", "test_template", "full")


def test_multiple_consecutive_writes_idempotent(writer: ScriptWriter, tmp_path: Path):
    """Test that consecutive writes with the same content are idempotent."""
    file_path = tmp_path / "idempotent.py"

    writer.write(file_path, "print('hello')", "test_template", "full")
    content1 = file_path.read_text()

    writer.write(file_path, "print('hello')", "test_template", "full")
    content2 = file_path.read_text()

    assert content1 == content2


def test_missing_yab_markers_does_not_corrupt(writer: ScriptWriter, tmp_path: Path):
    """
    Test that if only one marker is present, or if it is incomplete,
    the script handles it gracefully (appends/prepends).
    """
    file_path = tmp_path / "missing_markers.py"
    # Malformed block missing the END marker
    file_path.write_text("# --- YAB:BEGIN [test_template:full] ---\nprint('stray')\n")

    writer.write(file_path, "print('new')", "test_template", "full")

    content = file_path.read_text()
    assert "print('stray')" in content
    assert "print('new')" in content
    # Since END marker is missing, the replace logic shouldn't replace it, but rather add it again
    assert content.count("# --- YAB:BEGIN [test_template:full] ---") == 2


def test_permission_error_when_writing(writer: ScriptWriter, tmp_path: Path, monkeypatch):
    """Test raising an error on a write permission error."""
    file_path = tmp_path / "permission.py"

    def mock_write_text(*args, **kwargs):
        raise OSError("Permission denied")

    monkeypatch.setattr(Path, "write_text", mock_write_text)

    with pytest.raises(ScriptWriteError, match="Could not write"):
        writer.write(file_path, "print('hello')", "test_template", "full")


def test_missing_target_file_directory_error(writer: ScriptWriter, tmp_path: Path):
    """Test missing target file behavior (e.g., missing directory)."""
    file_path = tmp_path / "missing_dir" / "test.py"

    with pytest.raises(ScriptWriteError, match="Could not write"):
        writer.write(file_path, "print('hello')", "test_template", "full")
