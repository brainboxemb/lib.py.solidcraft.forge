"""Provide the historical import facade for the typed frontend Sketch owner.

Inputs: canonical Sketch implementation objects from scpf.frontend.sketch.
Outputs: stable compatibility names for existing scpf.explicit_sketch imports.
Lifecycle: Compatibility facade; it owns no independent Sketch behavior.
"""

from .frontend.sketch import Sketch, register_profile

__all__ = ["Sketch", "register_profile"]
