"""Own typed final-model configuration authoring metadata.

Inputs: frontend configuration columns, rows, feature references and model state.
Outputs: backend-neutral configuration authoring values for semantic normalization.
Lifecycle: Active frontend owner.
"""

from dataclasses import dataclass
from math import isfinite

from .scalars import Parameter, number_text
from .shape import Shape, _FeatureHandle


@dataclass(frozen=True)
class _ParameterColumn:
    name: str


@dataclass(frozen=True)
class _SuppressionColumn:
    feature: object


@dataclass(frozen=True)
class _ParameterDrive:
    name: str
    parameter: str
    expression: str


@dataclass(frozen=True)
class _Configuration:
    active: str
    columns: tuple
    rows: tuple
    drives: tuple = ()


def _configuration_column(value):
    """Normalize one public configuration target to private typed metadata."""
    if isinstance(value, Parameter):
        return _ParameterColumn(value.name)

    from .model_components import _ComponentFeatureReference
    if isinstance(value, _FeatureHandle):
        return _SuppressionColumn(value.shape)
    if isinstance(value, (Shape, _ComponentFeatureReference)):
        return _SuppressionColumn(value)

    raise TypeError(
        "configuration columns must contain Parameter or authored feature handles"
    )


def _configure_model(design, *, active, columns, rows, drives=None):
    """Attach one configuration definition to an already-built final model."""
    from .model_assembly import Assembly
    from .model_components import ModelInstance

    if not isinstance(design, (Shape, ModelInstance, Assembly)):
        raise TypeError(
            "configure() requires a final Shape, component occurrence or Assembly"
        )
    if getattr(design, "_configuration", None) is not None:
        raise ValueError("final model already has a configuration")

    try:
        columns = tuple(columns)
    except TypeError as exc:
        raise TypeError("configuration columns must be iterable") from exc
    if not columns:
        raise ValueError("configure() requires at least one column")

    normalized_columns = tuple(_configuration_column(value) for value in columns)
    keys = [
        ("param", column.name)
        if isinstance(column, _ParameterColumn)
        else ("feature", id(column.feature))
        for column in normalized_columns
    ]
    if len(set(keys)) != len(keys):
        raise ValueError("duplicate configuration column")

    if not isinstance(rows, dict) or not rows:
        raise ValueError("configure() requires an ordered mapping of named rows")

    normalized_rows = []
    for name, cells in rows.items():
        if not isinstance(name, str) or not name.strip() or name != name.strip():
            raise ValueError("configuration row names must be non-empty text")
        try:
            cells = tuple(cells)
        except TypeError as exc:
            raise TypeError(
                f"configuration {name!r} cells must be iterable"
            ) from exc
        if len(cells) != len(normalized_columns):
            raise ValueError(f"configuration {name!r} has the wrong cell count")

        converted = []
        for column, cell in zip(normalized_columns, cells):
            if isinstance(column, _SuppressionColumn):
                if not isinstance(cell, bool):
                    raise TypeError("suppression cells must be bool")
                converted.append("true" if cell else "false")
            elif isinstance(cell, str) and cell.strip():
                converted.append(cell)
            elif (
                isinstance(cell, (int, float))
                and not isinstance(cell, bool)
                and isfinite(cell)
            ):
                converted.append(number_text(cell))
            else:
                raise TypeError(
                    "parameter cells require a finite number or expression"
                )
        normalized_rows.append((name, tuple(converted)))

    if active not in rows:
        raise ValueError("active configuration must name a declared row")

    if drives is None:
        drives = {}
    if not isinstance(drives, dict):
        raise TypeError("configuration drives must be a mapping")

    parameter_columns = {
        column.name
        for column in normalized_columns
        if isinstance(column, _ParameterColumn)
    }
    normalized_drives = []
    driven_parameters = set()
    for drive_name, drive in drives.items():
        if (
            not isinstance(drive_name, str)
            or not drive_name.strip()
            or drive_name != drive_name.strip()
        ):
            raise ValueError("configuration drive names must be non-empty text")
        if (
            not isinstance(drive, (tuple, list))
            or len(drive) != 2
        ):
            raise TypeError(
                "configuration drive values must be (Parameter, value) pairs"
            )
        parameter, value = drive
        if not isinstance(parameter, Parameter):
            raise TypeError("configuration drive target must be a Parameter")
        if parameter.name not in parameter_columns:
            raise ValueError(
                "configuration drive target must also be a parameter column"
            )
        if parameter.name in driven_parameters:
            raise ValueError("a parameter may be driven by only one checkbox")
        driven_parameters.add(parameter.name)

        if isinstance(value, str) and value.strip():
            expression = value
        elif (
            isinstance(value, (int, float))
            and not isinstance(value, bool)
            and isfinite(value)
        ):
            expression = number_text(value)
        else:
            raise TypeError(
                "configuration drive value requires a finite number or expression"
            )
        normalized_drives.append(
            _ParameterDrive(
                name=drive_name,
                parameter=parameter.name,
                expression=expression,
            )
        )

    configuration = _Configuration(
        active=active,
        columns=normalized_columns,
        rows=tuple(normalized_rows),
        drives=tuple(normalized_drives),
    )
    object.__setattr__(design, "_configuration", configuration)
    return design



__all__ = [
    "_ParameterColumn",
    "_SuppressionColumn",
    "_ParameterDrive",
    "_Configuration",
    "_configuration_column",
    "_configure_model",
]
