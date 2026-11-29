"""Lower semantic material and display assignments to SolidCraft.

Inputs: backend-neutral presentation IR and logical body/component references.
Outputs: SolidCraft material, appearance and display commands.
Lifecycle: Active SolidCraft backend owner.
"""
from __future__ import annotations

from ...ir import AppearanceAssignmentIR, MaterialAssignmentIR, ModelIR
from .common import _command


def _body_commands(*args, **kwargs):
    from .dispatch import body_commands
    return body_commands(*args, **kwargs)


def _presentation_commands(
    model: ModelIR,
    node: MaterialAssignmentIR | AppearanceAssignmentIR,
    name: str,
) -> list[dict]:
    commands = _body_commands(model, node.base, name)
    if isinstance(node, MaterialAssignmentIR):
        creation = {
            "name": node.name,
            "density_g_cm3": node.density_g_cm3,
        }
        if node.color is not None:
            creation["color"] = node.color
        return [
            *commands,
            _command("material.create", **creation),
            _command("material.assign", bodies=[name], material=node.name),
        ]
    return [
        *commands,
        _command("appearance.assign", bodies=[name], color=node.color),
    ]
