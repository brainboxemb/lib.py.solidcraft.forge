"""SolidCraft presentation lowering starts from semantic IR."""
import unittest

from scpf.backends.solidcraft import compile_ir
from scpf.ir import (
    AppearanceAssignmentIR,
    BoxIR,
    MaterialAssignmentIR,
    ModelIR,
    PlacementIR,
)


def box():
    return PlacementIR(
        primitive=BoxIR(40, 30, 10),
        point=(0, 0, 0),
        anchor=(0, 0, 0),
        explicit=False,
    )


class SolidCraftPresentationLoweringTests(unittest.TestCase):
    def test_material_and_appearance_append_native_assignment_commands(self):
        cases = (
            (
                MaterialAssignmentIR(
                    base=box(),
                    name="board",
                    density_g_cm3=0.55,
                    color="#123456",
                ),
                ["solid.box", "material.create", "material.assign"],
            ),
            (
                AppearanceAssignmentIR(base=box(), color="#FFD21A"),
                ["solid.box", "appearance.assign"],
            ),
        )
        for node, expected in cases:
            with self.subTest(node=type(node).__name__):
                document = compile_ir(
                    ModelIR(root=node, parameters=()),
                    "Body",
                )
                self.assertEqual(
                    [row["command"] for row in document["commands"]],
                    expected,
                )


if __name__ == "__main__":
    unittest.main()
