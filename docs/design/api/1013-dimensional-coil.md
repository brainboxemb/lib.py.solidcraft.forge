# #1013 — bounded dimensional Coil API

Status: proposed for review. Public API/IR/backend implementation is **not**
approved by this document alone.

## Problem

The current SolidCraft 0.50.0 SOLID > CREATE inventory exposes native
`solid.coil`, but Forge has no public Coil authoring object, semantic IR node
or backend lowering.

The native command has a broad surface: alternative dimensional definitions,
several section shapes, section positioning, picked/reference axes,
profile-sketch mode, start/hand/end options and Boolean targets. Mirroring that
whole command would produce a backend-shaped API and would pull profile/path
semantics into a feature that can be useful without them.

The first Forge slice should therefore expose only the smallest
engine-neutral dimensional coil that can be understood, serialized and
qualified independently.

## Proposed public contract

~~~python
Coil(
    *,
    diameter,
    section_size,
    turns,
    pitch,
    axis=Axis.Z,
    origin=(0, 0, 0),
    clockwise=False,
)
~~~

Meaning:

- `diameter` is the helix centre-line diameter;
- `section_size` is the diameter of one circular wire section;
- `turns` is the positive number of revolutions;
- `pitch` is the positive axial advance per revolution;
- `axis` is one principal `Axis.X/Y/Z`;
- `origin` is the helix-axis point at the start phase, expressed as three CAD
  length values;
- `clockwise` selects the fixed helix hand.

`diameter`, `section_size` and `pitch` are positive CAD length
expressions. `turns` is a positive dimensionless value/expression.
`origin` coordinates may retain length Parameters/Expressions.

The initial section is always circular and centred on the helix centre line.
The coil grows in the positive selected axis direction. Start angle remains the
native default and is not public in the first slice.

## Why `origin` instead of Coil anchors

Forge's existing `Shape.at(..., anchor=...)` contract is geometric
anchor-placement. SolidCraft's Coil `base` is different: it is the helix
axis/start datum, not a geometric bounding-box face or centre.

For a swept circular section the exact body bounds depend on helix slope,
section radius and end treatment. Pretending the native base is
`Anchor.BOTTOM` would silently change the meaning of Forge anchors.

The first Coil slice therefore owns one explicit semantic `origin` datum and
does **not** add Coil support to `Shape.at(anchor=...)`.

Generic relative `move()` may be added only if the typed frontend object can
reuse the existing translation contract without weakening this datum meaning.
Absolute Coil anchor placement is a separate future design.

## Deliberately fixed native choices

The first lowering fixes the native options that are not public yet:

- section: circular;
- section position: centre;
- reversed: false;
- end cut: native default axial;
- no profile sketch;
- no picked/reference axis;
- no explicit start angle.

Forge should omit fixed/default native parameters where omission preserves the
same saved-design meaning.

## Dimensional choice

SolidCraft accepts any two of turns/revolutions, height and pitch. The first
Forge API does **not** expose that resolver.

Forge requires `turns` + `pitch`. Axial centre-line advance is therefore
derived from those values. A later proposal may add an alternative
height-driven authoring form if a consumer requires it.

This keeps parameter roles unambiguous in semantic IR.

## Typed flow

The intended first flow is:

~~~text
Coil authoring object
-> CoilIR
-> SolidCraft solid.coil
~~~

`CoilIR` carries only backend-neutral helix meaning:

- diameter;
- section size;
- turns;
- pitch;
- principal axis;
- origin;
- clockwise hand.

It must not contain SolidCraft command ids, picked topology, replay variables,
browser ids or raw JSON option dictionaries.

A backend without a separately qualified Coil contract must fail explicitly.

## Boolean composition

The first qualification owner proves a standalone Coil body.

Ordinary Forge CSG should reuse the established semantic Boolean pipeline only
after direct backend tests prove that Coil can participate without a
Coil-specific public operation/targets API. Do not expose native
`operation`/`targets` arguments on `Coil(...)`.

## Validation

The first public contract should reject:

- non-positive diameter, section size, turns or pitch;
- non-principal axes;
- malformed origin coordinates;
- unsupported section/profile/reference-axis options rather than accepting and
  dropping them.

The implementation should preserve authored Parameters/Expressions instead of
baking numeric dimensions.

## Qualification target

Use one small owner with deterministic values, for example:

~~~python
Coil(
    diameter=40,
    section_size=4,
    turns=2,
    pitch=8,
)
~~~

SolidCraft's current native tests already exercise this dimensional form.

Qualification after explicit approval must prove:

1. public authoring normalizes to typed `CoilIR`;
2. direct backend tests lower semantic IR to one native `solid.coil`;
3. saved SolidCraft history contains a native Coil feature;
4. measured geometry distinguishes the helix/wire from a generic envelope;
5. symbolic dimensions remain editable where the fixture uses them;
6. an owner-local visual baseline is approved before coverage advances.

## Out of scope

- square or triangular wire section;
- section-position control;
- height-driven/two-of-three sizing;
- arbitrary direction vectors;
- picked/reference axes;
- profile-sketch Coil mode;
- start-angle, reversed or end-cut expansion;
- public native operation/targets fields;
- Sweep/Loft/Pipe profile/path design;
- Mitcad support without separate qualification.

## Approval gate

This proposal must be explicitly approved before any public `Coil` symbol,
frontend object, semantic IR node or backend lowering is implemented.

Approval should settle the proposed public spelling and the explicit
`origin` placement datum. If either changes, update this document before
implementation.
