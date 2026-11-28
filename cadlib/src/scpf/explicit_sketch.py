"""Compatibility facade for the frontend Sketch owner.

The implementation lives in :mod:`scpf.frontend.sketch`. This module keeps
the historical import path stable while Block A moves authoring ownership under
`scpf.frontend`.
"""

from .frontend.sketch import Sketch, register_profile

__all__ = ["Sketch", "register_profile"]
