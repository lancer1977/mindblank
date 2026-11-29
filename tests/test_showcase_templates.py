"""Tests for the reusable showcase templates (issue lancer1977/mindblank#26).

Stdlib unittest only, same style as test_sync_from_vault.py. Template checks read
templates/ from the repo. Sync checks build throwaway vaults under tempfile, so
the real content/ tree is never touched.
"""
from __future__ import annotations

import contextlib
import json
import importlib.util
import io
import re
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
TEMPLATES = REPO / "templates"
SCRIPT = REPO / "scripts" / "sync-from-vault.py"
MANIFEST_SCRIPT = REPO / "scripts" / "build_manifest.py"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module  # dataclasses needs the module registered
    spec.loader.exec_module(module)
    return module


sync = _load("sync_from_vault", SCRIPT)
manifest = _load("build_manifest", MANIFEST_SCRIPT)

# Shared frontmatter contract (sibling lane #27 uses the same names). Hardcoded on purpose.
REQUIRED_FIELDS = [
    "mindblank",
    "publish",
    "id",
    "title",
    "type",
    "status",
    "visibility",
    "audience",
    "tags",
    "canonical_source",
    "canonical_revision",
    "review_date",
    "media",
    "supersedes",
    "retracted",
]

# template file -> expected `type` value
TEMPLATE_TYPES = {"article.md": "article", "project-showcase.md": "project"}

TOP_KEY = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)[ \t]*:", re.M)


def read_template(name: str) -> str:
    return (TEMPLATES / name).read_text(encoding="utf-8")


def frontmatter_of(text: str) -> str:
    m = sync.FRONTMATTER.match(sync.normalize_eol(text))
    if m is None:
        raise AssertionError("no YAML frontmatter block")
    return m.group(1)


def top_level_keys(fm_text: str) -> list[str]:
    return TOP_KEY.findall(fm_text)


def showcase_note(
    *,
    title: str = "Sample showcase",
    mindblank: str = "true",
    status: str = "published",
    extra: tuple[str, ...] = (),
) -> str:
    lines = ["---", f"title: {title}", f"mindblank: {mindblank}", f"status: {status}", *extra, "---", ""]
    return "\n".join(lines) + "\nSample body text.\n"


class TemplateContractTests(unittest.TestCase):
    def test_both_templates_exist_with_frontmatter(self) -> None:
        for name in TEMPLATE_TYPES:
            with self.subTest(template=name):
                self.assertTrue((TEMPLATES / name).is_file())
                self.assertIsNotNone(sync.FRONTMATTER.match(sync.normalize_eol(read_template(name))))

    def test_every_required_field_is_present_exactly_once(self) -> None:
        for name in TEMPLATE_TYPES:
            with self.subTest(template=name):
                keys = top_level_keys(frontmatter_of(read_template(name)))
                self.assertEqual(sorted(keys), sorted(REQUIRED_FIELDS))

    def test_templates_are_opted_out(self) -> None:
        for name in TEMPLATE_TYPES:
            with self.subTest(template=name):
                text = read_template(name)
                self.assertEqual(sync.fm_scalar(frontmatter_of(text), "mindblank"), "false")
                self.assertIsNone(sync.audience_of(text))

    def test_templates_default_publish_false_and_are_not_public_to_the_manifest(self) -> None:
        for name in TEMPLATE_TYPES:
            with self.subTest(template=name):
                text = read_template(name)
                self.assertEqual(sync.fm_scalar(frontmatter_of(text), "publish"), "false")
                fm = manifest.parse_frontmatter(frontmatter_of(text).split("\n"))
                self.assertIs(fm["publish"], False)
                self.assertFalse(manifest.is_public(fm))

    def test_template_type_and_default_values(self) -> None:
        for name, expected_type in TEMPLATE_TYPES.items():
            with self.subTest(template=name):
                fm = frontmatter_of(read_template(name))
                self.assertEqual(sync.fm_scalar(fm, "type"), expected_type)
                self.assertEqual(sync.fm_scalar(fm, "status"), "draft")
                self.assertEqual(sync.fm_scalar(fm, "visibility"), "unlisted")
                self.assertEqual(sync.fm_scalar(fm, "retracted"), "false")

    def test_readme_documents_every_field_and_the_opt_in_rules(self) -> None:
        readme = (TEMPLATES / "README.md").read_text(encoding="utf-8")
        for field in REQUIRED_FIELDS:
            with self.subTest(field=field):
                self.assertIn(f"`{field}`", readme)
        self.assertIn("`mindblank: true`", readme)
        self.assertIn("`retracted: true`", readme)
        self.assertIn("`status: retracted`", readme)
        self.assertIn("`publish: true`", readme)
        self.assertIn("`status: published`", readme)
        self.assertIn("`ExplicitPublish`", readme)

    def test_quartz_ignores_templates_directory(self) -> None:
        config = (REPO / "quartz.config.ts").read_text(encoding="utf-8")
        self.assertIn('ignorePatterns: ["private", "templates", ".obsidian"]', config)


class SyncFixture(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        root = Path(self._tmp.name)
        self.vault = root / "polyhydra"
        self.content = root / "content"
        self.db = root / "out" / "runbook.db"
        self.vault.mkdir()
        self.content.mkdir()

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def write(self, rel: str, text: str) -> Path:
        path = self.vault / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))
        return path

    def run_sync(self, *args: str) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        argv = ["--vault", str(self.vault), "--content", str(self.content), *args]
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = sync.run(argv)
        return code, out.getvalue(), err.getvalue()

    def db_slugs(self) -> list[str]:
        with contextlib.closing(sqlite3.connect(str(self.db))) as con:
            return [row[0] for row in con.execute("SELECT slug FROM notes ORDER BY slug")]


class TemplateDerivedSyncTests(SyncFixture):
    def derive(self, name: str) -> str:
        """A note made from a template: opt in and publish, nothing else changed."""
        text = read_template(name)
        derived = text.replace("mindblank: false", "mindblank: true", 1).replace("status: draft", "status: published", 1)
        self.assertIn("mindblank: true", derived)
        self.assertIn("status: published", derived)
        return derived

    def test_article_derived_published_note_syncs(self) -> None:
        self.write("Showcase/My Article.md", self.derive("article.md"))
        code, _out, err = self.run_sync()
        self.assertEqual(code, 0, err)
        copy = self.content / "showcase" / "My Article.md"
        self.assertTrue(copy.is_file())
        self.assertIn("publish: true", copy.read_text(encoding="utf-8"))

    def test_project_derived_published_note_syncs(self) -> None:
        self.write("Showcase/My Project.md", self.derive("project-showcase.md"))
        code, _out, err = self.run_sync()
        self.assertEqual(code, 0, err)
        self.assertTrue((self.content / "showcase" / "My Project.md").is_file())

    def test_copy_has_exactly_one_publish_true_line_replacing_the_template_default(self) -> None:
        self.write("Showcase/My Article.md", self.derive("article.md"))
        code, _out, err = self.run_sync()
        self.assertEqual(code, 0, err)
        copy = (self.content / "showcase" / "My Article.md").read_text(encoding="utf-8")
        publish_lines = [ln for ln in copy.split("\n") if ln.lower().startswith("publish")]
        self.assertEqual(publish_lines, ["publish: true"])

    def build_manifest_ids(self) -> dict[str, dict]:
        out = Path(self._tmp.name) / "manifest.json"
        with contextlib.redirect_stdout(io.StringIO()):
            code = manifest.run(
                ["--content", str(self.content), "--out", str(out), "--base-url", "https://example.test"]
            )
        self.assertEqual(code, 0)
        return {e["id"]: e for e in json.loads(out.read_text(encoding="utf-8"))["entries"]}

    def test_published_public_derived_note_is_listed_in_the_manifest(self) -> None:
        text = self.derive("project-showcase.md").replace("visibility: unlisted", "visibility: public", 1)
        text = text.replace("id: replace-with-stable-kebab-slug", "id: demo-project", 1)
        self.write("Showcase/Demo.md", text)
        code, _out, err = self.run_sync()
        self.assertEqual(code, 0, err)
        entries = self.build_manifest_ids()
        self.assertEqual(list(entries), ["demo-project"])
        self.assertEqual(entries["demo-project"]["status"], "published")
        self.assertEqual(entries["demo-project"]["url"], "https://example.test/showcase/Demo")

    def test_published_but_unlisted_derived_note_is_built_but_not_in_the_manifest(self) -> None:
        text = self.derive("article.md").replace("id: replace-with-stable-kebab-slug", "id: quiet-article", 1)
        self.write("Showcase/Quiet.md", text)
        code, _out, err = self.run_sync()
        self.assertEqual(code, 0, err)
        self.assertTrue((self.content / "showcase" / "Quiet.md").is_file())
        self.assertEqual(self.build_manifest_ids(), {})

    def test_draft_status_derived_note_is_not_in_the_manifest(self) -> None:
        text = read_template("article.md").replace("mindblank: false", "mindblank: true", 1)
        text = text.replace("visibility: unlisted", "visibility: public", 1)
        self.write("Showcase/Draft.md", text)
        code, _out, err = self.run_sync()
        self.assertEqual(code, 0, err)
        self.assertTrue((self.content / "showcase" / "Draft.md").is_file())
        self.assertEqual(self.build_manifest_ids(), {})

    def test_unmodified_template_copied_into_vault_is_not_published(self) -> None:
        self.write("Showcase/Article.md", read_template("article.md"))
        self.write("Showcase/Live.md", showcase_note(title="Live"))
        code, _out, err = self.run_sync()
        self.assertEqual(code, 0, err)
        self.assertFalse((self.content / "showcase" / "Article.md").exists())
        self.assertTrue((self.content / "showcase" / "Live.md").is_file())


class RetractionAndOptInSyncTests(SyncFixture):
    def test_mindblank_false_is_excluded(self) -> None:
        self.write("Showcase/Off.md", showcase_note(mindblank="false"))
        self.write("Showcase/Live.md", showcase_note(title="Live"))
        code, _out, err = self.run_sync()
        self.assertEqual(code, 0, err)
        self.assertFalse((self.content / "showcase" / "Off.md").exists())
        self.assertTrue((self.content / "showcase" / "Live.md").is_file())

    def test_retracted_true_is_excluded_even_when_opted_in(self) -> None:
        self.write("Showcase/Pulled.md", showcase_note(extra=("retracted: true",)))
        self.write("Showcase/Live.md", showcase_note(title="Live"))
        code, _out, err = self.run_sync()
        self.assertEqual(code, 0, err)
        self.assertFalse((self.content / "showcase" / "Pulled.md").exists())
        self.assertTrue((self.content / "showcase" / "Live.md").is_file())

    def test_status_retracted_is_excluded_even_when_opted_in(self) -> None:
        self.write("Showcase/Pulled.md", showcase_note(status="retracted"))
        self.write("Showcase/Live.md", showcase_note(title="Live"))
        code, _out, err = self.run_sync()
        self.assertEqual(code, 0, err)
        self.assertFalse((self.content / "showcase" / "Pulled.md").exists())
        self.assertTrue((self.content / "showcase" / "Live.md").is_file())

    def test_retracted_false_still_syncs(self) -> None:
        self.write("Showcase/Kept.md", showcase_note(extra=("retracted: false",)))
        code, _out, err = self.run_sync()
        self.assertEqual(code, 0, err)
        self.assertTrue((self.content / "showcase" / "Kept.md").is_file())

    def test_retracting_a_published_note_prunes_its_copy(self) -> None:
        source = self.write("Showcase/Pulled.md", showcase_note())
        self.write("Showcase/Live.md", showcase_note(title="Live"))
        code, _out, err = self.run_sync()
        self.assertEqual(code, 0, err)
        copy = self.content / "showcase" / "Pulled.md"
        self.assertTrue(copy.is_file())

        source.write_bytes(showcase_note(extra=("retracted: true",)).encode("utf-8"))
        code, out, err = self.run_sync()
        self.assertEqual(code, 0, err)
        self.assertFalse(copy.exists())
        self.assertIn("remove   showcase/Pulled.md", out)

    def test_retraction_markers_accept_quotes_case_and_trailing_comments(self) -> None:
        markers = [
            'retracted: "true"',
            "retracted: 'true'",
            "retracted: True",
            "Retracted: TRUE",
            "retracted: yes",
            "retracted: true # withdrawn 2026-11-29",
            'status: "retracted"',
            "status: Retracted",
            "status: retracted # withdrawn",
        ]
        for i, marker in enumerate(markers):
            with self.subTest(marker=marker):
                if marker.lower().startswith("retracted"):
                    text = showcase_note(status="published", extra=(marker,))
                else:
                    text = showcase_note(status=marker.split(": ", 1)[1])
                self.assertIsNone(sync.audience_of(text))

    def test_non_retraction_values_do_not_withdraw_a_note(self) -> None:
        for extra in ("retracted: false", "retracted: no", 'retracted: "false"', "retracted: truely", "retracted_by: me"):
            with self.subTest(extra=extra):
                self.assertEqual(sync.audience_of(showcase_note(extra=(extra,))), "public")
        self.assertEqual(sync.audience_of(showcase_note(status="retracted-draft")), "public")

    def test_retraction_markers_in_the_body_do_not_withdraw_a_note(self) -> None:
        text = showcase_note() + "\nretracted: true\nstatus: retracted\n"
        self.assertEqual(sync.audience_of(text), "public")
        self.write("Showcase/Doc.md", text)
        code, _out, err = self.run_sync()
        self.assertEqual(code, 0, err)
        self.assertTrue((self.content / "showcase" / "Doc.md").is_file())

    def test_retraction_prunes_only_the_retracted_copy(self) -> None:
        source = self.write("Showcase/Pulled.md", showcase_note())
        self.write("Showcase/Live.md", showcase_note(title="Live"))
        (self.content / "index.md").write_text("home\n", encoding="utf-8")
        self.assertEqual(self.run_sync()[0], 0)

        source.write_bytes(showcase_note(extra=('retracted: "true" # pulled',)).encode("utf-8"))
        code, out, err = self.run_sync()
        self.assertEqual(code, 0, err)
        removed = [ln for ln in out.split("\n") if ln.startswith("remove")]
        self.assertEqual(removed, ["remove   showcase/Pulled.md"])
        self.assertTrue((self.content / "showcase" / "Live.md").is_file())
        self.assertEqual((self.content / "index.md").read_text(encoding="utf-8"), "home\n")

    def test_retracting_the_only_note_refuses_to_prune_without_allow_empty(self) -> None:
        source = self.write("Showcase/Only.md", showcase_note())
        self.assertEqual(self.run_sync()[0], 0)
        source.write_bytes(showcase_note(status="retracted").encode("utf-8"))
        code, _out, err = self.run_sync()
        self.assertEqual(code, 2)
        self.assertIn("refusing to prune", err)
        self.assertTrue((self.content / "showcase" / "Only.md").is_file())
        self.assertEqual(self.run_sync("--allow-empty")[0], 0)
        self.assertFalse((self.content / "showcase" / "Only.md").exists())

    def test_retracted_private_note_is_not_written_to_runbook_db(self) -> None:
        self.write("Showcase/Priv.md", "---\nmindblank: private\nretracted: true\ntitle: Priv\n---\n\nbody\n")
        self.write("Showcase/Live.md", "---\nmindblank: private\ntitle: Live\n---\n\nbody\n")
        code, _out, err = self.run_sync("--audience", "private", "--db", str(self.db))
        self.assertEqual(code, 0, err)
        self.assertEqual(self.db_slugs(), ["showcase/live"])


# Issue #40: a retracted, opted-in note with an id keeps a frontmatter-only stub.
TOMBSTONE_STUB = '---\nid: "pulled-note"\nretracted: true\nstatus: retracted\npublish: false\n---\n'


class TombstoneStubTests(SyncFixture):
    def manifest_entries(self) -> list[dict]:
        out = self.vault.parent / "manifest.json"
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            code = manifest.run(
                ["--content", str(self.content), "--out", str(out), "--base-url", "https://example.test"]
            )
        self.assertEqual(code, 0)
        return json.loads(out.read_text(encoding="utf-8"))["entries"]

    def test_retracted_opted_in_note_with_id_is_replaced_by_exact_stub(self) -> None:
        source = self.write("Showcase/Pulled.md", showcase_note(extra=("id: pulled-note",)))
        self.write("Showcase/Live.md", showcase_note(title="Live"))
        self.assertEqual(self.run_sync()[0], 0)
        copy = self.content / "showcase" / "Pulled.md"
        self.assertIn("publish: true", copy.read_text(encoding="utf-8"))

        source.write_bytes(showcase_note(extra=("id: pulled-note", "retracted: true")).encode("utf-8"))
        code, out, err = self.run_sync()
        self.assertEqual(code, 0, err)
        self.assertEqual(copy.read_text(encoding="utf-8"), TOMBSTONE_STUB)
        self.assertIn("tombstone showcase/Pulled.md", out)
        self.assertNotIn("remove   showcase/Pulled.md", out)
        self.assertTrue((self.content / "showcase" / "Live.md").is_file())

    def test_status_retracted_with_id_writes_stub_on_first_sync(self) -> None:
        self.write("Showcase/Pulled.md", showcase_note(status="retracted", extra=("id: pulled-note",)))
        self.write("Showcase/Live.md", showcase_note(title="Live"))
        code, _out, err = self.run_sync()
        self.assertEqual(code, 0, err)
        self.assertEqual((self.content / "showcase" / "Pulled.md").read_text(encoding="utf-8"), TOMBSTONE_STUB)

    def test_quoted_id_with_trailing_comment_gives_plain_id_in_stub(self) -> None:
        self.write("Showcase/Pulled.md", showcase_note(extra=('id: "pulled-note" # kept', "retracted: yes")))
        self.write("Showcase/Live.md", showcase_note(title="Live"))
        code, _out, err = self.run_sync()
        self.assertEqual(code, 0, err)
        self.assertEqual((self.content / "showcase" / "Pulled.md").read_text(encoding="utf-8"), TOMBSTONE_STUB)

    def test_stub_is_read_by_manifest_as_tombstone_end_to_end(self) -> None:
        source = self.write("Showcase/Pulled.md", showcase_note(extra=("id: pulled-note",)))
        self.write("Showcase/Live.md", showcase_note(title="Live", extra=("id: live-note",)))
        self.assertEqual(self.run_sync()[0], 0)
        source.write_bytes(showcase_note(extra=('retracted: "true" # pulled', "id: pulled-note")).encode("utf-8"))
        self.assertEqual(self.run_sync()[0], 0)
        entries = self.manifest_entries()
        self.assertEqual([e["id"] for e in entries], ["live-note", "pulled-note"])
        self.assertEqual(entries[1], {"id": "pulled-note", "status": "retracted"})

    def test_retracted_note_without_id_is_pruned_not_stubbed(self) -> None:
        source = self.write("Showcase/Pulled.md", showcase_note())
        self.write("Showcase/Live.md", showcase_note(title="Live"))
        self.assertEqual(self.run_sync()[0], 0)
        source.write_bytes(showcase_note(extra=("retracted: true",)).encode("utf-8"))
        code, out, err = self.run_sync()
        self.assertEqual(code, 0, err)
        self.assertIn("remove   showcase/Pulled.md", out)
        self.assertFalse((self.content / "showcase" / "Pulled.md").exists())

    def test_retracted_note_with_id_but_not_opted_in_is_not_stubbed(self) -> None:
        self.write("Showcase/Off.md", showcase_note(mindblank="false", extra=("id: off-note", "retracted: true")))
        self.write("Showcase/Live.md", showcase_note(title="Live"))
        code, _out, err = self.run_sync()
        self.assertEqual(code, 0, err)
        self.assertFalse((self.content / "showcase" / "Off.md").exists())

    def test_retracted_stub_writes_nothing_on_dry_run(self) -> None:
        source = self.write("Showcase/Pulled.md", showcase_note(extra=("id: pulled-note",)))
        self.write("Showcase/Live.md", showcase_note(title="Live"))
        self.assertEqual(self.run_sync()[0], 0)
        source.write_bytes(showcase_note(extra=("id: pulled-note", "retracted: true")).encode("utf-8"))
        code, out, err = self.run_sync("--dry-run")
        self.assertEqual(code, 0, err)
        self.assertIn("tombstone showcase/Pulled.md", out)
        self.assertNotEqual((self.content / "showcase" / "Pulled.md").read_text(encoding="utf-8"), TOMBSTONE_STUB)

    def test_stub_does_not_count_as_selected_note_for_the_empty_guard(self) -> None:
        self.write("Showcase/Pulled.md", showcase_note(extra=("id: pulled-note", "retracted: true")))
        stale = self.content / "old" / "Stale.md"
        stale.parent.mkdir(parents=True)
        stale.write_text("stale", encoding="utf-8")
        code, _out, err = self.run_sync()
        self.assertEqual(code, 2)
        self.assertIn("refusing to prune", err)
        self.assertTrue(stale.is_file())
        self.assertFalse((self.content / "showcase" / "Pulled.md").exists())

        code, _out, err = self.run_sync("--allow-empty")
        self.assertEqual(code, 0, err)
        self.assertFalse(stale.exists())
        self.assertEqual((self.content / "showcase" / "Pulled.md").read_text(encoding="utf-8"), TOMBSTONE_STUB)

        # The stub is now a file in content/ with no selected note behind it, so the guard still applies.
        code, _out, err = self.run_sync()
        self.assertEqual(code, 2)
        self.assertIn("refusing to prune", err)
        self.assertEqual((self.content / "showcase" / "Pulled.md").read_text(encoding="utf-8"), TOMBSTONE_STUB)

    def test_retracted_private_note_with_id_writes_nothing(self) -> None:
        self.write("Showcase/Priv.md", "---\nmindblank: private\nretracted: true\nid: priv-note\ntitle: Priv\n---\n\nbody\n")
        self.write("Showcase/Live.md", "---\nmindblank: private\ntitle: Live\n---\n\nbody\n")
        code, _out, err = self.run_sync("--audience", "private", "--db", str(self.db))
        self.assertEqual(code, 0, err)
        self.assertEqual(self.db_slugs(), ["showcase/live"])
        self.assertEqual(list(self.content.rglob("*")), [])

    # Issue #42: no stub for the template placeholder or a non-slug id.
    def test_placeholder_id_gets_no_stub_and_copies_are_pruned_with_a_warning(self) -> None:
        variants = {
            "Plain": "id: replace-with-stable-kebab-slug",
            "Upper": "id: REPLACE-WITH-STABLE-KEBAB-SLUG",
            "Quoted": 'id: "replace-with-stable-kebab-slug" # template default',
        }
        sources = {name: self.write(f"Showcase/{name}.md", showcase_note(extra=(line,))) for name, line in variants.items()}
        self.write("Showcase/Live.md", showcase_note(title="Live", extra=("id: live-note",)))
        self.assertEqual(self.run_sync()[0], 0)
        for name in variants:
            self.assertTrue((self.content / "showcase" / f"{name}.md").is_file())
            sources[name].write_bytes(showcase_note(extra=(variants[name], "retracted: true")).encode("utf-8"))

        code, out, err = self.run_sync()
        self.assertEqual(code, 0, err)
        for name in variants:
            self.assertFalse((self.content / "showcase" / f"{name}.md").exists())
            self.assertIn(f"warning: no tombstone stub for Showcase/{name}.md", err)
            self.assertIn(f"remove   showcase/{name}.md", out)
        self.assertNotIn("tombstone", out)
        self.assertTrue((self.content / "showcase" / "Live.md").is_file())
        # build_manifest exits 0 (manifest_entries asserts it) and lists only the live note.
        self.assertEqual([e["id"] for e in self.manifest_entries()], ["live-note"])

    def test_invalid_slug_ids_get_no_stub_and_copies_are_pruned_with_a_warning(self) -> None:
        cases = {"Quote": 'id: a"b\\c', "Under": "id: Bad_ID"}
        sources = {name: self.write(f"Showcase/{name}.md", showcase_note(extra=(line,))) for name, line in cases.items()}
        self.write("Showcase/Live.md", showcase_note(title="Live", extra=("id: live-note",)))
        self.assertEqual(self.run_sync()[0], 0)
        for name, line in cases.items():
            self.assertTrue((self.content / "showcase" / f"{name}.md").is_file())
            sources[name].write_bytes(showcase_note(extra=(line, "retracted: true")).encode("utf-8"))

        code, out, err = self.run_sync()
        self.assertEqual(code, 0, err)
        for name in cases:
            self.assertFalse((self.content / "showcase" / f"{name}.md").exists())
            self.assertIn(f"warning: no tombstone stub for Showcase/{name}.md", err)
            self.assertIn(f"remove   showcase/{name}.md", out)
        self.assertNotIn("tombstone", out)
        self.assertEqual([e["id"] for e in self.manifest_entries()], ["live-note"])

    def test_valid_slug_that_only_starts_like_the_placeholder_still_gets_the_exact_stub(self) -> None:
        source = self.write("Showcase/Pulled.md", showcase_note(extra=("id: replace-with-stable-kebab-slug-v2",)))
        self.write("Showcase/Live.md", showcase_note(title="Live"))
        self.assertEqual(self.run_sync()[0], 0)
        source.write_bytes(showcase_note(extra=("id: replace-with-stable-kebab-slug-v2", "retracted: true")).encode("utf-8"))
        code, out, err = self.run_sync()
        self.assertEqual(code, 0, err)
        self.assertNotIn("warning", err)
        self.assertEqual(
            (self.content / "showcase" / "Pulled.md").read_text(encoding="utf-8"),
            '---\nid: "replace-with-stable-kebab-slug-v2"\nretracted: true\nstatus: retracted\npublish: false\n---\n',
        )
        self.assertIn("tombstone showcase/Pulled.md", out)

    # Issue #44: a stub whose id reads as a YAML bool or null must stay a string.
    def _scalar_id_round_trip(self, slug: str, expected_ids: list[str]) -> None:
        source = self.write("Showcase/Pulled.md", showcase_note(extra=(f"id: {slug}",)))
        self.write("Showcase/Live.md", showcase_note(title="Live", extra=("id: live-note",)))
        self.assertEqual(self.run_sync()[0], 0)
        source.write_bytes(showcase_note(extra=(f"id: {slug}", "retracted: true")).encode("utf-8"))
        code, out, err = self.run_sync()
        self.assertEqual(code, 0, err)
        self.assertIn("tombstone showcase/Pulled.md", out)
        self.assertEqual(
            (self.content / "showcase" / "Pulled.md").read_text(encoding="utf-8"),
            f'---\nid: "{slug}"\nretracted: true\nstatus: retracted\npublish: false\n---\n',
        )
        entries = self.manifest_entries()
        self.assertIn({"id": slug, "status": "retracted"}, entries)
        self.assertEqual([e["id"] for e in entries], expected_ids)

    def test_stub_id_true_reads_back_as_tombstone(self) -> None:
        self._scalar_id_round_trip("true", ["live-note", "true"])

    def test_stub_id_false_reads_back_as_tombstone(self) -> None:
        self._scalar_id_round_trip("false", ["false", "live-note"])

    def test_stub_id_null_reads_back_as_tombstone(self) -> None:
        self._scalar_id_round_trip("null", ["live-note", "null"])

    def test_stub_id_rejection_table_and_placeholder_pattern_matches_build_manifest(self) -> None:
        self.assertEqual(sync.TOMBSTONE_PLACEHOLDER.pattern, manifest.PLACEHOLDER_RE.pattern)
        self.assertEqual(sync.TOMBSTONE_PLACEHOLDER.flags & re.IGNORECASE, re.IGNORECASE)
        self.assertIsNone(sync.stub_id_rejection("pulled-note"))
        self.assertEqual(sync.stub_id_rejection("replace-with-stable-kebab-slug"), "the template placeholder id")
        self.assertEqual(sync.stub_id_rejection("Replace-With-Stable-Kebab-Slug"), "the template placeholder id")
        self.assertEqual(sync.stub_id_rejection('"replace-with-stable-kebab-slug"'), "the template placeholder id")
        self.assertEqual(sync.stub_id_rejection('a"b\\c'), "not a kebab-case slug")
        self.assertEqual(sync.stub_id_rejection("Bad_ID"), "not a kebab-case slug")
        self.assertEqual(sync.stub_id_rejection("double--dash"), "not a kebab-case slug")


if __name__ == "__main__":
    unittest.main()
