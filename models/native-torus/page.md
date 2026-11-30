# Native torus

> Documentation provenance: authored for Forge issue #953 from the current SolidCraft 0.50 `solid.torus` command contract and this owner's qualification evidence.

- **Group:** `fundamentals`
- **Saved-design required:** `false`

## Goal

Qualify one typed public Torus primitive without approximating a ring through a
Sketch/Revolve sequence.

## Forge API

`Torus(*, major, minor, anchor=Anchor.CENTER)`.

Both values are radii. `minor` must be positive and smaller than `major`.
The ring is always oriented around world Z because that is the native
SolidCraft Torus contract. Placement uses normal Forge anchors and `at()`.

## How Forge builds it in SolidCraft

Forge normalizes `TorusPrimitive` to `PlacementIR(TorusIR)` and emits one
native `solid.torus` command. New/join/cut/intersect reuse the ordinary typed
primitive CSG path. No Revolve, temporary body or mesh approximation is used.

## SolidCraft result

One closed native ring with a single `TorusFeature`. Native measurement must
report exactly one toroidal face, bounds from -25/-25/-5 to 25/25/5 and the
analytic torus volume `2 × π² × major × minor²`.

## Geometry evidence

**Bounds sufficient:** `false`

Bounds alone cannot distinguish the ring from another body with the same outer
envelope. Verification therefore requires native Torus history, one toroidal
face, closed-body state and analytic volume in addition to the mesh envelope.

## Visual evidence

Visual regression is added from a captured current SolidCraft render only after
the native/geometry qualification run proves this owner. No synthetic baseline
is accepted.

## Backend scope

SolidCraft is qualified here. Mitcad Torus lowering is deliberately not part of
#953 and must remain fail-closed until separately demonstrated.
