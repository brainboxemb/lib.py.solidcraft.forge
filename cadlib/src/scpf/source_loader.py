"""Own trusted model-source parsing, root selection and local import isolation.

Inputs: one trusted SCPF Python source file and its model-local import context.
Outputs: evaluated root authoring result plus execution metadata for scpf.runner.
Lifecycle: Active source-loading owner; backend selection and compilation remain runner-owned.
"""

import ast
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
import sys

from . import cadmath
from .compiler import ModelError
from .frontend.features import (
    Boss,
    CounterboreHole,
    CountersinkHole,
    Hole,
    Lip,
    Rest,
    SnapFit,
    ThreadedHole,
)
from .frontend.primitives import Box, Cone, Cylinder, Sphere, Torus
from .frontend.profiles import (
    Circle2D,
    Polygon2D,
    Rectangle2D,
    RoundedRectangle2D,
    SlotArcCenter2D,
    SlotArcThreePoint2D,
    SlotCenterPoint2D,
    SlotCenterToCenter2D,
    SlotOverall2D,
    Text2D,
)
from .frontend.scalars import (
    Parameter,
    back,
    down,
    front,
    half,
    left,
    midpoint,
    pv,
    right,
    up,
)
from .frontend.selectors import (
    Anchor,
    AnchorFrame,
    AnchorTopology,
    Axis,
    AxisLine,
    BACK,
    BOTTOM,
    CENTER,
    Depth,
    Edges,
    Faces,
    FRONT,
    LEFT,
    RIGHT,
    TOP,
    X,
    Y,
    Z,
)
from .frontend.shape import Shape, feature
from .frontend.drawings import (
    DrawingDimension,
    DrawingNote,
    DrawingRevision,
    DrawingView,
)
from .frontend.model_assembly import Assembly
from .frontend.model_components import ModelInstance, Placement
from .frontend.sketch import Sketch
from .frontend.model_factories import (
    _design_object,
    _model_factory,
    _model_function,
    assembly,
    component,
)


@dataclass(frozen=True)
class _PreparedModelSource:
    path: Path
    syntax: ast.Module
    last: ast.Expr
    name: str
    definition: ast.FunctionDef | ast.ClassDef | None
    model_classes: dict[str, ast.ClassDef]

def _implicit_shape(body):
    """Turn a trailing expression into an implicit return.

    This is a deliberate SCPF model convention; do not rewrite nested
    helper methods or unrelated Python functions. Explicit return stays
    valid. A last assignment alone is not treated as a CAD result.
    """
    if body and isinstance(body[-1], ast.Expr):
        body[-1] = ast.copy_location(ast.Return(value=body[-1].value), body[-1])


def _model_local_import_names(path: Path) -> set[str]:
    """Return top-level Python import names owned beside one model.py."""

    names: set[str] = set()
    for entry in path.parent.iterdir():
        if entry == path or entry.name == "__pycache__":
            continue
        if entry.is_file():
            if (
                entry.suffix == ".py"
                and entry.stem != "__init__"
                and entry.stem.isidentifier()
            ):
                names.add(entry.stem)
            continue
        if (
            entry.is_dir()
            and entry.name.isidentifier()
            and any(child.suffix == ".py" for child in entry.rglob("*.py"))
        ):
            names.add(entry.name)
    return names


def _model_local_modules(names: set[str]) -> dict[str, object]:
    """Return currently loaded modules shadowed by model-local import names."""

    return {
        name: module
        for name, module in tuple(sys.modules.items())
        if name.partition(".")[0] in names
    }


@contextmanager
def _model_import_context(path: Path):
    """Make project-local component imports available for a model script.

    A script in `<project>/models/<slug>/scpf/model.py` may import
    `models.components.*`. This must work whether the user runs SCPF from
    the repository root or from the script's own directory.

    Only the execution of this trusted script receives these import paths.
    Imports owned beside model.py are isolated for this execution so two model
    roots may use the same local package names. The broader project root stays
    shared for imports such as models.components.*. Restore sys.path and the
    caller's pre-existing local-name modules afterwards; do not require
    user-set PYTHONPATH.
    """
    local_root = path.parent
    roots = [local_root]
    for ancestor in path.parents:
        if ancestor.name == "models":
            roots.append(ancestor.parent)
            break

    local_names = _model_local_import_names(path)
    original_modules = _model_local_modules(local_names)
    for module_name in original_modules:
        sys.modules.pop(module_name, None)

    original = sys.path[:]
    original_dont_write_bytecode = sys.dont_write_bytecode
    try:
        # Model projects often split parts and assemblies over small Python
        # modules. Keep those source trees clean: imported model modules are
        # transient build input and do not need adjacent __pycache__ files.
        sys.dont_write_bytecode = True
        for root in reversed(roots):
            folder = str(root)
            if folder in sys.path:
                sys.path.remove(folder)
            sys.path.insert(0, folder)
        yield
    finally:
        # Imports owned beside model.py are private to this run. Remove modules
        # loaded from that local namespace, then restore anything the caller
        # had loaded under the same name before run_script().
        for module_name in tuple(sys.modules):
            if module_name.partition(".")[0] in local_names:
                sys.modules.pop(module_name, None)
        sys.modules.update(original_modules)
        sys.path[:] = original
        sys.dont_write_bytecode = original_dont_write_bytecode


def _prepare_model_source(path: str | Path) -> _PreparedModelSource:
    """Parse one trusted model file and select exactly one root call."""
    path = Path(path).resolve()
    syntax = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))

    explicit_root = (
        bool(syntax.body)
        and isinstance(syntax.body[-1], ast.Expr)
        and isinstance(syntax.body[-1].value, ast.Call)
        and isinstance(syntax.body[-1].value.func, ast.Name)
    )

    if explicit_root:
        last = syntax.body.pop()
        name = last.value.func.id
    else:
        candidates = []
        for item in syntax.body:
            if not isinstance(item, ast.ClassDef) or item.name.startswith("_"):
                continue
            if any(
                isinstance(member, ast.FunctionDef) and member.name == "build"
                for member in item.body
            ):
                candidates.append(item)

        if len(candidates) != 1:
            names = ", ".join(item.name for item in candidates) or "none"
            raise SyntaxError(
                "SCPF needs an explicit final model call unless the file "
                "defines exactly one public class with build(); "
                f"candidates: {names}"
            )

        name = candidates[0].name
        last = ast.Expr(
            value=ast.Call(
                func=ast.Name(id=name, ctx=ast.Load()),
                args=[],
                keywords=[],
            )
        )
        ast.fix_missing_locations(last)

    definitions = {
        item.name: item
        for item in syntax.body
        if isinstance(item, (ast.FunctionDef, ast.ClassDef))
    }
    definition = definitions.get(name)

    if isinstance(definition, ast.FunctionDef):
        _implicit_shape(definition.body)

    model_classes = {}
    for item in syntax.body:
        if not isinstance(item, ast.ClassDef):
            continue
        build_method = next(
            (
                member
                for member in item.body
                if isinstance(member, ast.FunctionDef)
                and member.name == "build"
            ),
            None,
        )
        if build_method is not None:
            _implicit_shape(build_method.body)
            model_classes[item.name] = item

    ast.fix_missing_locations(syntax)
    return _PreparedModelSource(
        path=path,
        syntax=syntax,
        last=last,
        name=name,
        definition=definition,
        model_classes=model_classes,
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
        "Box": Box,
        "Cylinder": Cylinder,
        "Cone": Cone,
        "Hole": Hole,
        "CounterboreHole": CounterboreHole,
        "CountersinkHole": CountersinkHole,
        "ThreadedHole": ThreadedHole,
        "Lip": Lip,
        "SnapFit": SnapFit,
        "Boss": Boss,
        "Rest": Rest,
        "Depth": Depth,
        "Sphere": Sphere,
        "Torus": Torus,
        "Polygon2D": Polygon2D,
        "Rectangle2D": Rectangle2D,
        "RoundedRectangle2D": RoundedRectangle2D,
        "Circle2D": Circle2D,
        "SlotCenterToCenter2D": SlotCenterToCenter2D,
        "SlotOverall2D": SlotOverall2D,
        "SlotCenterPoint2D": SlotCenterPoint2D,
        "SlotArcThreePoint2D": SlotArcThreePoint2D,
        "SlotArcCenter2D": SlotArcCenter2D,
        "Text2D": Text2D,
        "Edges": Edges,
        "Faces": Faces,
        "Anchor": Anchor,
        "AnchorFrame": AnchorFrame,
        "AnchorTopology": AnchorTopology,
        "Axis": Axis,
        "AxisLine": AxisLine,
        "Shape": Shape,
        "Parameter": Parameter,
        "cadmath": cadmath,
        "CENTER": CENTER,
        "TOP": TOP,
        "BOTTOM": BOTTOM,
        "LEFT": LEFT,
        "RIGHT": RIGHT,
        "FRONT": FRONT,
        "BACK": BACK,
        "Placement": Placement,
        "DrawingView": DrawingView,
        "DrawingNote": DrawingNote,
        "DrawingRevision": DrawingRevision,
        "DrawingDimension": DrawingDimension,
        "up": up,
        "down": down,
        "left": left,
        "right": right,
        "front": front,
        "back": back,
        "half": half,
        "midpoint": midpoint,
        "pv": pv,
        "X": X,
        "Y": Y,
        "Z": Z,
        "Sketch": Sketch,
        "feature": feature,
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


