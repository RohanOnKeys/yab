import ast
import subprocess
import sys
from pathlib import Path

import pytest

import yab
from yab.core.template_registry import TemplateNotFoundError
from yab import InvalidAbstractionError


# We use 'image_classifier' as our representative template for integration testing.
# It is expected to support full, partial, and raw abstractions.
TEMPLATE_NAME = "image_classifier"
PARAMS = {"num_classes": 10}


def test_yab_use_full():
    """Verify yab.use() works for 'full' abstraction and returns a built object."""
    obj = yab.use(TEMPLATE_NAME, type="full", **PARAMS)
    assert obj is not None


def test_yab_use_partial():
    """Verify yab.use() works for 'partial' abstraction."""
    obj = yab.use(TEMPLATE_NAME, type="partial", **PARAMS)
    assert obj is not None
    # Partial usually returns a tuple of components, or an object containing them.
    # We just ensure it built successfully without raising errors.


def test_yab_use_raw():
    """Verify yab.use() works for 'raw' abstraction."""
    obj = yab.use(TEMPLATE_NAME, type="raw", **PARAMS)
    assert obj is not None


def test_yab_use_invalid_template():
    """Verify yab.use() raises TemplateNotFoundError for invalid templates."""
    with pytest.raises(TemplateNotFoundError):
        yab.use("this_template_does_not_exist", type="full", **PARAMS)


def test_yab_use_invalid_abstraction():
    """Verify yab.use() raises InvalidAbstractionError for invalid abstraction types."""
    with pytest.raises(InvalidAbstractionError):
        yab.use(TEMPLATE_NAME, type="invalid_type", **PARAMS)


def test_yab_write_generates_file_successfully(tmp_path: Path):
    """
    Verify yab.write() correctly renders, formats, and injects code into the calling file.
    Because yab.write() writes to the file that called it, we run this in a subprocess
    to avoid modifying the test file itself.
    """
    script_path = tmp_path / "test_write.py"
    
    # Create a simple python script that calls yab.write()
    script_path.write_text(
        "import yab\n"
        f"yab.write('{TEMPLATE_NAME}', type='full', num_classes=10)\n"
    )
    
    # Execute the script
    result = subprocess.run([sys.executable, str(script_path)], capture_output=True, text=True)
    assert result.returncode == 0, f"Script failed: {result.stderr}"
    
    content = script_path.read_text()
    
    # Generated file exists (we just read it)
    assert content.strip() != ""
    
    # Existing generated code is updated correctly (contains YAB markers)
    marker_begin = f"# --- YAB:BEGIN [{TEMPLATE_NAME}:full] ---"
    marker_end = f"# --- YAB:END [{TEMPLATE_NAME}:full] ---"
    assert marker_begin in content
    assert marker_end in content
    
    # Generated file contains valid Python syntax
    try:
        ast.parse(content)
    except SyntaxError as e:
        pytest.fail(f"Generated code contains invalid Python syntax: {e}")
        
    # No unresolved Jinja placeholders remain
    assert "{{" not in content
    assert "}}" not in content
    assert "{%" not in content
    assert "%}" not in content


def test_yab_write_updates_existing_code(tmp_path: Path):
    """Verify that repeated calls to yab.write() update the block instead of duplicating it."""
    script_path = tmp_path / "test_update.py"
    
    # Script with two yab.write calls for the same template
    script_path.write_text(
        "import yab\n"
        f"yab.write('{TEMPLATE_NAME}', type='full', num_classes=10)\n"
        f"yab.write('{TEMPLATE_NAME}', type='full', num_classes=10)\n"
    )
    
    result = subprocess.run([sys.executable, str(script_path)], capture_output=True, text=True)
    assert result.returncode == 0, f"Script failed: {result.stderr}"
    
    content = script_path.read_text()
    
    # There should only be one block, not two
    marker_begin = f"# --- YAB:BEGIN [{TEMPLATE_NAME}:full] ---"
    assert content.count(marker_begin) == 1


def test_yab_write_invalid_template(tmp_path: Path):
    """Verify yab.write() fails on invalid template name."""
    script_path = tmp_path / "test_invalid_template.py"
    script_path.write_text(
        "import yab\n"
        "yab.write('this_template_does_not_exist', type='full', num_classes=10)\n"
    )
    result = subprocess.run([sys.executable, str(script_path)], capture_output=True, text=True)
    assert result.returncode != 0
    assert "TemplateNotFoundError" in result.stderr


def test_yab_write_invalid_abstraction(tmp_path: Path):
    """Verify yab.write() fails on invalid abstraction type."""
    script_path = tmp_path / "test_invalid_abs.py"
    script_path.write_text(
        "import yab\n"
        f"yab.write('{TEMPLATE_NAME}', type='invalid_type', num_classes=10)\n"
    )
    result = subprocess.run([sys.executable, str(script_path)], capture_output=True, text=True)
    assert result.returncode != 0
    assert "InvalidAbstractionError" in result.stderr
