# AnchorFrame / Placement Parity

## Goal

Rebuild the historical HUB75-like AnchorFrame regression as one current Forge
qualification without moving product-specific HUB75 code back into Forge.

The owner contains two SCPF implementations of the same ten-body assembly:

- **anchorframe** — eight rigid standard-corner → direct `AnchorFrame`
  relationships;
- **placement** — eight explicit axis-angle `Placement` poses representing
  the same intended corner frames.

Both implementations use the same two parameterized SideBoards and the same
non-symmetric 20 × 10 × 6 mm Bracket definition. The child references follow
the retained HUB75 joint-anatomy evidence instead of using a generic default
frame:

- point A = `(0, 0, -w)`;
- point B = `(w, 0, 0)`;
- front A/B: joint `z=+Y`, `x=-Z`;
- rear A/B: joint `z=-Y`, `x=+X`.

The explicit Placement variant is derived from those same parent and child
frames, so it is a semantic parity baseline rather than a separately invented
orientation scheme.

## Why the brackets are non-symmetric

A cube could hide a clocking error. The unequal Bracket dimensions make an
incorrect local X direction change the measured body envelope, so native body
bounds detect wrong corner orientation rather than only wrong position.

## Grouping

All eight brackets live below one `CornerBrackets` browser group while the
SideBoards remain outside that group. Grouping is hierarchy only in current
Forge: the empty group occurrence stays ungrounded and mechanical grounding
belongs to the physical child occurrences.

This deliberately replaces the historical conditional-group-grounding design
with the simpler current invariant.

## Corner clocking

SolidCraft 0.42 derives the parent normal from the selected corner topology,
but the remaining clocking is ambiguous when the child is a direct
`AnchorFrame`. Forge therefore supplies the existing standard-corner local X
direction on that parent origin. The topology-backed parent Z direction remains
native; Forge does not replace it with a second orientation solver.

The diagnostic deliberately uses the retained A/B child frames because a
default `AnchorFrame()` represents a different joint frame and is not a valid
oracle for the historical case. No new public API or per-model workaround is
introduced.

## Saved-design proof

The initial design uses:

- opening width 120 mm;
- board depth 80 mm;
- board height 60 mm;
- 12 mm board thickness.

Native verification then changes the saved design to 160 × 100 × 80 mm without
rerunning Python. Both implementations must still produce exactly the same ten
body envelopes.

A pass proves the current generic relationship/group foundation; it does not
require the production HUB75 model to replace its working explicit Placement
implementation.
