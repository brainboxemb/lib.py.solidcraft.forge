"""SolidCraft primitive lowering starts at semantic IR."""
import unittest

from scpf.backends.solidcraft import compile_ir
from scpf.core import Parameter
from scpf.ir import (
    BooleanIR,
    BoxIR,
    ConeIR,
    CylinderIR,
    ModelIR,
    ParameterIR,
    PlacementIR,
    SphereIR,
    TorusIR,
)


def compile_primitive(
    primitive,
    *,
    point=(0, 0, 0),
    anchor=(0, 0, 0),
    explicit=False,
    parameters=(),
):
    return compile_ir(
        ModelIR(
            root=PlacementIR(
                primitive=primitive,
                point=point,
                anchor=anchor,
                explicit=explicit,
            ),
            parameters=parameters,
        ),
        "Primitive",
    )["commands"][-1]


def placed(primitive):
    return PlacementIR(
        primitive=primitive,
        point=(0, 0, 0),
        anchor=(0, 0, 0),
        explicit=False,
    )


class SolidCraftPrimitiveLoweringTests(unittest.TestCase):
    def test_torus_uses_native_center_and_preserves_symbolic_radii(self):
        major = Parameter("major_radius", 20)
        minor = Parameter("minor_radius", 5)
        command = compile_primitive(
            TorusIR(major_radius=major, minor_radius=minor),
            point=(3, 4, 5),
            anchor=(0, 0, 1),
            explicit=True,
            parameters=(
                ParameterIR("major_radius", 20),
                ParameterIR("minor_radius", 5),
            ),
        )
        self.assertEqual(command["command"], "solid.torus")
        self.assertEqual(command["params"]["major"], "major_radius")
        self.assertEqual(command["params"]["minor"], "minor_radius")
        self.assertEqual(
            command["params"]["center"],
            [3, 4, "-(minor_radius) + 5 mm"],
        )
        self.assertEqual(command["params"]["operation"], "new")

    def test_torus_csg_uses_native_operation_and_target(self):
        target = placed(BoxIR(60, 60, 12))
        tool = placed(TorusIR(major_radius=20, minor_radius=5))

        for operation in ("join", "cut", "intersect"):
            with self.subTest(operation=operation):
                document = compile_ir(
                    ModelIR(
                        root=BooleanIR(
                            operation=operation,
                            target=target,
                            tool=tool,
                        ),
                        parameters=(),
                    ),
                    "Primitive",
                )
                torus = next(
                    command
                    for command in document["commands"]
                    if command["command"] == "solid.torus"
                )
                self.assertEqual(torus["params"]["operation"], operation)
                self.assertEqual(torus["params"]["targets"], ["Primitive"])
                self.assertNotIn("body_name", torus["params"])

    def test_cylinder_axis_and_anchor_matrix_preserves_native_base(self):
        cases = (
            ("Z", (0, 0, 0), (0, 0, 0), False, [0, 0, -10]),
            ("Z", (0, 0, 0), (0, 0, -1), False, [0, 0, 0]),
            ("X", (0, 0, 0), (0, 0, 0), False, [-10, 0, 0]),
            ("X", (0, 0, 0), (-1, 0, 0), False, [0, 0, 0]),
            ("Y", (0, 0, 0), (0, -1, 0), False, [0, 0, 0]),
            ("Z", (5, 6, 7), (0, 0, 0), True, [5, 6, -3]),
            ("Z", (5, 6, 7), (0, 0, -1), True, [5, 6, 7]),
        )
        for axis, point, anchor, explicit, expected in cases:
            with self.subTest(axis=axis, point=point, anchor=anchor):
                command = compile_primitive(
                    CylinderIR(height=20, diameter=8, axis=axis),
                    point=point,
                    anchor=anchor,
                    explicit=explicit,
                )
                self.assertEqual(command["command"], "solid.cylinder")
                self.assertEqual(command["params"]["axis"], axis)
                self.assertEqual(command["params"]["base"], expected)

    def test_symbolic_cylinder_height_keeps_center_expression(self):
        height = Parameter("height", 20)
        command = compile_primitive(
            CylinderIR(height=height, diameter=8, axis="Z"),
            parameters=(ParameterIR("height", 20),),
        )
        self.assertIn("height", str(command["params"]["base"][2]))
        self.assertNotEqual(command["params"]["base"][2], -10)

    def test_box_directional_anchor_and_symbolic_placement_are_native(self):
        width = Parameter("width", 100)
        depth = Parameter("depth", 40)
        height = Parameter("height", 12)
        x = Parameter("x_position", 20)
        y = Parameter("y_position", 10)
        z = Parameter("z_position", 5)
        command = compile_primitive(
            BoxIR(width, depth, height),
            point=(x, y, z),
            anchor=(0, -1, -1),
            explicit=True,
            parameters=(
                ParameterIR("width", 100),
                ParameterIR("depth", 40),
                ParameterIR("height", 12),
                ParameterIR("x_position", 20),
                ParameterIR("y_position", 10),
                ParameterIR("z_position", 5),
            ),
        )
        params = command["params"]
        self.assertEqual(params["length"], "width")
        self.assertEqual(params["width"], "depth")
        self.assertEqual(params["height"], "height")
        self.assertIn("x_position", str(params["corner"][0]))
        self.assertIn("width", str(params["corner"][0]))
        self.assertEqual(params["corner"][1], "y_position")
        self.assertEqual(params["corner"][2], "z_position")

    def test_sphere_and_cone_keep_semantic_anchor_and_axis(self):
        sphere = compile_primitive(
            SphereIR(radius=10),
            anchor=(-1, 0, 0),
        )
        self.assertEqual(sphere["params"]["center"], [10, 0, 0])

        cone = compile_primitive(
            ConeIR(
                height=20,
                diameter=12,
                top_diameter=6,
                axis="X",
            ),
            anchor=(-1, 0, 0),
        )
        self.assertEqual(cone["command"], "solid.cone")
        self.assertEqual(cone["params"]["axis"], "X")
        self.assertEqual(cone["params"]["base"], [0, 0, 0])


if __name__ == "__main__":
    unittest.main()
