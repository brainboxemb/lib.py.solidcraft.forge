# Python coding style

Forge follows the [Google Python Style Guide](https://google.github.io/styleguide/pyguide.html)
as its general Python style baseline. PEP 8 and PEP 257 remain the underlying
language conventions. This document contains only Forge-specific additions and
exceptions; do not copy the external guide into this repository.

Architecture and ownership rules in `docs/architecture.md` take precedence
when a generic style preference would blur a Forge layer boundary.

## Module documentation

An active implementation-owner module starts with a concise module docstring
that explains the module as an ownership boundary, not just its filename.

The header should make these points clear:

- **Purpose / owner** — the domain or semantic responsibility owned here.
- **Inputs** — the layer or typed values this module may consume.
- **Outputs / non-responsibilities** — what it produces and what belongs to
  another layer.
- **Lifecycle** — active owner, compatibility facade, or legacy-retirement
  code where that distinction matters.

Use natural prose. The static guard checks for meaningful documentation and
lifecycle intent; it must not force identical boilerplate into every file.

Package markers, tiny re-export facades and generated/reference-only modules
may use a shorter header when they do not own implementation behavior.

## Definition order

Forge modules are read from domain contract toward implementation detail.
Prefer this order:

1. module docstring;
2. imports;
3. constants and definition-time support values/types;
4. public or primary domain classes;
5. public functions and constructors;
6. internal classes;
7. internal helper functions;
8. `__all__`.

This is a Forge readability and ownership convention, not a Pylint or PEP 8
requirement.

An underscore does not automatically move an important typed domain class to
the bottom. Internal domain types may remain beside the public domain model
when that makes ownership clearer.

A helper may appear before the public/domain section when Python
definition-time semantics require it. Merely calling a helper from a method is
not such a requirement: global names used by method bodies are resolved when
the method executes.

Avoid opening an owner module with a large procedural helper layer when the
module's actual domain objects appear only later. Prefer giving geometry,
placement, state and other domain behavior an explicit typed owner.

For fluent authoring, do not add a pass-through factory whose only job is
`Shape.method() -> _helper() -> TypedDomainObject(...)`. Let the fluent
`Shape` method construct the typed domain object directly and let that object
own the invariants required for a valid instance. Keep a private function only
when it owns a real reusable service/algorithm spanning multiple domain types,
such as cross-object placement/alignment or configuration orchestration.

## Public and internal API

Use the normal Python underscore convention for implementation-only names.
Public API exposure is still governed by the reviewed `scpf` facade and
`__all__`; source ordering does not itself make a name public.

Do not expose a helper merely to satisfy tests or to avoid a proper domain
owner. Compatibility exports should point to the canonical owner rather than
reimplementing behavior in a facade.

## Linting and formatting

Use general linting/type/format tooling for normal Python quality. Do not bend
Pylint, Ruff, Black or import tooling into enforcing Forge architecture rules
they do not model.

Forge-specific ownership constraints belong in small AST/static tests next to
the package tests. Such checks should fail closed on missing ownership
documentation but avoid brittle exact-text or exact-line-order enforcement.

Suppressions for lint/type/static checks should be narrow and explain why the
exception is structurally necessary.

## Refactoring rule

Style cleanup must not silently become behavior change. When a file exposes a
larger architecture problem — for example procedural geometry math that should
belong to typed bounds/placement objects — track and implement that as its own
logical change rather than hiding it inside documentation churn.
