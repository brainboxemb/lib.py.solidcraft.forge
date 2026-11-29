# Free / Installed parameter state

Status: qualified consumer direction under #669  
Tracking: #315, #444, #506, #669

HUB75 Free / Installed is a parameter-driven state of one parametric clamp.

It is not a second body, a deformation history feature, a Free/Installed row
axis, or a feature-suppression workaround.

## Geometry model

One dimensionless parameter owns the state:

~~~text
installed = 0  -> Free
installed = 1  -> Installed
~~~

The real clamp geometry derives from it:

~~~text
bore    = 9.6 mm + installed * 0.4 mm
opening = 90 deg  + installed * 9 deg

inner_r = bore / 2
outer_r = inner_r + 2 mm
mid_r   = (inner_r + outer_r) / 2
~~~

The four-arc Sketch uses the derived endpoint and lip-centre expressions
directly. The same Sketch and Extrude therefore recompute between both physical
states.

## Configuration presentation

The ordinary row stores the base value:

~~~text
Configuration     installed
Normal            0
~~~

An independent checkbox named `Installed` drives that same Parameter to 1:

~~~text
Installed [ ]  -> active row value 0 -> Free
Installed [x]  -> drive value 1      -> Installed
~~~

The public Forge authoring is:

~~~python
model.configure(
    active="Normal",
    columns=(installed,),
    rows={
        "Normal": (0,),
    },
    drives={
        "Installed": (installed, 1),
    },
)
~~~

The drive target must already be a Parameter column. Turning the checkbox off
therefore has an unambiguous base value to restore from the active row.

## Native lowering

SolidCraft 0.50 lowers one public drive to one disabled-by-default native
Configuration Rule:

~~~text
name      = Installed
condition = always
effect    = drive_parameter(installed, 1)
~~~

This native vocabulary is backend transport. Forge model code does not author
`ConfigRule`, `Always` or `DriveParameter` objects.

## Evidence

Probe `configuration-installed-parameterized-clamp` uses the real four-arc
clamp profile.

With the drive disabled the live Clamp matches the independent Ø9.6 / 90°
target.

After enabling the drive and reapplying the `Normal` row, SolidCraft evaluates
the same `ClampProfile` at the independent Ø10.0 / 99° target coordinates.
The checked outer endpoint, inner endpoint and lip-centre coordinates have
maximum error `0.0`.

Qualification run: `46187509022`.

Therefore the clamp does not require:

- a second Installed Sketch;
- a reprofile/deformation feature;
- body scaling;
- an oversized bore cut;
- Free/Installed Cartesian rows.

## Boundary

The first public drive slice is deliberately small:

- one named independent checkbox;
- one existing Parameter target;
- one finite numeric or expression value;
- disabled by default;
- target Parameter must also be a configuration column;
- SolidCraft is the qualified backend; other backends fail closed until they
  qualify equivalent semantics.
