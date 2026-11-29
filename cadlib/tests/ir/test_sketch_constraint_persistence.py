"""Persistence of explicit Sketch relation intent."""

import json
import unittest

from scpf.frontend.scalars import Parameter
from scpf.ir import (
    ExtrudeIR,
    ModelIR,
    ParameterIR,
    PlaneIR,
    PolygonProfileIR,
    RegionIR,
    SketchIR,
    SketchLengthDimensionIR,
    SketchLineIR,
    SketchPointIR,
    SketchRelationsIR,
    dumps_model_ir,
    loads_model_ir,
)


class SketchConstraintPersistenceTests(unittest.TestCase):
    def test_authored_relation_marker_and_parameter_round_trip(self):
        width = Parameter("width", 40)
        polygon = PolygonProfileIR(
            points=((0, 0), (40, 0), (40, 20), (0, 20)),
        )
        relations = SketchRelationsIR(
            points=tuple(SketchPointIR(point) for point in polygon.points),
            lines=(
                SketchLineIR(0, 1),
                SketchLineIR(1, 2),
                SketchLineIR(2, 3),
                SketchLineIR(3, 0),
            ),
            dimensions=(SketchLengthDimensionIR(0, width),),
            authored=True,
        )
        model = ModelIR(
            root=ExtrudeIR(
                sketch=SketchIR(
                    name="PersistedConstraint",
                    plane=PlaneIR("XY"),
                    profiles=(polygon,),
                    relations=relations,
                ),
                regions=(RegionIR(outer=0),),
                distance=5,
                direction="positive",
            ),
            parameters=(ParameterIR("width", 40),),
        )

        rendered = dumps_model_ir(model)
        document = json.loads(rendered)
        relation_nodes = []

        def visit(value):
            if isinstance(value, dict):
                if value.get("$type") == "SketchRelationsIR":
                    relation_nodes.append(value)
                for item in value.values():
                    visit(item)
            elif isinstance(value, list):
                for item in value:
                    visit(item)

        visit(document)
        self.assertEqual(len(relation_nodes), 1)
        self.assertTrue(relation_nodes[0]["fields"]["authored"])

        restored = loads_model_ir(rendered)
        restored_relations = restored.root.sketch.relations
        self.assertTrue(restored_relations.authored)
        self.assertEqual(restored_relations.dimensions[0].value.name, "width")

    def test_v1_relation_payload_without_authored_field_remains_accepted(self):
        model = ModelIR(
            root=ExtrudeIR(
                sketch=SketchIR(
                    name="LegacyRelation",
                    plane=PlaneIR("XY"),
                    profiles=(
                        PolygonProfileIR(
                            points=((0, 0), (10, 0), (10, 10), (0, 10)),
                        ),
                    ),
                    relations=SketchRelationsIR(
                        points=(
                            SketchPointIR((0, 0)),
                            SketchPointIR((10, 0)),
                            SketchPointIR((10, 10)),
                            SketchPointIR((0, 10)),
                        ),
                        lines=(
                            SketchLineIR(0, 1),
                            SketchLineIR(1, 2),
                            SketchLineIR(2, 3),
                            SketchLineIR(3, 0),
                        ),
                    ),
                ),
                regions=(RegionIR(outer=0),),
                distance=5,
                direction="positive",
            ),
            parameters=(),
        )
        rendered = dumps_model_ir(model)
        self.assertNotIn('"authored"', rendered)
        restored = loads_model_ir(rendered)
        self.assertFalse(restored.root.sketch.relations.authored)


if __name__ == "__main__":
    unittest.main()
