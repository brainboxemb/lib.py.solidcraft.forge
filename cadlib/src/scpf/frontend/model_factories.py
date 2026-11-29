"""Own reusable-model decorators and frontend class reflection.

Inputs: user component/assembly classes and their authored build/configuration members.
Outputs: reusable frontend definitions and Assembly authoring factories.
Lifecycle: Active frontend owner; source execution remains owned by scpf.runner.
"""

from dataclasses import dataclass, is_dataclass
from enum import Enum
import functools
import inspect

from .. import core
from ..core import (
    Expression,
    Parameter,
    Shape,
    command_value,
    parameters_in,
    _pv as pv,
)
from .model_assembly import Assembly
from .model_components import ModelDefinition, ModelInstance, Placement

@dataclass(frozen=True)
class _BuiltDesign:
    result: object
    parameters: tuple[tuple[str, float], ...]
    pv_parameters: tuple[str, ...] = ()


def _symbolic(value, name):
    """Promote numeric model inputs to named CAD parameters."""
    if isinstance(value, (float, int)) and not isinstance(value, bool):
        return Parameter(name, value)
    return value


def _model_function(function):
    """Call a function-based model with named symbolic CAD dimensions."""
    signature = inspect.signature(function)

    @functools.wraps(function)
    def wrapped(*args, **kwargs):
        bound = signature.bind(*args, **kwargs)
        bound.apply_defaults()
        for name, value in bound.arguments.items():
            bound.arguments[name] = _symbolic(value, name)
        return function(*bound.args, **bound.kwargs)

    return wrapped


def _plain_model_fields(cls):
    """Ordered numeric model/build fields, excluding UPPER_CASE constants.

    Naming is intentional:
      lower_case   -> editable native model parameter
      _lower_case  -> Forge/build-time input, never a native parameter
      UPPER_CASE   -> fixed class constant, not a model input
    """
    fields = {}
    # Base model dimensions come first; subclasses may override defaults
    # without reimplementing build(). Existing key order stays stable.
    for base in reversed(cls.__mro__):
        if base is object:
            continue
        for name, value in vars(base).items():
            if (name.startswith("__")
                    or name.isupper()
                    or not isinstance(value, (int, float))
                    or isinstance(value, bool)):
                continue
            fields[name] = value
    return list(fields.items())


def _plain_reference_fields(cls):
    """Ordered non-parametric object inputs declared with a None default.

    These values are passed through to build() unchanged. They are intended
    for assembly/component references such as an already-built WoodFrame and
    never become SolidCraft parameters.
    """
    fields = {}
    for base in reversed(cls.__mro__):
        if base is object:
            continue
        for name, value in vars(base).items():
            if (
                name.startswith("__")
                or name.isupper()
                or value is not None
            ):
                continue
            fields[name] = value
    return list(fields.items())


def _definition_identity_value(value, name):
    """Return one stable hashable value for a reusable component input."""
    if isinstance(value, core._DirectionSelector):
        return (
            "direction_selector",
            tuple(value.vector),
        )
    if isinstance(value, core._ProfileEdgeSelection):
        return (
            "profile_edge_selection",
            tuple(value.patterns),
            value.sides,
            value.kind,
        )
    if isinstance(value, core._AxisRef):
        return (
            "axis_ref",
            str(value),
        )
    if isinstance(value, core._BoundOffset):
        return (
            "bound_offset",
            value.axis,
            value.reference,
            _definition_identity_value(value.delta, name),
        )
    if isinstance(value, Enum):
        enum_type = type(value)
        return (
            "enum",
            enum_type.__module__,
            enum_type.__qualname__,
            value.name,
        )
    if value is None:
        return ("none",)
    if isinstance(value, bool):
        return ("bool", value)
    if isinstance(value, str):
        return ("str", value)
    if isinstance(value, (int, float)):
        return ("number", float(value))
    if isinstance(value, tuple):
        return (
            "tuple",
            tuple(
                _definition_identity_value(item, name)
                for item in value
            ),
        )
    raise TypeError(
        f"{name}: {type(value).__name__} cannot be used in reusable "
        "component definition identity; use a fixed immutable value "
        "(None, bool, number, str, Enum, Forge selector or tuple)"
    )


def _parameter_input(
    value,
    name,
    *,
    expose_local=True,
    alias=None,
    build_only=False,
):
    """Bind one input while preserving explicit parameter publication intent.

    Parent Parameter/Expression inputs always stay symbolic. Plain numeric
    child-component defaults become editable local CAD parameters only when
    explicitly exposed through component(include=...). Root-model fields call
    this path with expose_local=True. Private underscore inputs remain
    Forge/build-time inputs.
    """
    if isinstance(value, bool):
        raise TypeError(f"{name} must be a numeric model parameter")

    if build_only:
        if isinstance(value, (Parameter, Expression)):
            external = tuple((p.name, p.value) for p in parameters_in(value))
            return pv(value), value, external, (name, command_value(value)), False
        if isinstance(value, (int, float)):
            concrete = float(value)
            return concrete, concrete, (), None, True
        raise TypeError(f"{name} must be a numeric Forge/build parameter")

    # An explicit parent dependency wins over component-local publication or
    # aliases. The child keeps using the parent's native parameter/expression.
    if isinstance(value, (Parameter, Expression)):
        external = tuple((p.name, p.value) for p in parameters_in(value))
        return pv(value), value, external, (name, command_value(value)), False

    if isinstance(value, (int, float)):
        concrete = float(value)
        if alias is not None:
            parameter = Parameter(alias, concrete)
            return (
                concrete,
                parameter,
                ((alias, concrete),),
                (name, alias),
                False,
            )
        if expose_local:
            return concrete, Parameter(name, concrete), (), None, False
        return concrete, concrete, (), None, True

    raise TypeError(f"{name} must be a numeric model parameter")


def _plain_model_data(
    cls,
    *args,
    _include=None,
    _aliases=None,
    _definition_identity=False,
    **kwargs,
):
    """Instantiate a plain model and classify public vs fixed inputs."""
    fields = _plain_model_fields(cls)
    references = _plain_reference_fields(cls)
    names = [name for name, _ in fields]
    reference_names = [name for name, _ in references]
    if len(args) > len(fields):
        raise TypeError(
            f"{cls.__name__}() takes at most {len(fields)} positional model arguments"
        )

    values = dict(fields)
    reference_values = dict(references)
    assigned = set()
    for (name, _), value in zip(fields, args):
        values[name] = value
        assigned.add(name)

    for name, value in kwargs.items():
        if name in reference_values:
            if name in assigned:
                raise TypeError(
                    f"{cls.__name__}() got multiple values for input {name!r}"
                )
            reference_values[name] = value
            assigned.add(name)
            continue
        if name not in values:
            raise TypeError(
                f"{cls.__name__}() got an unexpected model input {name!r}"
            )
        if name in assigned:
            raise TypeError(
                f"{cls.__name__}() got multiple values for parameter {name!r}"
            )
        values[name] = value
        assigned.add(name)

    instance = cls()
    for name in reference_names:
        object.__setattr__(instance, name, reference_values[name])

    aliases = {} if _aliases is None else dict(_aliases)
    concrete = []
    fixed = []
    if _definition_identity:
        for name in reference_names:
            fixed.append((
                name,
                _definition_identity_value(reference_values[name], name),
            ))
    external = {}
    bindings = []
    for name in names:
        build_only = name.startswith("_")
        alias = aliases.get(name)
        expose_local = (
            not build_only
            and alias is None
            and (_include is None or name in _include)
        )
        value, symbolic, inherited, binding, is_fixed = _parameter_input(
            values[name],
            name,
            expose_local=expose_local,
            alias=alias,
            build_only=build_only,
        )
        if binding is None:
            if is_fixed:
                fixed.append((name, value))
            else:
                concrete.append((name, value))
        else:
            bindings.append(binding)
            for parameter_name, parameter_value in inherited:
                previous = external.setdefault(parameter_name, parameter_value)
                if previous != parameter_value:
                    raise ValueError(
                        f"conflicting inherited parameter {parameter_name!r}"
                    )
        object.__setattr__(instance, name, symbolic)

    return (
        instance,
        tuple(concrete),
        tuple(fixed),
        tuple(external.items()),
        tuple(bindings),
    )


def _plain_model_instance(cls, *args, **kwargs):
    """Instantiate a plain SCPF model class without requiring @dataclass."""
    return _plain_model_data(cls, *args, **kwargs)[0]


def _parameterized_instance(
    cls,
    *args,
    _include=None,
    _aliases=None,
    _definition_identity=False,
    **kwargs,
):
    """Construct one model object and classify its reusable inputs."""
    if not is_dataclass(cls):
        return _plain_model_data(
            cls,
            *args,
            _include=_include,
            _aliases=_aliases,
            _definition_identity=_definition_identity,
            **kwargs,
        )

    instance = cls(*args, **kwargs)
    aliases = {} if _aliases is None else dict(_aliases)
    signature = inspect.signature(cls)
    bound = signature.bind(*args, **kwargs)
    bound.apply_defaults()
    concrete = []
    fixed = []
    external = {}
    bindings = []
    for name, value in bound.arguments.items():
        if name not in vars(instance):
            continue
        if isinstance(value, (int, float, Parameter, Expression)) and not isinstance(value, bool):
            build_only = name.startswith("_")
            alias = aliases.get(name)
            expose_local = (
                not build_only
                and alias is None
                and (_include is None or name in _include)
            )
            number, symbolic, inherited, binding, is_fixed = _parameter_input(
                value,
                name,
                expose_local=expose_local,
                alias=alias,
                build_only=build_only,
            )
            if binding is None:
                if is_fixed:
                    fixed.append((name, number))
                else:
                    concrete.append((name, number))
            else:
                bindings.append(binding)
                for parameter_name, parameter_value in inherited:
                    previous = external.setdefault(parameter_name, parameter_value)
                    if previous != parameter_value:
                        raise ValueError(
                            f"conflicting inherited parameter {parameter_name!r}"
                        )
            object.__setattr__(instance, name, symbolic)
            continue

        if _definition_identity:
            fixed.append((
                name,
                _definition_identity_value(value, name),
            ))
    return (
        instance,
        tuple(concrete),
        tuple(fixed),
        tuple(external.items()),
        tuple(bindings),
    )



def _component_anchor_frames(instance):
    """Read optional named local attachment frames from one component model."""
    provider = getattr(instance, "anchors", None)
    if provider is None:
        return ()
    value = provider() if callable(provider) else provider
    if not isinstance(value, dict):
        raise TypeError("component anchors must be returned as a dict")

    anchors = []
    standard_names = {anchor.value for anchor in core.Anchor}
    for name, frame in value.items():
        if not isinstance(name, str) or not name.isidentifier():
            raise ValueError(
                "component anchor names must be valid Python identifiers"
            )
        if name in standard_names:
            raise ValueError(
                f"component anchor {name!r} conflicts with a standard Anchor"
            )
        if not isinstance(frame, (core.AnchorFrame, core.AnchorTopology)):
            raise TypeError(
                f"component anchor {name!r} must be an AnchorFrame "
                "or AnchorTopology"
            )
        anchors.append((name, frame))
    return tuple(anchors)


def _build_object(
    cls,
    *args,
    _include=None,
    _aliases=None,
    _definition_identity=False,
    **kwargs,
):
    """Build one user model and return its classified reusable inputs."""
    instance, concrete, fixed, external, bindings = _parameterized_instance(
        cls,
        *args,
        _include=_include,
        _aliases=_aliases,
        _definition_identity=_definition_identity,
        **kwargs,
    )
    build = getattr(instance, "build", None)
    if not callable(build):
        raise TypeError(f"{cls.__name__} must define build()")

    tracked_parameters = []
    for parameter_name, _ in concrete:
        value = getattr(instance, parameter_name, None)
        if isinstance(value, Parameter):
            tracked_parameters.append(value)

    with core._track_pv_reads(tracked_parameters) as pv_parameters:
        result = build()
        anchors = _component_anchor_frames(instance)

    return (
        result,
        concrete,
        fixed,
        external,
        bindings,
        anchors,
        tuple(sorted(pv_parameters)),
    )


def _design_object(cls, *args, **kwargs):
    """Build the root model and retain its declared native parameters."""
    result, concrete, _, _, _, _, pv_parameters = _build_object(
        cls, *args, **kwargs
    )
    if not isinstance(result, (Shape, ModelInstance, Assembly)):
        raise TypeError(
            f"{cls.__name__}.build() must finish with a Shape or assembly"
        )
    return _BuiltDesign(
        result=result,
        parameters=concrete,
        pv_parameters=pv_parameters,
    )


def _component_feature_exports(shape):
    """Collect reusable feature identity from typed authoring state."""
    from .history import ExportedFeatureShape
    from .shape import TypedShape, _legacy_shape_kind

    exports = {}

    def register(name, node):
        previous = exports.get(name)
        if previous is not None and previous is not node:
            raise ValueError(
                f"duplicate exported component feature {name!r}"
            )
        exports[name] = node

    def visit(node):
        if isinstance(node, ExportedFeatureShape):
            register(node.name, node)
            visit(node.source)
            return

        if isinstance(node, TypedShape):
            feature_name = getattr(node, "_feature_name", None)
            if isinstance(feature_name, str):
                register(feature_name, node)
            for attribute, item in vars(node).items():
                if attribute in {
                    "kind",
                    "data",
                    "_configuration",
                    "_feature_name",
                    "_feature_suppressed",
                }:
                    continue
                visit(item)
            return

        if type(node) is Shape:
            if _legacy_shape_kind(node, "exported_feature"):
                source, name = node.data
                register(name, node)
                visit(source)
                return
            if _legacy_shape_kind(node, "named_feature"):
                source, name, _suppressed = node.data
                register(name, node)
                visit(source)
                return
            visit(node.data)
            return

        if isinstance(node, dict):
            for item in node.values():
                visit(item)
            return
        if isinstance(node, (tuple, list)):
            for item in node:
                visit(item)

    visit(shape)
    return tuple(exports.items())


def _reusable_model_object(
    cls,
    *args,
    _include=(),
    _aliases=None,
    **kwargs,
):
    """Build a nested user model as a reusable component definition."""
    object_name = kwargs.pop("name", None)
    placement = kwargs.pop("placement", None)
    if placement is None:
        placement = Placement()
    elif not isinstance(placement, Placement):
        raise TypeError("component placement must be a Placement")
    if object_name is not None:
        if (
            not isinstance(object_name, str)
            or not object_name.isidentifier()
            or object_name.startswith("_")
        ):
            raise ValueError(
                "component object name must be a public Python identifier"
            )

    result, concrete, fixed, external, bindings, anchors, pv_parameters = _build_object(
        cls,
        *args,
        _include=_include,
        _aliases=_aliases,
        _definition_identity=True,
        **kwargs,
    )
    if not isinstance(result, Shape):
        raise TypeError(
            f"{cls.__name__}.build() must produce one Shape when reused as a component"
        )
    if getattr(result, "_configuration", None) is not None:
        raise TypeError(
            f"{cls.__name__}: reusable components cannot own final-model configuration"
        )
    return ModelInstance(
        ModelDefinition(
            class_name=cls.__name__,
            parameters=concrete,
            shape=result,
            fixed_inputs=fixed,
            external_parameters=external,
            input_bindings=bindings,
            anchors=anchors,
            features=_component_feature_exports(result),
        ),
        placement=placement,
        name=object_name,
        flattened_parameters=pv_parameters,
    )


def _component_include(cls, include):
    """Return explicitly published local inputs and optional shared aliases."""
    fields = {name for name, _ in _plain_model_fields(cls)}
    public_fields = {name for name in fields if not name.startswith("_")}

    if include == "*":
        return frozenset(public_fields), {}

    if isinstance(include, dict):
        aliases = dict(include)
        unknown = set(aliases) - public_fields
        if unknown:
            raise ValueError(
                f"{cls.__name__}: unknown component parameter(s): "
                + ", ".join(sorted(unknown))
            )
        for local_name, model_name in aliases.items():
            if (
                not isinstance(model_name, str)
                or not model_name.isidentifier()
                or model_name.startswith("_")
                or model_name.isupper()
            ):
                raise ValueError(
                    f"{cls.__name__}.{local_name}: shared model parameter "
                    "name must be a public lower_case Python identifier"
                )
        return frozenset(), aliases

    if isinstance(include, str):
        include = (include,)
    try:
        names = tuple(include)
    except TypeError as exc:
        raise TypeError(
            "component include must be '*', parameter names, or a mapping"
        ) from exc
    if any(not isinstance(name, str) or not name for name in names):
        raise TypeError("component include names must be non-empty text")

    unknown = set(names) - public_fields
    if unknown:
        raise ValueError(
            f"{cls.__name__}: unknown component parameter(s): "
            + ", ".join(sorted(unknown))
        )
    return frozenset(names), {}


def _model_factory(cls, include=()):
    """Replace a nested class name with a transparent reusable-model factory."""
    included, aliases = _component_include(cls, include)

    @functools.wraps(cls)
    def factory(*args, **kwargs):
        return _reusable_model_object(
            cls,
            *args,
            _include=included,
            _aliases=aliases,
            **kwargs,
        )

    factory._scpf_component_class = cls
    return factory


def component(cls=None, *, include=()):
    """Declare one reusable physical component definition.

    Parameters:
        cls: Model class whose build() returns one physical part. Omit when using @component(...) as a decorator factory.
        include: Child default parameters to publish. Use names, "*", or a mapping for renamed shared parameters.

    Use when:
        Decorate a model class whose build() result represents one reusable
        physical part. Child defaults stay fixed unless explicitly published
        with include=. Parent Parameter/Expression inputs remain symbolic.

    Limits:
        build() must produce one Shape when reused as a component.

    Example:
        @component(include=("inside_corner_radius",))
        class CornerBracket:
            pass
    """
    def decorate(model_cls):
        if not isinstance(model_cls, type) or not callable(
            getattr(model_cls, "build", None)
        ):
            raise TypeError("component() expects a model class with build()")
        return _model_factory(model_cls, include=include)

    if cls is None:
        return decorate
    return decorate(cls)

def _reusable_assembly_object(cls, *args, **kwargs):
    """Build an imported assembly class without exposing build_* helpers."""
    result, _, _, _, _, _, _ = _build_object(cls, *args, **kwargs)
    if not isinstance(result, (ModelInstance, Assembly)):
        raise TypeError(
            f"{cls.__name__}.build() must produce a component or assembly"
        )
    return result


def _assembly_factory(cls):
    @functools.wraps(cls)
    def factory(*args, **kwargs):
        return _reusable_assembly_object(cls, *args, **kwargs)
    factory._scpf_assembly_class = cls
    return factory


def assembly(cls):
    """Declare a reusable class that composes component occurrences.

    Parameters:
        cls: Model class whose build() returns a component occurrence or Assembly.

    Use when:
        Decorate a class when the class itself represents a reusable assembly
        or subassembly built from component occurrences and their relationships.

    Limits:
        build() must return a component occurrence or Assembly. The decorator
        does not itself create grouping or attachment relationships; those come
        from the objects returned by build().

    Example:
        @assembly
        class Frame:
            pass
    """
    if not isinstance(cls, type) or not callable(getattr(cls, "build", None)):
        raise TypeError("assembly() expects a model class with build()")
    return _assembly_factory(cls)



__all__ = ["component", "assembly"]
