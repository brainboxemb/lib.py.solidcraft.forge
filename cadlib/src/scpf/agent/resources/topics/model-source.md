# Model source

The maintained artifact is normally `scpf/model.py`.

A root model class provides `build()` and is instantiated once at module
scope. `build()` returns the final Shape, occurrence or Assembly.

Prefer explicit imports from `scpf` in newly maintained source. The runner may
supply compatibility globals for older examples, but source that imports what
it uses is easier to review outside the runner.

Lower-case numeric class fields become candidate editable model parameters.
Leading-underscore fields are build-time/private inputs. Upper-case fields are
ordinary fixed class constants.

Do not add `main()`, `show()` or handwritten backend command JSON unless a
separate host workflow explicitly requires them.

For reusable parts, use `@component`; for reusable assemblies use
`@assembly`. Application-level presentation/configuration belongs at the
final design owner rather than being pushed into a reusable part merely for one
consumer.
