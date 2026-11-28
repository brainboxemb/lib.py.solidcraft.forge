# Single Installed parameter clamp probe

## Question

Can one dimensionless parameter `installed` drive the complete Free/Installed
clamp geometry, with one native Installed checkbox setting only that parameter?

~~~text
installed = 0  -> Free
installed = 1  -> Installed
~~~

## Geometry

The real four-arc clamp profile is parameterized from one state value:

~~~text
bore    = 9.6 mm + installed * 0.4 mm
opening = 90 deg  + installed * 9 deg

inner_r = bore / 2
outer_r = inner_r + 2 mm
mid_r   = (inner_r + outer_r) / 2
~~~

All six defining endpoint/arc-centre coordinates are expressions of those
derived parameters using sin/cos.

No second body, deformation feature, Cut workaround or Sketch rewrite is used
for the state change. SolidCraft simply recomputes the same Sketch + Extrude.

## Native Installed control

The configuration contains one ordinary row storing:

~~~text
installed = 0
~~~

One disabled-by-default native rule named `Installed` does exactly:

~~~text
drive_parameter(installed, 1)
~~~

So the user-visible state control is one checkbox, while every affected
geometric value derives from the one 0/1 parameter.

## Verification

The probe also creates two independent numeric target bodies:

- `FreeTarget`: Ø9.6 / 90 deg;
- `InstalledTarget`: Ø10.0 / 99 deg.

It verifies:

1. rule disabled -> Clamp equals FreeTarget;
2. rule enabled -> Clamp equals InstalledTarget;
3. the saved evidence remains in the Installed state so the persisted Sketch
   coordinates and enabled rule can be inspected directly.

If this passes, the HUB75 Installed state does not need a reprofile/deformation
history feature at all. It is ordinary parametric recomputation driven by one
state parameter.


## Rule application detail

SolidCraft rules are evaluated when the configuration row is applied. The probe
therefore enables the Installed rule and then activates `Normal` again. This
must apply the rule-driven `installed = 1` value and rebuild the parameterized
Sketch/Extrude.


## Qualified result

Run `46187509022` is green after applying the native sequence
`enable Installed -> activate Normal`.

The saved SolidCraft cache evaluates the live `ClampProfile` at the calculated
Installed coordinates exactly. Checked outer endpoint, inner endpoint and
lip-centre coordinates have maximum error `0.0` against the independent
Ø10.0 / 99° target.

This closes the geometry question for the 0/1 parameter model: one parameter
drive is sufficient.
