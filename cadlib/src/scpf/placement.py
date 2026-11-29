"""Retain shared compatibility placement and native edge-reference helpers.

Inputs: historical Shape/anchor placement values used by compatibility and transition paths.
Outputs: relative placement calculations and native-reference compatibility values.
Lifecycle: Compatibility support owner; new typed authoring placement lives in frontend.placement.
"""
from .core import (
    Shape,
    Anchor,
    _BoundOffset,
    _box_corner_from_anchor,
    _primitive_center_from_anchor,
    half,
    _pv as pv,
    command_value,
)

def _is_unshifted_rectangular_base(shape):
    """Return whether the original rectangular base keeps its declared datum."""
    while shape.kind in ("fillet", "shell", "union", "difference", "rectangular_pattern", "circular_pattern"):
        shape = shape.data[0]
    if shape.kind == "box":
        return True
    if shape.kind != "sketch_base_extrusion":
        return False

    (
        _, plane, origin, plane_offset, profiles, _, direction,
        _operations, _profile_picks, _exact_regions, rotation,
    ) = shape.data
    if (
        plane != "XY"
        or origin is not None
        or plane_offset is not None
        or rotation is not None
        or direction != "positive"
        or len(profiles) != 1
        or profiles[0][0].kind != "rectangle"
    ):
        return False
    _, _, offset = profiles[0]
    return all(pv(value) == 0 for value in offset)


def _base_rectangle(shape):
    """Get an XY rectangular plate's defining dimensions.

    For a feature chain, follow its original base; no bounding-box guesses.
    The result is valid for the supported base-rectangle feature family only.
    """
    if shape.kind == "rectangle":
        return shape.data, (0, 0, 0), None
    if shape.kind == "box":
        length, width, height, anchor = shape.data
        corner = _box_corner_from_anchor(
            length,
            width,
            height,
            (0, 0, 0),
            anchor,
        )
        return (length, width), corner, height
    if shape.kind == "placed_box":
        box, x, y, z, anchor = shape.data
        if box.kind != "box":
            raise ValueError("placed_box must wrap a Box")
        length, width, height, _anchor = box.data
        corner = _box_corner_from_anchor(
            length,
            width,
            height,
            (x, y, z),
            anchor,
        )
        return (length, width), corner, height
    if shape.kind == "tapered_box":
        # A tapered Box keeps its original front XY footprint and Z datum.
        # Explicit rear-plane sketches use this nominal reference, NOT the
        # smaller rear-face perimeter, and SolidCraft owns the actual BRep.
        parent, from_z, inset = shape.data
        return _base_rectangle(parent)
    if shape.kind == "positioned":
        child, x, y, z = shape.data
        if child.kind == "rectangle":
            return child.data, (x, y, z), None
    if shape.kind == "sketch_base_extrusion":
        (
            _, plane, origin, plane_offset, profiles, height, direction,
            _operations, _profile_picks, _exact_regions, rotation,
        ) = shape.data
        if (
            plane != "XY"
            or origin is not None
            or plane_offset is not None
            or rotation is not None
            or direction != "positive"
        ):
            raise ValueError("anchoring requires a positive XY rectangular Sketch")
        if len(profiles) != 1 or profiles[0][0].kind != "rectangle":
            raise ValueError("anchoring requires one rectangular Sketch profile")
        profile, profile_anchor, offset = profiles[0]
        width, depth = profile.data
        if profile_anchor is Anchor.CENTER:
            corner = (
                _combine(offset[0], -half(width)),
                _combine(offset[1], -half(depth)),
                0,
            )
        else:
            corner = (offset[0], offset[1], 0)
        return (width, depth), corner, height
    if shape.kind in ("fillet", "chamfer", "shell", "rectangular_pattern", "circular_pattern"):
        return _base_rectangle(shape.data[0])
    if shape.kind in ("union", "difference"):
        return _base_rectangle(shape.data[0])
    raise ValueError("anchor target must be a supported Box or explicit rectangular Sketch extrusion")


def _base_rectangle_center(shape):
    """Return the rectangular base centre without inventing cancelling expressions.

    Attached Sketch coordinates are relative to the centre of the target face.
    Preserve that datum directly when the primitive anchor already defines it,
    instead of rebuilding it as corner + half-size.
    """
    if shape.kind == "rectangle":
        width, depth = shape.data
        return (half(width), half(depth), 0)
    if shape.kind == "box":
        length, width, height, anchor = shape.data
        return _primitive_center_from_anchor(
            (length, width, height),
            (0, 0, 0),
            anchor,
        )
    if shape.kind == "placed_box":
        box, x, y, z, anchor = shape.data
        if box.kind != "box":
            raise ValueError("placed_box must wrap a Box")
        length, width, height, _anchor = box.data
        return _primitive_center_from_anchor(
            (length, width, height),
            (x, y, z),
            anchor,
        )
    if shape.kind == "tapered_box":
        return _base_rectangle_center(shape.data[0])
    if shape.kind == "positioned":
        child, x, y, z = shape.data
        if child.kind == "rectangle":
            width, depth = child.data
            return (
                _combine(x, half(width)),
                _combine(y, half(depth)),
                z,
            )
    if shape.kind == "sketch_base_extrusion":
        (
            _, plane, origin, plane_offset, profiles, _, direction,
            _operations, _profile_picks, _exact_regions, rotation,
        ) = shape.data
        if (
            plane != "XY"
            or origin is not None
            or plane_offset is not None
            or rotation is not None
            or direction != "positive"
        ):
            raise ValueError(
                "anchoring requires a positive XY rectangular Sketch"
            )
        if len(profiles) != 1 or profiles[0][0].kind != "rectangle":
            raise ValueError(
                "anchoring requires one rectangular Sketch profile"
            )
        profile, profile_anchor, offset = profiles[0]
        width, depth = profile.data
        if profile_anchor is Anchor.CENTER:
            return (offset[0], offset[1], 0)
        return (
            _combine(offset[0], half(width)),
            _combine(offset[1], half(depth)),
            0,
        )
    if shape.kind in (
        "fillet", "chamfer", "shell", "rectangular_pattern", "circular_pattern",
        "union", "difference",
    ):
        return _base_rectangle_center(shape.data[0])
    raise ValueError(
        "anchor target must be a supported Box or explicit rectangular Sketch extrusion"
    )


def _shell_thickness(shape):
    """Return the active shell wall thickness in a supported feature chain."""
    if shape.kind == "shell":
        return shape.data[1]
    if shape.kind in (
        "fillet", "chamfer", "union", "difference", "rectangular_pattern", "circular_pattern"
    ):
        return _shell_thickness(shape.data[0])
    return None


def _combine(*terms):
    """Compose symbolic coordinates using the same named model dimensions."""
    from .core import (
        Expression,
        Parameter,
        _scalar_ir_value,
        parameters_in,
        number_text,
    )
    from .scalar_ir import ScalarBinaryIR

    numeric = sum(pv(x) for x in terms)
    used = parameters_in(*terms)
    if not used:
        return numeric
    symbolic = []
    literal = 0
    semantic_terms = []
    for term in terms:
        semantic = _scalar_ir_value(term)
        if semantic is not None:
            semantic_terms.append(semantic)
        if isinstance(term, (Parameter, Expression)):
            text_value = str(command_value(term))
            symbolic.append(
                text_value
                if text_value.startswith("(") and text_value.endswith(")")
                else f"({text_value})"
            )
        else:
            literal += pv(term)
    expression = " + ".join(symbolic)
    if literal:
        expression += f" + ({number_text(literal)} mm)"

    scalar_ir = None
    if len(semantic_terms) == len(terms):
        scalar_ir = semantic_terms[0]
        for semantic in semantic_terms[1:]:
            scalar_ir = ScalarBinaryIR("add", scalar_ir, semantic)

    return Expression(numeric, expression, used, scalar_ir)

def _bound_offset(value, size, axis):
    """Resolve X/Y MIN/CENTER/MAX to an offset from the parent axis centre."""
    if not isinstance(value, _BoundOffset):
        return value
    if value.axis != axis:
        raise ValueError(f"{axis} offset cannot use {value.axis} bounds")
    if value.reference == "min":
        return _combine(-(half(size)), value.delta)
    if value.reference == "center":
        return value.delta
    if value.reference == "max":
        return _combine(half(size), value.delta)
    raise ValueError(f"unknown bound reference {value.reference!r}")


def _anchored_features(shape):
    """Resolve relative placement and retain two native reference edges.

    Only rectangular XY bases are currently supported. For a face on the
    original base plate, two perpendicular straight edges locate the center.
    Native references follow those edges after a parameter edit. The numeric
    pick points are merely initial selectors, not the dimensional relationship.
    """
    from .core import Anchor, Axis, Depth
    if shape.kind != "anchored":
        raise ValueError("expected an anchored feature")
    child, target, parent_anchor, child_anchor, offset = shape.data
    if parent_anchor not in (
        Anchor.CENTER, Anchor.TOP, Anchor.BOTTOM, Anchor.INNER_BOTTOM
    ):
        raise ValueError(
            "within-component placement lowering currently supports CENTER, "
            "TOP, BOTTOM and INNER_BOTTOM; this side Faces selection is a "
            "native placement/topology limitation"
        )
    (width, depth), (x, y, z), thickness = _base_rectangle(target)
    if thickness is None:
        raise ValueError("anchor target must be an extruded Rectangle2D")
    if (
        not _is_unshifted_rectangular_base(target)
        and (pv(x) != 0 or pv(y) != 0 or pv(z) != 0)
    ):
        raise ValueError("native references require an unshifted supported base")
    # The original rectangular base is not necessarily the highest face:
    # after a joined boss, Anchor.TOP must resolve to that boss's top.
    # A circular boss has no suitable pair of straight reference edges,
    # so a native Hole on its top uses a numeric face pick instead.
    on_boss = False
    if target.kind == "union":
        previous, boss = target.data
        if boss.kind == "anchored":
            boss_feature, boss_parent, boss_anchor, boss_child, boss_offset = boss.data
            if (boss_feature.kind == "cylinder" and boss_parent == previous
                    and boss_anchor is Anchor.TOP and boss_child is Anchor.BOTTOM
                    and all(pv(v) == 0 for v in boss_offset)):
                boss_height, boss_diameter, boss_axis, _boss_anchor = boss_feature.data
                if boss_axis != "Z":
                    raise ValueError("attached boss Cylinder must use Axis.Z")
                _require_positive_local = pv(boss_height) > 0 and pv(boss_diameter) > 0
                if not _require_positive_local:
                    raise ValueError("invalid attached boss")
                on_boss = True
            # Other joins (including attached Hole features) do not raise
            # the top surface; the rectangular top remains the reference.
    if parent_anchor is Anchor.TOP:
        face_z = (
            _combine(z, thickness, boss_height)
            if on_boss
            else _combine(z, thickness)
        )
    elif parent_anchor is Anchor.BOTTOM:
        face_z = z
    elif parent_anchor is Anchor.INNER_BOTTOM:
        wall = _shell_thickness(target)
        if wall is None:
            raise ValueError("Anchor.INNER_BOTTOM requires a shelled body")
        face_z = _combine(z, wall)
    else:
        face_z = _combine(z, half(thickness))
    feature, shifts = child, [(0, None)]
    if feature.kind not in (
            "cylinder", "hole", "lip", "snap_fit", "boss", "rest"):
        raise ValueError("unsupported anchored feature")
    if feature.kind == "hole":
        if parent_anchor not in (Anchor.TOP, Anchor.BOTTOM):
            raise ValueError("Hole must be placed on a planar exterior face")
        if child_anchor is not Anchor.BOTTOM:
            raise ValueError("Hole uses its entry point, not a volume center")
    if feature.kind in ("lip", "snap_fit", "boss", "rest"):
        if child_anchor is not Anchor.BOTTOM:
            raise ValueError("plastic features use their supporting point as Anchor.BOTTOM")
        if parent_anchor not in (Anchor.TOP, Anchor.BOTTOM, Anchor.INNER_BOTTOM):
            raise ValueError("plastic features require a supported planar anchor")
        height = None
    else:
        height = feature.data[0] if feature.kind == "cylinder" else None
    if feature.kind == "cylinder":
        if feature.data[2] != "Z":
            raise ValueError("attached Cylinder must use Axis.Z")
        if child_anchor is Anchor.BOTTOM:
            base_z = face_z
        elif child_anchor is Anchor.CENTER:
            base_z = _combine(face_z, -(half(height)))
        else:
            base_z = _combine(face_z, -height)
    else:
        base_z = face_z
    result = []
    offset_x = _bound_offset(offset[0], width, "X")
    offset_y = _bound_offset(offset[1], depth, "Y")
    for shift, axis in shifts:
        dx, dy = ((shift, 0) if axis is Axis.X else
                  ((0, shift) if axis is Axis.Y else (0, 0)))
        xx = _combine(x, half(width), offset_x, dx)
        yy = _combine(y, half(depth), offset_y, dy)
        # The edge samples are intentionally strictly within straight segments
        # on filleted rectangular faces (midpoints, not rounded corners).
        if not on_boss and parent_anchor in (Anchor.TOP, Anchor.BOTTOM) and child_anchor is Anchor.BOTTOM:
            refs = [
                {"edge": [pv(x), pv(y) + half(pv(depth)), pv(face_z)],
                 "distance": command_value(_combine(half(width), offset_x, dx))},
                {"edge": [pv(x) + half(pv(width)), pv(y), pv(face_z)],
                 "distance": command_value(_combine(half(depth), offset_y, dy))}
            ]
        else:
            refs = None
        # Native solid.hole uses a numeric authoring pick. For holes on the
        # joined circular boss no stable straight-edge references exist yet.
        # Do not pass unevaluated expressions as its position coordinates.
        if feature.kind == "hole" and refs:
            # The Hole backend below emits sketch.circle.center, so its planar
            # centre may stay symbolic. The numeric Z value is only an
            # authoring pick for the supporting face.
            position = [
                command_value(xx),
                command_value(yy),
                pv(base_z),
            ]
        elif feature.kind in ("hole", "lip", "snap_fit", "boss", "rest") or refs:
            position = [pv(xx), pv(yy), pv(base_z)]
        else:
            position = [
                command_value(xx),
                command_value(yy),
                command_value(base_z),
            ]
        result.append((feature, position, refs))
    return result


