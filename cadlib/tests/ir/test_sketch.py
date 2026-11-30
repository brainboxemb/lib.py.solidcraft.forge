"""OO Sketch/profile authoring -> semantic IR contracts."""
import unittest

from scpf import (
    Axis,
    AxisLine,
    Box,
    Circle2D,
    Ellipse2D,
    Parameter,
    Polygon2D,
    Rectangle2D,
    RoundedRectangle2D,
    Sketch,
    SlotArcCenter2D,
    SlotArcThreePoint2D,
    SlotCenterPoint2D,
    SlotCenterToCenter2D,
    SlotOverall2D,
)
from scpf.ir import (
    CircleProfileIR,
    EllipseProfileIR,
    ExtrudeIR,
    PlaneIR,
    PolygonProfileIR,
    RectangleProfileIR,
    RegionIR,
    RevolveIR,
    RoundedRectangleProfileIR,
    SketchCoordinateDimensionIR,
    SketchLengthDimensionIR,
    SketchLineIR,
    SketchOrientationConstraintIR,
    SketchPointIR,
    SketchRelationsIR,
    SlotProfileIR,
    normalize_shape,
)


class SketchAuthoringIRTests(unittest.TestCase):
    def test_rectangle_profiles_keep_dimensions_and_offsets(self):
        width = Parameter("width", 40)
        depth = Parameter("depth", 20)
        x = Parameter("x", 7)
        with Sketch(name="Rectangle", plane="XY") as sketch:
            rectangle = Rectangle2D(width, depth)
            sketch.add(rectangle, offset=(x, 3))

        model = normalize_shape(sketch.extrude(8, sym=True))
        self.assertIsInstance(model.root, ExtrudeIR)
        profile = model.root.sketch.profiles[0]
        self.assertIsInstance(profile, RectangleProfileIR)
        self.assertIs(profile.width, width)
        self.assertIs(profile.depth, depth)
        self.assertEqual(profile.center, (x, 3))
        self.assertEqual(model.root.direction, "symmetric")

    def test_ellipse_profile_keeps_major_minor_dimensions_and_offset(self):
        width = Parameter("ellipse_width", 50)
        depth = Parameter("ellipse_depth", 30)
        x = Parameter("ellipse_x", 7)
        with Sketch(name="Ellipse", plane="XY") as sketch:
            ellipse = Ellipse2D(width, depth)
            sketch.add(ellipse, offset=(x, -3))

        model = normalize_shape(sketch.extrude(12))
        self.assertIsInstance(model.root, ExtrudeIR)
        profile = model.root.sketch.profiles[0]
        self.assertIsInstance(profile, EllipseProfileIR)
        self.assertIs(profile.width, width)
        self.assertIs(profile.depth, depth)
        self.assertEqual(profile.center, (x, -3))
        roles = {parameter.name: parameter.roles for parameter in model.parameters}
        self.assertEqual(roles["ellipse_width"], ("length",))
        self.assertEqual(roles["ellipse_depth"], ("length",))
        self.assertEqual(roles["ellipse_x"], ("length",))

    def test_ellipse_requires_positive_x_major_dimensions(self):
        for width, depth in ((0, 20), (40, 0), (20, 40)):
            with self.subTest(width=width, depth=depth), self.assertRaises(ValueError):
                with Sketch(name="InvalidEllipse", plane="XY"):
                    Ellipse2D(width, depth)

    def test_rounded_rectangle_and_slot_are_semantic_profiles(self):
        radius = Parameter("radius", 4)
        with Sketch(name="Rounded", plane="XZ") as rounded:
            RoundedRectangle2D(50, 24, radius)
        rounded_model = normalize_shape(rounded.extrude(-6))
        rounded_profile = rounded_model.root.sketch.profiles[0]
        self.assertIsInstance(rounded_profile, RoundedRectangleProfileIR)
        self.assertIs(rounded_profile.radius, radius)

        with Sketch(name="Slot", plane="XY") as slot_sketch:
            SlotCenterToCenter2D((-12, 0), (12, 0), 6)
        slot_model = normalize_shape(slot_sketch.extrude(5))
        slot_profile = slot_model.root.sketch.profiles[0]
        self.assertIsInstance(slot_profile, SlotProfileIR)
        self.assertEqual(slot_profile.construction, "center_to_center")



    def test_slot_profile_family_is_semantic(self):
        cases = (
            ("center_to_center", lambda: SlotCenterToCenter2D((-12, 0), (12, 0), 6)),
            ("overall", lambda: SlotOverall2D((-15, 0), (15, 0), 6)),
            ("center_point", lambda: SlotCenterPoint2D((0, 0), (12, 0), 6)),
            (
                "arc_three_point",
                lambda: SlotArcThreePoint2D((-12, 0), (0, 8), (12, 0), 6),
            ),
            (
                "arc_center_sweep",
                lambda: SlotArcCenter2D((0, 0), (12, 0), 6, sweep=120),
            ),
            (
                "arc_center_end",
                lambda: SlotArcCenter2D((0, 0), (12, 0), 6, end=(0, 12)),
            ),
        )
        for index, (construction, factory) in enumerate(cases, start=1):
            with self.subTest(construction=construction):
                with Sketch(name=f"Slot{index}", plane="XY") as sketch:
                    factory()
                profile = normalize_shape(
                    sketch.extrude(5)
                ).root.sketch.profiles[0]
                self.assertIsInstance(profile, SlotProfileIR)
                self.assertEqual(profile.construction, construction)

    def test_parameterized_slot_and_profile_offsets_remain_semantic(self):
        length = Parameter("slot_length", 30)
        width = Parameter("slot_width", 8)
        x = Parameter("slot_x", 5)
        with Sketch(name="ParametricSlot", plane="XY") as sketch:
            slot = SlotCenterToCenter2D(
                (-length / 2, 0),
                (length / 2, 0),
                width,
            )
            sketch.add(slot, offset=(x, 4))
        model = normalize_shape(sketch.extrude(6))
        profile = model.root.sketch.profiles[0]
        self.assertIsInstance(profile, SlotProfileIR)
        self.assertEqual(profile.offset, (x, 4))
        self.assertIs(profile.width, width)
        self.assertEqual(
            {parameter.name for parameter in model.parameters},
            {"slot_length", "slot_width", "slot_x"},
        )

        circle_x = Parameter("circle_x", 9)
        with Sketch(name="OffsetCircle", plane="XY") as circle_sketch:
            circle = Circle2D(d=10)
            circle_sketch.add(circle, offset=(circle_x, -3))
        circle_profile = normalize_shape(
            circle_sketch.extrude(4)
        ).root.sketch.profiles[0]
        self.assertIsInstance(circle_profile, CircleProfileIR)
        self.assertEqual(circle_profile.center, (circle_x, -3))

        polygon_x = Parameter("polygon_x", 6)
        with Sketch(name="OffsetPolygon", plane="XY") as polygon_sketch:
            polygon = Polygon2D(
                [(-10, -5), (10, -5), (10, 5), (-10, 5)],
                plane="XY",
            )
            polygon_sketch.add(polygon, offset=(polygon_x, 2))
        polygon_profile = normalize_shape(
            polygon_sketch.extrude(4)
        ).root.sketch.profiles[0]
        self.assertIsInstance(polygon_profile, PolygonProfileIR)
        self.assertIn("polygon_x", str(polygon_profile.points[0][0]))

    def test_exact_region_selection_is_semantic_for_nested_profiles(self):
        with Sketch(name="Three circles", plane="XY") as sketch:
            Circle2D(d=10)
            Circle2D(d=8)
            Circle2D(d=6)

        annulus = normalize_shape(
            sketch.extrude(
                20,
                profiles=[(4.5, 0)],
                exact_regions=True,
            )
        ).root
        self.assertEqual(
            annulus.regions,
            (RegionIR(outer=0, holes=(1,)),),
        )

        inner = normalize_shape(
            sketch.extrude(
                20,
                profiles=[(2, 0)],
                exact_regions=True,
            )
        ).root
        self.assertEqual(inner.regions, (RegionIR(outer=2),))

        for point in ((5, 0), (6, 0)):
            with self.subTest(point=point):
                with self.assertRaisesRegex(
                    ValueError,
                    "exact Sketch region pick",
                ):
                    normalize_shape(
                        sketch.extrude(
                            20,
                            profiles=[point],
                            exact_regions=True,
                        )
                    )

    def test_region_ir_rejects_invalid_profile_membership_shape(self):
        for kwargs in (
            {"outer": -1},
            {"outer": True},
            {"outer": 0, "holes": [1]},
            {"outer": 0, "holes": (-1,)},
            {"outer": 0, "holes": (0,)},
            {"outer": 0, "holes": (1, 1)},
        ):
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(ValueError):
                    RegionIR(**kwargs)

    def test_symbolic_explicit_and_shifted_sketch_frames_are_semantic(self):
        frame_x = Parameter("frame_x", 12)
        with Sketch(
            name="RotatedTool",
            plane="XY",
            origin=(frame_x, 3, 0),
            rotation=(0, 0, 45),
        ) as tool_profile:
            Polygon2D([(0, 0), (6, 0), (0, 6)])
        tool = normalize_shape(tool_profile.extrude(8)).root
        self.assertEqual(tool.sketch.plane.origin[0], frame_x)
        self.assertEqual(tool.sketch.rotation, (0, 0, 45))

        axis_x = Parameter("axis_x", 8)
        axis_z = Parameter("axis_z", 3)
        panel = Box(80, 46, 10)
        with Sketch(
            name="ShiftedPassThrough",
            plane="XY",
            offset=axis_z,
        ) as profile:
            Polygon2D(
                [(12, -5), (16, -5), (16, 5), (12, 5)],
                plane="XY",
            )
        root = normalize_shape(
            panel - profile.revolve(
                axis=AxisLine(
                    Axis.Y,
                    origin=(axis_x, 0, axis_z),
                )
            )
        ).root
        self.assertIsInstance(root, RevolveIR)
        self.assertEqual(
            root.sketch.plane,
            PlaneIR("XY", origin=(0, 0, axis_z)),
        )

    def test_sketch_relation_graph_rejects_missing_semantic_references(self):
        with self.assertRaisesRegex(ValueError, "missing semantic point"):
            SketchRelationsIR(
                points=(SketchPointIR((0, 0)),),
                lines=(SketchLineIR(0, 1),),
            )
        with self.assertRaisesRegex(ValueError, "missing semantic line"):
            SketchRelationsIR(
                points=(
                    SketchPointIR((0, 0)),
                    SketchPointIR((1, 0)),
                ),
                lines=(SketchLineIR(0, 1),),
                constraints=(
                    SketchOrientationConstraintIR(1, "horizontal"),
                ),
            )
        with self.assertRaisesRegex(ValueError, "coordinate dimension references"):
            SketchRelationsIR(
                points=(
                    SketchPointIR((0, 0)),
                    SketchPointIR((1, 0)),
                ),
                lines=(SketchLineIR(0, 1),),
                coordinate_dimensions=(
                    SketchCoordinateDimensionIR(2, "x", 1),
                ),
            )

if __name__ == "__main__":
    unittest.main()
