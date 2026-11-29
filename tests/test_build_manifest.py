"""Contract tests for scripts/build_manifest.py (issue lancer1977/mindblank#27).

Stdlib unittest only. Each test builds throwaway content trees under
tempfile (TMPDIR-aware), runs the script as a subprocess in isolated mode, and
checks hardcoded expectations. The real content/ tree is never read or written.
"""
from __future__ import annotations

import json
import re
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

    def note(self, rel: str, frontmatter: list[str], body: str = "Body text\n",
             raw: bool = False, newline: str = "\n") -> None:
        """Write a note. Unless raw=True, `publish: true` and `status: published`
        are added when the frontmatter does not set those keys itself."""
        if not raw:
            keys = {line.split(":", 1)[0] for line in frontmatter}
            if "publish" not in keys:
                frontmatter = [*frontmatter, "publish: true"]
            if "status" not in keys:
                frontmatter = [*frontmatter, "status: published"]
        path = self.content / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        text = "\n".join(["---", *frontmatter, "---", ""]) + body
        path.write_bytes(text.replace("\n", newline).encode("utf-8"))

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

    # Issue #44: unindented `- item` lines directly under `supersedes:` are accepted.
    def test_unindented_supersedes_matches_indented_form(self) -> None:
        self.note("linux/a.md", ["id: a-note", "title: A", "supersedes:", "  - b-note"])
        self.note("linux/b.md", ["id: b-note", "title: B"])
        indented = self.build()["entries"]
        self.note("linux/a.md", ["id: a-note", "title: A", "supersedes:", "- b-note"])
        unindented = self.build()["entries"]
        self.assertEqual(unindented, indented)
        by_id = {e["id"]: e for e in unindented}
        self.assertEqual(by_id["a-note"]["supersedes"], ["b-note"])
        self.assertEqual(by_id["b-note"]["superseded_by"], ["a-note"])

    def test_unindented_supersedes_stops_at_next_top_level_key(self) -> None:
        self.note("linux/a.md", ["id: a-note", "supersedes:", "- b-note", "- c-note", "title: A"])
        self.note("linux/b.md", ["id: b-note", "title: B"])
        self.note("linux/c.md", ["id: c-note", "title: C"])
        by_id = {e["id"]: e for e in self.build()["entries"]}
        self.assertEqual(by_id["a-note"]["title"], "A")
        self.assertEqual(by_id["a-note"]["supersedes"], ["b-note", "c-note"])
        self.assertEqual(by_id["b-note"]["superseded_by"], ["a-note"])
        self.assertEqual(by_id["c-note"]["superseded_by"], ["a-note"])

    # Issue #44: the stub form written by sync-from-vault.py with a quoted id.
    def test_quoted_scalar_looking_id_reads_back_as_string_tombstone(self) -> None:
        self.note("linux/true.md", ['id: "true"', "retracted: true", "status: retracted", "publish: false"],
                  raw=True)
        self.note("linux/null.md", ['id: "null"', "retracted: true", "status: retracted", "publish: false"],
                  raw=True)
        self.assertEqual(self.build()["entries"], [
            {"id": "null", "status": "retracted"},
            {"id": "true", "status": "retracted"},
        ])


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


class PublicationFilterTests(ManifestTestCase):
    """The manifest is a public file: it may list only what Quartz publishes
    (quartz.config.ts: RemoveDrafts + ExplicitPublish + ignorePatterns) and
    only notes whose status is `published` and that are not unlisted."""

    def ids(self) -> list[str]:
        return [e["id"] for e in self.build()["entries"]]

    def test_only_published_public_note_is_listed(self) -> None:
        self.note("linux/ok.md", ["id: ok-note", "title: OK"])
        self.note("linux/draft-flag.md", ["id: draft-flag", "title: D", "draft: true"])
        self.note("linux/draft-str.md", ["id: draft-str", "title: D", 'draft: "true"'])
        self.note("linux/draft-cap.md", ["id: draft-cap", "title: D", "draft: True"])
        self.note("linux/no-publish.md", ["id: no-publish", "title: N", "status: published"], raw=True)
        self.note("linux/publish-false.md", ["id: publish-false", "title: N", "publish: false"])
        self.note("linux/unlisted.md", ["id: unlisted-note", "title: U", "visibility: unlisted"])
        self.note("linux/private-vis.md", ["id: private-vis", "title: P", "visibility: private"])
        self.note("linux/status-draft.md", ["id: status-draft", "title: S", "status: draft"])
        self.note("linux/status-review.md", ["id: status-review", "title: S", "status: review"])
        self.note("linux/status-active.md", ["id: status-active", "title: S", "status: active"])
        self.note("linux/no-status.md", ["id: no-status", "title: S", "publish: true"], raw=True)
        self.assertEqual(self.ids(), ["ok-note"])
        raw = self.out.read_text(encoding="utf-8")
        for leaked in ("draft-flag", "draft-str", "draft-cap", "no-publish", "publish-false",
                       "unlisted-note", "private-vis", "status-draft", "status-review",
                       "status-active", "no-status"):
            self.assertNotIn(leaked, raw)

    def test_visibility_public_and_quoted_publish_string_are_listed(self) -> None:
        self.note("linux/a.md", ["id: a-note", "title: A", "visibility: public"])
        self.note("linux/b.md", ["id: b-note", "title: B", 'publish: "true"'])
        self.assertEqual(self.ids(), ["a-note", "b-note"])

    def test_quoted_flags_with_trailing_comments_are_read_by_value(self) -> None:
        """Issue #40: quotes and a trailing ` # comment` must not hide a publication flag."""
        self.note("linux/draft-comment.md", ["id: draft-comment", "title: D",
                                             'draft: "true" # awaiting review'])
        self.note("linux/draft-upper.md", ["id: draft-upper", "title: D", "draft: 'TRUE'"])
        self.note("linux/publish-quoted-false.md", ["id: publish-quoted-false", "title: P",
                                                    'publish: "false"'])
        self.note("linux/unlisted-quoted.md", ["id: unlisted-quoted", "title: U",
                                               'visibility: "unlisted" # not for the list'])
        self.note("linux/draft-false.md", ["id: draft-false-comment", "title: K",
                                           "draft: false # kept"])
        self.note("linux/ok-quoted.md", ["id: ok-quoted", "title: OK",
                                         'publish: "true"', 'status: "published" # ok',
                                         'visibility: "public" # ok'])
        self.assertEqual(sorted(self.ids()), ["draft-false-comment", "ok-quoted"])
        raw = self.out.read_text(encoding="utf-8")
        for leaked in ("draft-comment", "draft-upper", "publish-quoted-false", "unlisted-quoted"):
            self.assertNotIn(leaked, raw)

    def test_ignored_and_hidden_paths_are_not_listed(self) -> None:
        self.note("linux/ok.md", ["id: ok-note", "title: OK"])
        self.note("private/secret.md", ["id: private-note", "title: P"])
        self.note("linux/private/deep.md", ["id: deep-private", "title: P"])
        self.note("templates/t.md", ["id: template-note", "title: T"])
        self.note(".obsidian/x.md", ["id: obsidian-note", "title: O"])
        self.note(".hidden/x.md", ["id: hidden-dir-note", "title: H"])
        self.note("linux/.hidden.md", ["id: hidden-file-note", "title: H"])
        self.assertEqual(self.ids(), ["ok-note"])

    def test_retracted_tombstone_is_kept_even_if_unpublished(self) -> None:
        self.note("linux/gone.md", ["id: gone-tip", "title: Gone", "retracted: true",
                                    "draft: true", "publish: false", "status: draft"])
        self.assertEqual(self.build()["entries"], [{"id": "gone-tip", "status": "retracted"}])

    def test_retracted_note_in_ignored_dir_is_not_listed(self) -> None:
        self.note("private/gone.md", ["id: gone-tip", "title: Gone", "retracted: true"])
        self.assertEqual(self.ids(), [])

    def test_unpublished_note_does_not_leak_through_supersession(self) -> None:
        self.note("linux/old.md", ["id: old-tip", "title: Old"])
        self.note("linux/new.md", ["id: new-draft", "title: New", "draft: true",
                                   "supersedes: [old-tip]"])
        entry = self.build()["entries"][0]
        self.assertEqual(entry["id"], "old-tip")
        self.assertEqual(entry["superseded_by"], [])
        self.assertNotIn("new-draft", self.out.read_text(encoding="utf-8"))


class ParserAndSlugTests(ManifestTestCase):
    def test_crlf_frontmatter_and_body_hash_is_lf_normalised(self) -> None:
        self.note("linux/crlf.md", ["id: crlf-note", "title: CRLF"], newline="\r\n")
        entry = self.build()["entries"][0]
        self.assertEqual(entry["id"], "crlf-note")
        self.assertEqual(entry["title"], "CRLF")
        self.assertEqual(entry["sha256"], BODY_SHA256)

    def test_quoted_values_and_inline_comments(self) -> None:
        self.note("linux/q.md", ["id: \"q-note\"", "title: 'Quoted: title # not a comment'",
                                 "canonical_revision: r3 # trailing comment"])
        entry = self.build()["entries"][0]
        self.assertEqual(entry["id"], "q-note")
        self.assertEqual(entry["title"], "Quoted: title # not a comment")
        self.assertEqual(entry["canonical_revision"], "r3")

    def test_unterminated_frontmatter_is_skipped(self) -> None:
        path = self.content / "linux" / "bad.md"
        path.parent.mkdir(parents=True)
        path.write_text("---\nid: bad-note\npublish: true\nstatus: published\n", encoding="utf-8")
        self.assertEqual(self.build()["entries"], [])

    def test_urls_follow_quartz_slugs(self) -> None:
        self.note("linux/Tips & Tricks 100%?.md", ["id: tips", "title: T"])
        self.note("docs/index.md", ["id: docs-home", "title: D"])
        self.note("misc/_index.md", ["id: misc-home", "title: M"])
        by_id = {e["id"]: e["url"] for e in self.build()["entries"]}
        self.assertEqual(by_id, {
            "tips": "https://notes.example.test/linux/Tips--and--Tricks-100-percent",
            "docs-home": "https://notes.example.test/docs",
            "misc-home": "https://notes.example.test/misc",
        })

    def test_duplicate_id_across_published_and_draft_still_fails(self) -> None:
        self.note("linux/one.md", ["id: same-id", "title: One"])
        self.note("linux/two.md", ["id: same-id", "title: Two", "draft: true"])
        self.assertEqual(self.run_script().returncode, 1)
        self.assertFalse(self.out.exists())


class TemplatePlaceholderTests(ManifestTestCase):
    """Issue #35 part 1: a note copied from templates/ without editing its id
    must fail the build naming the file, and write nothing."""

    PLACEHOLDER = "replace-with-stable-kebab-slug"  # hardcoded on purpose

    def test_templates_still_ship_the_placeholder_id(self) -> None:
        for name in ("article.md", "project-showcase.md"):
            text = (REPO / "templates" / name).read_text(encoding="utf-8")
            m = re.search(r"^id:[ \t]*(\S+)[ \t]*$", text, re.M)
            self.assertIsNotNone(m, f"no id line in templates/{name}")
            self.assertEqual(m.group(1), self.PLACEHOLDER, f"templates/{name} id changed")

    def test_placeholder_id_exits_1_names_file_and_writes_nothing(self) -> None:
        self.note("linux/copied.md", [f"id: {self.PLACEHOLDER}", "title: Copied"])
        result = self.run_script()
        self.assertEqual(result.returncode, 1)
        self.assertIn("linux/copied.md", result.stderr)
        self.assertIn("template placeholder", result.stderr)
        self.assertFalse(self.out.exists())

    def test_two_placeholder_copies_report_placeholder_not_duplicate(self) -> None:
        self.note("linux/one.md", [f"id: {self.PLACEHOLDER}", "title: One"])
        self.note("linux/two.md", [f"id: {self.PLACEHOLDER}", "title: Two"])
        result = self.run_script()
        self.assertEqual(result.returncode, 1)
        self.assertIn("linux/one.md", result.stderr)
        self.assertIn("linux/two.md", result.stderr)
        self.assertNotIn("duplicate id", result.stderr)
        self.assertFalse(self.out.exists())

    def test_placeholder_tombstone_also_fails(self) -> None:
        self.note("linux/gone.md", [f"id: {self.PLACEHOLDER}", "title: Gone", "retracted: yes"])
        result = self.run_script()
        self.assertEqual(result.returncode, 1)
        self.assertIn("linux/gone.md", result.stderr)
        self.assertFalse(self.out.exists())

    def test_unpublished_placeholder_note_does_not_block(self) -> None:
        self.note("linux/draft.md", [f"id: {self.PLACEHOLDER}", "title: Draft", "draft: true"])
        self.note("linux/ok.md", ["id: ok-note", "title: OK"])
        result = self.run_script()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual([e["id"] for e in json.loads(self.out.read_text())["entries"]], ["ok-note"])


class RetractedFlagAlignmentTests(ManifestTestCase):
    """Issue #35 part 2: retracted must match sync-from-vault.py RETRACTED_FLAG."""

    def assertTombstone(self, value_line: str) -> None:
        self.note("linux/old.md", ["id: old-tip", "title: Old", value_line])
        self.assertEqual(self.build()["entries"], [{"id": "old-tip", "status": "retracted"}])

    def test_retracted_yes_is_tombstone(self) -> None:
        self.assertTombstone("retracted: yes")

    def test_retracted_quoted_upper_yes_is_tombstone(self) -> None:
        self.assertTombstone('retracted: "YES"')

    def test_retracted_true_with_trailing_comment_is_tombstone(self) -> None:
        self.assertTombstone("retracted: true # gone")

    def test_retracted_no_is_not_tombstone(self) -> None:
        self.note("linux/kept.md", ["id: kept-note", "title: Kept", "retracted: no"])
        entry = self.build()["entries"][0]
        self.assertEqual(entry["id"], "kept-note")
        self.assertEqual(entry["status"], "published")
        self.assertEqual(entry["title"], "Kept")


    def test_retracted_exact_sync_script_cases(self) -> None:
        """Each case is hardcoded against sync-from-vault.py RETRACTED_FLAG /
        RETRACTED_STATUS (which run on raw frontmatter lines, re.I)."""
        tombstones = [
            ["retracted: Yes"],
            ["retracted: 'true'"],
            ['retracted: "yes" # gone'],
            ["retracted:yes"],
            ["Retracted: true"],  # key case-insensitive in sync
            ["retracted: true", "retracted: false"],  # any matching line wins
            ["status: Retracted"],
            ['status: "retracted" # gone'],
            ["status: RETRACTED"],
        ]
        for i, fm in enumerate(tombstones):
            with self.subTest(fm=fm):
                self.note(f"linux/t{i}.md", [f"id: t-{i}", "title: T", *fm])
        data = self.build()
        self.assertEqual(
            [e for e in data["entries"] if e.get("status") != "retracted"], [])
        self.assertEqual(len(data["entries"]), len(tombstones))

    def test_retracted_values_sync_script_does_not_match_stay_published(self) -> None:
        kept = [
            ["retracted: no"],
            ["retracted: false"],
            ['retracted: " yes "'],  # inner whitespace: sync does not match
            ['retracted: "true # gone"'],  # comment inside quotes: sync does not match
            ["retracted: \"yes'"],  # mismatched quotes
            ["retracted : true"],  # space before colon: sync does not match
            ["retracted: truely"],
        ]
        for i, fm in enumerate(kept):
            self.note(f"linux/k{i}.md", [f"id: k-{i}", "title: K", *fm])
        data = self.build()
        self.assertEqual(len(data["entries"]), len(kept))
        self.assertEqual({e["status"] for e in data["entries"]}, {"published"})

    def test_placeholder_id_cannot_be_bypassed_by_case_or_quotes(self) -> None:
        for i, idline in enumerate([
            'id: "Replace-With-Stable-Kebab-Slug"',
            "id:   REPLACE-WITH-STABLE-KEBAB-SLUG   ",
            "id: 'replace-with-stable-kebab-slug' # copied",
        ]):
            with self.subTest(idline=idline):
                self.note("linux/p.md", [idline, "title: P"])
                result = self.run_script()
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn("linux/p.md", result.stderr)
                self.assertFalse(self.out.exists())


if __name__ == "__main__":
    unittest.main()
