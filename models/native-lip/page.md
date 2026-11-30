# Native lip

> Documentation provenance: authored for Forge issue #963 from the existing typed Lip API and this owner's qualification evidence.

- **Group:** `fundamentals`
- **Saved-design required:** `true`

## Goal

Qualify the already-public typed Lip feature on the rim of a real shelled
enclosure, without replacing it by primitive CSG or a model-local helper.

## Forge API

A 50 x 40 x 20 mm Box is shelled to 3 mm with `Faces.TOP` open. The Lip is
authored as:

```python
Lip(width=2, height=3).at(0, -18.5, 20)
```

The selected point is on the horizontal top rim face, not at the centre of the
open cavity. SolidCraft's native `plastic.lip` command requires its face pick
to lie on that rim face.

## How Forge builds it in SolidCraft

Forge normalizes the shell to `ShellIR`, then the Lip to
`PlasticFeatureIR(LipFeatureIR)`. SolidCraft lowering emits the shell first
and then one native `plastic.lip` command. Lip width and height remain
authored length parameters.

## Geometry evidence

The first qualification run deliberately measures the current native result
before final volume/probe expectations are pinned. The final contract must
distinguish the added lip from the underlying shell rather than accepting
command success alone.

## Visual evidence

Owner-local visual evidence is added only after native history and geometry
qualification are green.

## Backend scope

SolidCraft is qualified here. Mitcad Lip lowering remains outside #963 and must
stay fail-closed until separately demonstrated.
