# Second-Sketch dependent-feature suppression verification

## Intended use case

This probe tests the CAD history pattern requested by the consumer:

~~~text
Base Sketch
-> Base Extrude
-> Installed Sketch
-> Installed feature that depends on Installed Sketch
~~~

The second Sketch is authored after the physical base body exists.

The **dependent Installed feature** is the state-changing step and is the direct
suppression/configuration target. The helper Sketch remains in history.

## Diagnostic geometry

1. BaseProfile is a 30 x 20 mm rectangle.
2. BaseExtrude creates a 30 x 20 x 10 mm body.
3. InstalledSketch is created afterwards on XY and contains a Ø8 mm circle.
4. InstalledCut uses InstalledSketch to cut through the base body.

The cut is not proposed clamp geometry. It exists only to verify the history
contract.

## Required behavior

~~~text
InstalledCut suppressed
    -> base body / Free state

InstalledCut active
    -> body rebuilt from InstalledSketch / Installed state
~~~

The probe suppresses and re-enables InstalledCut, then stores exactly that real
feature as one direct configuration suppression column.

Sketch 2 is intentionally **not** suppressed independently. Removing a source
Sketch while keeping its dependent feature active is an invalid dependency
state and is not the consumer requirement.

## What success proves

A green probe proves:

- a new Sketch may be authored after the base Extrude;
- a later feature can depend on that Sketch;
- that one later feature can be suppressed and restored cleanly;
- one ordinary configuration suppression checkbox can control the resulting
  state while the helper Sketch remains available.


## Result

Qualified on SolidCraft 0.50.0 in run `46184409085`.

The complete later-Sketch sequence replays successfully when the dependent
`InstalledCut` is the suppression target:

~~~text
BaseProfile
-> BaseExtrude
-> InstalledSketch
-> InstalledCut
~~~

`InstalledCut` can be suppressed, enabled and suppressed again without
removing `InstalledSketch`. The same feature is accepted as the one direct
configuration suppression column.

A prior diagnostic attempt that suppressed `InstalledSketch` itself failed
because `InstalledCut` then had no source Sketch. That is expected dependency
behavior and confirms that the dependent feature, not its helper Sketch, is the
state feature.
