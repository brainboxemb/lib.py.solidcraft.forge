# Test ownership matrix

| Boundary / source ownership | Direct tests | Must stop before |
| --- | --- | --- |
| public/frontend OO authoring | `tests/frontend/` | semantic normalization |
| OO authoring -> semantic IR (`scpf.ir.*`, `assembly_ir.py`, scalar IR) | `tests/ir/` | backend/compiler lowering, replay, CAD runtime |
| compiler facade/compatibility orchestration | `tests/compiler/` | backend-owned semantic lowering |
| semantic/persisted IR -> SolidCraft document | `tests/backends/solidcraft/` | replay/native execution |
| semantic/persisted IR -> Mitcad document | `tests/backends/mitcad/` | replay/native execution |
| backend registry/facade | `tests/backends/test_registry.py`, `test_ownership.py` | execution |
| backend document -> replay/binding | `tests/replay/` | geometry/topology claims |
| trusted model source loading and runner orchestration | `tests/runner/` | frontend semantics and backend-owned lowering |
| intentionally horizontal persisted contracts | `tests/contracts/` | real runtime unless the contract explicitly owns it |
| package/static ownership and coding-style guards | `tests/package/` | runtime behavior |
| sketch/configuration/named-feature composition crossing owners | focused domain tests + `integration/` | physical runtime proof |
| assembly/model-object presentation | `integration/assembly/`, `integration/model_objects/` | physical runtime proof |
| CLI/metadata/release/version | `tests/package/` | repository/release CI |
| geometry/topology/native persistence/visual behavior | `models/<id>/` | n/a |

## Boundary rules

`tests/ir/` is the hard authoring -> IR seam. It may inspect semantic nodes,
parameter dependencies, feature/occurrence references and serialization-neutral
identity. It must not import `scpf.backends`, `scpf.compiler`,
`scpf.headless`, `scpf.replay` or the SolidCraft assembly facade.

Backend lowering tests consume IR. Replay tests consume backend documents and
scripted backend responses. A replay fake may validate late binding by returning
arbitrary backend-assigned names/ids, but it never computes geometry or
topology. Replay tests must not import frontend/IR/compiler lowering to
manufacture their input. SolidCraft binding state is owned by replay; Mitcad
keeps its backend-specific binding syntax while proving the same identity
invariant.

`tests/runner/` owns trusted source-root selection, local import isolation and the
thin `run_script()` orchestration facade. It may use public authoring objects to
exercise execution wiring, but reusable-model reflection/factory semantics are
owned by `tests/frontend/` and backend lowering remains under `tests/backends/`.

`integration/` is only for assertions whose useful contract genuinely crosses
source ownership boundaries. Physical CAD/runtime verification remains with the
model owner.

The former `tests/contracts/compatibility/` migration shadow is retired.
Historical whole-path comparisons must not be reintroduced. Retained
compatibility behavior belongs to a named source owner, or to a small explicit
horizontal contract in `tests/contracts/` when no single source layer can own
the invariant yet.

`tests/backends/` is a hard persisted/constructed-IR -> backend-document seam.
Its ownership guard rejects public authoring imports, frontend normalizers,
runner/assembly facades and compiler-generated test input.


## Test status vocabulary

Test status follows the source map in `docs/python-code-map.md`:

- **canonical** — direct test owner for the current architecture; new tests
  belong here when this is the narrowest owner.
- **boundary** — intentionally horizontal contract/integration test; add only
  when one source owner cannot prove the invariant.
- **legacy guard** — test exists because retained legacy implementation still
  exists. Do not add new product semantics here; remove the test with the
  legacy path once equivalent canonical coverage exists.
- **experimental** — valid Mitcad/backend-subset evidence; fail closed outside
  qualified coverage.
- **tooling** — package, runner or replay mechanics rather than CAD geometry.

A test for a compatibility facade is not automatically legacy. For example,
frontend ownership tests that prove `core.py` and `model_objects.py` remain
thin are canonical architecture guards.

## Current Python test inventory

This inventory is deliberately exhaustive at module level. If a Python test is
added, moved or retired, update the matching row/group here in the same change.

### Frontend — canonical

These tests own public/typed authoring behavior before semantic normalization:

- `frontend/test_configuration_objects.py`
- `frontend/test_feature_profile_sketch_objects.py`
- `frontend/test_model_object_ownership.py`
- `frontend/test_ownership.py`
- `frontend/test_primitives.py`
- `frontend/test_shape_objects.py`
- `frontend/test_sheet_metal.py`
- `frontend/test_sketch_constraints.py`

`frontend/test_ownership.py` and
`frontend/test_model_object_ownership.py` are especially important while
compatibility facades remain: they prove implementation ownership stays under
`frontend/` instead of leaking back into old import modules.

### Semantic IR — canonical

These tests may create normal OO authoring values, but stop at semantic IR:

- `ir/test_assembly.py`
- `ir/test_body.py`
- `ir/test_boolean.py`
- `ir/test_configuration.py`
- `ir/test_design_serialization.py`
- `ir/test_extrude.py`
- `ir/test_features.py`
- `ir/test_modifiers.py`
- `ir/test_normalization.py`
- `ir/test_ownership.py`
- `ir/test_presentation.py`
- `ir/test_primitives.py`
- `ir/test_revolve.py`
- `ir/test_scalars.py`
- `ir/test_sheet_metal.py`
- `ir/test_sketch.py`
- `ir/test_sketch_constraint_persistence.py`
- `ir/test_sketch_constraints.py`
- `ir/test_sketch_entities.py`
- `ir/test_typed_frontend_boundary.py`

Support:
- `ir/_support.py`
- `ir/__init__.py`

These are the preferred tests when changing frontend -> semantic meaning.
Do not compile to a backend merely to assert IR content.

### SolidCraft backend — canonical

These tests begin with constructed/deserialized semantic IR and stop at
SolidCraft documents/logical handles:

- `backends/solidcraft/test_assembly.py`
- `backends/solidcraft/test_features.py`
- `backends/solidcraft/test_lowering.py`
- `backends/solidcraft/test_operations.py`
- `backends/solidcraft/test_presentation.py`
- `backends/solidcraft/test_primitives.py`
- `backends/solidcraft/test_revolve.py`
- `backends/solidcraft/test_sheet_metal.py`
- `backends/solidcraft/test_sketch.py`
- `backends/solidcraft/test_sketch_constraints.py`

These are canonical backend tests, not runtime/native geometry tests.

### Mitcad backend — experimental

These test the qualified semantic-IR subset only:

- `backends/mitcad/test_configuration.py`
- `backends/mitcad/test_lowering.py`
- `backends/mitcad/test_operations.py`
- `backends/mitcad/test_sketch.py`

Unsupported semantic families should remain explicit fail-closed assertions
until real Mitcad qualification extends the backend.

### Backend architecture guards — canonical

- `backends/test_registry.py` — backend registration/facade contract.
- `backends/test_ownership.py` — enforces the hard IR -> backend-document
  seam and forbids authoring/compiler leakage into backend tests.
- `backends/_support.py` — backend-test IR fixture support.
- package `__init__.py` files carry no product behavior.

### Compiler facade and legacy guards

| Test | Status | Purpose / retirement condition |
| --- | --- | --- |
| `compiler/test_pipeline_ownership.py` | canonical architecture guard | Proves the normal product path remains semantic and compiler facades do not regain domain ownership. |
| `compiler/test_semantic_dispatch.py` | canonical | Proves already-normalized semantic designs dispatch through the backend boundary. |
| `compiler/legacy_features/test_ownership.py` | **legacy guard** | Proves legacy ordered-feature lowering remains isolated. Remove with `compiler/legacy_features/**`, not before. |
| `compiler/legacy_features/__init__.py` | support | Package marker only. |
| `compiler/__init__.py` | support | Package marker only. |

Do not add new CAD feature acceptance to
`compiler/legacy_features/test_ownership.py`. A new feature belongs in
frontend/IR/backend tests.

### Horizontal contracts — boundary

These deliberately cross one or more internal owners:

- `contracts/test_authoring_to_ir.py`
- `contracts/test_backend_lowering.py`
- `contracts/test_ir_serialization.py`
- `contracts/test_region_membership_backend_boundary.py`
- `contracts/test_replay_contract.py`
- `contracts/test_semantic_design_persistence.py`
- `contracts/test_semantic_portability_inventory.py`

Support:
- `contracts/_support.py`
- `contracts/__init__.py`

`contracts/test_semantic_portability_inventory.py` is the permanent product
migration gate: it executes every current physical SCPF model source through
the normal trusted source loader and semantic normalization before any backend
can hide a fallback. Its explicit legacy baseline may only shrink while #776
is active; after migration it becomes a zero-legacy regression gate.

One retained special case:

- `contracts/test_legacy_taper.py` — **legacy guard**. It protects a
  historical taper compatibility contract. Do not grow this into a general
  feature test. Retire it when the real motivating taper behavior is wholly
  owned by typed frontend/IR/backend tests and physical owner qualification.

The former `contracts/compatibility/` migration-shadow directory is retired
and must not be recreated.

### Integration — boundary, not runtime qualification

Assembly integration:
- `integration/assembly/test_revolute_joints.py`

Model-object/presentation integration:
- `integration/model_objects/test_drawings.py`
- `integration/model_objects/test_exploded_views.py`
- `integration/model_objects/test_typed_bounds.py`

Sketch integration:
- `integration/sketch/test_extrusion.py`
- `integration/sketch/test_move_points.py`
- `integration/sketch/test_open_chain.py`
- `integration/sketch/test_patterns.py`
- `integration/sketch/test_profiles.py`

Other cross-owner integration:
- `integration/test_configurations.py`
- `integration/test_core_semantics.py`
- `integration/test_geometry_contracts.py`
- `integration/test_named_features.py`
- `integration/test_test_layout.py`
- `integration/test_unified_semantic_pipeline.py`
- `integration/geometry_contracts.py`

These are valid only when the assertion genuinely spans owners. Do not move
single-domain unit coverage here for convenience.

### Replay — canonical tooling boundary

- `replay/test_bindings.py`
- `replay/test_identity_binding.py`
- `replay/test_live_binding.py`
- `replay/test_mitcad.py`
- `replay/test_ownership.py`
- `replay/test_solidcraft.py`

Support:
- `replay/_support.py`
- `replay/__init__.py`

These prove document -> binding/execution mechanics, never geometry.

### Runner/source loading — canonical tooling

- `runner/test_ownership.py`
- `runner/test_source_loader.py`
- `runner/__init__.py`

Runner tests own trusted source/root/import/orchestration behavior. They must
not become a second frontend or backend test suite.

### Package/release/API knowledge — canonical tooling

- `package/test_agent_knowledge.py` — packaged Forge-owned skill/topics/API
  knowledge stays release-matched to the public implementation.
- `package/test_cli.py` — CLI behavior.
- `package/test_model_metadata.py` — canonical model metadata validation.
- `package/test_release_validator.py` — Forge release metadata contract.
- `package/test_version.py` — distribution/SolidCraft version behavior.
- `package/__init__.py` — package marker.

### Contract fixtures — test data, not a second implementation

Python fixture sources:

- `fixtures/circle_negative_extrude/model.py`
- `fixtures/configured_boolean/model.py`
- `fixtures/simple_box/model.py`

These are substantial controlled inputs for horizontal contracts. They are not
example models, physical qualification owners or places to add product-specific
test logic.

## Legacy-test retirement rules

A legacy guard may be deleted only when all of the following are true:

1. the source legacy path it protects is no longer reachable by a real
   supported consumer;
2. equivalent current semantics have direct frontend/IR/backend ownership;
3. any native/geometry/persistence behavior is covered by the appropriate
   physical model owner;
4. removal does not weaken an import/facade compatibility promise still
   intentionally supported.

Conversely, do not keep a legacy implementation merely because a legacy test
exists. The test follows the source compatibility requirement, not the other
way around.
