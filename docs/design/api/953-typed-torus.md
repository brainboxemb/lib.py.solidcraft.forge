# #953 — typed native Torus primitive

Status: accepted for implementation on the normal `dev` lane.

## Problem

Forge's active primitive pipeline supports Box, Cylinder, Cone and Sphere but
has no semantic Torus type. The SolidCraft 0.50 command contract exposes a
native `solid.torus` with required major/minor radii, an optional center and
the ordinary primitive Boolean fields.

## Public contract

~~~python
Torus(*, major, minor, anchor=Anchor.CENTER)
~~~

`major` is the radius from the torus center to the center of the round
section. `minor` is the section radius and must remain smaller than
`major`. Both are positive CAD length expressions.

The torus is always oriented around world Z. Forge does not invent an axis
option that native `solid.torus` does not own. Cardinal anchors resolve
against the world bounds: X/Y half-extent is `major + minor`, and Z
half-extent is `minor`.

## Typed flow

~~~text
TorusPrimitive
-> PlacementIR(TorusIR)
-> SolidCraft solid.torus
~~~

`TorusIR` carries only `major_radius` and `minor_radius`. Placement owns
the center/anchor meaning exactly as for other typed primitives. Boolean
composition reuses the established native primitive CSG path.

Mitcad support is deliberately out of scope. A Torus semantic IR presented to
a backend without a qualified native contract must fail explicitly.

## Qualification

The `native-torus` verification owner proves the public command contract,
semantic IR persistence, native `TorusFeature` history, measured toroidal
geometry and visual regression before coverage is promoted to Visual.
