"""Explicit Placement baseline derived from the retained HUB75 A/B frames."""

from scpf import Placement

from common import (
    Bracket,
    POSE_ROTATIONS,
    group_brackets,
    placement_poses,
    sideboards,
)


class PlacementParity:
    opening_width = 120.0
    board_depth = 80.0
    board_height = 60.0

    def build(self):
        left, right = sideboards(self)

        brackets = [
            Bracket(
                name=name,
                placement=Placement(
                    x=x,
                    y=y,
                    z=z,
                    rotation=POSE_ROTATIONS[name],
                ),
            )
            for name, x, y, z in placement_poses(self)
        ]
        return left + right + group_brackets(brackets)


PlacementParity()
