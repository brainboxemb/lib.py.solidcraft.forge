"""Assembly compilation facade over semantic AssemblyIR.

Drawings and exploded presentation remain the one bounded legacy SolidCraft
exception because that state is not represented in AssemblyIR.
"""

from .model_objects import Assembly, ModelInstance
from .assembly_ir import AssemblyIR, normalize_assembly
from .backends.solidcraft.assembly import (
    _validate_semantic_relationships,
    compile_ir_with_dependencies as _compile_assembly_ir_core_with_dependencies,
)


def _as_assembly(value):
    """Coerce one reusable-model result to the public Assembly object."""
    if isinstance(value, ModelInstance):
        return Assembly((value,))
    if isinstance(value, Assembly):
        return value
    raise TypeError("assembly result must contain reusable model instances")


def _definition_names(assembly):
    """Assign stable component names in first-occurrence order."""
    names = {}
    class_counts = {}
    for instance in assembly.instances:
        key = instance.definition.key
        if key in names:
            continue
        base = instance.definition.class_name
        count = class_counts.get(base, 0) + 1
        class_counts[base] = count
        names[key] = base if count == 1 else f"{base} {count}"
    return names


def _compile_assembly_legacy_with_dependencies(value, name):
    """Delegate the bounded presentation exception to compiler compatibility."""
    from .compiler.legacy_assembly import (
        compile_assembly_presentation_with_dependencies,
    )
    return compile_assembly_presentation_with_dependencies(value, name)


def _compile_assembly_with_dependencies(value, name):
    """Compile Assembly authoring through semantic IR.

    Drawings and exploded views are the one remaining presentation-only
    compatibility exception because that state is not represented in AssemblyIR.
    Core geometry, relationships and configuration always use semantic design IR.
    """
    assembly = _as_assembly(value)
    has_presentation = bool(
        assembly.drawings
        or assembly.exploded_views
        or assembly.exploded_display_set
    )
    if has_presentation:
        model = normalize_assembly(assembly)
        _validate_semantic_relationships(model)
        return _compile_assembly_legacy_with_dependencies(value, name)

    from .backends import get_backend
    from .ir import normalize_design

    return get_backend("solidcraft").compile_design(
        normalize_design(value),
        name,
    )


def compile_assembly_ir_with_dependencies(model: AssemblyIR, name: str):
    """Compile already-normalized core AssemblyIR through SolidCraft."""
    return _compile_assembly_ir_core_with_dependencies(model, name)


def compile_assembly_ir(model: AssemblyIR, name: str):
    """Compile already-normalized core AssemblyIR through SolidCraft."""
    return compile_assembly_ir_with_dependencies(model, name)[0]


def compile_assembly(value, name):
    """Compile an assembly through semantic AssemblyIR to SolidCraft."""
    return _compile_assembly_with_dependencies(value, name)[0]


__all__ = [
    "compile_assembly",
    "compile_assembly_ir",
    "compile_assembly_ir_with_dependencies",
]
