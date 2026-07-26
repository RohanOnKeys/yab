"""
End-to-end test for text_classifier template.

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


def test_text_classifier_raw_template():
    """Test that text_classifier raw template generates executable code."""
    # Generate the template source
    source = _generate_template_source("text_classifier", num_classes=2)

    # Verify the generated source has valid Python syntax
    try:
        ast.parse(source)
    except SyntaxError as e:
        pytest.fail(f"Generated source has invalid Python syntax: {e}")

    # Write to a temporary file for import testing
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir_path = Path(tmpdir)
        module_path = tmpdir_path / "generated_text_classifier.py"
        module_path.write_text(source)

        # Import the generated module dynamically
        import sys
        import importlib.util

        spec = importlib.util.spec_from_file_location(
            "generated_text_classifier", module_path
        )
        module = importlib.util.module_from_spec(spec)
        sys.modules["generated_text_classifier"] = module
        spec.loader.exec_module(module)

        # Verify the model is a torch.nn.Module
        assert hasattr(module, "model")
        assert isinstance(module.model, torch.nn.Module)

        # Verify model parameters are created
        assert sum(p.numel() for p in module.model.parameters()) > 0

        # Create dummy token ids and attention masks
        batch_size = 4
        max_length = 128
        dummy_input_ids = torch.randint(0, 10000, (batch_size, max_length))
        dummy_attention_mask = torch.ones(batch_size, max_length, dtype=torch.long)

        # Run a forward pass
        module.model.eval()
        with torch.no_grad():
            output = module.model(dummy_input_ids, dummy_attention_mask)

        # Verify output shape: (batch_size, num_classes)
        assert output.shape == (batch_size, 2), f"Expected shape (4, 2), got {output.shape}"

        # Verify no unresolved template placeholders
        assert "{{" not in source
        assert "}}" not in source


def test_text_classifier_custom_parameters():
    """Test text_classifier with custom parameters."""
    source = _generate_template_source(
        "text_classifier", num_classes=4, max_length=64
    )

    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir_path = Path(tmpdir)
        module_path = tmpdir_path / "generated_text_classifier_custom.py"
        module_path.write_text(source)

        import importlib.util
        import sys

        spec = importlib.util.spec_from_file_location(
            "generated_text_classifier_custom", module_path
        )
        module = importlib.util.module_from_spec(spec)
        sys.modules["generated_text_classifier_custom"] = module
        spec.loader.exec_module(module)

        # Verify model is created
        assert isinstance(module.model, torch.nn.Module)

        # Create dummy input with custom max_length
        batch_size = 3
        max_length = 64
        dummy_input_ids = torch.randint(0, 10000, (batch_size, max_length))
        dummy_attention_mask = torch.ones(batch_size, max_length, dtype=torch.long)

        module.model.eval()
        with torch.no_grad():
            output = module.model(dummy_input_ids, dummy_attention_mask)

        # Verify output shape matches custom num_classes
        assert output.shape == (batch_size, 4), f"Expected shape (3, 4), got {output.shape}"


def test_text_classifier_tokenizer():
    """Test that the tokenizer can be instantiated and used."""
    source = _generate_template_source("text_classifier", num_classes=2)

    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir_path = Path(tmpdir)
        module_path = tmpdir_path / "generated_text_classifier_tokenizer.py"
        module_path.write_text(source)

        import importlib.util
        import sys

        spec = importlib.util.spec_from_file_location(
            "generated_text_classifier_tokenizer", module_path
        )
        module = importlib.util.module_from_spec(spec)
        sys.modules["generated_text_classifier_tokenizer"] = module
        spec.loader.exec_module(module)

        # Verify tokenizer exists
        assert hasattr(module, "tokenizer")

        # Test tokenizer on a dummy text
        dummy_text = "This is a test sentence"
        encoding = module.tokenizer(
            dummy_text,
            max_length=128,
            padding="max_length",
            truncation=True,
            return_tensors="pt"
        )

        # Verify encoding has expected keys
        assert "input_ids" in encoding
        assert "attention_mask" in encoding
        assert encoding["input_ids"].shape[1] == 128
        assert encoding["attention_mask"].shape[1] == 128


def test_text_classifier_deterministic_forward_pass():
    """Test that forward pass is deterministic with fixed random seed."""
    source = _generate_template_source("text_classifier", num_classes=2, seed=42)

    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir_path = Path(tmpdir)
        module_path = tmpdir_path / "generated_text_classifier.py"
        module_path.write_text(source)

        import importlib.util
        import sys

        spec = importlib.util.spec_from_file_location(
            "generated_text_classifier_det", module_path
        )
        module = importlib.util.module_from_spec(spec)
        sys.modules["generated_text_classifier_det"] = module
        spec.loader.exec_module(module)

        # Set torch seed for deterministic forward pass
        torch.manual_seed(42)
        batch_size = 2
        max_length = 128
        dummy_input_ids = torch.randint(0, 10000, (batch_size, max_length))
        dummy_attention_mask = torch.ones(batch_size, max_length, dtype=torch.long)

        module.model.eval()
        with torch.no_grad():
            output1 = module.model(dummy_input_ids, dummy_attention_mask)

        # Same seed, same input should produce same output
        torch.manual_seed(42)
        dummy_input_ids = torch.randint(0, 10000, (batch_size, max_length))
        dummy_attention_mask = torch.ones(batch_size, max_length, dtype=torch.long)

        with torch.no_grad():
            output2 = module.model(dummy_input_ids, dummy_attention_mask)

        assert torch.allclose(output1, output2), "Forward pass is not deterministic"
