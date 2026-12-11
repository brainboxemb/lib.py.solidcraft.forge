# Forge plan

This file contains unfinished work only.

`docs/plan.md` is repository governance and is canonical on **main**. Work on
`dev` or `exp` must read the current main version even when that branch's
working-tree copy has not yet received the latest governance synchronization.
Plan reconciliation is authored from a short-lived docs branch created from
`main` and merged back to `main` through `/merge`; development lanes do not
maintain competing branch-local plans.

## Accepted baseline

The current released public product baseline is **v0.30.3**.

The accepted baseline now includes:
- 67 physical model owners, with SCPF primary per owner and historically real
  reference implementations kept inside the same physical owner;
- native, geometry, inspection and applicable visual verification with durable
  generated evidence below `build/<scope>/models/**`;
- public Examples and Verification projected from the same physical-owner
  declarations rather than duplicate model trees;
- the Guide, Cheatsheet and generated API Reference validated against the public
  `cadlib/scpf` surface;
- shared topology selection through `Edges.from_faces(...)`, one
  world-cardinal `Faces` vocabulary and replay-bound native
  `model.faces` / `model.edges` identity;
- consumer-grade native drawing authoring:
  - A4/A3 landscape sheets;
  - explicit front/top/right/isometric placement and scale;
  - per-view visual style, including qualified shaded isometric views;
  - linear, face-to-face and radial/diameter dimensions and callouts;
  - native notes, drawing properties, title-block overrides and revisions;
  - vector PDF, native PNG and retained final `drawing.inspect` JSON;
  - builder-side structural checks plus approved sheet-image regression;
- bounded native revolute relationships through
  `Occurrence.attach(..., kind="revolute", ...)`;
- display-only `Shape.with_appearance("#RRGGBB")` authoring without changing
  material/density/BOM semantics;
- final-model configuration authoring through
  `model.configure(active=..., columns=..., rows=...)` on Shape, component
  occurrence and Assembly results;
- configuration columns use existing semantic handles directly: `Parameter`
  objects for parameter values and authored Shape/component-feature handles for
  feature suppression; the former `Configure(...)`, `Param(...)` and
  `Suppress(...)` wrappers are removed from the target API;
- Forge-owned Configurations verification for dimensional/suppression variants
  and complete Assembly Front/Below/Service positions, including native
  saved-design switching after replay;
- qualified configuration composition where a final model directly configures
  a deliberately published reusable-child parameter/feature, multiple child
  occurrences may reuse one component definition, and saved-design row
  switching recomputes child geometry without rerunning Forge Python;
- the former public `ConfigRule(...)`, `Always()`, `DriveParameter(...)`
  and `rules=` surface is removed; SolidCraft-specific rules remain backend
  evidence rather than Forge authoring vocabulary;
- public symbolic CAD math through `scpf.cadmath.min()`, `max()`,
  `sqrt()`, `abs()`, `round()`, `floor()` and `atan()`, preserving
  source parameter dependencies in SolidCraft expressions;
- typed shifted/custom `AxisLine(...)` support for `Sketch.revolve(...)`,
  including parameter-driven origins while retaining one suppressible native
  revolve feature;
- multiple closed profiles in one standalone `Sketch.extrude(...)`, including
  deterministic nested-loop/annular regions while preserving one native Sketch
  and one native ExtrudeFeature;
- native equal- or two-distance chamfer authoring through
  `Shape.chamfer(distance, distance2=..., flip=..., edges=...)`;
- manufacturing-output verification for `sheet-perforate` from authoritative
  SolidCraft flat-pattern/DXF evidence rather than fabricated display geometry;
- native compact technical-drawing title blocks through
  `title_block_style="compact"`, with replayed 49 mm geometry and a separate
  approved sheet-image baseline while the existing full title block remains the
  default;
- policy-owned integration through PR comment `/merge`, including merge
  commits for permanent branch synchronization;
- reviewed `/merge-resolved` recovery for genuinely conflicted direct
  permanent merges, using a separate green same-repository `resolve/*` PR,
  an exact reviewed tree and an exact two-parent `[base, head]` merge object
  before non-force base advancement;
- the library workflow split: pull requests run central `ci`; permanent
  `dev` / `main` runs qualify and publish durable scopes; Pages is
  dispatched independently;
- release-only stable `workflow_dispatch` classification from #156 /
  `template.cad.library#67`: metadata-only stable commits select release +
  library + zero models, while product changes or merge commits fail closed to
  full qualification;
- release-only stable publication preserves the previous full `build/main`
  product baseline instead of rebuilding/replacing it;
- Forge-owned release metadata validation and explicit owner-issued
  `/release` publication through released `tool.py.lib.ci`;
- stable Pages quality and the canonical Pages deployment;
- policy-dispatched permanent `dev` / `main` / `exp` qualification resolves the current checked-out branch HEAD and uses that same SHA for history selection and durable publication, preventing stale `workflow_dispatch` event-SHA races while retaining fail-closed publisher freshness checks;
- merge policy validates the newest PR-specific central CI run for an exact head SHA, so historical failed checks from superseded PRs cannot poison a later qualified replacement while a newest pending/failed run still blocks;
- the isolated `exp` compiler line evaluates SCPF once into typed engine-neutral semantic IR and lowers that same IR independently to SolidCraft and Mitcad, with accepted `PlacementIR`, Sketch/profile/Region/Extrude, recursive Boolean, Sphere, face-boundary Chamfer and parameterized `RevolveIR` slices rather than backend interpretation of raw `Shape.data`.

Release evidence for v0.23.0:
- #315 completed through native-contract PR #336 and public typed API PR #348,
  with permanent dev qualification/build run 45860020832 green;
- #353 / PR #354 stabilized that qualified product through the permanent
  `dev -> main` merge-commit path as
  `4095f1b377a088f7d2c9b5eba319ddcc2c84af90`;
- permanent stable full qualification/build run 45862411015 is green on that
  product head;
- release metadata landed through #356 / PR #357 as
  `bc6cdeb2190abbf6ec2edc24dfef1c5da4c37689`;
- stable release-only run 45863277563 is green, selected release + library and
  zero model owners, and retained the prior full `build/main` product
  baseline;
- annotated tag `v0.23.0` points exactly to
  `bc6cdeb2190abbf6ec2edc24dfef1c5da4c37689` and the GitHub Release is
  published.

Release evidence for v0.24.0:
- #255 / PR #376 completed the first verification-audit visual follow-up for
  seven visible-geometry owners while preserving their existing
  native/history/topology checks; permanent dev run 45876667570 is green;
- #380 / PR #392 added `Shape.export_feature(name)` plus definition-level
  `Occurrence.feature(name)` and the Forge-owned
  `configuration-child-feature` saved-design qualification; final PR CI
  45908830410 is green and permanent dev run 45909235443 is green on
  `d23bc22e7a7af253664fae057d881c8170acd401`;
- #398 / PR #399 stabilized that qualified product through the permanent
  `dev -> main` merge-commit path as
  `ba4c655f552fb9c75a7fb9825e52ee5d3b185f45`; permanent stable full
  qualification/build run 45910580497 is green on that product head;
- #400 / PR #402 landed metadata-only v0.24.0 release state as
  `61aef227ac6723b4fba526912749dc28bf474741`; stable release-only run
  45911068181 is green, selected release + library and zero model owners, and
  retained the existing full `build/main` product baseline;
- annotated tag `v0.24.0` resolves through tag object
  `fdfa92dd0437f78f7f03a0c102a7740f130e4aba` exactly to
  `61aef227ac6723b4fba526912749dc28bf474741`, and the GitHub Release is
  published;
- PR #403 synchronized released `main -> dev` through the permanent merge
  policy as `682f42d73aa91f66daab3a9dead4724537989966`; permanent dev
  qualification/build/publication run 45911643864 is green.
- downstream CAD #189 may now adopt the released v0.24.0 capability instead of
  depending on an unreleased Forge branch.

Normal-lane verification evidence after v0.24.0:
- #256 / PR #410 added deterministic SolidCraft visual-state evidence for the
  five currently capturable owners: RGB appearance, Installed / Free
  configuration state, Front / Service configuration placement, 60 / 120
  degree revolute pose and cut / suppressed revolve geometry;
- the shared `solidcraft-visual` adapter now materializes persistent
  saved-design state before measurement/snapshot and supports explicit RGB
  regression without weakening the existing geometry policies;
- all nine approved baselines come from SolidCraft 0.49.0 capture run
  45916016779; exact-head PR CI 45965420591 is green;
- PR #410 landed on permanent `dev` as
  `3537cdeb4682f4ef4b49f5a4dab96ed996346941`; permanent dev
  CI/build/publication run 45965985416 and Pages run 45966386680 are green;
- #256 remains open only for `exploded-views`: #415 proves that
  SolidCraft 0.49.0 `explode.show` is transient presentation state and
  save/reopen snapshotting cannot capture it deterministically. Forge does not
  add sleep/polling or Python substitute geometry for that gap;
- #257 / PR #422 added folded-result front/right/isometric visual geometry
  evidence for `sheet-contour-flange`, `sheet-edge-flange`, `sheet-hem`
  and `sheet-path-flange` while retaining each owner's saved-design,
  flat-pattern and SolidCraft-history checks;
- reviewed SolidCraft 0.49.0 capture run 45967875286 supplied the twelve
  approved folded-result views and all twelve expected-shape envelope checks
  passed; final exact-head PR CI 45969116610 is green;
- PR #422 landed on permanent `dev` as
  `cf428d46d3683aa74155aed70c5e946f149f64f7`; permanent dev
  CI/build/publication run 45969693260 and Pages run 45970148895 are green.

Normal-lane configuration API evidence after v0.24.0:
- #444 / PR #464 replaced wrapper/rule-shaped configuration authoring with
  final-model `model.configure(...)` using direct Parameter and authored
  feature handles; the obsolete rule-based `configuration-installed-state`
  owner was removed rather than preserved for compatibility;
- rule-free SolidCraft probe run 971 proves one real Installed feature may
  affect multiple bodies and be configured directly as a suppression column;
- exact-head PR CI 46022451428 (run 1008) is green; PR #464 merged to
  permanent `dev` as `a0570f6d11b9dea934cbff878955678ffad464e8`;
- permanent dev CI/build/publication 46023012718 (run 1009) is green on that
  exact product head;
- #488 / PR #489 owns stable `dev -> main` integration and the subsequent
  release checkpoint; downstream CAD must adopt the new API only from the
  published Forge tag, not from an unreleased branch.

Experimental compiler evidence after the v0.23.0 cross-lane checkpoint:
- #343 / PR #347 qualified recursive typed `BooleanIR` plus bounded `SphereIR` through native Mitcad join/cut/intersect;
- #351 / PR #355 qualified parameter-independent `PolygonProfileIR -> RegionIR -> symmetric ExtrudeIR -> ChamferIR` composition from unchanged public SCPF source;
- #358 / PR #373 synchronized the finalized normal v0.23 baseline into permanent `exp` through reviewed conflict recovery as `e0180edf02b0ff50f1fda8732aa4da5262730599`, with exact parent order prior exp + finalized dev and reviewed tree `1c601d2b30741c4d48e76b5edab71840e40d3b63`;
- permanent exp CI/build run 45875143593, Pages run 45875575429 and deployment 45875703312 are green;
- #381 / PR #386 then qualified parameterized `PolygonProfileIR -> RegionIR -> RevolveIR` from the unchanged public `native-revolve` source, preserving `radius`, `length` and angle-valued `sweep` while lowering the same IR to native SolidCraft Revolve and native Mitcad Revolve;
- Mitcad's native angular-value contract is handled only at lowering: degree-valued `ParameterIR` becomes a unit-bearing expression such as `360 deg`, so engine storage units do not leak into semantic IR;
- #387 / PR #388 repaired the focused-owner CI inventory expectation exposed by the first full post-merge run without changing SCPF, IR, backend or model behavior;
- #389 / PR #395 generalized Revolve reference geometry through typed `AxisLineIR` and preserved subtractive Revolve as one semantic feature with cut/target intent;
- #408 / PR #409 synchronized released v0.24 normal `dev` with the experimental compiler line through reviewed permanent conflict recovery;
- #417 / PR #423 generalized standalone Sketch support through typed `PlaneIR(orientation, origin)`, keeping Mitcad construction-plane features backend-only;
- #424 / PR #429 added engine-neutral `FeatureRefIR` plus the first suppression-only `ConfigurationIR`, and qualified saved native Mitcad row switching on the unchanged `shifted-axis-revolve` owner without rerunning Forge Python;
- the simple-concave PolygonProfile/Region prerequisite discovered during #424 is also qualified generically in that same permanent merge: symbolic points remain semantic IR while evaluated geometry is used only for validation and deterministic native region transport; #430 is therefore completed without duplicate implementation and the obsolete #431 ordering was closed;
- #433 / PR #437 generalized `FeatureRefIR` through typed `BooleanIR.target/tool` semantic history paths, keeping authored identity engine-neutral while SolidCraft and Mitcad independently bind their actual native feature results;
- the existing `primitive-csg` owner proves nested saved-state identity end to end: `Clipped -> Unclipped -> Clipped` suppresses/restores the exact final clip feature without rerunning Forge authoring, while a deeper bore reference is resolved in backend-independent tests;
- current permanent exp `2cddd4e29916a2bb72dc38849983d6733963f2bc` has final PR qualification 45982446290, permanent CI/build/publication 45982819170, Pages 45983317799 and deployment 45983462551 green;
- accepted experimental compiler/backend work remains isolated from `dev` until a separately qualified `exp -> dev` integration is explicitly selected.

The pinned SolidCraft 0.49 registry still has no native centre-mark or
centre-line drawing-authoring command; Forge deliberately does not emulate
those graphics.

The historical repository remains an archived A/B/provenance reference at
`brainboxemb/lib.py.solidcraft.forge.OLD`.

## Now

Forge v0.30.3 is the released stable baseline. SCPF is in maintenance mode;
new CAD API development takes place in CBPF. The current qualified CAD runtime
is v0.3.14 with SolidCraft 0.61.0. Mitcad 0.86.0 is included in the runtime;
this is not new SCPF Mitcad feature qualification.

The normal product path now uses one frontend object model and one semantic
pipeline. #776 is complete, `LegacyShapeIR` is retired from active semantic
IR, raw tagged `Shape(kind, data)` compatibility is removed from active
authoring/normalization, the isolated legacy Shape compiler/CSG/sketch lowering
stack is retired, and `Shape` is one immutable fluent authoring base with
semantic state owned by concrete typed subclasses.

The current architecture is:

```text
typed Python Shape subclasses
    -> typed semantic IR
    -> persisted semantic IR
    -> backend document with logical handles
    -> replay/binding to backend-assigned identity
    -> real CAD runtime verification
```

Frontend authoring, semantic IR, serialization, backend lowering,
replay/binding and integration/runtime qualification retain explicit ownership.
Normal SolidCraft and Mitcad backend code do not reinterpret a parallel tagged
Shape representation or re-enter a legacy Shape compiler.

Sheet-metal continuation uses semantic `SheetBodyIR` for fold, flange, hem,
path-flange and perforate. Drawing/exploded presentation is represented in
semantic `AssemblyIR`. Generic hollow stock now covers round, rectangular and
true elliptical sections without separate Tube/Oval IR families: typed
authoring composes existing primitive/Sketch, Extrude and Shell semantics.
Generated joints keep SolidCraft's native/default browser visibility rather
than receiving an unconditional hide side effect. Retained HUB75 A/B child
`AnchorFrame` orientation is now saved-design qualified across all eight
standard corners against an explicit Placement parity baseline. The historical
two-SideBoard divergence was separately reproduced as a floating mechanical
parent-chain/grounding effect; browser groups remain hierarchy-only and
ungrounded rather than becoming solver constraints. Active Python owners have
also been audited against the shared public/high-level-first source-order rule.

## Next

Normal `dev` and experimental `exp` remain independent lanes. The retained
feature backlog is not active maintenance work unless explicitly selected.

### Normal `dev`

1. #67 remains the SOLID CREATE coverage parent. #1008 reconciled its
   active inventory against the current typed frontend/IR/backend and pinned
   SolidCraft 0.50.0 registry after the existing plastic qualification wave.
   #949 completed Cone/frustum, #953 typed native Torus, #957 typed Boss, #963
   explicit Lip, #1000 explicit rectangular Rest and #1004 explicit SnapFit;
   those public paths now have current native/geometry/visual evidence. #1009
   completed the missing `Sketch.revolve()` human/agent reference and coverage
   reporting plus the stale explicit +Z Boss coverage correction. The bounded
   current-surface Hole correction (#1029) shipped in v0.30.1. Runtime
   maintenance remains the normal priority; v0.30.3 restores the contour-flange
   recess fixture using the native face-local midpoint without moving the
   physical bore. #73 remains open for live GUI transport qualification;
   #1038 remains the bounded Slot Family saved-design numerical limitation.
   #1013 Coil remains design-only and paused. #999 separately
   owns the still-unqualified `Lip.attach()` rim placement contract; pattern
   follow-ups #694/#698 remain separate. Sweep/Loft/Pipe remain deferred until
   their reusable profile/path/section design is selected.
2. #66 remains open but is upstream-blocked. Released build123d 0.12.0 has only
   `make_brake_formed`, which has no developed-flat-pattern contract, and
   released 0.13.0 is otherwise identical apart from its OCP upgrade. Wait for
   a released build123d version containing the current `BuildSheet` /
   `bend` / `unfold` contract; do not pin an unreleased upstream snapshot or
   silently change the shared reference runtime.
3. #61 remains a bounded generic Sketch/constraint backlog. Do not add another
   speculative constraint/workplane slice without a concrete consumer and
   native saved-design evidence.
4. #610 remains blocked on `brainboxemb/template.cad.library#119`; do not
   invent a Forge-local plan/log contract before the shared template contract is
   accepted.

### Experimental `exp`

1. Continue bounded Mitcad backend parity against the already-complete semantic
   IR; do not start another general compiler/frontend architecture rewrite.
2. #771, #775, #782, #787, #791, #800, #804, #815, #821, #827,
   #832, #846, #874, #880 and #888 are complete: centered/fixed-offset
   `RectangleProfileIR` finite extrusion, bounded TOP-attached join/cut
   semantics, the `PlacementIR(BoxIR)` target generalization, fixed attached
   Polygon/Rectangle THROUGH_ALL cuts, fixed and parameter-driven
   Circle/Rectangle centers, equal-distance Z-parallel Box Chamfer, and ordered
   late topology rebinding after both Chamfer and Fillet before an attached
   Circle THROUGH_ALL cut are qualified. Negative finite TOP cut preserves
   authored direction with positive stored distance and native inward
   `flip: true`; positive finite distance still follows the TOP sketch normal
   outward. #898 also qualifies the exact pre-pattern
   `anchored-holes` source history, where a parameter-driven standalone
   `RectangleProfileIR` Extrude is the support target of a TOP-attached
   parameter-driven Circle negative THROUGH_ALL cut. Mitcad end-to-end owner
   evidence is 24 / 71 (33.8%). #894 is now the current backend slice: qualify
   the existing `anchored-holes` consumer through Mitcad's native
   one-direction principal-axis `RectangularPatternIR` feature pattern over
   that replay-bound source cut. Preserve semantic `FeatureRefIR` identity
   through a logical command-array handle to the backend-assigned source feature
   uid; do not predict native IDs or emulate copies. Support one source, right
   alignment, non-reversed X/Y/Z direction and no second direction. Keep
   circular/2D/multi-source/reversed pattern forms, broader profiles/support
   faces and configuration fail-closed until separately selected.
3. For short-lived experimental product branches, use targeted host-side
   `build.yml.library_tests` plus only the physical owners needed for real
   runtime qualification. Product PRs do not edit `docs/ir-coverage.md`;
   candidate state belongs in the issue/PR. After merge, reconcile only
   integrated qualified coverage through docs-only CI so status text never
   forces duplicate CAD-runtime work. Permanent `exp` remains the full
   integration gate.
4. Do not select `exp -> dev` integration until a separately scoped
   stabilization checkpoint is justified.

## Later

1. Continue the remaining generic Forge CAD/API/governance backlog
   (#67, #70-#72) through one bounded issue/qualification at a time after #953.
   #66 resumes only after a suitable released build123d Sheet Metal/unfold
   version exists. #61 advances only with a concrete consumer/native
   saved-design contract.
2. Retire duplicated historical orchestration only after all real public or
   compatibility consumers have equivalent coverage.
