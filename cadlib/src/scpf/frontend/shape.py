"""Own the common Shape authoring facade and feature-scope mechanics.

Inputs: typed frontend history objects and compatibility construction state.
Outputs: fluent Shape/TypedShape behavior and feature-tree authoring helpers.
Lifecycle: Active frontend base owner; kind/data is compatibility state, not new semantics.
"""

from contextvars import ContextVar
from copy import copy
from dataclasses import FrozenInstanceError, dataclass, field
from typing import Any

from .selectors import Anchor, Axis, Edges, Faces

_ACTIVE_FEATURE_SCOPE = ContextVar("scpf_active_feature_scope", default=None)
_FEATURE_TRANSPARENT_KINDS = frozenset({
    "translated", "placed3d", "anchored", "labeled",
    "material_assignment", "appearance_assignment", "exported_feature",
    "named_feature",
})
_FEATURE_HISTORY_CHAIN_KINDS = frozenset({
    "union", "difference", "intersection", "fillet", "chamfer", "shell",
    "rectangular_pattern", "circular_pattern", "sheet_fold",
    "sheet_edge_flange", "sheet_hem", "sheet_path_flange", "sheet_perforate",
    "solid_transform",
})


def feature(name, *, suppressed=False):
    """Author and name exactly one suppressible CAD history feature.

    Parameters:
        name: Component-local public feature identity.
        suppressed: Initial history state before any final-model configuration.

    Use when:
        A normal CAD operation should become a stable semantic feature that a
        final model can configure directly. The scope captures exactly one
        history operation; helper Sketch/profile construction should happen
        outside the scope.

    Example:
        with feature("panel_pin", suppressed=True) as panel_pin:
            body = body - cutter
        model.configure(
            active="Small",
            columns=(panel_pin,),
            rows={"Small": (True,), "Large": (False,)},
        )
    """
    return _FeatureScope(name, suppressed)

@dataclass(frozen=True)
class Shape:
    """Store Forge authoring geometry and feature intent before IR normalization.

    Parameters:
        kind: Forge node type. Public constructors set this; normal model code should not invent kind values.
        data: Data stored for that node type. Public constructors and methods build this payload.

    Use when:
        Shape values are normally returned by constructors such as Box(),
        Cylinder(), Hole() and Sketch.extrude(), then transformed or combined
        with the supported Shape methods/operators.

    Limits:
        Shape is Forge's frontend authoring representation, not a native CAD
        BRep. The runner normalizes final Shape intent into semantic ModelIR
        before backend lowering; the selected native CAD engine owns final BRep
        and feature history. Users normally do not instantiate Shape(kind, data)
        directly.

    Example:
        body = Box(80, 50, 12)
    """

    kind: str
    data: Any
    _configuration: object | None = field(
        default=None,
        repr=False,
        compare=False,
    )

    def __post_init__(self):
        scope = _ACTIVE_FEATURE_SCOPE.get()
        if scope is not None:
            scope._register(self)

    def _alignment_center(self):
        """Return a typed center when this Shape owns primitive semantics."""
        return None

    def _place_at_coordinates(self, x, y, z, anchor):
        """Allow typed primitive subclasses to own absolute placement."""
        return None

    def __getattr__(self, name):
        if name == "group":
            raise AttributeError(
                "Shape has no group(). group() changes SolidCraft browser "
                "hierarchy for component occurrences or Assemblies. Keep one "
                "physical part's geometry as a Shape; model separate physical "
                "parts as components/occurrences."
            )
        raise AttributeError(f"Shape has no attribute {name!r}")

    def __and__(self, other):
        from .operations import BooleanShape, _csg_operand
        return BooleanShape(
            "intersect",
            self,
            _csg_operand(self, other, "&"),
        )

    def __add__(self, other):
        from .operations import BooleanShape, _csg_operand
        return BooleanShape(
            "join",
            self,
            _csg_operand(self, other, "+"),
        )

    def __or__(self, other):
        return self + other

    def __sub__(self, other):
        from .operations import BooleanShape, _csg_operand
        return BooleanShape(
            "cut",
            self,
            _csg_operand(self, other, "-"),
        )

    def configure(self, *, active, columns, rows, drives=None):
        """Attach editable configuration intent to this final model.

        Parameters:
            active: Name of the active row.
            columns: Existing Parameter or authored feature handles.
            rows: Ordered mapping of row names to cells.
            drives: Optional mapping of checkbox names to (Parameter, value)
                pairs. A drive is disabled by default; when enabled it drives
                that configured Parameter to the given value, and when disabled
                the active row owns the value again.

        Configuration is final-model presentation/behavior metadata. The Shape
        itself remains the return value so normal model code can build first,
        call configure(), and then return the model.
        """
        from .configuration import _configure_model
        return _configure_model(
            self,
            active=active,
            columns=columns,
            rows=rows,
            drives=drives,
        )

    def export_feature(self, name):
        """Export this Forge-authored feature through a reusable component.

        The export name is component-local Forge API identity. It is not a
        SolidCraft history name and is resolved only after the component
        definition has been compiled.
        """
        from .history import ExportedFeatureShape
        return ExportedFeatureShape(self, name)

    def move(self, x=0, y=0, z=0):
        """Translate supported geometry without adding a Move history feature.

        Parameters:
            x: Translation along world X in mm.
            y: Translation along world Y in mm.
            z: Translation along world Z in mm.

        Use when:
            Shift primitives, supported CSG trees, or a standalone Sketch
            extrusion as geometric authoring intent. Parameter/Expression
            offsets remain symbolic.

        Limits:
            move() is not the native history-feature transform API. Use
            transform() when the translation/rotation itself must exist as one
            suppressible SolidCraft Move/Copy feature. Feature-relative bodies
            such as fillet, shell and pattern histories remain outside move().
        """
        from .placement import TranslationShape
        return TranslationShape(self, (x, y, z))

    def transform(
        self,
        *,
        translate=(0, 0, 0),
        axis=Axis.Z,
        angle=0,
        origin=(0, 0, 0),
    ):
        """Author one native rigid-body transform history feature.

        Translation and rotation are stored in the same SolidCraft Move/Copy
        feature so one feature scope suppresses the complete positional state.
        """
        from .operations import SolidTransformShape
        return SolidTransformShape(
            self,
            translate=translate,
            axis=axis,
            angle=angle,
            origin=origin,
        )

    def taper(self, *, from_z, inset):
        """Make a box with a flat front and continuously tapered rear walls.

        Parameters:
            from_z: Height above the Box bottom face where taper begins.
            inset: Inward offset per side at the Box top face.

        Use when:
            Keep a straight lower Box section and taper all four side walls
            inward toward the top while retaining editable native CAD intent.

        Limits:
            taper() currently requires a Box. from_z is measured from the Box
            bottom face independent of its anchor, and inset must remain below
            half of the shorter footprint dimension.
        """
        from .operations import TaperedBoxShape
        return TaperedBoxShape(self, from_z=from_z, inset=inset)

    def contour_flange(
        self,
        *,
        distance,
        thickness,
        bend_radius,
        k_factor=0.5,
        rule_name="Forge Sheet",
        flip=False,
        reverse=False,
    ):
        """Create a native contour-flange sheet from an open Sketch chain.

        The receiver must be the Shape returned by Sketch.chain(...).finish().
        Material dimensions define the sheet rule used by the new body; the
        contour feature itself receives only that rule name.
        """
        from .sheet_metal import SheetContourFlangeShape
        return SheetContourFlangeShape(
            self,
            distance=distance,
            thickness=thickness,
            bend_radius=bend_radius,
            k_factor=k_factor,
            rule_name=rule_name,
            flip=flip,
            reverse=reverse,
        )

    def flange(
        self,
        *,
        edges,
        height,
        angle=90,
        height_from=None,
        position=None,
        flip=False,
    ):
        """Add a native edge flange to existing sheet material.

        Parameters:
            edges: Non-empty sequence of fixed XYZ pick points on sheet edges.
            height: Positive flange height in mm.
            angle: Bend angle in degrees. Defaults to 90.
            height_from: Optional native height datum: "outer", "inner" or "tangent".
            position: Optional native bend position: "inside", "outside", "middle", "material_outside" or "tangent".
            flip: Reverse the flange side when True. Defaults to False.

        Use when:
            Grow new sheet material from one or more existing sheet edges while
            inheriting thickness, K-factor and bend radius from the sheet rule.

        Limits:
            This first slice accepts explicit fixed XYZ edge pick points only.
            Per-edge segment dictionaries, corner relief overrides, chained
            bends and radius overrides are intentionally not exposed.
        """
        from .sheet_metal import SheetEdgeFlangeShape
        return SheetEdgeFlangeShape(
            self,
            edges=edges,
            height=height,
            angle=angle,
            height_from=height_from,
            position=position,
            flip=flip,
        )

    def perforate(
        self,
        *,
        diameter,
        pitch,
        margin=None,
        pattern="staggered",
    ):
        """Add a native whole-sheet perforation field.

        Parameters:
            diameter: Positive perforation diameter in mm.
            pitch: Positive centre-to-centre perforation pitch in mm.
            margin: Optional positive clear margin in mm. When omitted,
                SolidCraft uses the perforation diameter.
            pattern: Native perforation layout: "staggered" or "square".
                Defaults to "staggered".

        Use when:
            Describe manufacturing perforations that belong to sheet flat-pattern,
            DXF and measured-volume semantics without cutting repeated B-rep holes.

        Limits:
            This first slice covers the whole sheet only. Sketch/profile-bounded
            local perforation regions are intentionally outside the contract.
        """
        from .sheet_metal import SheetPerforateShape
        return SheetPerforateShape(
            self,
            diameter=diameter,
            pitch=pitch,
            margin=margin,
            pattern=pattern,
        )

    def path_flange(
        self,
        *,
        edge,
        path,
        radius=None,
    ):
        """Add a native path flange to existing sheet material.

        Parameters:
            edge: Fixed XYZ pick point on the existing sheet edge.
            path: Finished open connected Sketch chain describing the flange
                path across that edge.
            radius: Optional positive bend radius in mm. When omitted,
                SolidCraft inherits the active sheet rule.

        Use when:
            Create a multi-leg native flange from an existing sheet edge using
            one reusable open Sketch path.

        Limits:
            The initial SolidCraft 0.45 contract accepts line-only open chains.
            Tangent arcs and generic edge selectors are intentionally rejected
            until the native path-flange runtime proves those contracts.
        """
        from .sheet_metal import SheetPathFlangeShape
        return SheetPathFlangeShape(
            self,
            edge=edge,
            path=path,
            radius=radius,
        )

    def hem(
        self,
        *,
        edges,
        length,
        gap=None,
        flip=False,
    ):
        """Add a native hem to existing sheet material.

        Parameters:
            edges: Non-empty sequence of fixed XYZ pick points on sheet edges.
            length: Positive hem length in mm, measured to the outer face.
            gap: Optional positive clearance in mm between the returned leg and
                the face it folds over. When omitted, SolidCraft uses the sheet
                rule.
            flip: Reverse the hem side when True. Defaults to False.

        Use when:
            Fold one or more existing sheet edges back on the sheet while
            preserving native sheet-metal history and the inherited rule.

        Limits:
            This first slice accepts explicit fixed XYZ edge pick points only.
            Generic edge selectors and compound hem profiles are intentionally
            outside this contract.
        """
        from .sheet_metal import SheetHemShape
        return SheetHemShape(
            self,
            edges=edges,
            length=length,
            gap=gap,
            flip=flip,
        )

    def fold(
        self,
        *,
        line,
        angle=90,
        fixed=None,
        position="centerline",
        flip=False,
    ):
        """Fold existing sheet material along one straight line.

        Parameters:
            line: Either two fixed XY/XYZ points or the Shape returned by
                `Sketch.line(...)`. The Sketch-line form preserves native
                associativity when its endpoints use Parameters/Expressions.
            angle: Bend angle in degrees. Defaults to 90.
            fixed: Optional XYZ point on the side that must stay fixed.
            position: Native bend-line position: "centerline", "start", "end" or "mould". Defaults to "centerline".
            flip: Fold to the opposite side when True. Defaults to False.

        Use when:
            Bend material that already exists in a sheet blank. Dimensions and
            bend allowance come from the sheet's shared rule. Prefer an authored
            Sketch line when the bend line must follow later parameter edits.

        Limits:
            One straight fold line is supported. Fixed-point input remains
            numeric-only; associative input must be one `Sketch.line(...)`
            result.

        Example:
            with Sketch(name="Fold line", plane="XY") as fold_sketch:
                fold_line = fold_sketch.line(
                    start=(20, -(depth / 2)),
                    end=(20, depth / 2),
                )
            sheet.fold(
                line=fold_line,
                angle=90,
                fixed=(-20, 0, 0),
            )
        """
        from .sheet_metal import SheetFoldShape
        return SheetFoldShape(
            self,
            line=line,
            angle=angle,
            fixed=fixed,
            position=position,
            flip=flip,
        )

    def fillet(self, radius, *, edges=Edges.VERTICAL):
        """Round selected solid edges with one radius.

        Parameters:
            radius: Fillet radius in mm.
            edges: Edge selection. Use Edges.from_faces(...) for native face-boundary topology, Edges.VERTICAL, a supported two-direction Box edge selector such as FRONT + LEFT, Edges.from_profile(...), Edges.from_vertices(...) or a non-empty sequence of XYZ edge pick points. Defaults to Edges.VERTICAL.

        Use when:
            Round one or more edges of a supported feature-based body. Fillet
            and chamfer use the same edge-selection forms.

        Limits:
            Edges.from_faces() resolves native SolidCraft topology for supported planar
            cardinal faces. Edges.VERTICAL and cardinal Box edge selectors
            require a supported rectangular body. Named profile/vertex
            selectors require matching Polygon2D ids in a supported extrusion.

        Example:
            body = Box(80, 50, 15)
            rounded = body.fillet(3, edges=Edges.VERTICAL)
        """
        from .modifiers import FilletShape
        return FilletShape(self, radius, edges=edges)

    def chamfer(
        self,
        distance,
        *,
        distance2=None,
        flip=False,
        edges=Edges.VERTICAL,
    ):
        """Chamfer selected solid edges by equal or two native distances.

        Parameters:
            distance: Primary chamfer distance in mm.
            distance2: Optional secondary distance along the adjacent face. Omit for the existing equal-distance chamfer.
            flip: Swap which adjacent face receives the primary/secondary distance. Only meaningful with distance2. Defaults to False.
            edges: Edge selection. Use Edges.from_faces(...) for native face-boundary topology, Edges.VERTICAL, a supported two-direction Box edge selector such as FRONT + LEFT, Edges.from_profile(...), Edges.from_vertices(...) or a non-empty sequence of XYZ edge pick points. Defaults to Edges.VERTICAL.

        Use when:
            Bevel one or more edges of a supported feature-based body. Supply
            distance2 for an asymmetric native two-distance chamfer. Chamfer
            and fillet use the same edge-selection forms.

        Limits:
            Edges.from_faces() resolves native SolidCraft topology for supported planar
            cardinal faces. Edges.VERTICAL and cardinal Box edge selectors
            require a supported rectangular body. Named profile/vertex
            selectors require matching Polygon2D ids in a supported extrusion.
            flip=True requires distance2 because equal-distance chamfers have
            no meaningful primary/secondary face ordering.

        Example:
            body = Box(80, 50, 15)
            bevelled = body.chamfer(
                0.18,
                distance2=0.65,
                edges=Edges.VERTICAL,
            )
        """
        from .modifiers import ChamferShape
        return ChamferShape(
            self,
            distance,
            distance2=distance2,
            flip=flip,
            edges=edges,
        )

    def shell(self, thickness, *, open=Faces.TOP):
        """Hollow a supported solid and leave selected Faces open.

        Parameters:
            thickness: Wall thickness in mm.
            open: Face to remove, or a non-empty sequence of Faces values. Defaults to Faces.TOP.

        Use when:
            Create an enclosure-like body with an even wall thickness while
            removing one or more named planar faces.

        Limits:
            open= must be one Faces value or a non-empty sequence of Faces
            values. Support still depends on the underlying feature tree.

        Example:
            Box(80, 50, 30).shell(2, open=Faces.TOP)
        """
        from .modifiers import ShellShape
        return ShellShape(self, thickness, open=open)

    def with_material(self, name, *, density_g_cm3, color=None):
        """Assign one design-owned physical material to the final body."""
        from .presentation import MaterialAssignmentShape
        return MaterialAssignmentShape(
            self,
            name,
            density_g_cm3=density_g_cm3,
            color=color,
        )

    def with_appearance(self, color):
        """Assign a fixed display appearance color to the final body.

        Parameters:
            color: Hex display color in #RRGGBB form.

        Use when:
            The authored model should open with a specific visual color while
            physical material and BOM semantics remain unchanged.

        Limits:
            This first public contract assigns one opaque fixed color to the
            final body. Apply it after all geometry operations.
        """
        from .presentation import AppearanceAssignmentShape
        return AppearanceAssignmentShape(self, color)

    def at(self, x=0, y=0, z=0, *, anchor=Anchor.CENTER, child=Anchor.CENTER):
        """Place a shape at absolute coordinates or align it to another Shape.

        Parameters:
            x: Absolute X coordinate in mm, or a target Shape for shape-to-shape alignment.
            y: Absolute Y coordinate in mm. Leave at 0 when x is a target Shape.
            z: Absolute Z coordinate in mm. Leave at 0 when x is a target Shape.
            anchor: Datum on this primitive that is placed at the requested coordinate. Defaults to Anchor.CENTER.
            child: Child datum for shape-to-shape alignment. Currently only Anchor.CENTER is supported.

        Use when:
            Use shape.at(x, y, z) for geometric placement. Box, Cylinder,
            Cone and Sphere support their documented anchors. Use shape.at(target) for the
            supported shape-to-shape CENTER alignment.

        Limits:
            Shape-to-shape alignment currently supports CENTER-to-CENTER only.
            at() is geometric placement/alignment; selecting a support face for
            a feature is the job of Shape.on().

        Example:
            pin = Cylinder(d=8, h=20, axis=Axis.X).at(10, 0, 5, anchor=Anchor.LEFT)
            centered = Sphere(5).at(body)
        """
        from .placement import _at_shape
        return _at_shape(self, x, y, z, anchor=anchor, child=child)

    def rectangular_pattern(
        self,
        feature,
        *,
        count,
        spacing,
        direction=Axis.X,
        count2=None,
        spacing2=None,
        direction2=Axis.Y,
        alignment="right",
        alignment2="right",
        reversed=False,
        reversed2=False,
    ):
        """Pattern an existing native history feature in one or two directions.

        Parameters:
            feature: Existing applied feature Shape, or a non-empty sequence of applied feature Shapes. Forge resolves each source to its native history feature.
            count: Number of instances in the first direction. Use a positive integer or direct Parameter.
            spacing: Instance spacing in the first direction, in mm.
            direction: First pattern direction as Axis.X/Y/Z or a non-zero XYZ vector. Defaults to Axis.X.
            count2: Optional instance count for the second direction.
            spacing2: Optional spacing for the second direction, in mm.
            direction2: Second pattern direction as Axis.X/Y/Z or a non-zero XYZ vector. Defaults to Axis.Y.
            alignment: First-direction native alignment: "left", "center" or "right". Defaults to "right".
            alignment2: Second-direction native alignment: "left", "center" or "right". Defaults to "right".
            reversed: Reverse the first native pattern direction. Defaults to False.
            reversed2: Reverse the second native pattern direction. Defaults to False.

        Use when:
            Repeat an already-created native feature while keeping one editable
            SolidCraft rectangular-pattern history feature.

        Limits:
            The source feature must already be part of this Shape. Supplying a
            second direction requires both count2 and spacing2.

        Example:
            plate.rectangular_pattern(cut, count=3, spacing=24, direction=Axis.X, count2=2, spacing2=28)
        """
        from .patterns import RectangularPatternShape
        return RectangularPatternShape(
            self,
            feature,
            count=count,
            spacing=spacing,
            direction=direction,
            count2=count2,
            spacing2=spacing2,
            direction2=direction2,
            alignment=alignment,
            alignment2=alignment2,
            reversed=reversed,
            reversed2=reversed2,
        )

    def circular_pattern(
        self,
        feature,
        *,
        count,
        axis=Axis.Z,
        angle=None,
        origin=None,
        alignment="right",
        reversed=False,
    ):
        """Pattern an existing native history feature around a fixed axis.

        Parameters:
            feature: Existing applied feature Shape, or a non-empty sequence of applied feature Shapes. Forge resolves each source to its native history feature.
            count: Total number of instances including the original. Use a positive integer or direct Parameter.
            axis: Rotation axis as Axis.X/Y/Z, AxisLine, or a non-zero fixed XYZ direction. Defaults to Axis.Z.
            angle: Optional total pattern angle in degrees, as a fixed number or direct Parameter. Omit it for SolidCraft's native 360-degree default.
            origin: Optional legacy XYZ point for a shifted fixed axis. Prefer AxisLine when the axis is shared or parameter-driven. Omit origin when axis is AxisLine.
            alignment: Native alignment: "left", "center" or "right". Defaults to "right".
            reversed: Reverse the native pattern direction. Defaults to False.

        Use when:
            Repeat an already-created native feature around an axis while
            keeping one editable SolidCraft circular-pattern history feature,
            for example a Hole-based bolt circle.

        Limits:
            The source feature must already be part of this Shape. Axis values
            cover principal or fixed XYZ axes. Native construction-axis,
            edge-axis and face-axis selectors are not exposed yet.

        Example:
            flange.circular_pattern(bolt_cut, count=6, axis=Axis.Z)
        """
        from .patterns import CircularPatternShape
        return CircularPatternShape(
            self,
            feature,
            count=count,
            axis=axis,
            angle=angle,
            origin=origin,
            alignment=alignment,
            reversed=reversed,
        )

    def on(self, target, *, face=Faces.TOP, offset=(0, 0)):
        """Place a supported within-component feature on a target face.

        Parameters:
            target: Existing Shape that receives the feature.
            face: Cardinal target surface from the shared Faces vocabulary. Defaults to Faces.TOP.
            offset: In-plane offset from the target face centre, in mm. Defaults to (0, 0).

        Use when:
            Put a Hole or another supported feature on an existing Shape and
            describe its entry/support surface with the same Faces values used
            by shell() and Edges.from_faces().

        Limits:
            All six Faces values are accepted as topology intent. Individual
            placement lowerings may still reject a side face when that native
            SolidCraft placement path has not been qualified yet. Component
            assembly attachment uses Anchor instead.

        Example:
            Hole(d=8).on(plate, face=Faces.TOP, offset=(20, 0))
        """
        from .placement import _on_shape
        return _on_shape(self, target, face=face, offset=offset)

    def attach(self, target, *, parent=Anchor.TOP, child=Anchor.BOTTOM,
               offset=(0, 0)):
        """Anchor a supported feature explicitly to another Shape.

        Parameters:
            target: Existing parent Shape that receives the feature.
            parent: Anchor on the target Shape. Defaults to Anchor.TOP.
            child: Anchor on the feature being placed. Defaults to Anchor.BOTTOM.
            offset: In-plane (x, y) offset on the parent anchor surface, in mm. Defaults to (0, 0).

        Use when:
            Use this lower-level feature-placement form when parent/child
            Anchor references are required explicitly.

        Limits:
            This is legacy within-component feature anchoring. Prefer on() for
            simple face placement. It is separate from component occurrence
            attachment used by assemblies.

        Example:
            Boss(d=7, h=12).attach(case, parent=Anchor.INNER_BOTTOM, offset=(10, 10))
        """
        from .placement import _attach_shape
        return _attach_shape(
            self,
            target,
            parent=parent,
            child=child,
            offset=offset,
        )

class TypedShape(Shape):
    """Immutable frontend object with named semantic state.

    Typed frontend subclasses expose their authored meaning through named
    attributes. kind/data remain a compatibility snapshot only while
    historical compiler paths still consume tagged Shape payloads.
    """

    def __setattr__(self, name, value):
        raise FrozenInstanceError(f"cannot assign to field {name!r}")


def _shape_center(shape):
    """Compatibility facade for placement-owned center resolution."""
    from .placement import _shape_center as resolve
    return resolve(shape)

def _pattern_count(value, label):
    """Compatibility facade for pattern-owned count validation."""
    from .patterns import _pattern_count as validate
    return validate(value, label)

def _pattern_angle(value, label):
    """Compatibility facade for pattern-owned angle validation."""
    from .patterns import _pattern_angle as validate
    return validate(value, label)

def _circular_pattern_axis(axis, origin):
    """Compatibility facade for pattern-owned axis validation."""
    from .patterns import _circular_pattern_axis as validate
    return validate(axis, origin)

def _shape_contains(root, needle):
    """Return whether the exact source Shape is already in a feature tree.

    Typed authoring objects are traversed through named attributes. Raw
    Shape(kind, data) remains the bounded compatibility fallback.
    """
    if root is needle:
        return True
    if isinstance(root, TypedShape):
        for name, value in vars(root).items():
            if name in {
                "kind",
                "data",
                "_configuration",
                "_feature_name",
                "_feature_suppressed",
            }:
                continue
            if _shape_contains(value, needle):
                return True
        return False
    if type(root) is Shape:
        return _shape_contains(root.data, needle)
    if isinstance(root, dict):
        return any(_shape_contains(item, needle) for item in root.values())
    if isinstance(root, (tuple, list)):
        return any(_shape_contains(item, needle) for item in root)
    return False

def _feature_pattern_sources(root, feature, operation):
    """Compatibility facade for pattern-owned feature-source validation."""
    from .patterns import _feature_pattern_sources as validate
    return validate(root, feature, operation)

def _feature_history_step_count(node, created_ids):
    """Count authored history steps on one feature scope's result spine."""
    if not isinstance(node, Shape):
        return 0

    from .history import ExportedFeatureShape
    from .modifiers import ChamferShape, FilletShape, ShellShape
    from .operations import BooleanShape, SolidTransformShape
    from .patterns import CircularPatternShape, RectangularPatternShape
    from .placement import AnchoredFeatureShape, PlacedShape, TranslationShape
    from .presentation import AppearanceAssignmentShape, MaterialAssignmentShape
    from .sheet_metal import (
        SheetEdgeFlangeShape,
        SheetFoldShape,
        SheetHemShape,
        SheetPathFlangeShape,
        SheetPerforateShape,
    )

    transparent = (
        TranslationShape,
        PlacedShape,
        AnchoredFeatureShape,
        MaterialAssignmentShape,
        AppearanceAssignmentShape,
        ExportedFeatureShape,
    )
    if isinstance(node, transparent):
        return _feature_history_step_count(node.source, created_ids)

    chain = (
        BooleanShape,
        FilletShape,
        ChamferShape,
        ShellShape,
        RectangularPatternShape,
        CircularPatternShape,
        SheetFoldShape,
        SheetEdgeFlangeShape,
        SheetHemShape,
        SheetPathFlangeShape,
        SheetPerforateShape,
        SolidTransformShape,
    )
    if isinstance(node, chain):
        parent = node.target if isinstance(node, BooleanShape) else node.source
        return (
            (1 if id(node) in created_ids else 0)
            + _feature_history_step_count(parent, created_ids)
        )

    if type(node) is Shape:
        if node.kind in _FEATURE_TRANSPARENT_KINDS:
            return _feature_history_step_count(node.data[0], created_ids)
        if node.kind in _FEATURE_HISTORY_CHAIN_KINDS:
            return (
                (1 if id(node) in created_ids else 0)
                + _feature_history_step_count(node.data[0], created_ids)
            )

    return 1 if id(node) in created_ids else 0

class _FeatureHandle:
    """Reference one named Forge-authored history feature."""

    def __init__(self, name, suppressed):
        self.name = name
        self.suppressed = suppressed
        self._shape = None

    @property
    def shape(self):
        if self._shape is None:
            raise RuntimeError("feature handle is not bound until its scope exits")
        return self._shape

class _FeatureScope(_FeatureHandle):
    """Capture exactly one Forge history step and name its result."""

    def __init__(self, name, suppressed):
        if (
            not isinstance(name, str)
            or not name.isidentifier()
            or name.startswith("_")
        ):
            raise ValueError("feature name must be a public Python identifier")
        if not isinstance(suppressed, bool):
            raise TypeError("feature suppressed must be True or False")
        super().__init__(name, suppressed)
        self._created = []
        self._token = None

    def _register(self, shape):
        self._created.append(shape)

    def __enter__(self):
        if _ACTIVE_FEATURE_SCOPE.get() is not None:
            raise RuntimeError("feature scopes cannot be nested")
        self._token = _ACTIVE_FEATURE_SCOPE.set(self)
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        token = self._token
        self._token = None
        if token is not None:
            _ACTIVE_FEATURE_SCOPE.reset(token)
        if exc_type is not None:
            return False

        created = tuple(self._created)
        terminals = [
            shape
            for shape in created
            if not any(
                other is not shape and _shape_contains(other, shape)
                for other in created
            )
        ]
        if len(terminals) != 1:
            raise ValueError(
                "feature scope must produce exactly one terminal Shape"
            )

        terminal = terminals[0]
        created_ids = {id(shape) for shape in created}
        if _feature_history_step_count(terminal, created_ids) != 1:
            raise ValueError(
                "feature scope must author exactly one CAD history feature"
            )

        # Preserve the typed authored operation as the named feature source.
        # The outer terminal keeps the historical tagged snapshot for bounded
        # compatibility consumers; semantic normalization uses typed state.
        source = copy(terminal)
        object.__setattr__(terminal, "_feature_name", self.name)
        object.__setattr__(terminal, "_feature_suppressed", self.suppressed)
        object.__setattr__(terminal, "kind", "named_feature")
        object.__setattr__(
            terminal,
            "data",
            (source, self.name, self.suppressed),
        )
        self._shape = terminal
        return False

def _legacy_shape_kind(value, *kinds):
    """Match only the bounded raw Shape compatibility representation.

    Typed frontend subclasses own semantic identity through their class and
    named attributes. Their kind/data fields are snapshots for legacy
    consumers and must not drive new OO -> IR normalization.
    """
    return type(value) is Shape and value.kind in kinds


def _shape(value):
    if not isinstance(value, Shape):
        raise TypeError("boolean operations require a Shape")
    return value
