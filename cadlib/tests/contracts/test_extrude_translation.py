"""SolidCraft contract for geometric translation of standalone ExtrudeIR."""
import json
import unittest

from scpf import Parameter, Rectangle2D, Sketch
from scpf.compiler import compile_model
from scpf.ir import ExtrudeIR, TranslationIR, normalize_shape


class ExtrudeTranslationContractTests(unittest.TestCase):
    def test_numeric_move_translates_sketch_frame_without_solid_move(self):
        with Sketch(name="MovedExtrude", plane="XY") as sketch:
            Rectangle2D(20, 10)

        document = compile_model(
            sketch.extrude(5).move(x=10, y=-3, z=4),
            "MovedExtrudeBody",
        )
        commands = document["commands"]
        sketch_create = next(
            row["params"]
            for row in commands
            if row["command"] == "sketch.create"
        )

        self.assertEqual(
            sketch_create["plane"]["origin"],
            [10, -3, 4],
        )
        self.assertEqual(
            sketch_create["plane"]["x_dir"],
            [1.0, 0.0, 0.0],
        )
        self.assertEqual(
            sketch_create["plane"]["y_dir"],
            [0.0, 1.0, 0.0],
        )
        self.assertEqual(
            [row["command"] for row in commands].count("solid.extrude"),
            1,
        )
        self.assertFalse(any(
            row["command"] == "solid.move"
            for row in commands
        ))

    def test_parameterized_move_keeps_native_sketch_frame_dependencies(self):
        shift_x = Parameter("shift_x", 12)
        shift_z = Parameter("shift_z", 4)
        with Sketch(name="ParamMovedExtrude", plane="XY") as sketch:
            Rectangle2D(20, 10)

        shape = sketch.extrude(5).move(
            x=shift_x,
            y=-3,
            z=shift_z,
        )
        model = normalize_shape(shape)
        self.assertIsInstance(model.root, TranslationIR)
        self.assertIsInstance(model.root.body, ExtrudeIR)
        self.assertIs(model.root.offset[0], shift_x)
        self.assertIs(model.root.offset[2], shift_z)

        document = compile_model(shape, "ParamMovedExtrudeBody")
        json.dumps(document)
        commands = document["commands"]

        parameter_names = [
            row["params"]["name"]
            for row in commands
            if row["command"] == "parameters.add"
        ]
        self.assertEqual(parameter_names, ["shift_x", "shift_z"])

        sketch_create = next(
            row["params"]
            for row in commands
            if row["command"] == "sketch.create"
        )
        self.assertEqual(
            sketch_create["plane"]["origin"],
            ["shift_x", -3, "shift_z"],
        )
        self.assertFalse(any(
            row["command"] == "solid.move"
            for row in commands
        ))


if __name__ == "__main__":
    unittest.main()
