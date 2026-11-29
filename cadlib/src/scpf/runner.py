"""Execute a trusted SCPF model and compile it through Forge semantic IR.

A script may end with an explicit model call such as Plate(). If the file
instead defines exactly one public class with build(), that class is used as
the root model automatically. This lets reusable component source files run
standalone without a launcher or duplicate model definition.

Within build() or a final model function, a last geometry expression acts as
an implicit return. No show() or main() is required.
"""
import ast
from dataclasses import dataclass
from pathlib import Path
import warnings

from . import core, cadmath
from .compiler import ModelError
from .core import Shape
from .model_objects import (
    Assembly,
    DrawingDimension,
    DrawingNote,
    DrawingRevision,
    DrawingView,
    ModelInstance,
    Placement,
)
from .frontend.sketch import Sketch
from .frontend.model_factories import (
    _design_object,
    _model_factory,
    _model_function,
    assembly,
    component,
)
from .source_loader import _model_import_context, _prepare_model_source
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


@dataclass(frozen=True)
class _EvaluatedScript:
    """Trusted authored result before semantic/backend compilation."""

    name: str
    result: object
    built: object | None
    warn_parameters: bool


def _evaluate_script(path: str | Path) -> _EvaluatedScript:
    """Execute one trusted SCPF source through the normal authoring loader only."""
    prepared = _prepare_model_source(path)
    path = prepared.path
    syntax = prepared.syntax
    last = prepared.last
    name = prepared.name
    definition = prepared.definition
    model_classes = prepared.model_classes
    context = {
        "__name__": "__scpf_model__",
        "__file__": str(path.resolve()),
        "dataclass": dataclass,
        "Box": core.Box,
        "Cylinder": core.Cylinder,
        "Cone": core.Cone,
        "Hole": core.Hole,
        "CounterboreHole": core.CounterboreHole,
        "CountersinkHole": core.CountersinkHole,
        "ThreadedHole": core.ThreadedHole,
        "Lip": core.Lip,
        "SnapFit": core.SnapFit,
        "Boss": core.Boss,
        "Rest": core.Rest,
        "Depth": core.Depth,
        "Sphere": core.Sphere,
        "Polygon2D": core.Polygon2D,
        "Rectangle2D": core.Rectangle2D,
        "RoundedRectangle2D": core.RoundedRectangle2D,
        "Circle2D": core.Circle2D,
        "SlotCenterToCenter2D": core.SlotCenterToCenter2D,
        "SlotOverall2D": core.SlotOverall2D,
        "SlotCenterPoint2D": core.SlotCenterPoint2D,
        "SlotArcThreePoint2D": core.SlotArcThreePoint2D,
        "SlotArcCenter2D": core.SlotArcCenter2D,
        "Text2D": core.Text2D,
        "Edges": core.Edges,
        "Faces": core.Faces,
        "Anchor": core.Anchor,
        "AnchorFrame": core.AnchorFrame,
        "AnchorTopology": core.AnchorTopology,
        "Axis": core.Axis,
        "AxisLine": core.AxisLine,
        "Shape": core.Shape,
        "Parameter": core.Parameter,
        "cadmath": cadmath,
        "CENTER": core.CENTER,
        "TOP": core.TOP,
        "BOTTOM": core.BOTTOM,
        "LEFT": core.LEFT,
        "RIGHT": core.RIGHT,
        "FRONT": core.FRONT,
        "BACK": core.BACK,
        "Placement": Placement,
        "DrawingView": DrawingView,
        "DrawingNote": DrawingNote,
        "DrawingRevision": DrawingRevision,
        "DrawingDimension": DrawingDimension,
        "up": core.up,
        "down": core.down,
        "left": core.left,
        "right": core.right,
        "front": core.front,
        "back": core.back,
        "half": core.half,
        "midpoint": core.midpoint,
        "pv": core.pv,
        "X": core.X,
        "Y": core.Y,
        "Z": core.Z,
        "Sketch": Sketch,
        "feature": core.feature,
        "component": component,
        "assembly": assembly,
    }
    built = None
    with _model_import_context(path):
        exec(compile(syntax, str(path), "exec"), context)

        root_object = context.get(name)
        root_component_class = getattr(
            root_object, "_scpf_component_class", None
        )
        root_assembly_class = getattr(
            root_object, "_scpf_assembly_class", None
        )
        root_is_class = isinstance(root_object, type)
        root_is_component = root_component_class is not None
        root_is_assembly = root_assembly_class is not None
        for class_name in model_classes:
            if class_name == name:
                continue
            model_object = context[class_name]
            if (
                getattr(model_object, "_scpf_component_class", None) is not None
                or getattr(model_object, "_scpf_assembly_class", None) is not None
            ):
                continue
            context[class_name] = _model_factory(model_object)

        if isinstance(definition, ast.FunctionDef):
            context[name] = _model_function(context[name])
            result = eval(
                compile(ast.Expression(body=last.value), str(path), "eval"),
                context,
            )
        elif root_is_class or root_is_component:
            root_has_placement = any(
                keyword.arg == "placement"
                for keyword in last.value.keywords
            )
            if root_has_placement:
                raise ModelError(
                    "root component placement requires the identity-aware "
                    "occurrence executor; this foundational capability is not "
                    "qualified yet"
                )
            root_class = (
                root_object if root_is_class else root_component_class
            )
            constructor = ast.Call(
                func=ast.Name(id="_scpf_design_object", ctx=ast.Load()),
                args=[
                    ast.Name(id="_scpf_root_class", ctx=ast.Load()),
                    *last.value.args,
                ],
                keywords=last.value.keywords,
            )
            context["_scpf_design_object"] = _design_object
            context["_scpf_root_class"] = root_class
            ast.fix_missing_locations(constructor)
            built = eval(
                compile(ast.Expression(body=constructor), str(path), "eval"),
                context,
            )
            result = built.result
        elif root_is_assembly:
            constructor = ast.Call(
                func=ast.Name(id="_scpf_design_object", ctx=ast.Load()),
                args=[
                    ast.Name(id="_scpf_root_assembly_class", ctx=ast.Load()),
                    *last.value.args,
                ],
                keywords=last.value.keywords,
            )
            context["_scpf_design_object"] = _design_object
            context["_scpf_root_assembly_class"] = root_assembly_class
            ast.fix_missing_locations(constructor)
            built = eval(
                compile(ast.Expression(body=constructor), str(path), "eval"),
                context,
            )
            result = built.result
        else:
            raise SyntaxError(
                f"the last call must use a defined function/class or "
                f"an imported model/component/assembly: {name}"
            )

    if not isinstance(result, (Shape, ModelInstance, Assembly)):
        raise TypeError(f"{name}() must produce CAD geometry or an assembly")
    return _EvaluatedScript(
        name=name,
        result=result,
        built=built,
        warn_parameters=root_is_class or root_is_component or root_is_assembly,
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
