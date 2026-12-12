from pathlib import Path
import tempfile
import unittest

from scpf import (
    Anchor, Axis, Box, Circle2D, Cylinder, Depth, Sketch,
    compile_model, feature, run_script,
)


class NamedFeatureTests(unittest.TestCase):
    def test_scope_names_one_history_feature_and_sets_initial_state(self):
        body = Box(40, 30, 10)
        with feature("installed", suppressed=True) as installed:
            body = body - Cylinder(d=8, h=20)

        self.assertEqual(body._feature_name, "installed")
        self.assertTrue(body._feature_suppressed)
        self.assertFalse(hasattr(body, "kind"))
        self.assertFalse(hasattr(body, "data"))
        self.assertIs(installed.shape, body)

        body.configure(
            active="Free",
            columns=(installed,),
            rows={
                "Free": (True,),
                "Installed": (False,),
            },
        )
        commands = compile_model(body, "Clamp")["commands"]

        cut = next(
            command
            for command in commands
            if command["command"] == "solid.cylinder"
            and command["params"].get("operation") == "cut"
        )
        self.assertEqual(cut["bind"]["$feature_installed_name"], "name")
        self.assertEqual(cut["bind"]["$config_name_1"], "name")

        initial = next(
            command
            for command in commands
            if command["command"] == "timeline.suppress"
        )
        self.assertEqual(
            initial["params"],
            {
                "features": ["$feature_installed_name"],
                "suppressed": True,
            },
        )

        rows = [
            command
            for command in commands
            if command["command"] == "config.row"
        ]
        self.assertTrue(any(
            row["params"].get("values") == {"suppress:$config_name_1": "true"}
            for row in rows
        ))
        self.assertTrue(any(
            row["params"].get("values") == {"suppress:$config_name_1": "false"}
            for row in rows
        ))

    def test_second_sketch_drives_one_suppressible_later_feature(self):
        body = Box(30, 20, 10)

        with Sketch(
            name="InstalledSketch",
            on=body,
            parent=Anchor.TOP,
        ) as installed_sketch:
            Circle2D(d=8)

        with feature("installed", suppressed=True) as installed:
            body = body - installed_sketch.extrude(Depth.THROUGH_ALL)

        body.configure(
            active="Normal",
            columns=(installed,),
            rows={"Normal": (True,)},
        )
        commands = compile_model(body, "Clamp")["commands"]

        sketch_index = next(
            index
            for index, command in enumerate(commands)
            if command["command"] == "sketch.create"
            and command["params"].get("name") == "InstalledSketch"
        )
        cut_index = next(
            index
            for index, command in enumerate(commands)
            if command["command"] == "solid.extrude"
            and command["params"].get("operation") == "cut"
        )
        self.assertLess(sketch_index, cut_index)

        cut = commands[cut_index]
        self.assertEqual(
            cut["bind"]["$feature_installed_name"],
            "name",
        )
        self.assertEqual(cut["bind"]["$config_name_1"], "name")

        suppression = [
            command
            for command in commands
            if command["command"] == "timeline.suppress"
        ]
        self.assertEqual(len(suppression), 1)
        self.assertEqual(
            suppression[0]["params"],
            {
                "features": ["$feature_installed_name"],
                "suppressed": True,
            },
        )

        configured = next(
            command
            for command in commands
            if command["command"] == "config.configure"
        )
        self.assertEqual(
            configured["params"]["features"],
            ["$config_name_1"],
        )
        self.assertFalse(any(
            command["command"] == "timeline.suppress"
            and "InstalledSketch" in command["params"].get("features", [])
            for command in commands
        ))

    def test_compound_transform_is_one_suppressible_history_feature(self):
        body = Box(40, 12, 10)
        with feature("installed_position", suppressed=True) as installed:
            body = body.transform(
                translate=(30, 20, 5),
                axis=Axis.Z,
                angle=30,
                origin=(0, 0, 0),
            )
        body.configure(
            active="Normal",
            columns=(installed,),
            rows={"Normal": (True,)},
        )
        commands = compile_model(body, "Panel")["commands"]
        moves = [c for c in commands if c["command"] == "solid.move"]
        self.assertEqual(len(moves), 1)
        move = moves[0]
        self.assertEqual(move["params"]["translate"], [30, 20, 5])
        self.assertEqual(move["params"]["axis"], [0.0, 0.0, 1.0])
        self.assertEqual(move["params"]["angle"], "30 deg")
        self.assertEqual(move["params"]["origin"], [0, 0, 0])
        self.assertEqual(
            move["bind"]["$feature_installed_position_name"], "name"
        )
        self.assertEqual(move["bind"]["$config_name_1"], "name")
        suppressions = [
            c for c in commands if c["command"] == "timeline.suppress"
        ]
        self.assertEqual(len(suppressions), 1)
        self.assertTrue(suppressions[0]["params"]["suppressed"])
        rows = [c["params"] for c in commands if c["command"] == "config.row"]
        self.assertTrue(any(
            row.get("name") == "Normal"
            and row.get("values") == {"suppress:$config_name_1": "true"}
            for row in rows
        ))

    def test_transform_requires_real_finite_rigid_motion(self):
        body = Box(10, 10, 10)
        with self.assertRaisesRegex(ValueError, "non-zero"):
            body.transform()
        with self.assertRaisesRegex(ValueError, "Axis.X"):
            body.transform(translate=(1, 0, 0), axis="Q")
        with self.assertRaisesRegex(ValueError, "XYZ"):
            body.transform(translate=(1, 2))
    def test_scope_requires_public_name_boolean_state_and_one_history_step(self):
        with self.assertRaisesRegex(ValueError, "public Python identifier"):
            feature("_installed")
        with self.assertRaisesRegex(TypeError, "True or False"):
            feature("installed", suppressed=1)

        body = Box(40, 30, 10)
        with self.assertRaisesRegex(ValueError, "exactly one CAD history feature"):
            with feature("too_much"):
                body = body - Cylinder(d=8, h=20)
                body = body - Cylinder(d=4, h=20)

        with self.assertRaisesRegex(ValueError, "exactly one terminal Shape"):
            with feature("ambiguous"):
                Cylinder(d=8, h=20)
                Cylinder(d=4, h=20)

    def test_feature_scopes_cannot_nest(self):
        with feature("outer"):
            with self.assertRaisesRegex(RuntimeError, "cannot be nested"):
                with feature("inner"):
                    Cylinder(d=4, h=10)
            Cylinder(d=8, h=20)

    def test_reusable_component_exports_scoped_feature_for_parent_config(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "model.py"
            path.write_text(
                "from scpf import *\n"
                "@component\n"
                "class Coupler:\n"
                "    def build(self):\n"
                "        body = Box(40, 24, 12, anchor=Anchor.BOTTOM)\n"
                "        with feature('panel_pin', suppressed=True):\n"
                "            body = body - Hole(d=5).at(0, 0, 12)\n"
                "        return body\n"
                "class Model:\n"
                "    def build(self):\n"
                "        child = Coupler()\n"
                "        child.configure(\n"
                "            active='Medium',\n"
                "            columns=(child.feature('panel_pin'),),\n"
                "            rows={\n"
                "                'Medium': (True,),\n"
                "                'Large': (False,),\n"
                "            },\n"
                "        )\n"
                "        return child\n"
                "Model()\n",
                encoding="utf-8",
            )

            commands = run_script(path)["commands"]

        hole = next(
            command
            for command in commands
            if command["command"] == "solid.hole"
        )
        feature_bindings = [
            variable
            for variable, field in hole.get("bind", {}).items()
            if "feature_panel_pin_name" in variable and field == "name"
        ]
        self.assertEqual(len(feature_bindings), 1)
        self.assertIn("$config_name_1", hole.get("bind", {}))

        initial = next(
            command
            for command in commands
            if command["command"] == "timeline.suppress"
        )
        self.assertTrue(initial["params"]["suppressed"])
        self.assertEqual(len(initial["params"]["features"]), 1)
        self.assertIn("feature_panel_pin_name", initial["params"]["features"][0])


    def test_colored_reusable_revolve_feature_binds_the_original_cut(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "model.py"
            path.write_text(
                "from scpf import *\n"
                "@component\n"
                "class Coupler:\n"
                "    def build(self):\n"
                "        body = Box(40, 24, 20) + Cylinder(d=8, h=20).at(-10, 0, 0)\n"
                "        with Sketch(name='Stepped passage', plane='XY', offset=3) as profile:\n"
                "            Polygon2D([(8, -12), (10, -12), (10, 12), (8, 12)], plane='XY')\n"
                "        with feature('panel_pin', suppressed=True):\n"
                "            body = body - profile.revolve(axis=AxisLine(Axis.Y, origin=(8, 0, 3)))\n"
                "        body = body - Cylinder(d=3, h=30).at(-8, 0, 0)\n"
                "        return body.with_appearance('#B80D0A')\n"
                "class Model:\n"
                "    def build(self):\n"
                "        child = Coupler()\n"
                "        child.configure(active='Medium', columns=(child.feature('panel_pin'),),\n"
                "                        rows={'Medium': (True,), 'Large': (False,)})\n"
                "        return child\n"
                "Model()\n",
                encoding="utf-8",
            )
            commands = run_script(path)["commands"]

        revolve = [c for c in commands if c["command"] == "solid.revolve"]
        self.assertEqual(len(revolve), 1)
        self.assertEqual(revolve[0]["params"]["operation"], "cut")
        self.assertEqual(revolve[0]["bind"]["$config_name_1"], "name")
        feature_names = [
            key for key, value in revolve[0]["bind"].items()
            if "feature_panel_pin_name" in key and value == "name"
        ]
        self.assertEqual(len(feature_names), 1)
        self.assertEqual(
            [c["params"] for c in commands if c["command"] == "timeline.suppress"],
            [{"features": feature_names, "suppressed": True}],
        )
        self.assertEqual(
            [c["params"]["color"] for c in commands if c["command"] == "appearance.assign"],
            ["#B80D0A"],
        )
        self.assertTrue(any(
            c["command"] == "config.row"
            and c["params"].get("name") == "Large"
            and c["params"].get("values") == {"suppress:$config_name_1": "false"}
            for c in commands
        ))
        self.assertEqual(
            [c["command"] for c in commands if "$config_name_1" in c.get("bind", {})],
            ["solid.revolve"],
        )


if __name__ == "__main__":
    unittest.main()
