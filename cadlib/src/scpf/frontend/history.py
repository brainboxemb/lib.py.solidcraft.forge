"""Typed frontend authored-history identity objects."""

from .shape import TypedShape


class ExportedFeatureShape(TypedShape):
    """Expose one authored feature through a reusable component definition."""

    def __init__(self, source, name):
        object.__setattr__(self, "source", source)
        object.__setattr__(self, "name", name)
        super().__init__("exported_feature", (source, name))


def _export_feature_shape(shape, name):
    if (
        not isinstance(name, str)
        or not name.isidentifier()
        or name.startswith("_")
    ):
        raise ValueError("exported feature name must be a public Python identifier")
    return ExportedFeatureShape(shape, name)


__all__ = ["ExportedFeatureShape"]
