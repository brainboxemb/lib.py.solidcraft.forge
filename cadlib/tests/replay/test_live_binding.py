"""Live SolidCraft replay uses the same late-binding contract as headless."""
import unittest
from unittest.mock import call, patch

from scpf.live import send_document

from ._support import replay_fixture


class LiveReplayBindingTests(unittest.TestCase):
    @patch("scpf.live._execute")
    @patch("scpf.live.send_commands")
    def test_live_checkpoint_replay_uses_backend_returned_identities(
        self,
        send_commands,
        execute,
    ):
        document = replay_fixture("replay_identity")
        execute.side_effect = [
            {"checkpoint": 77},
            {"restored": True},
        ]
        send_commands.side_effect = [
            {
                "results": [{
                    "component": "live-native-component-901",
                }]
            },
            {
                "results": [{
                    "occurrence": "live-native-occurrence-42",
                }]
            },
            {
                "results": [{}],
            },
        ]

        result = send_document(
            document,
            connect="test",
            directory="/tmp/design",
        )

        self.assertEqual(
            result["variables"],
            {
                "$component": "live-native-component-901",
                "$copy": "live-native-occurrence-42",
            },
        )
        self.assertEqual(
            send_commands.call_args_list[0].args[0],
            [{
                "command": "component.create",
                "params": {"name": "Block"},
            }],
        )
        self.assertEqual(
            send_commands.call_args_list[1].args[0],
            [{
                "command": "occurrence.copy",
                "params": {
                    "component": "live-native-component-901",
                    "name": "Copy",
                },
            }],
        )
        self.assertEqual(
            send_commands.call_args_list[2].args[0],
            [{
                "command": "occurrence.move",
                "params": {
                    "occurrence": "live-native-occurrence-42",
                    "translate": [12, 0, 0],
                },
            }],
        )
        self.assertEqual(
            execute.call_args_list[0],
            call(
                "edit.checkpoint",
                {},
                connect="test",
                directory="/tmp/design",
                timeout=3610,
            ),
        )
        self.assertEqual(
            execute.call_args_list[-1],
            call(
                "edit.restore_checkpoint",
                {"checkpoint": 77, "forget": True},
                connect="test",
                directory="/tmp/design",
                timeout=3610,
            ),
        )
        self.assertEqual(
            result["replay_log"]["variables"],
            result["variables"],
        )


if __name__ == "__main__":
    unittest.main()
