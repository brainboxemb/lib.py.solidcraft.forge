# Configuration API design

Status: v0.25 consumer-acceptance repair in progress  
Tracking: #444, #506

Forge configuration belongs to the **final model**.

The public operation is deliberately small:

~~~python
model.configure(
    active="Small",
    columns=(...),
    rows={...},
)
~~~

There is no public configuration wrapper object.

## Two configuration target types

A configuration column is an existing semantic handle:

- a `Parameter` means a parameter-value column;
- an authored Shape/feature handle means native feature suppression.

Do not turn a parameter-driven consumer state into a synthetic suppression
feature, and do not replace a real history toggle with a fake boolean parameter.

### Parameter-driven state

The HUB75 tube-clamp is the concrete consumer example for one independent
parameter drive.

The physical model remains one ordinary parametric Sketch + Extrude. One
dimensionless state parameter fans out through normal expressions:

~~~python
installed = Parameter("installed", 0)

bore = 9.6 + installed * 0.4
opening = 90 + installed * 9
~~~

The final configuration stores the Free/base value in its ordinary row and adds
one independent checkbox that drives only that existing Parameter:

~~~python
clamp.configure(
    active="Normal",
    columns=(installed,),
    rows={
        "Normal": (0,),
    },
    drives={
        "Installed": (installed, 1),
    },
)
~~~

The checkbox is independent from the row axis. Disabling it restores the active
row's value. Enabling it drives `installed = 1`; all dependent Sketch
expressions recompute natively.

This is not a deformation API and it does not duplicate Free/Installed rows.

### Named history feature

When the consumer really owns one history operation that rows must suppress,
name that operation directly:

~~~python
with feature("panel_pin", suppressed=True):
    body = body - Hole(d=5).at(0, 0, self.HEIGHT)

return body
~~~

For a reusable component, the scope name becomes component-definition identity.
The final model refers to it with:

~~~python
coupler.feature("panel_pin")
~~~

and configures it normally:

~~~python
model.configure(
    active="Medium",
    columns=(
        self.coupler_width,
        right.feature("panel_pin"),
    ),
    rows={
        "Small": ("30 mm", True),
        "Medium": ("40 mm", True),
        "Large": ("40 mm", False),
    },
)
~~~

The boolean cells are suppression values: `True` suppresses the feature and
`False` enables it.

## `feature(...)` scope contract

`feature(name, suppressed=False)` gives exactly **one authored CAD history
operation** stable Forge identity.

Rules:

- helper Sketch/profile construction belongs outside the scope;
- the scope must finish with exactly one terminal Shape;
- that result must represent exactly one CAD history operation;
- scopes do not nest;
- `suppressed=True` sets the initial native history state;
- `suppressed=False` leaves the newly authored feature active;
- a reusable component automatically exposes the scoped name through
  `occurrence.feature(name)`;
- the name is Forge identity, not a SolidCraft history id or browser label.

For a direct final Shape, the context handle may itself be used as the
configuration column:

~~~python
with feature("panel_pin_pass_through") as pass_through:
    model = panel - profile.revolve(axis=axis)

model.configure(
    active="Cut",
    columns=(pass_through,),
    rows={
        "Cut": (False,),
        "Suppressed": (True,),
    },
)
~~~

`Shape.export_feature(name)` remains the lower-level compatibility path for an
already-authored feature Shape. New consumer code that needs a named initial
history state should prefer the scoped `feature(...)` contract.

## Final-model ownership

Configuration is attached only after the model has been composed. A reusable
component owns its geometry, parameters and named history features; it does not
own application/document row selection.

This keeps reusable geometry separate from final-model presentation and state.

## Removed configuration vocabulary

The v0.25 API does not expose:

~~~text
Configure(...)
Param(...)
Suppress(...)
ConfigRule(...)
Always()
DriveParameter(...)
State(...)
Toggle(...)
Bind(...)
~~~

Raw backend rule objects remain private. The public `drives={...}` mapping is
semantic final-model intent: a named independent checkbox drives one existing
configured Parameter to one authored value. Callers never author
`config.rule`, conditions, effects or native ids.

## Evidence boundary

Backend probes and consumer probes are different evidence.

A small probe may intentionally use synthetic geometry to isolate native
suppression, replay binding or saved-row behavior. That probe proves only that
mechanism. The motivating public API is not accepted until a consumer-faithful
case proves the actual semantic use.

For #506:

- `configuration-installed-feature` remains focused backend evidence;
- `configuration-child-feature` proves reusable child feature identity;
- `shifted-axis-revolve` proves one real stepped panel-pin-style history cut;
- the retained HUB75 clamp source remains parameter configuration and is not
  rewritten as a suppression feature.

## Compiler boundary

The normal `dev` API remains semantic and backend-neutral. Experimental typed
IR evolution stays on `exp`; SolidCraft command vocabulary does not become
public Forge API merely because the normal backend uses it internally.
