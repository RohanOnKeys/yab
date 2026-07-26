"""
End-to-end test for tabular_classifier template.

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


def test_tabular_classifier_raw_template():
    """Test that tabular_classifier raw template generates executable code."""
    # Generate the template source
    source = _generate_template_source("tabular_classifier", input_features=10, num_classes=3)

    # Verify the generated source has valid Python syntax
    try:
        ast.parse(source)
    except SyntaxError as e:
        pytest.fail(f"Generated source has invalid Python syntax: {e}")

    # Write to a temporary file for import testing
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir_path = Path(tmpdir)
        module_path = tmpdir_path / "generated_tabular_classifier.py"
        module_path.write_text(source)

        # Import the generated module dynamically
        import sys
        import importlib.util

        spec = importlib.util.spec_from_file_location(
            "generated_tabular_classifier", module_path
        )
        module = importlib.util.module_from_spec(spec)
        sys.modules["generated_tabular_classifier"] = module
        spec.loader.exec_module(module)

        # Verify the model is a torch.nn.Module
        assert hasattr(module, "model")
        assert isinstance(module.model, torch.nn.Module)

        # Verify model parameters are created
        assert sum(p.numel() for p in module.model.parameters()) > 0

        # Create a random tabular tensor
        batch_size = 8
        input_features = 10
        dummy_input = torch.randn(batch_size, input_features)

        # Run a forward pass
        module.model.eval()
        with torch.no_grad():
            output = module.model(dummy_input)

        # Verify output shape: (batch_size, num_classes)
        assert output.shape == (batch_size, 3), f"Expected shape (8, 3), got {output.shape}"

        # Verify no unresolved template placeholders
        assert "{{" not in source
        assert "}}" not in source


def test_tabular_classifier_custom_parameters():
    """Test tabular_classifier with custom parameters."""
    source = _generate_template_source(
        "tabular_classifier",
        input_features=20,
        num_classes=5,
        hidden_dims=[256, 128, 64],
        dropout=0.2,
    )

    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir_path = Path(tmpdir)
        module_path = tmpdir_path / "generated_tabular_classifier_custom.py"
        module_path.write_text(source)

        import importlib.util
        import sys

        spec = importlib.util.spec_from_file_location(
            "generated_tabular_classifier_custom", module_path
        )
        module = importlib.util.module_from_spec(spec)
        sys.modules["generated_tabular_classifier_custom"] = module
        spec.loader.exec_module(module)

        # Verify model is created
        assert isinstance(module.model, torch.nn.Module)

        # Create dummy input with custom input_features
        batch_size = 4
        input_features = 20
        dummy_input = torch.randn(batch_size, input_features)

        module.model.eval()
        with torch.no_grad():
            output = module.model(dummy_input)

        # Verify output shape matches custom num_classes
        assert output.shape == (batch_size, 5), f"Expected shape (4, 5), got {output.shape}"


def test_tabular_classifier_deterministic_forward_pass():
    """Test that forward pass is deterministic with fixed random seed."""
    source = _generate_template_source(
        "tabular_classifier", input_features=10, num_classes=3, seed=42
    )

    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir_path = Path(tmpdir)
        module_path = tmpdir_path / "generated_tabular_classifier.py"
        module_path.write_text(source)

        import importlib.util
        import sys

        spec = importlib.util.spec_from_file_location(
            "generated_tabular_classifier_det", module_path
        )
        module = importlib.util.module_from_spec(spec)
        sys.modules["generated_tabular_classifier_det"] = module
        spec.loader.exec_module(module)

        # Set torch seed for deterministic forward pass
        torch.manual_seed(42)
        batch_size = 2
        input_features = 10
        dummy_input = torch.randn(batch_size, input_features)

        module.model.eval()
        with torch.no_grad():
            output1 = module.model(dummy_input)

        # Same seed, same input should produce same output
        torch.manual_seed(42)
        dummy_input = torch.randn(batch_size, input_features)

        with torch.no_grad():
            output2 = module.model(dummy_input)

        assert torch.allclose(output1, output2), "Forward pass is not deterministic"


def test_tabular_classifier_dataset_class():
    """Test that the TabularDataset class can be instantiated."""
    source = _generate_template_source(
        "tabular_classifier", input_features=10, num_classes=3
    )

    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir_path = Path(tmpdir)
        module_path = tmpdir_path / "generated_tabular_classifier_dataset.py"
        module_path.write_text(source)

        import importlib.util
        import sys

        spec = importlib.util.spec_from_file_location(
            "generated_tabular_classifier_dataset", module_path
        )
        module = importlib.util.module_from_spec(spec)
        sys.modules["generated_tabular_classifier_dataset"] = module
        spec.loader.exec_module(module)

        # Verify TabularDataset class exists
        assert hasattr(module, "TabularDataset")

        # Create dummy data
        import numpy as np
        num_samples = 100
        features = np.random.randn(num_samples, 10).astype(np.float32)
        labels = np.random.randint(0, 3, size=num_samples).astype(np.int64)

        # Instantiate dataset
        dataset = module.TabularDataset(features, labels)

        # Verify dataset length
        assert len(dataset) == num_samples

        # Verify dataset item retrieval
        feature, label = dataset[0]
        assert feature.shape == (10,)
        assert isinstance(label, torch.Tensor)
        assert label.item() in [0, 1, 2]


def test_tabular_classifier_iris_defaults():
    """Test tabular_classifier with Iris dataset defaults (4 features, 3 classes)."""
    source = _generate_template_source(
        "tabular_classifier", input_features=4, num_classes=3
    )

    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir_path = Path(tmpdir)
        module_path = tmpdir_path / "generated_tabular_classifier_iris.py"
        module_path.write_text(source)

        import importlib.util
        import sys

        spec = importlib.util.spec_from_file_location(
            "generated_tabular_classifier_iris", module_path
        )
        module = importlib.util.module_from_spec(spec)
        sys.modules["generated_tabular_classifier_iris"] = module
        spec.loader.exec_module(module)

        # Verify model is created
        assert isinstance(module.model, torch.nn.Module)

        # Create dummy input matching Iris dimensions
        batch_size = 5
        input_features = 4
        dummy_input = torch.randn(batch_size, input_features)

        module.model.eval()
        with torch.no_grad():
            output = module.model(dummy_input)

        # Verify output shape matches Iris classes
        assert output.shape == (batch_size, 3), f"Expected shape (5, 3), got {output.shape}"
