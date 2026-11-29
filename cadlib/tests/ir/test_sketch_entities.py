"""OO connected-Sketch authoring -> semantic graph IR contracts."""
import unittest

from scpf import Anchor, Axis, Box, Circle2D, Depth, Parameter, Sketch
from scpf.core import Text2D
from scpf.ir import (
    ExtrudeIR,
    ParameterIR,
    SketchChainIR,
    SketchEntityGraphIR,
    SketchEntityRefIR,
    SketchMirrorIR,
    SketchRectangularPatternIR,
    TextEntityIR,
    normalize_shape,
)
from scpf.ir.normalizers.sketch_entities import normalize_sketch_entities


class SketchEntityAuthoringIRTests(unittest.TestCase):
    def test_closed_connected_profile_becomes_semantic_chain(self):
        with Sketch(name="Connected", plane="XY") as sketch:
            profile = sketch.profile(start=(0, 0))
            profile.line_to((20, 0))
            profile.arc_through_to((20, 20), through=(30, 10))
            profile.line_to((0, 20))
            profile.line_to((0, 0))
            profile.close()

        model = normalize_shape(sketch.extrude(5))
        self.assertIsInstance(model.root, ExtrudeIR)
        self.assertIsNotNone(model.root.sketch.graph)
        chain = model.root.sketch.graph.entities[0]
        self.assertIsInstance(chain, SketchChainIR)
        self.assertTrue(chain.closed)



    def test_closed_and_open_chain_variants_are_semantic(self):
        length = Parameter("profile_length", 20)
        with Sketch(name="ConnectedArc", plane="XY") as sketch:
            profile = sketch.profile(start=(0, 0))
            profile.line_to((length, 0))
            profile.arc_center_to(
                (0, 0),
                center=(length / 2, 0),
                clockwise=False,
            )
            profile.close()
        graph = normalize_sketch_entities(sketch)
        semantic = graph.entities[0]
        self.assertIsInstance(semantic, SketchChainIR)
        self.assertTrue(semantic.closed)
        self.assertEqual(
            [segment.kind for segment in semantic.segments],
            ["line", "arc_center_point"],
        )
        self.assertIs(semantic.segments[0].end[0], length)

        span = Parameter("chain_span", 20)
        with Sketch(name="FoldPath", plane="XY") as open_sketch:
            chain = (
                open_sketch.chain(start=(0, 0))
                .line_to((span, 0))
                .tangent_arc_to((30, 10))
                .finish()
            )
        open_graph = normalize_sketch_entities(open_sketch)
        self.assertEqual(open_graph.entities, ())
        self.assertEqual(len(open_graph.open_chains), 1)
        self.assertEqual(
            [segment.kind for segment in open_graph.open_chains[0].segments],
            ["line", "arc_tangent"],
        )

    def test_attached_chain_and_text_keep_semantic_local_state(self):
        board = Box(80, 50, 4, anchor=Anchor.BOTTOM)
        with Sketch(name="LocalProfile", on=board, parent=Anchor.TOP) as sketch:
            builder = sketch.profile(start=(0, 0))
            builder.line_to((20, 0))
            builder.line_to((20, 10))
            builder.line_to((0, 10))
            builder.line_to((0, 0))
            builder.close()
        semantic = normalize_sketch_entities(sketch).entities[0]
        self.assertIsInstance(semantic, SketchChainIR)
        self.assertIsNone(semantic.plane)

        height = Parameter("label_height", 8)
        with Sketch(name="Label", on=board, parent=Anchor.TOP) as label:
            text = Text2D("A", height=height)
            label.add(text, offset=(5, -3))
        text_ir = normalize_sketch_entities(label).entities[0]
        self.assertIsInstance(text_ir, TextEntityIR)
        self.assertIs(text_ir.height, height)
        self.assertEqual(text_ir.position, (5, -3))

    def test_pattern_mirror_graph_uses_semantic_refs_and_parameter_roles(self):
        count = Parameter("sketch_count", 3)
        spacing = Parameter("sketch_spacing", 14)
        board = Box(100, 60, 4, anchor=Anchor.BOTTOM)
        with Sketch(name="Pattern", on=board, parent=Anchor.TOP) as sketch:
            circle = Circle2D(d=6)
            pattern = sketch.rectangular_pattern(
                circle,
                count=count,
                spacing=spacing,
                direction=Axis.X,
            )
            sketch.mirror(pattern, axis=Axis.Y)

        graph = normalize_sketch_entities(sketch)
        self.assertIsInstance(graph, SketchEntityGraphIR)
        rectangular, mirror = graph.operations
        self.assertIsInstance(rectangular, SketchRectangularPatternIR)
        self.assertEqual(
            rectangular.source,
            SketchEntityRefIR("entity", 0),
        )
        self.assertIs(rectangular.count, count)
        self.assertIs(rectangular.spacing, spacing)
        self.assertIsInstance(mirror, SketchMirrorIR)
        self.assertEqual(
            mirror.source,
            SketchEntityRefIR("operation", 0),
        )
        self.assertEqual(mirror.axis, "y")

        normalized = normalize_shape(
            board - sketch.extrude(Depth.THROUGH_ALL)
        )
        self.assertIsInstance(normalized.root, ExtrudeIR)
        self.assertTrue(normalized.root.through_all)
        self.assertEqual(normalized.root.operation, "cut")
        self.assertEqual(
            normalized.parameters,
            (
                ParameterIR("sketch_count", 3, roles=("count",)),
                ParameterIR("sketch_spacing", 14, roles=("length",)),
            ),
        )

    def test_connected_profile_pattern_remains_typed_graph(self):
        board = Box(80, 50, 4, anchor=Anchor.BOTTOM)
        with Sketch(
            name="UnsupportedPattern",
            on=board,
            parent=Anchor.TOP,
        ) as sketch:
            builder = sketch.profile(start=(0, 0))
            builder.line_to((20, 0))
            builder.line_to((20, 10))
            builder.line_to((0, 10))
            builder.line_to((0, 0))
            profile = builder.close()
            sketch.rectangular_pattern(
                profile,
                count=2,
                spacing=25,
            )
        graph = normalize_sketch_entities(sketch)
        self.assertIsInstance(graph.entities[0], SketchChainIR)
        self.assertIsInstance(
            graph.operations[0],
            SketchRectangularPatternIR,
        )

if __name__ == "__main__":
    unittest.main()
