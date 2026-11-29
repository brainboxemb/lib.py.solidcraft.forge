# Forge requirements

These are durable repository/product invariants. Feature-specific signatures,
limits and examples belong in `api.md`, `design-api/`, implementation
docstrings and executable tests.

## Public API

1. Preserve the public Python package/import contract `scpf`.
2. Public API expresses CAD semantics, not backend command ids, replay ids,
   transport details or browser labels.
3. Preserve native associativity/editability when the backend exposes a stable
   native relationship.
4. Unsupported semantics fail explicitly rather than being approximated by a
   different public meaning.
5. Reusable components do not acquire application-level policy merely because a
   standalone catalogue/document wants particular presentation or
   configuration controls.
6. Public API acceptance must remain faithful to the motivating consumer
   semantics. A synthetic backend probe may qualify a mechanism, but cannot by
   itself close a richer consumer use case that it deliberately does not model.

## Ownership

1. `models/<id>/` is one physical owner; engine implementations remain local
   implementations of that owner.
2. Generic CI/build/verification/Pages mechanics remain in their owning
   modules.
3. Generated CAD evidence belongs to `build/<scope>/`; Pages links/projects
   it but does not rebuild or duplicate it.
4. API probes are opt-in executable design evidence, separate from physical
   model owners.
5. Release-matched Forge modeling skill/API knowledge is owned and distributed
   by Forge. MCP or other consumers may expose that contract but must not
   maintain a parallel Forge skill, signature catalog or authoring semantics.
6. Agent-facing API lookup is registry-first and fail-closed: reviewed public
   names may map to internal implementation owners, but arbitrary internal
   classes/members are never exposed merely because reflection can see them.

## Compiler/backend boundary

1. Forge compiler state must retain every semantic dependency required by the
   authored operation, including dependencies used only by configuration or
   other non-geometry presentation intent.
2. Backend-specific limitations may constrain a lowering, but must not silently
   redefine the public semantic model.
3. Saved-design/native qualification is required where the contract claims
   editability, state switching, history identity, topology identity or other
   native persistence.
4. Persisted semantic IR is a deterministic, explicitly versioned,
   backend-neutral data contract. Frontend Shape payloads, Python implementation
   paths and backend-native ids do not cross that boundary.
5. Semantic identity must survive serialization/deserialization; correctness
   must not depend on Python object identity that cannot persist across the
   boundary.
6. Backend compilation starts from semantic `ModelIR`, `AssemblyIR` or
   `ConfiguredDesignIR` (or an explicit unsupported/fail-closed result);
   backend unit tests must not manufacture their input through public authoring,
   frontend normalization, `compile_model()` or `run_script()`.
7. Backend documents may introduce Forge logical handles for later commands,
   but lowering must not predict backend-assigned native names/ids. Replay owns
   binding those handles to execution results.
8. Replay binding is fail-closed: a logical handle is bound once from explicit
   backend result evidence, cannot be used before binding or rebound at runtime,
   and later command resolution must consume the returned identity rather than
   the logical name or a predicted native id.
9. Sheet-metal continuation IR preserves material history explicitly:
   fold, edge-flange, hem, path-flange and perforation continue only from
   `SheetBodyIR`. General `BodyIR` features may consume a sheet body where
   their own semantics allow it, but an ordinary solid is never reinterpreted
   as existing sheet material.
10. When a released backend exposes a stable native feature that directly
    represents a Forge semantic operation, lowering should use that native
    feature rather than reconstruct equivalent geometry from unrelated feature
    history. Any exception requires an explicit qualified backend limitation.

## Verification

1. Evidence must be capable of catching the failure the owner claims to guard
   against; successful command generation alone is insufficient for visible or
   structural contracts.
2. Model-specific expectations stay with the physical owner.
3. Pages projects retained verification evidence only.
4. Backend-mechanism evidence and consumer-level API evidence are separate
   gates when the public contract depends on both.

## Development and release

1. `main` is stable; `dev` is normal integration; `exp` is isolated
   experimentation and not a release source.
2. Integrations use the repository merge policy; agents do not choose merge
   methods manually.
3. Releases are prepared from qualified `main` and publication is explicit.
4. Runtime/version pins come from machine-readable repository configuration,
   not copied prose.
5. Temporary development work may select focused host-side `cadlib` Python
   tests without selecting physical CAD owners or runtime probes; permanent
   qualification must not treat that targeted evidence as complete library
   qualification.

## Documentation

1. `main:docs/plan.md` is the canonical source of unfinished work.
2. `docs/handoff.md` is a session entrypoint, not a competing plan.
3. Active documentation must have a clear reader/owner; historical material
   belongs under `docs/legacy/`.
4. Public site content belongs under `site/`; machine-readable CI/Pages
   contracts belong with their owning capability rather than in `docs/`.
5. New user documentation should use the Hugo/Markdown direction; do not extend
   the parked legacy HTML Guide format.
6. Code-owned implementation provenance must remain machine-verifiable:
   public API -> semantic IR -> backend links are extracted statically from
   implementation metadata, and backend-native command claims are validated
   against the canonical reference selected by the repository's tested backend
   version. Do not copy backend version/SHA provenance into every lowering.
