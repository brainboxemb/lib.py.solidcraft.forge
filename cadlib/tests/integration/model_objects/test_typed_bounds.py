"""Component bounds must consume typed frontend state, not compatibility tags."""
import unittest

from scpf import Polygon2D, Sketch, component
from scpf.model_objects import _rectangular_bounds


@component
class TypedXzBoard:
    def build(self):
        with Sketch(name="Profile", plane="XZ") as sketch:
            profile = Polygon2D(
                [
                    (-20, 0),
                    (20, 0),
                    (20, 20),
                    (-20, 20),
                ],
                plane="XZ",
                world=True,
            )
        return sketch.extrude(12).with_material(
            "test board",
            density_g_cm3=0.55,
        )


class TypedBoundsTests(unittest.TestCase):
    def test_xz_bounds_ignore_legacy_kind_data_snapshots(self):
        board = TypedXzBoard()
        wrapper = board.definition.shape
        extrusion = wrapper.source
        profile = extrusion.profiles[0][0]

        for value in (wrapper, extrusion, profile):
            object.__setattr__(value, "kind", "__poisoned_compatibility_tag__")
            object.__setattr__(value, "data", ("unusable",))

        self.assertEqual(
            _rectangular_bounds(board),
            ((-20.0, 20.0), (0.0, 12.0), (0.0, 20.0)),
        )


if __name__ == "__main__":
    unittest.main()
