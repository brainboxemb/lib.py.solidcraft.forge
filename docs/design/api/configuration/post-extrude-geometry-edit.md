# Later-state authoring and suppression

Status: Qualified history contract; clamp geometry feature still open  
Tracking: #669  
Motivating consumer: brainboxemb/2026-011-02.cad.solidcraft#281

## Correct history model

The HUB75 consumer does not edit the original Free Sketch as its Installed
state history.

The correct sequence is:

~~~text
Free Sketch
-> Free Extrude
-> Installed Sketch
-> one Installed feature driven by Installed Sketch
~~~

The Installed Sketch is helper/reference geometry. The dependent Installed
feature is the real state-changing CAD history operation and is the direct
suppression/configuration target.

Suppressing the helper Sketch itself while leaving its dependent feature active
is invalid dependency history and is not the consumer contract.

## Qualification

### Second Sketch + dependent feature

The native SolidCraft 0.50 probe
`configuration-second-sketch-suppression` proves:

~~~text
BaseProfile Sketch
-> BaseExtrude
-> InstalledSketch
-> InstalledCut
~~~

`InstalledCut` can be suppressed and restored while `InstalledSketch`
remains in history.

The same real Installed feature can be stored as the only direct configuration
suppression column in one ordinary row.

Qualification run: `46184409085`.

The Forge integration test proves the same authoring through the public API:

~~~python
body = ...

with Sketch(
    name="InstalledSketch",
    on=body,
    parent=Anchor.TOP,
) as installed_sketch:
    ...

with feature("installed", suppressed=True) as installed:
    body = body - installed_sketch.extrude(Depth.THROUGH_ALL)

body.configure(
    active="Normal",
    columns=(installed,),
    rows={"Normal": (True,)},
)
~~~

The Sketch is not a second configuration target. Only the dependent feature is.

### Compound position feature

The independent position case remains qualified:

~~~text
base body
-> one solid.move containing translation + rotation
-> suppress the complete feature
~~~

Forge exposes that through `Shape.transform(...)`.

This proves that several positional changes may belong to one normal
suppressible CAD history feature.

### Clamp point geometry

`Sketch.move_points(...)` remains a valid geometry-edit capability and the
HUB75 four-arc probe proves the six calculated point moves from the 9.6 mm
profile to the independent 10.0 mm target.

That proof is useful for the target geometry, but it is no longer the proposed
Installed history model.

## Configuration

No configuration API change is required.

~~~text
Configuration     Suppress: Installed
Normal                    [x]
~~~

The checkbox is the suppression state of the real dependent Installed feature.

There is no:

- Free / Installed row pair;
- Configuration Rule;
- drive mechanism;
- Sketch suppression column;
- feature group.

## Remaining clamp-specific geometry question

The history and configuration contract are now closed.

The remaining HUB75 question is purely geometric:

> Which one normal CAD history feature takes the later Installed Sketch and
> changes the already-extruded Free clamp into that target profile?

SolidCraft 0.50 already supports many Sketch-driven features such as Extrude,
Revolve, Loft, Sweep and Split Face, but none of the currently exposed commands
is a generic "replace this constant-section body's cross-section with this later
Sketch" operation.

The clamp target is not a pure cut and not a pure join: going from the Free
profile to the Installed profile both removes and adds material in different
regions. Therefore a synthetic cut or join is not an acceptable substitute.

If a backend capability is needed, it should be a generic profile/body edit
driven by Sketch 2, not a clamp-specific flex abstraction.

## API consequence

Forge does not need another state/configuration abstraction.

The existing public concepts are sufficient:

~~~text
Sketch(...)
feature(name, suppressed=...)
Shape.transform(...)
model.configure(...)
~~~

Any additional API belongs to the generic geometry feature required to apply
the second Sketch to an existing body.
