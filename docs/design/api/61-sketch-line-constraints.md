# #61 — explicit Sketch line constraints

## Status

Accepted design for the first remaining slice of #61.

Forge already has first-class `Sketch` authoring, typed Sketch/profile objects,
semantic Sketch IR, face-supported workplanes and backend-owned sketch
lowering. This design does not introduce another Sketch object model.

## Goal

Allow callers to constrain a line segment of an authored `Polygon2D` without
using SolidCraft curve ids:

```python
width = Parameter("width", 40)
height = Parameter("height", 20)

with Sketch(name="Plate", plane="XY") as sketch:
    outline = Polygon2D(
        [(0, 0), (0, 20), (40, 20), (40, 0)],
        plane="XY",
    )
    left = sketch.segment(outline, 0)
    top = sketch.segment(outline, 1)
    sketch.vertical(left)
    sketch.horizontal(top)
    sketch.length(left, height)
    sketch.length(top, width)

body = sketch.extrude(5)
```

The Python segment handle is authoring identity only. It never contains a
SolidCraft id, replay variable or backend command index.

## Public semantics

### `Sketch.segment(profile, index)`

Returns one Sketch-owned handle for a straight segment of a profile already
owned by that Sketch.

The first qualified slice supports `Polygon2D` only. Polygon segment `i`
runs from point `i` to point `(i + 1) % n`.

The handle is valid only for the Sketch that created it.

### `Sketch.horizontal(segment)` / `Sketch.vertical(segment)`

Adds one driving orientation constraint to the referenced straight segment.

A segment may have at most one orientation constraint. Repeating the same
orientation is rejected rather than silently duplicating solver state; asking
for both orientations is also rejected.

### `Sketch.length(segment, value)`

Adds one positive driving length dimension. `value` may be a fixed CAD
dimension or a Parameter/Expression and remains symbolic through semantic IR.

A segment may have at most one driving length dimension.

## Semantic IR

The frontend normalizes explicit authored relationships into the existing
backend-neutral `SketchRelationsIR`:

- `SketchPointIR` owns authored polygon points;
- `SketchLineIR` owns segment topology;
- `SketchOrientationConstraintIR` references semantic line indexes;
- `SketchLengthDimensionIR` references semantic line indexes.

No new backend identity is added to IR.

Explicit authored relationships take precedence over the existing bounded
automatic parameterized-polygon relation inference. Coordinate-only
parameterized polygons continue to use their existing coordinate-dimension
representation when no explicit relations were authored.

## SolidCraft lowering

For a polygon with orientation/length relations, the SolidCraft backend:

1. creates the polygon with deterministic backend-local line ids;
2. emits `sketch.constraint.horizontal_vertical` for authored orientation;
3. emits `sketch.dimension` with the line id and authored value for each
   length dimension.

These line ids are backend-local command inputs and are not exposed through
the public API or semantic IR.

Coordinate-dimension-only polygons keep the existing symbolic-coordinate
lowering.

## Scope limits

This slice deliberately does not define:

- coincident/equal/symmetry/parallel/perpendicular/tangent APIs;
- point handles;
- arc constraints;
- constraints over sketch pattern/mirror results;
- cross-Sketch references;
- broader component/assembly anchor associativity owned by #59.

Those require their own demonstrated semantics rather than speculative API.

## Verification

Tests are separated by ownership:

- frontend: handles belong to their Sketch and invalid/duplicate constraints
  fail early;
- IR: public authoring normalizes to backend-neutral relation indexes and
  preserves Parameter identity;
- persistence: relation IR round-trips without frontend/backend identity;
- SolidCraft backend: constructed/persisted IR emits native constraint and
  dimension commands;
- a real model/API probe is added only if native saved-design behavior is not
  already covered by an existing qualified owner.
