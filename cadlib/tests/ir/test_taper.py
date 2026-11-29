"""Public Box taper authoring -> semantic IR."""
import unittest

from scpf import Anchor, Box, Parameter
from scpf.ir import (
    BoxIR,
    PlacementIR,
    TaperIR,
    dumps_model_ir,
    loads_model_ir,
    normalize_shape,
)


class TaperAuthoringIRTests(unittest.TestCase):
    def test_taper_is_typed_body_history_for_center_and_bottom_anchors(self):
        for anchor, expected_anchor in (
            (Anchor.CENTER, (0, 0, 0)),
            (Anchor.BOTTOM, (0, 0, -1)),
        ):
            with self.subTest(anchor=anchor):
                model = normalize_shape(
                    Box(40, 30, 10, anchor=anchor).taper(
                        from_z=2,
                        inset=1,
                    )
                )
                self.assertIsInstance(model.root, TaperIR)
                self.assertIsInstance(model.root.base, PlacementIR)
                self.assertIsInstance(model.root.base.primitive, BoxIR)
                self.assertEqual(model.root.base.anchor, expected_anchor)
                self.assertEqual(model.root.from_z, 2)
                self.assertEqual(model.root.inset, 1)

    def test_parameterized_taper_round_trips_semantic_ir(self):
        length = Parameter("length", 159.70)
        width = Parameter("width", 319.71)
        depth = Parameter("depth", 14.50)
        start = Parameter("front_depth", 2.0)
        inset = Parameter("rear_inset", 1.25)

        model = normalize_shape(
            Box(length, width, depth, anchor=Anchor.BOTTOM).taper(
                from_z=start,
                inset=inset,
            )
        )
        self.assertIsInstance(model.root, TaperIR)
        self.assertEqual(
            [parameter.name for parameter in model.parameters],
            ["length", "width", "depth", "front_depth", "rear_inset"],
        )

        restored = loads_model_ir(dumps_model_ir(model))
        self.assertIsInstance(restored.root, TaperIR)
        self.assertEqual(restored.root.from_z.name, "front_depth")
        self.assertEqual(restored.root.inset.name, "rear_inset")


if __name__ == "__main__":
    unittest.main()
