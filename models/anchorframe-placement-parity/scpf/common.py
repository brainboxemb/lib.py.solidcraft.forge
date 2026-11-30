"""Shared grounded-frame geometry and retained HUB75 A/B child-frame intent."""

from scpf import Anchor, AnchorFrame, Box, Placement, component, half


BRACKET_WIDTH = 20.0
BRACKET_DEPTH = 10.0
BRACKET_WALL = 6.0


@component
class FrameBlock:
    """One grounded parent whose own dimensions remain saved-design parameters."""

    width = 120.0
    depth = 80.0
    height = 60.0

    def build(self):
        return Box(
            self.width,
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


# Placement poses obtained by mating B.z against A.z (SolidCraft's default
# joint convention) while aligning the authored x axes. These are deliberately
# explicit qualification values, not a Forge transform engine.
POSE_ROTATIONS = {
    "left_front_top": None,
    "left_front_bottom": ((0, -1, 0), 90),
    "left_back_top": None,
    "left_back_bottom": ((0, -1, 0), 90),
    "right_front_top": ((0, 1, 0), 90),
    "right_front_bottom": ((0, 1, 0), 180),
    "right_back_top": ((0, 1, 0), 90),
    "right_back_bottom": ((0, 1, 0), 180),
}


def parent_frame(owner):
    """Build the one grounded parent frame at the design origin."""
    return FrameBlock(
        width=owner.frame_width,
        depth=owner.frame_depth,
        height=owner.frame_height,
        name="frame",
    )


def placement_poses(owner):
    """Return explicit bracket poses equivalent to the retained A/B frames."""
    left_x = -half(owner.frame_width)
    right_x = half(owner.frame_width)
    front_y = -half(owner.frame_depth)
    back_y = half(owner.frame_depth)
    w = BRACKET_WALL

    return (
        ("left_front_top", left_x, front_y, owner.frame_height + w),
        ("left_front_bottom", left_x, front_y, -w),
        ("left_back_top", left_x, back_y, owner.frame_height + w),
        ("left_back_bottom", left_x, back_y, -w),
        ("right_front_top", right_x, front_y, owner.frame_height + w),
        ("right_front_bottom", right_x, front_y, -w),
        ("right_back_top", right_x, back_y, owner.frame_height + w),
        ("right_back_bottom", right_x, back_y, -w),
    )


def bracket_placement(name, x, y, z):
    """Create one explicit parity Placement without inventing transform logic."""
    return Placement(
        x=x,
        y=y,
        z=z,
        rotation=POSE_ROTATIONS[name],
    )


def group_brackets(brackets):
    """Keep browser hierarchy separate from mechanical grounding semantics."""
    grouped = brackets[0]
    for bracket in brackets[1:]:
        grouped = grouped + bracket
    return grouped.group("CornerBrackets")
