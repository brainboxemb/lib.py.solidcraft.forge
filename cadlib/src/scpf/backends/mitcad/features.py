"""Mitcad lowering for native feature-pattern semantic IR."""
from __future__ import annotations

from ...compiler import ModelError
from ...core import (
    _native_dependencies,
    _plain_command_value,
    command_value,
)
from ...ir import (
    ExtrudeIR,
    ModelIR,
    RectangularPatternIR,
    resolve_feature_ref,
)

from .operations import _attached_top_extrude_document


_PRINCIPAL_PATTERN_AXES = {
    (1.0, 0.0, 0.0): "x",
    (0.0, 1.0, 0.0): "y",
    (0.0, 0.0, 1.0): "z",
}


def _rectangular_pattern_document(
    model: ModelIR,
    node: RectangularPatternIR,
    name: str,
):
    """Lower one qualified native feature rectangular pattern."""
    if len(node.sources) != 1:
        raise ModelError(
            "Mitcad RectangularPatternIR currently requires one source feature"
        )
    if (
        node.direction2 is not None
        or node.count2 is not None
        or node.spacing2 is not None
    ):
        raise ModelError(
            "Mitcad RectangularPatternIR currently requires one direction"
        )
    if (
        node.alignment1 != "right"
        or node.alignment2 != "right"
        or node.reversed1
        or node.reversed2
    ):
        raise ModelError(
            "Mitcad RectangularPatternIR currently requires right-aligned "
            "non-reversed semantics"
        )

    direction = tuple(float(value) for value in node.direction1)
    axis = _PRINCIPAL_PATTERN_AXES.get(direction)
    if axis is None:
        raise ModelError(
            "Mitcad RectangularPatternIR currently requires one positive "
            "principal-axis direction"
        )

    if not isinstance(node.base, ExtrudeIR) or node.base.sketch.support is None:
        raise ModelError(
            "Mitcad RectangularPatternIR currently requires one qualified "
            "attached-Extrude source history"
        )

    source = node.sources[0]
    if source.path != ("root",):
        raise ModelError(
            "Mitcad RectangularPatternIR currently requires the root history "
            "feature as its source"
        )
    resolved = resolve_feature_ref(node.base, source)
    if resolved is not node.base:
        raise ModelError(
            "Mitcad RectangularPatternIR source does not resolve to its base "
            "history feature"
        )

    document, dependencies = _attached_top_extrude_document(
        model,
        node.base,
        f"{name}Source",
    )
    replay = document.get("replay", [])
    if len(replay) != 1:
        raise ModelError(
            "Mitcad RectangularPatternIR currently requires one replay-bound "
            "source stage"
        )

    stage = dict(replay[0])
    stage_commands = list(stage.get("commands", []))
    if (
        len(stage_commands) < 2
        or stage_commands[-1].get("cmd") != "add_feature"
        or stage_commands[-1].get("def", {}).get("type") != "extrude"
        or stage_commands[-1].get("def", {}).get("operation") != "cut"
    ):
        raise ModelError(
            "Mitcad RectangularPatternIR source must end in one native cut Extrude"
        )

    source_command = dict(stage_commands[-1])
    source_command["as"] = "pattern_source"
    stage_commands[-1] = source_command

    pattern_command = {
        "cmd": "add_feature",
        "name": name,
        "def": {
            "type": "rectangular_pattern",
            "objects": {
                "type": "features",
                "features": [{"ref": "pattern_source.uid"}],
            },
            "direction1": {
                "axis": {"type": "origin", "axis": axis},
                "quantity": command_value(node.count1),
                "distance": command_value(node.spacing1),
            },
            "distance_type": "spacing",
        },
    }
    dependencies = dependencies | _native_dependencies(pattern_command)
    stage_commands.append(_plain_command_value(pattern_command))
    stage["commands"] = stage_commands

    result = dict(document)
    result["replay"] = [stage]
    return result, dependencies
