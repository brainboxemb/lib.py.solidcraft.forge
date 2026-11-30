"""Typed feature, profile and Sketch frontend object contracts."""

import unittest
from dataclasses import FrozenInstanceError

from scpf import (
    Anchor,
    Axis,
    Box,
    Boss,
    Circle2D,
    CounterboreHole,
    CountersinkHole,
    Depth,
    Hole,
    Lip,
    Polygon2D,
    Rectangle2D,
    Rest,
    RoundedRectangle2D,
    Sketch,
    SlotCenterToCenter2D,
    SnapFit,
    ThreadedHole,
)
from scpf.explicit_sketch import Sketch as CompatibilitySketch
from scpf.frontend.features import (
    BossFeatureShape,
    HoleFeatureShape,
    LipFeatureShape,
    RestFeatureShape,
    SnapFitFeatureShape,
)
from scpf.frontend.profiles import (
    CircleProfileShape,
    PolygonProfileShape,
    RectangleProfileShape,
    RoundedRectangleProfileShape,
    SlotCenterToCenterProfileShape,
)
from scpf.frontend.sheet_metal import SheetBaseShape
from scpf.frontend.sketch import (
    AttachedSketchExtrusionShape,
    Sketch as FrontendSketch,
    SketchRevolveShape,
    StandaloneSketchExtrusionShape,
)
from scpf.ir import (
    ExtrudeIR,
    HoleIR,
    RevolveIR,
    SheetBaseIR,
    normalize_shape,
)


class TypedFeatureProfileSketchTests(unittest.TestCase):
    def test_feature_factories_return_named_immutable_objects(self):
        cases = (
            (Hole(d=5), HoleFeatureShape),
            (
                CounterboreHole(d=5, counterbore_d=10, counterbore_depth=3),
                HoleFeatureShape,
            ),
            (
                CountersinkHole(d=5, countersink_d=10),
                HoleFeatureShape,
            ),
            (
                ThreadedHole(thread="M6", d=5, thread_depth=8),
                HoleFeatureShape,
            ),
            (Lip(width=2, height=3), LipFeatureShape),
            (
                SnapFit(
                    length=20,
                    thickness=2,
                    width=8,
                    catch_depth=1.5,
                    catch_length=4,
                    hook=(1, 0, 0),
                ),
                SnapFitFeatureShape,
            ),
            (Boss(d=7, h=12, hole_d=2.5), BossFeatureShape),
            (Rest(width=12, height=4, length=30, along=(1, 0, 0)), RestFeatureShape),
        )
        for authored, expected in cases:
            with self.subTest(expected=expected.__name__):
                self.assertIsInstance(authored, expected)
                with self.assertRaises(FrozenInstanceError):
                    authored.extra_state = "changed"
                self.assertFalse(hasattr(authored, "kind"))
                self.assertFalse(hasattr(authored, "data"))

        hole = cases[0][0]
        self.assertEqual(hole.hole_type, "simple")
        self.assertEqual(hole.diameter, 5)
        self.assertIs(hole.depth, Depth.THROUGH_ALL)

    def test_hole_family_rejects_invalid_authored_dimensions(self):
        cases = (
            lambda: Hole(d=0),
            lambda: CounterboreHole(
                d=6,
                counterbore_d=6,
                counterbore_depth=3,
            ),
            lambda: CounterboreHole(
                d=6,
                counterbore_d=10,
                counterbore_depth=0,
            ),
            lambda: CountersinkHole(d=6, countersink_d=6),
            lambda: CountersinkHole(
                d=6,
                countersink_d=10,
                countersink_angle=180,
            ),
            lambda: ThreadedHole(thread=""),
            lambda: ThreadedHole(thread="M6", hand="clockwise"),
            lambda: ThreadedHole(thread="M6", thread_depth=0),
            lambda: ThreadedHole(thread="M6", ease_out="medium"),
        )
        for build in cases:
            with self.subTest(build=build):
                with self.assertRaises(ValueError):
                    build()

    def test_profile_factories_return_named_objects(self):
        cases = (
            (Rectangle2D(40, 20), RectangleProfileShape),
            (RoundedRectangle2D(40, 20, 3), RoundedRectangleProfileShape),
            (Circle2D(d=8), CircleProfileShape),
            (
                Polygon2D(((0, 0), (20, 0), (20, 10), (0, 10))),
                PolygonProfileShape,
            ),
            (
                SlotCenterToCenter2D((-10, 0), (10, 0), 6),
                SlotCenterToCenterProfileShape,
            ),
        )
        for authored, expected in cases:
            with self.subTest(expected=expected.__name__):
                self.assertIsInstance(authored, expected)

        circle = cases[2][0]
        self.assertEqual(circle.diameter, 8)
        polygon = cases[3][0]
        self.assertEqual(polygon.points[2], (20, 10))

    def test_sketch_owner_and_compatibility_facade_share_identity(self):
        self.assertIs(Sketch, FrontendSketch)
        self.assertIs(CompatibilitySketch, FrontendSketch)
        self.assertEqual(FrontendSketch.__module__, "scpf.frontend.sketch")

    def test_sketch_consumers_return_typed_objects(self):
        with Sketch(name="PlateProfile", plane="XY") as sketch:
            Rectangle2D(40, 20)
        extrude = sketch.extrude(8)
        self.assertIsInstance(extrude, StandaloneSketchExtrusionShape)
        self.assertEqual(extrude.sketch_name, "PlateProfile")
        self.assertEqual(extrude.distance, 8)
        self.assertIsInstance(normalize_shape(extrude).root, ExtrudeIR)

        with Sketch(name="Turned", plane="XZ") as revolved:
            Rectangle2D(8, 20)
        revolve = revolved.revolve(axis=Axis.X, angle=180)
        self.assertIsInstance(revolve, SketchRevolveShape)
        self.assertEqual(revolve.angle, 180)
        self.assertIsInstance(normalize_shape(revolve).root, RevolveIR)

        with Sketch(name="Blank", plane="XY") as blank:
            Rectangle2D(80, 40)
        sheet = blank.sheet_metal(thickness=2, bend_radius=2)
        self.assertIsInstance(sheet, SheetBaseShape)
        self.assertEqual(sheet.rule_name, "Forge Sheet")
        self.assertIsInstance(normalize_shape(sheet).root, SheetBaseIR)

        plate = Box(80, 50, 12, anchor=Anchor.BOTTOM)
        with Sketch(name="Bore", on=plate, parent=Anchor.TOP) as attached:
            Circle2D(d=8)
        cut = attached.extrude(Depth.THROUGH_ALL)
        self.assertIsInstance(cut, AttachedSketchExtrusionShape)
        self.assertIs(cut.target, plate)

    def test_ir_reads_named_feature_state(self):
        plate = Box(40, 30, 10, anchor=Anchor.BOTTOM)
        hole = Hole(d=5)
        placed = hole.at(0, 0, 10)
        cut = plate - placed

        self.assertFalse(hasattr(hole, "kind"))
        self.assertFalse(hasattr(hole, "data"))
        root = normalize_shape(cut).root
        self.assertIsInstance(root, HoleIR)
        self.assertEqual(root.diameter, 5)

    def test_ir_reads_named_sketch_state(self):
        with Sketch(name="TypedProfile", plane="XY") as sketch:
            profile = Circle2D(d=10)
        extrude = sketch.extrude(6)

        self.assertFalse(hasattr(profile, "kind"))
        self.assertFalse(hasattr(profile, "data"))
        self.assertFalse(hasattr(extrude, "kind"))
        self.assertFalse(hasattr(extrude, "data"))
        root = normalize_shape(extrude).root

        self.assertIsInstance(root, ExtrudeIR)
        self.assertEqual(root.distance, 6)
        self.assertEqual(root.sketch.profiles[0].diameter, 10)


if __name__ == "__main__":
    unittest.main()
