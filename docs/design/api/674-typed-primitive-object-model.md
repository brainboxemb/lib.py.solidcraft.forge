# #674 — typed primitive frontend object model

Status: implemented and superseded by the #925/#928 frontend simplification.

The original migration deliberately retained a tagged compatibility snapshot.
That transitional boundary is now retired: concrete typed objects are the only
active frontend representation.

## Problem

The public primitive spelling is concise, but the implementation historically
encoded Box, Sphere, Cylinder and Cone as generic `Shape(kind, data)` values.
Primitive meaning was then decoded repeatedly from string tags and positional
tuples by alignment, placement, semantic normalization and legacy compilation.

That representation was a migration compatibility format, not a maintainable
authoring object model. The later #925/#928 cleanup removed it after the
semantic pipeline no longer depended on legacy lowering.

## Contract

The public authoring calls remain unchanged:

~~~python
Box(80, 50, 12, anchor=Anchor.BOTTOM)
Cylinder(d=8, h=20, axis=Axis.X)
~~~

Those constructors now return typed `Primitive` Shape subclasses. Each
primitive owns named semantic state such as dimensions, axis and anchor plus
the primitive-specific geometry needed for anchor/center placement.

`Shape` continues to own generic composition and feature operations.

## Current boundary

`Shape` is now the common immutable fluent authoring base only. Concrete
subclasses such as `BoxPrimitive`, `CylinderPrimitive`, Boolean/placement
objects and Sketch-derived objects own named semantic state directly.

There is no `Shape.kind/data` compatibility snapshot, no separate
`TypedShape` layer and no raw `Shape("box", ...)` semantic-normalizer path.
Direct `Shape()` construction fails because callers must use a concrete typed
Forge constructor.

## Dependency boundary

Frontend primitive objects remain backend-neutral. They may answer semantic
geometry questions such as center, base or corner for an anchor, but they do not
emit SolidCraft/Mitcad commands and do not import backend modules.

The intended flow stays:

~~~text
typed authoring objects
-> semantic IR normalization
-> backend lowering
~~~

## Completion

The migration is complete when typed primitive ownership,
alignment/placement and semantic IR normalization remain green without a
second tagged representation or legacy compiler dependency.
