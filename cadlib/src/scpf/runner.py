"""Execute a trusted SCPF model and compile it through Forge semantic IR.

A script may end with an explicit model call such as Plate(). If the file
instead defines exactly one public class with build(), that class is used as
the root model automatically. This lets reusable component source files run
standalone without a launcher or duplicate model definition.

Within build() or a final model function, a last geometry expression acts as
an implicit return. No show() or main() is required.
"""
from pathlib import Path
import warnings

from .compiler import ModelError
from .core import Shape
from .model_objects import Assembly, ModelInstance
from .frontend.model_factories import assembly, component
from .source_loader import _evaluate_script
from .backends import get_backend
from .ir import normalize_design


class ModelParameterWarning(UserWarning):
    """Warn that an editable model parameter lost a native CAD dependency.

    Use when:
        Tooling wants to detect parameters that became concrete Python values or
        are only partly associative in the generated SolidCraft model.

    Limits:
        This is a warning category, not an exception. The preferred fix is to
        preserve the symbolic relationship or mark an intentional build-time
        input with a leading underscore.
    """


def _warn_missing_model_parameters(
    parameters,
    dependencies,
    *,
    context="model",
    pv_parameters=(),
    backend_name="SolidCraft",
):
    """Warn from actual emitted dependencies and explicit user pv() reads."""
    native = set(dependencies)
    concrete_reads = set(pv_parameters)

    for name, _ in parameters:
        if name in concrete_reads:
            if name in native:
                detail = (
                    "remains a native dependency, but pv() also consumes its "
                    f"current Python value. Changing the {backend_name} "
                    "parameter may therefore update only part of the model."
                )
            else:
                detail = (
                    f"has no native {backend_name} dependency and pv() "
                    "consumes its current Python value."
                )
            warnings.warn(
                f"{context} parameter {name!r} {detail} Preserve the symbolic "
                "value wherever native associativity is required, or rename "
                f"it to _{name} if it is intentionally Forge/build-time.",
                ModelParameterWarning,
                stacklevel=3,
            )
        elif name not in native:
            warnings.warn(
                f"{context} parameter {name!r} has no native {backend_name} "
                "dependency; publishing a parameter alone does not make model "
                "geometry or placement associative. Preserve the symbolic "
                f"value, or rename it to _{name} if it is intentionally "
                "Forge/build-time.",
                ModelParameterWarning,
                stacklevel=3,
            )


def _compile_assembly_result(value, name, backend_adapter):
    """Compile one assembly through semantic IR, except presentation-only state."""
    assembly = Assembly((value,)) if isinstance(value, ModelInstance) else value
    if not isinstance(assembly, Assembly):
        raise TypeError("assembly result must contain reusable model instances")

    has_presentation = bool(
        assembly.drawings
        or assembly.exploded_views
        or assembly.exploded_display_set
    )
    if has_presentation:
        if backend_adapter.id != "solidcraft":
            raise ModelError(
                f"{backend_adapter.display_name} backend does not support "
                "Forge assembly presentation state"
            )
        # Presentation is the one intentional compatibility exception because
        # drawings/exploded state is not represented in AssemblyIR yet. The
        # compatibility facade normalizes/validates the core AssemblyIR first.
        from .assembly import _compile_assembly_with_dependencies
        return _compile_assembly_with_dependencies(assembly, name)

    return backend_adapter.compile_design(
        normalize_design(value),
        name,
    )


def run_script(path: str | Path, *, backend: str = "solidcraft") -> dict:
    """Execute a trusted SCPF model source file and return its command document.

    Parameters:
        path: Path to the trusted Python model source file.
        backend: Native lowering backend. Model evaluation and Forge IR
            normalization are backend-independent. "solidcraft" is the stable
            default; "mitcad" is experimental and intentionally incomplete.

    Use when:
        Programmatic tooling needs the same model-loading/root-selection and
        compilation behaviour as the SCPF CLI.

    Limits:
        The source is executed as trusted Python. A file must either end in an
        explicit root model call or define exactly one unambiguous public model
        class with build().

    Example:
        document = run_script("models/panel/scpf/model.py")
    """
    backend_adapter = get_backend(backend)
    evaluated = _evaluate_script(path)
    result = evaluated.result
    name = evaluated.name

    if isinstance(result, Shape):
        document, dependencies = backend_adapter.compile_design(
            normalize_design(result),
            name,
        )
    else:
        document, dependencies = _compile_assembly_result(
            result,
            name,
            backend_adapter,
        )

    if evaluated.warn_parameters:
        _warn_missing_model_parameters(
            evaluated.built.parameters,
            dependencies,
            context=name,
            pv_parameters=evaluated.built.pv_parameters,
            backend_name=backend_adapter.display_name,
        )
    return document
