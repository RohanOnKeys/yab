"""
End-to-end test for image_classifier template.

Verifies that the generated template:
- Has valid Python syntax
- Can be imported successfully
- Creates a valid torch.nn.Module
- Can perform a forward pass with correct output shape
"""

import ast
import tempfile
from pathlib import Path

import pytest
import torch

import yab


def _generate_template_source(template_name: str, abstraction: str = "raw", **params):
    """Helper function to generate template source code."""
    from yab.core.renderer import TemplateRenderer
    from yab.core.formatter import CodeFormatter
    from yab.core.template_registry import TemplateRegistry
    from yab._defaults import with_defaults as _with_defaults

    _TEMPLATES_DIR = Path(yab.__file__).parent / "templates"
    _registry = TemplateRegistry(_TEMPLATES_DIR)
    _renderer = TemplateRenderer()
    _formatter = CodeFormatter()

    template_info = _registry.get(template_name)
    template_path = template_info.directory / f"{abstraction}.py.j2"
    merged_params = _with_defaults(template_name, params)
    context = {"template_name": template_name, **merged_params}
    source = _renderer.render(template_path, context)
    return _formatter.format(source)


def test_image_classifier_raw_template():
    """Test that image_classifier raw template generates executable code."""
    # Generate the template source
    source = _generate_template_source("image_classifier", num_classes=10)

    # Verify the generated source has valid Python syntax
    try:
        ast.parse(source)
    except SyntaxError as e:
        pytest.fail(f"Generated source has invalid Python syntax: {e}")

    # Write to a temporary file for import testing
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir_path = Path(tmpdir)
        module_path = tmpdir_path / "generated_image_classifier.py"
        module_path.write_text(source)

        # Import the generated module dynamically
        import sys
        import importlib.util

        spec = importlib.util.spec_from_file_location(
            "generated_image_classifier", module_path
        )
        module = importlib.util.module_from_spec(spec)
        sys.modules["generated_image_classifier"] = module
        spec.loader.exec_module(module)

        # Verify the model is a torch.nn.Module
        assert hasattr(module, "model")
        assert isinstance(module.model, torch.nn.Module)

        # Verify model parameters are created
        assert sum(p.numel() for p in module.model.parameters()) > 0

        # Create a fake image tensor (batch_size=2, channels=3, 224x224)
        batch_size = 2
        input_channels = 3
        image_size = 224
        dummy_input = torch.randn(batch_size, input_channels, image_size, image_size)

        # Run a forward pass
        module.model.eval()
        with torch.no_grad():
            output = module.model(dummy_input)

        # Verify output shape: (batch_size, num_classes)
        assert output.shape == (batch_size, 10), f"Expected shape (2, 10), got {output.shape}"

        # Verify no unresolved template placeholders
        assert "{{" not in source
        assert "}}" not in source


def test_image_classifier_deterministic_forward_pass():
    """Test that forward pass is deterministic with fixed random seed."""
    # Generate with fixed seed
    source = _generate_template_source("image_classifier", num_classes=10, seed=42)

    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir_path = Path(tmpdir)
        module_path = tmpdir_path / "generated_image_classifier.py"
        module_path.write_text(source)

        import importlib.util
        import sys

        spec = importlib.util.spec_from_file_location(
            "generated_image_classifier_2", module_path
        )
        module = importlib.util.module_from_spec(spec)
        sys.modules["generated_image_classifier_2"] = module
        spec.loader.exec_module(module)

        # Set torch seed for deterministic forward pass
        torch.manual_seed(42)
        dummy_input = torch.randn(1, 3, 224, 224)

        module.model.eval()
        with torch.no_grad():
            output1 = module.model(dummy_input)

        # Same seed, same input should produce same output
        torch.manual_seed(42)
        dummy_input = torch.randn(1, 3, 224, 224)

        with torch.no_grad():
            output2 = module.model(dummy_input)

        assert torch.allclose(output1, output2), "Forward pass is not deterministic"


def test_image_classifier_custom_parameters():
    """Test image_classifier with custom parameters."""
    source = _generate_template_source(
        "image_classifier", num_classes=5, input_channels=1, image_size=[128, 128]
    )

    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir_path = Path(tmpdir)
        module_path = tmpdir_path / "generated_image_classifier_custom.py"
        module_path.write_text(source)

        import importlib.util
        import sys

        spec = importlib.util.spec_from_file_location(
            "generated_image_classifier_custom", module_path
        )
        module = importlib.util.module_from_spec(spec)
        sys.modules["generated_image_classifier_custom"] = module
        spec.loader.exec_module(module)

        # Verify model is created
        assert isinstance(module.model, torch.nn.Module)

        # Create dummy input with custom dimensions
        dummy_input = torch.randn(2, 1, 128, 128)

        module.model.eval()
        with torch.no_grad():
            output = module.model(dummy_input)

        # Verify output shape matches custom num_classes
        assert output.shape == (2, 5), f"Expected shape (2, 5), got {output.shape}"
