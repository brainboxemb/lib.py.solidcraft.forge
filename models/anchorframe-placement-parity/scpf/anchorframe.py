"""HUB75-like parity case using direct child AnchorFrame relationships."""

from scpf import Anchor, AnchorFrame

from common import Bracket, group_brackets, sideboards


class AnchorFrameParity:
    opening_width = 120.0
    board_depth = 80.0
    board_height = 60.0

    def build(self):
        left, right = sideboards(self)

        cases = (
            (left, Anchor.FRONT_TOP_LEFT, "left_front_top"),
            (left, Anchor.FRONT_BOTTOM_LEFT, "left_front_bottom"),
            (left, Anchor.BACK_TOP_LEFT, "left_back_top"),
            (left, Anchor.BACK_BOTTOM_LEFT, "left_back_bottom"),
            (right, Anchor.FRONT_TOP_RIGHT, "right_front_top"),
            (right, Anchor.FRONT_BOTTOM_RIGHT, "right_front_bottom"),
            (right, Anchor.BACK_TOP_RIGHT, "right_back_top"),
            (right, Anchor.BACK_BOTTOM_RIGHT, "right_back_bottom"),
        )
        brackets = [
            Bracket(name=name).attach(
                board,
                parent=corner,
                child=AnchorFrame(),
                name=f"Attach {name}",
            )
            for board, corner, name in cases
        ]
        return left + right + group_brackets(brackets)


AnchorFrameParity()
