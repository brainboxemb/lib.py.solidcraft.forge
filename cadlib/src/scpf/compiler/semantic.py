"""Boundary-only dispatch for already-normalized semantic designs."""


def compile_semantic_design_with_dependencies(
    design,
    name: str,
    *,
    backend: str = "solidcraft",
):
    """Pass one semantic design unchanged to the selected backend adapter."""
    from ..backends import get_backend

    return get_backend(backend).compile_design(design, name)


_compile_semantic_design_with_dependencies = (
    compile_semantic_design_with_dependencies
)
