# Geometry and placement

Forge's public geometry language describes CAD intent; the backend owns the
final B-rep.

Common primitives include `Box`, `Cylinder`, `Cone`, `Sphere` and `Torus`.
Their exact current signatures come from API lookup.

Coordinate intent should be explicit. Use `Anchor` for primitive/component
datums and assembly attachment semantics. Use `Faces` for cardinal
within-component face selection on supported feature operations.

Shapes can be placed and composed through the reviewed public Shape methods and
operators. Boolean composition represents ordered CAD history; do not replace a
semantic feature with a mesh/coordinate workaround merely because it looks
similar.

Use `Placement` for occurrence pose. For mechanical relationships between
components, prefer `Occurrence.attach` over calculating one global XYZ pose.

Before using an unfamiliar Shape method, retrieve its exact API entry rather
than inferring operand/order semantics from another CAD library.
