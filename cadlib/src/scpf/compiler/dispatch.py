"""Compatibility compiler facade over the semantic design pipeline."""
from ..core import Shape


def compile_model_with_dependencies(shape: Shape, name: str):
    """Compile one public Shape through semantic IR and SolidCraft backend."""
    if not isinstance(shape, Shape):
        raise TypeError("compile_model requires a Shape")

    from ..backends import get_backend
    from ..ir import normalize_design

    return get_backend("solidcraft").compile_design(
        normalize_design(shape),
        name,
    )


_compile_model_with_dependencies = compile_model_with_dependencies
