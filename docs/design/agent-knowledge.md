# Forge agent knowledge contract

Status: **proposal for #639; implementation requires explicit approval**

## Problem

Forge owns the public SCPF modeling language, but the current MCP consumer owns
the `forge-modeling` skill and reconstructs Forge authoring knowledge from a
mixture of MCP-local prose, a checked-out Forge tree and runtime introspection.

That boundary has drifted:

- the released MCP knowledge layer is pinned to Forge 0.25.0 while Forge is now
  released as 0.28.0;
- MCP-local `forge-modeling/SKILL.md` can change independently from the Forge
  release whose API it teaches;
- exact API lookup accepts only `scpf.__all__` roots, while Forge's public
  authoring vocabulary also contains conceptual owners such as
  `Occurrence.copy` and `Assembly.with_anchor`;
- the human site API manifest, broad `docs/api.md`, examples and runtime
  introspection are useful sources, but together they are not one intentional
  progressive agent contract.

The fix is ownership, not a version bump.

## Ownership

Forge owns:

1. the `forge-modeling` skill;
2. concise authoring topics used by that skill;
3. the machine-readable public authoring API registry;
4. mapping from public conceptual names to implementation objects;
5. exact release version/fingerprint information for that knowledge;
6. tests that the packaged knowledge agrees with the public implementation.

MCP owns:

1. MCP transport and discovery tools;
2. workspace read/write policy;
3. SolidCraft operation/control skills;
4. the SolidCraft-to-Forge workflow orchestration;
5. thin exposure of Forge-owned knowledge from the installed Forge release.

MCP must not patch Forge skill text, maintain an alternate SCPF API catalog, or
hard-code one Forge release as the implementation of the knowledge contract.

## Distribution

The core agent knowledge ships **inside the `scpf` Python distribution** so
the installed Forge package and the skill/API knowledge cannot select different
releases.

Proposed package ownership:

```text
cadlib/src/scpf/agent/
    __init__.py
    knowledge.py
    resources/
        index.json
        skills/
            forge-modeling/
                SKILL.md
        topics/
            model-source.md
            parameters.md
            geometry.md
            sketches.md
            features.md
            assemblies.md
            configurations.md
            sheet-metal.md
            drawings.md
```

The exact names may be refined during implementation, but the package boundary
is intentional. These files are package data and are present in wheels and
editable installs.

Examples from `models/<id>/scpf/model.py` remain repository evidence, not
duplicated package data. A configured source checkout may expose them as an
optional second layer, but the core skill and API lookup do not require a Git
checkout.

## Progressive skill

The Forge-owned `forge-modeling/SKILL.md` is small. It teaches:

- maintained source is `scpf/model.py`;
- parameter intent and symbolic relationships;
- coordinates/anchors/faces at a conceptual level;
- Shape/history composition at a conceptual level;
- the compile/verify loop;
- how to request more knowledge.

It must **not** require loading the whole API document or cheatsheet before the
first write.

Expected routing:

1. read `forge-modeling/SKILL.md`;
2. read one focused topic only when the task needs it;
3. use exact API lookup for unfamiliar symbols/methods;
4. inspect one qualified example only when semantics remain unclear.

The skill contains one deliberately neutral source-contract example. It must not
contain the geometry used by independent authoring acceptance.

## Machine-readable API contract

Forge exposes an agent/tooling API separate from the public modeling namespace.
The modeling `scpf.__all__` contract remains unchanged.

Conceptual interface:

```python
from scpf.agent import knowledge

knowledge.index()
knowledge.read("skills/forge-modeling/SKILL.md")
knowledge.read("topics/assemblies.md")
knowledge.api_index()
knowledge.api_lookup("Shape.fillet")
knowledge.api_lookup("Occurrence.attach")
knowledge.api_lookup("Assembly.with_anchor")
```

Responses include a schema version and installed Forge version.

### API index

`api_index()` is a compact discovery surface. It reports:

- exported modeling names;
- public conceptual owners;
- available members;
- topic classification;
- aliases where useful;
- an API fingerprint.

It does not dump every docstring by default.

### Exact lookup

`api_lookup(name)` returns the exact reviewed contract for one symbol/member:

- public name;
- current signature derived from the implementation;
- concise summary;
- use-when guidance;
- limits/failure boundary;
- relevant topic/reference ids;
- installed Forge version.

Signatures are not hand-copied into MCP.

### Conceptual owner registry

Forge maintains the mapping between public authoring vocabulary and
implementation ownership, for example:

```text
Occurrence -> frontend.model_components.ModelInstance
Assembly   -> frontend.model_assembly.Assembly
```

The registry is necessary because agent-facing public vocabulary is not
identical to `scpf.__all__` or implementation class names.

The registry must fail closed if a declared symbol/member cannot be resolved.

## Source of descriptive semantics

Do not make raw reflection the normal documentation source.

- Python implementation provides exact signatures and existence.
- Forge-owned reviewed records provide summary/use-when/limits/topic metadata.
- Public docstrings may supply or validate concise text where they already
  follow the same contract.
- The human website manifest remains a separate presentation source for now;
  #639 does not depend on website restructuring #458.

Implementation should avoid maintaining the same signature in two authored
files.

## MCP consumption

After Forge publishes this contract, MCP #113 changes to a thin adapter:

```text
skill_list/reference
       |
       v
installed scpf.agent.knowledge
       |
       +-- Forge-owned skill/topics
       +-- Forge-owned API registry + live signatures
```

MCP may still expose repository examples from the exact configured checkout,
but it no longer owns `forge-modeling` text or Forge API semantics.

The MCP compatibility layer validates that the installed `scpf` package
supports the agent-knowledge schema it expects. It should not encode
`FORGE_VERSION = "0.xx.0"` as the normal knowledge implementation.

## SolidCraft separation

`solidcraft-control` remains MCP/runtime-owned. SolidCraft command reference
versioning is therefore not part of Forge's modeling skill and does not belong
in the Forge authoring knowledge payload.

This also removes the current accidental path where Forge modeling references
can expose a SolidCraft 0.49 command document while the qualified runtime is
0.50.0. MCP #95 remains a separate runtime-documentation problem.

## Qualification

Forge must prove:

1. packaged skill/topics are present in the built distribution;
2. every API registry target resolves against the implementation;
3. current signatures are derived correctly;
4. conceptual aliases such as `Occurrence` and `Assembly` resolve;
5. removed/renamed members fail the knowledge build/tests;
6. skill/topic references resolve;
7. all complete examples embedded in the knowledge compile;
8. the index and exact lookup remain bounded in payload size.

MCP must prove:

1. it serves the Forge-owned skill without modifying it;
2. reported Forge version equals the installed package version;
3. exact API lookup works for exports and conceptual owners;
4. independent authoring does not preload broad references;
5. a fresh task not present as a worked skill example is authored, compiled,
   applied and verified successfully.

## Migration

1. Approve this design.
2. Implement Forge package resources + agent knowledge API on `dev`.
3. Qualify and release Forge.
4. Update MCP #113 to consume that released contract.
5. Remove MCP-local `forge-modeling/SKILL.md`, Forge API reconstruction and
   hard-coded Forge knowledge version.
6. Run independent Windows authoring acceptance.
7. Reconcile MCP #53: compatibility metadata may record qualified Forge/MCP
   combinations, but it must not become a second API documentation source.

No Mitcad/exp work and no public CAD modeling behavior changes are part of
#639.
