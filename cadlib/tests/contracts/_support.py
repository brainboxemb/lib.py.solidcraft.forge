"""Shared helpers for layered semantic-IR contract tests.

The helpers only load persisted fixture data, execute trusted Python authoring
fixtures and provide a strict scripted replay transport. They do not derive
geometry or infer native topology.
"""
from __future__ import annotations

import json
from pathlib import Path
import runpy

from scpf.ir import loads_model_ir, loads_semantic_design, normalize_model


FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


def fixture_path(name: str, suffix: str) -> Path:
    return FIXTURES / name / suffix


def fixture_text(name: str, suffix: str) -> str:
    return fixture_path(name, suffix).read_text(encoding="utf-8")


def fixture_json(name: str, suffix: str):
    return json.loads(fixture_text(name, suffix))


def authoring_model(name: str):
    """Execute one normal Python fixture and return its declared semantic model."""
    namespace = runpy.run_path(str(fixture_path(name, "model.py")))
    try:
        model_name = namespace["MODEL_NAME"]
        authored = namespace["MODEL"]
    except KeyError as exc:
        raise AssertionError(
            f"{name}/model.py must define MODEL_NAME and MODEL"
        ) from exc
    return model_name, normalize_model(authored)


def persisted_model(name: str):
    """Load legacy ModelIR fixture without executing authoring Python."""
    return loads_model_ir(fixture_text(name, "model.ir.json"))


def persisted_design(name: str):
    """Load generic semantic design without executing authoring Python."""
    return loads_semantic_design(fixture_text(name, "design.ir.json"))


class ScriptedDocumentTransport:
    """Strict transport for a pre-authored command document.

    The transport verifies the exact command stream it receives and returns one
    empty result per command. It never simulates CAD geometry or topology.
    """

    def __init__(self, expected_commands):
        self._expected = tuple(expected_commands)
        self._offset = 0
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
        expected = self._expected[
            self._offset:self._offset + len(commands)
        ]
        if tuple(commands) != expected:
            raise AssertionError(
                f"unexpected replay phase {phase_index}: "
                f"expected {expected!r}, got {tuple(commands)!r}"
            )
        self._offset += len(commands)
        self.calls.append(tuple(commands))
        return [{} for _ in commands]

    def assert_complete(self):
        if self._offset != len(self._expected):
            raise AssertionError(
                f"{len(self._expected) - self._offset} expected commands unused"
            )
