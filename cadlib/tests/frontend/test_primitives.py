"""Typed frontend primitive object contracts."""

import unittest
from dataclasses import FrozenInstanceError

from scpf import Anchor, Axis, Box, Cone, Cylinder, OvalTube, Parameter, RectTube, Shape, Sphere, Torus, Tube
from scpf.bounds import _AxisAlignedBounds
from scpf.frontend.placement import _shape_center
from scpf.frontend.modifiers import ShellShape
from scpf.frontend.profiles import EllipseProfileShape
from scpf.frontend.sketch import StandaloneSketchExtrusionShape
from scpf.frontend.primitives import (
    Primitive,
    BoxPrimitive,
    SpherePrimitive,
    TorusPrimitive,
    CylinderPrimitive,
    ConePrimitive,
)
from scpf.ir import (
    BoxIR,
    ConeIR,
    CylinderIR,
    PlacementIR,
    SphereIR,
    TorusIR,
    normalize_shape,
)


class TypedPrimitiveFrontendTests(unittest.TestCase):
    def test_public_factories_return_typed_shape_objects(self):
        box = Box(80, 50, 12, anchor=Anchor.BOTTOM)
        sphere = Sphere(6, anchor=Anchor.TOP)
        torus = Torus(major=20, minor=5, anchor=Anchor.TOP)
        cylinder = Cylinder(d=8, h=20, axis=Axis.X, anchor=Anchor.LEFT)
        cone = Cone(d=12, top_d=8, h=16, axis=Axis.Y, anchor=Anchor.FRONT)

        for value in (box, sphere, torus, cylinder, cone):
            self.assertIsInstance(value, Primitive)
            self.assertIsInstance(value, Shape)

        self.assertIsInstance(box, BoxPrimitive)
        self.assertEqual((box.length, box.width, box.thickness), (80, 50, 12))
        self.assertEqual(box.anchor.vector, (0, 0, -1))

        self.assertIsInstance(sphere, SpherePrimitive)
        self.assertEqual(sphere.radius, 6)

        self.assertIsInstance(torus, TorusPrimitive)
        self.assertEqual((torus.major_radius, torus.minor_radius), (20, 5))
        self.assertEqual(torus.anchor.vector, (0, 0, 1))

        self.assertIsInstance(cylinder, CylinderPrimitive)
        self.assertEqual(cylinder.diameter, 8)
        self.assertEqual(cylinder.height, 20)
        self.assertIs(cylinder.axis, Axis.X)

        self.assertIsInstance(cone, ConePrimitive)
        self.assertEqual(cone.diameter, 12)
        self.assertEqual(cone.top_diameter, 8)
        self.assertEqual(cone.height, 16)
        self.assertIs(cone.axis, Axis.Y)

    def test_hollow_constructors_compose_typed_shell_history(self):
        for axis, expected in (
            (Axis.X, ("left", "right")),
            (Axis.Y, ("front", "back")),
            (Axis.Z, ("bottom", "top")),
        ):
            with self.subTest(axis=axis):
                tube = Tube(d=30, wall=3, h=50, axis=axis)
                self.assertIsInstance(tube, ShellShape)
                self.assertIsInstance(tube.source, CylinderPrimitive)
                self.assertIs(tube.source.axis, axis)
                self.assertEqual(
                    tuple(face.value for face in tube.open_faces),
                    expected,
                )

        rectangular = RectTube(40, 20, 2, 100, anchor=Anchor.BOTTOM)
        self.assertIsInstance(rectangular, ShellShape)
        self.assertIsInstance(rectangular.source, BoxPrimitive)
        self.assertEqual(
            (
                rectangular.source.length,
                rectangular.source.width,
                rectangular.source.thickness,
            ),
            (40, 20, 100),
        )
        self.assertEqual(
            tuple(face.value for face in rectangular.open_faces),
            ("bottom", "top"),
        )

    def test_oval_tube_composes_ellipse_extrude_and_shell_with_anchor(self):
        oval = OvalTube(
            50,
            30,
            3,
            60,
            anchor=Anchor.BOTTOM,
        )
        self.assertIsInstance(oval, ShellShape)
        self.assertEqual(
            tuple(face.value for face in oval.open_faces),
            ("bottom", "top"),
        )
        extrusion = oval.source
        self.assertIsInstance(extrusion, StandaloneSketchExtrusionShape)
        self.assertEqual(extrusion.offset, 0)
        self.assertEqual(extrusion.distance, 60)
        profile, profile_anchor, profile_offset = extrusion.profiles[0]
        self.assertIsInstance(profile, EllipseProfileShape)
        self.assertEqual((profile.width, profile.depth), (50, 30))
        self.assertIs(profile_anchor, Anchor.CENTER)
        self.assertEqual(profile_offset, (0, 0))

        centered = OvalTube(50, 30, 3, 60)
        self.assertEqual(centered.source.offset, -30.0)

        right = OvalTube(50, 30, 3, 60, anchor=Anchor.RIGHT)
        self.assertEqual(right.source.profiles[0][2], (-25.0, 0))

    def test_hollow_constructors_validate_wall_and_outer_dimensions(self):
        invalid = (
            lambda: Tube(d=30, wall=0, h=50),
            lambda: Tube(d=30, wall=15, h=50),
            lambda: Tube(d=30, wall=3, h=0),
            lambda: RectTube(40, 20, 0, 100),
            lambda: RectTube(40, 20, 10, 100),
            lambda: RectTube(4, 20, 2, 100),
            lambda: OvalTube(30, 40, 2, 100),
            lambda: OvalTube(50, 30, 9, 100),
            lambda: OvalTube(50, 30, 2, 0),
        )
        for build in invalid:
            with self.subTest(build=build), self.assertRaises(ValueError):
                build()

    def test_torus_requires_ring_radii(self):
        for build in (
            lambda: Torus(major=0, minor=2),
            lambda: Torus(major=10, minor=0),
            lambda: Torus(major=10, minor=10),
            lambda: Torus(major=10, minor=12),
        ):
            with self.subTest(build=build), self.assertRaises(ValueError):
                build()

    def test_cylinder_rejects_non_principal_axis(self):
        with self.assertRaisesRegex(ValueError, "Cylinder axis"):
            Cylinder(d=12, h=30, axis="diagonal")

    def test_primitives_expose_named_state_without_tagged_snapshot(self):
        box = Box(10, 20, 30, anchor=Anchor.BOTTOM)
        self.assertEqual((box.length, box.width, box.thickness), (10, 20, 30))
        self.assertFalse(hasattr(box, "kind"))
        self.assertFalse(hasattr(box, "data"))

        cylinder = Cylinder(d=8, h=15, axis=Axis.Y, anchor=Anchor.FRONT)
        self.assertEqual((cylinder.height, cylinder.diameter), (15, 8))
        self.assertIs(cylinder.axis, Axis.Y)
        self.assertFalse(hasattr(cylinder, "kind"))
        self.assertFalse(hasattr(cylinder, "data"))

    def test_typed_primitive_state_is_immutable(self):
        box = Box(10, 20, 30)
        with self.assertRaises(FrozenInstanceError):
            box.length = 99

    def test_bounds_owner_preserves_symbolic_anchor_arithmetic(self):
        length = Parameter("length", 40)
        bounds = _AxisAlignedBounds.box(length, 20, 10)

        center = bounds.center_at((0, 0, 0), (-1, 0, 0))
        corner = bounds.minimum_corner_at((5, 0, 0), (1, 0, 0))

        self.assertEqual(center[0].value, 20)
        self.assertEqual([item.name for item in center[0].parameters], ["length"])
        self.assertEqual(corner[0].value, -35)
        self.assertEqual([item.name for item in corner[0].parameters], ["length"])

    def test_cone_rejects_transverse_anchor_for_selected_axis(self):
        with self.assertRaisesRegex(ValueError, "axial end"):
            Cone(d=12, top_d=8, h=20, axis=Axis.Z, anchor=Anchor.LEFT)

    def test_alignment_center_dispatches_to_primitive_objects(self):
        self.assertEqual(
            _shape_center(Box(10, 20, 30, anchor=Anchor.BOTTOM)),
            (0, 0, 15),
        )
        self.assertEqual(
            _shape_center(Sphere(5, anchor=Anchor.RIGHT)),
            (-5, 0, 0),
        )
        self.assertEqual(
            _shape_center(
                Torus(major=20, minor=5, anchor=Anchor.RIGHT)
            ),
            (-25, 0, 0),
        )
        self.assertEqual(
            _shape_center(Cylinder(d=8, h=20, axis=Axis.X, anchor=Anchor.LEFT)),
            (10, 0, 0),
        )
        self.assertEqual(
            _shape_center(Cone(d=12, top_d=8, h=20, anchor=Anchor.BOTTOM)),
            (0, 0, 10),
        )

    def test_absolute_placement_keeps_typed_primitive_children(self):
        box = Box(10, 20, 30).at(1, 2, 3, anchor=Anchor.BOTTOM)
        self.assertIsInstance(box.source, BoxPrimitive)

        cylinder = Cylinder(d=8, h=20).at(1, 2, 3, anchor=Anchor.BOTTOM)
        self.assertIsInstance(cylinder.source, CylinderPrimitive)
        self.assertEqual(cylinder.source.anchor.vector, (0, 0, -1))

        cone = Cone(d=12, top_d=8, h=20).at(1, 2, 3, anchor=Anchor.TOP)
        self.assertIsInstance(cone.source, ConePrimitive)

        sphere = Sphere(5).at(1, 2, 3, anchor=Anchor.RIGHT)
        self.assertIsInstance(sphere.source, SpherePrimitive)

        torus = Torus(major=20, minor=5).at(
            1, 2, 3, anchor=Anchor.TOP
        )
        self.assertIsInstance(torus.source, TorusPrimitive)

        for placed in (box, cylinder, cone, sphere, torus):
            self.assertFalse(hasattr(placed, "kind"))
            self.assertFalse(hasattr(placed, "data"))

    def test_semantic_ir_normalization_consumes_typed_primitives(self):
        cases = (
            (Box(10, 20, 30), BoxIR),
            (Sphere(5), SphereIR),
            (Torus(major=20, minor=5), TorusIR),
            (Cylinder(d=8, h=20, axis=Axis.Y), CylinderIR),
            (Cone(d=12, top_d=8, h=20, axis=Axis.X), ConeIR),
        )
        for shape, expected in cases:
            with self.subTest(shape=type(shape).__name__):
                root = normalize_shape(shape).root
                self.assertIsInstance(root, PlacementIR)
                self.assertIsInstance(root.primitive, expected)


if __name__ == "__main__":
    unittest.main()
