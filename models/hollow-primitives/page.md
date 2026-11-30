# Hollow Primitives

## Goal

Provide readable straight round, rectangular and true elliptical hollow-section
constructors without introducing a second geometry engine or a parallel Forge
IR family.

## Forge API

- `Tube(d=..., wall=..., h=..., axis=..., anchor=...)`
- `RectTube(width, depth, wall, h, anchor=...)`
- `OvalTube(width, depth, wall, h, anchor=...)`

`Tube` interprets `d` as the outer diameter. `RectTube` uses outer
`width` along X, outer `depth` along Y and `h` along Z. `OvalTube`
uses a true ellipse: `width` is the major X-axis outside size and `depth`
the minor Y-axis outside size, with `width >= depth`. Its constant-distance
wall must remain below the ellipse minimum radius of curvature
`depth² / (2 × width)`.

## Forge model

The round, rectangular and oval sections are separate reusable component
occurrences. This keeps the qualification focused on the hollow constructors
instead of adding an unrelated Boolean capability between already-shelled
bodies.

## How Forge builds it in SolidCraft

No `TubeIR`, `RectTubeIR`, `OvalTubeIR` or custom backend primitive
exists.

- `Tube` authors a typed Cylinder and opens both axial end faces with
  `Shape.shell()`.
- `RectTube` authors a sharp Box and opens TOP and BOTTOM with
  `Shape.shell()`.
- `OvalTube` authors `Ellipse2D`, lowers it to native `sketch.ellipse`,
  extrudes the closed ellipse and opens BOTTOM/TOP through the same Shell path.
- Existing normalization uses `EllipseProfileIR`, `ExtrudeIR` and
  `ShellIR`; no Oval-specific semantic/backend node is required.

The path-based native `solid.pipe` command is deliberately not used for these
straight stock constructors.

## SolidCraft result

Three valid native bodies are expected: a Ø30 × 50 mm round tube with 3 mm
wall, a 40 × 20 × 50 mm rectangular hollow section with 2 mm wall and a
50 × 30 × 50 mm true elliptical hollow section with 3 mm wall. All retain an
editable native Shell feature; the oval also retains its native Ellipse Sketch
and Extrude history.

## Geometry evidence

The three occurrences are separated in X, so their outer envelopes independently
prove the requested outer dimensions. Runtime verification also fails closed on
native feature errors; the command contract separately requires three
`solid.shell` operations plus the OvalTube `sketch.ellipse` and Extrude.

## Limits

`RectTube` has sharp outer Box geometry and no corner-radius option.
`OvalTube` means a true ellipse, not a racetrack/stadium profile. Its public
major axis stays along X; use a rotated explicit Sketch when a differently
oriented generic ellipse is required.
