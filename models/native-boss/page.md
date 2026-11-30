# Native boss

> Documentation provenance: authored for Forge issue #957 from the existing typed Boss API and this owner's qualification evidence.

- **Group:** `fundamentals`
- **Saved-design required:** `true`

## Goal

Qualify the already-public typed Boss feature without replacing it by cylinder
CSG or a model-local helper.

## Forge API

`Boss(d=10, h=8, hole_d=3, direction=(0, 0, 1)).at(0, 0, 8)` is added to a
simple 50 x 40 x 8 mm plate.

## How Forge builds it in SolidCraft

Forge normalizes the feature to `PlasticFeatureIR(BossFeatureIR)` and emits
one native `plastic.boss` command against the typed plate body. Diameter,
height and optional bore diameter remain authored feature dimensions.

## Geometry evidence

**Bounds sufficient:** `false`

The plate envelope alone does not prove the boss or its bore. Verification
therefore combines native saved-design evidence with mesh probes through the
boss wall and central bore.

## Visual evidence

The approved ISO regression baseline comes from the current SolidCraft
`solidcraft-visual` adapter after native/geometry qualification proved this
owner. It is captured from this exact Boss owner; no synthetic or borrowed
baseline is used.

## Backend scope

SolidCraft is qualified here. Mitcad Boss lowering remains outside #957 and
must stay fail-closed until separately demonstrated.
