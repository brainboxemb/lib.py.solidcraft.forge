"""Own top-level dispatch into semantic normalization domains.

Inputs: supported typed frontend Shape/model/design authoring values.
Outputs: ModelIR or semantic-design roots and portability diagnostics.
Lifecycle: Active semantic boundary facade; domain normalization lives in scpf.ir.normalizers.
"""
from __future__ import annotations

from ..core import Shape
from .base import BodyIR
from .configuration import ConfiguredDesignIR, ModelIR
from .normalizers.body import _normalize_node
from .normalizers.configuration import _named_feature_ir, normalize_configured_design
from .normalizers.values import _parameter_ir

def normalize_model(value) -> ModelIR | ConfiguredDesignIR:
    """Normalize one current Forge result into backend-independent semantic IR."""
    from ..model_objects import Assembly, ModelInstance

    if type(value) is Shape:
        raise TypeError(
            "direct Shape(kind, data) construction is not supported by the "
            "semantic pipeline; use typed Forge constructors"
        )

    if isinstance(value, Shape):
        if getattr(value, "_configuration", None) is not None:
            return normalize_configured_design(value)
        root = _normalize_node(value)
        return ModelIR(
            root=root,
            parameters=_parameter_ir(value),
            named_features=(
                _named_feature_ir(value, root)
                if isinstance(root, BodyIR)
                else ()
            ),
        )
    if isinstance(value, (ModelInstance, Assembly)):
        if getattr(value, "_configuration", None) is not None:
            return normalize_configured_design(value)
    raise TypeError(
        "Forge IR normalization requires Shape or configured ModelInstance/Assembly"
    )

def normalize_design(value):
    """Normalize one authored Forge result into one semantic design root."""
    if isinstance(value, Shape):
        return normalize_model(value)

    from ..model_objects import Assembly, ModelInstance
    if isinstance(value, (ModelInstance, Assembly)):
        if getattr(value, "_configuration", None) is not None:
            return normalize_configured_design(value)
        from ..assembly_ir import normalize_assembly
        return normalize_assembly(value)

    raise TypeError(
        "Forge semantic normalization requires Shape, ModelInstance or Assembly"
    )


def normalize_shape(shape: Shape) -> ModelIR:
    """Normalize one Forge Shape into backend-independent semantic IR."""
    if not isinstance(shape, Shape):
        raise TypeError("Forge IR normalization requires a Shape")
    return normalize_model(shape)


def is_portable(model) -> bool:
    """Return whether one value is a fully semantic Forge design."""
    from ..assembly_ir import AssemblyIR

    if isinstance(model, ModelIR):
        return True
    if isinstance(model, AssemblyIR):
        return all(
            is_portable(definition.model)
            for definition in model.definitions
        )
    if isinstance(model, ConfiguredDesignIR):
        return is_portable(model.design)
    return False
