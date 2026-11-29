"""Own SolidCraft assembly command and namespacing helpers.

Inputs: semantic assembly lowering values and logical replay references.
Outputs: backend-private command fragments and stable logical namespaces.
Lifecycle: Active SolidCraft backend support owner; it owns no authoring semantics.
"""
import re

from ...compiler.errors import ModelError
from ...frontend.scalars import (
    _NativeExpression,
    command_value,
    _pv as pv,
)

_IDENTIFIER = re.compile(r"\b[A-Za-z_][A-Za-z0-9_]*\b")


def _command_value(value):
    """Lower symbolic dimensions recursively in assembly command parameters."""
    if isinstance(value, dict):
        return {key: _command_value(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_command_value(item) for item in value]
    return command_value(value)


def _command(command_name, **params):
    return {
        "command": command_name,
        "params": _command_value(params),
    }


def _bound_command(command_name, variable, field="occurrence", **params):
    command = _command(command_name, **params)
    command["bind"] = {variable: field}
    return command


def _concrete_joint_reference(reference):
    """Evaluate topology pick coordinates at authoring time.

    SolidCraft 0.30.1 keeps the selected topology associative, but its joint
    origin pick coordinates themselves are numeric. Joint offset/value
    expressions remain symbolic.
    """
    if not isinstance(reference, dict):
        return reference
    result = dict(reference)
    for key in ("point", "face", "circle", "edge", "on", "corner"):
        value = result.get(key)
        if isinstance(value, (list, tuple)):
            result[key] = [pv(item) for item in value]
    return result


def _component_slug(name):
    text = re.sub(r"[^A-Za-z0-9_]+", "_", name).strip("_")
    if not text:
        text = "component"
    if text[0].isdigit():
        text = "_" + text
    return text


def _rewrite_value(value, mapping):
    if isinstance(value, _NativeExpression):
        return _NativeExpression(
            _IDENTIFIER.sub(
                lambda match: mapping.get(match.group(0), match.group(0)),
                value,
            ),
            tuple(mapping.get(name, name) for name in value.parameters),
        )
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        return [_rewrite_value(item, mapping) for item in value]
    if isinstance(value, tuple):
        return [_rewrite_value(item, mapping) for item in value]
    if isinstance(value, dict):
        return {
            key: _rewrite_value(item, mapping)
            for key, item in value.items()
        }
    return value

def _rewrite_replay_value(value, mapping):
    """Rewrite exact replay-variable strings without touching normal text."""
    if isinstance(value, str):
        return mapping.get(value, value)
    if isinstance(value, list):
        return [_rewrite_replay_value(item, mapping) for item in value]
    if isinstance(value, tuple):
        return [_rewrite_replay_value(item, mapping) for item in value]
    if isinstance(value, dict):
        return {
            key: _rewrite_replay_value(item, mapping)
            for key, item in value.items()
        }
    return value

def _rewrite_feature_references(value, mapping):
    """Rewrite only fields that semantically reference a native Sketch."""

    if isinstance(value, list):
        return [_rewrite_feature_references(item, mapping) for item in value]
    if isinstance(value, tuple):
        return [_rewrite_feature_references(item, mapping) for item in value]
    if isinstance(value, dict):
        rewritten = {}
        for key, item in value.items():
            if (
                key in ("sketch", "path_sketch")
                and isinstance(item, str)
            ):
                rewritten[key] = mapping.get(item, item)
            else:
                rewritten[key] = _rewrite_feature_references(item, mapping)
        return rewritten
    return value


def _namespace_commands(
    commands,
    component_name,
    *,
    definition_number,
    external_names=(),
):
    """Namespace component-local parameters, Sketch features and replay variables."""

    external_names = set(external_names)
    prefix = f"d{definition_number}_{_component_slug(component_name)}"

    local_parameter_names = [
        command["params"]["name"]
        for command in commands
        if command["command"] == "parameters.add"
        and command["params"]["name"] not in external_names
    ]
    parameter_mapping = {
        name: f"{prefix}_{name}"
        for name in local_parameter_names
    }

    local_sketch_names = [
        command["params"]["name"]
        for command in commands
        if command["command"] == "sketch.create"
    ]
    duplicate_sketch_names = sorted({
        name
        for name in local_sketch_names
        if local_sketch_names.count(name) > 1
    })
    if duplicate_sketch_names:
        joined = ", ".join(repr(name) for name in duplicate_sketch_names)
        raise ModelError(
            f"component {component_name!r} defines duplicate local Sketch "
            f"feature name(s): {joined}"
        )
    feature_mapping = {
        name: f"{prefix}__{name}"
        for name in local_sketch_names
    }

    replay_names = {
        variable
        for command in commands
        for variable in command.get("bind", {})
    }
    replay_mapping = {
        variable: f"${prefix}_{variable[1:]}"
        for variable in replay_names
    }

    result = []
    for command in commands:
        params = dict(command["params"])
        if command["command"] == "parameters.add":
            if params["name"] in parameter_mapping:
                params["name"] = parameter_mapping[params["name"]]
        else:
            params = _rewrite_value(params, parameter_mapping)

        if command["command"] == "sketch.create":
            params["name"] = feature_mapping[params["name"]]
        params = _rewrite_feature_references(params, feature_mapping)
        params = _rewrite_replay_value(params, replay_mapping)

        namespaced = {
            "command": command["command"],
            "params": params,
        }
        for key, value in command.items():
            if key in ("command", "params"):
                continue
            if key == "bind":
                namespaced["bind"] = {
                    replay_mapping.get(variable, variable):
                    _rewrite_replay_value(spec, replay_mapping)
                    for variable, spec in value.items()
                }
            else:
                namespaced[key] = _rewrite_replay_value(
                    value,
                    replay_mapping,
                )
        result.append(namespaced)
    return result


__all__ = [
    "_command",
    "_bound_command",
    "_component_slug",
    "_namespace_commands",
    "_concrete_joint_reference",
]
