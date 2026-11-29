# Showcase templates

Vault-first templates for reusable articles and project showcase pages. Copy a
template into the Obsidian vault (`~/vaults/polyhydra`), fill it in, then opt the
note in. `scripts/sync-from-vault.py` is the only path into `content/`.

These files are not published. `templates/` is outside the sync source, and
`quartz.config.ts` lists `templates` in `ignorePatterns`.

## Templates

- `article.md`: `type: article`, a how-to or tip with steps.
- `project-showcase.md`: `type: project`, a page for an approved public project.

Both ship with `mindblank: false`, `publish: false`, `status: draft`,
`visibility: unlisted` and `retracted: false`. A template copied unchanged is
never published and never listed.

## Fields

- `mindblank`: the opt-in marker. Only `mindblank: true` (or `yes`) selects a note
  for sync. `false` is the template default.
- `publish`: the Quartz gate (`ExplicitPublish`). The template default is `false`.
  The sync always writes `publish: true` into the copy under `content/` and drops
  any other `publish:` line, so you never set it to `true` by hand in the vault.
- `id`: stable kebab-case slug. It does not change when the title changes.
- `title`: the page title.
- `type`: `article` or `project`.
- `status`: `draft`, `review`, `published` or `retracted`. The sync acts only on
  `retracted`, which withdraws the note (see below). The knowledge manifest lists
  a note only when `status: published`.
- `visibility`: `public` or `unlisted`. `unlisted` is the default for drafts. The
  knowledge manifest lists a note only when `visibility` is absent or `public`.
- `audience`: who the note is written for, as free text.
- `tags`: list of tags. Use `[]` when there are none.
- `canonical_source`: URL of the authoritative source for the content.
- `canonical_revision`: git SHA or tag of the source the content matches. Leave `""`
  until it is known.
- `review_date`: `YYYY-MM-DD` date the note must next be checked against its source.
- `media`: list of items. Each item has `path` (the attachment file), `provenance`
  (where it came from) and `license` (license id, or `owned` for work you made).
  Use `[]` when there is no media.
- `supersedes`: `id` of the note this one replaces, or `""`.
- `retracted`: `true` or `false`. `true` withdraws the note.

## Opt-in rules

- A note reaches `content/` only with `mindblank: true` in its frontmatter.
- The legacy vault `publish: true` flag is not an opt-in. Templates carry
  `publish: false`; never change it to `true` in a template.
- Secrets never belong in a note. The sync refuses the whole run if it finds one.
- The sync reads only `mindblank`, `retracted` and `status: retracted`. Fields such as `visibility`,
  `media` and `review_date` are checked by people until the sync reads them.

## `mindblank`, `publish` and `status`

Three different fields gate three different things. Do not mix them up.

| Field               | Read by                      | Meaning                                                                                 |
| ------------------- | ---------------------------- | --------------------------------------------------------------------------------------- |
| `mindblank: true`   | `scripts/sync-from-vault.py` | The note is copied from the vault into `content/`.                                      |
| `publish: true`     | Quartz `ExplicitPublish`     | The site builds a page for the copy. The sync adds it; the template default is `false`. |
| `status: published` | `scripts/build_manifest.py`  | The note is listed in `knowledge-manifest.json`.                                        |

A note is on the site and in the manifest only when all of these hold: `mindblank: true`
(so the sync copies it and sets `publish: true`), no `draft: true`, `status: published`,
and `visibility` absent or `public`. A note that is `unlisted` or not yet `published`
may still get a page when it is opted in, but it is not listed in the manifest. To go
live, set `mindblank: true`, `status: published` and `visibility: public` together.
`retracted: true` or `status: retracted` overrides all of them (see below).

## Retraction rules

- A note with `retracted: true` or `status: retracted` is never copied, even when
  it still has `mindblank: true`.
- On the next sync, a previously published copy of a retracted note is replaced in
  `content/` by a tombstone stub, if the note has an `id`. Without an `id` the copy is
  removed instead, and so is the copy of a note whose id is still the template placeholder (`replace-with-stable-kebab-slug`, any case) or is not a kebab-case slug, which gets no stub and a stderr warning naming the file. Check the `tombstone` and `remove` lines of a `--dry-run` before the
  real run.
- The stub is frontmatter only, at the same path the copy had. It keeps the note's
  `id` and adds `retracted: true`, `status: retracted` and `publish: false`. It has no
  title, body, tags or other metadata. Quartz does not build it, and the manifest turns
  it into the `{id, status: "retracted"}` tombstone. The stub needs `mindblank: true` in
  the source note, so a note that was never opted in gets nothing.
- To retract, set `status: retracted` and `retracted: true` together, then sync.
  The values may be quoted and may carry a trailing `# comment`. Only the
  frontmatter is read, never body text.
- If the retracted note is the only selected note in the vault, the sync refuses
  to prune and exits 2 (it cannot tell this from an empty vault). Pass
  `--allow-empty` after checking the `--dry-run` output. A stub does not count as a
  selected note, so a tree whose only files are stubs also needs `--allow-empty`.
- The manifest keeps a retracted note as a tombstone (`id` and `status` only).

## Media

Attachments follow the sync rules for embeds. Each entry in `media` must have a
`provenance` and a `license`. An entry without both is not ready to publish.
