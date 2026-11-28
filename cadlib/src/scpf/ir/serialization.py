"""Versioned JSON serialization for backend-neutral Forge semantic IR.

This module persists typed ''ModelIR'' values only. It deliberately refuses
''LegacyShapeIR'' and arbitrary Python dataclasses so the on-disk contract
cannot accidentally depend on frontend objects or implementation module paths.

Frontend ''Parameter''/''Expression'' instances still occur as scalar leaves in
the current in-memory IR. The serialized form stores only their semantic
parameter identity and typed scalar-expression tree. Deserialization rehydrates
the existing scalar compatibility objects from ''ModelIR.parameters'' so
current backends can consume the round-tripped IR unchanged.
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
from .body import BooleanIR, LegacyShapeIR, ShellIR, TranslationIR
from .configuration import (
    ConfigurationIR,
    ConfigurationRowIR,
    FeatureRefIR,
    ModelIR,
    NamedFeatureIR,
    ParameterCellIR,
    ParameterColumnIR,
    SuppressionColumnIR,
)
from .features import (
    BossFeatureIR,
    CircularPatternIR,
    HoleIR,
    LipFeatureIR,
    PlasticFeatureIR,
    PlasticFeatureSpecIR,
    RectangularPatternIR,
    RestFeatureIR,
    SnapFitFeatureIR,
)
from .operations import (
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
    SketchOrientationConstraintIR,
    SketchPointIR,
    SketchRectangularPatternIR,
    SketchRelationsIR,
    SketchSupportIR,
    TextEntityIR,
)

SEMANTIC_IR_FORMAT = "scpf-semantic-ir"
SEMANTIC_IR_VERSION = 1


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
    SketchEntityGraphIR,
    AxisLineIR,
    ParallelEdgeSetIR,
    DirectionPairEdgeSetIR,
    ProfileEdgeSetIR,
    ExplicitEdgePicksIR,
    FaceSetIR,
    FaceBoundaryIR,
    ExtrudeIR,
    RevolveIR,
    FilletIR,
    ChamferIR,
    HoleIR,
    LipFeatureIR,
    SnapFitFeatureIR,
    BossFeatureIR,
    RestFeatureIR,
    PlasticFeatureSpecIR,
    PlasticFeatureIR,
    RectangularPatternIR,
    CircularPatternIR,
    SheetRuleIR,
    SheetBaseIR,
    SheetContourFlangeIR,
    SheetFoldIR,
    SheetEdgeFlangeIR,
    SheetHemIR,
    SheetPathFlangeIR,
    SheetPerforateIR,
    TranslationIR,
    BooleanIR,
    ShellIR,
    FeatureRefIR,
    NamedFeatureIR,
    ParameterColumnIR,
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


__all__ = [
    "SEMANTIC_IR_FORMAT",
    "SEMANTIC_IR_VERSION",
    "SemanticIRSerializationError",
    "deserialize_model_ir",
    "dumps_model_ir",
    "loads_model_ir",
    "serialize_model_ir",
]
