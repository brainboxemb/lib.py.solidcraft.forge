# Forge architecture

Forge is the canonical implementation of the public `scpf` Python authoring
API for SolidCraft. It is an authoring/compiler layer, not a second CAD kernel.

## Ownership

- `cadlib/` owns the public `scpf` package and Forge-specific release
  metadata validation.
- `models/<id>/` is the physical CAD owner boundary. Multiple real engine
  implementations of the same physical owner stay inside that owner.
- `api-probes/<id>/` contains temporary executable API/design probes. Probes
  are not physical model owners and are not model-catalogue content.
- `modules/` owns generic repository capabilities such as CI, builders,
  verification and Pages projection. Generic builders do not import `scpf` or
  learn Forge-specific authoring semantics.
- `site/` owns public documentation/presentation sources.
- `build/<scope>/` owns generated CAD/evidence output.
- `gh-pages` owns rendered Pages output and never owns CAD source/evidence.

Do not duplicate a capability across these boundaries merely to make one
consumer convenient.

### Agent knowledge ownership

Release-matched Forge authoring knowledge lives inside the `scpf` distribution
under `scpf.agent`. Forge owns the `forge-modeling` skill, focused authoring
topics, reviewed API metadata and mapping from public conceptual vocabulary to
implementation owners. The public modeling `scpf.__all__` namespace is not
expanded merely to support tooling.

`scpf.agent.knowledge` provides bounded discovery/read and exact API lookup.
Reviewed metadata decides which names are public to agents; signatures are
resolved from the installed implementation. Concept names such as
`Occurrence` and `Assembly` may therefore resolve to internal owner classes
without exposing those implementation class names as public modeling API.

MCP and other agent hosts own transport, workspace policy and runtime control.
They consume this packaged knowledge from the installed Forge release rather
than copying Forge skill text, pinning a parallel API catalog or reconstructing
public semantics from unrestricted reflection.

## Authoring and lowering

The public API expresses CAD intent with Python objects, parameters,
relationships and typed operations. Callers must not depend on SolidCraft
browser ids, command ids, replay variables or transport details.

Forge lowers supported intent to SolidCraft-native operations. When SolidCraft
can preserve an editable associative relationship, Forge should preserve that
relationship rather than baking coordinates or geometry for compiler
convenience.

Reusable-model authoring is frontend-owned. The public `component` and
`assembly` decorators plus their model-class reflection live in
`frontend/model_factories.py`, next to the reusable definition/occurrence and
Assembly authoring objects they construct. `scpf.runner` is an execution
facade, not a second frontend owner.

Trusted Python source mechanics are separate from authoring and lowering.
`source_loader.py` owns root-call selection, implicit build/function returns
and temporary model-local import isolation. `runner.py` owns only execution
orchestration: choose a backend, execute the prepared trusted source, normalize
the resulting design and dispatch it through the semantic backend path. Assembly
drawing/exploded presentation is part of semantic AssemblyIR and follows the
same backend boundary.

The public `Shape` type is a fluent authoring facade, not the implementation
owner for every CAD domain. Body operations, placement, patterns, modifiers,
sheet-metal continuation, presentation and authored-history helpers live in
their matching `scpf.frontend` modules. Frontend authoring objects expose immutable named state and share one common
`Shape` base for fluent behavior, configuration metadata and feature-scope
registration. `Shape` is not a generic node and has no parallel tagged
`kind/data` representation.

Unsupported intent fails explicitly. Do not silently substitute Python variants,
numeric flags, duplicated bodies or approximate geometry when that changes the
public semantics.

Primitive anchor geometry has one backend-neutral value owner in
`scpf.bounds`. It owns symbolic-safe axis-aligned spans/half-extents and
resolves semantic anchor vectors to centres, minimum corners and principal-axis
base points. Frontend selectors express direction intent only; they do not
calculate geometry. Typed frontend primitives and semantic backends may both
consume this neutral value owner, while backend/native identity remains outside
it.

Frontend ownership follows the public authoring boundary physically:

- `scpf.frontend.scalars` owns symbolic dimensions, parameters and scalar
  expression helpers;
- `scpf.frontend.selectors` owns anchors, directions, axes and topology
  selectors;
- `scpf.frontend.shape` owns the common immutable `Shape` base, feature
  scopes and feature-tree helpers;
- `scpf.frontend.primitives` owns Box, Sphere, Torus, Cylinder and Cone typed
  primitive objects;
- `scpf.frontend.placement` owns translation, absolute placement and anchored
  feature-placement objects;
- `scpf.frontend.operations` owns Boolean composition, rigid transforms and
  tapered-box history;
- `scpf.frontend.modifiers` owns Fillet, Chamfer and Shell authoring objects;
- `scpf.frontend.patterns` owns rectangular/circular feature-pattern objects;
- `scpf.frontend.sheet_metal` owns typed sheet-history objects;
- `scpf.frontend.presentation` owns material/appearance assignment objects;
- `scpf.frontend.history` owns exported authored-feature identity;
- `scpf.frontend.profiles` owns typed 2D profile objects;
- `scpf.frontend.features` owns typed Hole/plastic feature objects;
- `scpf.frontend.sketch` owns the Sketch scope, connected chains, sketch
  operations and typed Extrude/Revolve/Sheet-base authoring results;
- `scpf.frontend.configuration` owns typed final-model configuration
  authoring metadata and validation; `scpf.configurations` is a historical
  compatibility import facade only, while backend-specific replay identity stays
  with the backend owner;
- `scpf.frontend.model_components` owns reusable component definitions,
  occurrence placement/attachment, typed component bounds and `ModelInstance`;
- `scpf.frontend.drawings` owns drawing views, notes, revisions, dimensions
  and final drawing authoring values;
- `scpf.frontend.model_assembly` owns Assembly anchors, exploded presentation
  state and the public Assembly authoring object;
- `scpf.model_objects` is a compatibility facade for those frontend owners
  and must not regain implementation ownership;
- `scpf.explicit_sketch` is a compatibility facade only and must not regain
  implementation ownership;
- frontend objects expose immutable named semantic state through concrete
  Shape subclasses; there is no second tagged Shape representation or
  TypedShape layer;
- `scpf.core` remains a compatibility export facade for historical/public
  import names and must not become an internal service locator. Active semantic
  IR plus SolidCraft/Mitcad backend owners import the actual frontend foundation
  owner directly and are guarded against importing `scpf.core`.

The normal package root `scpf.__init__` also imports those canonical frontend
owners directly. Historical compatibility modules such as `scpf.core`,
`scpf.model_objects`, `scpf.configurations` and `scpf.explicit_sketch`
remain available only as explicit compatibility paths; they are not dependencies
of normal `import scpf`.

The dependency direction is scalars/selectors -> Shape base -> typed authoring
domains -> semantic IR normalizers. Semantic IR and backend lowering may consume
the existing symbolic scalar/selector foundations where their typed contracts
require them, but those dependencies point at the owning modules rather than
through a compatibility facade. Convenience methods on `Shape` use local
imports to construct the appropriate typed domain object without creating eager
module cycles.

Implementation modules document the same ownership boundary at file top.
Active frontend, semantic-IR, backend and compiler-owner modules state their
inputs, outputs/non-responsibilities and lifecycle in the module docstring.
General Python conventions follow the Google Python Style Guide; Forge-specific
module ordering and documentation rules live in `coding-style.md`. Source files
prefer public/domain definitions before loose private implementation helpers
unless Python definition-time semantics require otherwise.

Implementation documentation follows the same ownership direction. Backend
lowering functions may carry terse `@scpf.*` provenance directives in their
docstrings that link reviewed public API intent to semantic IR and backend-native
commands. These directives are static documentation metadata only: Pages parses
them through Python AST without importing Forge, and they must not introduce
runtime decorators, registries or frontend/backend coupling. SolidCraft command
claims are validated against the canonical command snapshot selected by
`TESTED_SOLIDCRAFT_VERSION`; backend source therefore names commands and
required capabilities, not copied runtime versions or SHAs.

Compiler ownership follows the semantic boundary physically:

- `scpf.compiler` is a stable facade with backend-neutral semantic dispatch
  and shared validation/errors; it owns no parallel Shape command compiler;
- `scpf.backends.solidcraft` and `scpf.backends.mitcad` are stable backend
  facades whose implementation modules own primitives, sketches, operations,
  features/configuration and other backend-specific semantic domains;
- `scpf.backends.solidcraft.assembly` owns semantic `AssemblyIR`, including
  final-design drawing/exploded presentation, plus configured-`AssemblyIR`
  lowering. Mechanical lowering does not mutate unrelated browser presentation
  such as the Joints-folder visibility; SolidCraft's native/default visibility
  remains in effect unless future explicit authored/tooling intent says otherwise;
- `scpf.assembly` is the thin public/semantic Assembly compilation facade;
  all Assembly authoring is normalized and dispatched through the backend
  adapter path;
- backend dispatch modules select a domain lowering from typed semantic IR
  only; `LegacyShapeIR` is retired from the active IR type system, and backends
  never reinterpret frontend objects or re-enter a parallel Shape compiler;
- normal product orchestration uses one path:
  `normalize_design() -> BackendAdapter.compile_design()`; compiler/runner
  facades must not dispatch configured Shape, Assembly geometry or Assembly
  presentation directly to legacy lowering;
- drawing sheets and exploded views are typed final-design presentation nodes:
  they refer to semantic occurrence identity in `AssemblyIR`; SolidCraft
  replay handles and native drawing/view ids are introduced only during backend
  lowering.

Testing is layered deliberately:

1. frontend tests prove the OO authoring objects, named state and relationships
   before semantic normalization;
2. IR tests start from normal Python OO authoring and stop at typed semantic IR;
3. semantic-IR serialization tests prove deterministic, versioned JSON round
   trips independently from any backend;
4. backend unit tests start from constructed/deserialized semantic IR only and
   prove IR -> backend document/logical handles without executing authoring or
   launching a CAD runtime;
5. replay/transport tests start from backend documents and scripted backend
   responses and prove late binding to backend-assigned identity. SolidCraft
   replay owns an explicit binding table from logical `$...` handles to values
   returned by execution; later commands resolve only through that table.
   Mitcad keeps its backend-specific binding syntax with the same
   logical-vs-native identity invariant;
6. native, geometry, topology and visual qualification use the real CAD engine.

Temporary development branches may narrow the independent `cadlib` owner to
one or more host-side Python test areas with `build.yml.library_tests`.
Selectors are relative to `cadlib/tests/`; omitted/`all` means the complete
library suite. With `models: []` and `api_probes: []`, this path launches no
CAD runtime. Targeted library-test evidence is development evidence only and
must not be reused as permanent full-library qualification.

A scripted transport fake may return fixture responses for commands such as
topology queries, but it never derives geometry or claims model correctness.

Forge v0.27.0 evaluates the public SCPF frontend into typed engine-neutral
semantic IR before backend lowering. SolidCraft and Mitcad consume that same
semantic contract independently; unsupported backend paths fail closed rather
than interpreting frontend objects or private Shape payloads.

Semantic IR has explicit physical ownership below `cadlib/src/scpf/ir/`:

- `base.py`: parameters, primitive geometry and placement nodes;
- `profiles.py`: closed profile and region nodes;
- `sketch.py`: sketch frames, relations, chains and entity graphs;
- `operations.py`: extrude/revolve, topology selectors and modifiers;
- `features.py`: holes, plastic features and feature patterns;
- `sheet_metal.py`: sheet rules and sheet history nodes;
  Sheet continuation nodes are type-preserving history: `SheetFoldIR`,
  `SheetEdgeFlangeIR`, `SheetHemIR`, `SheetPathFlangeIR` and
  `SheetPerforateIR` require an existing `SheetBodyIR` base. Generic body
  features keep normal `BodyIR` polymorphism and may target sheet material,
  but do not make an ordinary solid a sheet-history base.
- `body.py`: generic typed body-history composition, including taper history;
- `configuration.py`: semantic feature identity, configurations and model IR;
- `normalizers/`: matching values, placement, profiles, sketch, operations,
  features, sheet-metal, body-history and configuration normalization domains;
- `normalize.py`: top-level model/shape dispatch only;
- `serialization.py`: deterministic versioned semantic-design persistence of
  `ModelIR`, `AssemblyIR` and `ConfiguredDesignIR`; legacy Shape payloads,
  Python implementation paths and backend/native ids do not cross this boundary;
- `__init__.py`: stable `scpf.ir` compatibility exports.

These modules are ownership boundaries, not additional public APIs. External
callers and backends continue to import the stable `scpf.ir` façade. Do not
recreate a second frontend or duplicate semantic definitions in backend code.

The semantic unit-test suite mirrors these domains under `cadlib/tests/ir/`.
Horizontal compiler-boundary contracts live under `cadlib/tests/contracts/`
with substantial authoring inputs and expected IR/backend data kept separately
under `cadlib/tests/fixtures/`. Physical CAD qualification remains with model
owners rather than being duplicated as contract fixtures.

## Configuration and API design

Current cross-object API semantics live in `api.md`. New or changing public
API contracts are designed under `design/api/` and should be accompanied by
executable API probes when backend behavior must be observed.

A reusable component owns geometry and parameters. Application-level
configuration presentation belongs to the final model/document or higher-level
assembly unless the public API explicitly defines otherwise.

The current v0.27 configuration API attaches one ordered table to the final
Shape, ModelInstance or Assembly through `.configure(...)`. Semantic IR keeps
that table as `ConfigurationIR`; retired wrapper/rule authoring is not a
second frontend contract. Scoped `feature(name, suppressed=...)` authoring
adds stable semantic identity/state to one existing history operation and is
represented separately as `NamedFeatureIR(name, FeatureRefIR, suppressed)`
rather than as backend-native browser identity or as a new geometry node.

Normal and experimental lanes must periodically reconcile the current public
frontend before experimental integration. A completed IR inventory is only
meaningful against the current released/public API; backend coverage may lag
and must fail closed rather than preserve an obsolete frontend privately.

## Build and verification

Central CI schedules owners and runtime roles; builders execute one explicit
implementation source and verification checks already-built artifacts.

Forge uses the runtime roles declared in root `ci.yml`. At the current dev
baseline these are:

- `reference`: `ghcr.io/brainboxemb/cad-reference:v0.3.13`;
- `solidcraft`: `ghcr.io/brainboxemb/cad-solidcraft:v0.3.13`, SolidCraft
  `0.57.0`.

Treat `ci.yml` and `cadlib/src/scpf/version.py` as the machine-readable
sources when these pins change.

Pages only projects source metadata and retained build evidence. It does not
execute CAD and must not copy generated CAD artifacts into the site branch.

## Branches and governance

- `main` is stable integration and the release source.
- `dev` is normal product integration.
- `exp` is optional experimental integration and never a direct release
  source.
- short-lived issue/fix/feature/docs/chore branches integrate through the merge
  policy.
- canonical unfinished-work governance is `main:docs/plan.md`.

Exact merge/release execution rules are intentionally kept in `AGENTS.md` and
`release.md`, not duplicated here.
