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

**Bounds sufficient:** `false`

The 3 mm shell has a 44 x 34 mm inner opening. SolidCraft's default inside Lip
raises a 2 mm band outward from that inner edge: `48 x 38 - 44 x 34 = 328 mm²`.
At 3 mm height the Lip contributes 984 mm³, giving 15,552 mm³ total model
volume and a Z maximum of 23 mm.

Two mesh distance probes pass through the raised front Lip band. In particular,
the probe at Z=22.5 mm is 0.5 mm below the Lip top; without the Lip the nearest
shell surface would remain down at Z=20 mm. This distinguishes real Lip
geometry from command success alone.

## Visual evidence

The owner-local SolidCraft visual adapter renders the same saved design with its
deterministic ISO camera. The approved baseline comes from the adapter render
after native and geometry qualification were already green; expected-shape
projection independently checks the full [-25, -20, 0] to [25, 20, 23] envelope.

Only the explicit `Lip.at(...)` rim-face path is qualified here.
`Lip.attach(...)` remains a separate placement question tracked by #999.

## Backend scope

SolidCraft is qualified here. Mitcad Lip lowering remains outside #963 and must
stay fail-closed until separately demonstrated.
