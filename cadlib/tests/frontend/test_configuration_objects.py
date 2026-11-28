"""Configuration authoring ownership and OO -> IR contracts."""

import unittest

from scpf import Box, Parameter, Placement, component
from scpf.configurations import (
    _Configuration as CompatibilityConfiguration,
    _ParameterColumn as CompatibilityParameterColumn,
)
from scpf.frontend.configuration import (
    _Configuration,
    _ParameterColumn,
)
from scpf.ir import ConfigurationIR, ParameterColumnIR, normalize_model


@component
class ConfigBlock:
    width = 30.0
    depth = 20.0
    height = 8.0

    def build(self):
        return Box(self.width, self.depth, self.height)


class ConfigurationObjectTests(unittest.TestCase):
    def test_compatibility_module_exports_frontend_types(self):
        self.assertIs(CompatibilityConfiguration, _Configuration)
        self.assertIs(CompatibilityParameterColumn, _ParameterColumn)
        self.assertEqual(
            _Configuration.__module__,
            "scpf.frontend.configuration",
        )

    def test_shape_configuration_uses_typed_frontend_metadata(self):
        width = Parameter("width", 40)
        design = Box(width, 20, 10).configure(
            active="Small",
            columns=(width,),
            rows={"Small": (40,), "Large": (60,)},
        )

        authored = design._configuration
        self.assertIsInstance(authored, _Configuration)
        self.assertEqual(authored.active, "Small")
        self.assertEqual(authored.columns, (_ParameterColumn("width"),))

        semantic = normalize_model(design).configuration
        self.assertIsInstance(semantic, ConfigurationIR)
        self.assertEqual(semantic.columns, (ParameterColumnIR("width"),))

    def test_component_and_assembly_use_same_configuration_owner(self):
        first = ConfigBlock(name="left")
        width = dict(first.definition.parameters)["width"]
        parameter = Parameter("assembly_width", width)

        configured_component = first.configure(
            active="A",
            columns=(parameter,),
            rows={"A": (width,), "B": (width + 5,)},
        )
        self.assertIsInstance(configured_component._configuration, _Configuration)

        second = first.copy(
            name="right",
            placement=Placement(x=60),
        )
        assembly = first + second
        configured_assembly = assembly.configure(
            active="A",
            columns=(parameter,),
            rows={"A": (width,), "B": (width + 10,)},
        )
        self.assertIsInstance(configured_assembly._configuration, _Configuration)


if __name__ == "__main__":
    unittest.main()
