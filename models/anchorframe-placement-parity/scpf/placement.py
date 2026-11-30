"""Known-good explicit Placement baseline for AnchorFrame parity."""

from scpf import Anchor, Placement, half

from common import Bracket, CORNER_ROTATIONS, group_brackets, sideboards


class PlacementParity:
    opening_width = 120.0
    board_depth = 80.0
    board_height = 60.0

    def build(self):
        left, right = sideboards(self)

        left_x = -half(self.opening_width) - half(12.0)
        right_x = half(self.opening_width) + half(12.0)
        front_y = -half(self.board_depth)
        back_y = half(self.board_depth)

        poses = (
            ("left_front_top", left_x, front_y, self.board_height, Anchor.FRONT_TOP_LEFT),
            ("left_front_bottom", left_x, front_y, 0, Anchor.FRONT_BOTTOM_LEFT),
            ("left_back_top", left_x, back_y, self.board_height, Anchor.BACK_TOP_LEFT),
            ("left_back_bottom", left_x, back_y, 0, Anchor.BACK_BOTTOM_LEFT),
            ("right_front_top", right_x, front_y, self.board_height, Anchor.FRONT_TOP_RIGHT),
            ("right_front_bottom", right_x, front_y, 0, Anchor.FRONT_BOTTOM_RIGHT),
            ("right_back_top", right_x, back_y, self.board_height, Anchor.BACK_TOP_RIGHT),
            ("right_back_bottom", right_x, back_y, 0, Anchor.BACK_BOTTOM_RIGHT),
        )
        brackets = [
            Bracket(
                name=name,
                placement=Placement(
                    x=x,
                    y=y,
                    z=z,
                    rotation=CORNER_ROTATIONS[corner],
                ),
            )
            for name, x, y, z, corner in poses
        ]
        return left + right + group_brackets(brackets)


PlacementParity()
