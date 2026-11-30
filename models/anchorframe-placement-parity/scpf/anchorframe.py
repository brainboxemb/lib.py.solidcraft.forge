"""HUB75-like parity case using retained A/B child AnchorFrames."""

from scpf import Anchor

from common import (
    Bracket,
    FRONT_A,
    FRONT_B,
    REAR_A,
    REAR_B,
    group_brackets,
    sideboards,
)


class AnchorFrameParity:
    opening_width = 120.0
    board_depth = 80.0
    board_height = 60.0

    def build(self):
        left, right = sideboards(self)

        cases = (
            (left, Anchor.FRONT_TOP_LEFT, FRONT_A, "left_front_top"),
            (left, Anchor.FRONT_BOTTOM_LEFT, FRONT_B, "left_front_bottom"),
            (left, Anchor.BACK_TOP_LEFT, REAR_A, "left_back_top"),
            (left, Anchor.BACK_BOTTOM_LEFT, REAR_B, "left_back_bottom"),
            (right, Anchor.FRONT_TOP_RIGHT, FRONT_B, "right_front_top"),
            (right, Anchor.FRONT_BOTTOM_RIGHT, FRONT_A, "right_front_bottom"),
            (right, Anchor.BACK_TOP_RIGHT, REAR_B, "right_back_top"),
            (right, Anchor.BACK_BOTTOM_RIGHT, REAR_A, "right_back_bottom"),
        )
        brackets = [
            Bracket(name=name).attach(
                board,
                parent=corner,
                child=child_frame,
                name=f"Attach {name}",
            )
            for board, corner, child_frame, name in cases
        ]
        return left + right + group_brackets(brackets)


AnchorFrameParity()
