# Knowledge manifest (`knowledge-manifest/1`)

A versioned, machine-readable index of the published field notes, for agents
and feed readers. It sits next to the RSS feed and sitemap that Quartz already
emits:

| Feed               | Path                              | Source                                  |
| ------------------ | --------------------------------- | --------------------------------------- |
| RSS                | `/index.xml`                      | Quartz `ContentIndex` (`enableRSS`)     |
| Sitemap            | `/sitemap.xml`                    | Quartz `ContentIndex` (`enableSiteMap`) |
| Knowledge manifest | `/static/knowledge-manifest.json` | `scripts/build_manifest.py`             |

RSS and the sitemap are reused as they are. The manifest adds stable IDs,
hashes, provenance, supersession and retraction, which those feeds do not carry.

## Build

```sh
python3 -I scripts/build_manifest.py          # writes quartz/static/knowledge-manifest.json
python3 -I scripts/build_manifest.py --content DIR --out FILE --base-url URL   # tests and previews
```

- Stdlib only. The frontmatter parser is minimal: `key: scalar`,
  `key: [a, b]` and `key:` followed by `- item` lines.
- The output is written to `quartz/static/`, which Quartz's `Static` emitter
  copies to `public/static/`. Nothing is written under `content/`.
- `--base-url` defaults to `baseUrl` in `quartz.config.ts`.
- Output is deterministic: entries sorted by `id`, keys sorted, two-space
  indent, no timestamps. Identical input gives byte-identical output.
- Directories named `private`, `templates` and `.obsidian` are skipped, as in
  the `ignorePatterns` of `quartz.config.ts`, and so is any hidden file or
  directory (Quartz's glob never builds them).

## What is listed

The manifest is a public file, so it lists only what the site publishes. A note
gets a full entry only when all of these hold:

- `publish: true` (Quartz `ExplicitPublish`);
- no `draft: true` (Quartz `RemoveDrafts`);
- `status: published`;
- `visibility` is absent or `public` (`unlisted` and anything else is dropped).

Notes that fail any of these are omitted entirely: no entry, no URL, no hash,
and they are not counted in `superseded_by`. The one exception is a retracted
note, which is kept as a tombstone `{id, status: "retracted"}` regardless of its
other flags, because retraction usually also unpublishes the note. A retracted
note in an ignored or hidden path is not listed. The publication checks (`draft`,
`publish`, `status`, `visibility`) read the value after dropping a trailing
` # comment` and matching quotes, so `draft: "true" # awaiting review` counts as
`true`. Duplicate-id checking covers
every note that carries an `id`, listed or not.

A listed or tombstoned note whose `id` is the template placeholder
`replace-with-stable-kebab-slug` fails the build, naming the file. Unpublished
notes with that id do not block it.

Exit codes: `0` success; `1` a duplicate `id` or a template placeholder `id`
(nothing is written); `2` bad input.

## Frontmatter consumed

Notes opt in by carrying an `id`. Notes without one are skipped with a warning
on stderr.

| Key                              | Used for                                                                                                                                                                                                                       |
| -------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `id`                             | stable slug, the entry key (required)                                                                                                                                                                                          |
| `title`                          | `title`                                                                                                                                                                                                                        |
| `status`                         | `status`; only `published` is listed, `retracted` makes a tombstone                                                                                                                                                            |
| `publish`, `draft`, `visibility` | read to decide whether the note is listed; never emitted                                                                                                                                                                       |
| `canonical_source`               | `canonical_source`                                                                                                                                                                                                             |
| `canonical_revision`             | `canonical_revision`                                                                                                                                                                                                           |
| `supersedes`                     | `supersedes` and, inverted, `superseded_by`; block items may be indented (`  - id`) or unindented (`- id`), and the list ends at the next top-level key                                                                        |
| `retracted`, `status`            | `retracted: true/yes` or `status: retracted` makes the note a tombstone (any case, optional matching quotes, optional trailing `# comment`); matched on the raw frontmatter line with the same regexes as `sync-from-vault.py` |

No other key is read. Keys such as `email`, `type`, `review_date` or any
private key never reach the output. The allowlist is explicit in the
code, so a new key does not leak by default. The note body contributes only a
sha256, never its text.

## Schema

```json
{
  "entries": [
    {
      "canonical_revision": "r2",
      "canonical_source": "vault/some-note",
      "id": "some-note",
      "path": "linux/Some Note.md",
      "sha256": "<sha256 of the note body, LF-normalised>",
      "status": "published",
      "superseded_by": ["newer-note"],
      "supersedes": [],
      "title": "Some Note",
      "url": "https://notes.polyhydra.app/linux/Some-Note"
    },
    { "id": "withdrawn-note", "status": "retracted" }
  ],
  "schema": "knowledge-manifest/1"
}
```

- `schema` is always `knowledge-manifest/1`. A breaking change gets a new value.
- Missing optional values are `null`; `supersedes` and `superseded_by` are
  always arrays.
- `url` is `baseUrl` plus the Quartz slug, using the same slug rules as Quartz.
  `index.md` maps to the site root.
- `superseded_by` is computed from the other non-retracted entries whose
  `supersedes` list names this `id`. A retracted note does not supersede
  anything.
- A retracted note (`retracted: true`, or `status: retracted`) appears only as a
  tombstone `{id, status: "retracted"}`. Its URL, hash and provenance are not
  published.
- The tombstone reaches this script through the sync. When `sync-from-vault.py`
  sees a retracted note that has `mindblank: true` and an `id`, it replaces the
  published copy in `content/` with a frontmatter-only stub at the same path:

  ```markdown
  ---
  id: "<the note's id>"
  retracted: true
  status: retracted
  publish: false
  ---
  ```

  The id is double-quoted so a slug such as `true`, `false` or `null` still reads
  back as a string. The stub has no body, title, tags or other metadata. Quartz does not build it,
  since `publish: false` excludes it. This script reads the stub back and emits the
  tombstone above. A retracted note without an `id` is removed from `content/`
  instead, and produces no tombstone. Stubs are not selected notes for the sync's
  empty-vault guard.

- Entries are sorted by `id`. Every non-tombstone entry has `status: published`.

## Review before public release

The manifest is reviewed in a pull request before any public release.

1. Regenerate `quartz/static/knowledge-manifest.json` in the PR branch.
2. Review the diff. Check that every new entry is intended to be public, that
   `canonical_*` values are correct, and that every retraction and supersession
   is deliberate.
3. Confirm that no value that should be private appears in the file.
4. The PR goes to `dev`. Publication to `main` is a separate step that needs the
   operator's approval, as for any other content change.

CI runs `python3 -I -m unittest discover -s tests`, which covers the contract
tests in `tests/test_build_manifest.py`, and `npx quartz build`.
