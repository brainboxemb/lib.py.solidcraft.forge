"""Cross-boundary compatibility for sheet continuation until #728 lands.

The public API already rejects applying sheet-history continuation to ordinary
solid material. Semantic IR does not yet encode that invariant itself, so keep
this small horizontal contract outside the migration shadow.
"""
import unittest

from scpf import Anchor, Box, Rectangle2D, Sketch
from scpf.compiler import ModelError, compile_model


class SheetMaterialBoundaryContracts(unittest.TestCase):
    def test_sheet_continuations_reject_ordinary_solid_material(self):
        ordinary = Box(80, 40, 2, anchor=Anchor.BOTTOM)
        with Sketch(name="Path", plane="XZ") as sketch:
            chain = sketch.chain(start=(40, 2))
            chain.line_to((40, 14))
            path = chain.finish()

        cases = (
            ordinary.flange(edges=[(40, 0, 2)], height=10),
            ordinary.hem(edges=[(40, 0, 2)], length=10),
            ordinary.path_flange(edge=(40, 0, 2), path=path),
            ordinary.perforate(diameter=5, pitch=8),
        )
        for authored in cases:
            with self.subTest(kind=authored.kind):
                with self.assertRaisesRegex(
                    ModelError,
                    "existing sheet material",
                ):
                    compile_model(authored, "NotSheet")


if __name__ == "__main__":
    unittest.main()
