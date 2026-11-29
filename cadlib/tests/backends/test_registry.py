"""Backend registry tests stop at backend adapters."""
import unittest

from scpf.backends import BackendAdapter, backend_ids, get_backend


class BackendRegistryTests(unittest.TestCase):
    def test_registry_exposes_backend_adapters_without_running_authoring(self):
        self.assertEqual(backend_ids(), ("solidcraft", "mitcad"))

        solidcraft = get_backend("solidcraft")
        mitcad = get_backend("mitcad")
        for backend in (solidcraft, mitcad):
            self.assertIsInstance(backend, BackendAdapter)
            self.assertTrue(callable(backend.compile_ir))
            self.assertTrue(backend.document_family)
            self.assertTrue(backend.executor)

        self.assertTrue(solidcraft.supports_assemblies)
        self.assertFalse(mitcad.supports_assemblies)
        self.assertFalse(solidcraft.experimental)
        self.assertTrue(mitcad.experimental)

    def test_backend_metadata_declares_stable_and_experimental_contracts(self):
        solidcraft = get_backend("solidcraft")
        self.assertEqual(solidcraft.id, "solidcraft")
        self.assertEqual(solidcraft.display_name, "SolidCraft")
        self.assertEqual(solidcraft.executor, "solidcraft-cli")
        self.assertIn("stable-forge-surface", solidcraft.capabilities)
        self.assertIn("native-topology", solidcraft.capabilities)

        mitcad = get_backend("mitcad")
        self.assertEqual(mitcad.id, "mitcad")
        self.assertEqual(mitcad.display_name, "Mitcad")
        self.assertEqual(mitcad.document_family, "scpf-mitcad")
        self.assertEqual(mitcad.executor, "mitcad-mcp")
        self.assertEqual(
            mitcad.capabilities,
            frozenset(
                {
                    "primitive.box",
                    "primitive.cylinder",
                    "primitive.sphere",
                    "boolean.subtract",
                    "boolean.join",
                    "boolean.intersect",
                    "placement.primitive",
                    "sketch.circle",
                    "sketch.polygon",
                    "profile.region",
                    "feature.extrude.distance",
                    "feature.extrude.symmetric",
                    "feature.revolve.angle",
                    "feature.revolve.cut",
                    "reference.axis-line.shifted-principal",
                    "reference.plane.principal",
                    "configuration.suppress.feature",
                    "modify.chamfer.face-boundary",
                    "native-topology",
                }
            ),
        )

    def test_unknown_backend_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "unknown SCPF backend"):
            get_backend("unknown")


if __name__ == "__main__":
    unittest.main()
