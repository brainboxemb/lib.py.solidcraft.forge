---
name: forge-modeling
description: Author or edit maintainable Python Forge CAD using the installed SCPF release.
---

# Forge modeling

Forge source is maintained Python. Generated backend commands and native CAD
documents are evidence/output, not the source of truth.

## Start small

Before writing geometry:

1. identify the writable model owner/workbench;
2. state the intended parameters, coordinate origin and expected result;
3. read only the focused topic needed for unfamiliar semantics;
4. use exact API lookup before guessing an unfamiliar signature or method.

Do **not** load the entire API or every topic by default.

## Maintained source contract

A normal model source:

- imports public names from `scpf`;
- defines one model class;
- keeps editable dimensions as lower-case numeric class fields;
- returns the final Shape/occurrence/Assembly from `build()`;
- instantiates the root model once.

Neutral source-contract example:

```python
from scpf import Anchor, Box


class Block:
    length = 40.0
    width = 30.0
    height = 10.0

    def build(self):
        return Box(
            self.length,
            self.width,
            self.height,
            anchor=Anchor.BOTTOM,
        )


Block()
```

This example teaches the file shape only. It is not a recipe for a user's
geometry.

## Progressive knowledge

Use one topic when needed:

- `topics/model-source.md` — source and root-model contract
- `topics/parameters.md` — editable and symbolic dimensions
- `topics/geometry.md` — primitives, coordinates, placement and CSG
- `topics/sketches.md` — profiles, planes and extrusion
- `topics/features.md` — native feature history and patterns
- `topics/assemblies.md` — components, occurrences and attachments
- `topics/configurations.md` — configuration state and drives
- `topics/sheet-metal.md` — sheet-native history
- `topics/drawings.md` — engineering drawings

Use exact API lookup for a specific symbol/member such as `Shape.fillet`,
`Occurrence.attach` or `Assembly.with_anchor`. The lookup is release-matched
and its signature comes from the installed implementation.

## Modeling rules

- Preserve symbolic relationships instead of evaluating them into Python
  constants merely to make a feature compile.
- Use semantic Forge objects rather than backend ids or command dictionaries.
- Prefer native associative relationships when the public API exposes them.
- Unsupported semantics should fail explicitly; do not approximate a different
  design intent.
- Keep reusable component policy separate from application/assembly policy.
- Correct the maintained Python source rather than leaving accidental GUI-only
  edits as the design.

## Verification

A successful compile is not sufficient evidence for geometry or associativity.

Use the available CAD runtime/verification path to check the contract that
matters: dimensions, parameters, body structure, native history, saved-design
mutation and/or visual evidence. When the requirement claims native persistence,
verify it after editing the saved design without rerunning Forge Python.

If converting an existing native SolidCraft design, use the conversion/control
workflow supplied by the host rather than treating this modeling skill as a
native-file parser.
