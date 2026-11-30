"""Lower semantic AssemblyIR into SolidCraft replay documents.

Inputs: persisted AssemblyIR or ConfiguredDesignIR whose design is AssemblyIR;
drawing and exploded presentation are already semantic AssemblyIR state.
Outputs: SolidCraft replay commands, logical bindings and drawing artifact metadata.
Lifecycle: Active SolidCraft backend owner; frontend Assembly/ModelInstance/Anchor
objects are out of scope.
"""
from __future__ import annotations

import hashlib

from ...assembly_ir import (
    AnchorFrameIR,
    AnchorReferenceIR,
    AnchorTopologyIR,
    AssemblyIR,
    ComponentDefinitionIR,
    ComponentFeatureRefIR,
    OccurrenceIR,
)
from ...compiler.errors import ModelError
from ...frontend.scalars import (
    _native_dependencies,
    _plain_command_value,
    command_value,
    parameters_in,
    _pv as pv,
)
from ...ir import (
    ConfigurationIR,
    ConfiguredDesignIR,
    ParameterCellIR,
    ParameterColumnIR,
    ParameterDriveIR,
    SuppressionColumnIR,
)
from ...replay import replay_document
from .assembly_common import (
    _bound_command,
    _command,
    _component_slug,
    _concrete_joint_reference,
    _namespace_commands,
)
from .configuration import _semantic_feature_command_index
from .dispatch import compile_ir_commands_with_dependencies

_CORNER_ANCHORS = frozenset({
    "front_top_left",
    "front_top_right",
    "front_bottom_left",
    "front_bottom_right",
    "back_top_left",
    "back_top_right",
    "back_bottom_left",
    "back_bottom_right",
})


def compile_ir_with_dependencies(model: AssemblyIR, name: str):
    """Lower one persisted semantic AssemblyIR to SolidCraft."""
    return _compile_assembly_ir_core_with_dependencies(model, name)


def compile_configured_ir_with_dependencies(
    design: ConfiguredDesignIR,
    name: str,
):
    """Lower persisted configured AssemblyIR without authoring reconstruction."""
    if not isinstance(design, ConfiguredDesignIR):
        raise TypeError("SolidCraft configured assembly backend requires ConfiguredDesignIR")
    if not isinstance(design.design, AssemblyIR):
        raise TypeError(
            "SolidCraft configured assembly backend requires AssemblyIR design"
        )
    return _compile_assembly_ir_core_with_dependencies(
        design.design,
        name,
        configuration=design.configuration,
    )


def compile_ir(model: AssemblyIR, name: str) -> dict:
    return compile_ir_with_dependencies(model, name)[0]


def compile_configured_ir(design: ConfiguredDesignIR, name: str) -> dict:
    return compile_configured_ir_with_dependencies(design, name)[0]


def _semantic_definition_names(model: AssemblyIR):
    """Assign stable component names from semantic definition order."""
    names = {}
    class_counts = {}
    for definition in model.definitions:
        base = definition.class_name
        count = class_counts.get(base, 0) + 1
        class_counts[base] = count
        names[definition.id] = base if count == 1 else f"{base} {count}"
    return names


def _semantic_occurrence_labels(model: AssemblyIR, names):
    totals = {}
    for occurrence in model.occurrences:
        totals[occurrence.definition] = totals.get(occurrence.definition, 0) + 1
    seen = {}
    labels = {}
    for occurrence in model.occurrences:
        key = occurrence.definition
        seen[key] = seen.get(key, 0) + 1
        component_name = names[key]
        if occurrence.name is not None:
            label = occurrence.name
        elif totals[key] == 1:
            label = component_name
        else:
            label = f"{component_name} occurrence {seen[key]}"
        labels[occurrence.id] = label
    return labels


def _semantic_occurrence_replay_variables(model: AssemblyIR, labels):
    variables = {}
    counts = {}
    for occurrence in model.occurrences:
        base = _component_slug(labels[occurrence.id]).lower()
        count = counts.get(base, 0) + 1
        counts[base] = count
        suffix = "" if count == 1 else f"_{count}"
        variables[occurrence.id] = "$" + base + suffix
    return variables


def _semantic_identity_placement(occurrence: OccurrenceIR):
    position = occurrence.placement.position
    return (
        occurrence.placement.rotation_axis is None
        and not parameters_in(*position)
        and not any(pv(value) != 0 for value in position)
    )


def _semantic_relationship_map(model: AssemblyIR):
    return {relationship.child: relationship for relationship in model.relationships}


def _validate_semantic_relationships(model: AssemblyIR):
    relationships = _semantic_relationship_map(model)
    occurrences = {item.id: item for item in model.occurrences}
    for relationship in model.relationships:
        if relationship.parent in relationships:
            raise ModelError(
                "chained attachments are not supported yet; the parent would "
                "move when its first joint is created, before Forge creates the "
                "child joint"
            )
        if relationship.as_built:
            continue
        child = occurrences[relationship.child]
        parent = occurrences[relationship.parent]
        for occurrence, reference, role in (
            (parent, relationship.parent_anchor, "parent"),
            (child, relationship.child_anchor, "child"),
        ):
            if occurrence.placement.rotation_axis is None:
                continue
            definition = next(
                item for item in model.definitions
                if item.id == occurrence.definition
            )
            if not isinstance(
                _semantic_anchor_frame(definition, reference),
                AnchorFrameIR,
            ):
                raise ModelError(
                    "rotated Placement in a normal attachment currently "
                    "requires an AnchorFrame on the rotated "
                    f"{role} occurrence"
                )


def _definition_by_id(model: AssemblyIR):
    return {definition.id: definition for definition in model.definitions}


def _semantic_anchor_frame(definition: ComponentDefinitionIR, reference: AnchorReferenceIR):
    if reference.kind == "frame":
        return reference.value
    if reference.kind == "topology":
        return reference.value
    if reference.kind == "named":
        try:
            return dict(definition.anchors)[reference.value]
        except KeyError as exc:
            raise ModelError(
                f"component {definition.class_name!r} has no semantic anchor "
                f"{reference.value!r}"
            ) from exc
    return None



def _semantic_anchor_local_point(
    definition: ComponentDefinitionIR,
    reference: AnchorReferenceIR,
):
    custom = _semantic_anchor_frame(definition, reference)
    if isinstance(custom, AnchorFrameIR):
        return custom.origin
    if isinstance(custom, AnchorTopologyIR):
        return custom.corner if custom.corner is not None else custom.edge
    if reference.kind != "standard":
        raise ModelError("semantic assembly anchor has unsupported reference")
    if definition.bounds is None:
        raise ModelError(
            f"component {definition.class_name!r} has no typed rectangular "
            "bounds for standard assembly anchors"
        )

    (xmin, xmax), (ymin, ymax), (zmin, zmax) = definition.bounds
    xmid = (xmin + xmax) / 2
    ymid = (ymin + ymax) / 2
    zmid = (zmin + zmax) / 2
    points = {
        "center": (xmid, ymid, zmid),
        "left": (xmin, ymid, zmid),
        "right": (xmax, ymid, zmid),
        "front": (xmid, ymin, zmid),
        "back": (xmid, ymax, zmid),
        "bottom": (xmid, ymid, zmin),
        "top": (xmid, ymid, zmax),
        "front_top_left": (xmin, ymin, zmax),
        "front_top_right": (xmax, ymin, zmax),
        "front_bottom_left": (xmin, ymin, zmin),
        "front_bottom_right": (xmax, ymin, zmin),
        "back_top_left": (xmin, ymax, zmax),
        "back_top_right": (xmax, ymax, zmax),
        "back_bottom_left": (xmin, ymax, zmin),
        "back_bottom_right": (xmax, ymax, zmin),
    }
    try:
        return points[reference.value]
    except KeyError as exc:
        raise ModelError(
            f"{reference.value!r} is not a supported typed assembly anchor"
        ) from exc


def _semantic_corner_data(definition: ComponentDefinitionIR, anchor: str):
    if definition.bounds is None or anchor not in _CORNER_ANCHORS:
        raise ModelError("typed corner anchor requires rectangular bounds")
    (xmin, xmax), (ymin, ymax), (zmin, zmax) = definition.bounds
    xmid = (xmin + xmax) / 2
    zmid = (zmin + zmax) / 2
    front = anchor.startswith("front_")
    left = anchor.endswith("_left")
    top = "_top_" in anchor
    y = ymin if front else ymax
    x = xmin if left else xmax
    z = zmax if top else zmin
    return (x, y, zmid), (xmid, y, zmid), (x, y, z)


def _semantic_anchor_origin(
    definition: ComponentDefinitionIR,
    reference: AnchorReferenceIR,
    occurrence,
    position,
):
    def world(point):
        return [
            point[index] + position[index]
            for index in range(3)
        ]

    custom = _semantic_anchor_frame(definition, reference)
    if isinstance(custom, AnchorTopologyIR):
        result = {
            "edge": world(custom.edge),
            "on": world(custom.on),
        }
        if custom.corner is not None:
            result["corner"] = world(custom.corner)
        if custom.z is not None:
            result["z"] = list(custom.z)
        if custom.x is not None:
            result["x"] = list(custom.x)
    elif isinstance(custom, AnchorFrameIR):
        result = {
            "point": world(custom.origin),
            "z": list(custom.z),
            "x": list(custom.x),
        }
    elif reference.kind == "standard" and reference.value in _CORNER_ANCHORS:
        edge, on, corner = _semantic_corner_data(
            definition,
            reference.value,
        )
        result = {
            "edge": world(edge),
            "on": world(on),
            "corner": world(corner),
        }
    else:
        result = {
            "face": world(
                _semantic_anchor_local_point(definition, reference)
            ),
        }
    result["occurrence"] = occurrence
    return result


def _rotated_anchor_origin_name(relationship_number: int, role: str) -> str:
    """Stable authored name for a native origin that follows a rotated occurrence."""
    return f"__scpf_rotated_attach_{relationship_number}_{role}"


def _rotated_anchor_origin_command(
    *,
    name: str,
    definition: ComponentDefinitionIR,
    reference: AnchorReferenceIR,
    occurrence,
):
    """Create an occurrence-local AnchorFrame before occurrence rotation.

    SolidCraft joint.create inline point/z/x coordinates are world coordinates.
    A native joint.origin created while the occurrence is still at its local
    definition pose follows the occurrence when it is rotated later.
    """
    frame = _semantic_anchor_frame(definition, reference)
    if not isinstance(frame, AnchorFrameIR):
        raise ModelError("rotated attachment origin requires AnchorFrameIR")
    return _command(
        "joint.origin",
        name=name,
        occurrence=occurrence,
        point=list(frame.origin),
        z=list(frame.z),
        x=list(frame.x),
    )


def _semantic_corner_native_x(anchor: str):
    mapping = {
        "front_top_left": (0.0, 0.0, -1.0),
        "front_top_right": (-1.0, 0.0, 0.0),
        "front_bottom_right": (0.0, 0.0, 1.0),
        "front_bottom_left": (1.0, 0.0, 0.0),
        "back_top_left": (1.0, 0.0, 0.0),
        "back_top_right": (0.0, 0.0, -1.0),
        "back_bottom_right": (-1.0, 0.0, 0.0),
        "back_bottom_left": (0.0, 0.0, 1.0),
    }
    try:
        return mapping[anchor]
    except KeyError as exc:
        raise ModelError("corner clocking requires a semantic corner anchor") from exc


def _semantic_corner_normal(anchor: str):
    if anchor not in _CORNER_ANCHORS:
        raise ModelError("corner normal requires a semantic corner anchor")
    return (
        (0.0, -1.0, 0.0)
        if anchor.startswith("front_")
        else (0.0, 1.0, 0.0)
    )

def _row_variable(name: str) -> str:
    digest = hashlib.sha256(name.encode("utf-8")).hexdigest()[:12]
    return f"$config_row_{digest}"


def _configuration_feature_columns(configuration: ConfigurationIR):
    """Return configured exported component features keyed by definition/name."""
    result = {}
    for number, column in enumerate(configuration.columns, start=1):
        if not isinstance(column, SuppressionColumnIR):
            continue
        if not isinstance(column.feature, ComponentFeatureRefIR):
            raise ModelError(
                "configured AssemblyIR suppression requires ComponentFeatureRefIR"
            )
        key = (column.feature.definition, column.feature.name)
        if key in result:
            raise ModelError("duplicate configured assembly suppression feature")
        result[key] = number
    return result


def _semantic_configuration_commands(
    model: AssemblyIR,
    configuration: ConfigurationIR,
    commands: list[dict],
    feature_variables: dict[int, str],
) -> list[dict]:
    """Append SolidCraft configuration table commands from semantic IR only."""
    commands = [dict(command) for command in commands]
    parameter_names = {
        command["params"]["name"]
        for command in commands
        if command["command"] == "parameters.add"
    }

    params = []
    features = []
    keys = []
    for number, column in enumerate(configuration.columns, start=1):
        if isinstance(column, ParameterColumnIR):
            if column.name not in parameter_names:
                raise ModelError(
                    f"unknown semantic assembly configuration parameter: "
                    f"{column.name}"
                )
            params.append(column.name)
            keys.append(f"param:{column.name}")
            continue

        if not isinstance(column, SuppressionColumnIR):
            raise ModelError("unsupported semantic assembly configuration column")
        try:
            variable = feature_variables[number]
        except KeyError as exc:
            raise ModelError(
                "configured assembly feature has no persisted exported "
                "feature reference"
            ) from exc
        features.append(variable)
        keys.append(f"suppress:{variable}")

    options = {}
    if params:
        options["params"] = params
    if features:
        options["features"] = features
    commands.append(_command("config.configure", **options))

    def row_binding(variable, row_name):
        return {
            variable: {
                "field": "rows",
                "where": {"name": row_name},
                "select": "id",
            }
        }

    row_refs = {}
    first = configuration.rows[0].name
    if first != "Default":
        rename = _command("config.row", name="Default", rename=first)
        variable = _row_variable(first)
        rename["bind"] = row_binding(variable, first)
        row_refs[first] = variable
        commands.append(rename)

    for row in configuration.rows:
        values = {}
        for key, cell in zip(keys, row.cells):
            if isinstance(cell, ParameterCellIR):
                values[key] = cell.expression
            elif isinstance(cell, bool):
                values[key] = "true" if cell else "false"
            else:
                raise ModelError("invalid semantic assembly configuration cell")
        update = _command(
            "config.row",
            name=row.name,
            values=values,
        )
        if row.name not in row_refs:
            variable = _row_variable(row.name)
            update["bind"] = row_binding(variable, row.name)
            row_refs[row.name] = variable
        commands.append(update)

    for drive in configuration.drives:
        if not isinstance(drive, ParameterDriveIR):
            raise ModelError("invalid semantic assembly configuration drive")
        drive_id = hashlib.sha256(
            drive.name.encode("utf-8")
        ).hexdigest()[:16]
        commands.append(
            _command(
                "config.rule",
                rule={
                    "id": f"drive_{drive_id}",
                    "name": drive.name,
                    "enabled": False,
                    "condition": {"type": "always"},
                    "effect": {
                        "type": "drive_parameter",
                        "parameter": drive.parameter,
                        "expression": drive.expression,
                    },
                },
            )
        )

    commands.append(
        _command("config.activate", row=row_refs[configuration.active])
    )
    commands.append(_command("config.table"))
    return commands


def _presentation_commands(
    model: AssemblyIR,
    occurrence_refs,
    component_refs,
) -> list[dict]:
    """Lower semantic final-design presentation after core assembly history."""
    commands = []
    occurrence_by_id = {item.id: item for item in model.occurrences}

    for view in model.exploded_views:
        params = {"name": view.name}
        if view.moves:
            params["moves"] = [
                {
                    "occurrence": occurrence_refs[move.occurrence],
                    "translate": list(move.translation),
                }
                for move in view.moves
            ]
        elif view.scale is not None:
            params["scale"] = view.scale
        commands.append(_command("explode.create", **params))

    if model.exploded_display_set:
        commands.append(_command(
            "explode.show",
            view=model.exploded_display,
        ))

    for drawing_number, drawing in enumerate(model.drawings, start=1):
        target = occurrence_by_id[drawing.target]
        component_ref = component_refs[target.definition]
        occurrence_ref = occurrence_refs[target.id]
        drawing_ref = f"$drawing_{drawing_number}"
        source_ref = f"$drawing_{drawing_number}_source"
        sheet_ref = f"$drawing_{drawing_number}_sheet"
        orientation_ref = f"$drawing_{drawing_number}_orientation"
        front_ref = f"$drawing_{drawing_number}_front"
        top_ref = f"$drawing_{drawing_number}_top"
        right_ref = f"$drawing_{drawing_number}_right"
        iso_ref = f"$drawing_{drawing_number}_iso"

        create = _command(
            "drawing.create",
            name=drawing.name,
            template=drawing.template,
            first_sheet_name=drawing.sheet_name,
        )
        create["bind"] = {
            drawing_ref: "id",
            source_ref: {
                "field": "sources",
                "where": {"path": None},
                "select": "id",
            },
            sheet_ref: {
                "field": "sheets",
                "where": {"name": drawing.sheet_name},
                "select": "id",
            },
        }
        commands.append(create)

        sheet_params = {
            "sheet": sheet_ref,
            "orientation": "landscape",
            "documents": {
                "source": source_ref,
                "component": component_ref,
            },
        }
        if drawing.title_block_style is not None:
            sheet_params["title_block"] = drawing.title_block_style
        if drawing.title_block:
            sheet_params["title_block_overrides"] = dict(drawing.title_block)
        commands.append(_command("drawing.sheet.set", **sheet_params))

        inspect = _command("drawing.inspect")
        inspect["bind"] = {
            orientation_ref: {
                "field": "sheets",
                "where": {"name": drawing.sheet_name},
                "select": "orientation",
            },
        }
        commands.append(inspect)

        if drawing.properties:
            commands.append(_command(
                "drawing.properties.set",
                values=dict(drawing.properties),
            ))

        if drawing.revision is not None:
            revision = {
                key: value
                for key, value in {
                    "revision": drawing.revision.revision,
                    "description": drawing.revision.description,
                    "designer": drawing.revision.designer,
                    "checker": drawing.revision.checker,
                    "date": drawing.revision.date,
                    "hidden": drawing.revision.hidden,
                }.items()
                if value is not None
            }
            commands.append(_command(
                "drawing.revision.add",
                set=revision,
            ))

        standard_params = {
            "sheet": sheet_ref,
            "iso": True,
            "gap_mm": drawing.gap_mm,
        }
        if drawing.scale is not None:
            standard_params["scale"] = drawing.scale
        standard = _command("drawing.view.standard", **standard_params)
        standard["bind"] = {
            front_ref: "view",
            top_ref: "top",
            right_ref: "right",
            iso_ref: "iso",
        }
        commands.append(standard)

        selected_source = {
            "occurrences": [[occurrence_ref]],
        }
        commands.append(_command(
            "drawing.view.edit",
            view=front_ref,
            set={"source": selected_source},
        ))
        commands.append(_command(
            "drawing.view.edit",
            view=iso_ref,
            set={"source": selected_source},
        ))

        view_refs = {
            "front": front_ref,
            "top": top_ref,
            "right": right_ref,
            "iso": iso_ref,
        }
        for view_name, view in drawing.views:
            settings = {}
            if view.at is not None:
                settings["place"] = {"at": list(view.at)}
            if view.scale is not None:
                settings["scale"] = view.scale
            if view.visual_style is not None:
                settings["visual_style"] = view.visual_style
            if (
                view_name in {"top", "right"}
                and (view.scale is not None or view.visual_style is not None)
            ):
                settings["linked"] = False
            if settings:
                commands.append(_command(
                    "drawing.view.edit",
                    view=view_refs[view_name],
                    set=settings,
                ))

        def drawing_pick(point):
            return {
                "point": list(point),
                "path": [occurrence_ref],
            }

        for dimension_number, dimension in enumerate(
            drawing.dimensions,
            start=1,
        ):
            if dimension.kind in {"linear", "faces"}:
                payload = {
                    "a": drawing_pick(dimension.a),
                    "b": drawing_pick(dimension.b),
                    "direction": dimension.direction,
                }
                kind = {dimension.kind: payload}
            else:
                radial = {
                    "edge": drawing_pick(dimension.edge),
                }
                if dimension.diameter is not None:
                    radial["diameter"] = dimension.diameter
                kind = {"radial": radial}

            params = {
                "view": view_refs[dimension.view],
                "kind": kind,
                "decimals": dimension.decimals,
            }
            if dimension.line_through_mm is not None:
                params["line_through_mm"] = list(
                    dimension.line_through_mm
                )
            else:
                params["offset_mm"] = dimension.offset_mm
            if dimension.override_text is not None:
                params["override_text"] = dimension.override_text

            command = _command("drawing.dimension.add", **params)
            command["bind"] = {
                f"$drawing_{drawing_number}_dimension_{dimension_number}":
                    "dimension",
            }
            commands.append(command)

        for note_number, note in enumerate(drawing.notes, start=1):
            command = _command(
                "drawing.note.add",
                anchor={"sheet": sheet_ref},
                at=list(note.at),
                content=note.content,
                cap_mm=note.cap_mm,
                align=note.align,
            )
            command["bind"] = {
                f"$drawing_{drawing_number}_note_{note_number}": "note",
            }
            commands.append(command)

        for view_name, view in drawing.views:
            if view.visual_style is not None:
                commands.append(_command(
                    "drawing.view.inspect",
                    view=view_refs[view_name],
                ))

        commands.append(_command("drawing.inspect"))
        commands.append(_command("drawing.close"))

    return commands


def _drawing_artifacts(model: AssemblyIR) -> dict | None:
    if not model.drawings:
        return None

    drawings = []
    for index, drawing in enumerate(model.drawings, start=1):
        expected = {
            "orientation": "landscape",
            "view_count": 4,
            "dimension_count": len(drawing.dimensions),
            "note_count": len(drawing.notes),
            "properties": dict(drawing.properties),
            "title_block": dict(drawing.title_block),
            "view_styles": {
                f"$drawing_{index}_{view_name}": view.visual_style
                for view_name, view in drawing.views
                if view.visual_style is not None
            },
        }
        if drawing.title_block_style is not None:
            expected["title_block_style"] = drawing.title_block_style
        if drawing.revision is not None:
            expected["revision"] = {
                key: value
                for key, value in {
                    "revision": drawing.revision.revision,
                    "description": drawing.revision.description,
                    "designer": drawing.revision.designer,
                    "checker": drawing.revision.checker,
                    "date": drawing.revision.date,
                    "hidden": drawing.revision.hidden,
                }.items()
                if value is not None
            }
        drawings.append({
            "name": drawing.name,
            "drawing": f"$drawing_{index}",
            "sheet": f"$drawing_{index}_sheet",
            "orientation": f"$drawing_{index}_orientation",
            "pdf": drawing.pdf_path,
            "png": drawing.pdf_path.removesuffix(".pdf") + ".png",
            "inspect": drawing.pdf_path.removesuffix(".pdf") + ".json",
            "expected": expected,
        })
    return {"drawings": drawings}


def _compile_assembly_ir_core_with_dependencies(
    model: AssemblyIR,
    name: str,
    *,
    configuration: ConfigurationIR | None = None,
):
    """Lower core AssemblyIR without reading authoring ModelInstance state."""
    if not isinstance(model, AssemblyIR):
        raise TypeError("SolidCraft assembly backend requires AssemblyIR")
    _validate_semantic_relationships(model)

    names = _semantic_definition_names(model)
    definitions = _definition_by_id(model)
    occurrence_labels = _semantic_occurrence_labels(model, names)
    occurrence_refs = _semantic_occurrence_replay_variables(
        model,
        occurrence_labels,
    )
    occurrence_by_id = {item.id: item for item in model.occurrences}
    drawing_definition_ids = {
        occurrence_by_id[drawing.target].definition
        for drawing in model.drawings
    }
    component_refs = {}
    relationships = _semantic_relationship_map(model)
    commands = []
    configured_feature_columns = (
        _configuration_feature_columns(configuration)
        if configuration is not None
        else {}
    )
    configured_feature_variables = {}
    inherited_parameters = {}
    shared_materials = {}
    positioned_at_copy = set()
    grounded_occurrence_ids = set()
    rotated_attachment_origins = {}

    group_names = list(dict.fromkeys(
        occurrence.group
        for occurrence in model.occurrences
        if occurrence.group is not None
    ))
    if set(group_names) & set(names.values()):
        raise ModelError("assembly group name conflicts with a component name")
    for group_name in group_names:
        commands.append(_command(
            "component.create",
            name=group_name,
            activate=False,
            grounded=False,
        ))

    by_definition = {}
    for occurrence in model.occurrences:
        by_definition.setdefault(
            occurrence.definition,
            [],
        ).append(occurrence)

    for definition_number, (definition_id, occurrences) in enumerate(
        by_definition.items(),
        start=1,
    ):
        component_name = names[definition_id]
        definition = definitions[definition_id]
        parent_name = occurrences[0].group
        compiled, _definition_dependencies = (
            compile_ir_commands_with_dependencies(
                definition.model,
                _component_slug(component_name),
            )
        )
        external_names = {
            parameter_name
            for parameter_name, _ in definition.external_parameters
        }

        configured_feature_indexes = {}
        if configured_feature_columns:
            exported_refs = dict(definition.exported_feature_refs)
            for feature_name in definition.exported_features:
                key = (definition.id, feature_name)
                column_number = configured_feature_columns.get(key)
                if column_number is None:
                    continue
                try:
                    reference = exported_refs[feature_name]
                except KeyError as exc:
                    raise ModelError(
                        f"component {definition.class_name!r} exported feature "
                        f"{feature_name!r} has no persisted semantic reference"
                    ) from exc
                configured_feature_indexes[column_number] = (
                    _semantic_feature_command_index(
                        definition.model,
                        reference,
                        compiled,
                        _component_slug(component_name),
                    )
                )

        compiled = _namespace_commands(
            compiled,
            component_name,
            definition_number=definition_number,
            external_names=external_names,
        )

        for column_number, command_index in configured_feature_indexes.items():
            variable = f"$config_name_{column_number}"
            target = dict(compiled[command_index])
            bindings = dict(target.get("bind", {}))
            bindings[variable] = "name"
            target["bind"] = bindings
            compiled[command_index] = target
            configured_feature_variables[column_number] = variable
        parameter_commands = [
            command for command in compiled
            if command["command"] == "parameters.add"
        ]
        geometry_commands = [
            command for command in compiled
            if command["command"] != "parameters.add"
        ]

        for command in parameter_commands:
            parameter_name = command["params"]["name"]
            if parameter_name in external_names:
                expression = command["params"]["expression"]
                previous = inherited_parameters.setdefault(
                    parameter_name,
                    expression,
                )
                if previous != expression:
                    raise ModelError(
                        f"conflicting inherited parameter {parameter_name}"
                    )
                if previous == expression and any(
                    existing["command"] == "parameters.add"
                    and existing["params"]["name"] == parameter_name
                    for existing in commands
                ):
                    continue
            commands.append(command)

        first = occurrences[0]
        first_is_root = first.id == model.occurrences[0].id
        create_grounded = (
            first_is_root
            and first.id not in relationships
            and not parameters_in(*first.placement.position)
        )
        create_params = {
            "name": component_name,
            "grounded": create_grounded,
        }
        if create_grounded:
            grounded_occurrence_ids.add(first.id)
        if parent_name is not None:
            create_params["parent"] = parent_name
        create_command = _bound_command(
            "component.create",
            occurrence_refs[first.id],
            **create_params,
        )
        if definition_id in drawing_definition_ids:
            component_ref = f"$component_{definition_number}"
            create_command["bind"][component_ref] = "component"
            component_refs[definition_id] = component_ref
        commands.append(create_command)

        for command in geometry_commands:
            if command["command"] == "material.create":
                material_name = command["params"]["name"]
                previous = shared_materials.get(material_name)
                if previous is None:
                    shared_materials[material_name] = command["params"]
                    commands.append(command)
                elif previous != command["params"]:
                    raise ModelError(
                        f"material {material_name!r} is defined differently "
                        "by multiple components"
                    )
                continue
            commands.append(command)
        commands.append(_command("component.activate", component="root"))

        for occurrence in occurrences[1:]:
            params = {"component": component_name}
            if occurrence.group != parent_name:
                params["parent"] = occurrence.group or "root"
            relationship = relationships.get(occurrence.id)
            normal_relationship = (
                relationship is not None and not relationship.as_built
            )
            position = occurrence.placement.position
            symbolic_position = bool(parameters_in(*position))
            if (
                not normal_relationship
                and occurrence.placement.rotation_axis is None
                and not symbolic_position
            ):
                concrete_position = [pv(value) for value in position]
                if any(concrete_position):
                    params["translate"] = concrete_position
                positioned_at_copy.add(occurrence.id)
            commands.append(_bound_command(
                "occurrence.copy",
                occurrence_refs[occurrence.id],
                **params,
            ))

    for relationship_number, relationship in enumerate(
        model.relationships,
        start=1,
    ):
        if relationship.as_built:
            continue
        parent = occurrence_by_id[relationship.parent]
        child = occurrence_by_id[relationship.child]
        for role, occurrence, reference in (
            ("parent", parent, relationship.parent_anchor),
            ("child", child, relationship.child_anchor),
        ):
            if occurrence.placement.rotation_axis is None:
                continue
            name = _rotated_anchor_origin_name(relationship_number, role)
            commands.append(_rotated_anchor_origin_command(
                name=name,
                definition=definitions[occurrence.definition],
                reference=reference,
                occurrence=occurrence_refs[occurrence.id],
            ))
            rotated_attachment_origins[(relationship_number, role)] = name

    for occurrence in model.occurrences:
        relationship = relationships.get(occurrence.id)
        normal_relationship = (
            relationship is not None and not relationship.as_built
        )
        if occurrence.id in positioned_at_copy:
            continue
        if _semantic_identity_placement(occurrence):
            continue

        position = occurrence.placement.position
        for parameter in parameters_in(*position):
            if not any(
                command["command"] == "parameters.add"
                and command["params"]["name"] == parameter.name
                for command in commands
            ):
                commands.append(_command(
                    "parameters.add",
                    name=parameter.name,
                    expression=f"{parameter.value:g} mm",
                ))

        params = {
            "occurrence": occurrence_refs[occurrence.id],
            "translate": list(position),
        }
        if occurrence.placement.rotation_axis is not None:
            params["axis"] = list(occurrence.placement.rotation_axis)
            params["angle"] = f"{occurrence.placement.rotation_angle:g} deg"
        if normal_relationship:
            commands.append(_command("occurrence.move", **params))
            continue
        if occurrence.id in grounded_occurrence_ids:
            params["move_grounded"] = True
        commands.append(_command("occurrence.move", **params))

    for relationship_number, relationship in enumerate(
        model.relationships,
        start=1,
    ):
        child = occurrence_by_id[relationship.child]
        parent = occurrence_by_id[relationship.parent]
        child_occurrence = occurrence_refs[child.id]
        parent_occurrence = occurrence_refs[parent.id]
        child_label = occurrence_labels[child.id]
        parent_label = occurrence_labels[parent.id]
        joint_name = (
            relationship.name
            or f"Attach {child_label} to {parent_label}"
        )

        if relationship.as_built:
            commands.append(_command(
                "joint.as_built",
                type="rigid",
                name=joint_name,
                a=parent_occurrence,
                b=child_occurrence,
            ))
            continue

        parent_definition = definitions[parent.definition]
        child_definition = definitions[child.definition]
        parent_position = parent.placement.position
        child_position = child.placement.position
        parent_origin_name = rotated_attachment_origins.get(
            (relationship_number, "parent")
        )
        parent_origin = (
            parent_origin_name
            if parent_origin_name is not None
            else _semantic_anchor_origin(
                parent_definition,
                relationship.parent_anchor,
                parent_occurrence,
                parent_position,
            )
        )

        if (
            isinstance(parent_origin, dict)
            and relationship.parent_anchor.kind == "standard"
            and relationship.parent_anchor.value in _CORNER_ANCHORS
            and isinstance(
                _semantic_anchor_frame(
                    child_definition,
                    relationship.child_anchor,
                ),
                AnchorFrameIR,
            )
        ):
            # A corner -> AnchorFrame joint needs a complete parent frame.
            # Leaving either axis implicit lets SolidCraft choose a minimum-turn
            # orientation that can differ between mirrored corners.
            parent_origin["z"] = list(
                _semantic_corner_normal(
                    relationship.parent_anchor.value,
                )
            )
            parent_origin["x"] = list(
                _semantic_corner_native_x(
                    relationship.parent_anchor.value,
                )
            )

        explicit_corner_pair = False
        if (
            relationship.parent_anchor.kind == "standard"
            and relationship.child_anchor.kind == "standard"
        ):
            parent_anchor = relationship.parent_anchor.value
            child_anchor = relationship.child_anchor.value
            explicit_corner_pair = (
                parent_anchor in _CORNER_ANCHORS
                and child_anchor in _CORNER_ANCHORS
            )
        if explicit_corner_pair:
            child_point = _semantic_anchor_local_point(
                child_definition,
                relationship.child_anchor,
            )
            child_origin = {
                "point": [
                    child_point[index] + child_position[index]
                    for index in range(3)
                ],
                "z": list(_semantic_corner_normal(child_anchor)),
                "x": list(_semantic_corner_native_x(parent_anchor)),
                "occurrence": child_occurrence,
            }
        else:
            child_origin_name = rotated_attachment_origins.get(
                (relationship_number, "child")
            )
            child_origin = (
                child_origin_name
                if child_origin_name is not None
                else _semantic_anchor_origin(
                    child_definition,
                    relationship.child_anchor,
                    child_occurrence,
                    child_position,
                )
            )

        for parameter in parameters_in(
            relationship.gap,
            *relationship.offset,
        ):
            if not any(
                command["command"] == "parameters.add"
                and command["params"]["name"] == parameter.name
                for command in commands
            ):
                commands.append(_command(
                    "parameters.add",
                    name=parameter.name,
                    expression=f"{parameter.value:g} mm",
                ))

        parent_origin = _concrete_joint_reference(parent_origin)
        child_origin = _concrete_joint_reference(child_origin)
        params = {
            "type": relationship.kind,
            "name": joint_name,
            "a": parent_origin,
            "b": child_origin,
        }
        if relationship.gap != 0:
            params["offset"] = command_value(relationship.gap)
        if relationship.flip:
            params["flip"] = True

        if relationship.kind == "revolute":
            params["values"] = [relationship.value]
            if relationship.limits is not None:
                params["limits"] = [[
                    relationship.limits[0],
                    relationship.limits[1],
                ]]
            if relationship.angle is not None:
                params["angle"] = relationship.angle
            elif relationship.child_anchor.kind == "frame":
                params["angle"] = 0.0
        elif relationship.kind == "planar":
            u, v = relationship.offset
            params["values"] = [
                command_value(u),
                command_value(v),
                relationship.angle if relationship.angle is not None else 0.0,
            ]
            if (
                relationship.parent_anchor.kind == "frame"
                and relationship.child_anchor.kind == "frame"
            ):
                params["angle"] = 0.0
        elif relationship.angle is not None:
            params["angle"] = relationship.angle
        elif relationship.child_anchor.kind == "frame":
            params["angle"] = 0.0
        commands.append(_command("joint.create", **params))

    commands.extend(
        _presentation_commands(
            model,
            occurrence_refs,
            component_refs,
        )
    )

    if not commands:
        raise ModelError(f"{name} contains no component instances")

    if configuration is not None:
        commands = _semantic_configuration_commands(
            model,
            configuration,
            commands,
            configured_feature_variables,
        )

    dependencies = _native_dependencies(commands)
    document = _plain_command_value(replay_document(commands))
    artifacts = _drawing_artifacts(model)
    if artifacts is not None:
        document["artifacts"] = artifacts
    return document, dependencies



__all__ = [
    "compile_ir",
    "compile_ir_with_dependencies",
    "compile_configured_ir",
    "compile_configured_ir_with_dependencies",
]
