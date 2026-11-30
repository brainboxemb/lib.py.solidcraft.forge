# Native rest

> Documentation provenance: authored for Forge issue #1000 from the existing typed Rest API and this owner's qualification evidence.

- **Group:** `fundamentals`
- **Saved-design required:** `true`

## Goal

Qualify the already-public typed rectangular Rest feature on a simple support
plate, without replacing it by primitive CSG or a model-local helper.

## Forge API

A 60 x 60 x 3 mm Box acts as the support. The Rest is authored as:

```python
Rest(
    width=10,
    length=20,
    height=4,
    along=(1, 0, 0),
).at(0, 0, 3)
```

The explicit point is the centre of the support's top face. `along=(1, 0, 0)`
makes the 20 mm Rest length run along X.

## How Forge builds it in SolidCraft

Forge normalizes the Rest to `PlasticFeatureIR(RestFeatureIR)`. SolidCraft
lowering emits one native `plastic.rest` command with symbolic width, length
and height plus the fixed along vector.

## Geometry evidence

**Bounds sufficient:** `false`

The 60 x 60 x 3 support contributes 10,800 mm³. The rectangular
20 x 10 x 4 Rest contributes exactly 800 mm³, so the finished body is
11,600 mm³ and reaches Z=7 mm.

Mesh distance probes cross the raised Rest body near its top and long side so
the qualification cannot pass on the support plate alone.

## Visual evidence

The owner-local SolidCraft visual adapter renders the same saved design with its
deterministic ISO camera. The approved baseline comes from the adapter render
after native and geometry qualification were already green; expected-shape
projection independently checks the full [-30, -30, 0] to [30, 30, 7] envelope.

Only the explicit `Rest.at(...)` top-face path is qualified here.
`Rest.attach(...)` remains a separate unqualified placement variant.

## Backend scope

SolidCraft is qualified here. Mitcad Rest lowering remains outside #1000 and
must stay fail-closed until separately demonstrated.
