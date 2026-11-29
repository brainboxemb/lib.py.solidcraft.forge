# Face-relative hole with native pattern

> Documentation provenance: the engineering text below is copied verbatim from the last canonical `qualification/cases.py` source before its removal, commit `be40b09e7454a90e87d83768a9e7453c52ba5d76`. Machine verification lives in [`verification/solidcraft.py`](verification/solidcraft.py).

**Legacy group:** `features`

## Goal

Verify one TOP-face source hole cut followed by one native rectangular history pattern.

## Forge API

with Sketch(on=plate, parent=Anchor.TOP): Circle2D(...); source_cut = sketch.extrude(Depth.THROUGH_ALL); plate.rectangular_pattern(source_cut, ...)

## Forge model

A feature-based plate with one face-attached source hole cut and one native rectangular pattern that creates the second hole.

## How Forge builds it in SolidCraft

Forge emits one attached Hole sketch/cut and one native solid.pattern.rectangular history feature. No Forge-side repeat helper or expanded duplicate profiles are used.

## SolidCraft result

One plate with two through holes at the requested Y spacing, one source cut and one native rectangular pattern feature.

## Saved-design test

Change `thickness` from 10 to 20 mm in the saved SolidCraft design. The Hole sketch
must remain attached to the semantic TOP face, the source cut must remain
THROUGH_ALL through the thicker plate, and the native rectangular pattern must
remain healthy. Forge Python is not rerun for this mutation.

## Geometry evidence

> Geometry-rationale provenance: copied verbatim from `qualification/geometry_contracts.py` at commit `be40b09e7454a90e87d83768a9e7453c52ba5d76`.

**Bounds sufficient:** `false`

The holes do not change the outer plate bounds. Volume and 3D hole-wall probes are required.

## Reference notes

- **OpenSCAD** — Comparable geometry normally uses difference() and repeated cylinders. This case instead qualifies one semantic TOP-face source cut plus native SolidCraft pattern history; native solid.hole itself is qualified separately by hole-family.
