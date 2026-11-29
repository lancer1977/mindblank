"""Contract tests for scripts/build_manifest.py (issue lancer1977/mindblank#27).

Stdlib unittest only. Each test builds throwaway content trees under
tempfile (TMPDIR-aware), runs the script as a subprocess in isolated mode, and
checks hardcoded expectations. The real content/ tree is never read or written.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / "scripts" / "build_manifest.py"
BASE = "notes.example.test"
BODY_SHA256 = "c6956aa2f78d46cc6ee002fcf8ab75f4e2a319fcd55ac43750769d0e7a3acd19"  # sha256("Body text\n")


class ManifestTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        root = Path(self._tmp.name)
        self.content = root / "content"
        self.content.mkdir()
        self.out = root / "out" / "knowledge-manifest.json"

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def note(self, rel: str, frontmatter: list[str], body: str = "Body text\n") -> None:
        path = self.content / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(["---", *frontmatter, "---", ""]) + body, encoding="utf-8")

    def run_script(self) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, "-I", str(SCRIPT), "--content", str(self.content),
             "--out", str(self.out), "--base-url", BASE],
            capture_output=True, text=True, check=False,
        )

    def build(self) -> dict:
        result = self.run_script()
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(self.out.read_text(encoding="utf-8"))


class SchemaAndOutputTests(ManifestTestCase):
    def test_schema_field_and_top_level_keys(self) -> None:
        self.note("linux/alpha.md", ["id: alpha-note", "title: Alpha"])
        data = self.build()
        self.assertEqual(data["schema"], "knowledge-manifest/1")
        self.assertEqual(sorted(data.keys()), ["entries", "schema"])

    def test_sorted_by_id_and_byte_identical_across_runs(self) -> None:
        self.note("zz/zeta.md", ["id: zeta-note", "title: Zeta"])
        self.note("aa/alpha.md", ["id: alpha-note", "title: Alpha"])
        self.assertEqual(self.run_script().returncode, 0)
        first = self.out.read_bytes()
        self.assertEqual(self.run_script().returncode, 0)
        second = self.out.read_bytes()
        self.assertEqual(first, second)
        data = json.loads(first)
        self.assertEqual([e["id"] for e in data["entries"]], ["alpha-note", "zeta-note"])
        text = first.decode("utf-8")
        self.assertLess(text.index('"canonical_revision"'), text.index('"id"'))
        self.assertNotIn("generated", text.lower())

    def test_entry_fields_and_hardcoded_values(self) -> None:
        self.note(
            "linux/Some Note.md",
            ["id: some-note", "title: Some Note", "status: published",
             "canonical_source: vault/some-note", "canonical_revision: r2"],
        )
        entry = self.build()["entries"][0]
        self.assertEqual(entry, {
            "canonical_revision": "r2",
            "canonical_source": "vault/some-note",
            "id": "some-note",
            "path": "linux/Some Note.md",
            "sha256": BODY_SHA256,
            "status": "published",
            "superseded_by": [],
            "supersedes": [],
            "title": "Some Note",
            "url": "https://notes.example.test/linux/Some-Note",
        })

    def test_root_index_url_is_base_url(self) -> None:
        self.note("index.md", ["id: home", "title: Home"])
        self.assertEqual(self.build()["entries"][0]["url"], "https://notes.example.test/")


class AllowlistTests(ManifestTestCase):
    def test_private_frontmatter_keys_are_not_emitted(self) -> None:
        self.note("linux/alpha.md", [
            "id: alpha-note", "title: Alpha", "email: owner@example.test",
            "private_owner: internal-only", "publish: true",
        ])
        result = self.run_script()
        self.assertEqual(result.returncode, 0, result.stderr)
        raw = self.out.read_text(encoding="utf-8")
        self.assertNotIn("owner@example.test", raw)
        self.assertNotIn("internal-only", raw)
        self.assertNotIn("email", raw)
        self.assertNotIn("private_owner", raw)
        self.assertEqual(sorted(json.loads(raw)["entries"][0].keys()), [
            "canonical_revision", "canonical_source", "id", "path", "sha256",
            "status", "superseded_by", "supersedes", "title", "url",
        ])

    def test_body_text_is_hashed_not_emitted(self) -> None:
        self.note("linux/alpha.md", ["id: alpha-note", "title: Alpha"], body="Body text\n")
        result = self.run_script()
        self.assertEqual(result.returncode, 0, result.stderr)
        raw = self.out.read_text(encoding="utf-8")
        self.assertNotIn("Body text", raw)
        self.assertIn(BODY_SHA256, raw)


class RetractionAndSupersessionTests(ManifestTestCase):
    def test_retracted_true_becomes_tombstone(self) -> None:
        self.note("linux/old.md", ["id: old-tip", "title: Old tip", "status: published",
                                   "retracted: true", "canonical_source: vault/old"])
        data = self.build()
        self.assertEqual(data["entries"], [{"id": "old-tip", "status": "retracted"}])

    def test_status_retracted_becomes_tombstone(self) -> None:
        self.note("linux/old.md", ["id: old-tip", "title: Old tip", "status: retracted"])
        data = self.build()
        self.assertEqual(data["entries"], [{"id": "old-tip", "status": "retracted"}])

    def test_superseded_by_is_computed_from_other_entries(self) -> None:
        self.note("linux/old.md", ["id: old-tip", "title: Old", "status: published"])
        self.note("linux/new.md", ["id: new-tip", "title: New", "status: published",
                                   "supersedes: [old-tip]"])
        by_id = {e["id"]: e for e in self.build()["entries"]}
        self.assertEqual(by_id["old-tip"]["superseded_by"], ["new-tip"])
        self.assertEqual(by_id["old-tip"]["supersedes"], [])
        self.assertEqual(by_id["new-tip"]["supersedes"], ["old-tip"])
        self.assertEqual(by_id["new-tip"]["superseded_by"], [])

    def test_supersedes_list_syntax_and_retracted_superseder(self) -> None:
        self.note("linux/a.md", ["id: a-note", "title: A", "supersedes:", "  - b-note"])
        self.note("linux/b.md", ["id: b-note", "title: B"])
        self.note("linux/c.md", ["id: c-note", "title: C", "retracted: true",
                                 "supersedes: [b-note]"])
        by_id = {e["id"]: e for e in self.build()["entries"]}
        self.assertEqual(by_id["b-note"]["superseded_by"], ["a-note"])
        self.assertEqual(by_id["c-note"], {"id": "c-note", "status": "retracted"})


class ValidationTests(ManifestTestCase):
    def test_duplicate_id_exits_1_and_writes_nothing(self) -> None:
        self.note("linux/one.md", ["id: same-id", "title: One"])
        self.note("linux/two.md", ["id: same-id", "title: Two"])
        result = self.run_script()
        self.assertEqual(result.returncode, 1)
        self.assertIn("duplicate id 'same-id'", result.stderr)
        self.assertFalse(self.out.exists())

    def test_note_without_id_is_skipped_with_warning(self) -> None:
        self.note("linux/no-id.md", ["title: No id here"])
        self.note("linux/alpha.md", ["id: alpha-note", "title: Alpha"])
        result = self.run_script()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("skipping linux/no-id.md", result.stderr)
        data = json.loads(self.out.read_text(encoding="utf-8"))
        self.assertEqual([e["id"] for e in data["entries"]], ["alpha-note"])

    def test_empty_content_writes_empty_manifest(self) -> None:
        data = self.build()
        self.assertEqual(data, {"entries": [], "schema": "knowledge-manifest/1"})


if __name__ == "__main__":
    unittest.main()
