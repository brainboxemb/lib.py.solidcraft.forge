"""Shared scripted infrastructure for replay-unit tests."""
import json
from pathlib import Path


FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


def replay_fixture(name, filename="solidcraft.json"):
    return json.loads(
        (FIXTURES / name / filename).read_text(encoding="utf-8")
    )


class ScriptedSolidCraftTransport:
    """Strict fake transport returning only explicitly scripted backend results."""

    def __init__(self, *phases):
        self._phases = list(phases)
        self.calls = []

    def run_phase(
        self,
        commands,
        *,
        phase_index,
        previous,
        save,
        export,
        work,
    ):
        if not self._phases:
            raise AssertionError(
                f"unexpected SolidCraft replay phase {phase_index}: {commands!r}"
            )
        script = self._phases.pop(0)
        expected = [step["command"] for step in script]
        actual = [item["command"] for item in commands]
        if actual != expected:
            raise AssertionError(
                f"unexpected SolidCraft commands in phase {phase_index}: "
                f"expected {expected!r}, got {actual!r}"
            )
        for item, step in zip(commands, script):
            if "params" in step and item.get("params", {}) != step["params"]:
                raise AssertionError(
                    f"unexpected params for {item['command']}: "
                    f"expected {step['params']!r}, "
                    f"got {item.get('params', {})!r}"
                )
        self.calls.append({
            "phase_index": phase_index,
            "commands": commands,
            "previous": previous,
            "save": save,
            "export": export,
            "work": work,
        })
        return [step.get("result", {}) for step in script]

    def assert_complete(self):
        if self._phases:
            raise AssertionError(
                f"{len(self._phases)} scripted SolidCraft phase(s) were unused"
            )
