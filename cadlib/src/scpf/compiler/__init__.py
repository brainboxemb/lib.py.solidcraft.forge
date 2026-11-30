"""Stable compiler facade over Forge semantic IR and native backends."""
from ..frontend.shape import Shape
from .errors import ModelError, require_positive, _require_positive
from .dispatch import compile_model_with_dependencies, _compile_model_with_dependencies
from .semantic import (
    compile_semantic_design_with_dependencies,
    _compile_semantic_design_with_dependencies,
)


def compile_model(shape: Shape, name: str) -> dict:
    """Compile one Shape through Forge semantic IR to SolidCraft commands."""
    return compile_model_with_dependencies(shape, name)[0]


__all__ = ["ModelError", "compile_model"]
