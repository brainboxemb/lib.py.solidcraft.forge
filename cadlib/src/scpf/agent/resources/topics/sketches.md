# Sketches and profiles

Use `Sketch` when the design has explicit 2D profile intent.

A standalone Sketch is authored on a principal plane such as XY/XZ/YZ.
Supported operations may also attach a Sketch to an existing Shape/face so the
native history follows that face.

Profiles include rectangles, rounded rectangles, circles, polygons and the
qualified slot families. Use exact API lookup for the relevant constructor.

Consume a Sketch with operations such as `extrude()` rather than rebuilding
the same intent as unrelated 3D primitives. Profile selection, extrusion
direction, symmetry and THROUGH_ALL behavior are explicit contracts; retrieve
the exact method entry before assuming defaults.

When a Sketch is face-relative and the design claims associativity, qualify a
saved-design parent dimension change and require the Sketch/feature history to
remain healthy without rerunning Python.
