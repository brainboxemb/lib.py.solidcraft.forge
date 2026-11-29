"""Normal product compilation must use the semantic design pipeline."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scpf import Box, Parameter, compile_model
from scpf.ir import ModelIR, normalize_design
from scpf.runner import run_script


class UnifiedSemanticPipelineTests(unittest.TestCase):
    def test_unknown_runner_backend_fails_before_source_execution(self):
        with self.assertRaisesRegex(ValueError, "unknown SCPF backend"):
            run_script(Path("source-must-not-be-read.py"), backend="unknown")

    def test_default_runner_backend_matches_explicit_solidcraft(self):
        root = Path(__file__).resolve().parents[3]
        model = root / "models" / "simple-box" / "scpf" / "model.py"
        self.assertEqual(
            run_script(model),
            run_script(model, backend="solidcraft"),
        )

    def test_backend_lookup_does_not_shadow_public_assembly_decorator(self):
        from scpf import assembly
        from scpf.backends import get_backend

        get_backend("solidcraft")
        self.assertTrue(callable(assembly))
        root = Path(__file__).resolve().parents[3]
        document = run_script(
            root / "models" / "revolute-joint" / "scpf" / "model.py"
        )
        self.assertEqual(document["format"], "scpf-replay")

    def test_normalize_design_covers_plain_and_configured_shape(self):
        plain = Box(20, 10, 5)
        self.assertIsInstance(normalize_design(plain), ModelIR)

        width = Parameter("width", 20)
        configured = Box(width, 10, 5)
        configured.configure(
            active="A",
            columns=(width,),
            rows={"A": ("20 mm",), "B": ("25 mm",)},
        )
        configured_ir = normalize_design(configured)
        self.assertIsInstance(configured_ir, ModelIR)
        self.assertIsNotNone(configured_ir.configuration)

    def test_configured_shape_compile_does_not_use_legacy_lowering(self):
        width = Parameter("width", 20)
        configured = Box(width, 10, 5)
        configured.configure(
            active="A",
            columns=(width,),
            rows={"A": ("20 mm",), "B": ("25 mm",)},
        )

        with patch(
            "scpf.compiler.legacy.compile_shape_legacy_with_dependencies",
            side_effect=AssertionError("legacy Shape lowering used"),
        ):
            document = compile_model(configured, "ConfiguredBox")

        self.assertTrue(any(
            row["command"] == "config.configure"
            for row in document["commands"]
        ))

    def test_configured_assembly_runner_does_not_use_legacy_lowering(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "model.py"
            path.write_text(
                "@component(include=('width',))\n"
                "class Block:\n"
                "    width = 20.0\n"
                "    def build(self):\n"
                "        return Box(self.width, 10, 5)\n"
                "class Pair:\n"
                "    spacing = 30.0\n"
                "    def build(self):\n"
                "        left = Block(name='left')\n"
                "        right = left.copy(\n"
                "            name='right', placement=Placement(x=self.spacing)\n"
                "        )\n"
                "        model = left + right\n"
                "        model.configure(\n"
                "            active='A',\n"
                "            columns=(self.spacing,),\n"
                "            rows={'A': ('30 mm',), 'B': ('40 mm',)},\n"
                "        )\n"
                "        return model\n"
                "Pair()\n",
                encoding="utf-8",
            )

            with patch(
                "scpf.assembly._compile_assembly_legacy_with_dependencies",
                side_effect=AssertionError("legacy Assembly lowering used"),
            ):
                document = run_script(path)

        self.assertTrue(any(
            row["command"] == "config.configure"
            for row in document["commands"]
        ))
        self.assertTrue(any(
            row["command"] == "occurrence.copy"
            for row in document["commands"]
        ))


if __name__ == "__main__":
    unittest.main()
