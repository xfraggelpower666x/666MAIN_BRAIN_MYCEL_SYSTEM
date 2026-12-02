"""Prüft die additiven Musikquellbindungen; keine Provider- oder Host-Ausführung."""
import hashlib
import json
from pathlib import Path
import re
import unittest

SKILL = Path(__file__).resolve().parents[1]
ROOT = SKILL.parents[1]
REFS = SKILL / "references"
INDEX = REFS / "music-intelligence-source-index.json"
STAGES = ("0.4.6", "0.4.7", "0.4.8", "0.4.9")
FAMILIES = (
    "MUSICAL_SEMANTIC_ANALYSIS", "RENDERER_TRANSLATION_ANALYSIS", "EVIDENCE_AND_RESEARCH",
    "STUDIO2_OPERATION_ANALYSIS", "EXPERIMENT_AND_LEARNING", "MEMORY_PROMOTION",
    "LYRICS_KNOWLEDGE_AND_TRANSLATION", "LONGFORM_AND_MULTI_FACET_EVOLUTION",
)


def git_blob(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


class MusicIntelligenceBindingTests(unittest.TestCase):
    def setUp(self):
        self.index = json.loads(INDEX.read_text(encoding="utf-8"))
        self.skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        manifest = json.loads((ROOT / "plugin.json").read_text())
        self.version = manifest["version"]
        self.app_backed = manifest.get("extensions", {}).get("com.openai", {}).get("apps") == "./.app.json"
        # App release version and the preserved musical source lineage are independent.
        self.source_stage = STAGES[-1] if self.app_backed else self.version

    def test_stage_inventory(self):
        self.assertIn(self.source_stage, STAGES)
        expected = list(STAGES[:STAGES.index(self.source_stage)+1])
        self.assertEqual([e["introduced_in"] for e in self.index["entries"]], expected)
        self.assertEqual(len({e["local"] for e in self.index["entries"]}), len(expected))
        self.assertEqual(self.index["authority_branch"], "lyvra")
        self.assertFalse(self.index["current_authority"])
        self.assertFalse(self.index["provider_write_authority"])

    def test_original_bytes_and_links(self):
        for e in self.index["entries"]:
            with self.subTest(path=e["local"]):
                p = (REFS / e["local"]).resolve()
                self.assertTrue(p.is_relative_to(REFS.resolve()))
                data = p.read_bytes()
                self.assertEqual(git_blob(data), e["git_blob_sha"])
                self.assertEqual(hashlib.sha256(data).hexdigest(), e["sha256"])
                self.assertIn("(references/" + e["local"] + ")", self.skill)

    def test_all_analytics_families(self):
        e = self.index["entries"][0]
        source = (REFS / e["local"]).read_text(encoding="utf-8")
        found = re.findall(r"^### [A-H]\. ([A-Z0-9_]+)\s*$", source, re.M)
        self.assertEqual(tuple(found), FAMILIES)
        self.assertIn("CALLER_REQUESTS_ONLY_REQUIRED_CAPABILITIES = true", source)
        self.assertIn("NO_DUPLICATE_ANALYTICS_IMPLEMENTATION_IN_CALLER_FACETS = true", source)

    def test_existing_bridge_unchanged(self):
        expected = {"checkpoint.py":"6f63e85a8b7ed919c02d74d99bd603c64bcbadfd",
                    "test_checkpoint.py":"9e8857771a109d06f24693f1fe28923094c0cb37",
                    "evidence_bridge.py":"39323cb3e4d5fc997111dcba3fb7399a573e0f03",
                    "test_evidence_bridge.py":"af382535aaedabed4de0eb8c111fd4d1b680446c"}
        for name, sha in expected.items():
            self.assertEqual(git_blob((SKILL / "scripts" / name).read_bytes()), sha)

    def test_manifest_consistency(self):
        primary = json.loads((ROOT / "plugin.json").read_text())
        compat = json.loads((ROOT / ".codex-plugin/plugin.json").read_text())
        if self.app_backed:
            self.assertEqual(primary["name"], "dev-6b08c6cae0348191a9d796cecb409a45")
            binding = json.loads((ROOT / ".app.json").read_text())
            self.assertEqual(binding["apps"][primary["name"]]["id"], "asdk_app_6b08c6cae0348191a9d796cecb409a45")
            self.assertEqual(compat["apps"], "./.app.json")
            self.assertFalse((ROOT / "mcp.json").exists())
            self.assertFalse((ROOT / ".mcp.json").exists())
        else:
            self.assertEqual(primary["name"], "lyvra-suno-mcp")
        self.assertEqual(primary["name"], compat["name"])
        self.assertEqual(primary["version"], compat["version"])
        self.assertEqual(primary["extensions"]["com.openai"]["interface"], compat["interface"])

    def test_original_entry_boundaries(self):
        self.assertIn("references/whole-character-binding.md", self.skill)
        self.assertIn("references/livecircle.md", self.skill)
        self.assertIn("scripts/evidence_bridge.py", self.skill)
        self.assertIn("keine Schreibfreigabe", self.skill)
        self.assertIn("800 UTF-16-Einheiten", self.skill)
        self.assertIn("READBACK_PENDING", self.skill)

    def test_source_contracts_not_execution(self):
        self.assertEqual(self.index["role"], "BASELINE_REFERENCE_ONLY")
        self.assertIn("keine zweite Engine", self.skill)
        if self.source_stage in STAGES[1:]:
            self.assertIn("kein Generalisierungspass", self.skill)
        if self.source_stage in STAGES[2:]:
            self.assertIn("Source und Discovery", self.skill)
        if self.source_stage == STAGES[3]:
            self.assertIn("keine produktive MCP-Workflow-Promotion", self.skill)
            self.assertIn("keine Fremdaktivierung", self.skill)


if __name__ == "__main__":
    unittest.main()
