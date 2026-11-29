"""Mitcad body-operation lowering starts at semantic IR."""
import unittest

from scpf.backends.mitcad import compile_ir
from scpf.compiler import ModelError
from scpf.core import Parameter
from scpf.ir import (
    BooleanIR,
    BoxIR,
    ChamferIR,
    ConeIR,
    CylinderIR,
    ExtrudeIR,
    FaceBoundaryIR,
    ModelIR,
    ParameterIR,
    PlacementIR,
    PlaneIR,
    RectangleProfileIR,
    RegionIR,
    SketchIR,
)


def placement(primitive, point=(0, 0, 0), anchor=(0, 0, -1)):
    return PlacementIR(
        primitive=primitive,
        point=point,
        anchor=anchor,
        explicit=point != (0, 0, 0),
    )


class MitcadOperationLoweringTests(unittest.TestCase):
    def test_face_boundary_chamfer_uses_runtime_topology_binding(self):
        model = ModelIR(
            root=ChamferIR(
                base=PlacementIR(
                    primitive=BoxIR(60, 40, 12),
                    point=(0, 0, 0),
                    anchor=(0, 0, -1),
                    explicit=False,
                ),
                distance=2,
                edges=FaceBoundaryIR(("top",)),
            ),
            parameters=(),
        )

        document = compile_ir(model, "TopologyFaceBoundaryBox")
        self.assertEqual(
            [row["cmd"] for row in document["commands"]],
            ["add_feature"],
        )
        self.assertEqual(len(document["replay"]), 1)
        stage = document["replay"][0]
        self.assertEqual(stage["bind_single_body"], "body")
        self.assertEqual(
            stage["bind_face_boundary_edges"],
            {
                "name": "edges",
                "body": "body",
                "face": {
                    "surface": "plane",
                    "normal": [0, 0, 1],
                    "normal_tolerance": 1e-06,
                },
            },
        )
        definition = stage["commands"][0]["def"]
        self.assertEqual(definition["type"], "chamfer")
        self.assertEqual(definition["body"], {"$mitcad_bind": "body"})
        self.assertEqual(definition["edges"], {"$mitcad_bind": "edges"})
        self.assertEqual(
            definition["size"],
            {"type": "equal_distance", "distance": 2},
        )

    def test_cylinder_cut_keeps_symbolic_center_without_backend_ids(self):
        bore_x = Parameter("bore_x", 8)
        bore_y = Parameter("bore_y", -5)
        model = ModelIR(
            root=BooleanIR(
                "cut",
                PlacementIR(
                    primitive=BoxIR(60, 40, 12),
                    point=(0, 0, 0),
                    anchor=(0, 0, -1),
                    explicit=False,
                ),
                PlacementIR(
                    primitive=CylinderIR(
                        height=32,
                        diameter=10,
                        axis="Z",
                    ),
                    point=(bore_x, bore_y, 0),
                    anchor=(0, 0, 0),
                    explicit=True,
                ),
            ),
            parameters=(
                ParameterIR("bore_x", 8),
                ParameterIR("bore_y", -5),
            ),
        )

        features = [
            row["def"]
            for row in compile_ir(model, "CylinderSubtract")["commands"]
            if row["cmd"] == "add_feature"
        ]
        self.assertEqual(
            [feature["type"] for feature in features],
            ["box", "cylinder"],
        )
        self.assertEqual(features[0]["operation"], "new_body")
        self.assertEqual(features[1]["operation"], "cut")
        self.assertEqual(features[1]["participants"], [])
        self.assertEqual(features[1]["center"], ["bore_x", "bore_y"])
        self.assertFalse(any(
            isinstance(value, str) and value.startswith("F")
            for feature in features
            for value in feature.values()
        ))

    def test_cone_boolean_uses_native_csg_operation(self):
        model = ModelIR(
            root=BooleanIR(
                "join",
                PlacementIR(
                    primitive=ConeIR(
                        height=20,
                        diameter=10,
                        top_diameter=0,
                        axis="Z",
                    ),
                    point=(0, 0, 0),
                    anchor=(0, 0, -1),
                    explicit=False,
                ),
                PlacementIR(
                    primitive=BoxIR(10, 10, 10),
                    point=(0, 0, 0),
                    anchor=(0, 0, -1),
                    explicit=False,
                ),
            ),
            parameters=(),
        )

        features = [
            row["def"]
            for row in compile_ir(model, "ConeBooleanTest")["commands"]
            if row["cmd"] == "add_feature"
        ]
        self.assertEqual(
            [feature["type"] for feature in features],
            ["cone", "box"],
        )
        self.assertEqual(features[0]["operation"], "new_body")
        self.assertEqual(features[1]["operation"], "join")



    def test_boolean_with_extrude_tool_fails_closed_at_backend_boundary(self):
        tool = ExtrudeIR(
            sketch=SketchIR(
                name="Tool",
                plane=PlaneIR("XY"),
                profiles=(RectangleProfileIR(10, 10),),
            ),
            regions=(RegionIR(outer=0),),
            distance=5,
            direction="positive",
        )
        model = ModelIR(
            root=BooleanIR(
                "join",
                placement(BoxIR(30, 30, 10)),
                tool,
            ),
            parameters=(),
        )
        with self.assertRaisesRegex(ModelError, "unsupported typed tool ExtrudeIR"):
            compile_ir(model, "ExtrudeTool")

if __name__ == "__main__":
    unittest.main()
