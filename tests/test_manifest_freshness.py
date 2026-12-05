"""Regression test: the committed knowledge manifest must match content/.

A note under content/ that opts into the manifest (an `id`, `publish: true`,
`status: published`) must appear in quartz/static/knowledge-manifest.json.
Quartz's Static emitter copies that file unchanged, so a stale file silently
drops the note from the machine-readable feed and from Sage ingestion.

Stdlib unittest only. The generator is loaded from scripts/ and run in memory;
nothing is written to the repository.
"""
from __future__ import annotations

import importlib.util
import json
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / "scripts" / "build_manifest.py"
COMMITTED = REPO / "quartz" / "static" / "knowledge-manifest.json"


def load_generator():
    spec = importlib.util.spec_from_file_location("build_manifest", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # dataclasses looks the module up by name
    spec.loader.exec_module(module)
    return module


class CommittedManifestFreshnessTests(unittest.TestCase):
    def setUp(self) -> None:
        self.gen = load_generator()
        self.notes = self.gen.collect(self.gen.DEFAULT_CONTENT)
        self.opted_in = sorted(n.id for n in self.notes if self.gen.is_public(n.fm))

    def test_every_opted_in_note_is_in_committed_manifest(self) -> None:
        self.assertTrue(self.opted_in, "expected at least one opted-in note under content/")
        listed = {e["id"] for e in json.loads(COMMITTED.read_text(encoding="utf-8"))["entries"]}
        missing = [nid for nid in self.opted_in if nid not in listed]
        self.assertEqual(
            missing, [],
            "content/ notes opt into the manifest but are missing from "
            "quartz/static/knowledge-manifest.json; regenerate with "
            "`python3 -I scripts/build_manifest.py`",
        )

    def test_committed_manifest_is_byte_identical_to_generator_output(self) -> None:
        base_url = self.gen.configured_base_url(self.gen.QUARTZ_CONFIG)
        expected = self.gen.render(self.gen.build_entries(self.notes, base_url))
        self.assertEqual(
            COMMITTED.read_bytes(), expected,
            "quartz/static/knowledge-manifest.json is stale; regenerate with "
            "`python3 -I scripts/build_manifest.py`",
        )


if __name__ == "__main__":
    unittest.main()
