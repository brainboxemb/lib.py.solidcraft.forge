# Frontend tests

Own `scpf.frontend` authoring-object behavior before semantic normalization.
The frontend is an object model, not a backend command model.

Current Shape ownership is intentionally split by meaning:

```text
frontend/
  shape.py          Shape base + feature scope
  primitives.py     BoxPrimitive / CylinderPrimitive / ConePrimitive / SpherePrimitive
  placement.py      translation / absolute placement / anchored feature placement
  operations.py     Boolean / rigid transform / tapered-box history
  modifiers.py      fillet / chamfer / shell
  patterns.py       rectangular / circular feature patterns
  sheet_metal.py    fold / flange / hem / perforation history
  presentation.py   material / appearance assignment
  history.py        exported feature identity
  profiles.py       typed 2D profile authoring
  features.py       typed Hole and plastic-feature families
  sketch.py         Sketch scope, chains, sketch operations and 3D consumers
  model_components.py reusable definitions, occurrence placement/attachment and ModelInstance
  drawings.py       drawing views / notes / revisions / dimensions / drawing state
  model_assembly.py Assembly anchors, exploded presentation and Assembly authoring
  selectors.py      anchors / faces / edges / axes
  scalars.py        parameters / expressions
```

Typed frontend objects expose immutable named state directly on concrete
`Shape` subclasses. `Shape` is the common fluent base, not a generic tagged
node: there is no `TypedShape` layer and no parallel `kind/data` payload.
New frontend behavior must add meaning to a concrete typed owner rather than
reintroducing raw `Shape("kind", tuple)` construction.

Tests here stop before semantic normalization except where one focused assertion
proves that a typed authoring object is consumable by the IR boundary. Complete
OO -> IR semantics belong in `../ir/`.

Shared behavior may use a type/subTest matrix; type-specific semantics remain
focused tests. Backend command assertions do not belong here.


The historical `scpf.explicit_sketch` module is a compatibility facade only.
The canonical Sketch implementation is `scpf.frontend.sketch.Sketch`; public
`scpf.Sketch` and the old module path resolve to that exact class.


The historical `scpf.model_objects` module is now a compatibility facade only.
Reusable-model implementation ownership stays in the three frontend modules
above; new classes/helpers must not be added back to the facade.
