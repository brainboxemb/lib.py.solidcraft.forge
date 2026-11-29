# Configurations

Configuration is final-design state, not an excuse to duplicate geometry.

Use the reviewed `configure(...)` contract on the final model/assembly.
Configuration columns reference semantic Forge state such as named features or
parameters; rows provide the intended combinations.

Named feature identity should come from `feature(...)` or the supported
feature-export path, then be referenced through the public object that owns it.

Parameter drives are deliberately bounded. Use exact API lookup before assuming
that an arbitrary expression, suppression rule or backend configuration concept
is supported.

Keep component defaults reusable. Assembly/application policy decides which
configuration rows are presented for a particular final design.

Configuration claims require native state-switch evidence where the contract
promises editable persisted configuration.
