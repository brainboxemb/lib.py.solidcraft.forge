"""Fail-closed contracts for semantic normalization without legacy fallback."""

import ast
from pathlib import Path
import unittest

from scpf import Box, Sketch
from scpf.core import Shape
from scpf.ir import normalize_shape


class NoLegacyNormalizationFallbackTests(unittest.TestCase):
    def test_unknown_shape_fails_closed(self):
        with self.assertRaisesRegex(
            ValueError,
            "unsupported Forge semantic shape 'unqualified_test_shape'",
        ):
            normalize_shape(Shape("unqualified_test_shape", ()))

    def test_boolean_requires_typed_solid_operands(self):
        with Sketch(name="OpenOperand", plane="XY") as sketch:
            chain = sketch.chain(start=(0, 0))
            chain.line_to((20, 0))
            path = chain.finish()

        with self.assertRaisesRegex(
            ValueError,
            "Boolean join requires typed solid body operands",
        ):
            normalize_shape(path + Box(10, 10, 10))

    def test_normalizers_do_not_construct_legacy_shape_ir(self):
        root = (
            Path(__file__).resolve().parents[2]
            / "src"
            / "scpf"
            / "ir"
            / "normalizers"
        )
        violations = []
        for path in sorted(root.glob("*.py")):
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for node in ast.walk(tree):
                if (
                    isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Name)
                    and node.func.id == "LegacyShapeIR"
                ):
                    violations.append(
                        f"{path.name}:{node.lineno} constructs LegacyShapeIR"
                    )
        self.assertEqual(violations, [])


if __name__ == "__main__":
    unittest.main()
