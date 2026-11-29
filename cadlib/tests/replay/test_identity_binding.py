"""Backend document -> fake execution identity binding contract."""
import tempfile
import unittest
from pathlib import Path

from scpf.headless import run_document

from ._support import ScriptedSolidCraftTransport, replay_fixture


class ReplayAssignedIdentityTests(unittest.TestCase):
    def test_backend_returned_identities_drive_later_replay_phases(self):
        document = replay_fixture("replay_identity")
        transport = ScriptedSolidCraftTransport(
            [
                {
                    "command": "component.create",
                    "params": {"name": "Block"},
                    "result": {
                        "component": "native-component-901",
                        "occurrence": "native-root-occurrence-7",
                    },
                },
            ],
            [
                {
                    "command": "component.activate",
                    "params": {"component": "Block"},
                },
                {
                    "command": "occurrence.copy",
                    "params": {
                        "component": "native-component-901",
                        "name": "Copy",
                    },
                    "result": {
                        "occurrence": "native-occurrence-42",
                    },
                },
            ],
            [
                {
                    "command": "component.activate",
                    "params": {"component": "Block"},
                },
                {
                    "command": "occurrence.move",
                    "params": {
                        "occurrence": "native-occurrence-42",
                        "translate": [12, 0, 0],
                    },
                },
            ],
        )

        with tempfile.TemporaryDirectory(prefix="scpf-binding-contract-") as tmp:
            root = Path(tmp)
            result = run_document(
                document,
                save=root / "final.sc",
                work_dir=root / "work",
                _transport=transport,
            )

        transport.assert_complete()
        self.assertEqual(
            result["variables"],
            {
                "$component": "native-component-901",
                "$copy": "native-occurrence-42",
            },
        )
        self.assertNotEqual(
            result["variables"]["$component"],
            "$component",
        )
        self.assertNotEqual(
            result["variables"]["$copy"],
            "$copy",
        )

        self.assertEqual(len(transport.calls), 3)
        self.assertIsNone(transport.calls[0]["previous"])
        self.assertEqual(
            transport.calls[1]["previous"],
            transport.calls[0]["save"],
        )
        self.assertEqual(
            transport.calls[2]["previous"],
            transport.calls[1]["save"],
        )

        log = result["replay_log"]
        self.assertEqual(log["variables"], result["variables"])
        self.assertEqual(
            log["commands"][1]["resolved_params"]["component"],
            "native-component-901",
        )
        self.assertEqual(
            log["commands"][2]["resolved_params"]["occurrence"],
            "native-occurrence-42",
        )


if __name__ == "__main__":
    unittest.main()
