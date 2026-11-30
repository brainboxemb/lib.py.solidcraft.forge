"""Explicit Placement baseline for the same retained A/B frame mating."""

from scpf import Placement

from common import (
    Bracket,
    POSE_ROTATIONS,
    bracket_placement,
    group_brackets,
    parent_frame,
    placement_poses,
)


class PlacementParity:
    frame_width = 120.0
    frame_depth = 80.0
    frame_height = 60.0

    def build(self):
        frame = parent_frame(self)
        brackets = [
            Bracket(
                name=name,
                placement=bracket_placement(name, x, y, z),
            )
            for name, x, y, z in placement_poses(self)
        ]
        return frame + group_brackets(brackets)


PlacementParity()
