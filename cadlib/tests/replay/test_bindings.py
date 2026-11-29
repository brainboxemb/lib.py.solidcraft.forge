"""Late-binding contracts independent from CAD execution."""
import unittest

from scpf.replay import (
    ReplayBindings,
    apply_bindings,
    replay_chunks,
    validate_replay_document,
)


class ReplayBindingTableTests(unittest.TestCase):
    def test_logical_handle_binds_backend_assigned_identity_and_resolves_nested_values(self):
        bindings = ReplayBindings()
        bindings.bind("$occurrence", "native-occurrence-9042")

        self.assertEqual(
            bindings.resolve({
                "occurrence": "$occurrence",
                "targets": ["$occurrence"],
            }),
            {
                "occurrence": "native-occurrence-9042",
                "targets": ["native-occurrence-9042"],
            },
        )
        self.assertEqual(
            bindings.snapshot(),
            {"$occurrence": "native-occurrence-9042"},
        )

    def test_runtime_rebinding_fails_closed(self):
        bindings = ReplayBindings({"$occurrence": "native-occurrence-1"})
        with self.assertRaisesRegex(ValueError, "already bound"):
            bindings.bind("$occurrence", "native-occurrence-2")

        items = [{
            "command": "occurrence.copy",
            "params": {},
            "bind": {"$occurrence": "occurrence"},
        }]
        with self.assertRaisesRegex(ValueError, "already bound"):
            apply_bindings(
                items,
                [{"occurrence": "native-occurrence-3"}],
                bindings,
            )

    def test_missing_backend_result_field_fails_closed(self):
        items = [{
            "command": "occurrence.copy",
            "params": {},
            "bind": {"$copy": "occurrence"},
        }]
        with self.assertRaisesRegex(
            ValueError,
            "did not return field 'occurrence'",
        ):
            apply_bindings(items, [{"id": "different-field"}], ReplayBindings())

    def test_binding_selector_rejects_wrong_result_shape_and_null_selection(self):
        selector = {
            "field": "faces",
            "where": {"kind": "top"},
            "select": "name",
        }
        items = [{
            "command": "model.faces",
            "params": {},
            "bind": {"$face": selector},
        }]

        with self.assertRaisesRegex(ValueError, "field 'faces' is not a list"):
            apply_bindings(
                items,
                [{"faces": {"kind": "top"}}],
                ReplayBindings(),
            )

        with self.assertRaisesRegex(ValueError, "resolved to null"):
            apply_bindings(
                items,
                [{"faces": [{"kind": "top", "name": None}]}],
                ReplayBindings(),
            )

        with self.assertRaisesRegex(
            ValueError,
            "selected record has no field 'name'",
        ):
            apply_bindings(
                items,
                [{"faces": [{"kind": "top"}]}],
                ReplayBindings(),
            )

    def test_document_rejects_early_use_and_duplicate_declaration(self):
        early = {
            "format": "scpf-replay",
            "version": 2,
            "commands": [{
                "command": "occurrence.move",
                "params": {"occurrence": "$future"},
            }],
        }
        with self.assertRaisesRegex(ValueError, "before binding"):
            validate_replay_document(early)

        duplicate = {
            "format": "scpf-replay",
            "version": 2,
            "commands": [
                {
                    "command": "component.create",
                    "params": {},
                    "bind": {"$same": "component"},
                },
                {
                    "command": "occurrence.copy",
                    "params": {},
                    "bind": {"$same": "occurrence"},
                },
            ],
        }
        with self.assertRaisesRegex(ValueError, "bound more than once"):
            validate_replay_document(duplicate)

    def test_phase_chunks_wait_for_newly_bound_identity(self):
        commands = [
            {
                "command": "component.create",
                "params": {"name": "Block"},
                "bind": {"$component": "component"},
            },
            {
                "command": "occurrence.copy",
                "params": {"component": "$component"},
                "bind": {"$copy": "occurrence"},
            },
            {
                "command": "occurrence.move",
                "params": {"occurrence": "$copy"},
            },
        ]
        self.assertEqual(
            replay_chunks(commands),
            [[commands[0]], [commands[1]], [commands[2]]],
        )


if __name__ == "__main__":
    unittest.main()
