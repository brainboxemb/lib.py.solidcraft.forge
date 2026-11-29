"""Guard the source-aligned test ownership structure."""

from pathlib import Path
import unittest

TEST_ROOT = Path(__file__).resolve().parents[1]


class TestOwnershipLayoutTests(unittest.TestCase):
    def test_root_contains_no_unowned_test_modules(self):
        self.assertEqual(sorted(path.name for path in TEST_ROOT.glob("test_*.py")), [])

    def test_retired_compatibility_shadow_is_not_recreated(self):
        self.assertFalse(
            (TEST_ROOT / "contracts" / "compatibility").exists()
        )

    def test_major_test_areas_are_discoverable_packages(self):
        for relative in (
            "contracts", "frontend", "ir", "compiler", "backends",
            "replay", "runner", "integration", "package",
        ):
            with self.subTest(relative=relative):
                self.assertTrue((TEST_ROOT / relative / "__init__.py").is_file())


if __name__ == "__main__":
    unittest.main()
