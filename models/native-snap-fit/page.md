# Native snap fit

> Documentation provenance: authored for Forge issue #1004 from the existing typed SnapFit API and this owner's qualification evidence.

- **Group:** `fundamentals`
- **Saved-design required:** `true`

## Goal

Qualify the already-public typed SnapFit feature on a simple support plate,
without replacing it by primitive CSG or a model-local helper.

## Forge API

A 40 x 40 x 4 mm Box acts as the support. The SnapFit is authored as:

```python
SnapFit(
    length=15,
    thickness=1.5,
    width=6,
    catch_depth=1,
    catch_length=3,
    hook=(1, 0, 0),
).at(0, 0, 4)
```

The explicit point is the centre of the support's top face. With no explicit
feature direction, SolidCraft uses the selected face normal (+Z); the +X hook
therefore points across the vertical cantilever arm.

## How Forge builds it in SolidCraft

Forge normalizes the feature to `PlasticFeatureIR(SnapFitFeatureIR)`.
SolidCraft lowering emits one native `plastic.snap_fit` command with five
symbolic length parameters and the fixed hook vector.

## Geometry evidence

**Bounds sufficient:** `false`

The 40 x 40 x 4 support contributes 6,400 mm³. SolidCraft's native SnapFit
reference formula gives the feature volume as
`1.5 * 15 * 6 + 0.5 * 1 * 3 * 6 = 144 mm³`, so the joined body is
6,544 mm³ and reaches Z=19 mm.

One mesh probe crosses the cantilever near its top. A second probe sits inside
the triangular catch using the in-centre of its 1 x 3 mm side-profile triangle,
so the qualification distinguishes both arm and catch geometry from command
success alone.

## Visual evidence

The owner-local SolidCraft visual adapter renders the same saved design with its
deterministic ISO camera. The approved baseline comes from the adapter render
after native and geometry qualification were already green; expected-shape
projection independently checks the full [-20, -20, 0] to [20, 20, 19] envelope.

Only the explicit `SnapFit.at(...)` top-face path is qualified here.
`SnapFit.attach(...)` remains a separate unqualified placement variant.

## Backend scope

SolidCraft is qualified here. Mitcad SnapFit lowering remains outside #1004
and must stay fail-closed until separately demonstrated.
