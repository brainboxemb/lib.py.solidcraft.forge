"""Internal native-backend registry for Forge lowering.

The public authoring surface remains in scpf.core/model objects. Backend
selection happens once, after model evaluation, through this adapter boundary.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Any

# These imports intentionally happen while scpf.runner itself is being imported.
# Importing scpf.assembly lazily after package initialization would overwrite the
# public scpf.assembly decorator with Python's submodule attribute.
# Import the compatibility assembly module during package initialization.
# scpf.__init__ later re-exports runner.assembly over this submodule attribute.
# Keeping the submodule loaded here prevents a later lazy import from replacing
# the public callable decorator.
from ..assembly import compile_assembly_ir_with_dependencies as _assembly_init_compat

from .solidcraft.assembly import (
    compile_ir_with_dependencies as _solidcraft_compile_assembly,
    compile_configured_ir_with_dependencies as _solidcraft_compile_configured_assembly,
)
from .solidcraft import compile_ir_with_dependencies as _solidcraft_compile_ir


Compile = Callable[[Any, str], tuple[dict, frozenset[str]]]


@dataclass(frozen=True)
class BackendAdapter:
    """One native Forge lowering/execution contract."""

    id: str
    display_name: str
    compile_ir: Compile
    compile_assembly: Compile | None
    compile_configured_assembly: Compile | None
    document_family: str
    executor: str
    capabilities: frozenset[str]
    experimental: bool = False

    @property
    def supports_assemblies(self) -> bool:
        return self.compile_assembly is not None

    def compile_design(self, design, name: str):
        """Compile one persisted semantic design through this backend only."""
        from dataclasses import replace

        from ..assembly_ir import AssemblyIR
        from ..compiler.errors import ModelError
        from ..ir import ConfiguredDesignIR, ModelIR

        if isinstance(design, ModelIR):
            return self.compile_ir(design, name)
        if isinstance(design, AssemblyIR):
            if self.compile_assembly is None:
                raise ModelError(
                    f"{self.display_name} backend does not support AssemblyIR"
                )
            return self.compile_assembly(design, name)
        if isinstance(design, ConfiguredDesignIR):
            if isinstance(design.design, ModelIR):
                if design.design.configuration is not None:
                    raise ModelError(
                        "ConfiguredDesignIR cannot wrap an already-configured ModelIR"
                    )
                configured = replace(
                    design.design,
                    configuration=design.configuration,
                )
                return self.compile_ir(configured, name)
            if isinstance(design.design, AssemblyIR):
                if self.compile_configured_assembly is None:
                    raise ModelError(
                        f"{self.display_name} backend does not support "
                        "configured AssemblyIR"
                    )
                return self.compile_configured_assembly(design, name)
        raise TypeError(
            f"unsupported persisted semantic design: {type(design).__name__}"
        )

    @property
    def compile_shape(self) -> Compile:
        """Compatibility alias while internal callers migrate to compile_ir."""
        return self.compile_ir


def _solidcraft_adapter() -> BackendAdapter:
    return BackendAdapter(
        id="solidcraft",
        display_name="SolidCraft",
        compile_ir=_solidcraft_compile_ir,
        compile_assembly=_solidcraft_compile_assembly,
        compile_configured_assembly=_solidcraft_compile_configured_assembly,
        document_family="solidcraft-command-or-scpf-replay",
        executor="solidcraft-cli",
        capabilities=frozenset(
            {
                "stable-forge-surface",
                "assemblies",
                "native-drawings",
                "native-topology",
            }
        ),
    )


def _mitcad_adapter() -> BackendAdapter:
    from .mitcad import compile_ir_with_dependencies

    return BackendAdapter(
        id="mitcad",
        display_name="Mitcad",
        compile_ir=compile_ir_with_dependencies,
        compile_assembly=None,
        compile_configured_assembly=None,
        document_family="scpf-mitcad",
        executor="mitcad-mcp",
        capabilities=frozenset(
            {
                "primitive.box",
                "primitive.cylinder",
                "primitive.sphere",
                "boolean.subtract",
                "boolean.join",
                "boolean.intersect",
                "placement.primitive",
                "sketch.circle",
                "sketch.polygon",
                "profile.region",
                "feature.extrude.distance",
                "feature.extrude.symmetric",
                "feature.revolve.angle",
                "feature.revolve.cut",
                "reference.axis-line.shifted-principal",
                "reference.plane.principal",
                "configuration.suppress.feature",
                "modify.chamfer.face-boundary",
                "native-topology",
            }
        ),
        experimental=True,
    )


_FACTORIES = {
    "solidcraft": _solidcraft_adapter,
    "mitcad": _mitcad_adapter,
}


def get_backend(name: str) -> BackendAdapter:
    """Return one registered backend without importing unused experimental engines."""
    try:
        factory = _FACTORIES[name]
    except (KeyError, TypeError) as exc:
        raise ValueError(f"unknown SCPF backend: {name!r}") from exc
    return factory()


def backend_ids() -> tuple[str, ...]:
    return tuple(_FACTORIES)


__all__ = ["BackendAdapter", "backend_ids", "get_backend"]
