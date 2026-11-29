# Forge Python code map

This document is the maintenance map for Python below `cadlib/src/scpf/`.
It answers three questions:

1. which module owns a concern now;
2. whether new behavior belongs there;
3. whether the module is canonical, a deliberate compatibility surface, or
   retained legacy that should shrink over time.

It complements `architecture.md`. Architecture defines boundaries; this file
maps the concrete Python tree onto those boundaries.

## Status vocabulary

| Status | Meaning | New product behavior? |
| --- | --- | --- |
| **canonical** | Current implementation owner for this concern. | Yes, when the concern belongs here. |
| **facade** | Deliberately thin stable/public or internal compatibility import/dispatch surface. It may remain indefinitely. | Normally no implementation logic; route to the canonical owner. |
| **transitional** | Still required by the product, but contains compatibility/lowering work that should reduce when the semantic path can own it completely. | Only fixes needed to preserve the existing boundary; do not expand it casually. |
| **legacy** | Historical lowering/compatibility implementation retained for a bounded case. | No new CAD semantics. Prefer the frontend/IR/backend path. |
| **experimental** | Valid implementation owner for an intentionally incomplete backend/feature lane. | Yes, but fail closed outside qualified slices. |
| **tooling** | Execution, package, metadata or transport support rather than CAD authoring semantics. | Yes, for that tooling contract. |

A compatibility **facade is not automatically technical debt**. For example
`core.py` and `model_objects.py` deliberately preserve import compatibility
while implementation ownership lives under `frontend/`. Removing those files
is not a goal by itself.

By contrast, modules explicitly marked **legacy** are not destinations for new
CAD features. They exist until the remaining callers have equivalent semantic
IR/backend coverage.

## Public/package entrypoints

| Module | Status | Current ownership |
| --- | --- | --- |
| `__init__.py` | facade | Public `scpf` export surface. Keep imports stable; implementation belongs to domain owners. |
| `__main__.py` | tooling | CLI parsing, check/compile/replay/connect entrypoints and compact error reporting. |
| `cadmath.py` | facade | Public symbolic CAD-math namespace over frontend scalar semantics. |
| `version.py` | tooling | SCPF distribution identity and the single tested SolidCraft version contract. |
| `model_metadata.py` | tooling | Canonical validation of human-facing `model.yml` metadata shared with consumers. |

## Agent knowledge

| Module | Status | Current ownership |
| --- | --- | --- |
| `agent/__init__.py` | facade | Stable tooling exports for release-matched Forge authoring knowledge. |
| `agent/knowledge.py` | canonical | Forge-owned skill/topic discovery, reviewed API registry, exact installed signatures and conceptual owner mapping. |
| `agent/resources/**` | canonical data | Packaged `forge-modeling` skill, focused topics and reviewed machine-readable API metadata. |

The agent package is part of the Forge release contract. MCP/other consumers
may expose it, but must not maintain a parallel Forge skill or signature
catalog.

## Frontend authoring layer

All modules below `frontend/` are **canonical**. New public authoring behavior
belongs in the matching domain owner, not in `core.py`, compiler legacy code,
or a backend.

| Module | Owns |
| --- | --- |
| `frontend/__init__.py` | Internal frontend package boundary. |
| `frontend/scalars.py` | Parameters, expressions, symbolic arithmetic and scalar dependency tracking. |
| `frontend/selectors.py` | Anchors, faces, edges, axes, directions, topology selectors and bound-relative selectors. |
| `frontend/shape.py` | Common `Shape` / typed-shape facade, feature scopes and shared history helpers. |
| `frontend/primitives.py` | Box, Cylinder, Cone and Sphere typed authoring objects. |
| `frontend/placement.py` | Translation, absolute/anchored placement and placement authoring objects. |
| `frontend/operations.py` | Boolean composition, transforms and general body operations. |
| `frontend/modifiers.py` | Fillet, Chamfer and Shell authoring. |
| `frontend/patterns.py` | Rectangular/circular feature pattern authoring. |
| `frontend/sheet_metal.py` | Typed sheet creation/continuation authoring. |
| `frontend/presentation.py` | Material/appearance assignment authoring. |
| `frontend/history.py` | Authored/exported feature identity. |
| `frontend/profiles.py` | Typed 2D profile constructors. |
| `frontend/features.py` | Hole and plastic-feature authoring objects. |
| `frontend/sketch.py` | Sketch scope, entities/chains/relations and typed Extrude/Revolve/Sheet results. |
| `frontend/configuration.py` | Typed final-model configuration metadata and validation. |
| `frontend/model_components.py` | Reusable definitions, occurrences, placement/attachment and component bounds. |
| `frontend/model_factories.py` | `component` / `assembly` decorators and reusable-model reflection/factories. |
| `frontend/drawings.py` | Drawing views, dimensions, notes, revisions and drawing authoring values. |
| `frontend/model_assembly.py` | Public Assembly object, assembly anchors, grouping and presentation state. |

### Frontend rule

Do not add new behavior by extending legacy `Shape.kind/data` interpretation
when a typed frontend owner exists. `kind/data` remains a bounded
compatibility snapshot until all historical consumers are gone.

## Semantic IR

The typed engine-neutral IR is **canonical**. Backends consume these types;
they must not reconstruct semantic intent from frontend-private payloads.

### Main IR package

| Module | Owns |
| --- | --- |
| `ir/__init__.py` | Stable internal `scpf.ir` facade/exports. |
| `ir/base.py` | Base parameter, primitive and placement semantic nodes. |
| `ir/profiles.py` | Closed profiles and regions. |
| `ir/sketch.py` | Sketch frames, entities, constraints, chains and relations. |
| `ir/operations.py` | Extrude/Revolve, topology selectors and modifiers. |
| `ir/features.py` | Holes, plastic features and feature patterns. |
| `ir/sheet_metal.py` | Sheet rules and type-preserving sheet-history nodes. |
| `ir/body.py` | Generic body-history composition and the explicit legacy-body boundary. |
| `ir/configuration.py` | Feature references, configuration state and model-level IR. |
| `ir/normalize.py` | Top-level authoring-value -> semantic-design dispatch. |
| `ir/serialization.py` | Deterministic versioned persistence of semantic designs. |

### IR normalizers

All modules below `ir/normalizers/` are **canonical** and should remain
domain-specific rather than growing one giant lowering function.

| Module | Owns |
| --- | --- |
| `ir/normalizers/__init__.py` | Normalizer package boundary. |
| `ir/normalizers/values.py` | Scalar/value normalization helpers. |
| `ir/normalizers/placement.py` | Placement semantics. |
| `ir/normalizers/profiles.py` | Profile/region semantics. |
| `ir/normalizers/sketch.py` | Sketch semantic normalization. |
| `ir/normalizers/operations.py` | Extrude/Revolve/modifier operations. |
| `ir/normalizers/features.py` | Hole/plastic/pattern semantics. |
| `ir/normalizers/sheet_metal.py` | Sheet-history semantics. |
| `ir/normalizers/body.py` | Body-history composition. |
| `ir/normalizers/configuration.py` | Named feature/configuration semantics. |
| `ir/normalizers/presentation.py` | Material/appearance assignment semantics over typed body history. |

### Semantic modules outside `ir/`

| Module | Status | Current ownership / note |
| --- | --- | --- |
| `ir/presentation.py` | canonical | Engine-neutral material/appearance body-history wrappers. |
| `scalar_ir.py` | canonical | Engine-neutral scalar arithmetic IR. Its top-level location is historical but not itself a cleanup target. |
| `assembly_ir.py` | canonical | Engine-neutral reusable-component/assembly semantic IR. Its top-level location is historical but authoritative; do not move it merely for symmetry. |
| `assembly.py` | transitional facade | Normal assembly compilation is semantic. Drawings/exploded presentation still take one bounded legacy SolidCraft path because that state is not in `AssemblyIR`. |

## Backend registry and SolidCraft backend

| Module | Status | Current ownership |
| --- | --- | --- |
| `backends/__init__.py` | canonical facade | Backend registry/selection. |
| `backends/solidcraft/__init__.py` | canonical facade | Stable SolidCraft backend adapter. |
| `backends/solidcraft/common.py` | canonical | Shared SolidCraft document/lowering helpers. |
| `backends/solidcraft/dispatch.py` | canonical | Semantic-design domain dispatch. |
| `backends/solidcraft/primitives.py` | canonical | Primitive IR lowering. |
| `backends/solidcraft/sketch.py` | canonical | Sketch/profile/extrude/revolve IR lowering. |
| `backends/solidcraft/operations.py` | canonical | Boolean/modifier/operation IR lowering. |
| `backends/solidcraft/features.py` | canonical | Hole/plastic/pattern IR lowering. |
| `backends/solidcraft/sheet_metal.py` | canonical | Sheet IR lowering. |
| `backends/solidcraft/configuration.py` | canonical | Semantic configuration lowering. |
| `backends/solidcraft/presentation.py` | canonical | Semantic material/appearance assignment lowering. |
| `backends/solidcraft/assembly_common.py` | canonical | Shared assembly namespace/reference helpers. |
| `backends/solidcraft/assembly.py` | canonical | Semantic `AssemblyIR` lowering and relationship validation. |

New SolidCraft behavior must start from semantic IR. Do not add a new
frontend-`Shape.data` interpretation here.

## Mitcad backend

The Mitcad backend is an **experimental/incomplete backend**, not legacy code.
Its supported slices should remain explicit and fail closed elsewhere.

| Module | Status | Current ownership |
| --- | --- | --- |
| `backends/mitcad/__init__.py` | experimental facade | Mitcad backend adapter. |
| `backends/mitcad/common.py` | experimental | Shared Mitcad lowering helpers. |
| `backends/mitcad/dispatch.py` | experimental | Semantic-design dispatch and supported-family boundary. |
| `backends/mitcad/primitives.py` | experimental | Qualified primitive lowering. |
| `backends/mitcad/sketch.py` | experimental | Qualified Sketch/profile lowering. |
| `backends/mitcad/operations.py` | experimental | Qualified operation/Boolean/Revolve/etc. lowering. |
| `backends/mitcad/configuration.py` | experimental | Qualified configuration subset/fail-closed behavior. |
| `backends/mitcad_headless.py` | experimental tooling | Execute Mitcad backend documents through the Mitcad CLI/MCP boundary. |

Backend incompleteness is tracked as backend coverage, not by preserving old
frontend semantics privately in Mitcad.

## Compiler facade

| Module | Status | Current ownership |
| --- | --- | --- |
| `compiler/__init__.py` | facade | Stable compiler imports/errors and compatibility exports. |
| `compiler/errors.py` | canonical | Compiler-facing validation/error types. |
| `compiler/dispatch.py` | facade | Public `Shape` compile facade: normalize to semantic IR, then select SolidCraft. |
| `compiler/semantic.py` | canonical boundary | Already-normalized semantic design -> backend adapter. |
| `compiler/legacy.py` | **legacy** | Private not-yet-typed Shape lowering. No new CAD semantics. |
| `compiler/legacy_assembly.py` | **legacy / bounded exception** | Drawings/exploded presentation compatibility until that state exists in semantic Assembly IR. |

### Legacy feature compiler

Every module below `compiler/legacy_features/` is **legacy**. These modules
support retained historical Shape lowering only.

| Module | Historical role |
| --- | --- |
| `compiler/legacy_features/__init__.py` | Legacy feature-lowering facade. |
| `compiler/legacy_features/detect.py` | Detect old CSG/feature-tree routing. |
| `compiler/legacy_features/dispatch.py` | Ordered legacy feature command dispatch. |
| `compiler/legacy_features/features.py` | Legacy hole/plastic/attached-feature lowering. |
| `compiler/legacy_features/history.py` | Legacy authored-history/name handling. |
| `compiler/legacy_features/parameters.py` | Legacy parameter classification helpers. |
| `compiler/legacy_features/sketch.py` | Legacy explicit-Sketch command lowering. |
| `compiler/legacy_features/topology.py` | Legacy topology/edge/face command helpers. |

Do not add a new public feature here. A missing semantic feature belongs in
frontend -> IR -> backend. Legacy code may receive correctness fixes needed by
its current callers until those callers are retired.

## Remaining top-level compatibility/lowering modules

| Module | Status | Current ownership / retirement direction |
| --- | --- | --- |
| `core.py` | facade | Historical import facade over `frontend/*`. May remain indefinitely; do not move implementation back into it. |
| `model_objects.py` | facade | Stable compatibility imports for model/assembly objects now owned under `frontend/`. |
| `explicit_sketch.py` | facade | Historical `Sketch` import path; implementation is `frontend/sketch.py`. |
| `features.py` | legacy facade | Re-exports compiler-owned legacy feature lowering. Retire with the legacy feature compiler; no new feature behavior here. |
| `configurations.py` | **transitional** | Authoring moved to `frontend/configuration.py`, but remaining historical SolidCraft command binding/configuration compatibility still lives here and imports legacy compilation helpers. This should shrink as all configuration targets lower directly from semantic IR. |
| `csg.py` | **legacy helper** | Primitive Shape -> SolidCraft commands for the private legacy compiler. No new CSG semantics. |
| `sketches.py` | **legacy helper** | Native Sketch construction used by retained legacy feature lowering. New Sketch semantics belong in frontend/IR/backend. |
| `placement.py` | **legacy/transitional helper** | Historical rectangular-base/anchor resolution used by legacy lowering and some compatibility callers. Do not expand it as the new placement owner; public placement is `frontend/placement.py`. |

## Runner and native execution tooling

These modules are active **tooling**, not legacy compiler semantics.

| Module | Status | Current ownership |
| --- | --- | --- |
| `source_loader.py` | canonical tooling | Trusted Python source parsing/evaluation, root-call selection, implicit-return rules and model-local import isolation before semantic/backend compilation. |
| `runner.py` | canonical tooling | Execute prepared model source, normalize semantic design, choose backend and warn about lost parameter dependencies. |
| `replay.py` | canonical tooling | Versioned replay documents, logical-handle binding and resolved-command rules. |
| `headless.py` | canonical tooling | SolidCraft CLI replay transport and phase/checkpoint execution. |
| `live.py` | canonical tooling | Authenticated connection to an already-running SolidCraft desktop session. |

The runner must stay orchestration-only. Reusable-model reflection belongs in
`frontend/model_factories.py`; backend semantics belong in backends.

## Concrete legacy improvement targets

These are the remaining known architectural debts. They are **not** a request
for another broad rewrite.

### 1. Assembly presentation exception

Current path:

```text
Assembly authoring
  -> semantic AssemblyIR for core geometry/relationships
  -> compiler/legacy_assembly.py only when drawings/exploded state exists
```

Improvement condition: represent the required drawing/exploded presentation
state semantically, lower it through the SolidCraft backend, then delete the
presentation exception. Until that is designed and qualified,
`legacy_assembly.py` is intentional and bounded.

### 2. Historical Shape feature lowering

Current retained set:

- `compiler/legacy.py`
- `compiler/legacy_features/**`
- `csg.py`
- `sketches.py`
- `features.py`
- legacy-facing parts of `placement.py`

Improvement condition: every remaining real caller is represented by typed
frontend + semantic IR + backend lowering. Do not delete the regression net
before proving those callers have equivalent native behavior.

### 3. Configuration compatibility binding

`frontend/configuration.py` is the canonical authoring owner and
`ir/configuration.py` / backend configuration modules are the semantic path.
`configurations.py` still contains historical command-index/prefix binding
for compatibility cases.

Improvement condition: remaining configuration feature/parameter targets lower
from semantic identity directly, after which the old command matching path can
be removed.

### 4. Compatibility facades are not cleanup targets

Do **not** create work merely to remove:

- `core.py`
- `model_objects.py`
- `explicit_sketch.py`
- thin compiler/backend facades
- `assembly_ir.py` or `scalar_ir.py` solely because they are top-level

A facade becomes a problem only if implementation ownership starts leaking
back into it.

## Maintenance rule

When adding or moving Python code:

1. choose the canonical owner from this map;
2. keep facades thin;
3. never add new semantics to a legacy module;
4. add a retirement note here when a new compatibility exception is created;
5. update the test ownership map when a source ownership boundary changes.

See `../cadlib/tests/OWNERSHIP.md` for the matching test-code map.


## Shared primitive geometry

- `scpf.bounds` — backend-neutral axis-aligned bounds and anchor resolution shared by typed primitives and semantic backends; contains only thin legacy helper adapters.
