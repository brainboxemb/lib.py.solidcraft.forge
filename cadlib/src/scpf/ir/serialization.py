"""Own deterministic versioned persistence of Forge semantic designs.

Inputs: ModelIR, AssemblyIR and ConfiguredDesignIR with backend-neutral values
only. Frontend Parameter/Expression instances may still occur as scalar leaves
in the current in-memory IR.
Outputs: stable JSON envelopes and decoded semantic-design objects. Persisted
documents encode semantic parameter identity/value and typed scalar-expression
trees without frontend object identity, backend/native ids or implementation
module paths; decoding rehydrates current scalar compatibility values.
Lifecycle: Active persistence owner; historical ModelIR-v1 entrypoints remain
strict compatibility wrappers.
"""
from __future__ import annotations

from dataclasses import fields
import json
from math import isfinite

from ..frontend.scalars import Expression, Parameter
from ..scalar_ir import (
    ScalarBinaryIR,
    ScalarFunctionIR,
    ScalarLiteralIR,
    ScalarParameterRefIR,
    ScalarPowerIR,
    ScalarUnaryIR,
    scalar_parameter_names,
)
from .base import (
    BoundOffsetIR,
    BoxIR,
    ConeIR,
    CylinderIR,
    FeaturePlacementIR,
    ParameterIR,
    PlacementIR,
    SphereIR,
)
from .body import BooleanIR, LegacyShapeIR, ShellIR, TaperIR, TranslationIR
from .presentation import AppearanceAssignmentIR, MaterialAssignmentIR
from .configuration import (
    ConfigurationIR,
    ConfigurationRowIR,
    ConfiguredDesignIR,
    FeatureRefIR,
    ModelIR,
    NamedFeatureIR,
    ParameterCellIR,
    ParameterColumnIR,
    ParameterDriveIR,
    SuppressionColumnIR,
)
from .features import (
    BossFeatureIR,
    CircularPatternIR,
    HoleIR,
    LipFeatureIR,
    PlasticFeatureIR,
    RectangularPatternIR,
    RestFeatureIR,
    SnapFitFeatureIR,
)
from .operations import (
    AnchoredCylinderIR,
    AxisLineIR,
    ChamferIR,
    DirectionPairEdgeSetIR,
    ExplicitEdgePicksIR,
    ExtrudeIR,
    FaceBoundaryIR,
    FaceSetIR,
    FilletIR,
    ParallelEdgeSetIR,
    ProfileEdgeSetIR,
    RevolveIR,
    SolidTransformIR,
)
from .profiles import (
    CircleProfileIR,
    PolygonProfileIR,
    RectangleProfileIR,
    RegionIR,
    RoundedRectangleProfileIR,
    SlotProfileIR,
)
from .sheet_metal import (
    SheetBaseIR,
    SheetContourFlangeIR,
    SheetEdgeFlangeIR,
    SheetFoldIR,
    SheetFeatureIR,
    SheetHemIR,
    SheetPathFlangeIR,
    SheetPerforateIR,
    SheetRuleIR,
)
from .sketch import (
    PlaneIR,
    SketchChainIR,
    SketchChainSegmentIR,
    SketchCoordinateDimensionIR,
    SketchEntityGraphIR,
    SketchEntityRefIR,
    SketchIR,
    SketchLengthDimensionIR,
    SketchLineIR,
    SketchMirrorIR,
    SketchMovePointsIR,
    SketchOrientationConstraintIR,
    SketchPointIR,
    SketchRectangularPatternIR,
    SketchRelationsIR,
    SketchSupportIR,
    TextEntityIR,
)

SEMANTIC_IR_FORMAT = "scpf-semantic-ir"
SEMANTIC_IR_VERSION = 1

SEMANTIC_DESIGN_FORMAT = "scpf-semantic-design"
SEMANTIC_DESIGN_VERSION = 1


class SemanticIRSerializationError(ValueError):
    """Raised when a value cannot cross the canonical semantic-IR boundary."""


_NODE_TYPES = (
    ScalarLiteralIR,
    ScalarParameterRefIR,
    ScalarUnaryIR,
    ScalarBinaryIR,
    ScalarPowerIR,
    ScalarFunctionIR,
    ParameterIR,
    BoundOffsetIR,
    BoxIR,
    CylinderIR,
    ConeIR,
    SphereIR,
    FeaturePlacementIR,
    PlacementIR,
    CircleProfileIR,
    RectangleProfileIR,
    RoundedRectangleProfileIR,
    SlotProfileIR,
    PolygonProfileIR,
    RegionIR,
    PlaneIR,
    SketchPointIR,
    SketchLineIR,
    SketchOrientationConstraintIR,
    SketchLengthDimensionIR,
    SketchCoordinateDimensionIR,
    SketchRelationsIR,
    SketchSupportIR,
    SketchIR,
    SketchChainSegmentIR,
    SketchChainIR,
    TextEntityIR,
    SketchEntityRefIR,
    SketchRectangularPatternIR,
    SketchMirrorIR,
    SketchMovePointsIR,
    SketchEntityGraphIR,
    AnchoredCylinderIR,
    AxisLineIR,
    ParallelEdgeSetIR,
    DirectionPairEdgeSetIR,
    ProfileEdgeSetIR,
    ExplicitEdgePicksIR,
    FaceSetIR,
    FaceBoundaryIR,
    ExtrudeIR,
    RevolveIR,
    SolidTransformIR,
    FilletIR,
    ChamferIR,
    HoleIR,
    LipFeatureIR,
    SnapFitFeatureIR,
    BossFeatureIR,
    RestFeatureIR,
    PlasticFeatureIR,
    RectangularPatternIR,
    CircularPatternIR,
    SheetRuleIR,
    SheetBaseIR,
    SheetContourFlangeIR,
    SheetFoldIR,
    SheetFeatureIR,
    SheetEdgeFlangeIR,
    SheetHemIR,
    SheetPathFlangeIR,
    SheetPerforateIR,
    TranslationIR,
    TaperIR,
    BooleanIR,
    ShellIR,
    AppearanceAssignmentIR,
    MaterialAssignmentIR,
    FeatureRefIR,
    NamedFeatureIR,
    ParameterColumnIR,
    ParameterDriveIR,
    SuppressionColumnIR,
    ParameterCellIR,
    ConfigurationRowIR,
    ConfigurationIR,
    ModelIR,
)
_TYPES_BY_TAG = {node_type.__name__: node_type for node_type in _NODE_TYPES}
_TAG_BY_TYPE = {node_type: tag for tag, node_type in _TYPES_BY_TAG.items()}


def _declared_parameters(model: ModelIR) -> dict[str, ParameterIR]:
    found = {}
    for parameter in model.parameters:
        if parameter.name in found:
            raise SemanticIRSerializationError(
                f"duplicate semantic parameter {parameter.name!r}"
            )
        found[parameter.name] = parameter
    return found


def _encode_scalar(value, declared):
    if isinstance(value, Parameter):
        semantic = declared.get(value.name)
        if semantic is None:
            raise SemanticIRSerializationError(
                f"scalar parameter {value.name!r} is not declared by ModelIR"
            )
        if semantic.value != value.value:
            raise SemanticIRSerializationError(
                f"scalar parameter {value.name!r} disagrees with ModelIR value"
            )
        return {
            "$scalar": "parameter",
            "name": value.name,
        }

    if isinstance(value, Expression):
        if value.scalar_ir is None:
            raise SemanticIRSerializationError(
                "semantic IR cannot serialize compatibility-only expression text"
            )
        names = tuple(parameter.name for parameter in value.parameters)
        if names != scalar_parameter_names(value.scalar_ir):
            raise SemanticIRSerializationError(
                "Expression parameter dependencies disagree with scalar IR"
            )
        for parameter in value.parameters:
            semantic = declared.get(parameter.name)
            if semantic is None or semantic.value != parameter.value:
                raise SemanticIRSerializationError(
                    f"expression parameter {parameter.name!r} is not declared consistently"
                )
        if not isfinite(value.value):
            raise SemanticIRSerializationError(
                "semantic scalar expression current value must be finite"
            )
        return {
            "$scalar": "expression",
            "authored": value.expression,
            "current": value.value,
            "parameters": list(names),
            "semantic": _encode(value.scalar_ir, declared),
        }
    return None


def _encode(value, declared):
    if isinstance(value, LegacyShapeIR):
        raise SemanticIRSerializationError(
            "LegacyShapeIR cannot cross the canonical semantic-IR boundary"
        )

    scalar = _encode_scalar(value, declared)
    if scalar is not None:
        return scalar

    if isinstance(value, SketchRelationsIR):
        payload = {
            field.name: _encode(getattr(value, field.name), declared)
            for field in fields(value)
            if field.name != "authored" or value.authored
        }
        return {
            "$type": "SketchRelationsIR",
            "fields": payload,
        }

    if isinstance(value, ConfigurationIR):
        payload = {
            field.name: _encode(getattr(value, field.name), declared)
            for field in fields(value)
            if field.name != "drives" or value.drives
        }
        return {
            "$type": "ConfigurationIR",
            "fields": payload,
        }

    value_type = type(value)
    tag = _TAG_BY_TYPE.get(value_type)
    if tag is not None:
        return {
            "$type": tag,
            "fields": {
                field.name: _encode(getattr(value, field.name), declared)
                for field in fields(value)
            },
        }

    if value is None or isinstance(value, (str, bool)):
        return value
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if not isfinite(value):
            raise SemanticIRSerializationError(
                "semantic IR numbers must be finite"
            )
        return value
    if isinstance(value, (tuple, list)):
        return [_encode(item, declared) for item in value]
    if isinstance(value, dict):
        if any(not isinstance(key, str) for key in value):
            raise SemanticIRSerializationError(
                "semantic IR mappings require string keys"
            )
        return {
            key: _encode(item, declared)
            for key, item in value.items()
        }

    raise SemanticIRSerializationError(
        f"unsupported semantic IR value {type(value).__name__}"
    )


def serialize_model_ir(model: ModelIR) -> dict:
    """Return one deterministic JSON-compatible document for typed ModelIR."""
    if not isinstance(model, ModelIR):
        raise TypeError("semantic IR serialization requires ModelIR")
    declared = _declared_parameters(model)
    return {
        "format": SEMANTIC_IR_FORMAT,
        "version": SEMANTIC_IR_VERSION,
        "model": _encode(model, declared),
    }


def dumps_model_ir(model: ModelIR) -> str:
    """Serialize ModelIR using the canonical human-reviewable JSON spelling."""
    return (
        json.dumps(
            serialize_model_ir(model),
            indent=2,
            sort_keys=True,
            allow_nan=False,
        )
        + "\n"
    )


def _require_exact_keys(value, expected, label):
    if not isinstance(value, dict):
        raise SemanticIRSerializationError(f"{label} must be an object")
    actual = set(value)
    expected = set(expected)
    if actual != expected:
        raise SemanticIRSerializationError(
            f"{label} fields must be exactly {sorted(expected)!r}"
        )


def _decode_scalar(value, parameters):
    kind = value.get("$scalar")
    if kind == "parameter":
        _require_exact_keys(value, {"$scalar", "name"}, "parameter scalar")
        name = value["name"]
        try:
            return parameters[name]
        except (KeyError, TypeError) as exc:
            raise SemanticIRSerializationError(
                f"scalar references undeclared parameter {name!r}"
            ) from exc

    if kind == "expression":
        _require_exact_keys(
            value,
            {
                "$scalar",
                "authored",
                "current",
                "parameters",
                "semantic",
            },
            "expression scalar",
        )
        authored = value["authored"]
        current = value["current"]
        names = value["parameters"]
        if not isinstance(authored, str) or not authored:
            raise SemanticIRSerializationError(
                "expression scalar authored text must be non-empty"
            )
        if (
            isinstance(current, bool)
            or not isinstance(current, (int, float))
            or not isfinite(current)
        ):
            raise SemanticIRSerializationError(
                "expression scalar current value must be finite numeric"
            )
        if (
            not isinstance(names, list)
            or any(not isinstance(name, str) for name in names)
            or len(set(names)) != len(names)
        ):
            raise SemanticIRSerializationError(
                "expression scalar parameters must be unique names"
            )
        try:
            dependencies = tuple(parameters[name] for name in names)
        except KeyError as exc:
            raise SemanticIRSerializationError(
                f"expression references undeclared parameter {exc.args[0]!r}"
            ) from exc
        semantic = _decode(value["semantic"], parameters)
        if not isinstance(
            semantic,
            (
                ScalarLiteralIR,
                ScalarParameterRefIR,
                ScalarUnaryIR,
                ScalarBinaryIR,
                ScalarPowerIR,
                ScalarFunctionIR,
            ),
        ):
            raise SemanticIRSerializationError(
                "expression semantic value must be scalar expression IR"
            )
        if tuple(names) != scalar_parameter_names(semantic):
            raise SemanticIRSerializationError(
                "expression parameter dependencies disagree with scalar IR"
            )
        return Expression(
            current,
            authored,
            dependencies,
            semantic,
        )

    raise SemanticIRSerializationError(
        f"unknown semantic scalar kind {kind!r}"
    )


def _decode_node(value, parameters):
    tag = value.get("$type")
    try:
        node_type = _TYPES_BY_TAG[tag]
    except (KeyError, TypeError) as exc:
        raise SemanticIRSerializationError(
            f"unknown semantic IR node type {tag!r}"
        ) from exc
    if node_type is ModelIR:
        raise SemanticIRSerializationError(
            "nested ModelIR is not part of semantic IR format v1"
        )

    _require_exact_keys(value, {"$type", "fields"}, f"{tag} node")
    payload = value["fields"]
    expected = tuple(field.name for field in fields(node_type))
    if node_type.__name__ == "AssemblyIR":
        optional_defaults = {
            "drawings": (),
            "exploded_views": (),
            "exploded_display": None,
            "exploded_display_set": False,
        }
        required = set(expected) - set(optional_defaults)
        supplied = set(payload)
        if not required <= supplied <= set(expected):
            raise SemanticIRSerializationError(
                "AssemblyIR fields must contain the core v1 assembly contract "
                "plus optional presentation fields"
            )
        kwargs = {
            field.name: (
                optional_defaults[field.name]
                if field.name not in payload
                else _decode_design_value(payload[field.name])
            )
            for field in fields(node_type)
        }
    elif node_type is ConfigurationIR:
        allowed = (
            set(expected),
            set(expected) - {"drives"},
        )
        if not any(set(payload) == fields_set for fields_set in allowed):
            raise SemanticIRSerializationError(
                "ConfigurationIR fields must match the v1 table contract"
            )
        kwargs = {
            field.name: (
                ()
                if field.name == "drives" and field.name not in payload
                else _decode(payload[field.name], parameters)
            )
            for field in fields(node_type)
        }
    elif node_type is SketchRelationsIR:
        allowed = (
            set(expected),
            set(expected) - {"authored"},
        )
        if not any(set(payload) == fields_set for fields_set in allowed):
            raise SemanticIRSerializationError(
                "SketchRelationsIR fields must match the v1 relation contract"
            )
        kwargs = {
            field.name: (
                False
                if field.name == "authored" and field.name not in payload
                else _decode(payload[field.name], parameters)
            )
            for field in fields(node_type)
        }
    else:
        _require_exact_keys(payload, expected, f"{tag} fields")
        kwargs = {
            field.name: _decode(payload[field.name], parameters)
            for field in fields(node_type)
        }
    try:
        return node_type(**kwargs)
    except (TypeError, ValueError) as exc:
        raise SemanticIRSerializationError(
            f"invalid {tag} semantic IR: {exc}"
        ) from exc


def _decode(value, parameters):
    if isinstance(value, dict):
        if "$scalar" in value:
            return _decode_scalar(value, parameters)
        if "$type" in value:
            return _decode_node(value, parameters)
        return {
            key: _decode(item, parameters)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return tuple(_decode(item, parameters) for item in value)
    if value is None or isinstance(value, (str, bool)):
        return value
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if not isfinite(value):
            raise SemanticIRSerializationError(
                "semantic IR numbers must be finite"
            )
        return value
    raise SemanticIRSerializationError(
        f"unsupported JSON semantic IR value {type(value).__name__}"
    )


def deserialize_model_ir(document: dict) -> ModelIR:
    """Rehydrate a typed ModelIR from one canonical semantic-IR document."""
    _require_exact_keys(
        document,
        {"format", "version", "model"},
        "semantic IR document",
    )
    if document["format"] != SEMANTIC_IR_FORMAT:
        raise SemanticIRSerializationError(
            f"unsupported semantic IR format {document['format']!r}"
        )
    if document["version"] != SEMANTIC_IR_VERSION:
        raise SemanticIRSerializationError(
            f"unsupported semantic IR version {document['version']!r}"
        )

    model = document["model"]
    if not isinstance(model, dict) or model.get("$type") != "ModelIR":
        raise SemanticIRSerializationError(
            "semantic IR document root must be ModelIR"
        )
    _require_exact_keys(model, {"$type", "fields"}, "ModelIR node")
    payload = model["fields"]
    expected = tuple(field.name for field in fields(ModelIR))
    _require_exact_keys(payload, expected, "ModelIR fields")

    raw_parameters = payload["parameters"]
    if not isinstance(raw_parameters, list):
        raise SemanticIRSerializationError(
            "ModelIR parameters must be an array"
        )
    parameters = tuple(_decode(item, {}) for item in raw_parameters)
    if any(not isinstance(item, ParameterIR) for item in parameters):
        raise SemanticIRSerializationError(
            "ModelIR parameters must contain ParameterIR nodes"
        )
    if len({item.name for item in parameters}) != len(parameters):
        raise SemanticIRSerializationError(
            "ModelIR parameter names must be unique"
        )
    rehydrated = {
        item.name: Parameter(item.name, item.value)
        for item in parameters
    }

    try:
        return ModelIR(
            root=_decode(payload["root"], rehydrated),
            parameters=parameters,
            configuration=_decode(payload["configuration"], rehydrated),
            named_features=_decode(payload["named_features"], rehydrated),
        )
    except (TypeError, ValueError) as exc:
        raise SemanticIRSerializationError(
            f"invalid ModelIR semantic IR: {exc}"
        ) from exc


def _reject_json_constant(value):
    raise SemanticIRSerializationError(
        f"semantic IR JSON contains non-finite value {value!r}"
    )


def loads_model_ir(text: str) -> ModelIR:
    """Parse canonical JSON and rehydrate one typed ModelIR."""
    if not isinstance(text, str):
        raise TypeError("semantic IR JSON must be text")
    try:
        document = json.loads(
            text,
            parse_constant=_reject_json_constant,
        )
    except SemanticIRSerializationError:
        raise
    except (TypeError, ValueError) as exc:
        raise SemanticIRSerializationError(
            f"invalid semantic IR JSON: {exc}"
        ) from exc
    return deserialize_model_ir(document)




# Generic semantic-design persistence.
#
# The historical ModelIR serializer above remains the strict v1 compatibility
# contract. The design envelope adds AssemblyIR/ConfiguredDesignIR without
# flattening component-local parameter scopes into one global namespace.


def _design_node_types():
    from ..assembly_ir import (
        AnchorFrameIR,
        AnchorTopologyIR,
        AnchorReferenceIR,
        OccurrencePlacementIR,
        ComponentDefinitionIR,
        ComponentFeatureRefIR,
        OccurrenceIR,
        RelationshipIR,
        AssemblyAnchorIR,
        DrawingViewIR,
        DrawingNoteIR,
        DrawingRevisionIR,
        DrawingDimensionIR,
        ComponentDrawingIR,
        ExplodedMoveIR,
        ExplodedViewIR,
        AssemblyIR,
    )
    return (
        *_NODE_TYPES,
        AnchorFrameIR,
        AnchorTopologyIR,
        AnchorReferenceIR,
        OccurrencePlacementIR,
        ComponentDefinitionIR,
        ComponentFeatureRefIR,
        OccurrenceIR,
        RelationshipIR,
        AssemblyAnchorIR,
        DrawingViewIR,
        DrawingNoteIR,
        DrawingRevisionIR,
        DrawingDimensionIR,
        ComponentDrawingIR,
        ExplodedMoveIR,
        ExplodedViewIR,
        AssemblyIR,
        ConfiguredDesignIR,
    )


def _design_type_maps():
    node_types = _design_node_types()
    by_tag = {node_type.__name__: node_type for node_type in node_types}
    return by_tag, {node_type: tag for tag, node_type in by_tag.items()}


def _encode_design_scalar(value):
    if isinstance(value, Parameter):
        return {
            "$design_scalar": "parameter",
            "name": value.name,
            "value": value.value,
        }
    if isinstance(value, Expression):
        if value.scalar_ir is None:
            raise SemanticIRSerializationError(
                "semantic design cannot serialize compatibility-only expression text"
            )
        names = tuple(parameter.name for parameter in value.parameters)
        if names != scalar_parameter_names(value.scalar_ir):
            raise SemanticIRSerializationError(
                "Expression parameter dependencies disagree with scalar IR"
            )
        if not isfinite(value.value):
            raise SemanticIRSerializationError(
                "semantic scalar expression current value must be finite"
            )
        return {
            "$design_scalar": "expression",
            "authored": value.expression,
            "current": value.value,
            "parameters": [
                {"name": parameter.name, "value": parameter.value}
                for parameter in value.parameters
            ],
            "semantic": _encode_design_value(value.scalar_ir),
        }
    return None


def _encode_design_value(value):
    if isinstance(value, LegacyShapeIR):
        raise SemanticIRSerializationError(
            "LegacyShapeIR cannot cross the canonical semantic-design boundary"
        )

    # A nested ModelIR owns its own parameter namespace. Reuse the established
    # ModelIR encoder so duplicate names in different component definitions do
    # not collide.
    if isinstance(value, ModelIR):
        return _encode(value, _declared_parameters(value))

    scalar = _encode_design_scalar(value)
    if scalar is not None:
        return scalar

    if isinstance(value, SketchRelationsIR):
        payload = {
            field.name: _encode_design_value(getattr(value, field.name))
            for field in fields(value)
            if field.name != "authored" or value.authored
        }
        return {
            "$type": "SketchRelationsIR",
            "fields": payload,
        }

    if isinstance(value, ConfigurationIR):
        payload = {
            field.name: _encode_design_value(getattr(value, field.name))
            for field in fields(value)
            if field.name != "drives" or value.drives
        }
        return {
            "$type": "ConfigurationIR",
            "fields": payload,
        }

    from ..assembly_ir import AssemblyIR
    if isinstance(value, AssemblyIR):
        omitted_defaults = {
            "drawings": (),
            "exploded_views": (),
            "exploded_display": None,
            "exploded_display_set": False,
        }
        payload = {
            field.name: _encode_design_value(getattr(value, field.name))
            for field in fields(value)
            if (
                field.name not in omitted_defaults
                or getattr(value, field.name) != omitted_defaults[field.name]
            )
        }
        return {
            "$type": "AssemblyIR",
            "fields": payload,
        }

    _by_tag, tag_by_type = _design_type_maps()
    value_type = type(value)
    tag = tag_by_type.get(value_type)
    if tag is not None:
        return {
            "$type": tag,
            "fields": {
                field.name: _encode_design_value(getattr(value, field.name))
                for field in fields(value)
            },
        }

    if value is None or isinstance(value, (str, bool)):
        return value
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if not isfinite(value):
            raise SemanticIRSerializationError(
                "semantic design numbers must be finite"
            )
        return value
    if isinstance(value, (tuple, list)):
        return [_encode_design_value(item) for item in value]
    if isinstance(value, dict):
        if any(not isinstance(key, str) for key in value):
            raise SemanticIRSerializationError(
                "semantic design mappings require string keys"
            )
        return {
            key: _encode_design_value(item)
            for key, item in value.items()
        }

    raise SemanticIRSerializationError(
        f"unsupported semantic design value {type(value).__name__}"
    )


def serialize_semantic_design(design) -> dict:
    """Return one versioned document for ModelIR, AssemblyIR or configured IR."""
    from ..assembly_ir import AssemblyIR

    if not isinstance(design, (ModelIR, AssemblyIR, ConfiguredDesignIR)):
        raise TypeError(
            "semantic design serialization requires ModelIR, AssemblyIR "
            "or ConfiguredDesignIR"
        )
    return {
        "format": SEMANTIC_DESIGN_FORMAT,
        "version": SEMANTIC_DESIGN_VERSION,
        "design": _encode_design_value(design),
    }


def dumps_semantic_design(design) -> str:
    """Serialize one backend-neutral semantic compiler input."""
    return (
        json.dumps(
            serialize_semantic_design(design),
            indent=2,
            sort_keys=True,
            allow_nan=False,
        )
        + "\n"
    )


def _decode_design_scalar(value):
    kind = value.get("$design_scalar")
    if kind == "parameter":
        _require_exact_keys(
            value,
            {"$design_scalar", "name", "value"},
            "design parameter scalar",
        )
        try:
            return Parameter(value["name"], value["value"])
        except (TypeError, ValueError) as exc:
            raise SemanticIRSerializationError(
                f"invalid semantic design parameter: {exc}"
            ) from exc

    if kind == "expression":
        _require_exact_keys(
            value,
            {
                "$design_scalar",
                "authored",
                "current",
                "parameters",
                "semantic",
            },
            "design expression scalar",
        )
        authored = value["authored"]
        current = value["current"]
        raw_parameters = value["parameters"]
        if not isinstance(authored, str) or not authored:
            raise SemanticIRSerializationError(
                "design expression authored text must be non-empty"
            )
        if (
            isinstance(current, bool)
            or not isinstance(current, (int, float))
            or not isfinite(current)
        ):
            raise SemanticIRSerializationError(
                "design expression current value must be finite numeric"
            )
        if not isinstance(raw_parameters, list):
            raise SemanticIRSerializationError(
                "design expression parameters must be an array"
            )
        parameters = []
        names = []
        for raw in raw_parameters:
            _require_exact_keys(raw, {"name", "value"}, "design expression parameter")
            try:
                parameter = Parameter(raw["name"], raw["value"])
            except (TypeError, ValueError) as exc:
                raise SemanticIRSerializationError(
                    f"invalid design expression parameter: {exc}"
                ) from exc
            if parameter.name in names:
                raise SemanticIRSerializationError(
                    "design expression parameter names must be unique"
                )
            names.append(parameter.name)
            parameters.append(parameter)
        semantic = _decode_design_value(value["semantic"])
        if not isinstance(
            semantic,
            (
                ScalarLiteralIR,
                ScalarParameterRefIR,
                ScalarUnaryIR,
                ScalarBinaryIR,
                ScalarPowerIR,
                ScalarFunctionIR,
            ),
        ):
            raise SemanticIRSerializationError(
                "design expression semantic value must be scalar expression IR"
            )
        if tuple(names) != scalar_parameter_names(semantic):
            raise SemanticIRSerializationError(
                "design expression dependencies disagree with scalar IR"
            )
        return Expression(
            current,
            authored,
            tuple(parameters),
            semantic,
        )

    raise SemanticIRSerializationError(
        f"unknown semantic design scalar kind {kind!r}"
    )


def _decode_model_node_from_design(value):
    return deserialize_model_ir(
        {
            "format": SEMANTIC_IR_FORMAT,
            "version": SEMANTIC_IR_VERSION,
            "model": value,
        }
    )


def _decode_design_node(value):
    tag = value.get("$type")
    by_tag, _tag_by_type = _design_type_maps()
    try:
        node_type = by_tag[tag]
    except (KeyError, TypeError) as exc:
        raise SemanticIRSerializationError(
            f"unknown semantic design node type {tag!r}"
        ) from exc

    if node_type is ModelIR:
        return _decode_model_node_from_design(value)

    _require_exact_keys(value, {"$type", "fields"}, f"{tag} node")
    payload = value["fields"]
    expected = tuple(field.name for field in fields(node_type))
    from ..assembly_ir import AssemblyIR
    if node_type is AssemblyIR:
        optional_defaults = {
            "drawings": (),
            "exploded_views": (),
            "exploded_display": None,
            "exploded_display_set": False,
        }
        required = set(expected) - set(optional_defaults)
        supplied = set(payload)
        if not required <= supplied <= set(expected):
            raise SemanticIRSerializationError(
                "AssemblyIR fields must contain the core v1 assembly contract "
                "plus optional presentation fields"
            )
        kwargs = {
            field.name: (
                optional_defaults[field.name]
                if field.name not in payload
                else _decode_design_value(payload[field.name])
            )
            for field in fields(node_type)
        }
    elif node_type is ConfigurationIR:
        allowed = (
            set(expected),
            set(expected) - {"drives"},
        )
        if not any(set(payload) == fields_set for fields_set in allowed):
            raise SemanticIRSerializationError(
                "ConfigurationIR fields must match the v1 table contract"
            )
        kwargs = {
            field.name: (
                ()
                if field.name == "drives" and field.name not in payload
                else _decode_design_value(payload[field.name])
            )
            for field in fields(node_type)
        }
    elif node_type is SketchRelationsIR:
        allowed = (
            set(expected),
            set(expected) - {"authored"},
        )
        if not any(set(payload) == fields_set for fields_set in allowed):
            raise SemanticIRSerializationError(
                "SketchRelationsIR fields must match the v1 relation contract"
            )
        kwargs = {
            field.name: (
                False
                if field.name == "authored" and field.name not in payload
                else _decode_design_value(payload[field.name])
            )
            for field in fields(node_type)
        }
    else:
        _require_exact_keys(payload, expected, f"{tag} fields")
        kwargs = {
            field.name: _decode_design_value(payload[field.name])
            for field in fields(node_type)
        }
    try:
        return node_type(**kwargs)
    except (TypeError, ValueError) as exc:
        raise SemanticIRSerializationError(
            f"invalid {tag} semantic design: {exc}"
        ) from exc


def _decode_design_value(value):
    if isinstance(value, dict):
        if "$design_scalar" in value:
            return _decode_design_scalar(value)
        if "$scalar" in value:
            raise SemanticIRSerializationError(
                "model-scoped scalar cannot appear outside ModelIR"
            )
        if "$type" in value:
            return _decode_design_node(value)
        return {
            key: _decode_design_value(item)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return tuple(_decode_design_value(item) for item in value)
    if value is None or isinstance(value, (str, bool)):
        return value
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if not isfinite(value):
            raise SemanticIRSerializationError(
                "semantic design numbers must be finite"
            )
        return value
    raise SemanticIRSerializationError(
        f"unsupported JSON semantic design value {type(value).__name__}"
    )


def deserialize_semantic_design(document: dict):
    """Rehydrate one versioned semantic compiler input."""
    _require_exact_keys(
        document,
        {"format", "version", "design"},
        "semantic design document",
    )
    if document["format"] != SEMANTIC_DESIGN_FORMAT:
        raise SemanticIRSerializationError(
            f"unsupported semantic design format {document['format']!r}"
        )
    if document["version"] != SEMANTIC_DESIGN_VERSION:
        raise SemanticIRSerializationError(
            f"unsupported semantic design version {document['version']!r}"
        )
    design = _decode_design_value(document["design"])
    from ..assembly_ir import AssemblyIR
    if not isinstance(design, (ModelIR, AssemblyIR, ConfiguredDesignIR)):
        raise SemanticIRSerializationError(
            "semantic design root must be ModelIR, AssemblyIR or ConfiguredDesignIR"
        )
    return design


def loads_semantic_design(text: str):
    """Parse canonical JSON and rehydrate one semantic compiler input."""
    if not isinstance(text, str):
        raise TypeError("semantic design JSON must be text")
    try:
        document = json.loads(
            text,
            parse_constant=_reject_json_constant,
        )
    except SemanticIRSerializationError:
        raise
    except (TypeError, ValueError) as exc:
        raise SemanticIRSerializationError(
            f"invalid semantic design JSON: {exc}"
        ) from exc
    return deserialize_semantic_design(document)

__all__ = [
    "SEMANTIC_IR_FORMAT",
    "SEMANTIC_IR_VERSION",
    "SEMANTIC_DESIGN_FORMAT",
    "SEMANTIC_DESIGN_VERSION",
    "SemanticIRSerializationError",
    "deserialize_model_ir",
    "dumps_model_ir",
    "loads_model_ir",
    "serialize_model_ir",
    "deserialize_semantic_design",
    "dumps_semantic_design",
    "loads_semantic_design",
    "serialize_semantic_design",
]
