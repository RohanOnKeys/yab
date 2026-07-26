import pytest
from pathlib import Path

from yab.core.injector import inject, UnsupportedTargetError


def test_inject_python_script(tmp_path: Path):
    """Test high-level injection into a Python script."""
    file_path = tmp_path / "test.py"
    inject(file_path, "print('hello script')", "t1", "full")
    assert "print('hello script')" in file_path.read_text()


def test_inject_notebook(tmp_path: Path):
    """Test high-level injection into a Jupyter notebook."""
    file_path = tmp_path / "test.ipynb"
    inject(file_path, "print('hello notebook')", "t1", "full")
    assert file_path.exists()


def test_inject_unsupported_type(tmp_path: Path):
    """Test injection with an unsupported file extension."""
    file_path = tmp_path / "test.txt"
    with pytest.raises(UnsupportedTargetError, match="unsupported file type '.txt'"):
        inject(file_path, "print('hello')", "t1", "full")
