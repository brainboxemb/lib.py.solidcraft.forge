"""Forge-owned agent knowledge must stay release-matched to the public API."""
import json
import unittest
from unittest.mock import patch

import scpf
from scpf.agent import knowledge


class AgentKnowledgeTests(unittest.TestCase):
    def test_index_is_small_and_points_to_progressive_resources(self):
        with patch("scpf.agent.knowledge.package_version", return_value="0.28.0"):
            row = knowledge.index()
        self.assertEqual(row["schema"], 1)
        self.assertEqual(row["forge_version"], "0.28.0")
        self.assertEqual(row["skill"]["name"], "forge-modeling")
        self.assertEqual(
            row["skill"]["path"],
            "skills/forge-modeling/SKILL.md",
        )
        self.assertGreaterEqual(len(row["topics"]), 8)
        self.assertLess(len(json.dumps(row)), 8000)

    def test_skill_is_packaged_and_does_not_require_broad_preload(self):
        row = knowledge.read("skills/forge-modeling/SKILL.md")
        self.assertIn("# Forge modeling", row["content"])
        self.assertIn("Do **not** load the entire API", row["content"])
        self.assertNotIn("references/api.md", row["content"])
        self.assertNotIn("references/cheatsheet.yml", row["content"])
        self.assertLess(len(row["content"]), 12000)

    def test_every_exported_modeling_name_has_exact_lookup(self):
        for name in scpf.__all__:
            with self.subTest(name=name):
                row = knowledge.api_lookup(name)
                self.assertEqual(row["name"], name)
                self.assertEqual(row["forge_version"], knowledge.package_version())

    def test_conceptual_occurrence_and_assembly_members_resolve(self):
        occurrence = knowledge.api_lookup("Occurrence.attach")
        self.assertEqual(occurrence["topic"], "assemblies")
        self.assertIn("target", occurrence["signature"])
        self.assertIn("as_built", occurrence["signature"])
        self.assertIn("kind", occurrence["signature"])

        assembly = knowledge.api_lookup("Assembly.with_anchor")
        self.assertEqual(assembly["topic"], "assemblies")
        self.assertIn("target", assembly["signature"])
        self.assertIn("reference", assembly["signature"])

        concept = knowledge.api_lookup("Occurrence")
        self.assertIsNone(concept["signature"])
        self.assertIn("attach", concept["members"])
        self.assertIn("copy", concept["members"])

    def test_enum_members_and_top_level_aliases_resolve(self):
        member = knowledge.api_lookup("Anchor.TOP")
        self.assertEqual(member["kind"], "enum-member")
        self.assertEqual(member["value"], "top")

        alias = knowledge.api_lookup("TOP")
        self.assertEqual(alias["kind"], "alias")
        self.assertEqual(alias["alias_of"], "Anchor.TOP")

    def test_api_index_validates_registry_and_has_stable_fingerprint_shape(self):
        row = knowledge.api_index()
        self.assertEqual(row["schema"], 1)
        self.assertEqual(set(row["exports"]), set(scpf.__all__))
        self.assertEqual(len(row["fingerprint"]), 64)
        self.assertEqual(set(row["fingerprint"]) <= set("0123456789abcdef"), True)
        names = {item["name"] for item in row["entries"]}
        self.assertIn("Box", names)
        self.assertIn("Shape", names)
        self.assertIn("Occurrence", names)
        self.assertIn("Assembly", names)
        self.assertLess(len(json.dumps(row)), 30000)

    def test_unknown_or_unsafe_resource_and_api_names_fail_closed(self):
        for path in ("../api.json", "/api.json", "topics/missing.md"):
            with self.subTest(path=path):
                with self.assertRaises(knowledge.KnowledgeError):
                    knowledge.read(path)

        for name in ("ModelInstance", "_private", "Shape._kind", "Nope.method"):
            with self.subTest(name=name):
                with self.assertRaises(knowledge.KnowledgeError):
                    knowledge.api_lookup(name)


if __name__ == "__main__":
    unittest.main()
