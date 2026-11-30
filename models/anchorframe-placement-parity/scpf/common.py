"""Shared geometry and intended corner poses for AnchorFrame parity."""

from scpf import Anchor, Box, Placement, component, half


@component
class SideBoard:
    """One reusable 12 mm board with parametric depth and height."""

    THICKNESS = 12.0
    depth = 80.0
    height = 60.0

    def build(self):
        return Box(
            self.THICKNESS,
            self.depth,
            self.height,
            anchor=Anchor.BOTTOM,
        )


@component
class Bracket:
    """Non-symmetric marker body so joint clocking changes its envelope."""

    def build(self):
        return Box(20, 10, 6)


# Standard-corner frame rotations expressed as ordinary axis-angle Placement.
# These are the known-good geometric poses that the AnchorFrame implementation
# must reproduce natively.
CORNER_ROTATIONS = {
    Anchor.FRONT_TOP_LEFT: ((1, 1, -1), 120),
    Anchor.FRONT_BOTTOM_LEFT: ((1, 0, 0), 90),
    Anchor.BACK_TOP_LEFT: ((-1, 0, 0), 90),
    Anchor.BACK_BOTTOM_LEFT: ((-1, -1, -1), 120),
    Anchor.FRONT_TOP_RIGHT: ((0, -1, 1), 180),
    Anchor.FRONT_BOTTOM_RIGHT: ((1, -1, 1), 120),
    Anchor.BACK_TOP_RIGHT: ((-1, 1, 1), 120),
    Anchor.BACK_BOTTOM_RIGHT: ((0, 1, 1), 180),
}


def sideboards(owner):
    """Build the two reusable boards at their parametric root positions."""
    left = SideBoard(
        depth=owner.board_depth,
        height=owner.board_height,
        name="left_board",
        placement=Placement(x=-half(owner.opening_width)),
    )
    right = left.copy(
        name="right_board",
        placement=Placement(x=half(owner.opening_width)),
    )
    return left, right


def group_brackets(brackets):
    """Keep browser hierarchy separate from mechanical grounding semantics."""
    grouped = brackets[0]
    for bracket in brackets[1:]:
        grouped = grouped + bracket
    return grouped.group("CornerBrackets")
