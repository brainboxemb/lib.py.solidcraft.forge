"""SolidCraft lowering of explicit semantic Sketch relations."""

import unittest

from scpf.backends.solidcraft import compile_ir
from scpf.frontend.scalars import Parameter
from scpf.ir import (
    ExtrudeIR,
    ModelIR,
    ParameterIR,
    PlaneIR,
    PolygonProfileIR,
    RegionIR,
    SketchEntityGraphIR,
    SketchIR,
    SketchLengthDimensionIR,
    SketchLineIR,
    SketchOrientationConstraintIR,
    SketchPointIR,
    SketchRelationsIR,
)


def constrained_model(*, authored=True):
    width = Parameter("width", 40)
    polygon = PolygonProfileIR(
        points=((0, 0), (0, 20), (40, 20), (40, 0)),
        segment_ids=("left", "top", "right", "bottom"),
    )
    relations = SketchRelationsIR(
        points=tuple(SketchPointIR(point) for point in polygon.points),
        lines=(
            SketchLineIR(0, 1),
            SketchLineIR(1, 2),
            SketchLineIR(2, 3),
            SketchLineIR(3, 0),
        ),
        constraints=(
            SketchOrientationConstraintIR(0, "vertical"),
            SketchOrientationConstraintIR(1, "horizontal"),
        ),
        dimensions=(SketchLengthDimensionIR(1, width),),
        authored=authored,
    )
    return ModelIR(
        root=ExtrudeIR(
            sketch=SketchIR(
                name="Constrained",
                plane=PlaneIR("XY"),
                profiles=(polygon,),
                relations=relations,
                graph=SketchEntityGraphIR(entities=(polygon,)),
            ),
            regions=(RegionIR(outer=0),),
            distance=5,
            direction="positive",
        ),
        parameters=(ParameterIR("width", 40),),
    )


class SolidCraftSketchConstraintLoweringTests(unittest.TestCase):
    def test_authored_relations_lower_to_native_line_constraints(self):
        document = compile_ir(constrained_model(), "Constrained")
        commands = document["commands"]

        line = next(row for row in commands if row["command"] == "sketch.line")
        self.assertEqual(
            line["params"]["ids"],
            ["left", "top", "right", "bottom"],
        )

        orientations = [
            row["params"]
            for row in commands
            if row["command"] == "sketch.constraint.horizontal_vertical"
        ]
        self.assertEqual(
            orientations,
            [
                {"line": "left", "mode": "vertical"},
                {"line": "top", "mode": "horizontal"},
            ],
        )

        dimensions = [
            row["params"]
            for row in commands
            if row["command"] == "sketch.dimension"
        ]
        self.assertEqual(
            dimensions,
            [{"entities": ["top"], "value": "width"}],
        )

    def test_inferred_relation_graph_does_not_duplicate_native_constraints(self):
        document = compile_ir(
            constrained_model(authored=False),
            "InferredRelations",
        )
        names = [row["command"] for row in document["commands"]]
        self.assertNotIn("sketch.constraint.horizontal_vertical", names)
        self.assertNotIn("sketch.dimension", names)


if __name__ == "__main__":
    unittest.main()
