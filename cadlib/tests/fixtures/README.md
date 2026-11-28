# Semantic-IR contract fixtures

These fixtures are deliberately small compiler contracts, not physical CAD
model owners and not a second model catalogue.

Each fixture contains a normal Python authoring input plus persisted output at
one or more architectural boundaries:

- `model.py`: trusted Forge authoring input; defines `MODEL_NAME` and `MODEL`;
- `model.ir.json`: canonical backend-neutral semantic IR;
- `model.solidcraft.json`: SolidCraft backend document where that output is a
  useful contract;
- `model.mitcad.json`: Mitcad backend document where the same IR is supported.

The initial set is intentionally representative rather than exhaustive:

- `simple_box`: typed primitive + editable parameters; lowered by both backends;
- `circle_negative_extrude`: Sketch/profile/region -> ExtrudeIR; lowered by both
  backends;
- `configured_boolean`: BooleanIR plus named suppressible feature and
  ConfigurationIR; Mitcad is expected to fail closed for the initially
  suppressed named-feature state.

JSON files contain only machine-comparable data. Explanations belong here or in
the corresponding Python test module, not inside golden payloads.
