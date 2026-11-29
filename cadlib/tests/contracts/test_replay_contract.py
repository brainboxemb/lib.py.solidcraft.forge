"""Backend document -> scripted replay contract tests.

This layer consumes a persisted backend document directly. The strict transport
checks command sequencing only and intentionally returns no invented geometry
or topology evidence.
"""
import tempfile
import unittest
from pathlib import Path

from scpf.headless import run_document

from ._support import ScriptedDocumentTransport, fixture_json


class ReplayContractTests(unittest.TestCase):
    def test_persisted_solidcraft_document_replays_without_frontend_or_backend(self):
        document = fixture_json("simple_box", "model.solidcraft.json")
        transport = ScriptedDocumentTransport(document["commands"])

        with tempfile.TemporaryDirectory(prefix="scpf-contract-replay-") as tmp:
            result = run_document(
                document,
                save=Path(tmp) / "model.sc",
                work_dir=Path(tmp) / "work",
                _transport=transport,
            )

        transport.assert_complete()
        self.assertEqual(result["completed"], len(document["commands"]))
        self.assertEqual(
            sum(len(call) for call in transport.calls),
            len(document["commands"]),
        )


if __name__ == "__main__":
    unittest.main()
