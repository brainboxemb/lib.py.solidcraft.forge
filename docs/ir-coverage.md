# Experimental Forge IR coverage

This is the permanent-`exp` migration inventory for the engine-neutral CAD IR.
It is evidence/status, not a competing work plan; canonical unfinished-work
ordering remains `main:docs/plan.md`.

Three different questions are reported separately:

- **IR coverage** — how much public CAD meaning is represented by typed,
  backend-neutral Forge IR?
- **backend coverage** — which typed IR can each backend lower and qualify?
- **owner evidence** — which physical owners currently have end-to-end evidence
  for more than one engine?

## Status definitions

- **complete** — the current public semantic family is represented by typed IR.
- **partial** — useful public slices are typed, but documented semantics in the
  same family still remain legacy or outside the typed contract.
- **legacy** — the family still relies on the stable SolidCraft compatibility
  path and has no accepted semantic IR node.
- **out-of-scope** — public Forge functionality that is not core CAD model
  semantics for this IR.

Backend status never upgrades an incomplete IR family.

## Headline inventory

Current conservative family-level inventory:

- IR-relevant semantic families: **20**
- complete: **20 / 20 (100%)**
- partial: **0 / 20 (0%)**
- legacy: **0 / 20 (0%)**
- families with at least some typed IR: **20 / 20 (100%)**
- physical SCPF owners on the integration candidate: **70**
- owners with current end-to-end `scpf-mitcad` evidence: **23 / 70 (32.9%)**

The family percentages are intentionally unweighted. They show migration shape,
not effort or backend parity.

## CAD semantic families

| Semantic family | IR | SolidCraft typed | Mitcad | Native Mitcad | Main remaining gap |
| --- | --- | --- | --- | --- | --- |
| Values, parameters, scalar expressions | complete | partial | partial | qualified slices | #577 types the complete existing public scalar grammar: literals, Parameter refs, unary/arithmetic, fixed numeric power and cadmath min/max/sqrt/abs/round/floor/atan; use-site roles stay separate. Non-affine backend lowering remains backend catch-up. |
| Primitive solids: Box, Cylinder, Cone, Sphere | complete | yes | yes | qualified | Current public primitive meaning is typed. |
| Placement and transforms | complete | partial | partial | qualified slices | #598 adds TranslationIR for the remaining current-working translated primitive/Boolean CSG body surface; primitive PlacementIR, FeaturePlacementIR and assembly occurrence pose remain their existing semantic layers. No general Shape body-rotation/matrix API is currently exposed. |
| Reference geometry: planes and axes | complete | partial | partial | qualified slices | #593 confirms the complete current public vocabulary is PlaneIR for principal Sketch planes/origins/offsets and AxisLineIR for principal/fixed-vector/shifted axes. Construction-/edge-/face-/topology-selected axes are not exposed public semantics. |
| Sketch entities, constraints, dimensions | complete | partial | partial | qualified slices | #560 completes current public Sketch entity/operation semantics by reusing #554 SketchChainIR and adding Text plus Sketch-local rectangular-pattern/mirror source identity; support/consumer composition is tracked separately. |
| 2D profiles | complete | yes | partial | qualified slices | #534 covers public Circle/Polygon/Rectangle/RoundedRectangle/Slot closed-profile constructors; #800 qualifies fixed non-origin CircleProfileIR centers, #804 qualifies fixed non-origin RectangleProfileIR centers, #880 preserves one-profile parameter-driven CircleProfileIR centers, and #888 preserves parameter-driven RectangleProfileIR centers through native signed Sketch coordinate dimensions in Mitcad. Parameterized multi-circle regions remain fail-closed; text/open connected geometry remains in the broader Sketch-entity family. |
| Regions/profile membership | complete | yes | partial | qualified slices | #561 covers current public all-profile, exact-region and explicit Sketch-local selector intent; #800 makes concentric Circle region picks and deterministic selectors center-relative for shifted shared centers; broader Mitcad region support remains backend catch-up. |
| Extrude | complete | yes | partial | qualified slices | #561 covers current public standalone/attached finite positive/negative/symmetric and through-all cut semantics over typed Sketch graphs/regions; #771 qualifies native centered RectangleProfileIR finite positive/negative/symmetric extrusion with parameter-preserving Sketch dimensions; #775 qualifies native TOP-attached CircleProfileIR finite join support with replay-bound body and face identity on `round-top-sketch`; #782 qualifies native TOP-attached CircleProfileIR THROUGH_ALL cut by preserving Forge `direction="negative"` as Mitcad `flip: true` on `attached-circle-through-all`; #787 qualifies TOP-attached CircleProfileIR THROUGH_ALL cut on a `PlacementIR(BoxIR)` target through the same replay-bound native body/face contract; #791 qualifies one fixed `PolygonProfileIR` region on that same Box/TOP/THROUGH_ALL chain through native point/line Sketch entities; #800 qualifies fixed non-origin CircleProfileIR centers for standalone and Box/TOP/THROUGH_ALL attached extrusion; #804 qualifies fixed non-origin RectangleProfileIR centers for standalone finite extrusion with center-relative native seed geometry and region selection; #815 qualifies fixed-center RectangleProfileIR on the Box/TOP/THROUGH_ALL attached cut path while preserving native rectangle constraints/dimensions; #821 qualifies positive finite TOP-attached join on primitive Box targets for the already-qualified Circle/Rectangle profiles; #827 qualifies authored negative finite TOP-attached cut with positive stored distance, bound participant and native inward flip for qualified Circle/Rectangle targets, while positive finite TOP cut remains outside the slice. #846 qualifies that already-supported Circle THROUGH_ALL cut after an equal-distance Z-parallel Box Chamfer by executing two ordered replay stages: Chamfer first, then a fresh resulting-body/TOP-face binding before the attached Sketch/cut. #874 qualifies the same late-binding history rule after a Z-parallel Box Fillet: execute the Fillet first, then freshly bind the resulting body/TOP face before the attached Circle THROUGH_ALL cut. No pre-modifier topology identity crosses either boundary. #880 qualifies one-profile parameter-driven CircleProfileIR centers for standalone and qualified attached Extrude through a fixed native Sketch origin plus signed horizontal/vertical center dimensions. #888 qualifies parameter-driven RectangleProfileIR centers through the same fixed-origin/movable-center principle while retaining native width/depth and half-size constraints for standalone and qualified attached operations. Parameterized multi-circle regions remain fail-closed. The existing `anchored-holes` source cut still needs #898 because its attached Circle Sketch targets a standalone RectangleProfileIR Extrude; current qualified attached targets are primitive Box or the older standalone Circle Extrude slice. Symmetric finite attached semantics, parameterized Polygon relations, other supports, rotated sketches and broader profile/history support remain backend catch-up. |
| Revolve | complete | yes | partial | qualified slices | #586 reuses the complete Sketch graph for the current working standalone Revolve surface: Circle/Rectangle/RoundedRectangle/Polygon/closed connected profile, symmetric sweep and symbolic AxisLine/angle intent; Slot/Text/pattern remain outside the current Revolve compiler surface and Mitcad remains a qualified subset. |
| Boolean body operations | complete | partial | partial | qualified slices | #581 represents join/cut/intersect as recursive BodyIR × BodyIR composition in authored order. SolidCraft retains qualified primitive/Extrude/Revolve tool lowering; #758 adds a qualified Mitcad slice where an already-supported standalone ExtrudeIR is the native Boolean tool. #767 qualifies standalone ExtrudeIR target/tool composition with path-local helper bindings through the shared `extrude-boolean-stepped` SolidCraft/Mitcad owner. Other BodyIR tool families remain backend catch-up. |
| Topology/reference selectors | complete | yes | partial | qualified slices | #562 types the current public face-boundary, principal-parallel, cardinal direction-pair, named Polygon segment/vertex and explicit fixed-pick selector vocabulary; Mitcad support remains a backend subset. |
| Chamfer | complete | yes | partial | qualified slices | #562 types the complete public distance/distance2/flip contract over shared EdgeSelectionIR and typed BodyIR; #832 qualifies equal-distance ChamferIR on PlacementIR(BoxIR) with ParallelEdgeSetIR("Z") / Edges.VERTICAL by reusing the existing replay-bound Z-parallel edge set. #846 qualifies this Chamfer as an ordered history target for a subsequent TOP-attached Circle THROUGH_ALL cut, with body/TOP-face topology rebound only after the Chamfer stage. Asymmetric parallel-edge, non-Z selector and other Chamfer-history variants remain backend catch-up. |
| Fillet | complete | yes | partial | qualified slices | #562 types the complete public radius + EdgeSelectionIR contract over typed BodyIR; #874 qualifies Z-parallel Box Fillet as an ordered history target for a subsequent TOP-attached Circle THROUGH_ALL cut, with body/TOP-face topology rebound only after the Fillet stage. Face-boundary/non-Z and other Fillet-history variants remain backend catch-up. |
| Feature identity, suppression, configuration | complete | partial | partial | qualified slices | #615 aligns the completed semantic family with the v0.26 public frontend: final-model `.configure(...)` becomes ordered `ConfigurationIR`, reusable child identity stays `ComponentFeatureRefIR`, and scoped `feature(name, suppressed=...)` becomes backend-neutral `NamedFeatureIR` over exact `FeatureRefIR`. Backend support remains independent. |
| Hole family | complete | yes | unsupported | no | #550 represents current public absolute/anchored Hole-family meaning through shared FeaturePlacementIR, with TOP/BOTTOM simple SolidCraft lowering and backend-unsupported anchored variants remaining typed/fail-closed. |
| Native feature patterns | complete | yes | unsupported | no | #533 covers current public rectangular/circular feature-pattern controls with semantic FeatureRefIR source identity. #894 remains the selected native RectangularPatternIR slice for `anchored-holes`, but it is blocked behind #898 because the consumer's replay-bound source cut first needs qualification on its standalone Rectangle Extrude target. |
| Shell | complete | yes | unsupported | no | #532 covers the current public shell operation through ShellIR + cardinal FaceSetIR over typed body history; a legacy base is a dependency boundary, not missing Shell semantics. |
| Plastic features: Lip, SnapFit, Boss, Rest | complete | yes | unsupported | no | #544 types all current public Lip/SnapFit/Boss/Rest feature meaning plus absolute/anchored placement; unsupported backend/anchor forms remain backend limitations, not missing feature semantics. |
| Sheet metal | complete | yes | unsupported | no | #554 types the current public sheet rule, base/contour creation, fold, edge flange, hem, path flange and manufacturing perforation history; Mitcad remains a backend gap only. |
| Assemblies, occurrences, relationships | complete | yes | unsupported | no | #555 types reusable definitions, occurrences/pose/grouping, assembly anchors, definition-level exported feature identity and rigid/planar/revolute/as-built relationships; drawings/exploded presentation and configuration tables remain separate families/layers. |

## Outside the core CAD-IR denominator

| Family | Status | Reason |
| --- | --- | --- |
| Drawings and annotations | out-of-scope | Paper/layout/annotation presentation. |
| Appearance and exploded presentation | out-of-scope | Display/presentation state. |
| Execution API and diagnostics | out-of-scope | Compiler/runtime interface concerns. |

## Migration rule

For an IR batch:

1. define generic CAD meaning;
2. normalize unchanged SCPF source into typed IR;
3. prove accepted/rejected boundaries with pure IR tests;
4. preserve stable behavior through typed SolidCraft lowering;
5. require unsupported backends to fail closed;
6. update this inventory.

Mitcad may consume several newly IR-ready capabilities later in one
backend-focused batch with backend tests and native qualification. #532 added generic BodyIR history and ShellIR; #533 completed native feature
PatternIR; #534 completes the public basic closed-profile constructor family;
#544 adds generic within-component FeaturePlacementIR and completes the public
Plastic feature family; #550 completes the current public Hole semantic family,
including BOTTOM placement and degree-typed countersink parameters. #554 then
completes current public Sheet metal semantics through SheetRuleIR,
SketchChainIR and typed sheet history. #555 then introduces AssemblyIR for
reusable definitions, occurrences, placement/grouping, anchors and relationships.
All 20 tracked semantic families now have typed IR and no family is fully
legacy. #560 then completes the support-independent public Sketch entity and
operation graph while reusing the same SketchChainIR. #561 composes that graph
with semantic Sketch support/frame intent, general RegionIR selector semantics
and the current public standalone/attached Extrude contract, moving Regions and
Extrude to complete. #562 then completes the shared public edge-selector
vocabulary and moves Topology/reference selectors, Chamfer and Fillet to complete.
#577 then completes Values/parameters/scalar expressions by typing fixed numeric
power and the existing public cadmath function grammar while keeping physical
roles at typed use sites. #581 then completes Boolean body-operation semantics
as recursive typed BodyIR composition while keeping backend lowering coverage
independent. #586 then completes the current working Revolve semantics by reusing the
completed Sketch graph for the supported standalone profile set, symmetric
sweep and symbolic AxisLine/angle intent without broadening Slot/Text/pattern
compiler behavior. #593 audits the exposed plane/axis vocabulary and confirms
PlaneIR plus AxisLineIR already cover all current public reference geometry;
non-exposed native datum/topology selectors are not counted as missing IR.
#598 then completes the current working Placement/transforms surface with
TranslationIR over typed primitive Boolean bodies while retaining PlacementIR,
FeaturePlacementIR and assembly occurrence pose as distinct semantic layers.
#605 completed the configuration/feature-identity family against the then-current
experimental frontend. #615 reconciles that semantic boundary with the released
v0.26 API: configuration is final-model `.configure(...)` metadata with no
public rule grammar, and scoped `feature(name, suppressed=...)` identity/state
is retained as `NamedFeatureIR` over `FeatureRefIR`. All 20/20 tracked
CAD-semantic families therefore remain complete against the current public
frontend; backend catch-up remains independent and may still fail closed. #758
then extends Mitcad Boolean lowering with the already-qualified standalone
ExtrudeIR tool slice while retaining explicit failure for unsupported Extrude
forms. #767 extends that bounded backend slice to standalone ExtrudeIR targets
and nested target/tool history, with path-local helper bindings and native
SolidCraft/Mitcad geometry parity on `extrude-boolean-stepped`.
#771 then qualifies centered RectangleProfileIR finite extrusion with native
solver dimensions and shared SolidCraft/Mitcad geometry parity on
`rectangle-extrude`.
#775 then qualifies TOP-attached CircleProfileIR finite join through explicit
replay-bound native body/face identity and shared geometry parity on
`round-top-sketch`.
#782 then qualifies the matching TOP-attached CircleProfileIR THROUGH_ALL cut,
preserving Forge negative direction as Mitcad inward `flip: true`, with shared
SolidCraft/Mitcad geometry parity on `attached-circle-through-all`.
#787 then generalizes that same attached Circle/THROUGH_ALL contract to a
primitive `PlacementIR(BoxIR)` target, with shared SolidCraft/Mitcad geometry
parity on `box-attached-circle-through-all`.
#791 then qualifies a fixed PolygonProfileIR on that same Box/TOP/THROUGH_ALL
chain, reusing native point/line Sketch transport and shared geometry parity on
the existing `attached-through-all` owner.
#800 then removes the origin-only CircleProfileIR restriction for fixed centers,
keeps concentric region selection center-relative, and requalifies the existing
`box-attached-circle-through-all` owner with its bore shifted to local X=15 mm.
#804 then removes the analogous origin-only RectangleProfileIR restriction for
fixed centers, keeps the native solver seed and Extrude selector in the authored
local frame, and requalifies the existing `rectangle-extrude` owner at local
center (12, -6) mm.
#815 then composes that fixed-center RectangleProfileIR transport with the
existing replay-bound Box/TOP/THROUGH_ALL cut path and qualifies the new
`box-attached-rectangle-through-all` owner in both SolidCraft and Mitcad.
#821 then generalizes the same replay-bound primitive Box support to positive
finite attached join for the already-qualified Circle/Rectangle profile forms
and qualifies the new `box-attached-rectangle-pad` owner.
#827 then qualifies authored negative finite TOP-attached cut with a finite
native extent, replay-bound participant and inward `flip: true`, and qualifies
the new `box-attached-rectangle-pocket` owner; positive finite TOP distance
remains outward and is not reinterpreted as a cut.
#832 then reuses the already-qualified `bind_parallel_edges` replay topology
contract for equal-distance Z-parallel ChamferIR and qualifies the new
`vertical-edge-chamfer` owner in SolidCraft and Mitcad.
