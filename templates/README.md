# Showcase templates

Vault-first templates for reusable articles and project showcase pages. Copy a
template into the Obsidian vault (`~/vaults/polyhydra`), fill it in, then opt the
note in. `scripts/sync-from-vault.py` is the only path into `content/`.

These files are not published. `templates/` is outside the sync source, and
`quartz.config.ts` lists `templates` in `ignorePatterns`.

## Templates

- `article.md`: `type: article`, a how-to or tip with steps.
- `project-showcase.md`: `type: project`, a page for an approved public project.

Both ship with `mindblank: false`, `status: draft`, `visibility: unlisted` and
`retracted: false`. A template copied unchanged is never published.

## Fields

- `mindblank`: the opt-in marker. Only `mindblank: true` (or `yes`) selects a note
  for sync. `false` is the template default.
- `id`: stable kebab-case slug. It does not change when the title changes.
- `title`: the page title.
- `type`: `article` or `project`.
- `status`: `draft`, `review`, `published` or `retracted`. The sync acts only on
  `retracted`, which withdraws the note (see below). Other values are for review.
- `visibility`: `public` or `unlisted`. `unlisted` is the default for drafts.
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
- The legacy `publish: true` flag is not an opt-in. Do not copy it into a template.
- Secrets never belong in a note. The sync refuses the whole run if it finds one.
- The sync reads only `mindblank`, `retracted` and `status: retracted`. Fields such as `visibility`,
  `media` and `review_date` are checked by people until the sync reads them.

## Retraction rules

- A note with `retracted: true` or `status: retracted` is never copied, even when
  it still has `mindblank: true`.
- On the next sync, a previously published copy of a retracted note is removed from
  `content/`. Check the `remove` lines of a `--dry-run` before the real run.
- To retract, set `status: retracted` and `retracted: true` together, then sync.

## Media

Attachments follow the sync rules for embeds. Each entry in `media` must have a
`provenance` and a `license`. An entry without both is not ready to publish.
