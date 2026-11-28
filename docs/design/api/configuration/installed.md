# Free / Installed feature state

Status: qualified history/configuration contract under #669  
Tracking: #444, #506, #669

Free/Installed is represented by direct suppression of one authored Installed
history feature.

It is not a two-row configuration axis and it does not use a Configuration
Rule or drive mechanism.

## Required history

~~~text
Free Sketch
-> Free Extrude
-> Installed Sketch
-> Installed feature     [suppressed in Free]
~~~

The second Sketch is helper/reference geometry.

The dependent Installed feature is the state-changing step and the only
suppression/configuration target.

Do not suppress the source Sketch independently while its dependent feature is
active.

## Native table

~~~text
Configuration     Suppress: Installed
Normal                    [x]
~~~

Meaning:

~~~text
[x] -> Installed feature suppressed -> Free
[ ] -> Installed feature active     -> Installed
~~~

If another row axis exists, such as Small / Medium / Large, the same suppression
column appears on those rows. Forge does not create Cartesian Free/Installed
rows.

## Forge authoring

The qualified pattern is:

~~~python
body = ...

with Sketch(
    name="InstalledSketch",
    on=body,
    parent=Anchor.TOP,
) as installed_sketch:
    # helper geometry for the later state
    ...

with feature("installed", suppressed=True) as installed:
    body = body - installed_sketch.extrude(Depth.THROUGH_ALL)

body.configure(
    active="Normal",
    columns=(installed,),
    rows={"Normal": (True,)},
)
~~~

The cut above is only the qualification example. The HUB75 clamp still needs
the correct generic Sketch-driven geometry feature.

## Evidence

SolidCraft 0.50 qualification run `46184409085` proves that:

- a second Sketch may be authored after the base Extrude;
- a later feature may depend on that Sketch;
- suppressing the dependent feature cleanly restores the base state;
- re-enabling it restores the later state;
- the dependent feature itself is a valid direct configuration target.

The Forge integration test proves that the existing public
`Sketch(on=...)`, `feature(...)` and `.configure(...)` surfaces already
author this history correctly.

No new configuration abstraction is required.
