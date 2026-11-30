"""Provide the stable compiler compatibility facade over semantic design dispatch.

Inputs: supported model/design values at the historical compiler entry boundary.
Outputs: semantic backend dispatch results without owning backend lowering.
Lifecycle: Compatibility facade; new semantics belong to frontend/IR/backend owners.
"""
from ..frontend.shape import Shape


def compile_model_with_dependencies(shape: Shape, name: str):
    """Compile one public Shape through semantic IR and SolidCraft backend."""
    if not isinstance(shape, Shape):
        raise TypeError("compile_model requires a Shape")

    from ..backends import get_backend
    from ..ir import normalize_design

    try:
        design = normalize_design(shape)
    except ValueError as exc:
        from .errors import ModelError
        raise ModelError(str(exc)) from exc

    return get_backend("solidcraft").compile_design(
        design,
        name,
    )


_compile_model_with_dependencies = compile_model_with_dependencies
