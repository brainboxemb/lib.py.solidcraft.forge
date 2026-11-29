from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest

from cad_library_pages.implementation_reference import (
    implementation_reference,
    prepare_implementation_reference,
)


class ImplementationReferenceTests(unittest.TestCase):
    def _fixture(
        self,
        root: Path,
        *,
        api="Shape.taper",
        ir="TaperIR",
        command="solid.extrude",
        requires="taper",
        command_params="distance: expr; taper?: angle expr",
        emitted_command=None,
        emit_required_parameter=True,
    ):
        backend = root / "cadlib/src/scpf/backends/solidcraft"
        backend.mkdir(parents=True)
        ir_root = root / "cadlib/src/scpf/ir"
        ir_root.mkdir(parents=True)
        (root / "cadlib/src/scpf/version.py").write_text(
            'TESTED_SOLIDCRAFT_VERSION = "9.9.9"\n',
            encoding="utf-8",
        )
        (ir_root / "body.py").write_text(
            "class TaperIR:\n    pass\n",
            encoding="utf-8",
        )
        emitted = command if emitted_command is None else emitted_command
        emit_line = (
            f"    return _command(\\"{emitted}\\", taper=-1)\n"
            if emit_required_parameter
            else f"    return _command(\\"{emitted}\\")\n"
        )
        (backend / "operations.py").write_text(
            "def _command(name, **params):\n"
            "    return {\\"command\\": name, \\"params\\": params}\n\n"
            f"def lower(node: {ir}):\n"
            '    """Lower taper.\n\n'
            f"    @scpf.api {api}\n"
            f"    @scpf.ir {ir}\n"
            "    @scpf.backend solidcraft\n"
            "    @scpf.strategy native\n"
            f"    @scpf.command {command} requires={requires}\n"
            "    @scpf.reason Native feature preserves editable intent.\n"
            '    """\n'
            + emit_line,
            encoding="utf-8",
        )

        source = root / "site/source"
        source.mkdir(parents=True)
        (source / "api-reference.json").write_text(
            json.dumps(
                {
                    "schema": 2,
                    "references": [
                        {
                            "kind": "callable",
                            "name": "Shape.taper",
                            "summary": "Taper.",
                        }
                    ],
                }
            ),
            encoding="utf-8",
        )

        reference = root / "docs/reference/solidcraft/9.9.9"
        reference.mkdir(parents=True)
        (reference / "commands.json").write_text(
            json.dumps(
                [
                    {
                        "id": "solid.extrude",
                        "params": command_params,
                    }
                ]
            ),
            encoding="utf-8",
        )

    def test_extracts_and_validates_native_solidcraft_provenance(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._fixture(root)

            reference = implementation_reference(root)

            self.assertEqual(reference["solidcraft_version"], "9.9.9")
            self.assertEqual(len(reference["entries"]), 1)
            row = reference["entries"][0]
            self.assertEqual(row["api"], "Shape.taper")
            self.assertEqual(row["ir"], "TaperIR")
            self.assertEqual(row["backend"], "solidcraft")
            self.assertEqual(row["strategy"], "native")
            self.assertEqual(row["command"], "solid.extrude")
            self.assertEqual(row["requires"], ["taper"])
            self.assertEqual(row["backend_reference"]["version"], "9.9.9")

    def test_projects_markdown_and_machine_reference(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._fixture(root)
            site = root / "generated-site"

            prepare_implementation_reference(root, site)

            page = site / "content/reference/implementation/index.md"
            machine = site / "static/reference/implementation.json"
            self.assertTrue(page.is_file())
            self.assertTrue(machine.is_file())
            rendered = page.read_text(encoding="utf-8")
            self.assertIn("Shape.taper", rendered)
            self.assertIn("solid.extrude", rendered)
            self.assertIn("Backend dependencies", rendered)
            self.assertIn("requires taper", rendered)
            self.assertEqual(
                json.loads(machine.read_text(encoding="utf-8"))["entries"][0]["requires"],
                ["taper"],
            )

    def test_rejects_unknown_reviewed_api(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._fixture(root, api="Shape.missing")
            with self.assertRaisesRegex(ValueError, "unknown reviewed API"):
                implementation_reference(root)

    def test_rejects_unknown_semantic_ir(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._fixture(root, ir="MissingIR")
            with self.assertRaisesRegex(ValueError, "unknown semantic IR"):
                implementation_reference(root)

    def test_rejects_missing_solidcraft_command(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._fixture(root, command="solid.missing")
            with self.assertRaisesRegex(ValueError, "has no command"):
                implementation_reference(root)

    def test_rejects_marker_for_command_not_emitted_by_lowering(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._fixture(
                root,
                command="solid.extrude",
                emitted_command="solid.loft",
            )
            with self.assertRaisesRegex(ValueError, "is not emitted"):
                implementation_reference(root)

    def test_rejects_required_parameter_not_used_by_lowering(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._fixture(root, emit_required_parameter=False)
            with self.assertRaisesRegex(ValueError, "does not pass required parameter"):
                implementation_reference(root)

    def test_rejects_missing_solidcraft_capability(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._fixture(root, requires="taper", command_params="distance: expr")
            with self.assertRaisesRegex(ValueError, "lacks required capability"):
                implementation_reference(root)


if __name__ == "__main__":
    unittest.main()
