# Native torus

> Documentation provenance: authored for Forge issue #953 from the current SolidCraft 0.50 `solid.torus` command contract and this owner's qualification evidence.

- **Group:** `fundamentals`
- **Saved-design required:** `true`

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

One closed native ring with a single `TorusFeature`. SolidCraft 0.50 reports
the body as one kernel face; the generic measurement classifier currently calls
that surface `other`, so Forge does not fake a `torus` face label. Native
verification instead combines the TorusFeature history with the exact bounds,
one-face body and analytic volume `2 × π² × major × minor²`.

## Geometry evidence

**Bounds sufficient:** `false`

Bounds alone cannot distinguish the ring from another body with the same outer
envelope. Verification therefore requires native Torus history, exactly one body face,
closed-body state and analytic volume in addition to the mesh envelope.

## Visual evidence

The approved ISO regression baseline comes from the current SolidCraft
`solidcraft-visual` adapter after native/geometry qualification proved this
owner. The reproduced render passes with zero normalized pixel difference; no
synthetic or borrowed baseline is used.

## Backend scope

SolidCraft is qualified here. Mitcad Torus lowering is deliberately not part of
#953 and must remain fail-closed until separately demonstrated.
