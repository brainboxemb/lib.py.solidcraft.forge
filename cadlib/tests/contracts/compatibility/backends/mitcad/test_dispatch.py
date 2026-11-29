"""Backend selection and fail-closed dispatch contracts for Mitcad."""

from pathlib import Path
import unittest

from scpf.runner import run_script

ROOT = Path(__file__).resolve().parents[6]
SIMPLE_BOX = ROOT / "models/simple-box/scpf/model.py"


class MitcadDispatchTests(unittest.TestCase):
    def test_unknown_runner_backend_is_rejected_before_model_execution(self):
        with self.assertRaisesRegex(ValueError, "unknown SCPF backend"):
            run_script(SIMPLE_BOX, backend="unknown")


if __name__ == "__main__":
    unittest.main()
