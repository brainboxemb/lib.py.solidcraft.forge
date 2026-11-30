"""Eight retained A/B AnchorFrames on one grounded parameterized frame."""

from scpf import Anchor

from common import (
    Bracket,
    FRONT_A,
    FRONT_B,
    REAR_A,
    REAR_B,
    group_brackets,
    parent_frame,
)


class AnchorFrameParity:
    frame_width = 120.0
    frame_depth = 80.0
    frame_height = 60.0

    def build(self):
        frame = parent_frame(self)

        cases = (
            (Anchor.FRONT_TOP_LEFT, FRONT_A, "left_front_top"),
            (Anchor.FRONT_BOTTOM_LEFT, FRONT_B, "left_front_bottom"),
            (Anchor.BACK_TOP_LEFT, REAR_A, "left_back_top"),
            (Anchor.BACK_BOTTOM_LEFT, REAR_B, "left_back_bottom"),
            (Anchor.FRONT_TOP_RIGHT, FRONT_B, "right_front_top"),
            (Anchor.FRONT_BOTTOM_RIGHT, FRONT_A, "right_front_bottom"),
            (Anchor.BACK_TOP_RIGHT, REAR_B, "right_back_top"),
            (Anchor.BACK_BOTTOM_RIGHT, REAR_A, "right_back_bottom"),
        )
        brackets = [
            Bracket(name=name).attach(
                frame,
                parent=corner,
                child=child_frame,
                name=f"Attach {name}",
            )
            for corner, child_frame, name in cases
        ]
        return frame + group_brackets(brackets)


AnchorFrameParity()
