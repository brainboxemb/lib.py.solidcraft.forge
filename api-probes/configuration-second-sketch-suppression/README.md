# Second-Sketch suppression verification

## Intended use case

This probe tests the history shape requested by the CAD consumer:

~~~text
Base Sketch
-> Base Extrude
-> Installed Sketch
-> Installed feature that depends on Installed Sketch
~~~

The Installed Sketch is authored after the physical base body exists.

The probe then suppresses and re-enables the Installed Sketch itself.

## Diagnostic geometry

The geometry is deliberately simple so the history behavior is unambiguous:

1. BaseProfile is a 30 x 20 mm rectangle.
2. BaseExtrude creates a 30 x 20 x 10 mm body.
3. InstalledSketch is created afterwards on XY and contains a Ø8 mm circle.
4. InstalledCut uses InstalledSketch to cut through the base body.

The cut is not a clamp solution. It only proves whether a later Sketch can be
the suppression target and whether its dependent feature follows that state.

## Questions

1. Can SolidCraft suppress InstalledSketch directly?
2. When InstalledSketch is suppressed, does the dependent InstalledCut also
   disappear/rebuild cleanly?
3. Can the Sketch itself be used as a configuration suppression column?
4. When the Sketch is enabled again, does the dependent InstalledCut return?

The answer determines whether the HUB75 design can use a second Installed
Sketch as the state feature, rather than editing the original Free Sketch.
