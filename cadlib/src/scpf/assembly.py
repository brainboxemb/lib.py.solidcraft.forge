"""Provide the Assembly compilation facade over semantic design IR.

Inputs: authored ModelInstance/Assembly values at the public compilation boundary.
Outputs: backend compilation results after all geometry, configuration and
drawing/exploded presentation cross the same semantic design boundary.
Lifecycle: Active semantic compilation facade; backend lowering owns native details.
"""

from .frontend.model_assembly import Assembly
from .frontend.model_components import ModelInstance
from .assembly_ir import AssemblyIR
from .backends.solidcraft.assembly import (
    compile_ir_with_dependencies as _compile_assembly_ir_core_with_dependencies,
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


def _compile_assembly_with_dependencies(value, name):
    """Compile all Assembly authoring through persisted semantic design IR."""
    from .backends import get_backend
    from .ir import normalize_design

    return get_backend("solidcraft").compile_design(
        normalize_design(value),
        name,
    )


__all__ = [
    "compile_assembly",
    "compile_assembly_ir",
    "compile_assembly_ir_with_dependencies",
]
