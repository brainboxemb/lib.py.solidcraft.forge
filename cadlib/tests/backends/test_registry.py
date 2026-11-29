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

    def test_unknown_backend_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "unknown SCPF backend"):
            get_backend("unknown")


if __name__ == "__main__":
    unittest.main()
