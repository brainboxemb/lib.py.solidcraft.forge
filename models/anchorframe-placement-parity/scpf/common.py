"""Shared HUB75-like geometry and retained A/B child-frame intent."""

from scpf import Anchor, AnchorFrame, Box, Placement, component, half


BOARD_THICKNESS = 12.0
BRACKET_WIDTH = 20.0
BRACKET_DEPTH = 10.0
BRACKET_WALL = 6.0


@component
class SideBoard:
    """One reusable 12 mm board with parametric depth and height."""

    THICKNESS = BOARD_THICKNESS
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
    """Non-symmetric marker body with component origin at its inside corner."""

    def build(self):
        return Box(
            BRACKET_WIDTH,
            BRACKET_DEPTH,
            BRACKET_WALL,
            anchor=Anchor.FRONT_BOTTOM_LEFT,
        )


# Retained HUB75 joint-anatomy contract:
# I=(0,0,0), A=(0,0,-w), B=(w,0,0).
# Both front A/B frames use z=+Y and x=-Z.
# Both rear A/B frames use z=-Y and x=+X.
FRONT_A = AnchorFrame(
    origin=(0, 0, -BRACKET_WALL),
    z=Anchor.BACK,
    x=Anchor.DOWN,
)
FRONT_B = AnchorFrame(
    origin=(BRACKET_WALL, 0, 0),
    z=Anchor.BACK,
    x=Anchor.DOWN,
)
REAR_A = AnchorFrame(
    origin=(0, 0, -BRACKET_WALL),
    z=Anchor.FRONT,
    x=Anchor.RIGHT,
)
REAR_B = AnchorFrame(
    origin=(BRACKET_WALL, 0, 0),
    z=Anchor.FRONT,
    x=Anchor.RIGHT,
)


# Explicit Placement poses obtained by mating the retained A/B child frames to
# the documented standard-corner parent z/x frames. Every pose is a 180-degree
# axis-angle rotation; no generic transform helper is needed for this fixture.
POSE_ROTATIONS = {
    "left_front_top": ((0, 0, 1), 180),
    "left_front_bottom": ((1, 0, -1), 180),
    "left_back_top": ((1, 0, 0), 180),
    "left_back_bottom": ((1, 0, 1), 180),
    "right_front_top": ((1, 0, 1), 180),
    "right_front_bottom": ((1, 0, 0), 180),
    "right_back_top": ((1, 0, -1), 180),
    "right_back_bottom": ((0, 0, 1), 180),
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


def placement_poses(owner):
    """Return explicit known-intent bracket poses equivalent to the A/B frames."""
    left_x = -half(owner.opening_width) - half(BOARD_THICKNESS)
    right_x = half(owner.opening_width) + half(BOARD_THICKNESS)
    front_y = -half(owner.board_depth)
    back_y = half(owner.board_depth)
    w = BRACKET_WALL

    return (
        ("left_front_top", left_x, front_y, owner.board_height + w),
        ("left_front_bottom", left_x, front_y, w),
        ("left_back_top", left_x, back_y, owner.board_height - w),
        ("left_back_bottom", left_x, back_y, -w),
        ("right_front_top", right_x, front_y, owner.board_height - w),
        ("right_front_bottom", right_x, front_y, -w),
        ("right_back_top", right_x, back_y, owner.board_height + w),
        ("right_back_bottom", right_x, back_y, w),
    )


def group_brackets(brackets):
    """Keep browser hierarchy separate from mechanical grounding semantics."""
    grouped = brackets[0]
    for bracket in brackets[1:]:
        grouped = grouped + bracket
    return grouped.group("CornerBrackets")
