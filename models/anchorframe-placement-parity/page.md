# AnchorFrame / Placement Parity

## Goal

Qualify the historical HUB75-like A/B `AnchorFrame` orientation contract
without mixing it with the separate multi-parent grounding regression.

The owner contains two SCPF implementations of the same nine-body assembly:

- **anchorframe** — eight rigid standard-corner → retained A/B
  `AnchorFrame` relationships on one grounded parent;
- **placement** — eight explicit axis-angle `Placement` poses derived from
  those exact same parent and child frames.

The grounded parent is a parameterized `FrameBlock`. Its dimensions change
inside the component definition during saved-design mutation, so qualification
does not depend on moving a grounded occurrence.

## Retained A/B child-frame contract

The child references come from the retained HUB75 joint-anatomy evidence:

- inside/component origin `I = (0, 0, 0)`;
- point A = `(0, 0, -w)`;
- point B = `(w, 0, 0)`;
- front A/B: joint `z=+Y`, `x=-Z`;
- rear A/B: joint `z=-Y`, `x=+X`.

The parent uses the eight standard corners of `FrameBlock`. SolidCraft mates
B.z against A.z by default, while the authored X axes fix the remaining
clocking. The Placement variant encodes those same mated frames directly; it is
therefore a semantic oracle, not a separately invented orientation scheme.

## Why the brackets are non-symmetric

Each Bracket is 20 × 10 × 6 mm with its component origin at its inside corner.
A cube could hide a clocking error. The unequal dimensions make a wrong local
X direction change the measured world envelope.

## Corner clocking

The selected SolidCraft corner topology owns the parent normal. Forge supplies
the existing standard-corner local X direction when the child is an
`AnchorFrame`; it does not introduce another orientation/matrix engine.

This is the bounded backend correction in #941.

## Grouping

All eight brackets live below one `CornerBrackets` browser group. The empty
group occurrence stays `grounded=false`; grouping is hierarchy only and is
not used as a solver constraint.

## Saved-design proof

The initial parent is 120 × 80 × 60 mm. Native verification changes it to
160 × 100 × 80 mm without rerunning Python. Both implementations must produce
the same nine body envelopes before and after the edit.

## Historical two-SideBoard finding

An earlier diagnostic draft used two independently parameter-positioned
SideBoards. The left bracket chain solved because it became SolidCraft's fixed
reference; the right board remained a separate floating 6-DOF chain, so its
joints were not placed. That is a grounding/connectivity result for #65, not a
valid AnchorFrame orientation oracle.

Current Forge deliberately does not revive the old rule that browser groups
implicitly ground physical parents. A production assembly must connect or
ground its mechanical parent chain explicitly.
