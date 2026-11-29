"""Helpers for backend-unit tests that start at persisted semantic IR."""
import json
from pathlib import Path

from scpf.ir import loads_model_ir, loads_semantic_design


_FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


def fixture_text(name, suffix):
    return (_FIXTURES / name / suffix).read_text(encoding="utf-8")


def fixture_json(name, suffix):
    return json.loads(fixture_text(name, suffix))


def persisted_model(name):
    """Load backend input without executing public authoring code."""
    return loads_model_ir(fixture_text(name, "model.ir.json"))


def persisted_design(name):
    """Load one persisted semantic design without authoring reconstruction."""
    return loads_semantic_design(fixture_text(name, "design.ir.json"))
